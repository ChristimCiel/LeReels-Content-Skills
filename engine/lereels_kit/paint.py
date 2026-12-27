# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""The brushes: fonts, text layout, icons, SVG paths, easing. Everything above this module only talks about design."""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

import numpy as np
import skia

from . import Problem

WIDTH, HEIGHT = 1080, 1920
ASSETS = Path(__file__).parents[1] / "assets"

# Fonts for Chinese. The first one can write every character, so it also stands in for whatever another font lacks.
FONTS = {
    "sans": ["sans-900-1", "sans-900-2", "sans-900-3"],
    "note": ["sans-500"],
    "serif": ["serif-900"],
    "round": ["round-900"],
    "marker": ["marker"],
    "hand": ["hand"],
    "pixel": ["pixel"],
}
# Fonts for figures and Latin words, and how tall their capitals should stand next to a Chinese character.
LATIN = {
    "Anton": 0.86,
    "ArchivoBlack": 0.76,
    "Bangers": 0.86,
    "BebasNeue": 0.86,
    "Placard": 0.76,
    "Bungee": 0.76,
    "CaveatBrush": 0.80,
    "DMSerifDisplay": 0.80,
    "Fredoka": 0.78,
    "JetBrainsMono": 0.76,
    "Candy": 0.80,
    "Cockpit": 0.74,
    "PatrickHand": 0.80,
    "Salon": 0.78,
    "Arcade": 0.72,
    "Diner": 0.78,
    "SpaceGrotesk": 0.78,
    "Syne": 0.76,
    "Unbounded": 0.70,
}
_MIDDLE = 0.375  # the optical middle of a Chinese character, in ems above the baseline


@lru_cache(maxsize=1)
def _shelf():
    """Reads font files directly, so that the fonts installed on a computer never play a part."""
    return skia.FontMgr.New_Custom_Empty().makeFromFile if hasattr(skia.FontMgr, "New_Custom_Empty") else skia.Typeface.MakeFromFile


@lru_cache(maxsize=64)
def typeface(name: str) -> skia.Typeface:
    face = _shelf()(str(ASSETS / "fonts" / f"{name}.ttf"))
    if face is None:
        raise Problem(f"The font {name} is missing from the plugin. Install it again.")
    return face


@lru_cache(maxsize=32)
def _latin_fit(name: str) -> tuple[float, float]:
    """Scale and shift that make a Latin font sit well next to Chinese."""
    box = skia.Rect()
    skia.Font(typeface(f"latin-{name}"), 1000).measureText("H", skia.TextEncoding.kUTF8, box)
    tall = -box.top() / 1000
    scale = LATIN[name] / tall
    return scale, _MIDDLE - scale * tall / 2


@lru_cache(maxsize=16384)
def _home(char: str, font: str, latin: str | None) -> tuple[str, float, float]:
    """Which file draws a character, with its scale and shift."""
    if latin and ord(char) < 0x2E80 and typeface(f"latin-{latin}").unicharToGlyph(ord(char)):
        return f"latin-{latin}", *_latin_fit(latin)
    for name in [*FONTS[font], *FONTS["sans"]]:
        if typeface(name).unicharToGlyph(ord(char)):
            return name, 1.0, 0.0
    return FONTS["sans"][0], 1.0, 0.0


@dataclass(frozen=True)
class Type:
    """How a piece of text is set."""

    font: str = "sans"
    latin: str | None = None
    size: float = 100.0
    bold: float = 0.0  # extra weight, in ems
    track: float = 0.0  # extra space between characters, in ems
    lean: float = 0.0  # slant

    def at(self, size: float) -> Type:
        return replace(self, size=size)


@dataclass
class Glyph:
    text: str
    font: skia.Font
    x: float
    wide: float
    shift: float  # up from the baseline


@lru_cache(maxsize=4096)
def _font(name: str, size: float, lean: float) -> skia.Font:
    font = skia.Font(typeface(name), size)
    font.setEdging(skia.Font.Edging.kAlias if name == "pixel" and size % 12 == 0 else skia.Font.Edging.kAntiAlias)
    font.setSubpixel(True)
    font.setHinting(skia.FontHinting.kNone)
    font.setSkewX(-lean)
    return font


@lru_cache(maxsize=4096)
def line(text: str, style: Type) -> tuple[tuple[Glyph, ...], float]:
    """One line of text as single characters with their places, and its width."""
    found, x = [], 0.0
    for char in text:
        if char == " ":
            x += style.size * 0.26
            continue
        name, scale, shift = _home(char, style.font, style.latin)
        font = _font(name, round(style.size * scale, 2), style.lean)
        wide = font.measureText(char)
        found.append(Glyph(char, font, x, wide, shift * style.size))
        x += wide + style.track * style.size
    return tuple(found), max(0.0, x - style.track * style.size)


