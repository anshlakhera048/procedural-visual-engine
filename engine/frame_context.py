"""AnimationContext: the single object passed to every theme."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from .config import RenderConfig


@dataclass
class AnimationContext:
    """Per-generation state shared by renderer and theme.

    ``rng`` is the ONLY sanctioned randomness source inside a theme.
    Themes derive all procedural variation from it during ``setup`` so
    that frames stay a pure function of (config, seed, timestamp).
    """

    config: RenderConfig
    rng: np.random.Generator
    frame_index: int = 0
    timestamp: float = 0.0
    resolved_params: dict[str, Any] = field(default_factory=dict)

    @property
    def width(self) -> int:
        return self.config.width

    @property
    def height(self) -> int:
        return self.config.height

    @property
    def fps(self) -> int:
        return self.config.fps

    @property
    def duration(self) -> float:
        return self.config.duration

    @property
    def total_frames(self) -> int:
        return self.config.total_frames

    @property
    def scale(self) -> float:
        """Design scale relative to the 1080-wide reference canvas."""
        return self.config.width / 1080.0

    @property
    def progress(self) -> float:
        return min(1.0, self.timestamp / self.duration) if self.duration else 1.0

    def at(self, frame_index: int) -> "AnimationContext":
        self.frame_index = frame_index
        self.timestamp = frame_index / self.config.fps
        return self
