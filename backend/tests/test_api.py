from __future__ import annotations

from io import BytesIO
from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.config import settings
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _make_sample_jpeg(width: int = 320, height: int = 240) -> bytes:
    img = Image.new("RGB", (width, height), color=(220, 230, 240))
    buf = BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def _make_sample_mp4(tmp_path: Path, frames: int = 12, fps: float = 12.0) -> bytes:
    video_path = tmp_path / "sample.mp4"
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(video_path), fourcc, fps, (160, 120))
    assert writer.isOpened()
    for i in range(frames):
        frame = np.full((120, 160, 3), fill_value=(i * 15) % 255, dtype=np.uint8)
        cv2.rectangle(frame, (20, 20), (100, 100), (255, 255, 255), -1)
        writer.write(frame)
    writer.release()
    return video_path.read_bytes()


def test_health_check(client: TestClient):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["model_loaded"] is True
    assert body["model"] == settings.model_name
    assert "limits" in body


def test_detect_image_valid(client: TestClient):
    jpg_bytes = _make_sample_jpeg()
    res = client.post(
        "/api/detect/image?confidence=0.25",
        files={"file": ("sample.jpg", jpg_bytes, "image/jpeg")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["filename"] == "sample.jpg"
    assert body["width"] == 320
    assert body["height"] == 240
    assert isinstance(body["processing_time_ms"], (int, float))
    assert isinstance(body["detections"], list)
    assert isinstance(body["counts_by_class"], dict)
    assert body["annotated_image"].startswith("data:image/jpeg;base64,")


def test_detect_image_spoofed_text_as_jpg(client: TestClient):
    fake_jpg = b"This is plain text pretending to be a JPEG image."
    res = client.post(
        "/api/detect/image",
        files={"file": ("fake.jpg", fake_jpg, "image/jpeg")},
    )
    assert res.status_code == 415
    assert "magic bytes" in res.json()["detail"].lower()

    # Server must remain healthy after rejecting invalid file
    health = client.get("/health")
    assert health.status_code == 200


def test_detect_image_too_large(client: TestClient):
    oversized = b"\xff\xd8\xff" + b"\x00" * (settings.max_image_bytes + 1024)
    res = client.post(
        "/api/detect/image",
        files={"file": ("huge.jpg", oversized, "image/jpeg")},
    )
    assert res.status_code == 413


def test_detect_video_valid_and_result_fetch(client: TestClient, tmp_path: Path):
    mp4_bytes = _make_sample_mp4(tmp_path)
    res = client.post(
        "/api/detect/video?confidence=0.25",
        files={"file": ("short.mp4", mp4_bytes, "video/mp4")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["processed_frames"] > 0
    assert body["video_url"].startswith("/api/results/")
    assert isinstance(body["summary_by_class"], list)

    video_res = client.get(body["video_url"])
    assert video_res.status_code == 200
    assert video_res.headers["content-type"].startswith("video/mp4")
    assert len(video_res.content) > 0


def test_cors_strict_origin(client: TestClient):
    allowed_origin = settings.allowed_origins_list[0]
    ok_res = client.get("/health", headers={"Origin": allowed_origin})
    assert ok_res.status_code == 200
    assert ok_res.headers.get("access-control-allow-origin") == allowed_origin

    bad_res = client.get("/health", headers={"Origin": "https://evil.example.com"})
    assert bad_res.status_code == 200
    assert "access-control-allow-origin" not in bad_res.headers


def test_detect_video_invalid_magic_bytes(client: TestClient):
    fake_mp4 = b"Not a real MP4 container header at all"
    res = client.post(
        "/api/detect/video",
        files={"file": ("fake.mp4", fake_mp4, "video/mp4")},
    )
    assert res.status_code == 415


def test_detect_video_exceeds_duration_limit(client: TestClient, tmp_path: Path):
    # Create a 22s video (> 20s max_video_duration_sec) at low fps/res so generation is instant
    long_mp4 = _make_sample_mp4(tmp_path, frames=44, fps=2.0)
    res = client.post(
        "/api/detect/video",
        files={"file": ("too_long.mp4", long_mp4, "video/mp4")},
    )
    assert res.status_code == 400
    assert "vượt quá giới hạn" in res.json()["detail"].lower()
