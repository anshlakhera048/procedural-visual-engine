"""Renderer: sequences frames from a theme, validates, reports progress."""
from __future__ import annotations

import time
from typing import Callable, Iterator

from PIL import Image

from themes.base import BaseTheme

from .config import RenderConfig
from .exceptions import FrameValidationError
from .frame_context import AnimationContext
from .randomization import make_rng
from .registry import get_theme_class


def build_context(config: RenderConfig) -> AnimationContext:
    config.validate()
    return AnimationContext(config=config, rng=make_rng(config.seed))


def create_theme(config: RenderConfig) -> tuple[BaseTheme, AnimationContext]:
    context = build_context(config)
    theme = get_theme_class(config.theme)()
    theme.prepare(context)
    return theme, context


def validate_frame(frame: Image.Image, config: RenderConfig, index: int) -> Image.Image:
    if not isinstance(frame, Image.Image):
        raise FrameValidationError(f"frame {index}: theme returned {type(frame).__name__}, not an Image")
    if frame.size != (config.width, config.height):
        raise FrameValidationError(
            f"frame {index}: size {frame.size} != {(config.width, config.height)}")
    return frame.convert("RGB")


def iter_frames(theme: BaseTheme, context: AnimationContext,
                progress: Callable[[int, int], None] | None = None,
                stats: dict | None = None) -> Iterator[Image.Image]:
    total = context.total_frames
    slowest = 0.0
    started = time.perf_counter()
    try:
        for i in range(total):
            context.at(i)
            t0 = time.perf_counter()
            frame = theme.render_frame(i, context.timestamp, context)
            slowest = max(slowest, time.perf_counter() - t0)
            yield validate_frame(frame, context.config, i)
            if progress:
                progress(i + 1, total)
    finally:
        if stats is not None:
            elapsed = time.perf_counter() - started
            stats.update({"render_seconds": round(elapsed, 3),
                          "avg_frame_ms": round(elapsed / max(total, 1) * 1000, 2),
                          "max_frame_ms": round(slowest * 1000, 2)})
        theme.cleanup()


def generate_frame(theme: str = "rain", seed: int = 42, timestamp: float = 1.0,
                   width: int = 270, height: int = 480, fps: int = 30,
                   duration: float = 17.5, preset: str | None = None,
                   randomize: bool = False) -> Image.Image:
    """Render a single frame — the determinism-test entry point."""
    config = RenderConfig(theme=theme, seed=seed, width=width, height=height,
                          fps=fps, duration=duration, preset=preset,
                          randomize=randomize)
    theme_obj, context = create_theme(config)
    try:
        index = int(round(timestamp * fps))
        context.at(index)
        return validate_frame(
            theme_obj.render_frame(index, timestamp, context), config, index)
    finally:
        theme_obj.cleanup()
