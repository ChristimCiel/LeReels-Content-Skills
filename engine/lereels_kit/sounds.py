# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Sound effects: computed here, or taken from public-domain recordings, in the character of the video's look.
Every video gets its own pitch, length and colour of each sound."""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import Problem, media
from .media import RATE
from .paint import ASSETS, rand

# How loud each sound is next to the voice, in decibels.
LEVEL = {
    "boom": -1, "thump": -7, "thud": -5, "drop": -3, "stop": -4, "whoosh": -6, "swish": -9, "riser": -11, "air": -13, "pop": -7, "bubble": -8, "click": -8, "tick": -12, "ticks": -12, "key": -15,
    "ding": -9, "shine": -12, "success": -8, "wrong": -8, "shutter": -7, "snap": -7, "paper": -9, "pen": -12, "rip": -7, "stamp": -4, "glitch": -9, "zap": -9, "blip": -11, "party": -7, "beep": -13, "heart": -5,
}  # fmt: skip
KITS = {  # pitch, brightness (0 dull - 1 bright), room (0 dry - 1 large), and which family some sounds come from
    "punch": dict(pitch=0.94, bright=0.9, room=0.12, chip=False),
    "pop": dict(pitch=1.14, bright=0.85, room=0.10, chip=False),
    "soft": dict(pitch=1.0, bright=0.45, room=0.22, chip=False),
    "tech": dict(pitch=1.05, bright=1.0, room=0.20, chip=False),
    "film": dict(pitch=0.80, bright=0.5, room=0.55, chip=False),
    "paper": dict(pitch=1.0, bright=0.7, room=0.14, chip=False),
    "arcade": dict(pitch=1.0, bright=1.0, room=0.0, chip=True),
}


@lru_cache(maxsize=1)
def _samples() -> dict[str, np.ndarray]:
    with np.load(ASSETS / "sounds.npz") as pack:
        return {k: pack[k].astype(np.float32) / 32768 for k in pack.files}


def _time(seconds: float) -> np.ndarray:
    return np.arange(int(seconds * RATE), dtype=np.float32) / RATE


def _sweep(f0: float, f1: float, seconds: float, bend: float = 3.0) -> np.ndarray:
    """A tone that slides from one pitch to another, fast at first."""
    t = _time(seconds)
    f = f1 + (f0 - f1) * np.exp(-bend * t / seconds * 2)
    return np.sin(2 * np.pi * np.cumsum(f) / RATE).astype(np.float32)


def _fall(n: int, seconds: float) -> np.ndarray:
    return np.exp(-np.arange(n, dtype=np.float32) / RATE / seconds)


def _air(seconds: float, path: list[tuple[float, float, float]], shape: list[tuple[float, float]], seed: int, wide: float = 0.8) -> np.ndarray:
    """Noise whose colour travels. path: (share of the time, middle in Hz, width in octaves); shape: loudness over time."""
    n, size, hop = int(seconds * RATE), 1024, 256
    dice = np.random.default_rng(seed)
    frames = n // hop + 5
    f = np.fft.rfftfreq(size, 1 / RATE)
    octave = np.log2(np.maximum(f, 20))
    u = np.clip(np.arange(frames) * hop / n, 0, 1)
    mid = np.interp(u, [p[0] for p in path], [math.log2(p[1]) for p in path])
    span = np.interp(u, [p[0] for p in path], [p[2] for p in path])
    weight = np.exp(-(((octave[None, :] - mid[:, None]) / span[:, None]) ** 2)) * (f[None, :] / 1000 + 0.2) ** -0.35
    window = np.hanning(size).astype(np.float32)
    out = np.zeros((frames * hop + size, 2), np.float32)
    shared = dice.standard_normal((frames, len(f), 2))
    for ch in range(2):
        own = dice.standard_normal((frames, len(f), 2))
        z = shared * (1 - wide * 0.5) + own * wide * 0.5
        pieces = np.fft.irfft((z[..., 0] + 1j * z[..., 1]) * weight, size, axis=1).astype(np.float32) * window
        for k in range(frames):
            out[k * hop : k * hop + size, ch] += pieces[k]
    out = out[size // 2 : size // 2 + n]
    env = np.interp(np.arange(len(out)) / n, [s[0] for s in shape], [s[1] for s in shape]).astype(np.float32)
    return out * env[:, None] / max(np.abs(out).max(), 1e-6)


def _bell(freq: float, seconds: float, metal: float = 1.0) -> np.ndarray:
    t = _time(seconds)
    parts = [(1.0, 1.0, 1.0), (2.0, 0.55, 0.7), (3.01, 0.32 * metal, 0.45), (4.17, 0.22 * metal, 0.3), (5.43, 0.13 * metal, 0.2), (6.79, 0.08 * metal, 0.12)]
    out = sum(a * np.sin(2 * np.pi * freq * r * t) * np.exp(-t / (seconds * 0.28 * d)) for r, a, d in parts if freq * r < 18000)
    return (out * np.minimum(t / 0.002, 1)).astype(np.float32)


def _square(freq: float, seconds: float, duty: float = 0.5) -> np.ndarray:
    t = _time(seconds)
    return (np.where((t * freq) % 1 < duty, 1.0, -1.0) * np.exp(-t / (seconds * 0.6))).astype(np.float32)


def _pair(x: np.ndarray, pan: float = 0.0) -> np.ndarray:
    if x.ndim == 2:
        return x
    return np.stack([x * math.cos((pan + 1) * math.pi / 4) * 1.414, x * math.sin((pan + 1) * math.pi / 4) * 1.414], axis=1).astype(np.float32)


def _add(*parts: tuple[np.ndarray, float, float]) -> np.ndarray:
    """Lay sounds over each other: (sound, start in seconds, loudness)."""
    pairs = [(_pair(x), int(at * RATE), g) for x, at, g in parts]
    out = np.zeros((max(a + len(x) for x, a, _ in pairs), 2), np.float32)
    for x, a, g in pairs:
        out[a : a + len(x)] += x * g
    return out


def _speed(x: np.ndarray, k: float) -> np.ndarray:
    """Higher and shorter (k > 1) or lower and longer."""
    if abs(k - 1) < 0.01:
        return x
    at = np.arange(0, len(x) - 1, k)
    if x.ndim == 1:
        return np.interp(at, np.arange(len(x)), x).astype(np.float32)
    return np.stack([np.interp(at, np.arange(len(x)), x[:, c]) for c in range(2)], axis=1).astype(np.float32)


def _tone(x: np.ndarray, bright: float, room: float, seed: int) -> np.ndarray:
    """The kit's colour: how dull it is, and the space around it."""
    x = _pair(x)
    tail = int((0.12 + 0.9 * room) * RATE) if room > 0.02 else 0
    n = len(x) + tail
    size = 2 ** math.ceil(math.log2(n + 1))
    f = np.fft.rfftfreq(size, 1 / RATE)
    cut = 1400 * (12 ** bright)
    curve = 1 / np.sqrt(1 + (f / cut) ** 4) if bright < 0.98 else np.ones_like(f)
    z = np.fft.rfft(x, size, axis=0) * curve[:, None]
    if tail:
        dice = np.random.default_rng(seed + 99)
        echo = dice.standard_normal((tail, 2)).astype(np.float32) * np.exp(-np.arange(tail) / RATE / (0.05 + 0.32 * room))[:, None]
        echo[: int(0.008 * RATE)] = 0
        echo /= np.sqrt((echo**2).sum(axis=0, keepdims=True)) + 1e-9
        dull = 1 / np.sqrt(1 + (f / 5200) ** 2)
        z = z * (1 + 0j) + z * np.fft.rfft(echo, size, axis=0) * dull[:, None] * (0.25 + 0.75 * room)
    return np.fft.irfft(z, size, axis=0)[:n].astype(np.float32)


