from __future__ import annotations

from io import BytesIO
from pathlib import Path

from fastapi import HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}
ALLOWED_VIDEO_EXTENSIONS = {".mp4"}

CHUNK_SIZE = 64 * 1024  # 64 KiB


async def read_upload_with_limit(upload: UploadFile, max_bytes: int, media_label: str) -> bytes:
    """Read an uploaded file in bounded chunks so oversized files never exhaust RAM."""
    chunks: list[bytes] = []
    total = 0

    while True:
        chunk = await upload.read(CHUNK_SIZE)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            max_mb = max_bytes / (1024 * 1024)
            raise HTTPException(
                status_code=413,
                detail=(
                    f"Kích thước file {media_label} vượt quá giới hạn tối đa "
                    f"{max_mb:.0f} MB."
                ),
            )
        chunks.append(chunk)

    data = b"".join(chunks)
    if not data:
        raise HTTPException(
            status_code=400,
            detail="File tải lên rỗng (0 byte). Vui lòng chọn một file hợp lệ.",
        )
    return data


def validate_confidence(confidence: float | None, default: float) -> float:
    value = default if confidence is None else confidence
    if not (0.05 <= value <= 0.95):
        raise HTTPException(
            status_code=400,
            detail="Ngưỡng độ tin cậy (confidence) phải nằm trong khoảng 0.05 đến 0.95.",
        )
    return round(float(value), 4)


def _has_valid_image_magic(data: bytes) -> bool:
    is_jpeg = len(data) >= 3 and data[:3] == b"\xff\xd8\xff"
    is_png = len(data) >= 8 and data[:8] == b"\x89PNG\r\n\x1a\n"
    return is_jpeg or is_png


def validate_image_bytes(filename: str | None, data: bytes) -> tuple[int, int]:
    """Validate extension, magic bytes, and actual image decoding."""
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail=(
                f"Định dạng file '{ext or 'không xác định'}' không được hỗ trợ. "
                "Chỉ chấp nhận ảnh JPG, JPEG hoặc PNG."
            ),
        )

    if not _has_valid_image_magic(data):
        raise HTTPException(
            status_code=415,
            detail=(
                "Nội dung thực tế của file không khớp định dạng ảnh JPG/PNG "
                "(kiểm tra magic bytes thất bại). Không chấp nhận file đổi đuôi giả mạo."
            ),
        )

    try:
        with Image.open(BytesIO(data)) as img:
            img.verify()
        with Image.open(BytesIO(data)) as img:
            width, height = img.size
    except (UnidentifiedImageError, OSError) as exc:
        raise HTTPException(
            status_code=400,
            detail="File ảnh bị lỗi hoặc không thể giải mã.",
        ) from exc

    if width <= 0 or height <= 0:
        raise HTTPException(status_code=400, detail="Kích thước ảnh không hợp lệ.")
    return width, height


def validate_video_bytes(filename: str | None, data: bytes) -> None:
    """Validate MP4 extension and ISO BMFF ftyp box header."""
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_VIDEO_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail=(
                f"Định dạng video '{ext or 'không xác định'}' không được hỗ trợ. "
                "Chỉ chấp nhận video ngắn định dạng MP4."
            ),
        )

    if len(data) < 12 or b"ftyp" not in data[4:16]:
        raise HTTPException(
            status_code=415,
            detail=(
                "Nội dung thực tế của file không phải container MP4 hợp lệ "
                "(không tìm thấy header ftyp)."
            ),
        )
