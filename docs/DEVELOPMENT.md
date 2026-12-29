# Development

## Setup

```powershell
git clone https://github.com/anshlakhera048/procedural-visual-engine.git
cd procedural-visual-engine
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt pytest
python scripts/check_environment.py
```

## Tests

```powershell
python -m pytest -q
```

Tests render at 180×320 and stay fast (seconds). Coverage: timeline and
easing, particles (spawn/expire/recycle/emitters), gradients/effects/
blending, config validation, registry, every theme and every preset,
pairwise visual distinctness, determinism (same seed identical,
different seed different, for every theme), metadata round-trip, and
real FFmpeg encoding (H.264/yuv420p/dimensions/duration, paths with
spaces) when FFmpeg is installed.

## Benchmark

```powershell
python scripts/benchmark.py --width 540 --height 960 --frames 30
```

## Conventions

- Typed, docstringed public interfaces; composition over inheritance.
- No global randomness; themes use `context.rng` in `setup` only.
- No new dependencies without justification. Pillow + NumPy + FFmpeg is
  the whole runtime stack; pytest is dev-only.
- Generated videos/covers never enter Git (`output/` is ignored except
  `.gitkeep`).
- CI (`.github/workflows/ci.yml`) runs the suite on Python 3.11/3.12
  with FFmpeg installed.

## Project layout

See the README for the full tree. `reference/` holds the original
standalone script the order-book theme was migrated from; do not edit
it — it is the visual regression reference.