# ---------------------------------------------------------------- the recipes


def _build(name: str, kit: str, seed: int) -> np.ndarray:
    k, r = KITS[kit], [rand(seed * 1.31 + j * 7.7) for j in range(8)]
    p, s = k["pitch"] * (0.93 + 0.14 * r[0]), _samples()
    pick = lambda *names: s[names[int(r[1] * len(names)) % len(names)]]  # noqa: E731
    long = 0.9 + 0.25 * r[2]
    if k["chip"]:
        chip = {
            "pop": lambda: _add((_square(620 * p, 0.05, 0.25), 0, 0.8), (_square(930 * p, 0.07, 0.25), 0.045, 0.8)),
            "bubble": lambda: _add((_square(494 * p, 0.05, 0.5), 0, 0.8), (_square(740 * p, 0.06, 0.5), 0.05, 0.8)),
            "ding": lambda: _add((_square(988 * p, 0.08, 0.5), 0, 0.7), (_square(1319 * p, 0.34, 0.5), 0.08, 0.7)),
            "success": lambda: _add(*[(_square(f * p, 0.10 if j < 3 else 0.3, 0.5), j * 0.085, 0.7) for j, f in enumerate((523, 659, 784, 1047))]),
            "wrong": lambda: _add((_square(233 * p, 0.14, 0.5), 0, 0.8), (_square(165 * p, 0.26, 0.5), 0.13, 0.8)),
            "boom": lambda: _add((np.sign(_sweep(260 * p, 45, 0.36)) * _fall(int(0.36 * RATE), 0.12), 0, 0.8), (_crush(_air(0.32, [(0, 2500, 2.5), (1, 400, 2)], [(0, 1), (1, 0)], seed), 7), 0, 0.7)),
            "whoosh": lambda: _crush(_air(0.3 * long, [(0, 500, 1), (0.6, 4500, 1), (1, 1500, 1)], [(0, 0), (0.5, 1), (1, 0)], seed), 6),
            "swish": lambda: _crush(_air(0.17, [(0, 1500, 1), (1, 7000, 1)], [(0, 0), (0.6, 1), (1, 0)], seed), 6),
            "tick": lambda: _square(1760 * p, 0.022, 0.25),
            "key": lambda: _square((880 + 330 * r[3]) * p, 0.03, 0.25),
            "click": lambda: _square(1320 * p, 0.03, 0.5),
            "shine": lambda: _add(*[(_square(f * p, 0.09, 0.25), j * 0.05, 0.5) for j, f in enumerate((1319, 1568, 2093, 2637))]),
        }.get(name)
        if chip:
            return _pair(chip())
    recipes = {
        "whoosh": lambda: _air(0.42 * long, [(0, 320 * p, 1.1), (0.55, 2600 * p * (0.8 + 0.6 * r[3]), 1.0), (1, 700 * p, 1.2)], [(0, 0), (0.18, 0.18), (0.5, 1), (0.68, 0.55), (1, 0)], seed) * _pan(0.42 * long, r[4] > 0.5),
        "swish": lambda: _air(0.24 * long, [(0, 1400 * p, 0.8), (0.5, 5200 * p, 0.9), (1, 2600 * p, 0.8)], [(0, 0), (0.42, 1), (1, 0)], seed) * _pan(0.24 * long, r[4] > 0.5),
        "riser": lambda: _add((_air(1.5, [(0, 260, 1.0), (1, 7600 * p, 1.1)], [(0, 0.02), (0.6, 0.25), (0.97, 1), (1, 0)], seed), 0, 0.8), (_rise(180 * p, 1.5), 0, 0.35)),
        "boom": lambda: _add((np.tanh(_sweep(165 * p, 40 * p, 0.75 * long, 4) * _fall(int(0.75 * long * RATE), 0.23) * 1.9), 0, 1.0), (_air(0.10, [(0, 2600, 2), (1, 500, 2)], [(0, 1), (0.2, 0.4), (1, 0)], seed), 0, 0.42), (_air(0.5, [(0, 300, 1.4), (1, 120, 1)], [(0, 0.7), (1, 0)], seed + 1), 0, 0.3)),
        "thump": lambda: _add((np.tanh(_sweep(130 * p, 58 * p, 0.2, 3.5) * _fall(int(0.2 * RATE), 0.07) * 1.5), 0, 1.0), (pick("click_005", "toggle_001"), 0, 0.10)),
        "thud": lambda: _add((np.tanh(_sweep(190 * p, 62 * p, 0.24, 4) * _fall(int(0.24 * RATE), 0.075) * 1.7), 0, 1.0), (_air(0.12, [(0, 1500, 1.8), (1, 300, 1.4)], [(0, 1), (0.3, 0.3), (1, 0)], seed), 0, 0.5)),
        "drop": lambda: _add((np.tanh(_sweep(210 * p, 30, 1.1, 2.2) * _fall(int(1.1 * RATE), 0.42) * 2.0), 0.0, 1.0), (_air(0.35, [(0, 5000, 1.2), (1, 600, 1.4)], [(0, 1), (0.2, 0.5), (1, 0)], seed), 0, 0.4)),
        "stop": lambda: _add((_speed(pick("scratch_004", "scratch_005"), 0.9 * p), 0, 0.75), (_slow(330 * p, 0.42), 0, 0.55), (_sweep(120, 45, 0.3) * _fall(int(0.3 * RATE), 0.09), 0.34, 0.8)),
        "air": lambda: _air(0.95 * long, [(0, 500 * p, 1.2), (0.4, 1500 * p, 1.4), (1, 700 * p, 1.2)], [(0, 0), (0.32, 1), (0.6, 0.4), (1, 0)], seed, 1.0),
        "pop": lambda: _add((_sweep(300 * p, (820 + 260 * r[3]) * p, 0.075, 2) * _fall(int(0.075 * RATE), 0.022), 0, 1.0), (_speed(pick("drop_002", "drop_003", "drop_004", "drop_001"), p), 0, 0.55)),
        "bubble": lambda: _add((_sweep(260 * p, 1150 * p, 0.09, 1.6) * _fall(int(0.09 * RATE), 0.030), 0, 1.0), (_sweep(420 * p, 1500 * p, 0.06, 1.6) * _fall(int(0.06 * RATE), 0.02), 0.07, 0.55)),
        "click": lambda: _add((_speed(pick("mouseclick1", "click3", "click1"), p), 0, 1.0), (_speed(pick("click_005", "click_003"), 0.8 * p), 0.075, 0.6)),
        "tick": lambda: _speed(pick("tick_001", "tick_002", "tick_004", "rollover1", "rollover4"), p),
        "ticks": lambda: _ticks(_speed(pick("tick_001", "tick_002", "tick_004"), p)),
        "key": lambda: _speed(pick("click1", "click3", "click5", "switch3", "switch12", "switch25"), (0.92 + 0.2 * r[3]) * p),
        "ding": lambda: _add((_bell(1568 * p, 1.1), 0, 0.8), (_bell(2093 * p, 0.9), 0.07 if r[3] > 0.5 else 0.0, 0.45)),
        "shine": lambda: _add(*[(_bell(f * p, 0.6, 0.5), j * (0.045 + 0.02 * r[3]), 0.5 - 0.05 * j) for j, f in enumerate((2093, 2637, 3136, 4186, 5274))], (_air(0.5, [(0, 7000, 0.6), (1, 11000, 0.6)], [(0, 0), (0.3, 1), (1, 0)], seed), 0, 0.18)),
        "success": lambda: _add(*[(_bell(f * p, 0.8, 0.6), j * 0.095, 0.7) for j, f in enumerate(((784, 988, 1175), (659, 784, 1047), (880, 1109, 1319))[int(r[3] * 3) % 3])]),
        "wrong": lambda: _speed(pick("error_005", "error_006"), 0.85 * p),
        "shutter": lambda: _add((_air(0.035, [(0, 4200, 1.3), (1, 2200, 1.3)], [(0, 1), (1, 0)], seed), 0, 1.0), (pick("switch_002", "toggle_001"), 0.0, 0.35), (_air(0.055, [(0, 3000, 1.4), (1, 1600, 1.2)], [(0, 1), (0.3, 0.5), (1, 0)], seed + 1), 0.085, 0.8)),
        "snap": lambda: _add((_air(0.075, [(0, 2300 * p, 0.7), (1, 1700 * p, 0.8)], [(0, 1), (0.12, 0.5), (1, 0)], seed), 0, 1.0), (_sweep(1900 * p, 1300 * p, 0.03) * _fall(int(0.03 * RATE), 0.007), 0, 0.5)),
        "paper": lambda: _rustle(0.34 * long, 3300 * p, 26, seed),
        "pen": lambda: _rustle(0.42 * long, 2600 * p, 9, seed) * 0.9,
        "rip": lambda: _rustle(0.42 * long, 3900 * p, 90, seed, rise=True),
        "stamp": lambda: _add((np.tanh(_sweep(230 * p, 70 * p, 0.2, 4) * _fall(int(0.2 * RATE), 0.055) * 2.0), 0, 1.0), (_air(0.07, [(0, 2100, 1.6), (1, 700, 1.4)], [(0, 1), (0.3, 0.35), (1, 0)], seed), 0, 0.7), (pick("switch_003", "switch_002"), 0.11, 0.22)),
        "glitch": lambda: _broken(seed, p),
        "zap": lambda: _crush(_sweep(3200 * p, 240 * p, 0.17, 2.6) * _fall(int(0.17 * RATE), 0.06), 24),
        "blip": lambda: _add((_square(700 * p, 0.045, 0.25), 0, 0.6), (_square(1050 * p, 0.06, 0.25), 0.045, 0.6)),
        "beep": lambda: np.sin(2 * np.pi * 1000 * p * _time(0.11)).astype(np.float32) * np.minimum(1, np.minimum(_time(0.11) / 0.004, (0.11 - _time(0.11)) / 0.01)).astype(np.float32),
        "party": lambda: _add((np.tanh(_sweep(240, 80, 0.12) * _fall(int(0.12 * RATE), 0.03) * 2), 0, 0.9), (_air(0.09, [(0, 1800, 1.8), (1, 900, 1.5)], [(0, 1), (0.2, 0.4), (1, 0)], seed), 0, 0.8), *[(_bell((2000 + 2600 * rand(seed + j)) * p, 0.35, 0.4), 0.09 + 0.06 * j + 0.03 * rand(seed + j * 3), 0.13) for j in range(8)]),
        "heart": lambda: _add((np.tanh(_sweep(95, 46, 0.18) * _fall(int(0.18 * RATE), 0.06) * 1.8), 0, 1.0), (np.tanh(_sweep(85, 42, 0.18) * _fall(int(0.18 * RATE), 0.05) * 1.6), 0.20, 0.75)),
    }  # fmt: skip
    if name not in recipes:
        raise Problem(f"There is no sound `{name}`. Known: {', '.join(LEVEL)}")
    return _pair(recipes[name]())


