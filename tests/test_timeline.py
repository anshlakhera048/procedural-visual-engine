import pytest

from engine.timeline import (EASINGS, Timeline, Track, clamp, fade_envelope,
                             pulse, ramp)


def test_easings_bounded_and_monotonic():
    for name, fn in EASINGS.items():
        values = [fn(x / 20) for x in range(21)]
        assert values[0] == pytest.approx(0.0), name
        assert values[-1] == pytest.approx(1.0), name
        assert all(0 <= v <= 1 for v in values), name
        assert all(b >= a for a, b in zip(values, values[1:])), name


def test_clamp_ramp_pulse():
    assert clamp(2) == 1 and clamp(-1) == 0
    assert ramp(0, 1, 1) == 0 and ramp(3, 1, 1) == 1
    assert pulse(0, 1) == 0 and pulse(1, 1) == 1 and pulse(3, 1) < 0.1


def test_track_interpolation():
    track = Track().add(0, 0).add(2, 10).add(4, 10)
    assert track.value_at(-1) == 0
    assert track.value_at(1) == pytest.approx(5)
    assert track.value_at(3) == pytest.approx(10)
    assert track.value_at(99) == 10


def test_timeline_events_and_fade():
    tl = Timeline().at(1.0, "a").at(2.0, "b")
    tl.track("x").add(0, 0).add(2, 4)
    assert tl.events_between(0.5, 1.5) == ["a"]
    assert tl.values_at(2)["x"] == pytest.approx(4)
    assert fade_envelope(0, 10) == 0
    assert fade_envelope(5, 10) == pytest.approx(1)
    assert fade_envelope(10, 10) == pytest.approx(0)
