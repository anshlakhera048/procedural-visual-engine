"""Particle framework example: burst + directional emitters.

Run:  python examples/custom_particles.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image, ImageDraw  # noqa: E402

from engine.particles import (ParticleSystem, burst_emitter,  # noqa: E402
                              directional_emitter)
from engine.randomization import make_rng  # noqa: E402

rng = make_rng(42)
system = ParticleSystem(capacity=3000, gravity=(0, 260), drag=0.4,
                        bounds=(1080, 1920))
burst_emitter(system, rng, (540, 700), 500, lifetime=(2.5, 4.5))
directional_emitter(system, rng, (540, 100), 300, direction_deg=90)

img = Image.new("RGB", (540, 960), (8, 10, 20))
for step in range(90):  # 3 seconds at 30 fps
    system.step(1 / 30)
    if step == 45:
        burst_emitter(system, rng, (270, 480), 400, lifetime=(1.5, 3.0))
d = ImageDraw.Draw(img, "RGBA")
opacity = system.opacity()
for (x, y), size, alpha, alive in zip(system.pos, system.size, opacity,
                                      system.alive):
    if alive:
        r = size * 1.6
        d.ellipse([x / 2 - r, y / 2 - r, x / 2 + r, y / 2 + r],
                  fill=(255, 200, 110, int(255 * alpha)))
img.save("custom_particles.png")
print(f"alive particles: {system.alive_count}; saved custom_particles.png")
