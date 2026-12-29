#!/usr/bin/env python3
"""Verify Python, Pillow, NumPy, FFmpeg and fonts. Run before first render."""
import platform
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def main() -> int:
    print(f"Python   {platform.python_version()} ({platform.platform()})")
    ok = sys.version_info >= (3, 11)
    print(f"  >= 3.11: {'yes' if ok else 'NO — upgrade Python'}")
    try:
        import numpy
        import PIL
        print(f"Pillow   {PIL.__version__}")
        print(f"NumPy    {numpy.__version__}")
    except ImportError as exc:
        print(f"Missing dependency: {exc}\n  pip install -r requirements.txt")
        return 1
    from engine.typography import find_font
    print(f"Mono font {find_font('mono') or 'not found (built-in fallback)'}")
    from engine.video_encoder import ffmpeg_version
    version = ffmpeg_version()
    print(f"FFmpeg   {version or 'NOT FOUND on PATH'}")
    if not version:
        print("  Windows: winget install Gyan.FFmpeg  (then reopen terminal)")
        print("  macOS:   brew install ffmpeg")
        print("  Linux:   sudo apt install ffmpeg")
        return 1
    from engine.registry import list_themes
    print(f"Themes   {', '.join(list_themes())}")
    print("Environment OK.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
