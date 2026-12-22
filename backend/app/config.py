from __future__ import annotations

import tempfile
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    model_name: str = "yolo11n.pt"
    default_confidence: float = 0.25
    max_image_size_mb: int = 5
    max_video_size_mb: int = 20
    max_video_duration_sec: float = 20.0
    max_video_dim: int = 640
    max_video_fps: int = 15
    result_ttl_sec: int = 300
    allowed_origins: str = "http://localhost:5173"
    port: int = 8000
    temp_dir: str = ""

    @property
    def max_image_bytes(self) -> int:
        return self.max_image_size_mb * 1024 * 1024

    @property
    def max_video_bytes(self) -> int:
        return self.max_video_size_mb * 1024 * 1024

    @property
    def allowed_origins_list(self) -> list[str]:
        origins: list[str] = []
        for item in self.allowed_origins.split(","):
            origin = item.strip().rstrip("/")
            if origin and origin != "*":
                origins.append(origin)
        return origins

    @property
    def results_dir(self) -> Path:
        if self.temp_dir:
            return Path(self.temp_dir)
        return Path(tempfile.gettempdir()) / "yolo_mmt_results"


settings = Settings()
