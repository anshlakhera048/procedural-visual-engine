#!/usr/bin/env python3
"""Benchmark frame render time per theme.

Usage: python scripts/benchmark.py [--width 540 --height 960 --frames 30]
Reports average/max frame time and estimated render FPS. This measures
rendering only (no encoding); it does not claim real-time performance.
"""
import argparse
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from engine.config import RenderConfig  # noqa: E402
from engine.registry import list_themes  # noqa: E402
from engine.renderer import create_theme  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--width", type=int, default=540)
    ap.add_argument("--height", type=int, default=960)
    ap.add_argument("--frames", type=int, default=30)
    ap.add_argument("--theme", default=None)
    args = ap.parse_args()
    themes = [args.theme] if args.theme else list_themes()
    print(f"{'theme':<14}{'avg ms':>9}{'max ms':>9}{'est. fps':>10}{'peak MB':>9}")
    for name in themes:
        config = RenderConfig(theme=name, width=args.width, height=args.height,
                              duration=args.frames / 30, seed=42)
        theme, context = create_theme(config)
        tracemalloc.start()
        times = []
        try:
            for i in range(args.frames):
                context.at(i)
                t0 = time.perf_counter()
                theme.render_frame(i, context.timestamp, context)
                times.append((time.perf_counter() - t0) * 1000)
        finally:
            theme.cleanup()
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        avg = statistics.mean(times)
        print(f"{name:<14}{avg:>9.1f}{max(times):>9.1f}{1000 / avg:>10.1f}"
              f"{peak / 1e6:>9.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
