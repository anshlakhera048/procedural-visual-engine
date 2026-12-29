import numpy as np
import pytest

from engine.config import RenderConfig
from engine.registry import list_themes, theme_info
from engine.renderer import create_theme, generate_frame

THEMES = ["order_book", "rain", "clouds", "snowfall", "ocean", "galaxy",
          "geometry", "ambient"]


@pytest.mark.parametrize("theme", THEMES)
def test_theme_renders_valid_frame(theme, small):
    frame = generate_frame(theme=theme, seed=42, timestamp=2.5, **small)
    assert frame.size == (180, 320) and frame.mode == "RGB"
    arr = np.asarray(frame)
    assert arr.std() > 1.0, f"{theme} frame looks blank/flat"


@pytest.mark.parametrize("info", theme_info(), ids=lambda i: i["name"])
def test_every_preset_renders(info, small):
    for preset in info["presets"]:
        frame = generate_frame(theme=info["name"], preset=preset, seed=3,
                               timestamp=1.5, **small)
        assert frame.size == (180, 320), f"{info['name']}/{preset}"


@pytest.mark.parametrize("theme", THEMES)
def test_theme_cleanup_and_randomize(theme, small):
    config = RenderConfig(theme=theme, seed=99, randomize=True, **small)
    theme_obj, context = create_theme(config)
    frame = theme_obj.render_frame(0, 0.0, context)
    assert frame.size == (180, 320)
    theme_obj.cleanup()


def test_bad_preset_rejected(small):
    with pytest.raises(ValueError):
        generate_frame(theme="rain", preset="no_such_preset", **small)


def test_themes_are_visually_distinct(small):
    frames = {t: np.asarray(generate_frame(theme=t, seed=42, timestamp=3.0,
                                            **small)).astype(float)
              for t in THEMES}
    for a in THEMES:
        for b in THEMES:
            if a < b:
                diff = np.abs(frames[a] - frames[b]).mean()
                assert diff > 8, f"{a} and {b} look too similar (diff {diff:.1f})"
