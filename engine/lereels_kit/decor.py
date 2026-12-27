# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""What fills the edges of a scene that does not show the recording full screen: stickers, rules, labels, doodles."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from .looks import Look
from .paint import HEIGHT, WIDTH, rand


def _loose(seed: int, count: int, clear: tuple[float, float, float, float], apart: float = 330) -> list[tuple[float, float, float]]:
    """Places near the edges that keep out of the middle: x, y and a size."""
    dice, found = random.Random(seed), []
    x0, y0, w, h = clear
    for _ in range(400):
        x, y = dice.uniform(40, WIDTH - 40), dice.uniform(90, HEIGHT - 120)
        s = dice.uniform(0.6, 1.3)
        inside = x0 - 60 < x < x0 + w + 60 and y0 - 60 < y < y0 + h + 60
        if not inside and all((x - a) ** 2 + (y - b) ** 2 > apart**2 for a, b, _ in found):
            found.append((x, y, s))
        if len(found) == count:
            break
    return found


def _dots(columns: int = 15, rows: int = 7, step: float = 46, big: float = 21) -> str:
    """A corner full of printed dots that shrink towards the middle. The corner is at 0, 0, the picture right and above."""
    out = []
    for j in range(rows):
        for i in range(columns):
            r = big * max(0.0, 1 - i / columns - j / rows) ** 0.6
            if r > 2.5:
                out.append(f"M{i * step + (j % 2) * step / 2 - r:.0f} {-j * step * 0.87:.0f}a{r:.0f} {r:.0f} 0 1 0 {2 * r:.0f} 0a{r:.0f} {r:.0f} 0 1 0 {-2 * r:.0f} 0")
    return "".join(out)


def _fan(count: int, far: float) -> str:
    """Rays from the corner at 0, 0 to the right and above."""
    at = lambda a: f"{far * math.cos(a):.0f} {-far * math.sin(a):.0f}"  # noqa: E731
    part = math.pi / 2 / (2 * count)
    return "".join(f"M0 0L{at(2 * k * part)}L{at((2 * k + 1) * part)}Z" for k in range(count))


def decor(look: Look, scene, number: int, total: int) -> list[dict]:
    """Layers for the background of one scene, all of them quiet. Every direction has several dresses, and they take turns."""
    window, seed, name = scene.window, scene.seed, look["direction"]
    words = look.raw.get("words") or ["!"]
    key = words[number % len(words)]
    a = (min(window.x, 80), min(window.y, window.zone[1]), WIDTH - 2 * min(window.x, 80), max(window.y + window.h, window.zone[1] + window.zone[3], window.caption + 110) - min(window.y, window.zone[1]))
    if window.cut or not window.show:
        a = (60, window.zone[1], WIDTH - 120, window.caption + 90 - window.zone[1])
    low, side = HEIGHT - 190, 1 if (seed + number) % 2 else -1
    back = {"z": "back", "in": "none", "out": "none"}
    up = window.cut or (window.show and window.y > 500)  # below is no room: the speaker stands there
    corner = {"x": 0 if side > 0 else WIDTH, "y": 0 if up else HEIGHT, "sx": side, "sy": -1 if up else 1, **back}
    ways = _DRESS.get(name)
    if not ways:
        return []
    if window.cut:  # a title stands above the head there
        ways = [w for w in ways if w not in _LARGE]
    way = ways[(int(look.raw.get("seed", 1)) + number) % len(ways)]
    return way(Place(number, total, seed, key, words, a, low, side, up, back, corner, window, scene.ground or look["ground"]))


