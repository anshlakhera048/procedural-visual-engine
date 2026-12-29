import numpy as np

from engine.randomization import jitter, make_rng, pick_palette


def test_make_rng_reproducible():
    assert np.array_equal(make_rng(42).random(5), make_rng(42).random(5))
    assert not np.array_equal(make_rng(42).random(5), make_rng(43).random(5))


def test_pick_palette_and_jitter():
    name, palette = pick_palette(make_rng(1))
    assert name and len(palette) >= 3
    for _ in range(50):
        assert 80 <= jitter(make_rng(_), 100, 0.2) <= 120
