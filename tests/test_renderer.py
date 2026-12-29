import pytest
from PIL import Image

from engine.config import RenderConfig
from engine.exceptions import ConfigError, FrameValidationError
from engine.renderer import create_theme, generate_frame, iter_frames, validate_frame


def test_config_validation():
    RenderConfig().validate()
    for bad in [{"width": 1079}, {"height": 15}, {"fps": 0}, {"duration": 0},
                {"crf": 99}, {"encoder_preset": "nope"}, {"quality": "ultra"},
                {"particle_density": 0}]:
        with pytest.raises(ConfigError):
            RenderConfig(**bad).validate()
    with pytest.raises(ConfigError):
        RenderConfig.from_dict({"unknown_key": 1})


def test_frame_validation(small):
    config = RenderConfig(**small)
    assert validate_frame(Image.new("RGBA", (180, 320)), config, 0).mode == "RGB"
    with pytest.raises(FrameValidationError):
        validate_frame(Image.new("RGB", (10, 10)), config, 0)
    with pytest.raises(FrameValidationError):
        validate_frame("not an image", config, 0)  # type: ignore[arg-type]


def test_iter_frames_counts_and_stats(small):
    config = RenderConfig(theme="ambient", duration=0.5, fps=10, **small)
    theme, context = create_theme(config)
    stats = {}
    frames = list(iter_frames(theme, context, stats=stats))
    assert len(frames) == 5
    assert all(f.size == (180, 320) and f.mode == "RGB" for f in frames)
    assert stats["avg_frame_ms"] > 0 and stats["max_frame_ms"] >= stats["avg_frame_ms"] / 5


def test_generate_frame(small):
    frame = generate_frame(theme="rain", seed=7, timestamp=1.0, **small)
    assert frame.size == (180, 320)
