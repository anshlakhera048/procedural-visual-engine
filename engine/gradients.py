"""Gradient generation (NumPy). Cache results; gradients are static layers."""
from __future__ import annotations

import numpy as np
from PIL import Image

from .color import RGB, multi_stop


def linear_gradient(width: int, height: int, stops: list[RGB],
                    direction: str = "vertical") -> Image.Image:
    """Multi-stop linear gradient. direction: vertical|horizontal|diagonal."""
    if direction == "vertical":
        k = np.linspace(0, 1, height)[:, None] * np.ones((1, width))
    elif direction == "horizontal":
        k = np.ones((height, 1)) * np.linspace(0, 1, width)[None, :]
    elif direction == "diagonal":
        k = (np.linspace(0, 1, height)[:, None] + np.linspace(0, 1, width)[None, :]) / 2
    else:
        raise ValueError(f"unknown gradient direction: {direction!r}")
    return _sample_stops(stops, k)


def radial_gradient(width: int, height: int, stops: list[RGB],
                    center: tuple[float, float] = (0.5, 0.5),
                    radius: float = 0.75) -> Image.Image:
    y, x = np.mgrid[0:height, 0:width]
    d = np.sqrt(((x / width - center[0]) * width / max(width, height)) ** 2
                + ((y / height - center[1]) * height / max(width, height)) ** 2)
    return _sample_stops(stops, np.clip(d / max(radius, 1e-6), 0, 1))


def animated_gradient(width: int, height: int, stops: list[RGB],
                      t: float, speed: float = 0.05) -> Image.Image:
    """Gradient whose stops drift with time (phase-shifted sampling)."""
    k = np.linspace(0, 1, height)[:, None] * np.ones((1, width))
    return _sample_stops(stops, (k + t * speed) % 1.0)


def _sample_stops(stops: list[RGB], k: np.ndarray) -> Image.Image:
    lut = np.array([multi_stop(stops, i / 255) for i in range(256)], dtype=np.uint8)
    idx = np.clip((k * 255).astype(int), 0, 255)
    return Image.fromarray(lut[idx], "RGB").convert("RGBA")
