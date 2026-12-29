#!/usr/bin/env python3
"""
order_book.py — procedural Instagram reel renderer.

A dark matching-engine ring rendered in tiny words, order packets that
stream in and orbit one step per beat, a glowing core that flares on
every match, ticker dust, and a throughput burst — with a fake code
editor panel at the bottom whose highlighted line cues each event.

Deterministic: every frame is a pure function of t (seconds).
Silent output; add library audio in the Instagram app when posting.

Setup (once):
    pip install pillow numpy
    + ffmpeg on PATH  (Windows: winget install Gyan.FFmpeg)

Usage:
    python order_book_reel.py               # renders order_book_reel.mp4 + cover.jpg
    python order_book_reel.py --stills      # key frames -> frames/ (fast preview)
    python order_book_reel.py --frame 6.4 out.png

Tweak BPM / event beats / WORDS / palette at the top, re-run, done.
"""
import argparse
import math
import os
import random
import re
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---------------------------------------------------------------- constants
W, H = 1080, 1920
FPS = 30
SCENE_H = 1440                     # top 75% is the scene, bottom 25% code

BPM = 96
BEAT = 60 / BPM                    # a step on every kick
TOTAL_BEATS = 28
DURATION = TOTAL_BEATS * BEAT      # 17.5 s, loops seamlessly

# event timeline (seconds) — these are the constants shown in the panel
FORM = 0 * BEAT                    # grooves first, then orders
STREAM = 2 * BEAT                  # bids from the left, asks right
ORBIT = 6 * BEAT                   # price discovery, clockwise
MATCH = 10 * BEAT                  # where a bid meets an ask
DUST = 12 * BEAT                   # ticker dust settles over it
DEPTH = 14 * BEAT                  # the ladder remembers size
BURST = 20 * BEAT                  # four hundred thousand a second
SETTLE = 24 * BEAT                 # ripples out, the book stays
RESET = 26 * BEAT                  # dim back to the first frame

CX, CY = W // 2, 850               # ring centre
RX, RY = 425, 275                  # ring radii (perspective ellipse)

# palette
BG_TOP = (5, 8, 14)
BG_BOT = (10, 14, 24)
CYAN = (94, 234, 255)
CYAN_DIM = (46, 120, 145)
AMBER = (255, 183, 77)
AMBER_DIM = (150, 104, 44)
INK = (205, 220, 235)
FAINT = (90, 110, 135)

def _find_font(candidates):
    for p in candidates:
        if os.path.exists(p):
            return p
    return None  # Pillow's built-in bitmap font is the last resort

_WIN = os.environ.get("WINDIR", r"C:\Windows") + r"\Fonts"
MONO = _find_font([f"{_WIN}\\consola.ttf", f"{_WIN}\\cour.ttf",
                   "/System/Library/Fonts/Menlo.ttc",
                   "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"])
MONO_B = _find_font([f"{_WIN}\\consolab.ttf", f"{_WIN}\\courbd.ttf",
                     "/System/Library/Fonts/Menlo.ttc",
                     "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"]) or MONO