def width(text: str, style: Type) -> float:
    return line(text, style)[1]


def fit(text: str, style: Type, room: float, smallest: float = 28) -> Type:
    """The largest size, up to the wanted one, at which every line of the text fits."""
    widest = max((width(row, style) for row in text.split("\n")), default=0.0)
    if widest <= room or widest <= 0:
        return style
    return style.at(max(smallest, math.floor(style.size * room / widest)))


def outline(text: str, style: Type) -> skia.Path:
    """The shape of a line of text, starting at 0,0 on its baseline."""
    whole = skia.Path()
    for g in line(text, style)[0]:
        shape = g.font.getPath(g.font.unicharToGlyph(ord(g.text)))
        if shape is not None:
            whole.addPath(shape, g.x, -g.shift)
    return whole


# ---------------------------------------------------------------- shapes

_COMMAND = re.compile(r"([MmLlHhVvCcSsQqTtAaZz])([^MmLlHhVvCcSsQqTtAaZz]*)")
_NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def _numbers(command: str, text: str) -> list[float]:
    if command not in "Aa":
        return [float(v) for v in _NUMBER.findall(text)]
    found, at = [], 0  # the two flags of an arc may be written without a gap
    while True:
        m = re.compile(r"[\s,]*").match(text, at)
        at = m.end()
        if at >= len(text):
            return found
        m = re.compile("[01]").match(text, at) if len(found) % 7 in (3, 4) else _NUMBER.match(text, at)
        if not m:
            raise Problem(f"This SVG path cannot be read near `{text[at : at + 20]}`")
        found.append(float(m[0]))
        at = m.end()


@lru_cache(maxsize=1024)
def svg(data: str) -> skia.Path:
    """SVG path data as a shape."""
    path, x, y, x0, y0, last, cx, cy = skia.Path(), 0.0, 0.0, 0.0, 0.0, "", 0.0, 0.0
    if data.strip()[:1] not in ("M", "m"):
        raise Problem(f"An SVG path starts with M: `{data[:30]}`")
    for command, body in _COMMAND.findall(data):
        n, rel, c = _numbers(command, body), command.islower(), command.upper()
        size = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}[c]
        if c == "Z":
            path.close()
            x, y, last = x0, y0, "Z"
            continue
        if not n or len(n) % size:
            raise Problem(f"This SVG path has the wrong count of numbers after {command}: `{body.strip()[:30]}`")
        for k in range(0, len(n), size):
            v = n[k : k + size]
            ox, oy = (x, y) if rel else (0.0, 0.0)
            if c == "M" and k == 0:
                x, y = v[0] + ox, v[1] + oy
                path.moveTo(x, y)
                x0, y0 = x, y
            elif c in "ML":
                x, y = v[0] + ox, v[1] + oy
                path.lineTo(x, y)
            elif c == "H":
                x = v[0] + ox
                path.lineTo(x, y)
            elif c == "V":
                y = v[0] + oy
                path.lineTo(x, y)
            elif c in "CS":
                if c == "S":
                    a = (2 * x - cx, 2 * y - cy) if last in "CS" and last else (x, y)
                    v = [a[0] - ox, a[1] - oy, *v]
                path.cubicTo(v[0] + ox, v[1] + oy, v[2] + ox, v[3] + oy, v[4] + ox, v[5] + oy)
                cx, cy, x, y = v[2] + ox, v[3] + oy, v[4] + ox, v[5] + oy
            elif c in "QT":
                if c == "T":
                    a = (2 * x - cx, 2 * y - cy) if last in "QT" and last else (x, y)
                    v = [a[0] - ox, a[1] - oy, *v]
                path.quadTo(v[0] + ox, v[1] + oy, v[2] + ox, v[3] + oy)
                cx, cy, x, y = v[0] + ox, v[1] + oy, v[2] + ox, v[3] + oy
            else:
                x, y = v[5] + ox, v[6] + oy
                big = skia.Path.ArcSize.kLarge_ArcSize if v[3] else skia.Path.ArcSize.kSmall_ArcSize
                way = skia.PathDirection.kCW if v[4] else skia.PathDirection.kCCW
                path.arcTo(v[0], v[1], v[2], big, way, x, y)
            last = c
    return path


@lru_cache(maxsize=1)
def _icons() -> dict[str, list[str]]:
    return json.loads((ASSETS / "icons.json").read_text("utf-8"))


def icon_names() -> list[str]:
    return list(_icons())


@lru_cache(maxsize=512)
def icon(name: str, solid: bool = True) -> skia.Path:
    """An icon as a shape of 256 x 256, centred on 0,0."""
    known = _icons()
    if name not in known:
        import difflib

        near = difflib.get_close_matches(name, known, 5, 0.5) or [n for n in known if name.split("-")[0] in n][:5]
        raise Problem(f"There is no icon `{name}`. Close ones: {', '.join(near) or 'try `lereels icons WORD`'}")
    path = skia.Path(svg(known[name][0 if solid else 1]))
    path.offset(-128, -128)
    return path


