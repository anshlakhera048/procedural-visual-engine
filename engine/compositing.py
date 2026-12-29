"""Layer compositing: alpha, additive, screen blending, masking."""
from __future__ import annotations

import numpy as np
from PIL import Image


def _arr(img: Image.Image) -> np.ndarray:
    return np.asarray(img.convert("RGBA"), dtype=np.float32) / 255.0


def _img(arr: np.ndarray) -> Image.Image:
    return Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGBA")


def alpha_composite(base: Image.Image, layer: Image.Image,
                    xy: tuple[int, int] = (0, 0)) -> Image.Image:
    out = base.convert("RGBA").copy()
    out.alpha_composite(layer.convert("RGBA"), xy)
    return out


def additive_blend(base: Image.Image, layer: Image.Image) -> Image.Image:
    """Light adds up (glows, stars, neon). Same-size layers."""
    a, b = _arr(base), _arr(layer)
    rgb = a[..., :3] + b[..., :3] * b[..., 3:4]
    return _img(np.dstack([rgb, np.maximum(a[..., 3], b[..., 3])]))


def screen_blend(base: Image.Image, layer: Image.Image) -> Image.Image:
    a, b = _arr(base), _arr(layer)
    rgb = 1 - (1 - a[..., :3]) * (1 - b[..., :3] * b[..., 3:4])
    return _img(np.dstack([rgb, np.maximum(a[..., 3], b[..., 3])]))


def apply_mask(img: Image.Image, mask: Image.Image) -> Image.Image:
    out = img.convert("RGBA").copy()
    a = np.asarray(out.getchannel("A"), dtype=np.float32)
    m = np.asarray(mask.convert("L"), dtype=np.float32) / 255.0
    out.putalpha(Image.fromarray((a * m).astype(np.uint8)))
    return out


def scale_alpha(img: Image.Image, factor: float) -> Image.Image:
    if factor >= 0.999:
        return img
    out = img.convert("RGBA").copy()
    out.putalpha(out.getchannel("A").point(lambda v: int(v * max(0.0, factor))))
    return out