SANS = _find_font([f"{_WIN}\\segoeui.ttf", f"{_WIN}\\arial.ttf",
                   "/System/Library/Fonts/Helvetica.ttc",
                   "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]) or MONO
SANS_B = _find_font([f"{_WIN}\\segoeuib.ttf", f"{_WIN}\\arialbd.ttf",
                     "/System/Library/Fonts/Helvetica.ttc",
                     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]) or MONO_B

WORDS = ["bid", "ask", "match", "fill", "latency", "ring", "buffer",
         "kafka", "flink", "spring", "java", "queue", "price", "size",
         "tick", "book", "core", "3us", "400k", "order", "trade"]

rng = random.Random(42)

# ---------------------------------------------------------------- helpers
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)

def ease_out(x):
    return 1 - (1 - clamp(x)) ** 3

def ramp(t, t0, dur):
    """0 before t0, eased 1 after t0+dur."""
    return smooth((t - t0) / dur)

def pulse(t, t0, decay=0.55):
    """Sharp attack at t0, exponential decay after."""
    if t < t0:
        return 0.0
    return math.exp(-(t - t0) / decay)

def font(path, size):
    if path is None:
        return ImageFont.load_default()
    return ImageFont.truetype(path, size)

def ellipse_pt(theta, rx=RX, ry=RY, cx=CX, cy=CY):
    return cx + rx * math.cos(theta), cy + ry * math.sin(theta)

def scale_alpha(img, factor):
    if factor >= 0.999:
        return img
    a = img.getchannel("A").point(lambda v: int(v * factor))
    out = img.copy()
    out.putalpha(a)
    return out

def radial_glow(size, color, power=2.2):
    """Pre-rendered radial gradient sprite, transparent edges."""
    y, x = np.mgrid[0:size, 0:size]
    d = np.sqrt((x - size / 2) ** 2 + (y - size / 2) ** 2) / (size / 2)
    alpha = np.clip(1 - d, 0, 1) ** power
    arr = np.zeros((size, size, 4), dtype=np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = color
    arr[..., 3] = (alpha * 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")

GLOW_CYAN = radial_glow(512, CYAN)
GLOW_AMBER = radial_glow(512, AMBER)
GLOW_WHITE = radial_glow(512, (235, 248, 255), power=3.0)

def paste_glow(base, sprite, cx, cy, size, alpha):
    if alpha <= 0.01 or size < 4:
        return
    s = sprite.resize((int(size), int(size)), Image.BILINEAR)
    if alpha < 0.999:
        s = scale_alpha(s, alpha)
    base.alpha_composite(s, (int(cx - size / 2), int(cy - size / 2)))

# ---------------------------------------------------------------- static layers
def build_background():
    """Gradient + faint word-noise + vignette. Scene-sized."""
    grad = np.zeros((SCENE_H, W, 3), dtype=np.float32)
    for i in range(3):
        grad[..., i] = np.linspace(BG_TOP[i], BG_BOT[i], SCENE_H)[:, None]
    # soft radial light behind the ring
    y, x = np.mgrid[0:SCENE_H, 0:W]
    d = np.sqrt(((x - CX) / 620) ** 2 + ((y - CY) / 520) ** 2)
    light = np.clip(1 - d, 0, 1) ** 2 * 26
    grad += light[..., None] * np.array([0.35, 0.75, 1.0])
    # vignette
    dv = np.sqrt(((x - W / 2) / (W * 0.72)) ** 2 + ((y - SCENE_H / 2) / (SCENE_H * 0.72)) ** 2)
    grad *= np.clip(1.12 - 0.55 * dv ** 2, 0.35, 1.0)[..., None]
    img = Image.fromarray(np.clip(grad, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

    # faint word texture across the whole scene
    tex = Image.new("RGBA", (W, SCENE_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(tex)
    f = font(MONO, 15)
    r = random.Random(7)
    yy = 26
    while yy < SCENE_H - 20:
        xx = r.randint(-30, 10)
        while xx < W:
            w = r.choice(WORDS)
            a = r.randint(10, 34)
            col = CYAN if r.random() < 0.7 else AMBER
            d.text((xx, yy), w, font=f, fill=col + (a,))
            xx += int(d.textlength(w, font=f)) + r.randint(14, 46)
        yy += r.randint(26, 34)
    img.alpha_composite(tex)

    # floor reflection sheen under the ring
    sheen = Image.new("RGBA", (W, SCENE_H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sheen)
    sd.ellipse([CX - RX - 60, CY + RY - 30, CX + RX + 60, CY + RY + 150],
               fill=(40, 90, 120, 42))
    img.alpha_composite(sheen.filter(ImageFilter.GaussianBlur(38)))
    return img

def build_ring_texture():
    """Grooves + words laid along elliptical rings + hub. Scene-sized RGBA."""
    img = Image.new("RGBA", (W, SCENE_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = random.Random(11)

    # dark platter disc
    d.ellipse([CX - RX - 26, CY - RY - 18, CX + RX + 26, CY + RY + 18],
              fill=(8, 12, 20, 235))
    d.ellipse([CX - RX - 26, CY - RY - 18, CX + RX + 26, CY + RY + 18],
              outline=CYAN_DIM + (120,), width=2)

    # concentric grooves
    for k in range(15):
        s = 1.0 - k * 0.052
        a = 46 + (k % 3) * 22
        d.ellipse([CX - RX * s, CY - RY * s, CX + RX * s, CY + RY * s],
                  outline=(120, 170, 200, a), width=1)

    # words riding the grooves
    for ring_i, s in enumerate([0.97, 0.86, 0.75, 0.64, 0.53]):
        f = font(MONO, 16 if ring_i < 2 else 14)
        theta = r.uniform(0, 0.4)
        while theta < math.tau:
            w = r.choice(WORDS)
            x, y = ellipse_pt(theta, RX * s, RY * s)
            depth = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(theta))  # front brighter
            if r.random() < 0.16:
                col = AMBER
            elif r.random() < 0.55:
                col = CYAN
            else:
                col = INK
            a = int(r.randint(70, 165) * depth)
            tw = d.textlength(w, font=f)
            d.text((x - tw / 2, y - 8), w, font=f, fill=col + (a,))
            theta += (tw + r.randint(16, 40)) / (RX * s)

    # hub
    d.ellipse([CX - 118, CY - 74, CX + 118, CY + 74], fill=(12, 18, 30, 255),
              outline=CYAN_DIM + (160,), width=2)
    d.ellipse([CX - 86, CY - 53, CX + 86, CY + 53],
              outline=(120, 170, 200, 70), width=1)
    return img

def build_ladder(side):
    """Order-book ladder panel (bid cyan left / ask amber right)."""
    pw, ph = 252, 330
    img = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    col = CYAN if side == "bid" else AMBER
    d.rounded_rectangle([1, 1, pw - 2, ph - 2], 14,
                        fill=(10, 16, 26, 242), outline=col + (90,), width=1)
    f_head = font(MONO_B, 21)
    f_row = font(MONO, 19)
    d.text((18, 14), side.upper() + "S", font=f_head, fill=col + (235,))
    d.text((pw - 92, 16), "size", font=f_row, fill=FAINT + (200,))
    r = random.Random(3 if side == "bid" else 5)
    base = 24150 if side == "bid" else 24155
    step = -5 if side == "bid" else 5
    for i in range(8):
        y = 58 + i * 33
        size_frac = r.uniform(0.25, 1.0) * (1 - i * 0.07)
        bar_w = int((pw - 36) * size_frac)
        d.rounded_rectangle([18, y + 3, 18 + bar_w, y + 24], 5,
                            fill=col + (52,))
        price = base + step * i
        d.text((24, y), f"{price:,}", font=f_row, fill=INK + (225,))
        sz = str(r.randint(40, 980))
        d.text((pw - 24 - d.textlength(sz, font=f_row), y), sz,
               font=f_row, fill=col + (215,))
    return img

BG = build_background()
RING = build_ring_texture()
LADDER_BID = build_ladder("bid")
LADDER_ASK = build_ladder("ask")

# ticker dust particles: (x0, speed, phase, char, size)
DUST_P = []
_r = random.Random(99)
for _ in range(240):
    DUST_P.append((_r.uniform(0, W), _r.uniform(26, 74), _r.uniform(0, SCENE_H),
                   _r.choice("·.:+*"), _r.choice([13, 15, 17, 20]),
                   _r.random()))

# order packets: side, stream start offset, orbit lane, phase
PACKETS = []
for i in range(26):
    side = "bid" if i % 2 == 0 else "ask"
    PACKETS.append({
        "side": side,
        "delay": (i // 2) * 0.16,
        "lane": 0.80 + (i % 4) * 0.055,
        "phase": (i // 2) * 0.30,
        "speed": 1.0,
    })

# ---------------------------------------------------------------- code panel
CODE_LINES = [
    "BEAT = 60 / 96          # a step on every kick",
    "",
    "FORM = 0 * BEAT         # grooves first, then orders",
    "def form(t):",
    "    draw_grooves(words=[bid, ask, fill])",
    "    core.wake()         # 3 microseconds, p50",
    "",
    "STREAM = 2 * BEAT       # bids left, asks right",
    "def stream(t):",
    "    for order in feed:  # kafka in, ring buffer",
    "        order.fall_toward(ring)",
    "",
    "ORBIT = 6 * BEAT        # price discovery, clockwise",
    "def orbit(t):",
    "    step = floor(t / BEAT)",
    "    angle = ease(step)  # one step per beat",
    "",
    "MATCH = 10 * BEAT       # where a bid meets an ask",
    "def match(t):",
    "    if bid.price >= ask.price:",
    "        core.flare()    # a trade is born",
    "        ripple(ring)",
    "",
    "DUST = 12 * BEAT        # ticker dust over the book",
    "def dust(t):",
    "    snow_of_tickers()   # latency, made visible",
    "",
    "DEPTH = 14 * BEAT       # the ladder remembers size",
    "def depth(t):",
    "    ladder.light()      # size piles up quietly",
    "",
    "BURST = 20 * BEAT       # 400,000 orders a second",
    "def burst(t):",
    "    for _ in range(400_000):",
    "        match(t)        # and none of them wait",
    "",
    "SETTLE = 24 * BEAT      # ripples out, book stays",
    "def settle(t):",
    "    trail.fade()        # fills, forgiven",
    "    loop()              # the book never closes",
]

# (start_time, highlighted line index) — monotonic, scrolls one way
HIGHLIGHTS = [
    (0.0, 2), (1.0, 5),
    (STREAM, 7), (STREAM + 0.8, 10),
    (ORBIT, 12), (ORBIT + 0.8, 15),
    (MATCH, 17), (MATCH + 0.8, 20),
    (DUST, 23), (DUST + 0.8, 25),
    (DEPTH, 27), (DEPTH + 0.8, 29),
    (BURST, 31), (BURST + 0.9, 34),
    (SETTLE, 36), (SETTLE + 0.8, 38),
    (RESET, 39),
]

KEYWORDS = {"def", "for", "in", "if", "return", "range", "floor"}
TOKEN_RE = re.compile(r"(#.*$)|(\b\d[\d_]*(?:\.\d+)?\b)|([A-Za-z_][A-Za-z0-9_]*)|(\s+)|(.)")

def draw_code_line(d, x, y, line, f, dim=1.0):
    cx = x
    for m in TOKEN_RE.finditer(line):
        tok = m.group(0)
        if m.group(1):
            col = (106, 128, 112)          # comment, muted green-grey
        elif m.group(2):
            col = (255, 183, 77)           # numbers amber
        elif m.group(3):
            if tok in KEYWORDS:
                col = (198, 146, 255)      # keyword violet
            elif tok.isupper():
                col = (94, 234, 255)       # constants cyan
            else:
                col = (214, 226, 240)
        else:
            col = (150, 168, 190)
        col = tuple(int(c * dim) for c in col)
        d.text((cx, y), tok, font=f, fill=col + (255,))
        cx += d.textlength(tok, font=f)

_scroll_state = {"y": 0.0}

def draw_panel(img, t):
    top = SCENE_H
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, top, W, H], fill=(13, 17, 27, 255))
    d.line([0, top, W, top], fill=(52, 72, 96, 255), width=2)

    # header
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        cx = 44 + i * 42
        d.ellipse([cx - 11, top + 24, cx + 11, top + 46], fill=c + (255,))
    f_name = font(MONO, 27)
    d.text((196, top + 20), "order_book.py", font=f_name, fill=INK + (255,))
    f_run = font(MONO, 24)
    label = "● running   30.0 fps"
    tw = d.textlength(label, font=f_run)
    d.text((W - 40 - tw, top + 22), label, font=f_run, fill=(74, 222, 128, 255))
    d.line([0, top + 66, W, top + 66], fill=(36, 48, 66, 255), width=1)

    # which line is live
    live = 0
    for start, idx in HIGHLIGHTS:
        if t >= start:
            live = idx
    line_h = 43
    view_top = top + 82
    visible = (H - view_top - 14) // line_h
    # scroll so the live line sits ~40% down; ease between targets by
    # deriving scroll purely from t (find previous/next highlight)
    def target_for(idx):
        return clamp(idx - visible * 0.4, 0, max(0, len(CODE_LINES) - visible))
    prev_t, prev_idx, next_t, next_idx = 0.0, live, None, live
    for start, idx in HIGHLIGHTS:
        if start <= t:
            prev_t, prev_idx = start, idx
        elif next_t is None:
            next_t, next_idx = start, idx
    scroll = target_for(prev_idx)
    if next_t is not None and next_idx != prev_idx:
        # glide during the 0.45 s before the next cue lands
        k = smooth((t - (next_t - 0.45)) / 0.45)
        scroll = scroll * (1 - k) + target_for(next_idx) * k
    if t < 0.5:  # loop reset: jump back to top with the fade
        scroll *= smooth(t / 0.5)

    f_code = font(MONO, 29)
    f_num = font(MONO, 24)
    first = int(math.floor(scroll))
    frac = scroll - first
    for row in range(visible + 2):
        idx = first + row
        if idx < 0 or idx >= len(CODE_LINES):
            continue
        y = view_top + (row - frac) * line_h
        if y < view_top - line_h or y > H - 20:
            continue
        if idx == live:
            d.rectangle([0, y - 4, W, y + line_h - 6], fill=(31, 58, 102, 255))
            d.rectangle([0, y - 4, 5, y + line_h - 6], fill=CYAN + (255,))
        num = str(idx + 1)
        d.text((86 - d.textlength(num, font=f_num), y + 3), num,
               font=f_num, fill=(92, 110, 134, 255))
        draw_code_line(d, 118, y, CODE_LINES[idx], f_code,
                       dim=1.0 if idx == live else 0.82)

# ---------------------------------------------------------------- scene
def packet_pos(p, t):
    """Return (x, y, state) — state: 'wait' | 'stream' | 'orbit'."""
    t_stream = STREAM + p["delay"]
    t_orbit = ORBIT + p["delay"] * 0.6
    lane_rx, lane_ry = RX * p["lane"], RY * p["lane"]
    if t < t_stream:
        return None
    entry_theta = -math.pi / 2 + (p["phase"] if p["side"] == "bid" else -p["phase"])
    ex, ey = ellipse_pt(entry_theta, lane_rx, lane_ry)
    if t < t_orbit:
        # stream in along a curved path from the top corners
        k = ease_out((t - t_stream) / max(0.001, t_orbit - t_stream))
        sx = 90 if p["side"] == "bid" else W - 90
        sy = 150
        mx, my = (sx + ex) / 2, min(sy, ey) - 90
        x = (1 - k) ** 2 * sx + 2 * (1 - k) * k * mx + k ** 2 * ex
        y = (1 - k) ** 2 * sy + 2 * (1 - k) * k * my + k ** 2 * ey
        return x, y, "stream"
    # orbit: one eased step per beat, clockwise for bids, counter for asks
    ot = t - t_orbit
    steps = ot / BEAT
    whole = math.floor(steps)
    frac = smooth(clamp((steps - whole) / 0.42))   # move, then settle
    travelled = (whole + frac) * (math.tau / 16)
    direction = 1 if p["side"] == "bid" else -1
    theta = entry_theta + direction * travelled
    x, y = ellipse_pt(theta, lane_rx, lane_ry)
    return x, y, "orbit"

def render_frame(t):
    img = BG.copy()

    # global loop fade: dim at very start/end so last frame -> first
    loop_k = smooth(t / 0.9) * (1 - smooth((t - RESET) / (DURATION - RESET)) * 0.0)
    form_k = ramp(t, FORM, 2.2 * BEAT)
    settle_dim = 1 - 0.72 * ramp(t, RESET, DURATION - RESET)
    packet_k = 1 - ramp(t, RESET, DURATION - RESET)

    # ring, revealed by a sweeping arc mask during FORM
    ring = scale_alpha(RING, (0.25 + 0.75 * form_k) * settle_dim)
    if form_k < 1.0:
        mask = Image.new("L", (W, SCENE_H), 0)
        md = ImageDraw.Draw(mask)
        sweep = -90 + 360 * ease_out(form_k)
        md.pieslice([CX - RX - 90, CY - RY - 90, CX + RX + 90, CY + RY + 90],
                    start=-90, end=sweep, fill=255)
        md.ellipse([CX - 150, CY - 105, CX + 150, CY + 105], fill=255)
        a = np.array(ring.getchannel("A"), dtype=np.float32)
        m = np.array(mask, dtype=np.float32) / 255.0
        ring.putalpha(Image.fromarray((a * (0.18 + 0.82 * m)).astype(np.uint8)))
    img.alpha_composite(ring, (0, 0))

    # ladders in front of the platter; dim ghosts until DEPTH lights them
    depth_k = ramp(t, DEPTH, 1.6 * BEAT)
    ghost = 0.42 + 0.58 * depth_k
    for ladder, lx in [(LADDER_BID, 56), (LADDER_ASK, W - 56 - 252)]:
        ly = int(292 - 24 * (1 - depth_k))
        img.alpha_composite(scale_alpha(ladder, ghost * settle_dim), (lx, ly))

    glow = Image.new("RGBA", (W, SCENE_H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)

    # match flares: on MATCH and every 2 beats after, until BURST
    flare = pulse(t, MATCH, 0.5)
    mt = MATCH + 2 * BEAT
    while mt < BURST:
        flare = max(flare, 0.75 * pulse(t, mt, 0.45))
        mt += 2 * BEAT
    burst_k = ramp(t, BURST, 1.2 * BEAT)
    burst_pulse = pulse(t, BURST, 0.9)
    core_breath = 0.5 + 0.5 * math.sin(t / BEAT * math.pi)  # beat breathing

    # ripples from each match + big burst ripple
    ripple_times = [MATCH + 2 * BEAT * i for i in range(5)] + [BURST, BURST + BEAT]
    for rt in ripple_times:
        age = t - rt
        if 0 <= age < 1.6:
            k = age / 1.6
            rr = 0.25 + 0.95 * ease_out(k)
            a = int(150 * (1 - k) ** 1.6)
            gd.ellipse([CX - RX * rr, CY - RY * rr, CX + RX * rr, CY + RY * rr],
                       outline=CYAN + (a,), width=3)

    # core glow + orb
    core_alpha = (0.34 + 0.20 * core_breath + 0.55 * flare + 0.6 * burst_pulse)
    core_alpha = clamp(core_alpha) * settle_dim * (0.3 + 0.7 * form_k)
    paste_glow(glow, GLOW_CYAN, CX, CY, 560 + 260 * flare + 320 * burst_pulse,
               core_alpha * 0.85)
    paste_glow(glow, GLOW_WHITE, CX, CY, 300 + 200 * flare, core_alpha * 0.8)

    # packets + trails
    burst_extra = burst_k * (1 - ramp(t, SETTLE, 2 * BEAT))
    for p in PACKETS:
        pos = packet_pos(p, t)
        if pos is None:
            continue
        x, y, state = pos
        col = CYAN if p["side"] == "bid" else AMBER
        # trail: sample the recent past
        pts = []
        for back in (0.30, 0.22, 0.15, 0.08, 0.0):
            pp = packet_pos(p, t - back)
            if pp:
                pts.append((pp[0], pp[1]))
        for a, b in zip(pts, pts[1:]):
            if math.dist(a, b) < 130:
                gd.line([a, b], fill=col + (int(110 * packet_k),), width=3)
        r_dot = 7 + 3 * burst_extra
        gd.ellipse([x - r_dot, y - r_dot, x + r_dot, y + r_dot],
                   fill=col + (int(255 * packet_k),))
        gd.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 255, 255, int(255 * packet_k)))
        paste_glow(glow, GLOW_CYAN if p["side"] == "bid" else GLOW_AMBER,
                   x, y, 92, 0.5 * settle_dim * packet_k)

    # burst: extra fast orbiters appear
    if burst_extra > 0.02:
        for i in range(46):
            theta = i * (math.tau / 46) + (t - BURST) * 2.6 * (1 if i % 2 else -1)
            lane = 0.72 + (i % 5) * 0.07
            x, y = ellipse_pt(theta, RX * lane, RY * lane)
            col = CYAN if i % 2 else AMBER
            gd.ellipse([x - 4, y - 4, x + 4, y + 4],
                       fill=col + (int(230 * burst_extra),))

    # fill markers: trail of small ticks where packets have matched
    if t > MATCH:
        n_ticks = int(clamp((t - MATCH) / (2 * BEAT), 0, 9))
        fade = 1 - ramp(t, SETTLE + BEAT, 2 * BEAT)
        for i in range(n_ticks):
            theta = math.pi / 2 + i * 0.42
            x, y = ellipse_pt(theta, RX * 0.985, RY * 0.985)
            gd.ellipse([x - 5, y - 5, x + 5, y + 5],
                       fill=(140, 255, 190, int(200 * fade * settle_dim)))

    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(6)))
    img.alpha_composite(glow)  # crisp cores on top of the blur

    d = ImageDraw.Draw(img, "RGBA")

    # core orb face + latency label
    orb_r = 54 + 10 * flare + 14 * burst_pulse
    d.ellipse([CX - orb_r, CY - orb_r * 0.88, CX + orb_r, CY + orb_r * 0.88],
              fill=(16, 26, 40, 235), outline=CYAN + (200,), width=2)
    f_core = font(MONO_B, 34)
    label = "3µs"
    tw = d.textlength(label, font=f_core)
    d.text((CX - tw / 2, CY - 24), label, font=f_core, fill=(235, 250, 255, 255))
    f_sub = font(MONO, 17)
    sub = "p50 match"
    tw = d.textlength(sub, font=f_sub)
    d.text((CX - tw / 2, CY + 13), sub, font=f_sub, fill=CYAN + (210,))

    # title, top centre
    f_title = font(MONO_B, 30)
    title = "A X I O M X"
    tw = d.textlength(title, font=f_title)
    d.text((CX - tw / 2, 86), title, font=f_title,
           fill=INK + (int(215 * form_k * settle_dim),))
    f_tsub = font(MONO, 20)
    tsub = "matching engine · order book"
    tw = d.textlength(tsub, font=f_tsub)
    d.text((CX - tw / 2, 128), tsub, font=f_tsub,
           fill=FAINT + (int(200 * form_k * settle_dim),))

    # throughput counter during BURST
    if t >= BURST - 0.2:
        k = ease_out((t - BURST) / (2.6 * BEAT))
        count = int(400_000 * k)
        fade = (1 - ramp(t, SETTLE + 1.2 * BEAT, 1.6 * BEAT)) * settle_dim
        if fade > 0.02:
            f_big = font(MONO_B, 76)
            txt = f"{count:,}"
            tw = d.textlength(txt, font=f_big)
            paste_glow(img, GLOW_CYAN, CX, 300, 620, 0.35 * fade)
            d = ImageDraw.Draw(img, "RGBA")
            d.text((CX - tw / 2, 252), txt, font=f_big,
                   fill=(240, 252, 255, int(255 * fade)))
            f_cap = font(MONO, 24)
            cap = "orders / second"
            tw = d.textlength(cap, font=f_cap)
            d.text((CX - tw / 2, 342), cap, font=f_cap,
                   fill=CYAN + (int(230 * fade),))

    # ticker dust
    dust_k = ramp(t, DUST, 2 * BEAT) * (1 - 0.7 * ramp(t, RESET, DURATION - RESET))
    if dust_k > 0.02:
        for (x0, speed, phase, ch, size, seed) in DUST_P:
            y = (phase + max(0.0, t - DUST) * speed) % (SCENE_H + 40) - 20
            x = x0 + 26 * math.sin(t * 0.7 + seed * 9)
            twinkle = 0.45 + 0.55 * abs(math.sin(t * 1.7 + seed * 20))
            a = int(150 * dust_k * twinkle)
            col = CYAN if seed < 0.75 else AMBER
            d.text((x, y), ch, font=font(MONO, size), fill=col + (a,))

    # beat flash: a hairline pulse on the ring each beat
    beat_phase = (t / BEAT) % 1.0
    if t > ORBIT and beat_phase < 0.18:
        a = int(90 * (1 - beat_phase / 0.18) * settle_dim)
        d.ellipse([CX - RX - 8, CY - RY - 8, CX + RX + 8, CY + RY + 8],
                  outline=CYAN + (a,), width=2)

    # assemble full frame
    frame = Image.new("RGBA", (W, H), (8, 11, 18, 255))
    frame.alpha_composite(img, (0, 0))
    draw_panel(frame, t)
    return frame.convert("RGB")

# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--frame", type=float, default=None)
    ap.add_argument("out", nargs="?", default=None)
    args = ap.parse_args()
    here = os.path.dirname(os.path.abspath(__file__))

    if args.frame is not None:
        render_frame(args.frame).save(args.out or f"{here}/frames/frame.png")
        print("saved", args.out)
        return

    if args.stills:
        os.makedirs(f"{here}/frames", exist_ok=True)
        for name, t in [("01-form", 0.8), ("02-stream", 2.6), ("03-orbit", 5.2),
                        ("04-match", MATCH + 0.15), ("05-dust-depth", 10.6),
                        ("06-burst", BURST + 1.9), ("07-settle", 16.0),
                        ("08-loop-end", DURATION - 0.05)]:
            render_frame(t).save(f"{here}/frames/{name}.png")
            print(name, t)
        return

    if args.render or True:  # bare `python order_book_reel.py` renders
        if not shutil.which("ffmpeg"):
            sys.exit("ffmpeg not found on PATH. Windows: winget install Gyan.FFmpeg, then reopen the terminal.")
        total = int(DURATION * FPS)
        mp4 = f"{here}/order_book_reel.mp4"
        cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
               "-an", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
               "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        cover_t = BURST + 1.9
        for i in range(total):
            t = i / FPS
            frame = render_frame(t)
            proc.stdin.write(frame.tobytes())
            if abs(t - cover_t) < 1 / FPS / 2:
                frame.save(f"{here}/cover.jpg", quality=92)
            if i % 60 == 0:
                print(f"{i}/{total}", flush=True)
        proc.stdin.close()
        proc.wait()
        print("done", mp4, os.path.getsize(mp4))
        return


if __name__ == "__main__":
    main()