@dataclass
class Place:
    """What a dress may use: numbers, words, the corner that is free, and what every quiet layer has in common."""

    number: int
    total: int
    seed: int
    key: str
    words: list[str]
    clear: tuple[float, float, float, float]
    low: float  # the line near the bottom edge where small things stand
    side: int
    up: bool
    back: dict
    corner: dict
    window: object
    ground: str

    def loose(self, count: int, apart: float = 330) -> list[tuple[float, float, float]]:
        if not self.window.cut:
            return _loose(self.seed, count, self.clear, apart)
        dice, found = random.Random(self.seed), []  # beside the head, clear of the title above and the shoulders below
        for _ in range(200):
            x, y = dice.uniform(30, 170) + dice.choice([0, WIDTH - 200]), dice.uniform(740, 1180)
            if len(found) < min(count, 8) and all(math.hypot(x - a, y - b) > min(apart, 250) for a, b, _ in found):
                found.append((x, y, dice.uniform(0.6, 1.0)))
        return found

    @property
    def edge(self) -> tuple[float, float]:
        """A point close to the free corner."""
        return (150 if self.side > 0 else WIDTH - 150), (170 if self.up else HEIGHT - 150)


TONES = ["accent", "accent2", "accent3"]


# ---------------------------------------------------------------- bold


def _bold_word(p: Place) -> list[dict]:
    way = 1 if p.seed % 2 else -1
    return [{"text": (p.key + "　") * 5, "size": 330, "x": f"540 + {way * 55}*t - {way * 120}", "y": p.low + 20, "fill": "none", "stroke": "ink/0.30", "width": 5, **p.back}, {"text": f"{p.number:02d}", "size": 150, "x": 130 if p.window.x > 400 or p.window.cut else 950, "y": 130, "fill": "accent", **p.back}]


def _bold_arrows(p: Place) -> list[dict]:
    return [{"icon": "arrow-fat-right", "size": 170, "x": f"{-120 + k * 260} + (t*150) % 260", "y": p.low + 20, "fill": TONES[p.number % 3], "opacity": 0.35 + 0.16 * k, **p.back} for k in range(5)]


def _bold_stripes(p: Place) -> list[dict]:
    bars = "".join(f"M{k * 120} 0l60 -110h60l-60 110Z" for k in range(-2, 12))
    return [{"rect": [WIDTH, 110], "x": 540, "y": p.low + 45, "fill": "ink", **p.back}, {"path": bars, "x": "-(t*60) % 120", "y": p.low + 100, "fill": "accent", **p.back}]


def _bold_number(p: Place) -> list[dict]:
    return [{"text": f"{p.number}", "size": 640, "x": 900 if p.side > 0 else 180, "y": p.low - 20 if not p.up else 250, "fill": "none", "stroke": "ink/0.45", "width": 8, **p.back}]


# ---------------------------------------------------------------- sticker


def _stickers(p: Place, count: int = 6, away: tuple[float, float] | None = None) -> list[dict]:
    marks = ["star", "heart", "sparkle", "lightning", "smiley", "flower", "crown", "fire", "asterisk", "spiral"]
    return [{"icon": marks[(p.seed + k * 3) % len(marks)], "x": x, "y": y, "size": 112 * s, "fill": TONES[k % 3], "stroke": "white", "width": 15, "shadow": "lift", "rotate": (rand(p.seed + k) - 0.5) * 50, **p.back, "in": {"name": "pop", "for": 0.35}, "at": 0.04 * k, "loop": "wiggle"} for k, (x, y, s) in enumerate(p.loose(count)) if not away or math.hypot(x - away[0], y - away[1]) > 390]


def _sticker_tape(p: Place) -> list[dict]:
    x, y = p.edge
    tape = lambda tone, turn, dx, dy: {"rect": [620, 84], "x": x + dx, "y": y + dy, "rotate": turn, "fill": tone, "opacity": 0.92, **p.back, "in": {"name": "wipe", "for": 0.3}}  # noqa: E731
    turn = 38 * p.side * (-1 if p.up else 1)
    return [tape("accent2", turn, 0, 0), tape("accent3", turn, 80 * p.side, 104 * (1 if p.up else -1)), *_stickers(p, 3, (x, y))]


