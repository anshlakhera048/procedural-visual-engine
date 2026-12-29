import pytest

from engine.exceptions import ThemeNotFoundError
from engine.registry import get_theme_class, list_themes, register, theme_info
from themes.base import BaseTheme

EXPECTED = {"order_book", "rain", "clouds", "snowfall", "ocean", "galaxy",
            "geometry", "ambient"}


def test_all_builtin_themes_registered():
    assert EXPECTED.issubset(set(list_themes()))
    for info in theme_info():
        assert info["description"] and info["presets"]


def test_aliases_resolve():
    assert get_theme_class("relaxing").name == "ambient"
    assert get_theme_class("snow").name == "snowfall"
    assert get_theme_class("space").name == "galaxy"


def test_unknown_theme_raises():
    with pytest.raises(ThemeNotFoundError):
        get_theme_class("does_not_exist")


def test_register_custom_theme():
    @register
    class DummyTheme(BaseTheme):
        name = "dummy_test_theme"
        description = "test"

        def setup(self, context):
            pass

        def render_frame(self, frame_index, timestamp, context):
            from PIL import Image
            return Image.new("RGB", (context.width, context.height))

    assert get_theme_class("dummy_test_theme") is DummyTheme
