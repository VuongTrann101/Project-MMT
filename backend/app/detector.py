from __future__ import annotations

import base64
import gc
import logging
import shutil
import subprocess
import time
from collections import Counter, defaultdict
from io import BytesIO
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from fastapi import HTTPException
from PIL import Image, ImageOps

logger = logging.getLogger(__name__)

MODEL_DISCLAIMER = (
    "Kết quả từ mô hình YOLO chỉ mang tính xác suất (có thể bỏ sót hoặc nhận diện nhầm), "
    "luôn tham khảo độ tin cậy (confidence) đi kèm."
)

# Standard 80 COCO class names used by Ultralytics YOLO11n / YOLOv8n
COCO_NAMES: dict[int, str] = {
    0: "person", 1: "bicycle", 2: "car", 3: "motorcycle", 4: "airplane",
    5: "bus", 6: "train", 7: "truck", 8: "boat", 9: "traffic light",
    10: "fire hydrant", 11: "stop sign", 12: "parking meter", 13: "bench",
    14: "bird", 15: "cat", 16: "dog", 17: "horse", 18: "sheep", 19: "cow",
    20: "elephant", 21: "bear", 22: "zebra", 23: "giraffe", 24: "backpack",
    25: "umbrella", 26: "handbag", 27: "tie", 28: "suitcase", 29: "frisbee",
    30: "skis", 31: "snowboard", 32: "sports ball", 33: "kite",
    34: "baseball bat", 35: "baseball glove", 36: "skateboard", 37: "surfboard",
    38: "tennis racket", 39: "bottle", 40: "wine glass", 41: "cup", 42: "fork",
    43: "knife", 44: "spoon", 45: "bowl", 46: "banana", 47: "apple",
    48: "sandwich", 49: "orange", 50: "broccoli", 51: "carrot", 52: "hot dog",
    53: "pizza", 54: "donut", 55: "cake", 56: "chair", 57: "couch",
    58: "potted plant", 59: "bed", 60: "dining table", 61: "toilet", 62: "tv",
    63: "laptop", 64: "mouse", 65: "remote", 66: "keyboard", 67: "cell phone",
    68: "microwave", 69: "oven", 70: "toaster", 71: "sink", 72: "refrigerator",
    73: "book", 74: "clock", 75: "vase", 76: "scissors", 77: "teddy bear",
    78: "hair drier", 79: "toothbrush",
}

BOX_PALETTE: list[tuple[int, int, int]] = [
    (255, 86, 56), (255, 157, 151), (255, 112, 31), (255, 178, 29),
    (207, 210, 49), (72, 249, 10), (146, 204, 23), (61, 219, 134),
    (26, 147, 52), (0, 212, 187), (44, 153, 168), (0, 194, 255),
    (52, 69, 147), (100, 115, 255), (0, 24, 236), (132, 56, 255),
    (82, 0, 133), (203, 56, 255), (255, 149, 200), (255, 55, 199),
]