def _sticker_giant(p: Place) -> list[dict]:
    x, y = p.edge
    marks = ["smiley", "flower", "star", "heart", "asterisk", "eyes", "cherries", "lightning"]
    return [{"icon": marks[(p.seed + p.number) % len(marks)], "x": x, "y": y, "size": 430, "fill": TONES[p.number % 3], "stroke": "white", "width": 24, "shadow": "lift", "rotate": 14 * p.side, **p.back, "in": {"name": "pop", "for": 0.4}, "loop": "swing"}, *_stickers(p, 4, (x, y))]


def _sticker_bits(p: Place) -> list[dict]:
    out = []
    for k, (x, y, s) in enumerate(p.loose(22, 120)):
        shape = {"circle": 15 * s} if k % 3 == 0 else {"rect": [52 * s, 20 * s], "radius": 10}
        out.append({**shape, "x": x, "y": y, "fill": TONES[k % 3], "rotate": 180 * rand(p.seed + k), **p.back, "in": "pop", "at": 0.015 * k, "loop": "float"})
    return out


# ---------------------------------------------------------------- comic


def _comic_bursts(p: Place, count: int = 3, marks: int = 2) -> list[dict]:
    spots = p.loose(count)
    stars = [{"star": 150 * s, "points": 11, "inner": 88 * s, "x": x, "y": y, "fill": ["accent2", "accent"][k % 2], "stroke": "black", "width": 9, "hard": True, "rotate": 40 * rand(p.seed + k), **p.back, "in": "pop", "at": 0.05 * k} for k, (x, y, s) in enumerate(spots)]
    return stars + [{"text": "!", "size": 170 * s, "x": x, "y": y, "fill": "white", "stroke": "black", "width": 9, **p.back, "in": "pop", "at": 0.05 * k + 0.1} for k, (x, y, s) in enumerate(spots[:marks])]


def _comic_dots(p: Place) -> list[dict]:
    other = {**p.corner, "x": WIDTH - p.corner["x"], "sx": -p.corner["sx"]}
    return [{"path": _dots(), **p.corner, "fill": "accent2"}, {"path": _dots(11, 5), **other, "fill": "black"}]


def _comic_shout(p: Place) -> list[dict]:
    x, y = p.edge
    return [{"path": _dots(17, 8), **p.corner, "fill": "accent3" if p.number % 2 else "accent2"}, {"text": ["?!", "!!", "!?"][p.seed % 3], "size": 330, "x": x + 50 * p.side, "y": y + (40 if p.up else -20), "fill": "white", "stroke": "black", "width": 22, "rotate": -12 * p.side, **p.back, "in": "slam"}]


def _comic_bolts(p: Place) -> list[dict]:
    return [{"icon": "lightning", "size": 250 * s, "x": x, "y": y, "fill": TONES[(k + p.number) % 3], "stroke": "black", "width": 11, "hard": True, "rotate": 30 * (rand(p.seed + k) - 0.5), **p.back, "in": "drop", "at": 0.06 * k} for k, (x, y, s) in enumerate(p.loose(3))]


# ---------------------------------------------------------------- neon


def _neon_curve(p: Place) -> list[dict]:
    return [{"path": "M-420 0 C-200 -190 -120 190 90 0 S380 -90 460 40", "x": 540, "y": p.low - 30, "stroke": "accent2", "width": 8, "glow": 18, "opacity": 0.8, **p.back, "in": {"name": "draw", "for": 0.9}}, {"circle": 80, "x": 950 if p.seed % 2 else 130, "y": 150, "fill": "none", "stroke": "accent", "width": 7, "glow": 16, **p.back, "loop": "pulse"}]


def _neon_tubes(p: Place) -> list[dict]:
    return [{"line": [[-470 + 90 * k, 0], [470 - 90 * k, 0]], "x": 540, "y": p.low - 40 + 52 * k, "stroke": TONES[(k + p.number) % 3], "width": 9, "glow": 18, **p.back, "in": {"name": "draw", "for": 0.4 + 0.2 * k}, **({"loop": "blink"} if k == 1 else {})} for k in range(3)]


