"""Render configuration: validated, JSON-loadable, CLI-overridable."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .exceptions import ConfigError

VALID_PRESETS = ("ultrafast", "superfast", "veryfast", "faster", "fast",
                 "medium", "slow", "slower", "veryslow")
VALID_QUALITY = ("draft", "standard", "high", "lossless")


@dataclass
class RenderConfig:
    """Everything needed to reproduce one generation."""

    theme: str = "rain"
    preset: str | None = None
    width: int = 1080
    height: int = 1920
    fps: int = 30
    duration: float = 17.5
    quality: str = "high"
    crf: int = 18
    encoder_preset: str = "medium"
    seed: int = 42
    randomize: bool = False
    output_dir: str = "output"
    particle_density: float = 1.0
    cover_time: float | None = None  # seconds; None -> 60% of duration
    theme_params: dict[str, Any] = field(default_factory=dict)

    @property
    def total_frames(self) -> int:
        return max(1, int(round(self.duration * self.fps)))

    def validate(self) -> "RenderConfig":
        if self.width < 16 or self.height < 16:
            raise ConfigError(f"resolution too small: {self.width}x{self.height} (min 16x16)")
        if self.width % 2 or self.height % 2:
            raise ConfigError(
                f"width and height must be even for yuv420p H.264, got {self.width}x{self.height}")
        if not 1 <= self.fps <= 240:
            raise ConfigError(f"fps must be 1..240, got {self.fps}")
        if not 0.1 <= self.duration <= 3600:
            raise ConfigError(f"duration must be 0.1..3600 seconds, got {self.duration}")
        if not 0 <= self.crf <= 51:
            raise ConfigError(f"crf must be 0..51, got {self.crf}")
        if self.encoder_preset not in VALID_PRESETS:
            raise ConfigError(f"encoder preset must be one of {VALID_PRESETS}, got {self.encoder_preset!r}")
        if self.quality not in VALID_QUALITY:
            raise ConfigError(f"quality must be one of {VALID_QUALITY}, got {self.quality!r}")
        if not 0.05 <= self.particle_density <= 10.0:
            raise ConfigError(f"particle_density must be 0.05..10, got {self.particle_density}")
        if self.cover_time is not None and not 0 <= self.cover_time <= self.duration:
            raise ConfigError(f"cover_time must be within the duration, got {self.cover_time}")
        return self

    def apply_quality(self) -> "RenderConfig":
        """Map the quality label to CRF/preset unless explicitly overridden."""
        mapping = {"draft": (28, "veryfast"), "standard": (23, "fast"),
                   "high": (18, "medium"), "lossless": (0, "slow")}
        crf, preset = mapping[self.quality]
        self.crf, self.encoder_preset = crf, preset
        return self

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RenderConfig":
        known = {f for f in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        unknown = set(data) - known
        if unknown:
            raise ConfigError(f"unknown config keys: {sorted(unknown)}")
        return cls(**data).validate()

    @classmethod
    def from_json_file(cls, path: str | Path) -> "RenderConfig":
        p = Path(path)
        if not p.exists():
            raise ConfigError(f"config file not found: {p}")
        return cls.from_dict(json.loads(p.read_text(encoding="utf-8")))
