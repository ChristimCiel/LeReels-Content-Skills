# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""The built-in effects. Each one is a small function that returns layers, camera moves and sounds in the language of
layers.py, dressed in the video's look. `lereels effects NAME` prints what a function returned, as a start for a new one."""

from __future__ import annotations

import math
import random
import re
from collections.abc import Callable
from dataclasses import dataclass, field

from . import Problem, paint
from .color import contrast
from .languages import ENGLISH, Language
from .layers import spoken
from .looks import Look
from .paint import HEIGHT, WIDTH, clamp
from .script import _flags, length, two_rows
from .text import CJK

Made = dict  # {"layers": [...], "moves": [...], "sounds": [[name, second, gain], ...], "hush": [[from, to], ...] without captions}


@dataclass
class Scene:
    """What an effect knows about the scene it is used in."""

    look: Look
    length: float
    when: Callable[[str], float | None]
    zone: tuple[float, float, float, float]
    face: tuple[float, float, float]  # middle x, middle y and height on the screen
    full: bool  # the recording fills the screen
    shown: bool  # the speaker can be seen
    caption_y: float
    seed: int
    goal: str = "comment"
    hook: str = ""
    dice: random.Random = field(default_factory=random.Random)
    cut: bool = False  # the speaker alone stands on the look's background
    beside: tuple[float, float, float, float] | None = None  # next to a small picture of the speaker
    alone: bool = True  # no other effect puts anything on the screen
    leaves: bool = False  # this effect makes room for the next one before the scene ends
    cuts: bool = True  # the speaker can be cut out of the picture cleanly
    headed: bool = False  # another effect has a heading
    tongue: Language = ENGLISH
    safe_area: bool = False

    def time(self, spec, default: float = 0.0) -> float:
        """A moment of the scene: seconds, spoken words, or spoken words with +0.2 or -0.2."""
        if spec is None:
            return default
        if isinstance(spec, (int, float)):
            return float(spec)
        words_, shift = spoken(str(spec))
        t = self.when(words_)
        if t is None:
            raise Problem(f"“{words_}” is not said in this scene, so nothing can happen there. Use words from its captions, or seconds.")
        return max(0.0, t + shift)

    def rest(self, at: float, wanted: float | None) -> float:
        return max(0.2, min(wanted, self.length - at) if wanted else self.length - at)

    @property
    def top(self) -> float:
        """The upper edge of the hair."""
        return self.face[1] - self.face[2] * 0.82

    @property
    def chin(self) -> float:
        return self.face[1] + self.face[2] * 0.56

    @property
    def narrow(self) -> bool:
        """The free space is a tall column beside the speaker."""
        return not self.full and self.zone[2] < 520

    @property
    def cx(self) -> float:
        return self.zone[0] + self.zone[2] / 2 if self.narrow else 540.0

    @property
    def wide(self) -> float:
        return self.zone[2] if self.narrow else 940.0

    @property
    def open_top(self) -> tuple[float, float]:
        """Middle and height of the free space above the head."""
        low = clamp(self.top, 500, 900) if self.shown and self.full else self.zone[1] + self.zone[3]
        high = 150.0 if self.full else self.zone[1]
        return (high + low) / 2, max(low - high, 120)


def _spots(c: Scene, items: list, first: float = 0.0, last: float | None = None) -> list[dict]:
    """Items with the moment each one is said. Those without words of their own are spread evenly."""
    out = []
    for item in items:
        item = dict(item) if isinstance(item, dict) else {"text": str(item)}
        if "@" in item.get("text", ""):
            item["text"], _, item["say"] = item["text"].partition("@")
        t = None
        if item.get("say") is not None:
            t = c.time(item["say"])
        elif item.get("text"):
            t = c.when(item["text"].replace("*", "").replace("\n", ""))
        item["t"] = t
        out.append(item)
    end = last if last is not None else c.length * 0.72
    for k, item in enumerate(out):
        if item["t"] is None:
            before = next((o["t"] for o in out[:k][::-1] if o["t"] is not None), first)
            left = [j for j in range(k, len(out)) if out[j]["t"] is not None]
            after, span = (out[left[0]]["t"], left[0] - k + 1) if left else (max(end, before), len(out) - k)
            item["t"] = before + (after - before) / span * (0 if k == 0 else 1)
    for a, b in zip(out, out[1:]):
        b["t"] = max(b["t"], a["t"] + 0.12)
    return out


# ---------------------------------------------------------------- lettering: how big words look in each direction


_LOUDER = {"bold": 1.16, "comic": 1.15}  # in these looks an emphasised word is larger as well


def lettering(c: Scene, size: float, over: bool | None = None, tone: str = "") -> dict:
    """Colours, edges and shadows for large words, on the picture or on the background."""
    look, over = c.look, c.full if over is None else over
    name = look["direction"]
    base: dict = {"fill": "lit" if over else "ink", "strong": {"fill": "spark" if over else _accent(look)}}
    if name in ("bold", "news"):
        base |= {"stroke": "black", "width": round(size * 0.055), "shadow": {"y": size * 0.05, "blur": 0, "alpha": 0.9}} if over else {}
        base["strong"]["scale"] = _LOUDER.get(name, 1.0)
    elif name == "sticker":
        base = {"fill": "ink" if sum(look.colors["ink"]) < 330 else "black", "stroke": "white", "width": round(size * 0.13), "shadow": "lift", "strong": {"fill": "mark"}}
    elif name == "comic":
        base = {"fill": "white", "stroke": "black", "width": round(size * 0.10), "shadow": "hard", "strong": {"fill": "accent3", "scale": _LOUDER[name]}}
    elif name == "neon":
        base = {"fill": "white", "glow": ["accent", round(size * 0.14)], "strong": {"fill": "accent2"}}
        if over:
            base["shadow"] = {"blur": 14, "alpha": 0.6}
    elif name in ("cinema", "editorial"):
        base |= {"shadow": {"y": 4, "blur": 18, "alpha": 0.62}} if over else {}
    elif name in ("clean", "glass", "poster"):
        base |= {"shadow": {"y": 6, "blur": 22, "alpha": 0.55}} if over else {}
    elif name == "pixel":
        base |= {"stroke": "black", "width": round(size * 0.09), "shadow": "hard"} if over else {}
    elif name == "hud":
        base |= {"glow": ["accent", 9], "box": {"fill": "black/0.62", "pad": [size * 0.22, size * 0.04], "radius": 0}} if over else {"glow": ["accent", 10]}
    elif name == "note":
        base |= {"shadow": {"y": 5, "blur": 8, "alpha": 0.6}} if over else {}
    elif name == "retro":
        base = {"fill": "card", "stroke": "shade" if over or contrast(look.colors["ink"], look.colors["card"]) < 4 else "ink", "width": round(size * 0.08), "shadow": {"x": 8, "y": 10, "blur": 0, "color": "accent3", "alpha": 1}, "strong": {"fill": "accent2"}}
    if tone:
        base["fill"] = tone
    edge = base.get("stroke")
    if edge and contrast(look.colors[base["fill"]], look.colors[edge]) < 3.2:
        base["fill"] = next((n for n in ("accent", "accent3", "accent2", "spark") if contrast(look.colors[n], look.colors[edge]) >= 5 and contrast(look.colors[n], look.colors["ground"]) >= 1.6), "lit")
    loud = base["strong"].get("fill")
    if edge and loud and contrast(look.colors[loud], look.colors[edge]) < 3.2:  # emphasis that drowns in its own outline is none
        base["strong"]["fill"] = max(("spark", "accent", "accent3", "lit"), key=lambda n: (contrast(look.colors[n], look.colors[edge]) >= 5, n != "lit", contrast(look.colors[n], look.colors[edge])))
    return base


def _accent(look: Look) -> str:
    return next((n for n in ("accent", "accent3", "accent2") if contrast(look.colors[n], look.colors["ground"]) >= 2.4), "ink")


