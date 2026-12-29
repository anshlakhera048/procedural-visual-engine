import json

from engine.config import RenderConfig
from engine.metadata import build_metadata, write_metadata


def test_metadata_roundtrip(tmp_path):
    config = RenderConfig(theme="rain", preset="neon_rain", seed=42)
    meta = build_metadata(config, {"intensity": 1.1}, {"render_seconds": 3})
    assert meta["theme"] == "rain" and meta["seed"] == 42
    assert meta["resolution"] == {"width": 1080, "height": 1920}
    assert meta["total_frames"] == 525
    assert meta["codec"] == "h264" and meta["pixel_format"] == "yuv420p"
    assert meta["environment"]["python"]
    path = write_metadata(tmp_path / "metadata.json", meta)
    loaded = json.loads(path.read_text())
    assert loaded["parameters"]["intensity"] == 1.1
    # config inside metadata can rebuild the generation
    rebuilt = RenderConfig.from_dict(loaded["config"])
    assert rebuilt.seed == 42 and rebuilt.theme == "rain"