def _pan(seconds: float, reverse: bool) -> np.ndarray:
    u = np.linspace(-0.75, 0.75, int(seconds * RATE), dtype=np.float32) * (-1 if reverse else 1)
    return np.stack([np.cos((u + 1) * np.pi / 4), np.sin((u + 1) * np.pi / 4)], axis=1).astype(np.float32) * 1.3


def _rise(f: float, seconds: float) -> np.ndarray:
    t = _time(seconds)
    tone = np.cumsum(f * 2 ** (2.2 * (t / seconds) ** 1.6)) / RATE
    return ((np.sin(2 * np.pi * tone) + 0.5 * np.sin(4.02 * np.pi * tone)) * (t / seconds) ** 2.2 * np.minimum(1, (seconds - t) / 0.02)).astype(np.float32)


def _slow(f: float, seconds: float) -> np.ndarray:
    """A record that is stopped by hand."""
    t = _time(seconds)
    tone = np.cumsum(f * np.clip(1 - t / seconds, 0, 1) ** 1.5) / RATE
    return (sum(((tone * r) % 1 * 2 - 1) * a for r, a in ((1, 0.4), (1.26, 0.3), (1.5, 0.3))) * np.clip((1 - t / seconds) * 3, 0, 1)).astype(np.float32)


def _ticks(tick: np.ndarray) -> np.ndarray:
    """The ticking of a figure that runs up and settles."""
    moments, u = [], 0.0
    for j in range(15):
        moments.append(0.75 * (1 - math.log2(1 / max(1 - j / 15.5, 0.02)) / 10) if False else 0.74 * (j / 15) ** 1.75)
        u += 1
    return _add(*[(_speed(tick, 1 + 0.018 * j), m, 0.55 + 0.03 * j) for j, m in enumerate(moments)])


