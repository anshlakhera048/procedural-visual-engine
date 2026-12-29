"""Relaxing Ambient: slow gradients, glowing orbs, floating dust. Seamless."""
from __future__ import annotations

import math

from PIL import Image, ImageDraw, ImageFilter

from engine.color import PALETTES, lerp_color
from engine.effects import paste_glow, vignette
from engine.frame_context import AnimationContext
from engine.gradients import linear_gradient
from engine.particles import ParticleField
from engine.randomization import jitter, pick_palette
from engine.registry import register
from themes.base import BaseTheme


@register
class AmbientTheme(BaseTheme):
    name = "ambient"
    description = "Relaxing ambient visuals: breathing orbs, slow gradients, floating dust"
    aliases = ("relaxing", "calm")
    presets = {
        "deep_calm": {"palette": "violet", "orbs": 5, "tempo": 0.7},
        "aurora_breath": {"palette": "aurora", "orbs": 7, "tempo": 0.9},
        "warm_dusk": {"palette": "sunset", "orbs": 5, "tempo": 0.8},
        "ocean_mind": {"palette": "ocean", "orbs": 6, "tempo": 0.75},
    }
    default_preset = "deep_calm"

    def default_params(self):
        return {"palette": "violet", "orbs": 5, "tempo": 0.8}

    def randomize_params(self, rng, params):
        name, _ = pick_palette(rng, ["violet", "aurora", "sunset", "ocean", "forest"])
        return {"palette": name, "orbs": int(rng.integers(3, 9)),
                "tempo": jitter(rng, 0.8, 0.35)}

    def setup(self, context: AnimationContext) -> None:
        p, rng = self.params, context.rng
        w, h, s = context.width, context.height, context.scale
        self.palette = PALETTES[p["palette"]]
        dark = lerp_color((6, 8, 20), self.palette[3], 0.45)
        mid = lerp_color((14, 18, 40), self.palette[1], 0.30)
        self.bg = linear_gradient(w, h, [dark, mid, dark])
        self.orbs = []
        for i in range(p["orbs"]):
            self.orbs.append({
                "x": rng.uniform(w * 0.15, w * 0.85),
                "y": rng.uniform(h * 0.15, h * 0.85),
                "r": rng.uniform(150, 380) * s,
                "color": self.palette[i % len(self.palette)],
                "phase": rng.uniform(0, 6.28),
                "drift": rng.uniform(18, 46) * s,
                "period": rng.uniform(9, 16),
            })
        self.dust = ParticleField(
            count=int(150 * context.config.particle_density), width=w, height=h,
            rng=rng, speed_range=(-16 * s, -5 * s),  # floats upward
            drift_range=(-8 * s, 8 * s), size_range=(1.0 * s, 3.2 * s),
            sway_amplitude=30 * s, sway_frequency=0.08)
        self.vignette = vignette(w, h, 0.45)

    def render_frame(self, frame_index, timestamp, context):
        p, t = self.params, timestamp * self.params["tempo"]
        w, h, s = context.width, context.height, context.scale
        img = self.bg.copy()
        # breathing orbs on slow Lissajous paths (seamless over long periods)
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        for orb in self.orbs:
            k = 2 * math.pi * t / orb["period"] + orb["phase"]
            x = orb["x"] + orb["drift"] * math.sin(k)
            y = orb["y"] + orb["drift"] * 0.7 * math.cos(k * 0.83)
            breath = 0.82 + 0.18 * math.sin(k * 1.0)
            paste_glow(layer, orb["color"], x, y, orb["r"] * 2 * breath, 0.42)
        img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(24 * s)))
        img.alpha_composite(layer)
        # gentle concentric breath ring at centre
        d = ImageDraw.Draw(img, "RGBA")
        cx, cy = w / 2, h * 0.46
        for i in range(3):
            k = ((t / 8.0) + i / 3) % 1.0
            r = (60 + k * 340) * s
            d.ellipse([cx - r, cy - r, cx + r, cy + r],
                      outline=self.palette[0] + (int(90 * (1 - k)),),
                      width=max(1, int(3 * s)))
        xs, ys = self.dust.positions_at(t)
        for x, y, sz, phase in zip(xs, ys, self.dust.size, self.dust.phase):
            a = int(45 + 55 * (0.5 + 0.5 * math.sin(t * 1.2 + phase)))
            d.ellipse([x - sz, y - sz, x + sz, y + sz],
                      fill=(240, 246, 255, a))
        img.alpha_composite(self.vignette)
        return img.convert("RGB")
