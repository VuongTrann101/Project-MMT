from __future__ import annotations

import re
import time
import uuid
from pathlib import Path

UUID_HEX_RE = re.compile(r"^[a-f0-9]{32}$")


class TempResultStorage:
    """Manages ephemeral annotated video outputs with automatic TTL cleanup."""

    def __init__(self, base_dir: Path, ttl_sec: int = 300) -> None:
        self.base_dir = base_dir
        self.ttl_sec = ttl_sec
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def allocate_video_path(self) -> tuple[str, Path]:
        self.cleanup_expired()
        result_id = uuid.uuid4().hex
        return result_id, self.base_dir / f"{result_id}.mp4"

    def get_video_path(self, result_id: str) -> Path | None:
        self.cleanup_expired()
        if not UUID_HEX_RE.match(result_id):
            return None
        candidate = (self.base_dir / f"{result_id}.mp4").resolve()
        if candidate.parent != self.base_dir.resolve() or not candidate.is_file():
            return None
        return candidate

    def cleanup_expired(self) -> int:
        if not self.base_dir.exists():
            return 0
        now = time.time()
        removed = 0
        for file_path in self.base_dir.glob("*.mp4"):
            try:
                if now - file_path.stat().st_mtime > self.ttl_sec:
                    file_path.unlink(missing_ok=True)
                    removed += 1
            except OSError:
                continue
        return removed

    def cleanup_all(self) -> None:
        if not self.base_dir.exists():
            return
        for file_path in self.base_dir.glob("*"):
            try:
                if file_path.is_file():
                    file_path.unlink(missing_ok=True)
            except OSError:
                continue
