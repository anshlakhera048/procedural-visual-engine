"""Vectorized particle framework (NumPy structure-of-arrays).

Two usage styles:
- ``ParticleField``: positions are a pure function of time (wrap-around
  fields for rain/snow/stars) — perfectly deterministic, FPS-independent.
- ``ParticleSystem``: stateful integration with emitters, lifetime and
  recycling for bursts and trails. Seeded from the context RNG.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class ParticleField:
    """N particles falling/drifting through a box, wrapping at the edges.

    Position at time t is computed analytically, so any frame can be
    rendered independently and identically.
    """

    count: int
    width: float
    height: float
    rng: np.random.Generator
    speed_range: tuple[float, float] = (100.0, 300.0)   # px/s downward
    drift_range: tuple[float, float] = (-20.0, 20.0)    # px/s horizontal
    size_range: tuple[float, float] = (1.0, 3.0)
    sway_amplitude: float = 0.0                          # sinusoidal sway px
    sway_frequency: float = 0.5                          # Hz

    def __post_init__(self) -> None:
        r = self.rng
        self.x0 = r.uniform(0, self.width, self.count)
        self.y0 = r.uniform(0, self.height, self.count)
        self.speed = r.uniform(*self.speed_range, self.count)
        self.drift = r.uniform(*self.drift_range, self.count)
        self.size = r.uniform(*self.size_range, self.count)
        self.phase = r.uniform(0, 2 * np.pi, self.count)
        self.depth = r.uniform(0.25, 1.0, self.count)  # 0 far, 1 near

    def positions_at(self, t: float) -> tuple[np.ndarray, np.ndarray]:
        x = (self.x0 + self.drift * t
             + self.sway_amplitude * np.sin(2 * np.pi * self.sway_frequency * t + self.phase))
        y = (self.y0 + self.speed * t) % self.height
        return x % self.width, y


@dataclass
class ParticleSystem:
    """Stateful particles with lifetime, gravity, recycling and a cap."""

    capacity: int = 2000
    gravity: tuple[float, float] = (0.0, 0.0)
    drag: float = 0.0
    bounds: tuple[float, float] | None = None  # (width, height) wrap box

    pos: np.ndarray = field(init=False)
    vel: np.ndarray = field(init=False)
    age: np.ndarray = field(init=False)
    lifetime: np.ndarray = field(init=False)
    size: np.ndarray = field(init=False)
    alive: np.ndarray = field(init=False)

    def __post_init__(self) -> None:
        n = self.capacity
        self.pos = np.zeros((n, 2)); self.vel = np.zeros((n, 2))
        self.age = np.zeros(n); self.lifetime = np.ones(n)
        self.size = np.ones(n); self.alive = np.zeros(n, dtype=bool)

    @property
    def alive_count(self) -> int:
        return int(self.alive.sum())

    def spawn(self, positions: np.ndarray, velocities: np.ndarray,
              lifetimes: np.ndarray, sizes: np.ndarray | None = None) -> int:
        """Spawn into dead slots (recycling). Returns how many spawned."""
        free = np.flatnonzero(~self.alive)
        n = min(len(free), len(positions))
        if n == 0:
            return 0
        idx = free[:n]
        self.pos[idx] = positions[:n]
        self.vel[idx] = velocities[:n]
        self.lifetime[idx] = lifetimes[:n]
        self.age[idx] = 0.0
        self.size[idx] = sizes[:n] if sizes is not None else 2.0
        self.alive[idx] = True
        return n

    def step(self, dt: float) -> None:
        if dt <= 0:
            return
        self.age[self.alive] += dt
        expired = self.alive & (self.age >= self.lifetime)
        self.alive[expired] = False
        live = self.alive
        self.vel[live] += np.array(self.gravity) * dt
        if self.drag:
            self.vel[live] *= max(0.0, 1 - self.drag * dt)
        self.pos[live] += self.vel[live] * dt
        if self.bounds:
            w, h = self.bounds
            self.pos[live, 0] %= w
            self.pos[live, 1] %= h

    def opacity(self) -> np.ndarray:
        """Fade in/out over each particle's lifetime."""
        k = np.clip(self.age / np.maximum(self.lifetime, 1e-6), 0, 1)
        return np.where(self.alive, np.sin(np.pi * k), 0.0)


# ------------------------------------------------------------------ emitters
def point_emitter(system: ParticleSystem, rng: np.random.Generator,
                  origin: tuple[float, float], count: int,
                  speed: tuple[float, float] = (50, 200),
                  lifetime: tuple[float, float] = (1, 3),
                  size: tuple[float, float] = (1, 3)) -> int:
    angles = rng.uniform(0, 2 * np.pi, count)
    speeds = rng.uniform(*speed, count)
    vel = np.column_stack([np.cos(angles) * speeds, np.sin(angles) * speeds])
    return system.spawn(np.tile(origin, (count, 1)), vel,
                        rng.uniform(*lifetime, count), rng.uniform(*size, count))


def radial_emitter(system, rng, origin, count, **kw) -> int:
    return point_emitter(system, rng, origin, count, **kw)


def burst_emitter(system, rng, origin, count, **kw) -> int:
    """One-shot explosion: fast, short-lived."""
    kw.setdefault("speed", (200, 600)); kw.setdefault("lifetime", (0.4, 1.2))
    return point_emitter(system, rng, origin, count, **kw)


def directional_emitter(system: ParticleSystem, rng: np.random.Generator,
                        origin: tuple[float, float], count: int,
                        direction_deg: float = 90.0, spread_deg: float = 12.0,
                        speed: tuple[float, float] = (300, 600),
                        lifetime: tuple[float, float] = (1, 2),
                        size: tuple[float, float] = (1, 2)) -> int:
    base = np.deg2rad(direction_deg)
    angles = base + rng.normal(0, np.deg2rad(spread_deg), count)
    speeds = rng.uniform(*speed, count)
    vel = np.column_stack([np.cos(angles) * speeds, np.sin(angles) * speeds])
    return system.spawn(np.tile(origin, (count, 1)), vel,
                        rng.uniform(*lifetime, count), rng.uniform(*size, count))


def area_emitter(system: ParticleSystem, rng: np.random.Generator,
                 box: tuple[float, float, float, float], count: int,
                 velocity: tuple[float, float] = (0, 100),
                 lifetime: tuple[float, float] = (2, 5),
                 size: tuple[float, float] = (1, 3)) -> int:
    x0, y0, x1, y1 = box
    pos = np.column_stack([rng.uniform(x0, x1, count), rng.uniform(y0, y1, count)])
    vel = np.tile(np.array(velocity, dtype=float), (count, 1))
    vel += rng.normal(0, 10, (count, 2))
    return system.spawn(pos, vel, rng.uniform(*lifetime, count),
                        rng.uniform(*size, count))


def continuous_emitter(system: ParticleSystem, rng: np.random.Generator,
                       origin: tuple[float, float], rate_per_second: float,
                       dt: float, **kw) -> int:
    """Spawn ``rate * dt`` particles (probabilistic remainder)."""
    exact = rate_per_second * dt
    count = int(exact) + (1 if rng.random() < exact % 1 else 0)
    return point_emitter(system, rng, origin, count, **kw) if count else 0
