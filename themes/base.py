"""BaseTheme: the contract every theme implements.

A theme owns its visuals completely. The engine owns sequencing,
encoding, output management and metadata. Themes must not run FFmpeg,
must not use global randomness, and must derive all variation from
``context.rng`` during ``setup`` so frames are reproducible.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

import numpy as np
from PIL import Image

from engine.frame_context import AnimationContext


class BaseTheme(ABC):
    name: str = ""
    description: str = ""
    aliases: tuple[str, ...] = ()
    #: preset name -> parameter dict merged over ``default_params``
    presets: dict[str, dict[str, Any]] = {}
    default_preset: str | None = None

    def __init__(self) -> None:
        self.params: dict[str, Any] = {}
        self.context: AnimationContext | None = None

    # ------------------------------------------------------------ parameters
    def default_params(self) -> dict[str, Any]:
        return {}

    def resolve_params(self, context: AnimationContext) -> dict[str, Any]:
        """defaults <- preset <- explicit theme_params <- randomization."""
        params = dict(self.default_params())
        preset = context.config.preset or self.default_preset
        if preset:
            if preset not in self.presets:
                raise ValueError(
                    f"theme {self.name!r} has no preset {preset!r}; "
                    f"available: {sorted(self.presets)}")
            params.update(self.presets[preset])
        params.update(context.config.theme_params)
        if context.config.randomize:
            params.update(self.randomize_params(context.rng, params))
            if not context.config.preset and self.presets:
                names = sorted(self.presets)
                chosen = names[int(context.rng.integers(0, len(names)))]
                merged = dict(self.default_params())
                merged.update(self.presets[chosen])
                merged.update(params)
                params = merged
                params["_random_preset"] = chosen
        self.params = params
        context.resolved_params = dict(params)
        return params

    def randomize_params(self, rng: np.random.Generator,
                         params: dict[str, Any]) -> dict[str, Any]:
        """Override to randomize composition/palette/motion. Default: none."""
        return {}

    # ------------------------------------------------------------------ life
    def prepare(self, context: AnimationContext) -> None:
        self.context = context
        self.resolve_params(context)
        self.setup(context)

    @abstractmethod
    def setup(self, context: AnimationContext) -> None:
        """Build static layers and derive procedural state from context.rng."""

    @abstractmethod
    def render_frame(self, frame_index: int, timestamp: float,
                     context: AnimationContext) -> Image.Image:
        """Return one RGB frame of exactly (context.width, context.height)."""

    def cleanup(self) -> None:
        """Release large buffers. Called after rendering, even on error."""