def _rustle(seconds: float, middle: float, rough: float, seed: int, rise: bool = False) -> np.ndarray:
    body = _air(seconds, [(0, middle, 1.0), (0.5, middle * 1.4, 1.1), (1, middle * 0.9, 1.0)], [(0, 0), (0.12, 0.8), (0.8, 1 if rise else 0.5), (1, 0)], seed)
    dice = np.random.default_rng(seed + 5)
    steps = max(3, int(seconds * rough * 2))
    grain = np.interp(np.linspace(0, steps, len(body)), np.arange(steps + 1), dice.random(steps + 1) ** 1.6 + 0.12)
    return body * grain[:, None].astype(np.float32)


def _crush(x: np.ndarray, hold: int) -> np.ndarray:
    """Coarser in time and loudness, like an old game console."""
    x = _pair(x)
    y = np.repeat(x[::hold], hold, axis=0)[: len(x)]
    return (np.round(y * 14) / 14).astype(np.float32)


def _broken(seed: int, p: float) -> np.ndarray:
    dice, parts = np.random.default_rng(seed), []
    for j in range(9):
        f = 180 * 2 ** (dice.random() * 4.5) * p
        bit = _square(f, 0.012 + 0.03 * dice.random(), 0.2 + 0.5 * dice.random()) if j % 3 else _pair(_samples()[f"glitch_00{1 + j % 4}"])
        parts.append((bit, 0.26 * dice.random(), 0.4 + 0.5 * dice.random()))
    return _crush(_add(*parts), 5)


