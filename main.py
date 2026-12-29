#!/usr/bin/env python3
"""Procedural Visual Engine CLI.

Examples:
    python main.py --theme rain
    python main.py --theme clouds --randomize
    python main.py --random
    python main.py --theme rain --seed 42
    python main.py --theme relaxing --count 5
    python main.py --theme rain --width 1080 --height 1920 --fps 60 --duration 30
    python main.py --theme galaxy --output output/space
    python main.py --list-themes

Semantics:
    --seed       reproducibility (same seed+config => identical frames)
    --randomize  randomize theme parameters (palette, intensity, motion)
    --random     randomly select a registered theme
    --count      generate N independent videos (derived seeds per item)
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

from engine import __version__
from engine.config import RenderConfig
from engine.cover import cover_frame_index, save_cover
from engine.exceptions import EngineError
from engine.metadata import build_metadata, write_metadata
from engine.randomization import derive_seed, make_rng
from engine.registry import get_theme_class, list_themes, theme_info
from engine.renderer import create_theme, iter_frames
from engine.video_encoder import VideoEncoder, require_ffmpeg


def next_output_dir(base: Path, theme: str) -> Path:
    """output/<theme>_YYYYMMDD_NNN with the next free sequence number."""
    base.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d")
    n = 1
    while True:
        candidate = base / f"{theme}_{stamp}_{n:03d}"
        if not candidate.exists():
            candidate.mkdir(parents=True)
            return candidate
        n += 1


def generate_one(config: RenderConfig, log_lines: list[str]) -> Path:
    """Render one video + cover + metadata + log into its own directory."""
    require_ffmpeg()
    out_dir = next_output_dir(Path(config.output_dir), config.theme)
    log_lines.append(f"theme={config.theme} preset={config.preset} "
                     f"seed={config.seed} randomize={config.randomize} "
                     f"{config.width}x{config.height}@{config.fps} "
                     f"duration={config.duration}s -> {out_dir}")
    theme, context = create_theme(config)
    stats: dict = {}
    cover_idx = cover_frame_index(config.duration, config.fps, config.cover_time)
    cover_frame = None

    def frames():
        nonlocal cover_frame
        for i, frame in enumerate(iter_frames(
                theme, context, stats=stats,
                progress=lambda done, total: print(
                    f"\r  frame {done}/{total}", end="", flush=True)
                if done % 30 == 0 or done == total else None)):
            if i == cover_idx:
                cover_frame = frame.copy()
            yield frame

    encoder = VideoEncoder(config.width, config.height, config.fps,
                           crf=config.crf, preset=config.encoder_preset)
    started = time.perf_counter()
    encode_stats = encoder.encode(frames(), out_dir / "video.mp4")
    print()
    stats.update(encode_stats)
    stats["total_seconds"] = round(time.perf_counter() - started, 3)
    if cover_frame is not None:
        save_cover(cover_frame, out_dir / "cover.jpg")
    metadata = build_metadata(config, context.resolved_params, stats)
    write_metadata(out_dir / "metadata.json", metadata)
    log_lines.append(f"done: {encode_stats['frames_encoded']} frames, "
                     f"{encode_stats['output_bytes']} bytes, "
                     f"render avg {stats.get('avg_frame_ms')} ms/frame, "
                     f"total {stats['total_seconds']}s")
    (out_dir / "generation.log").write_text("\n".join(log_lines) + "\n",
                                            encoding="utf-8")
    print(f"  {out_dir / 'video.mp4'}  ({encode_stats['output_bytes'] / 1e6:.2f} MB)")
    return out_dir


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="main.py", description="Procedural Visual Engine — generate "
        "procedural animation videos (Pillow + NumPy + FFmpeg).")
    ap.add_argument("--theme", help="theme name (see --list-themes)")
    ap.add_argument("--preset", help="theme preset name")
    ap.add_argument("--random", action="store_true",
                    help="randomly select a registered theme")
    ap.add_argument("--randomize", action="store_true",
                    help="randomize theme parameters")
    ap.add_argument("--seed", type=int, default=None,
                    help="reproducibility seed (default: 42, or random with --random/--randomize)")
    ap.add_argument("--count", type=int, default=1,
                    help="number of independent videos to generate")
    ap.add_argument("--width", type=int, default=None)
    ap.add_argument("--height", type=int, default=None)
    ap.add_argument("--fps", type=int, default=None)
    ap.add_argument("--duration", type=float, default=None, help="seconds")
    ap.add_argument("--quality", choices=["draft", "standard", "high", "lossless"],
                    default=None)
    ap.add_argument("--crf", type=int, default=None)
    ap.add_argument("--encoder-preset", default=None,
                    help="x264 preset: ultrafast..veryslow")
    ap.add_argument("--particle-density", type=float, default=None)
    ap.add_argument("--cover-time", type=float, default=None,
                    help="cover frame timestamp in seconds")
    ap.add_argument("--output", default=None, help="output base directory")
    ap.add_argument("--config", default=None,
                    help="JSON config file (CLI flags override it)")
    ap.add_argument("--list-themes", action="store_true")
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.list_themes:
        for info in theme_info():
            aliases = f" (aliases: {', '.join(info['aliases'])})" if info["aliases"] else ""
            print(f"{info['name']}{aliases}\n  {info['description']}\n"
                  f"  presets: {', '.join(info['presets'])}")
        return 0
    if args.theme and args.random:
        print("error: --theme and --random conflict; pick one", file=sys.stderr)
        return 2
    if args.count < 1:
        print("error: --count must be >= 1", file=sys.stderr)
        return 2

    config = (RenderConfig.from_json_file(args.config)
              if args.config else RenderConfig())
    # theme config file convention: configs/themes/<theme>.json if present
    theme_name = args.theme or (None if args.random else config.theme)
    if theme_name and not args.config:
        theme_cfg = Path("configs/themes") / f"{theme_name}.json"
        if theme_cfg.exists():
            overrides = json.loads(theme_cfg.read_text(encoding="utf-8"))
            config.theme_params.update(overrides.pop("theme_params", {}))
            for key, value in overrides.items():
                if hasattr(config, key):
                    setattr(config, key, value)
    if theme_name:
        config.theme = theme_name
    for attr, value in [("preset", args.preset), ("width", args.width),
                        ("height", args.height), ("fps", args.fps),
                        ("duration", args.duration), ("quality", args.quality),
                        ("crf", args.crf), ("encoder_preset", args.encoder_preset),
                        ("particle_density", args.particle_density),
                        ("cover_time", args.cover_time),
                        ("output_dir", args.output)]:
        if value is not None:
            setattr(config, attr, value)
    if args.quality and args.crf is None and args.encoder_preset is None:
        config.apply_quality()
    config.randomize = args.randomize

    master_seed = args.seed
    if master_seed is None:
        master_seed = int(make_rng(int(time.time() * 1000) % 2**31)
                          .integers(0, 2**31 - 1)) if (args.random or args.randomize) else 42
    print(f"Procedural Visual Engine {__version__} — master seed {master_seed}")

    try:
        for i in range(args.count):
            item = RenderConfig(**{**config.to_dict(),
                                   "theme_params": dict(config.theme_params)})
            item.seed = master_seed if args.count == 1 else derive_seed(master_seed, i)
            if args.random:
                themes = list_themes()
                item.theme = themes[int(make_rng(item.seed).integers(0, len(themes)))]
                item.preset = None
            item.theme = get_theme_class(item.theme).name  # canonical
            item.validate()
            print(f"[{i + 1}/{args.count}] {item.theme} seed={item.seed}")
            generate_one(item, [f"master_seed={master_seed} item={i}"])
    except EngineError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
