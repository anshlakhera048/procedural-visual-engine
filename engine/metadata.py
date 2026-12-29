"""Generation metadata: enough to reproduce any output exactly."""
from __future__ import annotations

import json
import platform
from datetime import datetime, timezone
from pathlib import Path

import numpy
import PIL

from . import __version__
from .config import RenderConfig
from .video_encoder import ffmpeg_version


def build_metadata(config: RenderConfig, resolved_params: dict,
                   stats: dict | None = None) -> dict:
    return {
        "theme": config.theme,
        "preset": config.preset or resolved_params.get("_random_preset"),
        "seed": config.seed,
        "randomize": config.randomize,
        "resolution": {"width": config.width, "height": config.height},
        "fps": config.fps,
        "duration": config.duration,
        "total_frames": config.total_frames,
        "format": "mp4",
        "codec": "h264",
        "pixel_format": "yuv420p",
        "crf": config.crf,
        "encoder_preset": config.encoder_preset,
        "engine_version": __version__,
        "generation_timestamp": datetime.now(timezone.utc).isoformat(),
        "parameters": resolved_params,
        "config": config.to_dict(),
        "output_file": "video.mp4",
        "cover_file": "cover.jpg",
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "pillow": PIL.__version__,
            "numpy": numpy.__version__,
            "ffmpeg": ffmpeg_version(),
        },
        "stats": stats or {},
    }


def write_metadata(path: str | Path, metadata: dict) -> Path:
    p = Path(path)
    p.write_text(json.dumps(metadata, indent=2, default=str), encoding="utf-8")
    return p