@lru_cache(maxsize=256)
def sound(name: str, kit: str, seed: int) -> np.ndarray:
    """One sound effect as stereo, at a loudness that fits LEVEL."""
    k = KITS.get(kit, KITS["punch"])
    x = _tone(_build(name, kit if kit in KITS else "punch", seed), k["bright"], k["room"], seed)
    fade = min(len(x), int(0.004 * RATE))
    x[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)[:, None]
    step = int(0.05 * RATE)
    power = [float(np.sqrt((x[a : a + step] ** 2).mean())) for a in range(0, max(1, len(x) - step // 2), step // 2)]
    return x / max(max(power), 1e-6)


@dataclass
class Hit:
    """One sound at one moment of the video."""

    name: str
    at: float
    gain: float = 1.0


def tidy(hits: list[Hit], seconds: float, room: float) -> list[Hit]:
    """Fewer, clearer sounds: of two at the same moment the stronger one stays, and nothing is sounded twice in a row."""
    kept: list[Hit] = []
    for hit in sorted((h for h in hits if 0 <= h.at < seconds), key=lambda h: h.at):
        weight = LEVEL.get(hit.name, -9) + 20 * math.log10(max(hit.gain, 0.01))
        if kept and hit.name not in ("key",) and hit.at - kept[-1].at < room:
            before = LEVEL.get(kept[-1].name, -9) + 20 * math.log10(max(kept[-1].gain, 0.01))
            if weight > before + 1:
                kept[-1] = hit
            continue
        kept.append(hit)
    return kept


def mix(voice: np.ndarray, hits: list[Hit], kit: str, seed: int, share: float) -> np.ndarray:
    """Voice and effects together, as stereo. `share` is how present the effects are: 1 is normal, 0 is none."""
    out = np.repeat(voice[:, None], 2, axis=1).astype(np.float32)
    if share <= 0 or not hits:
        return out
    step = int(0.05 * RATE)
    n = len(voice) // step
    power = np.sqrt((voice[: n * step].reshape(n, step) ** 2).mean(axis=1))
    speech = float(np.percentile(power, 85)) or 0.05
    fresh: dict[str, int] = {}
    for hit in hits:
        fresh[hit.name] = fresh.get(hit.name, 0) + 1
        x = sound(hit.name, kit, seed + (fresh[hit.name] % 3) * 17 if hit.name != "key" else seed + (fresh[hit.name] % 6) * 5)
        a = int(hit.at * RATE)
        x = x[: max(0, len(out) - a)]
        out[a : a + len(x)] += x * speech * 10 ** (LEVEL[hit.name] / 20) * hit.gain * share
    return out


def add_music(track: np.ndarray, voice: np.ndarray, file: Path, loud: float = -19.0) -> np.ndarray:
    """The person's own music under everything, quieter whenever somebody speaks."""
    raw = media.run("-i", file, "-map", "0:a:0", "-ac", 2, "-ar", RATE, "-f", "f32le", "-").stdout
    music = np.frombuffer(raw, np.float32).reshape(-1, 2)
    if not len(music):
        raise Problem(f"{file.name} has no sound in it")
    music = np.tile(music, (len(track) // len(music) + 1, 1))[: len(track)].copy()
    step = int(0.02 * RATE)
    n = math.ceil(len(voice) / step)
    power = np.sqrt((np.pad(voice, (0, n * step - len(voice))).reshape(n, step) ** 2).mean(axis=1))
    speech = float(np.percentile(power, 85)) or 0.05
    talk = np.clip(power / (speech * 0.35), 0, 1)
    soft = np.zeros_like(talk)
    level = 0.0
    for k, v in enumerate(talk):  # goes down fast, comes back slowly
        level += (v - level) * (0.45 if v > level else 0.045)
        soft[k] = level
    duck = np.interp(np.arange(len(track)) / step, np.arange(n), 10 ** (-9 * soft / 20)).astype(np.float32)
    fade = np.minimum(1, np.minimum(np.arange(len(track)) / (0.5 * RATE), (len(track) - np.arange(len(track))) / (1.4 * RATE))).astype(np.float32)
    own = float(np.sqrt((music**2).mean())) or 1.0
    return track + music * (duck * fade)[:, None] * (speech * 10 ** ((loud + 9) / 20) / own)
