# Architecture

**Shared rendering infrastructure + independent theme-specific animation
systems.** Every theme has its own visual identity, objects, motion and
atmosphere; no theme is a recolor of another (a test asserts pairwise
frame difference between all themes).

## Responsibilities

| Layer | Owns | Never does |
|---|---|---|
| `engine/` | sequencing, validation, encoding, config, particles, effects, timeline, randomization, metadata, cover, registry | know what any theme looks like |
| `themes/` | setup, composition, animation rules, presets, randomization of its own parameters | run FFmpeg, use global randomness, write files |
| `main.py` | CLI parsing, batch/output management, progress, logs | render pixels |

## Rendering lifecycle

```
RenderConfig (validated)
  -> AnimationContext (config + seeded rng + frame clock)
  -> theme.prepare(context)      # resolve params, theme.setup()
  -> for each frame: theme.render_frame(i, t, context) -> validate RGB/size
  -> VideoEncoder pipes raw frames to FFmpeg (H.264/yuv420p)
  -> cover.jpg + metadata.json + generation.log
  -> theme.cleanup()             # always, even on error
```

## Animation context

`AnimationContext` carries width/height/fps/duration/total frames, the
current frame index and timestamp, `scale` (relative to the 1080-wide
design canvas), the resolved theme parameters, and `rng` — a
`numpy.random.Generator` seeded from the config seed. It is the only
sanctioned randomness source inside a theme.

## Determinism contract

Frames are a pure function of (theme, preset, config, seed, timestamp).
Themes derive all procedural variation from `context.rng` during
`setup`, and animation is driven by timestamps, not accumulated state,
so 30 FPS and 60 FPS renders show identical motion. The particle
`ParticleField` computes positions analytically at time `t` (wrap-around
fields); the stateful `ParticleSystem` is for bursts/trails and is
seeded from the same generator.

Batch generation derives independent child seeds from the master seed
(`derive_seed(master, index)`), so a whole batch reproduces from one
recorded number. Metadata stores the full config + resolved parameters,
enough to reproduce any output exactly.

## Timeline

`engine/timeline.py`: easing functions (linear, ease-in/out, cubic,
smoothstep, ease-in-out-cubic), `ramp`, `pulse`, `fade_envelope`,
keyframe `Track`s and a multi-track `Timeline` with delayed events.
`engine/transitions.py`: crossfade, fade-to-color, slide.

## Particles

`engine/particles.py`: NumPy structure-of-arrays. `ParticleField` for
rain/snow/stars/dust; `ParticleSystem` with capacity cap, lifetime,
gravity, drag, wrap bounds, opacity envelope and slot recycling.
Emitters: point, radial, burst, directional, area, continuous.

## Graphics utilities

Gradients (linear/radial/multi-stop/animated), cached radial glow
sprites, bloom, Gaussian blur, vignette, film grain, drop shadow,
reflection strip, trails (`effects.py`); alpha/additive/screen blending
and masking (`compositing.py`); typography with alignment, wrapping,
stroke, shadow, letter spacing, plus ASCII art and ASCII rain
(`typography.py`); palettes and color interpolation (`color.py`).
Static layers are built once in `setup` and cached — gradients, skies,
nebulae, silhouettes and vignettes are never regenerated per frame.

## Registry

`@register` on a `BaseTheme` subclass. Adding a theme never requires
touching the renderer; see `ADDING_NEW_THEMES.md`.

## Export pipeline

`VideoEncoder` builds an FFmpeg argument list (no shell strings, safe
with spaces/Unicode in paths), validates FFmpeg availability, checks
every frame's size, captures stderr and raises `EncoderError` with the
tail of FFmpeg's output on failure. Output: MP4, H.264, yuv420p,
configurable CRF/preset/FPS, `+faststart` for social platforms.
