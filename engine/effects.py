"""Reusable visual effects: glow, bloom, blur, vignette, noise, trails.

Sprites are cached; static layers should be built once in theme setup,
not per frame.
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .color import RGB
from .compositing import additive_blend, scale_alpha

_glow_cache: dict[tuple[int, RGB, float], Image.Image] = {}


def radial_glow(size: int, color: RGB, power: float = 2.2) -> Image.Image:
    """Cached radial-gradient glow sprite with transparent edges."""
    key = (size, color, power)
    if key not in _glow_cache:
        y, x = np.mgrid[0:size, 0:size]
        d = np.sqrt((x - size / 2) ** 2 + (y - size / 2) ** 2) / (size / 2)
        alpha = np.clip(1 - d, 0, 1) ** power
        arr = np.zeros((size, size, 4), dtype=np.uint8)
        arr[..., 0], arr[..., 1], arr[..., 2] = color
        arr[..., 3] = (alpha * 255).astype(np.uint8)
        _glow_cache[key] = Image.fromarray(arr, "RGBA")
    return _glow_cache[key]


def paste_glow(base: Image.Image, color: RGB, cx: float, cy: float,
               size: float, alpha: float, power: float = 2.2) -> None:
    if alpha <= 0.01 or size < 4:
        return
    sprite = radial_glow(256, color, power).resize((int(size), int(size)), Image.BILINEAR)
    if alpha < 0.999:
        sprite = scale_alpha(sprite, alpha)
    base.alpha_composite(sprite, (int(cx - size / 2), int(cy - size / 2)))


def gaussian_blur(img: Image.Image, radius: float) -> Image.Image:
    return img.filter(ImageFilter.GaussianBlur(radius)) if radius > 0 else img


def bloom(img: Image.Image, radius: float = 18, strength: float = 0.6) -> Image.Image:
    """Soft light: blurred copy added back over the original."""
    blurred = scale_alpha(gaussian_blur(img.convert("RGBA"), radius), strength)
    return additive_blend(img, blurred)


def vignette(width: int, height: int, strength: float = 0.55) -> Image.Image:
    """Transparent-centre, dark-edge overlay. Build once, composite per frame."""
    y, x = np.mgrid[0:height, 0:width]
    d = np.sqrt(((x - width / 2) / (width * 0.72)) ** 2
                + ((y - height / 2) / (height * 0.72)) ** 2)
    alpha = np.clip((d - 0.55) * strength, 0, 0.85)
    arr = np.zeros((height, width, 4), dtype=np.uint8)
    arr[..., 3] = (alpha * 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def noise_texture(width: int, height: int, rng: np.random.Generator,
                  alpha: int = 14) -> Image.Image:
    """Film-grain overlay (static; regenerate per frame only if wanted)."""
    grain = rng.integers(0, 255, (height, width), dtype=np.uint8)
    arr = np.zeros((height, width, 4), dtype=np.uint8)
    arr[..., 0] = arr[..., 1] = arr[..., 2] = grain
    arr[..., 3] = alpha
    return Image.fromarray(arr, "RGBA")


def drop_shadow(img: Image.Image, offset: tuple[int, int] = (0, 12),
                radius: float = 18, alpha: float = 0.5) -> Image.Image:
    """Shadow layer the size of ``img`` shifted by ``offset`` (clipped)."""
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    silhouette = Image.new("RGBA", img.size, (0, 0, 0, int(255 * alpha)))
    silhouette.putalpha(scale_alpha(img, alpha).getchannel("A"))
    shadow.alpha_composite(gaussian_blur(silhouette, radius), offset)
    return shadow


def reflection(img: Image.Image, height_ratio: float = 0.35,
               alpha: float = 0.35, blur: float = 6) -> Image.Image:
    """Flipped, faded copy of the bottom strip — for water/glass floors."""
    w, h = img.size
    strip_h = max(1, int(h * height_ratio))
    strip = img.crop((0, h - strip_h, w, h)).transpose(Image.FLIP_TOP_BOTTOM)
    return scale_alpha(gaussian_blur(strip.convert("RGBA"), blur), alpha)


def draw_trail(draw: ImageDraw.ImageDraw, points: list[tuple[float, float]],
               color: RGB, alpha: int = 110, width: int = 3) -> None:
    for a, b in zip(points, points[1:]):
        draw.line([a, b], fill=color + (alpha,), width=width)
