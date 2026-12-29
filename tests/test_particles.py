import numpy as np

from engine.particles import (ParticleField, ParticleSystem, area_emitter,
                              burst_emitter, continuous_emitter,
                              directional_emitter, point_emitter)
from engine.randomization import make_rng


def test_field_deterministic_and_wraps():
    a = ParticleField(100, 200, 300, make_rng(1), speed_range=(50, 60))
    b = ParticleField(100, 200, 300, make_rng(1), speed_range=(50, 60))
    xa, ya = a.positions_at(7.5)
    xb, yb = b.positions_at(7.5)
    assert np.array_equal(xa, xb) and np.array_equal(ya, yb)
    assert (ya >= 0).all() and (ya < 300).all()
    _, y_later = a.positions_at(8.5)
    assert not np.array_equal(ya, y_later)


def test_system_spawn_expire_recycle():
    system = ParticleSystem(capacity=50, gravity=(0, 100))
    rng = make_rng(2)
    assert burst_emitter(system, rng, (0, 0), 80) == 50  # capped
    assert system.alive_count == 50
    for _ in range(200):
        system.step(0.1)
    assert system.alive_count == 0  # all expired
    assert point_emitter(system, rng, (0, 0), 10) == 10  # recycled slots
    assert system.alive_count == 10


def test_emitters_and_opacity():
    system = ParticleSystem(capacity=1000, bounds=(200, 200))
    rng = make_rng(3)
    directional_emitter(system, rng, (100, 0), 100, direction_deg=90)
    area_emitter(system, rng, (0, 0, 200, 50), 100)
    continuous_emitter(system, rng, (100, 100), 300, 0.1)
    assert system.alive_count > 200
    system.step(0.5)
    opacity = system.opacity()
    assert (opacity >= 0).all() and (opacity <= 1).all()
    live = system.pos[system.alive]
    assert (live[:, 0] >= 0).all() and (live[:, 0] < 200).all()
