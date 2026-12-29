"""Typography + ASCII rendering utilities. Optional, theme-specific."""
from __future__ import annotations

import os
import textwrap
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from .color import RGBA

_WIN = os.environ.get("WINDIR", r"C:\Windows") + r"\Fonts"
_CANDIDATES = {
    "mono": [f"{_WIN}\\consola.ttf", f"{_WIN}\\cour.ttf",
             "/System/Library/Fonts/Menlo.ttc",
             "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"],
    "mono_bold": [f"{_WIN}\\consolab.ttf", f"{_WIN}\\courbd.ttf",
                  "/System/Library/Fonts/Menlo.ttc",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"],
    "sans": [f"{_WIN}\\segoeui.ttf", f"{_WIN}\\arial.ttf",
             "/System/Library/Fonts/Helvetica.ttc",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"],
    "sans_bold": [f"{_WIN}\\segoeuib.ttf", f"{_WIN}\\arialbd.ttf",
                  "/System/Library/Fonts/Helvetica.ttc",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
}


def find_font(kind: str = "mono") -> str | None:
    for path in _CANDIDATES.get(kind, _CANDIDATES["mono"]):
        if os.path.exists(path):
            return path
    return None


@lru_cache(maxsize=128)
def get_font(kind: str, size: int) -> ImageFont.ImageFont:
    path = find_font(kind)
    if path is None:
        return ImageFont.load_default()
    return ImageFont.truetype(path, max(8, int(size)))


def draw_text(draw: ImageDraw.ImageDraw, xy: tuple[float, float], text: str,
              kind: str = "sans", size: int = 32,
              fill: RGBA = (255, 255, 255, 255), align: str = "left",
              stroke_width: int = 0, stroke_fill: RGBA | None = None,
              shadow: bool = False, letter_spacing: int = 0) -> tuple[float, float]:
    """Draw text with alignment/shadow/stroke. Returns (width, height)."""
    font = get_font(kind, size)
    if letter_spacing:
        width = sum(draw.textlength(ch, font=font) + letter_spacing for ch in text)
    else:
        width = draw.textlength(text, font=font)
    x, y = xy
    if align == "center":
        x -= width / 2
    elif align == "right":
        x -= width
    if shadow:
        draw.text((x + 2, y + 3), text, font=font, fill=(0, 0, 0, fill[3] // 2))
    if letter_spacing:
        cx = x
        for ch in text:
            draw.text((cx, y), ch, font=font, fill=fill,
                      stroke_width=stroke_width, stroke_fill=stroke_fill)
            cx += draw.textlength(ch, font=font) + letter_spacing
    else:
        draw.text((x, y), text, font=font, fill=fill,
                  stroke_width=stroke_width, stroke_fill=stroke_fill)
    return width, size


def draw_wrapped(draw: ImageDraw.ImageDraw, xy: tuple[float, float], text: str,
                 max_chars: int = 40, line_height: float = 1.35, **kw) -> float:
    """Word-wrapped block. Returns total height drawn."""
    y = xy[1]
    for line in textwrap.wrap(text, width=max_chars) or [""]:
        _, h = draw_text(draw, (xy[0], y), line, **kw)
        y += h * line_height
    return y - xy[1]


ASCII_RAMP = " .:-=+*#%@"


def ascii_art(img: Image.Image, cols: int = 80) -> str:
    """Convert an image to ASCII text (terminal/matrix aesthetics)."""
    w, h = img.size
    rows = max(1, int(cols * h / w * 0.5))
    small = img.convert("L").resize((cols, rows))
    import numpy as np
    px = np.asarray(small).flatten().tolist()
    lines = []
    for r in range(rows):
        lines.append("".join(ASCII_RAMP[min(len(ASCII_RAMP) - 1,
                                            px[r * cols + c] * len(ASCII_RAMP) // 256)]
                             for c in range(cols)))
    return "\n".join(lines)


def draw_ascii_rain(draw: ImageDraw.ImageDraw, width: int, height: int,
                    t: float, columns: int = 36, size: int = 22,
                    color: RGBA = (90, 255, 160, 200), seed: int = 7) -> None:
    """Matrix-style falling glyph columns. Deterministic in t."""
    import random
    rng = random.Random(seed)
    glyphs = "01<>{}[]#$%&*+=/\\|"
    col_w = width / columns
    for c in range(columns):
        speed = rng.uniform(120, 340)
        offset = rng.uniform(0, height)
        length = rng.randint(6, 16)
        head_y = (offset + speed * t) % (height + length * size)
        for i in range(length):
            y = head_y - i * size
            if 0 <= y < height:
                ch = glyphs[(c * 7 + i * 13 + int(t * 8)) % len(glyphs)]
                alpha = int(color[3] * (1 - i / length))
                draw.text((c * col_w, y), ch, font=get_font("mono", size),
                          fill=color[:3] + (alpha,))
