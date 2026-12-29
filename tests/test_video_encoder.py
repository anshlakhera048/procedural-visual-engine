import json
import shutil
import subprocess

import pytest
from PIL import Image

from engine.exceptions import EncoderError
from engine.video_encoder import VideoEncoder, ffmpeg_version

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"),
                                reason="ffmpeg not installed")


def test_encode_mp4_h264_yuv420p(tmp_path):
    out = tmp_path / "with space" / "video.mp4"  # spaces in path must work
    encoder = VideoEncoder(180, 320, fps=10, crf=23, preset="veryfast")
    frames = (Image.new("RGB", (180, 320), (i * 20 % 255, 80, 160))
              for i in range(15))
    stats = encoder.encode(frames, out)
    assert stats["frames_encoded"] == 15 and out.exists()
    probe = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_streams", "-show_format", str(out)],
        capture_output=True, text=True)
    if probe.returncode == 0:
        data = json.loads(probe.stdout)
        stream = data["streams"][0]
        assert stream["codec_name"] == "h264"
        assert stream["pix_fmt"] == "yuv420p"
        assert (stream["width"], stream["height"]) == (180, 320)
        assert abs(float(data["format"]["duration"]) - 1.5) < 0.35


def test_encode_rejects_wrong_size_and_empty(tmp_path):
    encoder = VideoEncoder(180, 320, fps=10)
    with pytest.raises(EncoderError):
        encoder.encode(iter([Image.new("RGB", (10, 10))]), tmp_path / "x.mp4")
    with pytest.raises(EncoderError):
        encoder.encode(iter([]), tmp_path / "y.mp4")


def test_ffmpeg_version_reported():
    assert ffmpeg_version()