def _neon_floor(p: Place) -> list[dict]:
    rows = "".join(f"M-700 {-300 + 300 * (k / 6) ** 1.8:.0f}H700" for k in range(7))
    fan = "".join(f"M{70 * k} -300L{330 * k} 0" for k in range(-5, 6))
    return [{"path": rows + fan, "x": 540, "y": HEIGHT, "stroke": "accent", "width": 4, "glow": 9, "opacity": 0.6, **p.back}]


def _neon_signs(p: Place) -> list[dict]:
    marks = ["lightning", "star", "heart", "music-note", "arrow-fat-right", "planet"]
    return [{"icon": marks[(p.seed + 2 * k) % len(marks)], "size": 170 * s, "x": x, "y": y, "fill": "none", "stroke": TONES[k % 3], "width": 7, "glow": 16, "rotate": 24 * (rand(p.seed + k) - 0.5), **p.back, "in": "fade", "at": 0.12 * k, "loop": "pulse"} for k, (x, y, s) in enumerate(p.loose(3))]


# ---------------------------------------------------------------- cinema


def _cinema_reel(p: Place) -> list[dict]:
    return [{"text": f"{p.number:02d} / {p.total:02d}", "font": "note", "latin": "BebasNeue", "size": 40, "track": 0.16, "x": 540, "y": p.low + 40, "fill": "ink/0.55", **p.back}, {"line": [[-60, 0], [60, 0]], "x": 540, "y": p.low - 10, "stroke": "accent/0.8", "width": 3, **p.back}]


def _cinema_word(p: Place) -> list[dict]:
    wide = 60 * len(p.key) + 60
    rule = lambda x: {"line": [[-70, 0], [70, 0]], "x": x, "y": p.low + 26, "stroke": "ink/0.4", "width": 2, **p.back, "in": {"name": "draw", "for": 0.8}}  # noqa: E731
    return [{"text": p.key, "font": "note", "size": 38, "track": 0.42, "x": 540, "y": p.low + 26, "fill": "ink/0.6", **p.back}, rule(540 - wide / 2 - 90), rule(540 + wide / 2 + 90)]


def _cinema_frame(p: Place) -> list[dict]:
    return [{"line": [[0, 90 * dy], [0, 0], [90 * dx, 0]], "x": 60 if dx > 0 else WIDTH - 60, "y": 90 if dy > 0 else HEIGHT - 90, "stroke": "ink/0.45", "width": 3, **p.back} for dx in (1, -1) for dy in (1, -1)]


# ---------------------------------------------------------------- clean


def _clean_foot(p: Place) -> list[dict]:
    return [{"line": [[0, 0], [WIDTH - 180, 0]], "x": 90, "y": p.low - 20, "stroke": "line", "width": 3, **p.back}, {"text": p.key, "font": "note", "size": 40, "x": 90, "anchor": "left", "y": p.low + 26, "fill": "ink/0.55", **p.back}, {"text": f"{p.number}/{p.total}", "font": "note", "size": 40, "x": 990, "anchor": "right", "y": p.low + 26, "fill": "ink/0.55", **p.back}, {"circle": 17, "x": 107, "y": 128, "fill": "accent", **p.back, "loop": "pulse"}]


def _clean_dots(p: Place) -> list[dict]:
    step = min(56, 900 / p.total)
    return [{"circle": 8 if k + 1 != p.number else 14, "x": 540 + (k - (p.total - 1) / 2) * step, "y": p.low + 26, "fill": "accent" if k < p.number else "line", **p.back} for k in range(p.total)]


def _clean_arc(p: Place) -> list[dict]:
    x, y = p.corner["x"], p.corner["y"]
    return [{"circle": 250, "x": x, "y": y, "fill": "none", "stroke": "accent", "width": 44, **p.back, "in": {"name": "draw", "for": 0.7}}, {"circle": 130, "x": x, "y": y, "fill": "accent2", **p.back, "in": "pop"}]


