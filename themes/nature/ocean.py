"""Ocean theme: layered sine waves, foam, sun/moon reflection path."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from engine.color import lerp_color
from engine.effects import paste_glow
from engine.frame_context import AnimationContext
from engine.gradients import linear_gradient
from engine.randomization import jitter
from engine.registry import register
from themes.base import BaseTheme

SEAS = {
    "calm_day": {"sky": [(70, 150, 225), (170, 220, 250)], "sea": (28, 110, 175),
                 "foam": (240, 250, 255), "sun": (255, 248, 215), "amp": 0.7, "speed": 0.8},
    "sunset_sea": {"sky": [(45, 45, 105), (255, 150, 95)], "sea": (32, 70, 130),
                   "foam": (255, 220, 200), "sun": (255, 180, 110), "amp": 1.0, "speed": 1.0},
    "storm_sea": {"sky": [(40, 52, 72), (105, 125, 145)], "sea": (22, 58, 88),
                  "foam": (225, 240, 248), "sun": (200, 215, 228), "amp": 1.9, "speed": 1.7},
    "moonlit_sea": {"sky": [(6, 12, 34), (34, 54, 96)], "sea": (14, 42, 84),
                    "foam": (205, 228, 250), "sun": (235, 245, 255), "amp": 0.85, "speed": 0.9},
}


@register
class OceanTheme(BaseTheme):
    name = "ocean"
    description = "Layered ocean waves with foam and a sun/moon reflection path"
    aliases = ("waves", "sea")
    presets = {name: {"sea": name} for name in SEAS}
    default_preset = "sunset_sea"

    def default_params(self):
        return {"sea": "sunset_sea", "amp": 1.0, "speed": 1.0}

    def randomize_params(self, rng, params):
        return {"sea": list(SEAS)[int(rng.integers(0, len(SEAS)))],
                "amp": jitter(rng, 1.0, 0.4), "speed": jitter(rng, 1.0, 0.4)}

    def setup(self, context: AnimationContext) -> None:
        p, rng = self.params, context.rng
        w, h, s = context.width, context.height, context.scale
        sea = SEAS[p["sea"]]
        self.sea = sea
        self.horizon = h * 0.42
        self.sky = linear_gradient(w, int(self.horizon) + 2, sea["sky"])
        self.sun_x = rng.uniform(w * 0.3, w * 0.7)
        self.wave_layers = []
        for i in range(7):
            depth = i / 6
            self.wave_layers.append({
                "base_y": self.horizon + (h - self.horizon) * (depth ** 1.6) * 0.92,
                "amp": (7 + 52 * depth) * s * sea["amp"] * p["amp"],
                "freq": rng.uniform(0.006, 0.013) / max(s, 0.2) * (1.4 - depth * 0.6),
                "speed": rng.uniform(0.5, 1.1) * sea["speed"] * p["speed"] * (0.6 + depth),
                "phase": rng.uniform(0, 6.28),
                "color": lerp_color(lerp_color(sea["sea"], sea["sky"][1], 0.45),
                                    sea["sea"], depth),
                "alpha": int(150 + 105 * depth),
            })
        self.sparkles = [(rng.uniform(0, w), rng.uniform(0, 1), rng.uniform(0, 6.28))
                         for _ in range(240)]
        self.stars = [(rng.uniform(0, w), rng.uniform(0, self.horizon * 0.8),
                       rng.uniform(0.8, 2.0) * s) for _ in range(140)] \
            if p["sea"] == "moonlit_sea" else []

    def _wave_y(self, layer, xs, t):
        return (layer["base_y"]
                + np.sin(xs * layer["freq"] + t * layer["speed"] + layer["phase"]) * layer["amp"]
                + np.sin(xs * layer["freq"] * 2.7 - t * layer["speed"] * 1.6) * layer["amp"] * 0.35)

    def render_frame(self, frame_index, timestamp, context):
        t, w, h, s = timestamp, context.width, context.height, context.scale
        img = Image.new("RGBA", (w, h), self.sea["sea"] + (255,))
        img.alpha_composite(self.sky, (0, 0))
        d = ImageDraw.Draw(img, "RGBA")
        for x, y, r in self.stars:
            tw = 0.5 + 0.5 * math.sin(t * 2 + x)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(190 * tw)))
        sun_y = self.horizon - 46 * s
        paste_glow(img, self.sea["sun"], self.sun_x, sun_y, 760 * s, 0.85)
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([self.sun_x - 58 * s, sun_y - 58 * s,
                   self.sun_x + 58 * s, sun_y + 58 * s], fill=self.sea["sun"] + (255,))
        xs = np.linspace(0, w, max(60, w // 6))
        for layer in self.wave_layers:
            ys = self._wave_y(layer, xs, t)
            pts = [(float(x), float(y)) for x, y in zip(xs, ys)]
            d.polygon(pts + [(w, h), (0, h)], fill=layer["color"] + (layer["alpha"],))
            # foam crest where the wave peaks
            crest = np.gradient(ys)
            for (x, y), g in zip(pts, crest):
                if abs(g) < 0.35 and y < layer["base_y"] - layer["amp"] * 0.55:
                    d.ellipse([x - 7 * s, y - 3 * s, x + 7 * s, y + 3 * s],
                              fill=self.sea["foam"] + (150,))
        # sun reflection path: shimmering dashes under the sun
        for i in range(46):
            k = i / 46
            y = self.horizon + 14 * s + k * (h - self.horizon) * 0.9
            spread = (30 + 260 * k) * s
            wobble = math.sin(t * 2.2 + i * 1.7) * spread * 0.35
            length = (14 + 90 * k) * s * (0.6 + 0.4 * math.sin(t * 3 + i * 2.3))
            alpha = int(200 * (1 - k * 0.75))
            d.line([self.sun_x + wobble - length / 2, y,
                    self.sun_x + wobble + length / 2, y],
                   fill=self.sea["sun"] + (alpha,), width=max(1, int((2 + 5 * k) * s)))
        for x, k, phase in self.sparkles:
            y = self.horizon + k * (h - self.horizon)
            a = int(120 * max(0.0, math.sin(t * 2.6 + phase)) ** 3)
            if a > 8:
                d.ellipse([x - 3 * s, y - 1.5 * s, x + 3 * s, y + 1.5 * s],
                          fill=(255, 255, 255, a))
        return img.convert("RGB")
