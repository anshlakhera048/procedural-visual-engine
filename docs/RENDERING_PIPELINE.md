# Rendering Pipeline

1. **Configure** — CLI/config files merge into a validated
   `RenderConfig`. Invalid settings fail before any rendering.
2. **Context** — `AnimationContext` is built with a
   `numpy.random.default_rng(seed)` generator.
3. **Theme setup** — parameters resolve (defaults ← preset ← explicit
   overrides ← randomization), then `theme.setup(context)` builds and
   caches static layers: gradients, skies, silhouettes, nebulae,
   sprites, vignettes, particle fields.
4. **Frame loop** — for each frame index, the context clock advances
   (`timestamp = index / fps`) and `theme.render_frame` returns an RGB
   image. The renderer validates type and exact dimensions; a bad frame
   raises `FrameValidationError` naming the frame.
5. **Encode** — frames stream through a pipe into FFmpeg as raw RGB;
   nothing is written to disk per frame. H.264, yuv420p, configurable
   CRF/preset, `+faststart`. The cover frame is captured in passing.
6. **Artifacts** — `video.mp4`, `cover.jpg`, `metadata.json`,
   `generation.log` in `output/<theme>_YYYYMMDD_NNN/`.
7. **Cleanup** — `theme.cleanup()` runs even if rendering fails.

## Performance notes

- Static layers are cached; per-frame cost is compositing + drawing.
- Particle positions are NumPy-vectorized (`ParticleField`); drawing
  loops are Python but bounded by particle counts.
- Glow sprites are cached by (size, color, power); fonts are LRU-cached.
- `order_book` renders at its native 1080×1920 design size and resizes,
  which preserves the original exactly but costs the same at preview
  resolutions.
- Measure with `python scripts/benchmark.py`. This engine is an offline
  renderer: it does not claim real-time 1080×1920 rendering. Use lower
  resolutions (`--width 540 --height 960`) for previews.
