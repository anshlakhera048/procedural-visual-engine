"""Shared FFmpeg H.264 encoder. Themes never encode on their own."""
from __future__ import annotations

import shutil
import subprocess
import time
from pathlib import Path
from typing import Iterable

from PIL import Image

from .exceptions import EncoderError


def ffmpeg_path() -> str | None:
    return shutil.which("ffmpeg")


def ffmpeg_version() -> str | None:
    exe = ffmpeg_path()
    if not exe:
        return None
    try:
        out = subprocess.run([exe, "-version"], capture_output=True, text=True,
                             timeout=15)
        return out.stdout.splitlines()[0] if out.stdout else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def require_ffmpeg() -> str:
    exe = ffmpeg_path()
    if not exe:
        raise EncoderError(
            "ffmpeg not found on PATH. Windows: `winget install Gyan.FFmpeg`, "
            "then reopen the terminal. macOS: `brew install ffmpeg`. "
            "Linux: `sudo apt install ffmpeg`.")
    return exe


class VideoEncoder:
    """Pipes raw RGB frames into FFmpeg (argument list, no shell)."""

    def __init__(self, width: int, height: int, fps: int, crf: int = 18,
                 preset: str = "medium") -> None:
        self.width, self.height, self.fps = width, height, fps
        self.crf, self.preset = crf, preset

    def command(self, output: Path) -> list[str]:
        return [require_ffmpeg(), "-y",
                "-f", "rawvideo", "-pix_fmt", "rgb24",
                "-s", f"{self.width}x{self.height}", "-r", str(self.fps),
                "-i", "-", "-an",
                "-c:v", "libx264", "-crf", str(self.crf),
                "-preset", self.preset, "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", str(output)]

    def encode(self, frames: Iterable[Image.Image], output: str | Path) -> dict:
        """Encode an iterable of RGB frames. Returns timing/count stats."""
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        proc = subprocess.Popen(self.command(output), stdin=subprocess.PIPE,
                                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        count = 0
        started = time.perf_counter()
        assert proc.stdin is not None
        try:
            for frame in frames:
                if frame.size != (self.width, self.height):
                    raise EncoderError(
                        f"frame {count} is {frame.size}, expected "
                        f"{(self.width, self.height)}")
                proc.stdin.write(frame.convert("RGB").tobytes())
                count += 1
        except BrokenPipeError as exc:
            stderr = proc.stderr.read().decode("utf-8", "replace") if proc.stderr else ""
            raise EncoderError(f"FFmpeg closed the pipe early:\n{stderr[-2000:]}") from exc
        finally:
            if proc.stdin and not proc.stdin.closed:
                proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace") if proc.stderr else ""
        proc.wait()
        if proc.returncode != 0:
            raise EncoderError(
                f"FFmpeg exited with code {proc.returncode}:\n{stderr[-2000:]}")
        if count == 0:
            raise EncoderError("no frames were provided to the encoder")
        return {"frames_encoded": count,
                "encode_seconds": round(time.perf_counter() - started, 3),
                "output_bytes": output.stat().st_size}