def _letterbox(
    img_bgr: np.ndarray, new_shape: int = 640
) -> tuple[np.ndarray, float, tuple[int, int]]:
    h, w = img_bgr.shape[:2]
    scale = min(new_shape / h, new_shape / w)
    new_w, new_h = int(round(w * scale)), int(round(h * scale))
    dw = (new_shape - new_w) / 2.0
    dh = (new_shape - new_h) / 2.0

    if (w, h) != (new_w, new_h):
        resized = cv2.resize(img_bgr, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
    else:
        resized = img_bgr

    top, bottom = int(round(dh - 0.1)), int(round(dh + 0.1))
    left, right = int(round(dw - 0.1)), int(round(dw + 0.1))
    padded = cv2.copyMakeBorder(
        resized, top, bottom, left, right, cv2.BORDER_CONSTANT, value=(114, 114, 114)
    )
    return padded, scale, (left, top)


def _draw_detections(img_bgr: np.ndarray, detections: list[dict[str, Any]]) -> np.ndarray:
    canvas = img_bgr.copy()
    h, w = canvas.shape[:2]
    thickness = max(2, int(round(0.0025 * (h + w) / 2)))
    font_scale = max(0.5, thickness / 3.0)

    for det in detections:
        x1, y1, x2, y2 = [int(round(v)) for v in det["bbox"]]
        cls_id = det["class_id"]
        color = BOX_PALETTE[cls_id % len(BOX_PALETTE)]
        # BGR order for OpenCV
        bgr = (color[2], color[1], color[0])

        cv2.rectangle(canvas, (x1, y1), (x2, y2), bgr, thickness)
        label = f"{det['class_name']} {det['confidence']:.2f}"
        (tw, th), baseline = cv2.getTextSize(
            label, cv2.FONT_HERSHEY_SIMPLEX, font_scale, max(1, thickness - 1)
        )
        ly = max(y1, th + baseline + 6)
        cv2.rectangle(canvas, (x1, ly - th - baseline - 6), (x1 + tw + 6, ly), bgr, -1)
        cv2.putText(
            canvas,
            label,
            (x1 + 3, ly - baseline - 2),
            cv2.FONT_HERSHEY_SIMPLEX,
            font_scale,
            (255, 255, 255),
            max(1, thickness - 1),
            cv2.LINE_AA,
        )
    return canvas


class YoloDetector:
    """Loads Ultralytics YOLO11n once at startup.

    Uses ONNX Runtime automatically when the exported `.onnx` model is present
    (keeping peak RAM ~110 MB for Render Free 512 MB), or falls back to Ultralytics PyTorch.
    """

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        cv2.setNumThreads(1)
        t0 = time.perf_counter()

        onnx_candidate = Path(model_name)
        if onnx_candidate.suffix.lower() != ".onnx":
            alt_onnx = onnx_candidate.with_suffix(".onnx")
            if alt_onnx.is_file():
                onnx_candidate = alt_onnx

        self.backend_engine = "pt"
        self.ort_session = None
        self.ort_input_name = ""
        self.ort_imgsz = 640
        self.pt_model = None

        if onnx_candidate.is_file() and onnx_candidate.suffix.lower() == ".onnx":
            import onnxruntime as ort

            opts = ort.SessionOptions()
            opts.intra_op_num_threads = 1
            opts.inter_op_num_threads = 1
            opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            logger.info("Loading Ultralytics YOLO ONNX model '%s' once at startup...", onnx_candidate)
            self.ort_session = ort.InferenceSession(
                str(onnx_candidate), sess_options=opts, providers=["CPUExecutionProvider"]
            )
            inp = self.ort_session.get_inputs()[0]
            self.ort_input_name = inp.name
            if len(inp.shape) == 4 and isinstance(inp.shape[2], int):
                self.ort_imgsz = int(inp.shape[2])
            self.backend_engine = "onnxruntime"
        else:
            import torch
            from ultralytics import YOLO

            torch.set_num_threads(1)
            logger.info("Loading Ultralytics YOLO PyTorch model '%s' once at startup...", model_name)
            self.pt_model = YOLO(model_name)
            self.backend_engine = "ultralytics-pt"

        self.load_time_ms = round((time.perf_counter() - t0) * 1000, 2)
        self.loaded_at = time.time()
        logger.info(
            "YOLO model '%s' (%s) loaded in %.2f ms",
            model_name,
            self.backend_engine,
            self.load_time_ms,
        )

    def _predict_frame(
        self, frame_bgr: np.ndarray, confidence: float, iou_threshold: float = 0.45
    ) -> tuple[list[dict[str, Any]], np.ndarray]:
        if self.ort_session is not None:
            return self._predict_onnx(frame_bgr, confidence, iou_threshold)
        return self._predict_pt(frame_bgr, confidence)

    def _predict_onnx(
        self, frame_bgr: np.ndarray, confidence: float, iou_threshold: float = 0.45
    ) -> tuple[list[dict[str, Any]], np.ndarray]:
        orig_h, orig_w = frame_bgr.shape[:2]
        padded, scale, (pad_x, pad_y) = _letterbox(frame_bgr, self.ort_imgsz)

        rgb = cv2.cvtColor(padded, cv2.COLOR_BGR2RGB)
        blob = np.transpose(rgb, (2, 0, 1)).astype(np.float32) / 255.0
        blob = np.expand_dims(blob, axis=0)

        outputs = self.ort_session.run(None, {self.ort_input_name: blob})
        # YOLO11 ONNX output shape: (1, 84, 8400) -> transpose to (8400, 84)
        preds = outputs[0][0].T

        scores = preds[:, 4:]
        class_ids = np.argmax(scores, axis=1)
        confidences = scores[np.arange(scores.shape[0]), class_ids]

        mask = confidences >= confidence
        if not np.any(mask):
            return [], frame_bgr.copy()

        boxes_xywh = preds[mask, :4]
        confidences = confidences[mask]
        class_ids = class_ids[mask]

        # Convert center-xywh -> top-left xywh in original image coordinates
        cx, cy, bw, bh = (
            boxes_xywh[:, 0],
            boxes_xywh[:, 1],
            boxes_xywh[:, 2],
            boxes_xywh[:, 3],
        )
        x1 = np.clip((cx - bw / 2.0 - pad_x) / scale, 0, orig_w)
        y1 = np.clip((cy - bh / 2.0 - pad_y) / scale, 0, orig_h)
        x2 = np.clip((cx + bw / 2.0 - pad_x) / scale, 0, orig_w)
        y2 = np.clip((cy + bh / 2.0 - pad_y) / scale, 0, orig_h)

        nms_boxes = np.stack([x1, y1, x2 - x1, y2 - y1], axis=1).tolist()
        indices = cv2.dnn.NMSBoxes(nms_boxes, confidences.tolist(), confidence, iou_threshold)

        detections: list[dict[str, Any]] = []
        if len(indices) > 0:
            flat_idx = np.array(indices).reshape(-1)
            for idx in flat_idx:
                cls_id = int(class_ids[idx])
                detections.append(
                    {
                        "class_id": cls_id,
                        "class_name": COCO_NAMES.get(cls_id, str(cls_id)),
                        "confidence": round(float(confidences[idx]), 4),
                        "bbox": [
                            round(float(x1[idx]), 1),
                            round(float(y1[idx]), 1),
                            round(float(x2[idx]), 1),
                            round(float(y2[idx]), 1),
                        ],
                    }
                )

        detections.sort(key=lambda item: item["confidence"], reverse=True)
        annotated = _draw_detections(frame_bgr, detections)
        return detections, annotated

    def _predict_pt(
        self, frame_bgr: np.ndarray, confidence: float
    ) -> tuple[list[dict[str, Any]], np.ndarray]:
        import torch

        with torch.inference_mode():
            results = self.pt_model.predict(
                source=frame_bgr,
                conf=confidence,
                imgsz=640,
                verbose=False,
                device="cpu",
            )
        result = results[0]
        names = result.names
        detections: list[dict[str, Any]] = []
        if result.boxes is not None and len(result.boxes) > 0:
            for box in result.boxes:
                cls_id = int(box.cls[0].item())
                detections.append(
                    {
                        "class_id": cls_id,
                        "class_name": str(names.get(cls_id, cls_id)),
                        "confidence": round(float(box.conf[0].item()), 4),
                        "bbox": [round(float(v), 1) for v in box.xyxy[0].tolist()],
                    }
                )
        return detections, result.plot()

    def detect_image(self, data: bytes, confidence: float) -> dict[str, Any]:
        with Image.open(BytesIO(data)) as pil_img:
            pil_img = ImageOps.exif_transpose(pil_img).convert("RGB")
            width, height = pil_img.size
            frame_rgb = np.array(pil_img)

        frame_bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)

        t0 = time.perf_counter()
        detections, annotated_bgr = self._predict_frame(frame_bgr, confidence=confidence)
        counts = Counter(item["class_name"] for item in detections)

        ok, encoded = cv2.imencode(".jpg", annotated_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
        if not ok:
            raise RuntimeError("Không thể mã hóa ảnh kết quả sang JPEG.")

        processing_time_ms = round((time.perf_counter() - t0) * 1000, 2)
        image_b64 = base64.b64encode(encoded.tobytes()).decode("ascii")

        return {
            "width": width,
            "height": height,
            "confidence_threshold": confidence,
            "processing_time_ms": processing_time_ms,
            "total_objects": len(detections),
            "counts_by_class": dict(counts.most_common()),
            "detections": detections,
            "annotated_image": f"data:image/jpeg;base64,{image_b64}",
            "disclaimer": MODEL_DISCLAIMER,
        }

    def detect_video(
        self,
        input_path: Path,
        output_path: Path,
        confidence: float,
        max_duration_sec: float,
        max_dim: int,
        max_fps: int,
    ) -> dict[str, Any]:
        cap = cv2.VideoCapture(str(input_path))
        if not cap.isOpened():
            raise HTTPException(
                status_code=400,
                detail="Không thể mở file video MP4. File có thể bị hỏng hoặc codec không hợp lệ.",
            )

        raw_output_path = output_path.with_name(f"{output_path.stem}_raw.mp4")
        writer: cv2.VideoWriter | None = None

        try:
            src_fps = cap.get(cv2.CAP_PROP_FPS)
            if not src_fps or src_fps <= 0 or src_fps > 120:
                src_fps = 24.0

            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            src_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            src_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

            if src_width <= 0 or src_height <= 0:
                raise HTTPException(status_code=400, detail="Kích thước khung hình video không hợp lệ.")

            if frame_count > 0:
                est_duration = frame_count / src_fps
                if est_duration > max_duration_sec + 0.25:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            f"Thời lượng video (~{est_duration:.1f}s) vượt quá giới hạn tối đa "
                            f"{max_duration_sec:.0f}s."
                        ),
                    )

            scale = min(1.0, max_dim / max(src_width, src_height))
            out_w = max(2, int(round(src_width * scale)) // 2 * 2)
            out_h = max(2, int(round(src_height * scale)) // 2 * 2)

            effective_max_fps = min(max_fps, 5)
            frame_step = (
                max(1, int(round(src_fps / effective_max_fps)))
                if src_fps > effective_max_fps
                else 1
            )
            out_fps = round(src_fps / frame_step, 2)
            max_allowed_src_frames = int((max_duration_sec + 0.25) * src_fps)

            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            writer = cv2.VideoWriter(str(raw_output_path), fourcc, out_fps, (out_w, out_h))
            if not writer.isOpened():
                raise RuntimeError("Không thể khởi tạo VideoWriter để ghi video kết quả.")

            t0 = time.perf_counter()
            read_frames = 0
            processed_frames = 0
            total_detections = 0

            class_total_counts: Counter[str] = Counter()
            class_frames_present: Counter[str] = Counter()
            class_max_per_frame: defaultdict[str, int] = defaultdict(int)
            class_conf_sum: defaultdict[str, float] = defaultdict(float)

            while True:
                ok, frame = cap.read()
                if not ok:
                    break

                read_frames += 1
                if read_frames > max_allowed_src_frames:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            f"Video dài hơn giới hạn tối đa {max_duration_sec:.0f}s "
                            "(vượt quá số khung hình cho phép)."
                        ),
                    )

                if (read_frames - 1) % frame_step != 0:
                    continue

                if out_w != src_width or out_h != src_height:
                    frame = cv2.resize(frame, (out_w, out_h), interpolation=cv2.INTER_AREA)

                detections, annotated_frame = self._predict_frame(frame, confidence=confidence)
                frame_counts: Counter[str] = Counter()
                for det in detections:
                    cls_name = det["class_name"]
                    frame_counts[cls_name] += 1
                    class_total_counts[cls_name] += 1
                    class_conf_sum[cls_name] += det["confidence"]
                    total_detections += 1

                for cls_name, cnt in frame_counts.items():
                    class_frames_present[cls_name] += 1
                    if cnt > class_max_per_frame[cls_name]:
                        class_max_per_frame[cls_name] = cnt

                writer.write(annotated_frame)
                processed_frames += 1

            if processed_frames == 0:
                raise HTTPException(status_code=400, detail="Video không có khung hình hợp lệ nào.")

            writer.release()
            writer = None
            gc.collect()

            self._transcode_h264(raw_output_path, output_path)
            processing_time_ms = round((time.perf_counter() - t0) * 1000, 2)
            actual_duration_sec = round(read_frames / src_fps, 2)

            summary_by_class = [
                {
                    "class_name": cls_name,
                    "total_frame_detections": total_cnt,
                    "frames_present": class_frames_present[cls_name],
                    "max_per_frame": class_max_per_frame[cls_name],
                    "avg_confidence": round(class_conf_sum[cls_name] / total_cnt, 4),
                }
                for cls_name, total_cnt in class_total_counts.most_common()
            ]

            return {
                "duration_sec": actual_duration_sec,
                "source_resolution": f"{src_width}x{src_height}",
                "output_resolution": f"{out_w}x{out_h}",
                "output_fps": out_fps,
                "processed_frames": processed_frames,
                "confidence_threshold": confidence,
                "processing_time_ms": processing_time_ms,
                "total_detections_across_frames": total_detections,
                "summary_by_class": summary_by_class,
                "disclaimer": MODEL_DISCLAIMER,
            }
        finally:
            cap.release()
            if writer is not None:
                writer.release()
            raw_output_path.unlink(missing_ok=True)
            gc.collect()

    @staticmethod
    def _transcode_h264(src: Path, dst: Path) -> None:
        ffmpeg_bin = shutil.which("ffmpeg")
        if not ffmpeg_bin:
            logger.warning("ffmpeg not found; falling back to raw mp4v output")
            shutil.move(str(src), str(dst))
            return

        cmd = [
            ffmpeg_bin,
            "-y",
            "-threads",
            "1",
            "-i",
            str(src),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-preset",
            "ultrafast",
            "-crf",
            "28",
            "-x264-params",
            "threads=1:lookahead-threads=1:rc-lookahead=10:sync-lookahead=0",
            "-an",
            str(dst),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if proc.returncode != 0 or not dst.is_file():
            logger.warning("ffmpeg transcode failed (%s); falling back to mp4v", proc.stderr[-200:])
            shutil.move(str(src), str(dst))
