# Original Implementation Analysis — `order_book_reel.py`

Reference copy kept verbatim at `reference/order_book_reel_original.py`
(701 lines). This document was written from a full read of that file
before any refactoring.

## What it produces

A silent, seamless-looping 1080×1920, 30 FPS, 17.5 s MP4: a dark
matching-engine ring drawn in tiny words, cyan bid / amber ask order
packets that stream in from the top corners and orbit one eased step per
beat (96 BPM), a glowing core that flares on every match, ticker dust, a
throughput counter burst to 400,000, and a fake code-editor panel in the
bottom 25% whose highlighted line cues each event. Plus `cover.jpg`.

## Rendering pipeline

1. **Static layers built once at import** (module globals):
   `BG` (vertical gradient + radial light + vignette + faint word texture
   + floor sheen), `RING` (dark platter, 15 concentric grooves, words
   riding 5 elliptical rings with front-brighter depth shading, hub),
   `LADDER_BID` / `LADDER_ASK` (252×330 order-book panels, 8 rows each).
2. **Per frame** `render_frame(t)` — a pure function of `t` seconds:
   copy background → ring revealed by a sweeping pie-slice arc mask
   during FORM → ladders (ghost-dim until DEPTH) → glow layer (match
   flares, expanding ripples, core glow sprites, packet trails/dots,
   burst orbiters, fill ticks) composited twice (Gaussian-blurred copy
   under a crisp copy) → core orb with "3µs / p50 match" label → title →
   throughput counter during BURST → ticker dust glyphs → per-beat ring
   flash → code panel.
3. **Encoding**: raw RGB frames piped to FFmpeg stdin
   (`-f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 30`), H.264, CRF 18,
   preset medium, yuv420p, `+faststart`. Cover saved at `BURST + 1.9 s`.

## Function responsibilities

| Function | Responsibility |
|---|---|
| `clamp`, `smooth`, `ease_out`, `ramp`, `pulse` | easing / envelope primitives |
| `font`, `_find_font` | cross-platform font discovery (Consolas/Segoe UI on Windows, Menlo on macOS, DejaVu on Linux) |
| `ellipse_pt` | point on the perspective ring ellipse |
| `scale_alpha`, `radial_glow`, `paste_glow` | alpha scaling, pre-rendered glow sprites, glow compositing |
| `build_background`, `build_ring_texture`, `build_ladder` | cached static layers |
| `draw_code_line`, `draw_panel` | syntax-highlighted fake editor, scroll derived purely from `t` |
| `packet_pos` | packet state machine: wait → stream (quadratic Bézier) → orbit (one eased step per beat) |
| `render_frame(t)` | full frame composition |
| `main()` | CLI (`--stills`, `--frame`, default render), FFmpeg pipe |

## Animation timeline (96 BPM, beat = 0.625 s, 28 beats)

FORM 0 · STREAM 2 beats · ORBIT 6 · MATCH 10 (flares repeat every
2 beats until BURST) · DUST 12 · DEPTH 14 · BURST 20 · SETTLE 24 ·
RESET 26 (dim back to the first frame for a seamless loop).
`HIGHLIGHTS` maps 17 cue times to code-panel lines; the panel scroll
glides 0.45 s before each cue.

## Typography

Monospace everywhere (Consolas preferred): ring words 14–16 px, ladder
19–21 px, code 29 px with regex token coloring (keywords violet,
constants cyan, numbers amber, comments muted green-grey), core label
34 px bold, counter 76 px bold. No text wrapping — all strings are
fixed and measured with `textlength` for centering.

## Effects

Radial glow sprites (512², power-law falloff) for core/packets/counter;
Gaussian blur (glow layer 6 px, sheen 38 px); alpha compositing only —
no additive/screen blending; vignette baked into the background;
trails by sampling `packet_pos` at past timestamps.

## Randomization

Fully deterministic. Fixed `random.Random` seeds: 7 (word texture),
11 (ring words), 3/5 (ladders), 99 (240 dust particles), 42 (module
`rng`, unused for layout). No NumPy RNG; NumPy is used for gradients,
glow sprites and mask multiplication.

## Dependencies and assets

Pillow, NumPy, FFmpeg on PATH. No external assets; fonts from the OS.

## Existing limitations

- Resolution/FPS/duration are compile-time constants; layout coordinates
  are absolute pixels for 1080×1920.
- Static layers build at import (slow import, no lazy init).
- No seed/config surface; changing anything means editing constants.
- FFmpeg errors are swallowed (`stderr=DEVNULL`, exit code unchecked).
- Output paths are hardcoded next to the script.
- Single theme; no tests.

## Reusable vs theme-specific

**Reusable (moved to `engine/`)**: easing/ramp/pulse → `timeline.py`;
glow sprites/blur/vignette → `effects.py`; gradients → `gradients.py`;
font discovery → `typography.py`; alpha scaling/blending →
`compositing.py`; FFmpeg pipe → `video_encoder.py` (with error handling
added).

**Theme-specific (kept in `themes/financial/order_book.py`)**: palette,
ring geometry, word list, packet choreography, ladder contents, code
panel lines/highlights, event timeline, dust glyphs.

## Migration verification

The migrated theme renders at the native 1080×1920 and resizes to the
requested output size, so layout/timing/colors are preserved at every
resolution. Seed 42 reproduces the original frames **pixel-for-pixel**
(verified identical arrays at t = 0.8, 6.4, 14.4 s against the reference
copy). Other seeds offset the internal texture/dust/ladder RNG seeds.
Durations longer than 17.5 s loop the original timeline.
