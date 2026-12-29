# Configuration

Precedence: defaults ← `configs/themes/<theme>.json` (auto-loaded when
present) ← `--config file.json` ← CLI flags.

## Fields (`RenderConfig`)

| Field | Default | Meaning |
|---|---|---|
| `theme` | `rain` | registered theme name or alias |
| `preset` | theme default | preset name |
| `width` / `height` | 1080 / 1920 | even numbers ≥ 16 (yuv420p requirement) |
| `fps` | 30 | 1–240 |
| `duration` | 17.5 | seconds, 0.1–3600 |
| `quality` | `high` | draft/standard/high/lossless → CRF+preset |
| `crf` | 18 | 0–51, lower is better |
| `encoder_preset` | `medium` | x264 preset ultrafast…veryslow |
| `seed` | 42 | reproducibility seed |
| `randomize` | false | randomize theme parameters |
| `output_dir` | `output` | base directory for generation folders |
| `particle_density` | 1.0 | multiplier for particle counts (0.05–10) |
| `cover_time` | 60% of duration | cover frame timestamp |
| `theme_params` | `{}` | per-theme parameter overrides |

Invalid values are rejected before rendering with a specific message
(odd dimensions, out-of-range FPS/CRF/duration, unknown keys/presets).

## CLI semantics

- `--seed N` — reproducibility. Same theme+config+seed ⇒ identical frames.
- `--randomize` — randomize theme parameters (palette, intensity,
  motion, possibly preset). Combined with `--seed` it stays reproducible.
- `--random` — randomly select a registered theme. Conflicts with
  `--theme` (error, not silently ignored).
- `--count N` — N independent videos, each in its own output directory,
  with seeds derived deterministically from the master seed.
- Without `--seed`: 42 normally; a fresh random master seed when
  `--random`/`--randomize` is given (printed and stored in metadata).

## Output layout

```
output/
└── rain_20261229_001/
    ├── video.mp4        H.264, yuv420p, +faststart
    ├── cover.jpg        representative frame (configurable time)
    ├── metadata.json    full config + resolved params + environment
    └── generation.log   human-readable run record
```

`metadata.json` contains everything needed to reproduce the generation:
theme, preset, seed, resolution, FPS, duration, CRF, resolved randomized
parameters, engine/Python/Pillow/NumPy/FFmpeg versions, and render stats.
