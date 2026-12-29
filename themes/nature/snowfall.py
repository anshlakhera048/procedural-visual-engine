"""Snowfall theme: depth-layered flakes, gusting wind, ground accumulation."""
from __future__ import annotations

import math

from PIL import Image, ImageDraw, ImageFilter

from engine.effects import paste_glow, vignette
from engine.frame_context import AnimationContext
from engine.gradients import linear_gradient
from engine.particles import ParticleField
from engine.randomization import jitter
from engine.registry import register
from themes.base import BaseTheme


@register
class SnowfallTheme(BaseTheme):
    name = "snowfall"
    description = "Layered snowfall with wind gusts, bokeh flakes and accumulating ground"
    aliases = ("snow",)
    presets = {
        "gentle_snow": {"intensity": 0.6, "wind": 18, "night": False},
        "blizzard": {"intensity": 2.2, "wind": 130, "night": False},
        "night_snow": {"intensity": 1.0, "wind": 30, "night": True},
        "golden_snow": {"intensity": 0.9, "wind": 24, "night": False, "golden": True},
    }
    default_preset = "night_snow"

    def default_params(self):
        return {"intensity": 1.0, "wind": 30.0, "night": True, "golden": False}

    def randomize_params(self, rng, params):
        return {"intensity": jitter(rng, 1.0, 0.6),
                "wind": float(rng.uniform(-60, 90)),
                "night": bool(rng.random() < 0.6)}

    def setup(self, context: AnimationContext) -> None:
        p, rng = self.params, context.rng
        w, h, s = context.width, context.height, context.scale
        if p["night"]:
            stops = [(8, 14, 34), (22, 34, 66), (44, 60, 96)]
        elif p["golden"]:
            stops = [(70, 80, 130), (190, 140, 140), (255, 205, 160)]
        else:
            stops = [(120, 150, 195), (175, 200, 230), (225, 238, 250)]
        self.bg = linear_gradient(w, h, stops)
        if p["night"]:
            d = ImageDraw.Draw(self.bg, "RGBA")
            for _ in range(160):
                x, y = rng.uniform(0, w), rng.uniform(0, h * 0.6)
                r = rng.uniform(0.8, 2.2) * s
                d.ellipse([x - r, y - r, x + r, y + r],
                          fill=(255, 255, 255, int(rng.uniform(60, 200))))
            paste_glow(self.bg, (220, 235, 255), w * 0.78, h * 0.14, 420 * s, 0.8)
            d = ImageDraw.Draw(self.bg, "RGBA")
            d.ellipse([w * 0.78 - 52 * s, h * 0.14 - 52 * s,
                       w * 0.78 + 52 * s, h * 0.14 + 52 * s], fill=(238, 246, 255, 255))
        # pine silhouettes
        sil = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sil)
        tree_col = (10, 22, 34, 235) if p["night"] else (40, 70, 80, 220)
        for _ in range(14):
            x = rng.uniform(-40, w)
            th = rng.uniform(h * 0.14, h * 0.30)
            base = h * rng.uniform(0.84, 0.92)
            for i in range(4):
                ww = th * 0.34 * (1 - i * 0.2)
                yy = base - th * i / 4
                sd.polygon([(x - ww / 2, yy), (x + ww / 2, yy), (x, yy - th / 3)],
                           fill=tree_col)
        self.bg.alpha_composite(sil.filter(ImageFilter.GaussianBlur(1.5 * s)))
        self.vignette = vignette(w, h, 0.4)
        density = context.config.particle_density * p["intensity"]
        self.layers = []
        for count, speed, size, alpha in [(700, 55, 1.6, 110), (450, 105, 2.8, 175),
                                          (200, 175, 5.0, 235)]:
            field = ParticleField(
                count=max(10, int(count * density * s)), width=w, height=h, rng=rng,
                speed_range=(speed * 0.7 * s, speed * 1.3 * s),
                drift_range=((p["wind"] - 14) * s, (p["wind"] + 14) * s),
                size_range=(size * 0.6 * s, size * 1.3 * s),
                sway_amplitude=26 * s, sway_frequency=0.22)
            self.layers.append((field, alpha))

    def render_frame(self, frame_index, timestamp, context):
        p, t = self.params, timestamp
        w, h, s = context.width, context.height, context.scale
        img = self.bg.copy()
        d = ImageDraw.Draw(img, "RGBA")
        # accumulating snow ground (grows over the clip)
        grow = min(1.0, t / max(context.duration, 1)) * 26 * s
        ground_y = h * 0.90 - grow
        d.ellipse([-w * 0.2, ground_y, w * 1.2, h * 1.12],
                  fill=(232, 242, 252, 255) if not p["night"] else (205, 222, 242, 255))
        gust = math.sin(t * 0.45) * 34 * s  # shared wind gust offset
        for field, alpha in self.layers:
            xs, ys = field.positions_at(t)
            for x, y, sz, depth in zip(xs, ys, field.size, field.depth):
                xx = (x + gust * depth) % w
                d.ellipse([xx - sz, y - sz, xx + sz, y + sz],
                          fill=(255, 255, 255, alpha))
        # a few large out-of-focus foreground flakes
        fg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fg)
        for i in range(14):
            x = (i * 173.3 + t * (26 + i * 3) * s) % (w + 120) - 60
            y = (i * 291.7 + t * (60 + i * 7) * s) % (h + 120) - 60
            r = (16 + (i % 4) * 9) * s
            fd.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 46))
        img.alpha_composite(fg.filter(ImageFilter.GaussianBlur(9 * s)))
        img.alpha_composite(self.vignette)
        return img.convert("RGB")
