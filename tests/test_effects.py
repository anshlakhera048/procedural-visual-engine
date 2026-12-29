import numpy as np
from PIL import Image

from engine.compositing import additive_blend, alpha_composite, screen_blend
from engine.effects import bloom, noise_texture, radial_glow, vignette
from engine.gradients import animated_gradient, linear_gradient, radial_gradient
from engine.randomization import make_rng
from engine.transitions import crossfade
from engine.typography import ascii_art


def test_gradients_shape_and_range():
    for img in [linear_gradient(64, 96, [(0, 0, 0), (255, 255, 255)]),
                linear_gradient(64, 96, [(255, 0, 0), (0, 255, 0), (0, 0, 255)],
                                "diagonal"),
                radial_gradient(64, 96, [(255, 255, 255), (0, 0, 0)]),
                animated_gradient(64, 96, [(0, 0, 0), (255, 255, 255)], t=3.0)]:
        assert img.size == (64, 96) and img.mode == "RGBA"


def test_glow_bloom_vignette_noise():
    glow = radial_glow(128, (100, 200, 255))
    assert glow.getpixel((64, 64))[3] > glow.getpixel((0, 0))[3]
    base = Image.new("RGBA", (64, 64), (10, 10, 30, 255))
    assert bloom(base, radius=6).size == (64, 64)
    assert vignette(64, 64).getpixel((0, 0))[3] > vignette(64, 64).getpixel((32, 32))[3]
    assert noise_texture(32, 32, make_rng(1)).size == (32, 32)


def test_blending_and_crossfade():
    black = Image.new("RGBA", (32, 32), (0, 0, 0, 255))
    half = Image.new("RGBA", (32, 32), (200, 100, 50, 128))
    assert alpha_composite(black, half).getpixel((0, 0))[0] > 50
    assert additive_blend(black, half).getpixel((0, 0))[0] > 50
    assert screen_blend(black, half).getpixel((0, 0))[0] > 50
    white = Image.new("RGBA", (32, 32), (255, 255, 255, 255))
    mid = crossfade(black, white, 0.5).getpixel((0, 0))[0]
    assert 110 < mid < 145


def test_ascii_art():
    art = ascii_art(Image.new("RGB", (100, 100), (255, 255, 255)), cols=20)
    lines = art.splitlines()
    assert len(lines) == 10 and all(len(line) == 20 for line in lines)
