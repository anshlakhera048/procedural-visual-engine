# Troubleshooting

## FFmpeg not found

```
error: ffmpeg not found on PATH. Windows: `winget install Gyan.FFmpeg`, then reopen the terminal.
```

Install FFmpeg and **reopen the terminal** so PATH refreshes. Verify
with `ffmpeg -version`, or run `python scripts/check_environment.py`.

## Invalid codec / encoding errors

The encoder raises `EncoderError` with the tail of FFmpeg's stderr.
Common causes: a very old FFmpeg without `libx264` (install a full
build, e.g. Gyan.FFmpeg on Windows), or odd width/height (rejected by
config validation before encoding — yuv420p needs even dimensions).

## Missing fonts

Themes fall back to Pillow's built-in bitmap font if no system font is
found; text will look blocky but rendering succeeds. On Windows,
Consolas/Segoe UI are used automatically. Check what was found with
`scripts/check_environment.py`.

## Memory issues

A 1080×1920 RGBA layer is ~8 MB; themes cache a handful. If memory is
tight, render at `--width 720 --height 1280` and/or lower
`--particle-density`. Frames are streamed to FFmpeg, never accumulated.

## Slow rendering

Run `python scripts/benchmark.py` to see per-theme frame times.
Preview at 540×960, use `--quality draft` (CRF 28, veryfast) while
iterating, and render final quality once. `order_book` always renders
at native 1080×1920 internally (by design, for exact preservation).

## Invalid configurations

Validation errors name the field and the allowed range, e.g.
`width and height must be even for yuv420p H.264, got 1079x1920`,
unknown config keys, unknown theme/preset (with the available list).

## Windows path issues

Paths with spaces and Unicode are handled (argument lists, no shell).
If a path still fails, check that the output directory is writable and
not inside a synced folder that locks files mid-write. Use PowerShell
examples from the README; no Linux shell is assumed anywhere.

## Reproducing a previous video

Open its `metadata.json`, then re-run with the recorded theme, preset,
seed, resolution, FPS, duration and `randomize` flag. Resolved
parameters are recorded under `parameters`.
