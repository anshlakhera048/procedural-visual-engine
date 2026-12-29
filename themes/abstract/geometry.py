"""Abstract Geometry: rotating/morphing symmetric structures, kaleidoscope."""
from __future__ import annotations

import math

from PIL import Image, ImageDraw, ImageFilter

from engine.color import PALETTES, hsv_color, lerp_color
from engine.effects import paste_glow, vignette
from engine.frame_context import AnimationContext
from engine.randomization import jitter, pick_palette
from engine.registry import register
from themes.base import BaseTheme


@register
class GeometryTheme(BaseTheme):
    name = "geometry"
    description = "Rotating morphing polygons, symmetry, kaleidoscope particles"
    aliases = ("abstract",)
    presets = {
        "kaleidoscope": {"mode": "kaleidoscope", "palette": "neon", "symmetry": 8},
        "orbiting_polygons": {"mode": "polygons", "palette": "violet", "symmetry": 6},
        "spirograph": {"mode": "spiro", "palette": "aurora", "symmetry": 5},
        "mono_grid": {"mode": "grid", "palette": "mono", "symmetry": 4},
    }
    default_preset = "kaleidoscope"

    def default_params(self):
        return {"mode": "kaleidoscope", "palette": "neon", "symmetry": 8,
                "speed": 1.0}

    def randomize_params(self, rng, params):
        name, _ = pick_palette(rng)
        return {"palette": name, "symmetry": int(rng.integers(3, 13)),
                "mode": ["kaleidoscope", "polygons", "spiro", "grid"][int(rng.integers(0, 4))],
                "speed": jitter(rng, 1.0, 0.5)}

    def setup(self, context: AnimationContext) -> None:
        p, rng = self.params, context.rng
        w, h = context.width, context.height
        self.palette = PALETTES[p["palette"]]
        self.center = (w / 2, h * 0.44)
        self.bg = Image.new("RGBA", (w, h), (7, 8, 18, 255))
        self.vignette = vignette(w, h, 0.5)
        self.orbiters = [(rng.uniform(0.15, 0.95), rng.uniform(0, 6.28),
                          rng.uniform(0.4, 1.4), int(rng.integers(0, 4)))
                         for _ in range(60)]

    def _polygon(self, d, cx, cy, radius, sides, rotation, color, width, morph=0.0):
        pts = []
        for i in range(sides):
            a = rotation + i * 2 * math.pi / sides
            r = radius * (1 + morph * math.sin(a * 3))
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        d.polygon(pts, outline=color, width=width)
        return pts

    def render_frame(self, frame_index, timestamp, context):
        p, t = self.params, timestamp * self.params["speed"]
        w, h, s = context.width, context.height, context.scale
        cx, cy = self.center
        img = self.bg.copy()
        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow, "RGBA")
        d = ImageDraw.Draw(img, "RGBA")
        hue_shift = (t * 0.03) % 1.0
        if p["mode"] == "grid":
            cell = 90 * s
            for gx in range(int(w / cell) + 1):
                for gy in range(int(h / cell) + 1):
                    x, y = gx * cell + cell / 2, gy * cell + cell / 2
                    dist = math.hypot(x - cx, y - cy) / (w * 0.7)
                    r = cell * 0.32 * (0.5 + 0.5 * math.sin(t * 2 - dist * 6))
                    col = self.palette[(gx + gy) % len(self.palette)]
                    self._polygon(d, x, y, max(2, r), 4, t * 0.6 + dist * 3,
                                  col + (200,), max(1, int(3 * s)))
        else:
            rings = 7
            for i in range(rings):
                k = i / (rings - 1)
                radius = (70 + i * 62) * s * (1 + 0.05 * math.sin(t * 1.4 + i))
                sides = 3 + (i % 6)
                rotation = t * (0.22 if i % 2 else -0.16) + i * 0.35
                morph = 0.16 * math.sin(t * 0.9 + i * 1.3) if p["mode"] != "spiro" else 0.3
                col = lerp_color(self.palette[i % len(self.palette)],
                                 self.palette[(i + 1) % len(self.palette)],
                                 0.5 + 0.5 * math.sin(t + i))
                width = max(1, int((5 - k * 2.5) * s))
                self._polygon(gd, cx, cy, radius, sides, rotation, col + (220,), width, morph)
                if p["mode"] == "kaleidoscope":
                    for m in range(p["symmetry"]):
                        a = m * 2 * math.pi / p["symmetry"] + t * 0.1
                        ox, oy = cx + radius * 0.82 * math.cos(a), cy + radius * 0.82 * math.sin(a)
                        gd.ellipse([ox - 6 * s, oy - 6 * s, ox + 6 * s, oy + 6 * s],
                                   fill=col + (230,))
            if p["mode"] == "spiro":
                pts = []
                R, r_, dd = 300 * s, 113 * s, 170 * s
                for i in range(420):
                    a = i / 420 * math.pi * 14 + t * 0.25
                    x = cx + (R - r_) * math.cos(a) + dd * math.cos((R - r_) / r_ * a)
                    y = cy + (R - r_) * math.sin(a) - dd * math.sin((R - r_) / r_ * a)
                    pts.append((x, y))
                gd.line(pts, fill=hsv_color(hue_shift, 0.65, 1.0) + (200,),
                        width=max(1, int(3 * s)))
            # orbiting particles with symmetry copies
            for radius_k, phase, speed, ci in self.orbiters:
                radius = radius_k * w * 0.46
                a = phase + t * speed * 0.35
                for m in range(max(1, p["symmetry"] // 2)):
                    aa = a + m * 2 * math.pi / max(1, p["symmetry"] // 2)
                    x, y = cx + radius * math.cos(aa), cy + radius * math.sin(aa)
                    gd.ellipse([x - 4 * s, y - 4 * s, x + 4 * s, y + 4 * s],
                               fill=self.palette[ci % len(self.palette)] + (215,))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(7 * s)))
        img.alpha_composite(glow)
        paste_glow(img, self.palette[0], cx, cy, 420 * s, 0.4)
        img.alpha_composite(self.vignette)
        return img.convert("RGB")