def _column(c: Scene, text: str, most: float = 300) -> dict:
    """Words set upright, one under the other, for the tall space beside the speaker."""
    if re.search("[A-Za-z]{2}", text) and not re.search(f"[{CJK}]", text):  # Latin words are not set upright: one word to a row fills the space best
        flags, plain, stacked = _flags(text), text.replace("*", ""), []
        for m in re.finditer(r"\S+", plain):
            words_ = "*" * flags[m.start()] + m[0] + "*" * flags[m.start()]
            if stacked and len(stacked[-1].replace("*", "")) + len(m[0]) < max(6, *map(len, plain.split())) and flags[m.start()] == stacked[-1].endswith("*"):
                stacked[-1] = stacked[-1].rstrip("*") + " " + words_.lstrip("*") if flags[m.start()] else f"{stacked[-1]} {words_}"
            else:
                stacked.append(words_)
        text = "\n".join(stacked)
        return {"text": text, "size": _big(text, c.wide - 44, min(c.zone[3], 1100), min(most, 210), c.look), "x": c.cx, "y": c.zone[1] + c.zone[3] / 2}
    rows = text.replace("*", "").split("\n")
    if len(rows) == 1 and len(text) > 5 and " " not in text and text.isascii() is False:
        rows = [text[: (len(text) + 1) // 2], text[(len(text) + 1) // 2 :]] if "*" not in text else rows
    joined = "\n".join(rows) if "*" not in text else text
    if any(ord(ch) < 0x2E80 and ch not in "\n*？！" for ch in joined):  # figures and Latin words stay level
        return {"text": text, "size": _big(text, c.wide - 20, 420, most, c.look), "x": c.cx, "y": c.zone[1] + c.zone[3] / 2}
    tall = max(len(r) for r in joined.replace("*", "").split("\n"))
    size = min(most, c.zone[3] / (tall * 1.08), (c.wide - 10) / (1 + 1.16 * joined.count("\n")))
    return {"text": joined, "upright": True, "size": size, "x": c.cx, "y": c.zone[1] + c.zone[3] / 2}


def scrim(c: Scene, low: float, at: float) -> list[dict]:
    """A soft shade from the upper edge, for lettering that has no outline of its own."""
    if not c.full or c.look["direction"] not in ("clean", "glass", "cinema", "editorial", "poster", "note", "neon"):
        return []
    return [{"rect": [WIDTH, low], "x": 540, "y": low / 2, "fill": {"colors": ["black/0.62", "black/0"], "angle": 90}, "at": at, "in": "fade"}]


def shade(c: Scene, y: float, tall: float, at: float) -> list[dict]:
    """A soft dark band behind lettering that lies on the speaker's chest, where a white shirt would swallow it."""
    if c.look["direction"] not in ("clean", "glass", "cinema", "editorial", "poster", "note", "neon"):
        return []
    return [{"rect": [WIDTH, tall * 1.9], "x": 540, "y": y, "fill": {"colors": ["black/0", "black/0.56", "black/0.56", "black/0"], "angle": 90}, "at": at, "in": "fade"}]


def _rows(text: str) -> int:
    return text.count("\n") + 1


def _big(text: str, room: float, tall: float, most: float, look: Look, font: str = "title") -> float:
    """The largest type size for a text inside a box."""
    style, louder = look.type(font, 200), _LOUDER.get(look["direction"], 1.0) if font == "title" else 1.0
    wide, high, loud = 0.0, 0.0, False
    for row in text.split("\n"):
        across, grown = 0.0, 1.0
        for k, part in enumerate(row.split("*")):
            loud = loud != bool(k)
            if part:
                across += paint.width(part, style) * (louder if loud else 1.0) / 200
                grown = max(grown, louder if loud else 1.0)
        wide, high = max(wide, across), high + grown
    return max(34.0, min(most, room / max(wide, 0.1), tall / (high * 1.16)))


# ---------------------------------------------------------------- words


TITLES = "stack bars block lower tiles couplet contrast cards draw".split()


def title(c: Scene, text: str, sub: str = "", at=0, style: str = "", y: float | None = None, beat: float = 0.52, **_) -> Made:
    """The opening line, large. Works best with two short rows and one *emphasised* part.
    style: stack (rows as wide as each other), bars, block (a colour behind the head), lower (across the chest), tiles
    (every character on its own card), couplet (upright, left and right of the face), contrast (one row small, one huge),
    cards (every row fills the screen for half a second), draw (an outline that fills)."""
    t, name = c.time(at), c.look["direction"]
    if style and style not in TITLES:
        raise Problem(f"`title` has the styles {', '.join(TITLES)}, not {style}")
    kind = style or TITLES[c.seed % len(TITLES)]
    rows = text.split("\n")
    if kind == "cards":
        return _cards(c, rows, t, float(beat))
    if kind == "couplet" and (not (c.full or c.cut) or len(rows) != 2 or any(ord(ch) < 0x2E80 and ch not in "*？！ \n" for ch in text) or max(map(len, rows)) > 9):
        kind = "stack"
    if kind == "block" and not c.full or kind == "lower" and not (c.full or c.cut):
        kind = "stack"
    if c.narrow and kind != "tiles":
        words_ = _column(c, text)
        return {"layers": [{**words_, "at": t, "in": {"name": c.look.enter(0), "by": "char", "gap": 0.05}, **lettering(c, words_["size"])}], "sounds": [["pop", t, 0.9]]}
    if kind == "couplet":
        return _couplet(c, rows, t)
    middle, room = c.open_top
    if y is None and (c.full or c.cut) and (kind == "lower" or room < 230):  # across the chest, in the captions' place
        middle, room = max(c.chin + 215, min(c.caption_y - 20, 1400)), 420
    y = y if y is not None else middle
    low = (c.full or c.cut) and y > c.chin
    if sub:
        room, y = room - 70, y - 32
    if kind == "tiles":
        made = _tiles(c, rows, t, y, room)
    elif kind == "contrast":
        made = _contrast(c, rows, t, y, room)
    else:
        made = _stack(c, rows, t, y, room, kind, low)
    layers, sounds, moves, bottom = made
    if kind == "block":
        deep = c.top + c.face[2] * 0.42
        layers = [{"rect": [WIDTH, deep], "x": 540, "y": deep / 2, "fill": "accent", "z": "back", "at": t, "in": {"name": "stretch", "for": 0.25}}, {"rect": [WIDTH, 22], "x": 540, "y": deep + 11, "fill": "accent2", "z": "back", "at": t + 0.1, "in": {"name": "wipe", "for": 0.3}}, *layers]
    elif not low and kind in ("stack", "contrast", "draw"):
        layers = scrim(c, bottom + 210, t) + layers
    elif low:
        layers = shade(c, y, max(2 * (bottom - y), 160), t) + layers
    if name == "note" and kind in ("stack", "contrast"):
        last = max((x for x in layers if "text" in x), key=lambda x: x["y"] if isinstance(x["y"], (int, float)) else 0)
        half = paint.width(last["text"].replace("*", ""), c.look.type("title", last["size"])) / 2
        layers.append({"path": f"M{-half:.0f} 0 Q{-half / 3:.0f} 26 {half / 4:.0f} 4 T{half:.0f} -4", "x": last["x"], "y": last["y"] + last["size"] * 0.62, "stroke": "accent", "width": 11, "at": t + 0.45, "in": {"name": "draw", "for": 0.35}})
    if sub:
        layers.append({"text": sub, "x": 540, "y": bottom + 42, "font": "note", "size": 46, "fit": 900, "fill": "lit" if c.full else "ink", "shadow": {"blur": 10, "alpha": 0.6} if c.full else None, "at": t + 0.45, "in": "fade"})
    return {"layers": layers, "moves": moves, "sounds": sounds, "hush": [[t, c.length]] if low else []}


def _stack(c: Scene, rows: list[str], t: float, y: float, room: float, kind: str, low: bool = False) -> tuple:
    """Rows of the same width, so the shorter one is the larger one."""
    name, bars = c.look["direction"], kind == "bars"
    wide = 860 if bars else 930
    sizes = [_big(r, wide, 9999, 310 if len(rows) > 1 else 330, c.look) for r in rows]
    sizes = [min(q, min(sizes) * 1.75) for q in sizes]
    lead = 1.42 if bars else 1.10
    k = min(1.0, room / (sum(sizes) * lead))
    sizes = [q * k for q in sizes]
    top, layers, sounds, moves = y - sum(sizes) * lead / 2, [], [], []
    mix = c.seed % 3
    for j, (row, size) in enumerate(zip(rows, sizes)):
        ry, when = top + size * lead / 2, t + j * 0.13
        top += size * lead
        if bars:
            fill = ["accent", "card", "accent2"][(j + (c.seed // 3) % 2) % 3]
            spec = {"text": row, "x": 540 + (-1) ** j * 14, "y": ry, "size": size, "at": when, "fill": c.look.on(fill), "strong": {"fill": "mark" if fill == "card" else c.look.on(fill)}, "box": {"fill": fill, "panel": True, "pad": [size * 0.24, size * 0.07]}, "rotate": [-2.6, 1.8, -1.2][j % 3], "in": {"name": ["left", "right"][j % 2]}}
        else:
            letters = lettering(c, size, c.full or low)
            if kind == "block":
                letters = {"fill": "onaccent", "strong": {"fill": "onaccent"}, "stroke": "accent", "width": round(size * 0.10)}
            elif "*" not in "".join(rows) and len(rows) > 1 and mix and name not in ("cinema", "editorial", "sticker"):
                letters = {**letters, "fill": letters["strong"]["fill"]} if sizes[j] == max(sizes) else letters
            spec = {"text": row, "x": 540, "y": ry, "size": size, "at": when, **letters}
            if kind == "draw":
                layers.append({"text": row, "x": 540, "y": ry, "size": size, "fill": "none", "stroke": "lit" if c.full else "ink", "width": 5, "at": when, "in": {"name": "draw", "for": 0.35}, "for": 0.5})
                spec |= {"at": when + 0.35, "in": "pop"}
            elif name in ("cinema", "editorial"):
                spec |= {"in": {"name": c.look.enter(0), "for": 0.6}}
            else:
                spec |= {"in": [{"name": c.look.enter(0), "by": "char", "gap": 0.03}, {"name": "slam"}, {"name": "drop", "by": "char", "gap": 0.04}][mix]}
                if mix == 1:
                    moves.append({"move": "shake", "at": when + 0.1, "for": 0.25, "much": 14})
        layers.append(spec)
        sounds.append(["air" if name in ("cinema", "editorial") else ["swish", "swish"][j % 2] if bars else ["pop", "boom", "drop"][mix], when, 0.9 if j == 0 else 0.6])
    return layers, sounds, moves, top


def _contrast(c: Scene, rows: list[str], t: float, y: float, room: float) -> tuple:
    """One row says it small, the other one shouts it. The emphasised row is the loud one."""
    loud = next((j for j, r in enumerate(rows) if "*" in r), len(rows) - 1)
    sizes = [_big(r, 940, 9999, 330, c.look) if j == loud else _big(r, 880, 9999, 84, c.look, "note") for j, r in enumerate(rows)]
    lead = 1.16
    k = min(1.0, room / (sum(sizes) * lead + 20 * (len(rows) - 1)))
    sizes = [max(q * k, min(q, 58)) for q in sizes]
    top, layers, sounds = y - sum(q * lead for q in sizes) / 2, [], []
    left = c.look["direction"] in ("clean", "news", "hud", "poster", "bold") and c.seed % 2 == 0
    for j, (row, size) in enumerate(zip(rows, sizes)):
        ry = top + size * lead / 2
        top += size * lead
        letters = lettering(c, size)
        if j == loud:
            letters = {**letters, "fill": letters["strong"]["fill"]} if "*" not in row or row.count("*") == 2 and row.startswith("*") and row.endswith("*") else letters
            way = {"name": "unmask", "by": "char", "gap": 0.045} if c.look["direction"] not in ("cinema", "editorial") else {"name": "blur", "for": 0.8}
        else:
            quiet = {"fill": "lit", "shadow": {"y": 3, "blur": 12, "alpha": 0.75}} if c.full else {"fill": "ink", "box": {"fill": "ground/0.82", "pad": [size * 0.3, size * 0.08], "radius": 8}}
            letters, way = {**quiet, "strong": {"fill": "spark" if c.full else _accent(c.look)}, "font": "note"}, {"name": "fade"}
        spec = {"text": row, "x": 540 if not left else 72, "y": ry, "size": size, "at": t + (0.0 if j == 0 else 0.28), "in": way, **letters}
        layers.append(spec | {"anchor": "left"} if left else spec)
        sounds.append(["tick" if j != loud else "whoosh", t + (0.0 if j == 0 else 0.24), 0.8])
    if left:
        tall = sum(q * lead for q in sizes)
        layers.append({"rect": [12, tall], "x": 40, "y": top - tall / 2, "fill": "spark" if c.full else _accent(c.look), "at": t, "in": {"name": "stretch", "for": 0.3}})
    return layers, sounds, [], top


def _tiles(c: Scene, rows: list[str], t: float, y: float, room: float) -> tuple:
    """Every character on a card of its own, none of them straight."""
    from .text import units

    wide = c.wide if c.narrow else 960
    parts, starred = [], any("*" in r for r in rows)
    for row in rows:
        line = []
        for k, piece in enumerate(row.split("*")):
            for part in re.split(r"([？！?!])", piece):
                line += [(u, k % 2 == 1) for u in ([part] if part in ("？", "！", "?", "!") else units(part))]
        parts.append(line)
    if c.narrow:  # beside the speaker the cards hang in columns of two or three
        flat = [u for line in parts for u in line]
        across = 2 if len(flat) < 13 else 3
        parts = [flat[k : k + across] for k in range(0, len(flat), across)]
    share = lambda u: 1.0 if len(u) == 1 else max(1.0, 0.24 + 0.52 * len(u))  # noqa: E731
    fit = lambda lines: min(178.0, room / len(lines) * 0.90, *(wide / (sum(share(u) for u, _ in line) * 1.05 or 1) for line in lines))  # noqa: E731
    flat = [u for line in parts for u in line]
    if not c.narrow and any(len(u) > 1 and u.isascii() for u, _ in flat):  # whole words are wide: take the rows that make them largest
        for most in range(5, 24):
            rows_: list[list] = [[]]
            for u in flat:
                if rows_[-1] and len(u[0]) > 1 and sum(len(x) for x, _ in rows_[-1]) + len(u[0]) > most:
                    rows_.append([])
                rows_[-1].append(u)
            parts = max(parts, rows_, key=fit)
    side = fit(parts)
    layers, k, top = [], 0, y - side * 1.07 * len(parts) / 2
    fills = ["card", "accent", "card", "accent2"] if c.look["direction"] != "note" else ["card", "card", "accent2", "card"]
    for j, line in enumerate(parts):
        x = c.cx - sum(share(u) * side * 1.05 for u, _ in line) / 2
        for u, mark in line:
            w = share(u) * side
            fill = "accent" if mark else "card" if starred else fills[(k * 3 + c.seed) % 4]
            layers.append({"group": [{"panel": [w * 0.97, side * 0.97], "fill": fill, "in": "none"}, {"text": u, "size": side * (0.76 if len(u) == 1 else 0.60), "fit": w * 0.86, "fill": c.look.on(fill), "in": "none"}], "x": x + w * 0.525, "y": top + side * 1.07 * (j + 0.5) + (c.dice.random() - 0.5) * side * 0.10, "rotate": (c.dice.random() - 0.5) * 13, "at": t + k * 0.045, "in": {"name": ["pop", "drop", "spin", "stamp"][c.seed % 4], "for": 0.3}})
            x += w * 1.05
            k += 1
    return layers, [["pop" if c.seed % 4 != 1 else "thud", t + i * 0.09, 0.7] for i in range(min(6, (k + 1) // 2))], [], y + side * 1.07 * len(parts) / 2


def _couplet(c: Scene, rows: list[str], t: float) -> Made:
    """Two upright lines, one on each side of the face, like the couplet on a doorway."""
    layers, name = [], c.look["direction"]
    tall = 1130
    size = min(158.0, tall / max(len(r.replace("*", "").replace(" ", "")) for r in rows) / 1.06)
    away = 0.5 * size + 34
    for j, row in enumerate(rows):
        x = WIDTH - away if j == 0 else away
        y = 250 + size * 1.06 * len(row.replace("*", "").replace(" ", "")) / 2 + j * 90
        letters = lettering(c, size)
        if name in ("retro", "news", "bold", "sticker", "pixel", "note"):  # on strips of colour
            fill = ["accent", "card"][j]
            letters = {"fill": c.look.on(fill), "strong": {"fill": c.look.on(fill) if j == 0 else "mark"}, "box": {"fill": fill, "panel": True, "pad": [size * 0.13, size * 0.20]}}
        way = {"name": "unmask", "by": "char", "gap": 0.06} if name not in ("cinema", "editorial") else {"name": "fade", "by": "char", "gap": 0.09}
        layers.append({"text": row, "upright": True, "x": x, "y": y, "size": size, "at": t + j * 0.35, "in": way, **letters})
    if c.full and not layers[0].get("box"):
        layers = [{"rect": [330, HEIGHT], "x": 165 if k else WIDTH - 165, "y": HEIGHT / 2, "fill": {"colors": ["black/0", "black/0.55"] if not k else ["black/0.55", "black/0"], "angle": 0}, "at": t, "in": "fade"} for k in range(2)] + layers
    return {"layers": layers, "sounds": [["whoosh", t, 0.7], ["whoosh", t + 0.35, 0.6]]}


def _cards(c: Scene, rows: list[str], t: float, beat: float) -> Made:
    """Every row fills the whole screen for half a second, each on another colour. Then the picture is there."""
    beat = min(beat, max(0.3, (c.length - t - 0.5) / len(rows)))
    layers, sounds, fills = [], [], ["accent", "black", "accent2", "card"]
    if c.look["direction"] in ("cinema", "editorial"):
        fills, beat = ["ground", "black", "ground"], min(beat * 1.6, (c.length - t - 0.4) / len(rows))
    for j, row in enumerate(rows):
        fill = fills[j % len(fills)]
        ink = "white" if fill == "black" else c.look.on(fill)
        size = _big(row, 980, 1500, 560, c.look)
        layers.append({"rect": [WIDTH, HEIGHT], "fill": fill, "at": t + j * beat, "for": beat, "in": "none", "out": "none", "z": "top"})
        layers.append({"text": row, "size": size, "x": 540, "y": 900, "fill": ink, "strong": {"fill": "spark" if fill == "black" else ink}, "at": t + j * beat, "for": beat, "in": {"name": ["slam", "stretch", "pop"][j % 3] if c.look["direction"] not in ("cinema", "editorial") else "fade", "for": 0.16}, "out": "none", "z": "top", "scale": [[0, 1], [beat, 1.07, "linear"]]})
        sounds.append([["boom", "thump", "boom"][j % 3], t + j * beat, 1.0])
    end = t + len(rows) * beat
    rest = title(c, "\n".join(rows), at=end, style="stack") if c.length - end > 0.8 else {}  # the line stays, small, for everybody who read too slowly
    return {"layers": [*rest.get("layers", []), *layers], "sounds": [*sounds, ["whoosh", end - 0.06, 0.9]], "hush": rest.get("hush", []), "moves": [{"move": "punch", "at": end, "to": 1.12, "for": 0.7}]}


def behind(c: Scene, text: str, at=0, style: int | None = None, **_) -> Made:
    """One to four giant characters standing behind the speaker."""
    t, kind = c.time(at), (style if style is not None else c.seed) % 4
    if c.narrow:
        words_ = _column(c, text, 340)
        return {"layers": [{**words_, "at": t, "in": {"name": "unmask", "by": "char", "gap": 0.06}, **lettering(c, words_["size"], tone=_accent(c.look))}], "sounds": [["whoosh", max(0, t - 0.08), 0.9]]}
    size = _big(text, 1040, 900, 640, c.look)
    y = c.face[1] - c.face[2] * (0.30 if size > 330 else 0.62)
    if kind in (0, 2) and length(text.replace("*", "")) > 2.2 and "\n" not in text:  # the head would hide the middle of a longer word, so it looks over it
        size = min(size, max(c.top - 150, 120) / 0.72)
        y = c.top - size * 0.22
    fill = "spark" if c.full else _accent(c.look)
    base = {"text": text, "x": 540, "y": y, "size": size, "fill": fill, "z": "back", "at": t, "strong": {"fill": "lit" if c.full else "ink"}}
    if kind == 0 or (c.safe_area and kind == 3):
        layers = [base | {"in": {"name": "unmask", "by": "char", "gap": 0.06}}]
    elif kind == 1:  # three rows, only the middle one solid
        step = size * 1.0
        layers = [{**base, "y": y + d * step, "fill": "none", "stroke": fill, "width": 5, "in": {"name": ["left", "right"][d > 0], "for": 0.45}, "opacity": 0.85} for d in (-1, 1)] + [base | {"in": "slam"}]
    elif kind == 2:
        layers = [base | {"in": {"name": "stretch", "by": "char", "gap": 0.05}, "x": [[0, 540], [max(c.length - t, 0.5), 500 if c.seed % 2 else 580, "linear"]]}]
    else:  # the word runs through, again and again
        row = (text + " ") * 5
        layers = [{**base, "text": row, "size": size * 0.55, "y": y + d * size * 0.62, "x": f"540 + {(-1) ** k * 130}*t", "opacity": 1 if d == 0 else 0.42, "in": "fade"} for k, d in enumerate((-1, 0, 1))]
    return {"layers": layers, "moves": [{"move": "push", "at": t, "from": 1.0, "to": 1.07}], "sounds": [["whoosh", max(0, t - 0.08), 0.9], ["boom", t + 0.08, 0.6]]}


def slam(c: Scene, text: str, at=0, y: float | None = None, **more) -> Made:
    """One word that hits the screen on the beat it is said."""
    t = c.time(at)
    life = c.rest(t, more.get("for", 1.4 if c.full else None))
    if c.narrow:
        words_ = _column(c, text)
        return {"layers": [{**words_, "at": t, "in": "slam", **lettering(c, words_["size"])}], "moves": [{"move": "shake", "at": t + 0.08, "for": 0.32, "much": 20}], "sounds": [["boom", t + 0.04, 1.0]]}
    size = _big(text, 900, 330 * _rows(text), 330, c.look)
    y = y if y is not None else (max(c.chin + 130, c.caption_y - 60) if c.full else c.zone[1] + c.zone[3] / 2)  # the word takes the captions' place
    lines = [{"line": [[0, 0], [0, -1]], "x": "540 + (330 + 60*rand(i))*sin(i/n*6.283)", "y": f"{y} - (190 + 40*rand(i+9))*cos(i/n*6.283)", "rotate": "i/n*360", "sy": [[0, 0], [0.1, 90, "out"], [0.28, 0, "in"]], "repeat": 16, "stroke": "spark" if c.full else "accent", "width": 9, "at": t + 0.06, "for": 0.3}]
    word = {"text": text, "x": 540, "y": y, "size": size, "at": t, "for": life, "in": "slam", "rotate": (c.seed % 5 - 2) * 1.6, **lettering(c, size)}
    return {"layers": lines + [word], "moves": [{"move": "shake", "at": t + 0.08, "for": 0.32, "much": 20}, {"move": "punch", "at": t, "to": 1.10, "for": life}], "sounds": [["boom", t + 0.04, 1.0]], "hush": [[t, t + life]] if c.full else []}


def swap(c: Scene, wrong: str, right: str, at=None, y: float | None = None, **_) -> Made:
    """A belief gets crossed out, and what is true takes its place."""
    turn = c.time(at, c.length * 0.45)
    y = y if y is not None else (c.open_top[0] if c.full else c.zone[1] + c.zone[3] * 0.56)
    size = min(_big(wrong, c.wide - 60, 240, 170, c.look), 170)
    after = min(_big(right, c.wide - 20, 260, 200, c.look), 210)
    wide = paint.width(wrong, c.look.type("title", size))
    layers = [
        {"text": wrong, "x": c.cx, "y": [[0, y], [turn + 0.30, y], [turn + 0.55, y - size * 0.95, "expo"]], "scale": [[0, 1], [turn + 0.30, 1], [turn + 0.55, 0.66, "expo"]], "opacity": [[0, 1], [turn + 0.3, 1], [turn + 0.5, 0.62]], "size": size, "in": "look", **lettering(c, size)},
        {"line": [[-wide / 2 - 26, 8], [-wide / 6, -10], [wide / 5, 10], [wide / 2 + 26, -6]], "smooth": True, "x": c.cx, "y": [[0, y], [0.30, y], [0.55, y - size * 0.95, "expo"]], "scale": [[0, 1], [0.30, 1], [0.55, 0.66, "expo"]], "stroke": "#FF3B30" if c.look["direction"] != "poster" else "accent", "width": 17, "at": turn, "in": {"name": "draw", "for": 0.2}},
        {"text": right, "x": c.cx, "y": y + size * 0.20, "size": after, "at": turn + 0.34, "in": "pop", **lettering(c, after, tone="spark" if c.full else _accent(c.look))},
    ]
    layers = scrim(c, 640, 0.0) + layers
    return {"layers": layers, "sounds": [["pop", 0.0, 0.5], ["wrong", turn, 0.8], ["ding", turn + 0.36, 0.9]]}


def pile(c: Scene, words: list, at=0, **_) -> Made:
    """Words fall in as they are said and stay lying there, criss-cross."""
    x0, y0, w, h = c.zone
    if c.full:
        y0, h = c.open_top[0] - c.open_top[1] / 2, c.open_top[1]
    items, layers, sounds = _spots(c, words, c.time(at)), [], []
    n = len(items)
    size = min(150, h / max(n, 1) * 0.86)
    for k, item in enumerate(items):
        fill = ["accent", "card", "accent2"][k % 3]
        y = y0 + h - (k + 0.5) * h / n
        fitted = min(size, _big(item["text"], w * 0.86, size * 1.2, size, c.look))
        layers.append({"text": item["text"], "x": x0 + w * (0.5 + (c.dice.random() - 0.5) * 0.22), "y": y, "size": fitted, "rotate": (c.dice.random() - 0.5) * 15, "fill": c.look.on(fill), "strong": {"fill": c.look.on(fill)},
                       "box": {"fill": fill, "panel": True, "pad": [fitted * 0.28, fitted * 0.10]}, "at": item["t"], "in": {"name": "drop", "for": 0.55}})  # fmt: skip
        sounds.append(["thud", item["t"] + 0.2, 0.7])
    return {"layers": layers, "sounds": sounds}


def echo(c: Scene, text: str, at=0, **_) -> Made:
    """The same words from top to bottom, all hollow but one."""
    t = c.time(at)
    size = _big(text, 980, 400, 300, c.look)
    rows = int(HEIGHT / (size * 0.98)) + 3
    hollow = {"text": text, "x": f"540 + {'-1' if c.seed % 2 else '1'}*60*sin(t*0.9 + i*0.5)", "y": f"{size * 0.98}*(i - 1) + 40*t", "size": size, "fill": "none", "stroke": "lit" if c.full else "ink", "width": 4, "opacity": 0.55, "repeat": rows, "stagger": 0.025, "in": "fade", "z": "back", "at": t}
    if c.narrow:
        words_ = _column(c, text)
        return {"layers": [{**hollow, "size": 260, "y": "250*(i - 1) + 40*t", "x": c.cx}, {**words_, "at": t + 0.12, "in": "slam", **lettering(c, words_["size"])}], "sounds": [["whoosh", t, 0.8]]}
    solid = {"text": text, "x": 540, "y": c.zone[1] + c.zone[3] * 0.4 if not c.full else c.open_top[0], "size": size, "at": t + 0.12, "in": "slam", **lettering(c, size)}
    return {"layers": [hollow, *scrim(c, 620, t), solid], "sounds": [["whoosh", t, 0.8]]}


def typed(c: Scene, text: str, kind: str = "", at=0, **_) -> Made:
    """Text that is being typed: into a search field, a note or a console."""
    t = c.time(at)
    kind = kind or {"hud": "console", "pixel": "console", "note": "note"}.get(c.look["direction"], "search")
    x0, y0, w, h = c.zone
    y = c.open_top[0] if c.full else y0 + min(h * 0.4, 260)
    size = min(74, _big(text, w - 220, 100, 74, c.look, "note"))
    life = min(len(text) * 0.075, max(0.5, c.length - t - 0.4))
    gap, left = life / max(len(text), 1), 540 - w / 2 + (150 if kind == "search" else 70)
    width = paint.width(text, c.look.type("note", size))
    layers = [{"panel": [w, 150], "x": 540, "y": y, "radius": 75 if kind == "search" and c.look.skin not in ("pixel", "hud", "block", "line", "bar", "comic", "paper") else c.look.radius, "at": t, "in": "look"}]
    if kind == "search":
        layers.append({"icon": "magnifying-glass", "solid": False, "size": 74, "x": left - 66, "y": y, "fill": "muted", "at": t + 0.05, "in": "fade"})
    layers.append({"text": text, "x": left + width / 2, "y": y, "font": "note", "size": size, "fill": "type", "strong": {"fill": "mark"}, "at": t + 0.18, "in": {"name": "type", "by": "char", "gap": gap}})
    layers.append({"rect": [6, size * 1.05], "x": [[0, left + 6], [life, left + width + 14, "linear"]], "y": y, "fill": "accent", "loop": "blink", "at": t + 0.18})
    return {"layers": layers, "sounds": [["swish", t, 0.5], *[["key", t + 0.18 + k * gap, 0.5] for k in range(0, len(text), 2 if gap < 0.07 else 1)]]}


def chat(c: Scene, items: list, at=0, **_) -> Made:
    """A conversation. Items that start with > come from the other side."""
    x0, y0, w, h = c.zone
    if c.full:
        y0, h = 170, max(c.open_top[1], 300)
    lines, layers, sounds = _spots(c, items, c.time(at)), [], []
    step = min(170 if c.full else 215, h / max(len(lines), 1))
    for k, item in enumerate(lines):
        other = item["text"].startswith(">")
        text = item["text"].lstrip("> ")
        size = _big(text, w * 0.72, step * 0.62, 62 if c.full else 78, c.look, "note")
        wide = paint.width(text.replace("*", ""), c.look.type("note", size)) + size * 1.1
        x = x0 + wide / 2 + 6 if other else x0 + w - wide / 2 - 6
        y, fill = y0 + step * (k + 0.5), "card" if other else "accent"
        tail = {"path": "M0 0 L-34 30 L20 26 Z" if other else "M0 0 L34 30 L-20 26 Z", "x": -wide / 2 + 40 if other else wide / 2 - 40, "y": size * 0.78, "fill": fill}
        layers.append({"group": [tail, {"rect": [wide, size * 1.85], "radius": size * 0.8 if c.look.skin not in ("pixel", "block", "line", "hud") else 6, "fill": fill}, {"text": text, "font": "note", "size": size, "fill": c.look.on(fill), "strong": {"fill": c.look.on(fill)}, "in": "none"}],
                       "x": x, "y": y, "at": item["t"], "in": {"name": "pop", "for": 0.3}})  # fmt: skip
        sounds.append(["bubble", item["t"], 0.8])
    return {"layers": layers, "sounds": sounds}


def stamp(c: Scene, text: str, at=0, y: float | None = None, x: float | None = None, color: str = "", **_) -> Made:
    """A rubber stamp comes down."""
    t, size = c.time(at), _big(text, min(560, c.wide - 90), 260, 170, c.look)
    wide, tall = paint.width(text, c.look.type("title", size)) + size * 0.7, size * 1.5 * _rows(text)
    y = y if y is not None else (c.open_top[0] if c.full else c.zone[1] + c.zone[3] * 0.5)
    x, tone = x if x is not None else c.cx if c.full or c.narrow else 700 if c.seed % 2 else 390, color or ("#E5322D" if c.look["direction"] not in ("neon", "hud", "glass", "poster") else "accent")
    if not color and not c.full and contrast((229, 50, 45) if tone[0] == "#" else c.look.colors[tone], c.look.colors["ground"]) < 2.4:
        tone = "ink"
    body = [{"rect": [wide, tall], "radius": 14, "fill": "none", "stroke": tone, "width": 13, "rough": 1.6}, {"rect": [wide - 40, tall - 40], "radius": 8, "fill": "none", "stroke": tone, "width": 4, "rough": 1.6}, {"text": text, "size": size, "fill": tone, "in": "none"}]
    if c.full:
        body.insert(0, {"rect": [wide, tall], "radius": 14, "fill": "white/0.88"})
    return {"layers": [{"group": body, "x": x, "y": y, "rotate": -11 if c.seed % 2 else 9, "at": t, "in": {"name": "stamp", "for": 0.18}}], "moves": [{"move": "shake", "at": t + 0.12, "for": 0.22, "much": 13}], "sounds": [["stamp", t + 0.08, 1.0]]}


def ribbon(c: Scene, text: str, at=0, **more) -> Made:
    """Two crossing ribbons on which the words keep running."""
    t = c.time(at)
    life = c.rest(t, more.get("for"))
    row = (text.strip() + "  ✕  ").replace("✕", "/") * 9
    y = c.caption_y + 230 if c.full or c.narrow else c.zone[1] + c.zone[3] * 0.5
    if c.safe_area:
        # Keep a complete label on the front ribbon. The crossed band stays attached.
        band = [{"rect": [900, 98], "rotate": 9, "fill": "accent2"},
                {"rect": [900, 112], "fill": "accent"},
                {"text": text.strip(), "size": 70, "fit": 840, "fill": c.look.on("accent"), "in": "none"}]
        return {"layers": [{"group": band, "x": 540, "y": y, "rotate": -4, "at": t, "for": life,
                            "in": "wipe", "out": "fade"}], "sounds": [["whoosh", t, 0.8]]}
    layers = []
    for k, (turn, fill, way) in enumerate([(-7, "accent2", 1), (6, "accent", -1)]):
        layers.append({"group": [{"rect": [1500, 112], "fill": fill}, {"text": row, "size": 70, "fill": c.look.on(fill), "x": f"{way * -150}*t", "in": "none"}], "x": 540, "y": y + k * 14, "rotate": turn, "at": t + k * 0.08, "for": life - k * 0.08, "in": {"name": ["left", "right"][k], "for": 0.35}, "out": {"name": ["right", "left"][k], "for": 0.25}})
    return {"layers": layers, "sounds": [["whoosh", t, 0.8]]}


def ticker(c: Scene, text: str, at=0, label: str = "", **_) -> Made:
    """A news line along the lower edge of the zone."""
    t = c.time(at)
    y = c.caption_y + 150
    if c.safe_area:
        offset = 114 if label else 0
        bar = [{"rect": [918, 90], "fill": "card"},
               {"text": text, "font": "note", "size": 50, "fit": 870 - 2 * offset, "x": offset, "fill": "type"}]
        if label:
            bar += [{"rect": [228, 90], "x": -345, "fill": "accent"},
                    {"text": label, "size": 46, "fit": 196, "x": -345, "fill": "onaccent"}]
        return {"layers": [{"group": bar, "x": 540, "y": y, "at": t, "in": "fade"}], "sounds": [["swish", t, 0.5]]}
    row = ("　".join([text.replace("*", "")] * 6)) + "　"
    layers = [{"rect": [WIDTH, 86], "x": 540, "y": y, "fill": "card", "at": t, "in": {"name": "wipe"}}, {"text": row, "font": "note", "size": 50, "y": y, "x": "900 - 190*t", "fill": "type", "at": t, "in": "none", "anchor": "left", "clip": {"rect": [2000, 86]}}]
    if label:
        layers.append({"text": label, "x": 130, "y": y, "size": 50, "fill": "onaccent", "box": {"fill": "accent", "pad": [34, 17], "radius": 0}, "at": t + 0.1, "in": "left"})
    return {"layers": layers, "sounds": [["swish", t, 0.5]]}


def words(c: Scene, lines: list, **_) -> Made:
    """The spoken words themselves are the picture: every line large, each set differently. For scenes without the speaker."""
    x0, y0, w, h = c.zone
    items, layers, sounds = _spots(c, lines), [], []
    for k, item in enumerate(items):
        end = items[k + 1]["t"] if k + 1 < len(items) else c.length
        text = item["text"]
        if "\n" not in text and len(text.replace("*", "")) > 4 and k % 3 != 1:
            from .script import word_spans

            spans = word_spans(text.replace("*", ""))
            half = min((b for _, b in spans[:-1]), key=lambda b: abs(b - len(text) / 2), default=0)
            if half and "*" not in text:
                text = text[:half].strip() + "\n" + text[half:].strip()
        size = _big(text, w, h * 0.72, [330, 260, 380][k % 3], c.look)
        kind, base = (k + c.seed) % 5, {"text": text, "x": 540, "y": y0 + h * 0.46 if c.shown else 860, "size": size, "at": item["t"], "for": max(0.2, end - item["t"]), "out": "none", "align": ["center", "left", "center", "right"][(k + c.seed) % 4], **lettering(c, size)}
        base |= [
            {"in": {"name": c.look.enter(k), "by": "char", "gap": 0.03}},
            {"in": "slam", "rotate": -4 if k % 2 else 4},
            {"in": {"name": "unmask", "by": "line", "gap": 0.12}},
            {"in": {"name": "rise", "by": "word", "gap": 0.08}, "scale": [[0, 1], [2.5, 1.08, "linear"]]},
            {"in": {"name": "stretch", "by": "char", "gap": 0.04}},
        ][kind]
        layers.append(base)
        sounds.append([["pop", "boom", "swish", "tick", "swish"][kind], item["t"], 0.6])
    return {"layers": layers, "sounds": sounds, "hush": [[items[0]["t"] - 0.05 if items[0]["t"] > 0.3 else 0, c.length]] if items else []}


def quote(c: Scene, text: str, by: str = "", at=0, **_) -> Made:
    """Somebody's words on a card, with marks the size of a hand."""
    t, (_, y0, w, h) = c.time(at), c.zone if not c.full else (90, 170, 900, max(c.open_top[1], 320))
    size = _big(text, w - 200, h - (230 if by else 170), 170, c.look)
    tall = min(h, size * 1.2 * _rows(text) + (250 if by else 190))
    y = y0 + tall / 2 + max(0, (h - tall) * 0.3)
    layers = [{"panel": [w, tall], "x": 540, "y": y, "at": t, "in": "look"}, {"text": "「" if c.tongue.code == "zh" else "“", "font": "serif", "size": 170 if c.tongue.code == "zh" else 260, "x": 540 - w / 2 + 96, "y": y - tall / 2 + (118 if c.tongue.code == "zh" else 150), "fill": "mark", "at": t + 0.12, "in": "pop"}, {"text": text, "x": 540, "y": y - (30 if by else -6), "size": size, "fill": "type", "strong": {"fill": "mark"}, "at": t + 0.2, "in": {"name": "rise", "by": "line", "gap": 0.14}}]
    if by:
        layers.append({"text": by, "font": "note", "size": 44, "fill": "muted", "x": 540, "y": y + tall / 2 - 62, "at": t + 0.5, "in": "fade"})
    return {"layers": layers, "sounds": [["swish", t, 0.7]]}


# ---------------------------------------------------------------- information


def heading_beside(c: Scene, text: str, at: float = 0.0) -> dict:
    """What a corner scene is about, large, next to the small picture of the speaker."""
    x, y, w, h = c.beside
    if "\n" not in text and length(text.replace("*", "")) > 4.5:
        text = two_rows(text)
    return {"text": text, "x": x + w / 2, "y": y + h / 2, "size": _big(text, w, h, 190, c.look), "fill": "ink", "strong": {"fill": _accent(c.look)}, "at": at, "in": "look"}


def list_(c: Scene, items: list, heading: str = "", at=0, style: int | None = None, **_) -> Made:
    """Points that arrive as they are named. In a small space they take turns, in a large one they stay."""
    x0, y0, w, h = c.zone
    points, layers, sounds, n = _spots(c, items, c.time(at)), [], [], max(len(items), 1)
    if c.full or h < 380:  # one at a time, large, with its number
        y = c.open_top[0] if c.full else y0 + h * 0.5
        for k, item in enumerate(points):
            end = points[k + 1]["t"] if k + 1 < n else c.length
            size = min(_big(item["text"], w - 230, 200, 130, c.look), 130)
            life = max(0.2, end - item["t"])
            badge = {"icon": item["icon"], "size": 92, "fill": "onaccent", "in": "none"} if item.get("icon") else {"text": str(k + 1), "font": "title", "size": 96, "fill": "onaccent", "in": "none"}
            wide = paint.width(item["text"].replace("*", ""), c.look.type("title", size))
            left = 540 - (wide + 170) / 2
            layers.append({"group": [{"panel": [138, 138], "fill": "accent", "in": "none"}, badge], "x": left + 69, "y": y, "at": item["t"], "for": life, "in": {"name": "spin"}, "out": "none"})
            layers.append({"text": item["text"], "x": left + 170 + wide / 2, "y": y, "size": size, "at": item["t"] + 0.06, "for": life - 0.06 if life > 0.3 else life, "in": {"name": c.look.enter(k)}, "out": "none", **lettering(c, size)})
            sounds.append(["pop", item["t"], 0.8])
        return {"layers": layers, "sounds": sounds}
    kind, top = (style if style is not None else c.seed) % 4, y0
    if heading:
        layers.append({"text": heading, "x": 540, "y": y0 + 46, "size": min(84, _big(heading, w, 90, 84, c.look)), "in": "look", "at": c.time(at), **({"fill": "ink", "strong": {"fill": _accent(c.look)}})})
        top += 116
    step, first = min((h - (top - y0)) / n, 210), c.time(at)
    for k, item in enumerate(points):
        y, text, icon = top + step * (k + 0.5), item["text"], item.get("icon")
        size = min(_big(text, w - 250, step * 0.62, 128, c.look), step * 0.58)
        lead = {"icon": icon, "size": size * 1.05} if icon else {"text": str(k + 1), "size": size * 1.05, "in": "none"}
        if item["t"] - first > 0.5:  # what is still to come waits as an empty place, so everybody sees how many there will be
            early = {"y": y, "at": first + 0.07 * k, "until": item["t"] + 0.12, "in": "fade", "out": "fade"}
            if kind == 1:
                layers.append({"group": [{"circle": 55, "fill": "none", "stroke": "line", "width": 6}, {**lead, "size": 70, "fill": "line", "in": "none"}], "x": x0 + 70, **early})
            elif kind == 3:
                layers.append({"group": [{"line": [[-w / 2, step / 2], [w / 2, step / 2]], "stroke": "line", "width": 3}, {**lead, **({} if icon else {"text": f"{k + 1:02d}"}), "x": x0 + 78 - 540, "size": size * 1.25, "fill": "line", "in": "none"}], "x": 540, **early})
            else:
                wide = w if kind == 0 else w * 0.78
                layers.append({"group": [{"rect": [wide - 6, step - 32], "radius": min(c.look.radius, step / 3), "fill": "none", "stroke": "line", "width": 5}, {**lead, "x": -w / 2 + 92 if kind == 0 else 0, "fill": "line", "in": "none"}], "x": 540 if kind == 0 else x0 + w / 2 + (k - (n - 1) / 2) * 54, **early})
        if kind == 0:  # a card for every point
            layers.append({"group": [{"panel": [w, step - 26], "in": "none"}, {**lead, "x": -w / 2 + 92, "fill": "mark", "in": "none"}, {"text": text, "x": -w / 2 + 170, "anchor": "left", "size": size, "fill": "type", "strong": {"fill": "mark"}, "in": "none"}], "x": 540, "y": y, "at": item["t"], "in": {"name": c.look.enter(k)}})
        elif kind == 1:  # numbers in circles, joined by a line
            if k:
                layers.append({"line": [[0, -step + 62], [0, -62]], "x": x0 + 70, "y": y, "stroke": "accent", "width": 7, "at": item["t"] - 0.1, "in": {"name": "draw", "for": 0.25}})
            layers.append({"group": [{"circle": 58, "fill": "accent"}, {**lead, "size": 70, "fill": "onaccent", "in": "none"}], "x": x0 + 70, "y": y, "at": item["t"], "in": "pop"})
            layers.append({"text": text, "x": x0 + 165, "anchor": "left", "y": y, "size": size * 1.08, "fill": "ink", "strong": {"fill": _accent(c.look)}, "at": item["t"] + 0.08, "in": {"name": "left"}})
        elif kind == 2:  # steps that lean to one side
            fill = ["accent", "card", "accent2"][k % 3]
            layers.append({"text": text, "x": x0 + w / 2 + (k - (n - 1) / 2) * 54, "y": y, "size": size * 1.05, "fill": c.look.on(fill), "strong": {"fill": c.look.on(fill)}, "box": {"fill": fill, "panel": True, "pad": [size * 0.42, size * 0.20]}, "rotate": (-1) ** k * 2, "at": item["t"], "in": {"name": ["left", "right"][k % 2]}})
        else:  # large numbers, thin lines
            layers.append({"line": [[-w / 2, step / 2], [w / 2, step / 2]], "x": 540, "y": y, "stroke": "line", "width": 3, "at": item["t"], "in": {"name": "draw", "for": 0.4}})
            layers.append({"text": f"{k + 1:02d}" if not icon else " ", "x": x0 + 78, "y": y, "size": size * 1.25, "fill": _accent(c.look), "at": item["t"], "in": {"name": "unmask"}})
            if icon:
                layers.append({"icon": icon, "x": x0 + 78, "y": y, "size": size * 1.2, "fill": _accent(c.look), "at": item["t"], "in": "pop"})
            layers.append({"text": text, "x": x0 + 190, "anchor": "left", "y": y, "size": size * 1.08, "fill": "ink", "strong": {"fill": _accent(c.look)}, "at": item["t"] + 0.05, "in": {"name": "unmask"}})
        sounds.append(["pop" if kind != 3 else "tick", item["t"], 0.8])
    return {"layers": layers, "sounds": sounds}


def count(c: Scene, value: str, label: str = "", at=None, start: float = 0, style: int | None = None, **_) -> Made:
    """A figure that runs up to its value: use a figure from the recording."""
    m = re.search(r"\d[\d,]*(?:\.\d+)?", value)
    if not m:
        raise Problem(f"`count` needs a figure in `value`, for example 4 years, not {value}")
    number, unit, before = float(m[0].replace(",", "")), value[m.end() :].strip(), value[: m.start()].strip()
    places = len(m[0].partition(".")[2])
    t = c.time(at, 0.0 if at is None else 0.0)
    x0, y0, w, h = c.zone
    y = c.open_top[0] if c.full else y0 + h * 0.44
    tall = c.open_top[1] * 0.72 if c.full else h * 0.60
    under = bool(re.fullmatch("[A-Za-z' ]{3,}", unit))  # a unit written out stands below its figure
    whole = m[0] + (f" {unit}" if unit and not under else "")
    size, kind = _big(whole, min(w, 940) * 0.88, tall, 460, c.look), (style if style is not None else c.seed) % 3
    if before in ("$", "€", "£"):  # a currency stands right in front of its figure
        money, before = before, ""
    else:
        money = ""
    year = number >= 1000 and number < 2200 and places == 0 and "," not in m[0]
    run = [[0, (number - 40 if year else start)], [0.75, number, "expo"]]
    sign = unit in ("°", "%")  # a sign belongs to the figure, a word stands beside it
    wide, small = paint.width(money + m[0], c.look.type("title", size)), size * (0.40 if not sign else 0.92 if unit == "°" else 0.62)
    unit_wide, air = paint.width(unit, c.look.type("title", small)) if unit and not under else 0, small * (0.25 if not sign else 0.04)
    left = c.cx - (wide + unit_wide + (air if unit_wide else 0)) / 2
    if under:
        size, y = min(size, tall / 1.5), y - min(size, tall / 1.5) * 0.24
        wide = paint.width(money + m[0], c.look.type("title", size))
        left = c.cx - wide / 2
    letters = lettering(c, size, tone="spark" if c.full else _accent(c.look))
    form = money + ("{:." + str(places) + "f}" if places or year or "," not in m[0] else "{:,.0f}")
    layers = [{"text": "#", "count": run, "form": form, "x": left + wide / 2, "y": y, "size": size, "at": t, "in": {"name": "slam"} if kind == 1 else {"name": "rise"}, **letters}]
    if under:
        below = min(_big(unit, min(w, 940) * 0.88, size * 0.6, size * 0.5, c.look), size * 0.5)
        layers.append({"text": unit, "x": c.cx, "y": y + size * 0.46 + below * 0.62, "size": below, "at": t + 0.35, "in": "pop", **lettering(c, below)})
    elif unit:
        layers.append({"text": unit, "x": left + wide + air + unit_wide / 2, "y": y + (size - small) * (0.36 if unit != "°" else -0.36), "size": small, "at": t + 0.35, "in": "pop", **lettering(c, small, tone="spark" if c.full and sign else _accent(c.look) if sign else "")})
    if before:
        layers.append({"text": before, "x": c.cx, "y": y - size * 0.62, "font": "note", "size": 60, "fill": "lit" if c.full else "ink", "at": t, "in": "fade", "shadow": {"blur": 10, "alpha": 0.6} if c.full else None})
    if label:
        layers.append({"text": label, "x": c.cx, "y": y + size * (0.62 if not under else 1.12) + 8, "size": min(66, _big(label, min(w, 940), 90, 66, c.look, "note")), "font": "note", "fill": "lit" if c.full else "ink", "at": t + 0.3, "in": "fade", "shadow": {"blur": 10, "alpha": 0.7} if c.full else None})
    if kind == 2:
        layers.insert(0, {"star": size * 0.95, "points": 20, "inner": size * 0.78, "x": c.cx, "y": y, "fill": "accent2/0.9" if not c.full else "accent/0.85", "rotate": "t*14", "at": t, "in": "pop", "z": "back"})
    if unit == "%" and kind == 0 and not c.full and h > 500:
        r = min(w, h) * 0.40
        layers = [{"circle": r, "x": 540, "y": y, "fill": "none", "stroke": "line", "width": 46, "at": t}, {"path": f"M0 {-r} A{r} {r} 0 1 1 -0.1 {-r}", "x": 540, "y": y, "stroke": "accent", "width": 46, "trim": [0, [[0, 0], [0.9, min(number, 100) / 100, "expo"]]], "at": t}] + layers
        for layer in layers[2:]:
            if layer.get("text") in ("#", unit):
                layer["scale"] = 0.62
                layer["x"] = 540 + (layer["x"] - 540) * 0.62
                layer["y"] = y + (layer["y"] - y) * 0.62
    return {"layers": layers, "sounds": [["ticks", t, 0.7], ["ding", t + 0.72, 0.8]], "moves": [{"move": "punch", "at": t + 0.6, "to": 1.06}] if c.full else []}


def versus(c: Scene, left: str, right: str, win: str = "", heads: list | None = None, say: list | None = None, style: int | None = None, at=0, **_) -> Made:
    """Two sides next to each other. `win` is left or right: the other one steps back."""
    x0, y0, w, h = c.zone if not c.full else (60, 170, 960, max(c.open_top[1], 340))
    t = c.time(at)
    a, b = (c.time(say[0]), c.time(say[1])) if say else (t, max(t + 0.5, c.length * 0.4))
    stacked, layers, sounds = (h > w * 0.7 and (style if style is not None else c.seed) % 2 == 1), [], []
    end = max(a, b) + 0.7
    for k, (text, when) in enumerate(((left, a), (right, b))):
        wins, loses = win == ["left", "right"][k], win == ["right", "left"][k]
        bw, bh = (w, h / 2 - 22) if stacked else (w / 2 - 14, min(h, 560))
        x, y = (540, y0 + bh / 2 + k * (bh + 44)) if stacked else (x0 + bw / 2 + k * (bw + 28), y0 + bh / 2)
        fill = ("accent" if wins else "card") if win else ["card", "accent"][k]
        size = _big(text, bw - 70, bh - (128 if heads else 84), 150, c.look)
        if when - t > 0.5 and not c.full:  # the empty place of the side that comes later
            layers.append({"rect": [bw - 6, bh - 6], "radius": min(c.look.radius, bh / 3), "x": x, "y": y, "fill": "none", "stroke": "line", "width": 5, "at": t + 0.1 * k, "until": when + 0.3, "in": "fade", "out": "fade"})
        body = [{"panel": [bw, bh], "fill": fill, "in": "none"}, {"text": text, "size": size, "y": 26 if heads else 0, "fill": c.look.on(fill), "strong": {"fill": "mark" if fill == "card" else c.look.on(fill)}, "in": "none"}]
        if heads:
            body.append({"text": heads[k], "font": "note", "size": 54, "fit": bw - 60, "y": -bh / 2 + 56, "fill": c.look.on(fill), "opacity": 0.8, "in": "none"})
        layers.append({"group": body, "x": x, "y": y, "at": when, "in": {"name": ["left", "right"][k], "for": 0.4}, **({"opacity": [[0, 1], [end - when, 1], [end - when + 0.3, 0.42]], "scale": [[0, 1], [end - when, 1], [end - when + 0.3, 0.93]]} if loses else {})})
        if wins or loses:
            layers.append({"group": [{"circle": 58, "fill": "#19B45B" if wins else "#FF3B30"}, {"icon": "check" if wins else "x", "solid": False, "size": 78, "fill": "white", "in": "none"}], "x": x + bw / 2 - 40, "y": y - bh / 2 + 20, "at": end, "in": "pop"})
        sounds.append(["whoosh", when, 0.7])
    if win:
        sounds.append(["ding", end, 0.8])
    elif not stacked:
        layers.append({"text": "VS", "x": 540, "y": y0 + min(h, 560) / 2, "size": 92, "fill": "onaccent2", "box": {"fill": "accent2", "pad": [26, 14], "radius": 60}, "at": max(a, b) + 0.1, "in": "spin"})
    return {"layers": layers, "sounds": sounds}


def steps(c: Scene, items: list, heading: str = "", at=0, **_) -> Made:
    """A path with stations: years, stages, a process. Items are {"when": "2017", "text": "<LR:event>", "say": "2017"}."""
    x0, y0, w, h = c.zone if not c.full else (70, 170, 940, max(c.open_top[1], 300))
    points = _spots(c, [i if isinstance(i, dict) else {"text": i} for i in items], c.time(at))
    layers, sounds, n = [], [], len(points)
    if heading and h > 420:
        layers.append({"text": heading, "x": x0 + 24, "anchor": "left", "y": y0 + 50, "size": 100, "fit": w - 40, "fill": "ink" if not c.full else "lit", "strong": {"fill": _accent(c.look)}, "in": "look"})
        y0, h = y0 + 130, h - 130
    faint = "line" if not c.full else "white/0.35"
    if h >= 420:  # downwards
        step, x = min(h / n, 330), x0 + 60
        if n > 1:  # the whole path is there from the start and lights up station by station
            layers.append({"line": [[0, 0], [0, step * (n - 1)]], "x": x, "y": y0 + step * 0.5, "stroke": faint, "width": 10, "in": {"name": "draw", "for": 0.5}})
        layers += [{"circle": 21, "x": x, "y": y0 + step * (k + 0.5), "fill": "ground", "stroke": faint, "width": 9, "at": 0.08 * k, "in": "pop"} for k in range(n)]
        for k, item in enumerate(points):
            y = y0 + step * (k + 0.5)
            if k:
                layers.append({"line": [[0, -step], [0, 0]], "x": x, "y": y, "stroke": "accent", "width": 10, "at": max(0, item["t"] - 0.22), "in": {"name": "draw", "for": 0.3}})
            layers.append({"circle": 30, "x": x, "y": y, "fill": "accent", "stroke": "ground", "width": 9, "at": item["t"], "in": "pop"})
            layers.append({"circle": [[0, 30], [0.5, 92, "out"]][0][1], "scale": [[0, 1], [0.5, 3.0, "out"]], "x": x, "y": y, "fill": "none", "stroke": "accent", "width": 5, "opacity": [[0, 0.9], [0.5, 0]], "at": item["t"], "for": 0.5, "out": "none"})
            text = item["text"]
            if item.get("when"):
                layers.append({"text": str(item["when"]), "x": x + 80, "anchor": "left", "y": y - step * 0.19, "size": min(step * 0.44, 150), "fill": _accent(c.look), "at": item["t"], "in": {"name": "unmask"}})
            size = min(_big(text, w - 150, step * 0.4, 110, c.look), 110)
            layers.append({"text": text, "x": x + 80, "anchor": "left", "y": y + (step * 0.20 if item.get("when") else 0), "size": size, "fill": "ink", "strong": {"fill": _accent(c.look)}, "at": item["t"] + 0.08, "in": {"name": "unmask"}})
            sounds.append(["tick" if k < n - 1 else "ding", item["t"], 0.8])
    else:  # sideways
        gap, y, light = w / n, y0 + h * 0.40, "lit" if c.full else "ink"
        if n > 1:
            layers.append({"line": [[0, 0], [gap * (n - 1), 0]], "x": x0 + gap / 2, "y": y, "stroke": faint, "width": 9, "in": {"name": "draw", "for": 0.5}})
        for k, item in enumerate(points):
            x = x0 + gap * (k + 0.5)
            if k:
                layers.append({"line": [[-gap, 0], [0, 0]], "x": x, "y": y, "stroke": "spark" if c.full else "accent", "width": 9, "at": max(0, item["t"] - 0.22), "in": {"name": "draw", "for": 0.3}})
            layers.append({"circle": 26, "x": x, "y": y, "fill": "spark" if c.full else "accent", "stroke": "black" if c.full else "ground", "width": 7, "at": item["t"], "in": "pop"})
            shade = {"shadow": {"blur": 12, "alpha": 0.75}} if c.full else {}
            if item.get("when"):
                layers.append({"text": str(item["when"]), "x": x, "y": y - 84, "size": min(84, gap * 0.36), "fit": gap - 20, "fill": "spark" if c.full else _accent(c.look), "at": item["t"], "in": "pop", **shade})
            layers.append({"text": item["text"], "x": x, "y": y + 78, "font": "note", "size": 50, "fit": gap - 16, "fill": light, "at": item["t"] + 0.08, "in": "fade", **shade})
            sounds.append(["tick", item["t"], 0.8])
    return {"layers": layers, "sounds": sounds}


def bars(c: Scene, items: list, heading: str = "", at=0, **_) -> Made:
    """Bars that grow. Items are {"text": "<LR:label>", "value": 2, "show": "<LR:figure>", "main": true}."""
    x0, y0, w, h = c.zone if not c.full else (80, 170, 920, max(c.open_top[1], 320))
    points = _spots(c, items, c.time(at))
    most = max(float(i.get("value", 0)) for i in points) or 1.0
    layers, sounds = [], []
    if heading and h > 360:
        layers.append({"text": heading, "x": 540, "y": y0 + 40, "size": 66, "fit": w, "fill": "ink" if not c.full else "lit", "in": "look"})
        y0, h = y0 + 100, h - 100
    if c.full:
        layers.append({"rect": [w + 60, h + 20], "x": 540, "y": y0 + h / 2, "radius": c.look.radius, "fill": "black/0.55", "in": "fade"})
    step, light = min(h / len(points), 170), "lit" if c.full else "ink"
    for k, item in enumerate(points):
        y, share, main = y0 + step * (k + 0.5), float(item["value"]) / most, item.get("main", len(points) == 1)
        long, tall = max(30.0, (w - 330) * share), step * 0.56
        layers.append({"text": item["text"], "x": x0 + 190, "anchor": "right", "y": y, "font": "note", "size": min(54, tall * 0.9), "fit": 190, "fill": light, "at": item["t"], "in": "fade"})
        layers.append({"rect": [long, tall], "x": x0 + 210 + long / 2, "y": y, "radius": min(c.look.radius, tall / 2), "fill": "accent" if main else ("line" if not c.full else "white/0.4"), "at": item["t"], "in": {"name": "wipe", "for": 0.6, "ease": "expo"}})
        layers.append({"text": str(item.get("show", item["value"])), "x": x0 + 226 + long, "anchor": "left", "y": y, "size": min(66, tall), "fill": light if not main else (_accent(c.look) if not c.full else "spark"), "at": item["t"] + 0.4, "in": "pop"})
        sounds.append(["swish", item["t"], 0.6])
    return {"layers": layers, "sounds": sounds}


def tag(c: Scene, text: str, note: str = "", at=0, style: int | None = None, **more) -> Made:
    """A name plate: who or what is being talked about."""
    t, kind = c.time(at), (style if style is not None else c.seed) % 3
    life = c.rest(t, more.get("for"))
    k = 1.0 if c.full or c.narrow else 1.25 if c.cut or c.zone[3] < 300 else 1.6  # with half a screen to itself the plate is larger
    size, small = min(_big(text, 520 * k, 110 * k, 92 * k, c.look), 92 * k), 40 * k
    wide = max(paint.width(text.replace("*", ""), c.look.type("title", size)), paint.width(note, c.look.type("note", small)) if note else 0) + 84 * k
    tall = size * 1.25 + (62 if note else 26) * k
    y = c.caption_y - 190 - tall / 2 if c.full else c.zone[1] + c.zone[3] - tall / 2 - 10
    side = -1 if c.seed % 2 else 1
    if c.full and c.shown and y - tall / 2 < c.chin - 40:  # a face this close needs the space: the plate goes up, beside the hair
        y, kind = max(200 + tall / 2, c.top - tall * 0.3), kind if kind != 1 else 2
    x = 540 + side * (WIDTH / 2 - 70 - wide / 2) * (1 if c.full else 0)
    body = [{"panel": [wide, tall], "in": "none"}, {"text": text, "size": size, "y": -24 * k if note else 0, "fill": "type", "strong": {"fill": "mark"}, "in": "none"}]
    if note:
        body.append({"text": note, "font": "note", "size": small, "fit": wide - 60, "y": tall / 2 - 46 * k, "fill": "muted", "in": "none"})
    layers = [{"group": body, "x": x, "y": y, "at": t, "for": life, "in": {"name": ["left", "swing", "pop"][kind] if side < 0 else ["right", "swing", "pop"][kind]}, "out": "fade"}]
    if c.full and c.shown and kind == 1:  # a line from the speaker to the plate
        fx, fy, fh = c.face
        x1, y1 = x - side * wide * 0.1, y - tall / 2
        layers.insert(0, {"line": [[fx + side * fh * 0.34, fy + fh * 0.30], [x1, fy + fh * 0.30], [x1, y1]], "x": 0, "y": 0, "stroke": "spark", "width": 5, "at": t, "for": life, "in": {"name": "draw", "for": 0.3}})
        layers.insert(1, {"circle": 13, "x": fx + side * fh * 0.34, "y": fy + fh * 0.30, "fill": "spark", "at": t, "for": life, "in": "pop"})
    return {"layers": layers, "sounds": [["swish", t, 0.7]]}


def icons(c: Scene, items: list, at=0, style: int | None = None, **_) -> Made:
    """Symbols for what is being named: {"icon": "book", "text": "<LR:word>", "say": "<LR:word>"}. See `lereels icons WORD`."""
    points = _spots(c, [i if isinstance(i, dict) else {"icon": i} for i in items], c.time(at))
    n, layers, sounds = len(points), [], []
    kind = (style if style is not None else c.seed) % 3
    if kind == 2 and style is None and c.look["ground"] in ("sun", "waves", "circles", "blobs", "confetti", "halftone", "split"):
        kind = 0  # a bare symbol gets lost on a colourful ground
    fills = ["accent", "accent2", "card"]
    if not c.full and not c.narrow and c.zone[3] < 280:  # a low strip: the word stands beside its symbol
        return _strip(c, points)
    for k, item in enumerate(points):
        fill = fills[k % 3]
        if c.full and c.shown:  # an arc around the head
            a = math.radians(-90 + (k - (n - 1) / 2) * min(46, 130 / max(n, 1)))
            r = max(c.face[2] * 0.98, 390)
            x, y, size = clamp(c.face[0] + r * math.cos(a), 120, 960), max(c.face[1] + r * 1.06 * math.sin(a), 230), 150
        else:
            x0, y0, w, h = c.zone
            row = 1 if c.narrow else min(n, 3) if h < 420 or n != 4 else 2
            x, y = x0 + w * ((k % row) + 0.5) / row, y0 + h * ((k // row) + 0.5) / math.ceil(n / row)
            size = min(w / row * 0.62, h / math.ceil(n / row) * 0.58, 300)
            y -= size * 0.06 + 25  # symbol and word together stand in the middle
        symbol = {"icon": item["icon"], "size": size * 0.68, "fill": c.look.on(fill), "in": "none"}
        plate = {"circle": size * 0.56, "fill": fill} if kind == 0 and c.look.skin not in ("pixel", "hud", "comic") else {"panel": [size * 1.1, size * 1.1], "fill": fill, "in": "none"}
        body = [plate, symbol] if kind != 2 or c.full else [{"icon": item["icon"], "size": size, "fill": _accent(c.look), "in": "none"}]
        if item.get("text"):
            body.append({"text": item["text"], "font": "note", "size": size * 0.24 + 14, "y": size * 0.56 + 44, "fill": "lit" if c.full else "ink", "in": "none", **({"shadow": {"blur": 10, "alpha": 0.8}} if c.full else {"stroke": "ground", "width": 7})})
        if not (c.full and c.shown) and item["t"] > 0.5:  # what is still to come waits as a shadow, so the space is never empty
            layers.append({"icon": item["icon"], "x": x, "y": y, "size": size * 0.8, "fill": "line", "at": 0.06 * k, "for": item["t"] - 0.06 * k, "in": "pop", "out": "none"})
        layers.append({"group": body, "x": x, "y": y, "rotate": (-1) ** k * 5, "at": item["t"], "in": {"name": "spin" if kind == 1 else "pop"}, "loop": "float"})
        sounds.append(["pop", item["t"], 0.8])
    return {"layers": layers, "sounds": sounds}


def _strip(c: Scene, points: list[dict]) -> Made:
    x0, y0, w, h = c.zone
    cell, layers = w / len(points), []
    side = min(h * 0.62, cell * 0.36, 130)
    for k, item in enumerate(points):
        word, fill = str(item.get("text", "")), ["accent", "accent2", "card"][k % 3]
        size = min(side * 0.58, _big(word, cell - side - 40, 120, 90, c.look)) if word else 0
        wide = paint.width(word, c.look.type("title", size)) if word else 0
        body = [{"panel": [side, side], "x": -(wide + 22) / 2 if word else 0, "fill": fill, "in": "none"}, {"icon": item["icon"], "x": -(wide + 22) / 2 if word else 0, "size": side * 0.66, "fill": c.look.on(fill), "in": "none"}]
        if word:
            body.append({"text": word, "x": (side + 22) / 2, "size": size, "fill": "ink", "in": "none"})
        layers.append({"group": body, "x": x0 + cell * (k + 0.5), "y": y0 + h / 2, "at": item["t"], "in": "pop"})
    return {"layers": layers, "sounds": [["pop", i["t"], 0.8] for i in points]}


def photo(c: Scene, file: str, caption: str = "", focus: list | None = None, mark: list | None = None, at=0, **more) -> Made:
    """A picture, screenshot or logo the person supplied. `mark` is the part to point at: [x, y, width, height] in shares."""
    t, life = c.time(at), None
    life = c.rest(t, more.get("for"))
    x0, y0, w, h = c.zone if not c.full else (110, 170, 860, max(c.open_top[1], 420))
    center, tall = x0 + w / 2, h - (96 if caption else 20)
    tilt = 0 if c.look.skin in ("line", "bar", "film", "hud", "glass") else (c.dice.random() - 0.5) * 7
    edge = {"sticker": ("white", 16), "paper": ("white", 22), "comic": ("black", 10), "neon": ("accent", 6), "pixel": ("ink", 10), "retro": ("card", 14), "hud": ("accent", 4)}.get(c.look.skin)
    picture = {"image": file, "size": [w * 0.94, tall], "fit": "contain" if more.get("whole") else "cover", "radius": c.look.radius * 0.7, "shadow": "soft", "in": "none"}
    if focus:
        picture["focus"] = focus
    if edge:
        picture |= {"stroke": edge[0], "width": edge[1]}
    layers = [{"group": [picture], "x": center, "y": y0 + tall / 2 + 8, "rotate": tilt, "at": t, "for": life, "in": "look", "loop": "drift"}]
    if mark:
        mx, my = center + (mark[0] + mark[2] / 2 - 0.5) * w * 0.94, y0 + 8 + (mark[1] + mark[3] / 2) * tall
        layers.append({"circle": [mark[2] * w * 0.5 + 16, mark[3] * tall * 0.5 + 16], "x": mx, "y": my, "fill": "none", "stroke": "#FF3B30", "width": 11, "rough": 2, "at": t + 0.6, "for": max(0.2, life - 0.6), "in": {"name": "draw", "for": 0.45}})
    if caption:
        layers.append({"text": caption, "font": "note", "size": 46, "fit": w, "x": center, "y": y0 + h - 34, "fill": "lit" if c.full else "ink", "at": t + 0.25, "for": max(0.2, life - 0.25), "in": "fade", **({"shadow": {"blur": 10, "alpha": 0.8}} if c.full else {})})
    return {"layers": layers, "sounds": [["shutter" if not mark else "swish", t, 0.7]] + ([["pen", t + 0.6, 0.6]] if mark else [])}


# ---------------------------------------------------------------- the speaker


def trail(c: Scene, at=0, **more) -> Made:
    """Coloured shadows of the speaker fan out behind them."""
    t = c.time(at)
    life = c.rest(t, more.get("for", 1.6))
    tones = ["accent", "accent2", "accent3"]
    far = 1 if c.seed % 2 else -1
    layers = [{"person": True, "fill": tones[k % 3], "z": "back", "x": [[0, "face_x"], [0.28, f"face_x + {far * (k + 1) * 62}", "back"], [life - 0.2, f"face_x + {far * (k + 1) * 62}"], [life, "face_x", "in"]], "y": "face_y", "at": t, "for": life, "in": "none", "out": "none", "opacity": 0.95 - 0.12 * k} for k in range(2, -1, -1)]
    return {"layers": layers, "sounds": [["whoosh", t, 0.9]], "moves": [{"move": "punch", "at": t, "to": 1.05, "for": life}]}


def outline(c: Scene, at=0, color: str = "", **more) -> Made:
    """A line around the speaker, like a cut-out sticker, for a moment."""
    t = c.time(at)
    life = c.rest(t, more.get("for", 1.4))
    return {"layers": [{"person": True, "stroke": color or ("white" if c.look.skin != "comic" else "black"), "width": 16, "x": "face_x", "y": "face_y", "at": t, "for": life, "in": "none", "out": "none"}],
            "moves": [{"move": "focus", "at": t, "for": life, "kind": "color", "fill": c.dice.choice(["accent", "accent2"])}, {"move": "punch", "at": t, "to": 1.12, "for": life}], "sounds": [["snap", t, 0.9]]}  # fmt: skip


def focus(c: Scene, at=0, kind: str = "", **more) -> Made:
    """Everything but the speaker steps back: dark, blurred, grey, or in one colour."""
    t = c.time(at)
    kind = kind or {"cinema": "dark", "poster": "mono", "editorial": "mono", "bold": "color", "comic": "color", "sticker": "color", "neon": "dark"}.get(c.look["direction"], c.dice.choice(["dark", "blur", "color"]))
    return {"moves": [{"move": "focus", "at": t, "for": c.rest(t, more.get("for", 2.0)), "kind": kind}, {"move": "punch", "at": t, "to": 1.08, "for": c.rest(t, more.get("for", 2.0))}], "sounds": [["air", t, 0.8]]}


def rays(c: Scene, at=0, **more) -> Made:
    """Light or speed lines shoot out from behind the head."""
    t = c.time(at)
    life = c.rest(t, more.get("for", 1.8))
    n = 26
    beam = {"path": "M0 0 L-52 -1700 L52 -1700 Z", "x": "face_x", "y": "face_y", "rotate": f"i/n*360 + {7 if c.seed % 2 else -7}*t + 6*rand(i)", "sx": "0.4 + 1.1*rand(i+3)", "scale": [[0, 0], [0.22, 1, "expo"]], "fill": "spark/0.85" if c.full else "line", "repeat": n, "z": "back", "at": t, "for": life, "out": "fade"}
    return {"layers": [beam], "sounds": [["whoosh", t, 0.8], ["shine", t + 0.05, 0.6]]}


def freeze(c: Scene, at=0, text: str = "", **more) -> Made:
    """The picture stops while the voice goes on, like a photo being taken. With `text`, the photo gets a label."""
    t = c.time(at)
    life = c.rest(t, more.get("for", 1.1))
    layers = [{"rect": [WIDTH, HEIGHT], "fill": "white", "opacity": [[0, 0.95], [0.18, 0, "out"]], "at": t, "for": 0.2, "out": "none"}]
    if c.cuts:
        layers.append({"person": True, "stroke": "white", "width": 15, "x": "face_x", "y": "face_y", "at": t, "for": life, "in": "none", "out": "none"})
    if text:
        size = min(_big(text, 620, 160, 120, c.look), 120)
        fill = "accent"
        layers.append({"text": text, "x": 540 + (240 if c.seed % 2 else -240), "y": max(230, c.top - 20), "size": size, "fill": c.look.on(fill), "strong": {"fill": c.look.on(fill)}, "box": {"fill": fill, "panel": True}, "rotate": -7 if c.seed % 2 else 6, "at": t + 0.12, "for": max(0.2, life - 0.12), "in": "stamp"})
    return {"layers": layers, "moves": [{"move": "freeze", "at": t, "for": life}, {"move": "focus", "at": t, "for": life, "kind": "mono"}, {"move": "tilt", "at": t, "for": life, "to": -3 if c.seed % 2 else 3}, {"move": "punch", "at": t, "to": 1.10, "for": life}], "sounds": [["shutter", t, 1.0]]}


def clones(c: Scene, at=0, count: int = 6, **more) -> Made:
    """The picture many times over, each in its own colour, for a second."""
    t = c.time(at)
    life = c.rest(t, more.get("for", 1.0))
    columns = 2 if count <= 6 else 3
    rows = math.ceil(count / columns)
    w, h, tones, layers = WIDTH / columns, HEIGHT / rows, ["accent", "accent2", "accent3", "spark"], []
    for k in range(count):
        layers.append({"footage": [w - 8, h - 8], "tint": tones[(k + k // columns) % 4], "x": w * (k % columns + 0.5), "y": h * (k // columns + 0.5), "at": t + k * 0.05, "for": max(0.2, life - k * 0.05), "in": {"name": "pop", "for": 0.2}, "out": "none"})
    return {"layers": [{"rect": [WIDTH, HEIGHT], "fill": "black", "at": t, "for": life, "out": "none"}, *layers], "sounds": [["ticks", t, 0.8]]}


def note(c: Scene, text: str, at=0, **more) -> Made:
    """A remark written next to the speaker, with an arrow to them."""
    t = c.time(at)
    life = c.rest(t, more.get("for"))
    side = -1 if c.face[0] > 540 or c.seed % 2 else 1
    size = min(_big(text, 380, 220, 76, c.look, "hand"), 76)
    deep = size * 0.6 * _rows(text)  # half the height of the words
    x, y = 540 + side * 300, max(170 + deep, c.top - 10 - deep) if c.full else c.zone[1] + 90
    tx, ty = c.face[0] + side * c.face[2] * 0.40, c.face[1] - c.face[2] * 0.22
    bend = (x * 0.35 + tx * 0.65 + side * 90, (y + ty) / 2 + 20)
    arrow = f"M{x + side * 40:.0f} {y + deep + 22:.0f} Q{bend[0]:.0f} {bend[1]:.0f} {tx:.0f} {ty:.0f}"
    a = math.atan2(ty - bend[1], tx - bend[0])
    tip = " ".join(f"M{tx:.0f} {ty:.0f} L{tx - 46 * math.cos(a + d):.0f} {ty - 46 * math.sin(a + d):.0f}" for d in (0.5, -0.5))
    light = {"shadow": {"y": 3, "blur": 8, "alpha": 0.7}} if c.full else {}
    layers = [{"text": text, "font": "hand", "bold": 0.05, "size": size, "x": x, "y": y, "rotate": side * 4, "fill": "lit" if c.full else "ink", "strong": {"fill": "spark"}, "at": t, "for": life, "in": {"name": "type", "by": "char", "gap": 0.05}, **light}]
    for k, d in enumerate((arrow, tip)):
        layers.append({"path": d, "x": 0, "y": 0, "stroke": "spark" if c.full else "accent", "width": 9, "at": t + 0.3 + 0.25 * k, "for": max(0.2, life - 0.3 - 0.25 * k), "in": {"name": "draw", "for": 0.28}, **light})
    return {"layers": layers, "sounds": [["pen", t, 0.8]]}


def burst(c: Scene, at=0, kind: str = "", y: float | None = None, **_) -> Made:
    """Confetti, sparks or shards at one moment."""
    t = c.time(at)
    kind = kind or {"pixel": "blocks", "neon": "sparks", "hud": "sparks", "comic": "shards"}.get(c.look["direction"], "confetti")
    y0 = y if y is not None else c.face[1] + c.face[2] * 0.3
    fly = {"x": "540 + (rand(i)-0.5)*2*(260 + 900*rand(i+5))*out(t/0.9)", "y": f"{y0} - (300 + 900*rand(i+2))*out(t/0.7)*0.9 + 900*t*t", "rotate": "t*(rand(i+7)-0.5)*1400", "opacity": [[0, 1], [1.1, 1], [1.5, 0]], "at": t, "for": 1.5, "out": "none", "z": "back" if c.shown else "front"}
    shapes = {"confetti": {"rect": [30, 16]}, "blocks": {"rect": [26, 26]}, "shards": {"poly": 26, "sides": 3}, "sparks": {"star": 24, "points": 4, "inner": 5}}
    if kind not in shapes:
        raise Problem(f"`burst` has the kinds {', '.join(shapes)}, not {kind}")
    shape = shapes[kind]
    layers = [{**shape, **fly, "repeat": 26, "fill": tone, "x": fly["x"].replace("rand(i)", f"rand(i+{k * 40})"), "y": fly["y"].replace("rand(i+2)", f"rand(i+{k * 40 + 2})")} for k, tone in enumerate(("accent", "accent2", "accent3"))]
    return {"layers": layers, "sounds": [["party", t, 0.9]]}


# ---------------------------------------------------------------- the camera


def punch(c: Scene, at=0, to: float = 1.22, **more) -> Made:
    """A quick step closer on one word."""
    t = c.time(at)
    return {"moves": [{"move": "punch", "at": t, "to": to, "for": c.rest(t, more.get("for"))}], "sounds": [["thump", t, 0.6]]}


def push(c: Scene, at=0, to: float = 1.14, **more) -> Made:
    """A slow move towards the speaker that builds tension."""
    t = c.time(at)
    return {"moves": [{"move": "push", "at": t, "from": 1.0, "to": to, "for": c.rest(t, more.get("for"))}], "sounds": [["riser", max(0, t), 0.45]] if c.length - t > 1.6 else []}


def shake(c: Scene, at=0, much: float = 22, **more) -> Made:
    """The ground shakes for a third of a second."""
    t = c.time(at)
    return {"moves": [{"move": "shake", "at": t, "for": more.get("for", 0.38), "much": much}], "sounds": [["boom", t, 0.9]]}


def sway(c: Scene, at=0, much: float = 1.0, **_) -> Made:
    """A camera held by hand."""
    return {"moves": [{"move": "sway", "at": c.time(at), "much": much}]}


# ---------------------------------------------------------------- keeping people, and letting them go well


def rehook(c: Scene, text: str, at=0, style: int | None = None, **more) -> Made:
    """A second opening in the middle: a question, a promise or a turn that restarts the attention."""
    t, kind, calm = c.time(at), (style if style is not None else c.seed) % 5, c.look["direction"] in ("cinema", "editorial")
    if calm and style is None:
        kind = [1, 4, 2][c.seed % 3]
    if not (c.full or c.cut) and kind in (0, 1):  # these two need the whole picture
        kind = 2 + c.seed % 3 if c.shown else 2
    if c.narrow and kind in (3, 4):
        kind = 2
    life = c.rest(t, more.get("for", 1.5 if c.full or kind == 2 else None))  # beside the speaker it stays, so the space is never empty
    size = _big(text, 900, 240 * _rows(text), 210, c.look)
    if kind == 3:  # the strip has to fit below the chin, or beside the captions
        top = min(c.chin + 40, 1300)
        room, row = 1670 - top if c.full else c.zone[3] * 0.62, " ".join(text.split("\n"))
        size, text = max((min(_big(q, 860, 240 * _rows(q), 210, c.look), room / (1.6 * _rows(q))), q) for q in (text, row))  # in one row or in two, whichever is larger
        tall = 1.6 * _rows(text)
        level = max(c.caption_y - 60, top + 50 + size * tall / 2) if c.full else c.zone[1] + c.zone[3] * (0.56 if c.zone[1] > c.caption_y else 0.45)
    if kind == 0:  # everything stops
        base = freeze(c, at=t, **{"for": life})
        base["layers"].append({"text": text, "x": 540, "y": c.caption_y - 40, "size": size * 0.9, "at": t + 0.1, "for": max(0.2, life - 0.1), "in": "slam", **lettering(c, size, True)})
        base["sounds"], base["hush"] = [["stop", t, 1.0]], [[t, t + life]]
        return base
    if kind == 1:  # the world turns to one colour
        return {"moves": [{"move": "focus", "at": t, "for": life, "kind": "color", "fill": "accent2" if c.seed % 2 else "accent"}, {"move": "punch", "at": t, "to": 1.16, "for": life}],
                "layers": [{"text": text, "x": 540, "y": c.open_top[0], "size": min(size, c.open_top[1] * 0.92 / (_rows(text) * 1.16)) if c.full else size, "z": "front", "at": t, "for": life, "in": {"name": "slam"}, **lettering(c, size)}], "sounds": [["drop", t, 1.0]]}  # fmt: skip
    if kind == 2:  # a card covers the screen for a moment
        life, colors = min(life, 1.5, max(0.8, c.length * 0.5)), c.look.colors
        loud = c.look.raw["caption"].get("strong", "spark")
        loud = loud if contrast(colors[loud], (0, 0, 0)) > 7 else "spark"  # what an emphasised caption is painted with
        differs = lambda n: contrast(colors[n], colors[loud]) >= 1.7 and colors[n] != colors["ground"]  # noqa: E731
        fill = "ground" if calm else next((n for n in ("accent", "accent2", "accent3") if differs(n)), "accent")
        ink = max((c.look.on(fill), "white", "black"), key=lambda n: (contrast(colors[n], colors[fill]) >= 4.5, n == c.look.on(fill), contrast(colors[n], colors[fill])))
        low = c.caption_y < 1200  # the captions stay readable, above or below the words
        room = (c.caption_y + 130, 1680) if low else (240, c.caption_y - 120)
        words_ = {"text": text, "size": _big(text, 940, room[1] - room[0], 400, c.look), "fill": ink, "strong": {"fill": ink}, "x": 540, "y": sum(room) / 2, "at": t + 0.1, "for": max(0.2, life - 0.22), "in": {"name": "pop", "by": "char", "gap": 0.03}}
        stays = []
        if c.beside and not c.headed and c.length - t - life > 0.6:  # behind the card, the words become the heading of the scene
            stays = [{**heading_beside(c, text), "at": t + life - 0.25, "in": "none"}]
        elif not (c.full or c.cut) and (c.alone or c.leaves) and c.length - t - life > 0.6:  # or they wait in the free half
            left = _column(c, text) if c.narrow else {"text": text, "x": 540, "y": c.zone[1] + c.zone[3] * 0.5, "size": _big(text, c.zone[2], c.zone[3] * 0.8, 230, c.look)}
            stays = [{**left, "at": t + life - 0.25, "in": "none", **lettering(c, left["size"])}]
        return {"layers": [*stays, {"rect": [WIDTH, HEIGHT], "fill": fill, "x": 540, "y": [[0, HEIGHT * 1.5], [0.2, HEIGHT / 2, "expo"], [life - 0.2, HEIGHT / 2], [life, -HEIGHT / 2, "in"]], "at": t, "for": life, "out": "none", "z": "over"}, words_ | {"z": "over"}], "sounds": [["whoosh", t, 1.0], ["pop", t + 0.12, 0.7], ["whoosh", t + life - 0.2, 0.7]]}
    if kind == 3:  # a strip tears through the picture
        strip = {"group": [{"rect": [1500, size * 1.6 * _rows(text)], "fill": "accent"}, {"rect": [1500, 16], "y": size * 0.8 * _rows(text) + 14, "fill": "accent2"}, {"rect": [1500, 16], "y": -size * 0.8 * _rows(text) - 14, "fill": "accent2"}, {"text": text, "size": size, "fill": "onaccent", "strong": {"fill": "onaccent"}, "in": "none", "x": [[0, 60], [life, -60, "linear"]]}], "x": 540, "y": level, "rotate": (-1) ** c.seed * (5 if c.full else 2.5), "at": t, "for": life, "in": {"name": "stretch", "for": 0.22}, "out": {"name": "stretch", "for": 0.16}}
        return {"layers": [strip], "moves": [{"move": "shake", "at": t + 0.05, "for": 0.25, "much": 14}], "sounds": [["rip", t, 1.0]], "hush": [[t, t + life]] if c.full else []}
    size = min(size, (c.open_top[1] if c.full else c.zone[3]) * 0.92 / (_rows(text) * 1.16))
    y = c.open_top[0] if c.full else c.zone[1] + c.zone[3] * 0.45
    layers = [*scrim(c, 640, t), {"text": text, "x": c.cx, "y": y, "size": size, "at": t, "for": life, "in": {"name": "drop", "by": "char", "gap": 0.04}, "loop": "wiggle", **lettering(c, size)}]
    half = max(paint.width(r, c.look.type("title", size)) for r in text.replace("*", "").split("\n")) / 2
    if half < 285:  # a symbol beside the words, if they leave room for one
        side = -1 if c.seed % 2 else 1
        layers.append({"icon": more.get("icon", "question"), "size": 180, "x": 540 + side * (half + 120), "y": y - size * 0.4, "fill": "accent", "stroke": "white", "width": 14, "rotate": 14 * side, "at": t + 0.15, "for": max(0.2, life - 0.15), "in": "spin", "loop": "swing"})
    return {"layers": layers, "sounds": [["bubble", t, 0.9], ["ding", t + 0.2, 0.6]]}


# What the ending can ask for, and its symbol. The words are in languages.py.
_ASKS = {"comment": "chat-circle-dots", "save": "bookmark-simple", "follow": "user-plus", "share": "paper-plane-tilt", "link": "link-simple", "remember": "lightbulb"}


def closing(c: Scene, text: str = "", ask: str = "", goal: str = "", at=0, style: int | None = None, **_) -> Made:
    """The end: the thought to remember, one thing to do, and a reason to feel finished."""
    t, goal = c.time(at), goal or c.goal
    if goal not in _ASKS:
        raise Problem(f"`goal` is one of: {', '.join(_ASKS)}")
    symbol = _ASKS[goal]
    ask, kind = ask or c.tongue.asks[goal], (style if style is not None else c.seed) % 3
    layers, sounds, moves = [], [], [{"move": "push", "at": 0, "from": 1.0, "to": 1.08}]
    x0, y0, w, h = c.zone
    if c.full:
        y0, h = c.open_top[0] - c.open_top[1] / 2, max(c.open_top[1], 240)
    then = t
    # A long closing thought stays in timed captions. On audio alone
    # give it a visual ending without quoting just part of a warning.
    if not text and not ask and not c.shown and c.alone:
        layers.append({"icon": symbol, "size": 320, "x": x0 + w / 2, "y": y0 + h / 2,
                       "fill": "ink", "at": t, "in": "rise", "loop": "float", "out": "none"})
    if text and c.narrow:
        words_ = _column(c, text)
        layers.append({**words_, "at": t, "in": {"name": "unmask", "by": "char", "gap": 0.05}, **lettering(c, words_["size"])})
        then = min(t + 0.8, c.length - 0.6)
    elif text:
        above = c.full or c.cut  # the speaker stands below, so the words have the whole space above
        size = _big(text, 940, h * 0.94 if above else h * 0.5, 190, c.look)
        layers += scrim(c, 640, t)
        layers.append({"text": text, "x": 540, "y": y0 + (h / 2 if above else h * 0.27), "size": size, "at": t, "in": {"name": ["unmask", "slam", c.look.enter(1)][kind], "by": "line", "gap": 0.14}, **lettering(c, size)})
        sounds.append(["boom" if kind == 1 else "shine", t, 0.8])
        then = min(t + 0.8, c.length - 0.6)
    if ask:
        then = max(0.0, then)
        size = min(_big(ask, 520, 100, 74, c.look), 74)
        wide = paint.width(ask, c.look.type("title", size)) + 230
        y = c.caption_y + 172 if c.full or c.shown else y0 + h * 0.74
        button = {"group": [{"panel": [wide, 148], "fill": "accent", "radius": 74 if c.look.skin in ("soft", "glass", "sticker", "neon", "retro") else c.look.radius, "in": "none"}, {"icon": symbol, "size": 92, "x": -wide / 2 + 84, "fill": "onaccent", "in": "none", "loop": "swing"}, {"text": ask, "size": size, "x": 58, "fill": "onaccent", "in": "none"}], "x": 540, "y": y, "at": then, "in": "pop", "scale": [[0, 1], [0.62, 1], [0.70, 0.90, "out"], [0.86, 1.04, "back"], [1.0, 1]]}
        layers.append(button)
        layers.append({"circle": 60, "x": 540, "y": y, "fill": "none", "stroke": "accent", "width": 9, "scale": [[0, 1], [0.6, 6, "out"]], "opacity": [[0, 0.8], [0.6, 0]], "at": then + 0.70, "for": 0.6, "out": "none", "z": "back"})
        layers.append({"icon": "cursor-click" if goal != "comment" else "pencil-simple", "size": 116, "x": [[0, 900], [0.5, 540 + wide * 0.47, "out"]], "y": [[0, y + 330], [0.5, y + 88, "out"]], "fill": "white", "stroke": "black", "width": 9, "at": then + 0.12, "in": "fade"})
        sounds += [["pop", then, 0.8], ["click", then + 0.68, 1.0], ["success", then + 0.78, 0.8]]
    return {"layers": layers, "sounds": sounds, "moves": moves}


def recap(c: Scene, items: list, at=0, **_) -> Made:
    """Everything that was said, as small plates, one after the other."""
    x0, y0, w, h = c.zone if not c.full else (70, c.open_top[0] - c.open_top[1] / 2, 940, max(c.open_top[1], 260))
    points = _spots(c, items, c.time(at), c.length * 0.6)
    layers, sounds, x, y = [], [], x0, y0 + 60
    size, rows = (62 if h < 300 or c.full else 88), []
    row: list = []
    for item in points:
        wide = paint.width(item["text"], c.look.type("title", size)) + 78
        if x + wide > x0 + w and row:
            rows.append((row, x))
            row, x, y = [], x0, y + size * 2.1
        row.append((item, x + wide / 2, y))
        x += wide + 26
    rows.append((row, x))
    k = 0
    for row, right in rows:
        shift = (x0 + w - right + 26) / 2
        for item, cx, cy in row:
            fill = ["accent", "card", "accent2"][k % 3]
            layers.append({"text": item["text"], "x": cx + shift, "y": cy, "size": size, "fill": c.look.on(fill), "strong": {"fill": c.look.on(fill)}, "box": {"fill": fill, "panel": True, "pad": [36, 20]}, "rotate": (-1) ** k * 2, "at": item["t"], "in": "stamp"})
            sounds.append(["tick", item["t"], 0.8])
            k += 1
    return {"layers": layers, "sounds": sounds}


def wave(c: Scene, kind: str = "", at=0, **_) -> Made:
    """The voice made visible. The natural companion of a sound recording."""
    x0, y0, w, h = c.zone
    kind, y = kind or ["bars", "ring", "wave"][c.seed % 3], y0 + h / 2
    if not c.alone:  # it leaves the middle to the others and runs below the captions
        kind, h, y = "bars" if kind == "ring" else kind, 190, min(c.caption_y + 270, 1690) if c.caption_y > 1200 else 1730
    size = [w, min(h, 340)] if kind != "ring" else [min(w, h), min(w, h)]
    return {"layers": [{"voice": kind, "size": size, "x": 540, "y": y, "fill": _accent(c.look) if not c.full else "spark", "width": 12, "at": c.time(at), "in": "fade", "z": "back"}]}


EFFECTS: dict[str, Callable[..., Made]] = {
    "title": title, "behind": behind, "slam": slam, "swap": swap, "pile": pile, "echo": echo, "typed": typed, "chat": chat, "stamp": stamp, "ribbon": ribbon, "ticker": ticker, "words": words, "quote": quote,
    "list": list_, "count": count, "versus": versus, "steps": steps, "bars": bars, "tag": tag, "icons": icons, "photo": photo,
    "trail": trail, "outline": outline, "focus": focus, "rays": rays, "freeze": freeze, "clones": clones, "note": note, "burst": burst,
    "punch": punch, "push": push, "shake": shake, "sway": sway,
    "rehook": rehook, "closing": closing, "recap": recap, "wave": wave,
}  # fmt: skip
CAMERA = {"punch", "push", "shake", "sway"}  # movement only: quiet effects that need no text


def habit(name: str, seconds: float, rehook: float = 13.0) -> int:
    """How often an effect may come back in a video before it stops being a surprise."""
    if name == "rehook":
        return round(seconds / rehook) + 1
    return max(2, round((6 if name in CAMERA else 3 if name in ("tag", "focus") else 2) * max(1.0, seconds / 60)))


PERSON = {"trail", "outline", "focus", "rays", "freeze", "clones", "note", "behind"}  # need a speaker in the picture
ROOMY = {"list", "versus", "steps", "bars", "photo", "quote", "chat", "pile", "words", "wave", "recap"}  # look best beside the speaker, not on them
