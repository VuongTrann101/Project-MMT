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
import torch
from fastapi import HTTPException
from PIL import Image, ImageOps
from ultralytics import YOLO

logger = logging.getLogger(__name__)

MODEL_DISCLAIMER = (
    "Kết quả từ mô hình YOLO chỉ mang tính xác suất (có thể bỏ sót hoặc nhận diện nhầm), "
    "luôn tham khảo độ tin cậy (confidence) đi kèm."
)


class YoloDetector:
    """Wraps a single Ultralytics YOLO model loaded once at application startup."""

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        torch.set_num_threads(1)
        cv2.setNumThreads(1)
        logger.info("Loading YOLO model '%s' once at startup...", model_name)
        t0 = time.perf_counter()
        self.model = YOLO(model_name)
        self.load_time_ms = round((time.perf_counter() - t0) * 1000, 2)
        self.loaded_at = time.time()
        logger.info("YOLO model '%s' loaded in %.2f ms", model_name, self.load_time_ms)

    def detect_image(self, data: bytes, confidence: float) -> dict[str, Any]:
        with Image.open(BytesIO(data)) as pil_img:
            pil_img = ImageOps.exif_transpose(pil_img).convert("RGB")
            width, height = pil_img.size
            frame_rgb = np.array(pil_img)

        frame_bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)

        t0 = time.perf_counter()
        with torch.inference_mode():
            results = self.model.predict(
                source=frame_bgr,
                conf=confidence,
                imgsz=640,
                verbose=False,
                device="cpu",
            )
        result = results[0]

        detections: list[dict[str, Any]] = []
        counts: Counter[str] = Counter()

        names = result.names
        if result.boxes is not None and len(result.boxes) > 0:
            for box in result.boxes:
                cls_id = int(box.cls[0].item())
                cls_name = str(names.get(cls_id, cls_id))
                conf_val = round(float(box.conf[0].item()), 4)
                x1, y1, x2, y2 = [round(float(v), 1) for v in box.xyxy[0].tolist()]
                detections.append(
                    {
                        "class_id": cls_id,
                        "class_name": cls_name,
                        "confidence": conf_val,
                        "bbox": [x1, y1, x2, y2],
                    }
                )
                counts[cls_name] += 1

        annotated_bgr = result.plot()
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

            frame_step = max(1, int(round(src_fps / max_fps))) if src_fps > max_fps else 1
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

                with torch.inference_mode():
                    results = self.model.predict(
                        source=frame,
                        conf=confidence,
                        imgsz=min(max_dim, 320),
                        verbose=False,
                        device="cpu",
                    )
                result = results[0]
                names = result.names

                frame_counts: Counter[str] = Counter()
                if result.boxes is not None and len(result.boxes) > 0:
                    for box in result.boxes:
                        cls_id = int(box.cls[0].item())
                        cls_name = str(names.get(cls_id, cls_id))
                        conf_val = float(box.conf[0].item())
                        frame_counts[cls_name] += 1
                        class_total_counts[cls_name] += 1
                        class_conf_sum[cls_name] += conf_val
                        total_detections += 1

                for cls_name, cnt in frame_counts.items():
                    class_frames_present[cls_name] += 1
                    if cnt > class_max_per_frame[cls_name]:
                        class_max_per_frame[cls_name] = cnt

                annotated_frame = result.plot()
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
