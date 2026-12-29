import numpy as np
import pytest

from engine.randomization import derive_seed
from engine.renderer import generate_frame

THEMES = ["order_book", "rain", "clouds", "snowfall", "ocean", "galaxy",
          "geometry", "ambient"]


@pytest.mark.parametrize("theme", THEMES)
def test_same_seed_identical_frames(theme, small):
    a = generate_frame(theme=theme, seed=42, timestamp=2.0, **small)
    b = generate_frame(theme=theme, seed=42, timestamp=2.0, **small)
    assert np.array_equal(np.asarray(a), np.asarray(b)), theme


@pytest.mark.parametrize("theme", THEMES)
def test_different_seed_differs(theme, small):
    a = generate_frame(theme=theme, seed=42, timestamp=2.0, **small)
    b = generate_frame(theme=theme, seed=1234, timestamp=2.0, **small)
    assert not np.array_equal(np.asarray(a), np.asarray(b)), theme


def test_randomize_reproducible(small):
    a = generate_frame(theme="rain", seed=5, randomize=True, timestamp=1.0, **small)
    b = generate_frame(theme="rain", seed=5, randomize=True, timestamp=1.0, **small)
    assert np.array_equal(np.asarray(a), np.asarray(b))


def test_derive_seed_stable_and_independent():
    assert derive_seed(42, 0) == derive_seed(42, 0)
    seeds = {derive_seed(42, i) for i in range(10)}
    assert len(seeds) == 10
