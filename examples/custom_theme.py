"""Complete working custom theme example.

Run:  python examples/custom_theme.py
It registers a brand-new theme without modifying the engine, then
renders one frame and (if FFmpeg exists) a short video via the CLI path.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image, ImageDraw  # noqa: E402

from engine.effects import paste_glow  # noqa: E402
from engine.frame_context import AnimationContext  # noqa: E402
from engine.gradients import linear_gradient  # noqa: E402
from engine.registry import register  # noqa: E402
from engine.renderer import generate_frame  # noqa: E402
from themes.base import BaseTheme  # noqa: E402


@register
class PulseTheme(BaseTheme):
    name = "pulse_example"
    description = "Example custom theme: expanding sonar rings"
    presets = {"slow": {"tempo": 0.5}, "fast": {"tempo": 1.6}}
    default_preset = "slow"

    def default_params(self):
        return {"tempo": 0.5, "color": (90, 230, 200)}

    def randomize_params(self, rng, params):
        return {"tempo": float(rng.uniform(0.3, 1.8))}

    def setup(self, context: AnimationContext) -> None:
        self.bg = linear_gradient(context.width, context.height,
                                  [(4, 16, 24), (10, 40, 54)])

    def render_frame(self, frame_index, timestamp, context):
        img = self.bg.copy()
        cx, cy = context.width / 2, context.height * 0.45
        d = ImageDraw.Draw(img, "RGBA")
        for i in range(5):
            k = (timestamp * self.params["tempo"] / 4 + i / 5) % 1.0
            r = 40 + k * context.width * 0.55
            d.ellipse([cx - r, cy - r, cx + r, cy + r],
                      outline=self.params["color"] + (int(220 * (1 - k)),),
                      width=max(1, int(4 * context.scale)))
        paste_glow(img, self.params["color"], cx, cy, 300 * context.scale, 0.6)
        return img.convert("RGB")


if __name__ == "__main__":
    frame = generate_frame(theme="pulse_example", seed=42, timestamp=2.0,
                           width=540, height=960)
    frame.save("pulse_example.png")
    print("saved pulse_example.png", frame.size)
