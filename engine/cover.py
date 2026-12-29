"""Cover image extraction from a representative frame."""
from __future__ import annotations

from pathlib import Path

from PIL import Image


def save_cover(frame: Image.Image, path: str | Path, quality: int = 92) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    frame.convert("RGB").save(p, quality=quality)
    return p


def cover_frame_index(duration: float, fps: int, cover_time: float | None) -> int:
    t = cover_time if cover_time is not None else duration * 0.6
    return max(0, min(int(round(duration * fps)) - 1, int(round(t * fps))))
