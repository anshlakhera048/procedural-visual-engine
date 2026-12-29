# Adding a New Theme

You never modify the engine. A theme is one class.

## 1. Create the file

Put it under `themes/<category>/your_theme.py` (or anywhere importable)
and register it:

```python
import math
from PIL import Image, ImageDraw

from engine.effects import paste_glow
from engine.frame_context import AnimationContext
from engine.gradients import linear_gradient
from engine.registry import register
from themes.base import BaseTheme


@register
class PulseTheme(BaseTheme):
    name = "pulse"                       # CLI name, unique
    description = "Expanding sonar rings"
    aliases = ("sonar",)                 # optional
    presets = {"slow": {"tempo": 0.5}, "fast": {"tempo": 1.6}}
    default_preset = "slow"

    def default_params(self):
        return {"tempo": 0.5, "color": (90, 230, 200)}

    def randomize_params(self, rng, params):
        # called only with --randomize; rng is deterministic
        return {"tempo": float(rng.uniform(0.3, 1.8))}

    def setup(self, context: AnimationContext) -> None:
        # Build static layers ONCE here. Derive all variation from
        # context.rng. Use context.scale for resolution-independent sizes.
        self.bg = linear_gradient(context.width, context.height,
                                  [(4, 16, 24), (10, 40, 54)])

    def render_frame(self, frame_index, timestamp, context):
        # Pure function of timestamp. Return RGB, exactly
        # (context.width, context.height).
        img = self.bg.copy()
        cx, cy = context.width / 2, context.height * 0.45
        d = ImageDraw.Draw(img, "RGBA")
        for i in range(5):
            k = (timestamp * self.params["tempo"] / 4 + i / 5) % 1.0
            r = 40 + k * context.width * 0.55
            d.ellipse([cx - r, cy - r, cx + r, cy + r],
                      outline=self.params["color"] + (int(220 * (1 - k)),),
                      width=max(1, int(4 * context.scale)))
        paste_glow(img, self.params["color"], cx, cy,
                   300 * context.scale, 0.6)
        return img.convert("RGB")

    def cleanup(self) -> None:
        pass  # optional: release large buffers
```

A runnable version of exactly this example is in
`examples/custom_theme.py`.

## 2. Make it discoverable

Built-in themes are imported in `themes/__init__.py` — add one import
line there. External themes just need to be imported before rendering
(the `@register` decorator does the rest).

## 3. Rules that keep the contract

- **Determinism**: randomness only from `context.rng`, only in `setup`
  (or `randomize_params`). Never `random`/`np.random` globals, never
  wall-clock time. Same seed + config must give identical frames —
  `tests/test_determinism.py` checks every registered theme.
- **Timestamp-driven motion**: compute positions from `timestamp`, not
  by incrementing state per frame, so FPS changes don't change motion.
  `ParticleField.positions_at(t)` does this for particle fields.
- **Static layers in `setup`**: gradients, skies, sprites, vignettes.
  Per-frame work should be compositing and drawing, not regeneration.
- **Scale**: design at 1080 wide; multiply sizes by `context.scale`.
- **No FFmpeg, no file writes** in themes. The engine owns encoding
  and output.
- **Presets** are parameter dicts merged over `default_params()`;
  explicit `theme_params` from config override presets, and
  `--randomize` overrides both (and may pick a random preset).

## 4. Verify

```powershell
python main.py --list-themes
python main.py --theme pulse --seed 42 --duration 3
python -m pytest tests/test_themes.py tests/test_determinism.py -q
```
