from __future__ import annotations

import logging
import tempfile
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from .config import settings
from .detector import YoloDetector
from .storage import TempResultStorage
from .validators import (
    read_upload_with_limit,
    validate_confidence,
    validate_image_bytes,
    validate_video_bytes,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("yolo-backend")


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.started_at = time.time()
    app.state.detector = YoloDetector(settings.model_name)
    app.state.storage = TempResultStorage(settings.results_dir, ttl_sec=settings.result_ttl_sec)
    logger.info("CORS allowed origins: %s", settings.allowed_origins_list)
    yield
    app.state.storage.cleanup_all()
    logger.info("Temporary results cleaned up on shutdown.")


app = FastAPI(
    title="YOLO Object Detection API (Project MMT)",
    description=(
        "Backend FastAPI nhận ảnh (JPG/PNG) và video ngắn (MP4) để phát hiện đối tượng "
        "bằng Ultralytics YOLO đã huấn luyện sẵn."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error while processing %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Đã xảy ra lỗi nội bộ trong quá trình xử lý. Server vẫn hoạt động bình thường.",
        },
    )


@app.get("/health", tags=["System"], summary="Kiểm tra trạng thái dịch vụ và mô hình YOLO")
async def health_check(request: Request) -> dict:
    detector: YoloDetector | None = getattr(request.app.state, "detector", None)
    started_at: float = getattr(request.app.state, "started_at", time.time())
    return {
        "status": "ok" if detector is not None else "initializing",
        "model": settings.model_name,
        "engine": detector.backend_engine if detector else None,
        "model_loaded": detector is not None,
        "model_load_time_ms": detector.load_time_ms if detector else None,
        "uptime_sec": round(time.time() - started_at, 2),
        "limits": {
            "max_image_size_mb": settings.max_image_size_mb,
            "max_video_size_mb": settings.max_video_size_mb,
            "max_video_duration_sec": settings.max_video_duration_sec,
            "max_video_dim": settings.max_video_dim,
            "default_confidence": settings.default_confidence,
        },
    }


@app.post(
    "/api/detect/image",
    tags=["Detection"],
    summary="Phát hiện đối tượng trong ảnh (JPG, JPEG, PNG)",
)
async def detect_image(
    request: Request,
    file: Annotated[UploadFile, File(description="File ảnh JPG, JPEG hoặc PNG")],
    confidence: Annotated[
        float | None,
        Query(description="Ngưỡng độ tin cậy từ 0.05 đến 0.95 (tùy chọn)"),
    ] = None,
    confidence_form: Annotated[
        float | None,
        Form(alias="confidence", description="Ngưỡng độ tin cậy truyền qua form (tùy chọn)"),
    ] = None,
) -> dict:
    conf_value = validate_confidence(
        confidence if confidence is not None else confidence_form,
        settings.default_confidence,
    )
    data = await read_upload_with_limit(file, settings.max_image_bytes, "ảnh")
    validate_image_bytes(file.filename, data)

    detector: YoloDetector = request.app.state.detector
    result = detector.detect_image(data, confidence=conf_value)
    return {
        "filename": file.filename or "image.jpg",
        "size_bytes": len(data),
        "model": settings.model_name,
        **result,
    }


@app.post(
    "/api/detect/video",
    tags=["Detection"],
    summary="Phát hiện đối tượng trong video ngắn (MP4)",
)
async def detect_video(
    request: Request,
    file: Annotated[UploadFile, File(description="File video ngắn MP4")],
    confidence: Annotated[
        float | None,
        Query(description="Ngưỡng độ tin cậy từ 0.05 đến 0.95 (tùy chọn)"),
    ] = None,
    confidence_form: Annotated[
        float | None,
        Form(alias="confidence", description="Ngưỡng độ tin cậy truyền qua form (tùy chọn)"),
    ] = None,
) -> dict:
    conf_value = validate_confidence(
        confidence if confidence is not None else confidence_form,
        settings.default_confidence,
    )
    data = await read_upload_with_limit(file, settings.max_video_bytes, "video")
    validate_video_bytes(file.filename, data)

    storage: TempResultStorage = request.app.state.storage
    detector: YoloDetector = request.app.state.detector

    tmp_input_path: Path | None = None
    result_id, output_path = storage.allocate_video_path()
    try:
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
            tmp.write(data)
            tmp_input_path = Path(tmp.name)

        result = detector.detect_video(
            input_path=tmp_input_path,
            output_path=output_path,
            confidence=conf_value,
            max_duration_sec=settings.max_video_duration_sec,
            max_dim=settings.max_video_dim,
            max_fps=settings.max_video_fps,
        )
    except HTTPException:
        output_path.unlink(missing_ok=True)
        raise
    except Exception:
        output_path.unlink(missing_ok=True)
        raise
    finally:
        if tmp_input_path is not None:
            tmp_input_path.unlink(missing_ok=True)

    return {
        "filename": file.filename or "video.mp4",
        "size_bytes": len(data),
        "model": settings.model_name,
        "result_id": result_id,
        "video_url": f"/api/results/{result_id}",
        "download_url": f"/api/results/{result_id}?download=1",
        "expires_in_sec": settings.result_ttl_sec,
        **result,
    }


@app.get(
    "/api/results/{result_id}",
    tags=["Detection"],
    summary="Lấy hoặc tải về video kết quả đã vẽ khung",
)
async def get_video_result(
    request: Request,
    result_id: str,
    download: bool = Query(default=False, description="Đặt true để tải xuống dạng attachment"),
) -> FileResponse:
    storage: TempResultStorage = request.app.state.storage
    path = storage.get_video_path(result_id)
    if path is None:
        raise HTTPException(
            status_code=404,
            detail="Video kết quả không tồn tại hoặc đã hết hạn lưu tạm.",
        )

    headers: dict[str, str] = {}
    if download:
        headers["Content-Disposition"] = f'attachment; filename="yolo_result_{result_id[:8]}.mp4"'
    return FileResponse(path=path, media_type="video/mp4", headers=headers)
