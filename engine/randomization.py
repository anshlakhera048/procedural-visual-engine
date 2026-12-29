"""Centralized deterministic randomness.

One seed in, reproducible generators out. Batch items derive independent
child seeds from the master seed, so a whole batch is reproducible from
the single recorded master seed.
"""
from __future__ import annotations

import numpy as np

from .color import PALETTES


def make_rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(int(seed) & 0xFFFFFFFF)


def derive_seed(master_seed: int, index: int) -> int:
    """Independent, reproducible seed for batch item ``index``."""
    rng = np.random.default_rng([int(master_seed) & 0xFFFFFFFF, int(index)])
    return int(rng.integers(0, 2**31 - 1))


def pick_palette(rng: np.random.Generator, names: list[str] | None = None) -> tuple[str, list]:
    pool = names or sorted(PALETTES)
    name = pool[int(rng.integers(0, len(pool)))]
    return name, PALETTES[name]


def jitter(rng: np.random.Generator, value: float, fraction: float = 0.2) -> float:
    return float(value * rng.uniform(1 - fraction, 1 + fraction))
