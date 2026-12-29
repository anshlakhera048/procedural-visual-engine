"""Clouds theme: layered drifting cloud sprites with parallax and palettes."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from engine.color import lerp_color
from engine.effects import paste_glow, scale_alpha
from engine.frame_context import AnimationContext
from engine.gradients import linear_gradient
from engine.randomization import jitter
from engine.registry import register
from themes.base import BaseTheme

SKIES = {
    "sunrise": {"stops": [(42, 52, 110), (190, 110, 130), (255, 180, 120)],
                "cloud": (255, 214, 196), "shadow": (120, 90, 140), "sun": (255, 200, 130)},
    "sunset": {"stops": [(30, 30, 80), (150, 70, 110), (255, 140, 90)],
               "cloud": (255, 190, 170), "shadow": (90, 60, 110), "sun": (255, 170, 100)},
    "day": {"stops": [(60, 140, 230), (130, 190, 245), (210, 235, 255)],
            "cloud": (255, 255, 255), "shadow": (170, 200, 235), "sun": (255, 250, 220)},
    "overcast": {"stops": [(70, 82, 100), (120, 132, 148), (165, 175, 188)],
                 "cloud": (205, 212, 220), "shadow": (105, 115, 130), "sun": (220, 225, 230)},
    "dusk": {"stops": [(18, 22, 58), (70, 60, 120), (150, 100, 150)],
             "cloud": (190, 170, 215), "shadow": (60, 52, 100), "sun": (255, 190, 150)},
}


def _cloud_sprite(rng, width, cloud_color, shadow_color):
    """One volumetric-looking cloud: blurred puffs, lit top, shaded base."""
    height = int(width * 0.42)
    img = Image.new("RGBA", (int(width), height), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for _ in range(26):
        cx = rng.normal(width / 2, width * 0.20)
        cy = rng.normal(height * 0.55, height * 0.16)
        r = rng.uniform(width * 0.10, width * 0.24)
        shade = lerp_color(shadow_color, cloud_color, float(rng.uniform(0.25, 1.0)))
        d.ellipse([cx - r, cy - r * 0.62, cx + r, cy + r * 0.62],
                  fill=shade + (int(rng.uniform(90, 170)),))
    img = img.filter(ImageFilter.GaussianBlur(width * 0.035))
    # brighten the top edge (sunlit rim)
    rim = Image.new("RGBA", img.size, (0, 0, 0, 0))
    rd = ImageDraw.Draw(rim)
    rd.ellipse([width * 0.18, height * 0.05, width * 0.82, height * 0.55],
               fill=cloud_color + (70,))
    img.alpha_composite(rim.filter(ImageFilter.GaussianBlur(width * 0.06)))
    # radial falloff so sprite edges never show as rectangles
    yy, xx = np.mgrid[0:height, 0:int(width)]
    d = np.sqrt(((xx - width / 2) / (width * 0.5)) ** 2
                + ((yy - height / 2) / (height * 0.5)) ** 2)
    falloff = np.clip(1.15 - d, 0, 1) ** 1.5
    alpha = np.asarray(img.getchannel("A"), dtype=np.float32) * falloff
    img.putalpha(Image.fromarray(alpha.astype(np.uint8)))
    return img


@register
class CloudsTheme(BaseTheme):
    name = "clouds"
    description = "Layered drifting clouds with parallax: sunrise, sunset, day, overcast, dusk"
    presets = {name: {"sky": name} for name in SKIES}
    presets["storm_clouds"] = {"sky": "overcast", "density": 1.8, "speed": 1.8, "dark": 0.7}
    default_preset = "sunset"

    def default_params(self):
        return {"sky": "sunset", "density": 1.0, "speed": 1.0, "dark": 1.0}

    def randomize_params(self, rng, params):
        return {"sky": list(SKIES)[int(rng.integers(0, len(SKIES)))],
                "density": jitter(rng, 1.0, 0.5), "speed": jitter(rng, 1.0, 0.5)}

    def setup(self, context: AnimationContext) -> None:
        p, rng = self.params, context.rng
        w, h, s = context.width, context.height, context.scale
        sky = SKIES[p["sky"]]
        stops = [tuple(int(c * p["dark"]) for c in col) for col in sky["stops"]]
        self.bg = linear_gradient(w, h, stops)  # type: ignore[arg-type]
        self.sun_pos = (rng.uniform(w * 0.25, w * 0.75), h * rng.uniform(0.55, 0.78))
        self.sun_color = sky["sun"]
        self.clouds = []  # (sprite, x0, y, speed, alpha) back-to-front
        layers = [(9, 0.35, 0.55), (7, 0.6, 0.8), (5, 1.0, 1.0)]
        for count, depth, alpha in layers:
            for _ in range(max(2, int(count * p["density"]))):
                cw = rng.uniform(420, 900) * s * (0.6 + depth * 0.6)
                sprite = _cloud_sprite(rng, cw, sky["cloud"], sky["shadow"])
                self.clouds.append((sprite, rng.uniform(-cw, w),
                                    rng.uniform(-h * 0.05, h * 0.72),
                                    rng.uniform(14, 34) * s * depth * p["speed"],
                                    alpha))
        # birds for day/sunrise skies
        self.birds = [(rng.uniform(0, w), rng.uniform(h * 0.12, h * 0.4),
                       rng.uniform(18, 34) * s, rng.uniform(0, 6.28))
                      for _ in range(9)] if p["sky"] in ("day", "sunrise") else []

    def render_frame(self, frame_index, timestamp, context):
        t, w, h, s = timestamp, context.width, context.height, context.scale
        img = self.bg.copy()
        paste_glow(img, self.sun_color, *self.sun_pos, 900 * s, 0.75)
        d = ImageDraw.Draw(img, "RGBA")
        sx, sy = self.sun_pos
        d.ellipse([sx - 70 * s, sy - 70 * s, sx + 70 * s, sy + 70 * s],
                  fill=self.sun_color + (235,))
        for sprite, x0, y, speed, alpha in self.clouds:
            span = w + sprite.width
            x = ((x0 + speed * t) % span) - sprite.width
            img.alpha_composite(scale_alpha(sprite, alpha), (int(x), int(y)))
        d = ImageDraw.Draw(img, "RGBA")
        for x0, y, speed, phase in self.birds:
            x = (x0 + speed * t) % (w + 80) - 40
            flap = np.sin(t * 6 + phase) * 7 * s
            d.line([x - 14 * s, y - flap, x, y], fill=(30, 40, 60, 200), width=max(1, int(3 * s)))
            d.line([x, y, x + 14 * s, y - flap], fill=(30, 40, 60, 200), width=max(1, int(3 * s)))
        return img.convert("RGB")
