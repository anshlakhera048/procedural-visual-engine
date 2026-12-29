"""Timestamp-driven animation: easing, keyframes, tracks, fades.

Everything here is a pure function of time, so rendering at 30 or 60 FPS
produces the same motion.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable


def clamp(x: float, a: float = 0.0, b: float = 1.0) -> float:
    return max(a, min(b, x))


def linear(x: float) -> float:
    return clamp(x)


def ease_in(x: float) -> float:
    return clamp(x) ** 3


def ease_out(x: float) -> float:
    return 1 - (1 - clamp(x)) ** 3


def ease_in_out(x: float) -> float:
    x = clamp(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def cubic(x: float) -> float:
    return ease_in_out(x)


def smoothstep(x: float) -> float:
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_in_out_cubic(x: float) -> float:
    return ease_in_out(x)


EASINGS: dict[str, Callable[[float], float]] = {
    "linear": linear, "ease_in": ease_in, "ease_out": ease_out,
    "ease_in_out": ease_in_out, "cubic": cubic, "smoothstep": smoothstep,
    "ease_in_out_cubic": ease_in_out_cubic,
}


def ramp(t: float, t0: float, dur: float, easing: str = "smoothstep") -> float:
    """0 before t0, eased 1 after t0+dur."""
    if dur <= 0:
        return 1.0 if t >= t0 else 0.0
    return EASINGS[easing]((t - t0) / dur)


def pulse(t: float, t0: float, decay: float = 0.55) -> float:
    """Sharp attack at t0, exponential decay after."""
    return 0.0 if t < t0 else math.exp(-(t - t0) / decay)


def fade_envelope(t: float, duration: float, fade_in: float = 0.8,
                  fade_out: float = 0.8) -> float:
    """0->1 at the start, 1->0 at the end (seamless-loop friendly)."""
    return ramp(t, 0.0, fade_in) * (1.0 - ramp(t, duration - fade_out, fade_out))


@dataclass
class Keyframe:
    time: float
    value: float
    easing: str = "smoothstep"


@dataclass
class Track:
    """One animated scalar: sorted keyframes, interpolated by time."""

    keyframes: list[Keyframe] = field(default_factory=list)

    def add(self, time: float, value: float, easing: str = "smoothstep") -> "Track":
        self.keyframes.append(Keyframe(time, value, easing))
        self.keyframes.sort(key=lambda k: k.time)
        return self

    def value_at(self, t: float) -> float:
        if not self.keyframes:
            return 0.0
        if t <= self.keyframes[0].time:
            return self.keyframes[0].value
        if t >= self.keyframes[-1].time:
            return self.keyframes[-1].value
        for a, b in zip(self.keyframes, self.keyframes[1:]):
            if a.time <= t <= b.time:
                k = EASINGS[b.easing]((t - a.time) / (b.time - a.time))
                return a.value + (b.value - a.value) * k
        return self.keyframes[-1].value


@dataclass
class Timeline:
    """Multiple concurrent tracks plus delayed events."""

    tracks: dict[str, Track] = field(default_factory=dict)
    events: list[tuple[float, str]] = field(default_factory=list)

    def track(self, name: str) -> Track:
        return self.tracks.setdefault(name, Track())

    def at(self, time: float, event: str) -> "Timeline":
        self.events.append((time, event))
        self.events.sort()
        return self

    def values_at(self, t: float) -> dict[str, float]:
        return {name: tr.value_at(t) for name, tr in self.tracks.items()}

    def events_between(self, t0: float, t1: float) -> list[str]:
        return [name for when, name in self.events if t0 <= when < t1]
