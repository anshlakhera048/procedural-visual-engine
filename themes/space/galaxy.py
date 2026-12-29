"""Galaxy theme: spiral galaxy, nebulae, parallax stars, shooting stars, planet."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from engine.color import PALETTES, lerp_color
from engine.effects import paste_glow, vignette
from engine.frame_context import AnimationContext
from engine.randomization import jitter, pick_palette
from engine.registry import register
from themes.base import BaseTheme


@register
class GalaxyTheme(BaseTheme):
    name = "galaxy"
    description = "Spiral galaxy with nebulae, parallax starfield, shooting stars and a planet"
    aliases = ("space",)
    presets = {
        "spiral_galaxy": {"palette": "violet", "arms": 2, "nebula": 0.8},
        "nebula_drift": {"palette": "aurora", "arms": 0, "nebula": 1.4},
        "deep_space": {"palette": "mono", "arms": 2, "nebula": 0.35, "stars": 1.6},
        "ember_galaxy": {"palette": "ember", "arms": 3, "nebula": 1.0},
    }
    default_preset = "spiral_galaxy"

    def default_params(self):
        return {"palette": "violet", "arms": 2, "nebula": 0.8, "stars": 1.0,
                "spin": 1.0}

    def randomize_params(self, rng, params):
        name, _ = pick_palette(rng, ["violet", "aurora", "neon", "ember", "ocean"])
        return {"palette": name, "arms": int(rng.integers(0, 4)),
                "nebula": jitter(rng, 0.9, 0.5), "spin": jitter(rng, 1.0, 0.5)}

    def setup(self, context: AnimationContext) -> None:
        p, rng = self.params, context.rng
        w, h, s = context.width, context.height, context.scale
        palette = PALETTES[p["palette"]]
        self.palette = palette
        self.bg = Image.new("RGBA", (w, h), (3, 4, 12, 255))
        # nebula clouds (static, blurred glow blobs)
        neb = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        for _ in range(int(16 * p["nebula"]) + 2):
            col = palette[int(rng.integers(0, len(palette)))]
            paste_glow(neb, col, rng.uniform(0, w), rng.uniform(0, h),
                       rng.uniform(500, 1300) * s, rng.uniform(0.10, 0.26))
        self.bg.alpha_composite(neb.filter(ImageFilter.GaussianBlur(30 * s)))
        # parallax star layers: (x, y, r, twinkle phase, drift speed)
        self.star_layers = []
        for count, rmax, drift in [(500, 1.4, 2.0), (260, 2.2, 5.0), (90, 3.4, 11.0)]:
            n = int(count * p["stars"] * context.config.particle_density)
            self.star_layers.append((
                rng.uniform(0, w, n), rng.uniform(0, h, n),
                rng.uniform(0.6, rmax, n) * s, rng.uniform(0, 6.28, n), drift * s))
        # spiral galaxy points: radius, base angle, size, color mix
        self.center = (w * rng.uniform(0.42, 0.58), h * rng.uniform(0.36, 0.46))
        self.tilt = rng.uniform(0.42, 0.58)
        n = 2600 if p["arms"] else 0
        if n:
            radius = (rng.random(n) ** 0.55) * w * 0.48
            arm = rng.integers(0, max(1, p["arms"]), n)
            angle = (arm * 2 * math.pi / max(1, p["arms"])
                     + radius / (w * 0.46) * 2.6
                     + rng.normal(0, 0.30 + radius / w * 0.55, n))
            self.galaxy = (radius, angle, rng.uniform(0.8, 3.0, n) * s,
                           rng.random(n))
        else:
            self.galaxy = None
        self.planet = (w * rng.uniform(0.68, 0.84), h * rng.uniform(0.68, 0.82),
                       rng.uniform(90, 150) * s)
        self.shooting = [(rng.uniform(0, 14), rng.uniform(w * 0.1, w * 0.8),
                          rng.uniform(h * 0.05, h * 0.4)) for _ in range(5)]
        self.vignette = vignette(w, h, 0.55)

    def render_frame(self, frame_index, timestamp, context):
        p, t = self.params, timestamp
        w, h, s = context.width, context.height, context.scale
        img = self.bg.copy()
        d = ImageDraw.Draw(img, "RGBA")
        for xs, ys, rs, phases, drift in self.star_layers:
            yy = (ys + drift * t) % h
            for x, y, r, ph in zip(xs, yy, rs, phases):
                a = int(120 + 135 * (0.5 + 0.5 * math.sin(t * 2.4 + ph)))
                d.ellipse([x - r, y - r, x + r, y + r], fill=(235, 242, 255, a))
        if self.galaxy is not None:
            radius, angle, sizes, mix = self.galaxy
            spin = t * 0.045 * p["spin"] * (1.6 - radius / (w * 0.46))
            theta = angle + spin
            cx, cy = self.center
            xs = cx + radius * np.cos(theta)
            ys = cy + radius * np.sin(theta) * self.tilt
            glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow, "RGBA")
            core_col, arm_col = (255, 240, 214), self.palette[0]
            for x, y, sz, m, r in zip(xs, ys, sizes, mix, radius):
                col = lerp_color(core_col, arm_col, min(1.0, r / (w * 0.4)))
                if m > 0.92:
                    col = self.palette[1]
                gd.ellipse([x - sz, y - sz, x + sz, y + sz], fill=col + (210,))
            img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(2.2 * s)))
            img.alpha_composite(glow)
            paste_glow(img, (255, 244, 220), cx, cy, 560 * s, 0.55)
            d = ImageDraw.Draw(img, "RGBA")
        # planet with ring + terminator shading
        px, py, pr = self.planet
        paste_glow(img, self.palette[0], px, py, pr * 4.4, 0.35)
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([px - pr * 1.7, py - pr * 0.42, px + pr * 1.7, py + pr * 0.42],
                  outline=self.palette[2] + (150,), width=max(1, int(7 * s)))
        d.ellipse([px - pr, py - pr, px + pr, py + pr],
                  fill=lerp_color(self.palette[3], self.palette[0], 0.55) + (255,))
        # night side: offset shadow disc clipped to the planet
        shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(shadow).ellipse(
            [px - pr * 0.15, py - pr, px + pr * 1.85, py + pr],
            fill=(4, 6, 16, 190))
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).ellipse([px - pr, py - pr, px + pr, py + pr], fill=255)
        shadow.putalpha(Image.composite(shadow.getchannel("A"),
                                        Image.new("L", (w, h), 0), mask))
        img.alpha_composite(shadow)
        d = ImageDraw.Draw(img, "RGBA")
        d.arc([px - pr * 1.7, py - pr * 0.42, px + pr * 1.7, py + pr * 0.42],
              start=15, end=165, fill=self.palette[2] + (220,), width=max(1, int(7 * s)))
        # shooting stars (brief, periodic)
        for start, sx, sy in self.shooting:
            age = (t - start) % 15.0
            if age < 0.9:
                k = age / 0.9
                x, y = sx + k * 520 * s, sy + k * 300 * s
                for i in range(14):
                    back = i / 14
                    d.ellipse([x - back * 190 * s, y - back * 110 * s,
                               x - back * 190 * s + 4 * s, y - back * 110 * s + 4 * s],
                              fill=(255, 255, 255, int(230 * (1 - back) * (1 - k))))
        img.alpha_composite(self.vignette)
        return img.convert("RGB")