def star(points: int, outer: float, inner: float, turn: float = -90.0) -> skia.Path:
    path = skia.Path()
    for k in range(points * 2):
        r, a = (outer if k % 2 == 0 else inner), math.radians(turn + 180 * k / points)
        (path.lineTo if k else path.moveTo)(r * math.cos(a), r * math.sin(a))
    path.close()
    return path


def polygon(sides: int, r: float, turn: float = -90.0) -> skia.Path:
    path = skia.Path()
    for k in range(sides):
        a = math.radians(turn + 360 * k / sides)
        (path.lineTo if k else path.moveTo)(r * math.cos(a), r * math.sin(a))
    path.close()
    return path


def polyline(points: list, smooth: bool = False) -> skia.Path:
    path = skia.Path()
    path.moveTo(*points[0])
    if not smooth or len(points) < 3:
        for p in points[1:]:
            path.lineTo(*p)
        return path
    for a, b in zip(points[1:], points[2:]):
        path.quadTo(a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    path.lineTo(*points[-1])
    return path


def wobble(path: skia.Path, rough: float, seed: int) -> skia.Path:
    """A shape as an unsteady hand would draw it."""
    effect = skia.DiscretePathEffect.Make(max(18.0, rough * 9), rough, seed)
    soft = skia.PathEffect.MakeCompose(skia.CornerPathEffect.Make(rough * 6 + 8), effect)
    return dashed(path, soft)


def dashed(path: skia.Path, effect: skia.PathEffect) -> skia.Path:
    out = skia.Path()
    skia.Paint(PathEffect=effect).getFillPath(path, out)
    return out if not out.isEmpty() else path


# ---------------------------------------------------------------- movement over time


def clamp(v: float, a: float = 0.0, b: float = 1.0) -> float:
    return a if v < a else b if v > b else v


def _bounce(u: float) -> float:
    n, d = 7.5625, 2.75
    if u < 1 / d:
        return n * u * u
    if u < 2 / d:
        u -= 1.5 / d
        return n * u * u + 0.75
    if u < 2.5 / d:
        u -= 2.25 / d
        return n * u * u + 0.9375
    u -= 2.625 / d
    return n * u * u + 0.984375


EASE = {
    "linear": lambda u: u,
    "in": lambda u: u**3,
    "out": lambda u: 1 - (1 - u) ** 3,
    "inout": lambda u: u * u * (3 - 2 * u),
    "expo": lambda u: 1.0 if u >= 1 else 1 - 2 ** (-10 * u),
    "back": lambda u: 1 + 2.7 * (u - 1) ** 3 + 1.7 * (u - 1) ** 2,
    "spring": lambda u: 1.0 if u >= 1 else 1 - math.exp(-6.2 * u) * math.cos(11.5 * u),
    "bounce": _bounce,
    "snap": lambda u: 1 - (1 - u) ** 6,
    "hold": lambda u: 0.0 if u < 1 else 1.0,
    "steps": lambda u: math.floor(u * 5) / 5 if u < 1 else 1.0,
}


def ease(name: str, u: float) -> float:
    return EASE[name](clamp(u))


def noise(x: float, seed: float = 0.0) -> float:
    """Smooth, repeatable randomness between -1 and 1."""
    k, f = math.floor(x), x - math.floor(x)
    a, b = rand(k * 1.7 + seed * 13.1), rand((k + 1) * 1.7 + seed * 13.1)
    f = f * f * (3 - 2 * f)
    return 2 * (a + (b - a) * f) - 1


def rand(x: float) -> float:
    """A fixed random number between 0 and 1 for every x."""
    v = math.sin(x * 127.1 + 311.7) * 43758.5453
    return v - math.floor(v)


# ---------------------------------------------------------------- canvases


class Sheet:
    """A picture (RGBA, premultiplied) and the canvas that paints on it. Both share the same memory."""

    def __init__(self, wide: int, tall: int, scale: float = 1.0):
        self.pixels = np.zeros((tall, wide, 4), np.uint8)
        self._surface = skia.Surface(self.pixels, colorType=skia.kRGBA_8888_ColorType)
        self.canvas = self._surface.getCanvas()
        if scale != 1.0:
            self.canvas.scale(scale, scale)


def image(pixels: np.ndarray) -> skia.Image:
    """Borrow contiguous RGBA pixels for an immediate draw. Keep the array alive until the draw finishes."""
    # A temporary contiguous buffer would die on return, so let Skia own that case.
    return skia.Image.fromarray(np.ascontiguousarray(pixels), colorType=skia.kRGBA_8888_ColorType, copy=not pixels.flags.c_contiguous)