def _clean_ruler(p: Place) -> list[dict]:
    ticks = "".join(f"M0 {k * 34}h{46 if k % 5 == 0 else 24}" for k in range(51))
    return [{"path": ticks, "x": 0, "y": 110, "stroke": "ink/0.28", "width": 4, **p.back}, {"path": "M0 -20L38 0L0 20Z", "x": 58, "y": 110 + 1700 * p.number / p.total, "fill": "accent", **p.back}]


# ---------------------------------------------------------------- glass


def _glass_bubbles(p: Place) -> list[dict]:
    return [{"circle": 150 * s, "x": x, "y": y, "fill": {"colors": ["white/0.30", "white/0.04"], "angle": 60}, "stroke": "white/0.35", "width": 2, **p.back, "loop": "drift"} for x, y, s in p.loose(4)]


def _glass_bars(p: Place) -> list[dict]:
    x, y = p.edge
    return [{"rect": [760 - 170 * k, 104], "radius": 52, "x": x + 90 * k * p.side, "y": y + (128 * k - 60) * (1 if p.up else -1), "rotate": -24 * p.side, "fill": {"colors": ["white/0.32", "white/0.03"], "angle": 0}, "stroke": "white/0.30", "width": 2, **p.back, "loop": "float"} for k in range(3)]


def _glass_ring(p: Place) -> list[dict]:
    x, y = p.corner["x"], p.corner["y"]
    return [{"circle": 260, "x": x, "y": y, "fill": "none", "stroke": "white/0.24", "width": 70, **p.back, "loop": "drift"}, {"circle": 110, "x": x + 330 * p.side, "y": y + (230 if p.up else -150), "fill": {"colors": ["white/0.34", "white/0.05"], "angle": 50}, "stroke": "white/0.35", "width": 2, **p.back, "loop": "drift"}]


# ---------------------------------------------------------------- pixel


def _pixel_score(p: Place) -> list[dict]:
    hearts = [{"icon": "heart", "size": 58, "x": 100 + k * 68, "y": 112, "fill": "accent" if k < 3 else "ink/0.3", **p.back} for k in range(4)]
    return hearts + [{"text": f"{p.number * 100:05d}", "size": 48, "x": 990, "anchor": "right", "y": 112, "fill": "ink", **p.back}]


def _tiles(places: list[tuple[int, int]], seed: int, back: dict) -> list[dict]:
    """Many squares as one path for each colour."""
    out = []
    for c, tone in enumerate(["accent", "accent3", "accent2"]):
        mine = "".join(f"M{54 * k} {-54 * j}v-54h54v54Z" for k, j in places if (k * 7 + j * 3 + seed) % 3 == c)
        if mine:
            out.append({"path": mine, "x": 0, "y": HEIGHT, "fill": tone, **back})
    return out


def _pixel_floor(p: Place) -> list[dict]:
    return [*_tiles([(k, j) for j in range(2) for k in range(20) if j == 0 or (k * 13 + p.seed) % 4 == 0], p.seed, p.back), *_pixel_score(p)]


