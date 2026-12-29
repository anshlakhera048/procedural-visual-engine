"""Rain theme: cinematic layered rainfall with depth, presets, reflections."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from engine.color import PALETTES, lerp_color
from engine.effects import paste_glow, vignette
from engine.frame_context import AnimationContext
from engine.gradients import linear_gradient
from engine.particles import ParticleField
from engine.randomization import jitter, pick_palette
from engine.registry import register
from engine.timeline import fade_envelope
from themes.base import BaseTheme


@register
class RainTheme(BaseTheme):
    name = "rain"
    description = "Cinematic rain: layered streaks, depth, glow, puddle/window variants"
    presets = {
        "light_rain": {"intensity": 0.45, "speed": 0.8, "slant": 0.06},
        "heavy_rain": {"intensity": 1.6, "speed": 1.25, "slant": 0.14},
        "monsoon": {"intensity": 2.4, "speed": 1.5, "slant": 0.30, "darkness": 0.75},
        "neon_rain": {"intensity": 1.1, "speed": 1.1, "slant": 0.10, "neon": True},
        "rain_on_window": {"intensity": 0.7, "speed": 0.55, "window": True},
        "minimalist_rain": {"intensity": 0.35, "speed": 0.9, "slant": 0.03, "minimal": True},
    }
    default_preset = "heavy_rain"

    def default_params(self):
        return {"intensity": 1.0, "speed": 1.0, "slant": 0.12, "darkness": 1.0,
                "neon": False, "window": False, "minimal": False, "palette": "ocean"}

    def randomize_params(self, rng, params):
        name, _ = pick_palette(rng, ["ocean", "neon", "violet", "mono", "aurora"])
        return {"intensity": jitter(rng, params["intensity"], 0.5),
                "speed": jitter(rng, params["speed"], 0.3),
                "slant": float(rng.uniform(-0.05, 0.35)),
                "palette": name, "neon": bool(rng.random() < 0.3)}

    def setup(self, context: AnimationContext) -> None:
        p, rng = self.params, context.rng
        w, h, s = context.width, context.height, context.scale
        palette = PALETTES[p["palette"]]
        top = lerp_color((6, 10, 20), palette[3], 0.35)
        mid = lerp_color((14, 24, 42), palette[0], 0.25)
        bot = lerp_color((8, 14, 26), palette[3], 0.2)
        if p["neon"]:
            top, mid, bot = (10, 6, 26), (26, 12, 48), (8, 8, 30)
        d = p["darkness"]
        stops = [tuple(int(c * d) for c in col) for col in (top, mid, bot)]
        self.bg = linear_gradient(w, h, stops)  # type: ignore[arg-type]
        # distant city glow + silhouettes (skipped for minimalist)
        self.lights = []
        if not p["minimal"]:
            glow_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            for _ in range(7):
                lx, ly = rng.uniform(0, w), rng.uniform(h * 0.45, h * 0.8)
                col = palette[int(rng.integers(0, 3))] if p["neon"] else (255, 190, 110)
                paste_glow(glow_layer, col, lx, ly, rng.uniform(220, 520) * s, 0.30)
                self.lights.append((lx, ly, col))
            self.bg.alpha_composite(glow_layer)
            sil = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            sd = ImageDraw.Draw(sil)
            x = 0.0
            while x < w:
                bw = rng.uniform(60, 170) * s
                bh = rng.uniform(h * 0.10, h * 0.30)
                sd.rectangle([x, h * 0.86 - bh, x + bw, h * 0.86], fill=(5, 8, 14, 210))
                for _ in range(int(bw * bh / (2600 * s * s)) + 2):
                    wx = x + rng.uniform(2, max(3.0, bw - 6))
                    wy = h * 0.86 - rng.uniform(4, max(5.0, bh - 6))
                    sd.rectangle([wx, wy, wx + 5 * s, wy + 7 * s],
                                 fill=(255, 205, 130, int(rng.uniform(60, 190))))
                x += bw + rng.uniform(4, 26) * s
            self.bg.alpha_composite(sil.filter(ImageFilter.GaussianBlur(2 * s)))
        if p["window"]:
            self.bg = self.bg.filter(ImageFilter.GaussianBlur(10 * s))
        self.vignette = vignette(w, h, 0.5)
        # three depth layers of rain
        density = context.config.particle_density * p["intensity"]
        self.layers = []
        for count, speed, size, alpha in [(900, 620, 1.0, 70), (600, 980, 1.6, 120),
                                          (320, 1450, 2.4, 185)]:
            field = ParticleField(
                count=max(10, int(count * density * s)), width=w, height=h, rng=rng,
                speed_range=(speed * 0.8 * p["speed"] * s, speed * 1.2 * p["speed"] * s),
                drift_range=(p["slant"] * speed * 0.9 * s, p["slant"] * speed * 1.1 * s),
                size_range=(size * s, size * 1.5 * s))
            self.layers.append((field, alpha))
        # splash points on the ground line
        self.splashes = [(rng.uniform(0, w), rng.uniform(h * 0.865, h * 0.985),
                          rng.uniform(0, 1)) for _ in range(int(90 * density))]
        # window droplets
        self.droplets = [(rng.uniform(0, w), rng.uniform(0, h),
                          rng.uniform(2, 9) * s, rng.uniform(4, 40) * s,
                          rng.uniform(0, 1)) for _ in range(260)] if p["window"] else []
        self.rain_color = (170, 220, 255) if not p["neon"] else (255, 160, 240)

    def render_frame(self, frame_index, timestamp, context):
        p, t = self.params, timestamp
        w, h, s = context.width, context.height, context.scale
        img = self.bg.copy()
        d = ImageDraw.Draw(img, "RGBA")
        # puddle sheen + ripples
        if not p["minimal"] and not p["window"]:
            d.rectangle([0, h * 0.86, w, h], fill=(16, 28, 46, 120))
            for lx, ly, col in self.lights:
                paste_glow(img, col, lx, h * 0.93, 300 * s, 0.16)
            d = ImageDraw.Draw(img, "RGBA")
            for x, y, phase in self.splashes:
                k = (t * 1.6 + phase) % 1.0
                r = (3 + 16 * k) * s
                d.ellipse([x - r, y - r * 0.32, x + r, y + r * 0.32],
                          outline=(180, 220, 255, int(120 * (1 - k))), width=max(1, int(2 * s)))
        # rain streaks, far to near
        slant = p["slant"]
        for field, alpha in self.layers:
            xs, ys = field.positions_at(t)
            lengths = field.speed * 0.035
            for x, y, ln, sz in zip(xs, ys, lengths, field.size):
                d.line([x, y, x - slant * ln, y - ln],
                       fill=self.rain_color + (alpha,), width=max(1, int(sz)))
        # window droplets sliding down glass
        for x, y0, r, speed, phase in self.droplets:
            y = (y0 + speed * t * (0.4 + phase)) % h
            d.ellipse([x - r, y - r * 1.25, x + r, y + r * 1.25],
                      fill=(200, 230, 255, 90), outline=(230, 245, 255, 150))
            d.ellipse([x - r * 0.35, y - r * 0.6, x + r * 0.1, y - r * 0.15],
                      fill=(255, 255, 255, 170))
        # occasional lightning wash for monsoon/heavy
        if p["intensity"] > 1.4:
            flash = max(0.0, math.sin(t * 0.9 + 2.0)) ** 24
            if flash > 0.02:
                wash = Image.new("RGBA", (w, h), (210, 225, 255, int(70 * flash)))
                img.alpha_composite(wash)
        img.alpha_composite(self.vignette)
        return img.convert("RGB")
