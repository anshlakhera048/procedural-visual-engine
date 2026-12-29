"""Color helpers and curated palettes (RGB tuples, 0-255)."""
from __future__ import annotations

import colorsys

RGB = tuple[int, int, int]
RGBA = tuple[int, int, int, int]

PALETTES: dict[str, list[RGB]] = {
    "neon": [(94, 234, 255), (255, 77, 210), (140, 255, 190), (255, 183, 77)],
    "sunset": [(255, 140, 90), (255, 90, 120), (150, 90, 200), (60, 60, 130)],
    "ocean": [(30, 120, 180), (60, 200, 220), (180, 240, 255), (10, 50, 90)],
    "forest": [(60, 160, 110), (140, 220, 160), (240, 255, 220), (20, 60, 40)],
    "mono": [(220, 230, 245), (150, 170, 195), (90, 110, 135), (30, 40, 60)],
    "ember": [(255, 180, 80), (255, 110, 60), (190, 50, 50), (60, 20, 30)],
    "violet": [(170, 130, 255), (110, 80, 230), (230, 200, 255), (40, 25, 80)],
    "aurora": [(90, 255, 190), (80, 200, 255), (170, 120, 255), (15, 30, 50)],
}


def lerp_color(a: RGB, b: RGB, k: float) -> RGB:
    k = max(0.0, min(1.0, k))
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))  # type: ignore[return-value]


def multi_stop(stops: list[RGB], k: float) -> RGB:
    """Sample a multi-stop gradient at k in [0, 1]."""
    if len(stops) == 1:
        return stops[0]
    k = max(0.0, min(1.0, k)) * (len(stops) - 1)
    i = min(int(k), len(stops) - 2)
    return lerp_color(stops[i], stops[i + 1], k - i)


def scale_color(c: RGB, factor: float) -> RGB:
    return tuple(max(0, min(255, int(v * factor))) for v in c)  # type: ignore[return-value]


def hsv_color(h: float, s: float, v: float) -> RGB:
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, max(0.0, min(1.0, s)), max(0.0, min(1.0, v)))
    return int(r * 255), int(g * 255), int(b * 255)


def with_alpha(c: RGB, alpha: float) -> RGBA:
    return c[0], c[1], c[2], max(0, min(255, int(alpha * 255)))
