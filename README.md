# Procedural Visual Engine

A modular Python framework for generating high-quality procedural
animations and cinematic videos using Pillow, NumPy and FFmpeg.

**Shared rendering infrastructure + independent theme-specific animation
systems.** Every theme has its own visual identity, objects, motion and
atmosphere — not a recolor of the same animation. Adding a theme never
requires modifying the renderer.

Default output: 1080×1920, 30 FPS, 17.5 s, H.264 MP4 (yuv420p),
plus a cover image, reproducible metadata and a generation log.

## Themes

| Theme | Presets |
|---|---|
| `order_book` | classic — the original AxiomX matching-engine reel, migrated pixel-identical (seed 42) |
| `rain` | light_rain, heavy_rain, monsoon, neon_rain, rain_on_window, minimalist_rain |
| `clouds` | sunrise, sunset, day, overcast, dusk, storm_clouds |
| `snowfall` | gentle_snow, blizzard, night_snow, golden_snow |
| `ocean` | calm_day, sunset_sea, storm_sea, moonlit_sea |
| `galaxy` | spiral_galaxy, nebula_drift, deep_space, ember_galaxy |
| `geometry` | kaleidoscope, orbiting_polygons, spirograph, mono_grid |
| `ambient` (alias `relaxing`) | deep_calm, aurora_breath, warm_dusk, ocean_mind |

## Installation (Windows)

```powershell
git clone https://github.com/anshlakhera048/procedural-visual-engine.git
cd procedural-visual-engine
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
winget install Gyan.FFmpeg   # then reopen the terminal
python scripts/check_environment.py
```

Requires Python 3.11+, Pillow, NumPy, and FFmpeg on PATH. Works fully
offline after installation. macOS: `brew install ffmpeg`; Linux:
`sudo apt install ffmpeg`.

## Usage

```powershell
python main.py --list-themes
python main.py --theme rain
python main.py --theme rain --preset neon_rain --seed 42
python main.py --theme clouds --randomize
python main.py --random
python main.py --theme relaxing --count 5
python main.py --theme rain --width 1080 --height 1920 --fps 60 --duration 30
python main.py --theme galaxy --output output/space
python main.py --theme rain --seed 42 --count 3 --randomize
python main.py --help
```

Semantics: `--seed` = reproducibility (same seed + config ⇒ identical
frames), `--randomize` = randomize theme parameters, `--random` =
randomly select a theme, `--count` = independent videos with derived
seeds. Preview faster with `--width 540 --height 960 --quality draft`.

## Output

```
output/
└── rain_20261229_001/
    ├── video.mp4
    ├── cover.jpg
    ├── metadata.json    # full config + resolved params: reproduce exactly
    └── generation.log
```

## Architecture

```
engine/     renderer, FFmpeg encoder, frame context, timeline/easing,
            particles, effects, gradients, typography/ASCII, compositing,
            color, randomization, config, metadata, cover, registry
themes/     base contract + financial/ nature/ space/ abstract/ relaxing/
configs/    default.json + per-theme JSON
tests/      pytest suite (engine, themes, determinism, encoding)
examples/   custom_theme.py, custom_particles.py
docs/       architecture, adding themes, configuration, pipeline,
            troubleshooting, development, original-implementation analysis
reference/  the original order_book_reel.py, kept verbatim
scripts/    check_environment.py, benchmark.py
```

Frames are a pure function of (theme, config, seed, timestamp):
animation is timestamp-driven (FPS-independent) and all randomness flows
from one seeded `numpy.random.Generator`. See `docs/ARCHITECTURE.md`
and `docs/ADDING_NEW_THEMES.md`.

## Performance

Measured on the development machine (render only, no encoding;
`python scripts/benchmark.py`):

| Theme | 540×960 avg | 1080×1920 avg |
|---|---|---|
| ocean | 26 ms | 57 ms |
| clouds | 27 ms | 72 ms |
| rain | 46 ms | 110 ms |
| snowfall | 43 ms | 151 ms |
| order_book | 195 ms | 155 ms (native-size render) |
| geometry | 44 ms | 173 ms |
| ambient | 52 ms | 174 ms |
| galaxy | 173 ms | 269 ms |

This is an offline renderer — a 17.5 s full-res video takes roughly
1–3 minutes depending on theme. It does not claim real-time rendering.

## Development

```powershell
pip install pytest
python -m pytest -q
```

69 tests: engine units, every theme and preset, pairwise visual
distinctness, determinism, metadata, and real FFmpeg encoding checks.
CI runs on Python 3.11/3.12. See `docs/DEVELOPMENT.md` and
`docs/TROUBLESHOOTING.md`.

## License

MIT — see `LICENSE`.