def _pixel_stairs(p: Place) -> list[dict]:
    tall = lambda k: max(1, 5 - (k if p.side > 0 else 19 - k) // 2)  # noqa: E731
    return [*_tiles([(k, j) for k in range(20) for j in range(tall(k))], p.seed, p.back), *_pixel_score(p)]


def _pixel_ghosts(p: Place) -> list[dict]:
    mark = ["ghost", "alien", "skull", "coin"][p.seed % 4]
    row = [{"icon": mark, "size": 118, "x": f"{150 + k * 195} + 24*floor((t*2) % 4)", "y": p.low + 20 + 14 * (k % 2), "fill": TONES[k % 3], **p.back} for k in range(4)]
    return [*row, *_pixel_score(p)]


# ---------------------------------------------------------------- hud


def _hud_corners(p: Place) -> list[dict]:
    lines = [{"line": [[0, 70 * dy], [0, 0], [70 * dx, 0]], "x": 60 if dx > 0 else WIDTH - 60, "y": 90 if dy > 0 else HEIGHT - 90, "stroke": "accent", "width": 4, **p.back} for dx in (1, -1) for dy in (1, -1)]
    return [*lines, {"text": f"SEQ {p.number:02d}-{p.total:02d}", "font": "note", "size": 34, "x": 900, "y": 118, "fill": "accent", **p.back}]


def _hud_bars(p: Place) -> list[dict]:
    return [*_hud_corners(p), {"circle": 11, "x": 118, "y": 118, "fill": "accent2", **p.back, "loop": "blink"}, {"voice": "bars", "size": [380, 60], "count": 36, "x": 540, "y": HEIGHT - 120, "fill": "accent/0.7", **p.back}]


def _hud_dial(p: Place) -> list[dict]:
    x, y = (190 if p.side > 0 else WIDTH - 190), (HEIGHT - 190)
    return [*_hud_corners(p), {"circle": 120, "x": x, "y": y, "fill": "none", "stroke": "accent/0.8", "width": 16, "dash": [6, 14], **p.back, "loop": "spin"}, {"circle": 86, "x": x, "y": y, "fill": "none", "stroke": "accent2", "width": 5, "trim": [0, p.number / p.total], "rotate": -90, **p.back}, {"icon": "crosshair", "size": 74, "x": x, "y": y, "fill": "accent", **p.back, "loop": "pulse"}]


def _hud_code(p: Place) -> list[dict]:
    rows = "".join(f"M0 {k * 26}h{60 + 230 * rand(p.seed + k):.0f}" for k in range(8))
    return [*_hud_corners(p), {"path": rows, "x": 100, "y": HEIGHT - 320, "stroke": "accent/0.55", "width": 8, "trim": [0, "min(1, t*0.8)"], **p.back}, {"path": rows, "x": 980, "y": HEIGHT - 320, "sx": -1, "stroke": "accent2/0.40", "width": 8, "trim": [0, "min(1, t*0.8)"], **p.back}]


# ---------------------------------------------------------------- note


def _note_doodles(p: Place) -> list[dict]:
    doodles = ["M-40 0 C-40 -50 40 -50 40 0 S-20 44 -24 6 S20 -22 18 6", "M-60 0 q15 -30 30 0 t30 0 t30 0 t30 0", "M0 -50 L12 -12 L50 0 L12 12 L0 50 L-12 12 L-50 0 L-12 -12 Z", "M-50 20 L0 -40 L50 20 M0 -40 L0 60"]
    return [{"path": doodles[(k + p.seed) % 4], "x": x, "y": y, "scale": 1.1 * s, "stroke": ["accent", "ink", "accent3"][k % 3], "width": 8, "rotate": (rand(p.seed + k) - 0.5) * 40, "opacity": 0.8, **p.back, "in": {"name": "draw", "for": 0.5}, "at": 0.08 * k, "loop": "wiggle"} for k, (x, y, s) in enumerate(p.loose(5))]


def _note_tape(p: Place) -> list[dict]:
    x, y = p.edge
    turn = -36 * p.side * (1 if p.up else -1)
    return [{"rect": [420, 78], "x": x - 30 * p.side, "y": y, "rotate": turn, "fill": "accent3", "opacity": 0.75, **p.back, "in": {"name": "wipe", "for": 0.3}}, {"icon": ["paperclip", "push-pin", "pencil", "scissors"][p.seed % 4], "size": 150, "x": WIDTH - x, "y": y, "fill": "none", "stroke": "ink", "width": 7, "rotate": 20 * p.side, **p.back, "in": {"name": "draw", "for": 0.6}, "loop": "wiggle"}]


def _note_marker(p: Place) -> list[dict]:
    return [{"path": f"M0 0C140 -26 300 22 {520 - 110 * k} -8", "x": 90 if p.side > 0 else 460 + 110 * k, "y": p.low - 50 + 62 * k, "stroke": TONES[(k + p.number) % 3], "width": 40, "opacity": 0.42, **p.back, "in": {"name": "draw", "for": 0.35}, "at": 0.12 * k} for k in range(3)]


def _note_arrow(p: Place) -> list[dict]:
    y = p.low + 60 if not p.up else 330
    return [{"path": "M0 0C70 -130 210 -160 330 -120M250 -170L334 -118L262 -50", "x": 120 if p.side > 0 else 960, "y": y, "sx": p.side, "stroke": "accent", "width": 11, **p.back, "in": {"name": "draw", "for": 0.6}, "loop": "wiggle"}, {"path": "M0 -50 L12 -12 L50 0 L12 12 L0 50 L-12 12 L-50 0 L-12 -12 Z", "x": 900 if p.side > 0 else 180, "y": y - 40, "scale": 1.3, "fill": "accent2", **p.back, "in": "pop", "loop": "wiggle"}]


# ---------------------------------------------------------------- retro


def _retro_stripes(p: Place) -> list[dict]:
    if p.ground in ("waves", "sun"):
        return []
    return [{"rect": [WIDTH + 40, 44], "x": 540, "y": HEIGHT - 150 + 44 * k, "fill": tone, **p.back} for k, tone in enumerate(TONES)] + [{"text": p.key, "size": 70, "x": 540, "y": p.low - 64, "fill": "ink/0.75", **p.back}]


def _retro_record(p: Place) -> list[dict]:
    x, y = p.corner["x"] + 70 * p.side, HEIGHT - 60
    disc = [{"circle": 270, "fill": "black"}, *[{"circle": r, "fill": "none", "stroke": "white/0.16", "width": 3} for r in (240, 212, 184, 156)], {"circle": 104, "fill": "accent"}, {"circle": 14, "fill": "ground"}, {"rect": [120, 14], "x": 44, "y": -52, "fill": "accent2", "rotate": 20}]
    return [{"group": disc, "x": x, "y": y, "rotate": "t*110", **p.back}]


def _retro_fan(p: Place) -> list[dict]:
    return [{"path": _fan(6, 300), **p.corner, "fill": "accent2"}, {"circle": 96, "x": p.corner["x"], "y": p.corner["y"], "fill": "accent", **p.back}]


def _retro_stars(p: Place) -> list[dict]:
    row = [{"star": 40 if k != 2 else 62, "points": 5, "inner": 17 if k != 2 else 26, "x": 540 + (k - 2) * 150, "y": p.low + 10, "fill": TONES[k % 3], **p.back, "in": "pop", "at": 0.05 * k} for k in range(5)]
    return row + [{"line": [[-420, 0], [420, 0]], "x": 540, "y": p.low + dy, "stroke": "ink/0.6", "width": 5, **p.back} for dy in (-76, 96)]


# ---------------------------------------------------------------- news


def _news_ticker(p: Place) -> list[dict]:
    return [{"rect": [WIDTH, 96], "x": 540, "y": p.low + 30, "fill": "accent", **p.back}, {"text": ("　".join(p.words) + "　") * 4, "font": "note", "size": 50, "x": "1200 - 130*t", "y": p.low + 30, "fill": "onaccent", **p.back}, {"rect": [WIDTH, 12], "x": 540, "y": p.low - 26, "fill": "accent2", **p.back}]


def _news_chevrons(p: Place) -> list[dict]:
    row = [{"icon": "caret-double-right", "size": 78, "x": f"{-60 + k * 104} + (t*70) % 104", "y": p.low - 84, "fill": "accent2", "opacity": 0.25 + 0.06 * k, **p.back} for k in range(12)]
    return [*row, *_news_ticker(p)]


# ---------------------------------------------------------------- poster


def _poster_number(p: Place) -> list[dict]:
    return [{"text": f"{p.number}", "size": 760, "x": 880 if p.seed % 2 else 190, "y": p.low - 190, "fill": "ink/0.10", **p.back}, {"rect": [240, 16], "x": 200, "y": 120, "fill": "ink", **p.back}, {"text": p.key, "size": 58, "x": 80, "anchor": "left", "y": p.low + 40, "fill": "ink", **p.back}]


def _poster_quarter(p: Place) -> list[dict]:
    return [{"circle": 280, "x": p.corner["x"], "y": p.corner["y"], "fill": "accent", **p.back, "in": {"name": "pop", "for": 0.4}}, {"rect": [150, 150], "x": WIDTH - p.corner["x"] - 75 * p.side, "y": p.corner["y"] + (75 if p.up else -75), "fill": "ink", **p.back}]


def _poster_plus(p: Place) -> list[dict]:
    marks = "".join(f"M{x} {y - 13}v26M{x - 13} {y}h26" for x in range(90, WIDTH, 150) for y in range(0, 240, 96))
    return [{"path": marks, "x": 0, "y": 90 if p.up else HEIGHT - 260, "stroke": "ink/0.55", "width": 5, **p.back}]


def _poster_bars(p: Place) -> list[dict]:
    wide = [300, 190, 120, 70, 40, 24]
    out, x = [], 0
    for k, w in enumerate(wide):
        out.append({"rect": [w, 120], "x": (x + w / 2) if p.side > 0 else WIDTH - x - w / 2, "y": 60 if p.up else HEIGHT - 60, "fill": ["ink", "accent"][k % 2], **p.back})
        x += w + 34
    return out


# ---------------------------------------------------------------- editorial


def _editorial_rules(p: Place) -> list[dict]:
    return [{"line": [[0, 0], [WIDTH - 160, 0]], "x": 80, "y": 112, "stroke": "ink", "width": 5, **p.back}, {"line": [[0, 0], [WIDTH - 160, 0]], "x": 80, "y": 124, "stroke": "ink", "width": 1.5, **p.back}, *_editorial_foot(p)]


def _editorial_foot(p: Place) -> list[dict]:
    return [{"text": p.key, "size": 42, "x": 80, "anchor": "left", "y": p.low + 40, "fill": "ink/0.8", **p.back}, {"text": f"{p.number}", "size": 42, "x": 1000, "anchor": "right", "y": p.low + 40, "fill": "ink/0.8", **p.back}]


def _editorial_frame(p: Place) -> list[dict]:
    return [{"rect": [WIDTH - 76, HEIGHT - 76], "x": 540, "y": 960, "fill": "none", "stroke": "ink/0.7", "width": 3, **p.back}, {"icon": "asterisk", "size": 54, "x": 540, "y": p.low + 62, "fill": "accent", **p.back}]


def _editorial_block(p: Place) -> list[dict]:
    return [{"rect": [26, 330], "x": 13 if p.side > 0 else WIDTH - 13, "y": p.low - 40, "fill": "accent", **p.back}, *_editorial_foot(p)]


_LARGE = {_bold_number, _sticker_tape, _sticker_giant, _comic_shout, _clean_arc, _glass_bars, _note_tape, _note_arrow, _poster_quarter, _poster_bars, _retro_fan}  # they fill a corner
_DRESS = {
    "bold": [_bold_word, _bold_arrows, _bold_stripes, _bold_number], "sticker": [_stickers, _sticker_tape, _sticker_giant, _sticker_bits], "comic": [_comic_bursts, _comic_dots, _comic_shout, _comic_bolts],
    "neon": [_neon_curve, _neon_tubes, _neon_floor, _neon_signs], "cinema": [_cinema_reel, _cinema_word, _cinema_frame], "clean": [_clean_foot, _clean_dots, _clean_arc, _clean_ruler], "glass": [_glass_bubbles, _glass_bars, _glass_ring],
    "pixel": [_pixel_floor, _pixel_stairs, _pixel_ghosts], "hud": [_hud_bars, _hud_dial, _hud_code], "note": [_note_doodles, _note_tape, _note_marker, _note_arrow], "retro": [_retro_stripes, _retro_record, _retro_fan, _retro_stars],
    "news": [_news_ticker, _news_chevrons], "poster": [_poster_number, _poster_quarter, _poster_plus, _poster_bars], "editorial": [_editorial_rules, _editorial_frame, _editorial_block],
}  # fmt: skip
