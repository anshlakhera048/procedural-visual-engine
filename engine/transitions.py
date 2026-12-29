"""Scene transitions between two frames."""
from __future__ import annotations

from PIL import Image

from .timeline import clamp, smoothstep


def crossfade(a: Image.Image, b: Image.Image, k: float) -> Image.Image:
    return Image.blend(a.convert("RGBA"), b.convert("RGBA"), clamp(k))


def fade_to_color(img: Image.Image, color: tuple[int, int, int], k: float) -> Image.Image:
    solid = Image.new("RGBA", img.size, color + (255,))
    return crossfade(img, solid, smoothstep(k))


def slide(a: Image.Image, b: Image.Image, k: float, direction: str = "left") -> Image.Image:
    w, h = a.size
    out = Image.new("RGBA", (w, h))
    dx = int(w * smoothstep(k)) * (1 if direction == "left" else -1)
    out.alpha_composite(a.convert("RGBA"), (-dx, 0))
    out.alpha_composite(b.convert("RGBA"), (w - dx if direction == "left" else -w - dx, 0))
    return out
