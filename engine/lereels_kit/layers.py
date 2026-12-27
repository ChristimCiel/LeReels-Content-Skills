# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""The language every effect is written in: layers with positions, colours and times that may change.

A layer is a plain JSON object. The built-in effects are written in it too, so an AI can print one, bend it, or start
from nothing. The full description for people and AIs is in skills/effects/references/layers.md.
"""

from __future__ import annotations

import ast
import json
import math
import re
import stat
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
import skia

from . import Problem, paint
from .color import RGB, from_hex, mix
from .paint import HEIGHT, WIDTH, Type, clamp, ease

# ---------------------------------------------------------------- numbers that may move

_FUNCTIONS: dict[str, Callable] = {
    **{n: getattr(math, n) for n in ("sin", "cos", "tan", "sqrt", "floor", "ceil", "exp", "hypot", "atan2")},
    "abs": abs,
    "min": min,
    "max": max,
    "round": round,
    "clamp": clamp,
    "lerp": lambda a, b, u: a + (b - a) * u,
    "step": lambda edge, v: 1.0 if v >= edge else 0.0,
    "smooth": lambda a, b, v: ease("inout", (v - a) / (b - a) if b != a else 1.0),
    "rand": paint.rand,
    "noise": paint.noise,
    "wave": lambda v: math.sin(2 * math.pi * v),
    "pingpong": lambda v: 1 - abs(v % 2 - 1),
    **{n: (lambda f: lambda u: f(clamp(u)))(paint.EASE[n]) for n in ("out", "inout", "expo", "back", "spring", "bounce", "snap")},
}
_SAFE = {"__builtins__": {}, **_FUNCTIONS}
_NAMES = {"t", "T", "p", "i", "n", "a", "W", "H", "pi", "face_x", "face_y", "face_h", "seed", "length"}
_ALLOWED = (
    ast.Expression, ast.BinOp, ast.UnaryOp, ast.Compare, ast.BoolOp, ast.IfExp, ast.Call, ast.Name, ast.Load, ast.Constant,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow, ast.USub, ast.UAdd, ast.Not, ast.And, ast.Or,
    ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq, ast.NotEq,
)  # fmt: skip


@lru_cache(maxsize=4096)
def _formula(text: str):
    """A formula such as "540 + 40*sin(t*6)". Only arithmetic and the functions above are possible, never real code."""
    try:
        tree = ast.parse(text.strip(), mode="eval")
    except SyntaxError as e:
        raise Problem(f"The formula `{text}` cannot be read: {e.msg}") from None
    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED):
            raise Problem(f"The formula `{text}` uses something that is not allowed")
        if isinstance(node, ast.Name) and node.id not in _NAMES and node.id not in _FUNCTIONS:
            raise Problem(f"The formula `{text}` uses an unknown name: {node.id}")
        if isinstance(node, ast.Constant) and not isinstance(node.value, (int, float)):
            raise Problem(f"The formula `{text}` may only contain numbers")
        if isinstance(node, ast.Call) and not (isinstance(node.func, ast.Name) and node.func.id in _FUNCTIONS):
            raise Problem(f"The formula `{text}` calls an unknown function")
    return compile(tree, "<formula>", "eval")


def moving(spec, name: str = "value", clock: Callable[[str], float] | None = None):
    """A number, a formula, or keyframes [[time, value, easing], ...] as a float or a function of the moment.
    The time of a keyframe is in seconds, or words that are spoken at that moment."""
    if isinstance(spec, bool) or spec is None:
        raise Problem(f"`{name}` needs a number, a formula or keyframes")
    if isinstance(spec, (int, float)):
        return float(spec)
    if isinstance(spec, str):
        code = _formula(spec)

        def formula(env: dict) -> float:
            try:
                return float(eval(code, _SAFE, env))
            except (ZeroDivisionError, OverflowError, ValueError, TypeError) as e:
                raise Problem(f"The formula `{spec}` failed at t={env.get('t', 0):.2f}: {e}") from None

        return formula
    if isinstance(spec, list) and spec and all(isinstance(k, list) and len(k) in (2, 3) for k in spec):
        keys = [(_when(k[0], clock, name), moving(k[1], name), k[2] if len(k) == 3 else "inout") for k in spec]
        for k in range(1, len(keys)):  # in a very short scene two moments may meet
            keys[k] = (max(keys[k][0], keys[k - 1][0]), *keys[k][1:])
        for _, _, how in keys:
            if how not in paint.EASE:
                raise Problem(f"`{how}` is not an easing. Known: {', '.join(paint.EASE)}")

        def frames(env: dict) -> float:
            t = env["t"]
            if t <= keys[0][0]:
                return at(keys[0][1], env)
            for (t0, v0, _), (t1, v1, how) in zip(keys, keys[1:]):
                if t < t1:
                    a, b = at(v0, env), at(v1, env)
                    return a + (b - a) * ease(how, (t - t0) / max(t1 - t0, 1e-6))
            return at(keys[-1][1], env)

        return frames
    raise Problem(f"`{name}` needs a number, a formula or keyframes, not {str(spec)[:60]}")


def spoken(spec: str) -> tuple[str, float]:
    """`the beans+0.2` as the words and the seconds after them."""
    m = re.fullmatch(r"(.+?)\s*([+-]\s*\d*\.?\d+)", spec.strip())
    return (m[1].strip(), float(m[2].replace(" ", ""))) if m else (spec.strip(), 0.0)


def _when(spec, clock, name: str) -> float:
    if isinstance(spec, str):
        if clock is None:
            raise Problem(f"The keyframes of `{name}` need seconds here, not “{spec}”")
        return clock(spec)
    return float(spec)


def at(value, env: dict) -> float:
    return value if type(value) is float else value(env)


# ---------------------------------------------------------------- colours


@dataclass
class World:
    """What a layer may ask about the scene it is in."""

    look: object  # looks.Look
    length: float
    when: Callable[[str], float | None] = lambda phrase: None
    face: Callable[[float], tuple[float, float, float]] = lambda t: (540.0, 720.0, 420.0)
    voice: Callable[[float], float] = lambda t: 0.0
    person: Callable[[float], tuple[np.ndarray, float] | None] = lambda t: None  # cut-out pixels and their scale
    footage: Callable[[float], tuple[np.ndarray, float] | None] = lambda t: None
    folder: Path = Path(".")
    seed: int = 1
    cuts: bool = True  # the speaker can be cut out of the picture cleanly
    problems: list[str] = field(default_factory=list)


def _few(value, least: int) -> int:
    """A sensible number of corners, bars or points."""
    return min(max(int(value), least), 400)


def _solid(spec: str, look) -> tuple[RGB, float]:
    name, _, share = spec.partition("/")
    alpha = float(share) if share else 1.0
    name = name.strip()
    if name.startswith("#"):
        try:
            return from_hex(name), alpha
        except ValueError as e:
            raise Problem(str(e)) from None
    if name in ("none", "transparent"):
        return (0, 0, 0), 0.0
    known = look.colors
    if name not in known:
        raise Problem(f"`{name}` is not a colour here. Use #RRGGBB or one of: {', '.join(known)}")
    return known[name], alpha


def _c4(rgb: RGB, alpha: float) -> int:
    return skia.ColorSetARGB(int(clamp(alpha) * 255 + 0.5), *rgb)


class Ink:
    """A colour, a gradient, or a colour that changes over time."""

    def __init__(self, spec, look, clock: Callable[[str], float] | None = None):
        self.keys = self.sweep = None
        if isinstance(spec, list):
            self.keys = [(_when(k[0], clock, "colour"), *_solid(k[1], look)) for k in spec]
        elif isinstance(spec, dict):
            stops = [_solid(c, look) for c in spec.get("colors", [])]
            if len(stops) < 2:
                raise Problem('A gradient needs {"colors": ["accent", "accent2"], "angle": 90}')
            self.sweep = (stops, moving(spec.get("angle", 90), "angle"), spec.get("kind", "linear"), spec.get("at"))
        elif isinstance(spec, str):
            self.keys = [(0.0, *_solid(spec, look))]
        else:
            raise Problem(f"This is not a colour: {spec}")

    @property
    def first(self) -> RGB:
        return self.keys[0][1] if self.keys else self.sweep[0][0][0]

    def color(self, env: dict, share: float = 1.0) -> int:
        if not self.keys:
            return _c4(self.sweep[0][0][0], self.sweep[0][0][1] * share)
        t = env["t"]
        for (t0, c0, a0), (t1, c1, a1) in zip(self.keys, self.keys[1:]):
            if t0 <= t < t1:
                u = (t - t0) / (t1 - t0)
                return _c4(mix(c0, c1, u), (a0 + (a1 - a0) * u) * share)
        _, c, a = self.keys[-1] if t >= self.keys[-1][0] else self.keys[0]
        return _c4(c, a * share)

    def paint(self, env: dict, box: tuple[float, float, float, float], share: float = 1.0) -> skia.Paint:
        brush = skia.Paint(AntiAlias=True)
        if not self.sweep:
            brush.setColor(self.color(env, share))
            return brush
        stops, angle, kind, places = self.sweep
        x0, y0, x1, y1 = box
        cx, cy, a = (x0 + x1) / 2, (y0 + y1) / 2, math.radians(at(angle, env))
        colors = [_c4(c, k * share) for c, k in stops]
        if kind == "radial":
            brush.setShader(skia.GradientShader.MakeRadial((cx, cy), max(1.0, max(x1 - x0, y1 - y0) / 2), colors, places))
        elif kind == "sweep":
            turn = skia.Matrix()
            turn.setRotate(math.degrees(a), cx, cy)
            brush.setShader(skia.GradientShader.MakeSweep(cx, cy, colors, places, 0, turn))
        else:
            dx, dy = math.cos(a) * (x1 - x0) / 2, math.sin(a) * (y1 - y0) / 2
            brush.setShader(skia.GradientShader.MakeLinear([(cx - dx, cy - dy), (cx + dx, cy + dy)], colors, places))
        return brush


# ---------------------------------------------------------------- arriving, leaving, idling


@dataclass
class Pose:
    """How far something is from its resting place."""

    x: float = 0.0
    y: float = 0.0
    sx: float = 1.0
    sy: float = 1.0
    turn: float = 0.0
    show: float = 1.0
    blur: float = 0.0
    tilt: float = 0.0  # around the horizontal axis
    reveal: tuple[str, float] | None = None  # wipe or rise behind an edge


def _pose(name: str, u: float, how: str | None, tall: float, k: float) -> Pose:
    """The pose of an entrance at progress u. k is a fixed random number for this character or copy."""
    e = lambda default: ease(how or default, u)  # noqa: E731
    quick = clamp(u * 3)
    if name == "fade":
        return Pose(show=e("out"))
    if name == "pop":
        s = 0.35 + 0.65 * e("back")
        return Pose(sx=s, sy=s, show=quick)
    if name == "slam":
        s = 1 + 1.5 * (1 - e("expo"))
        return Pose(sx=s, sy=s, show=quick, blur=(1 - clamp(u * 1.6)) * 10)
    if name == "rise":
        return Pose(y=(1 - e("expo")) * tall * 0.9, show=quick)
    if name == "drop":
        return Pose(y=-(1 - e("bounce")) * tall * 2.2, show=quick)
    if name in ("left", "right"):
        side = -1 if name == "left" else 1
        return Pose(x=side * (1 - e("expo")) * 420, show=quick)
    if name == "spin":
        s = 0.2 + 0.8 * e("back")
        return Pose(sx=s, sy=s, turn=(1 - e("out")) * -200, show=quick)
    if name == "swing":
        return Pose(turn=(1 - e("spring")) * -24, show=quick)
    if name == "flip":
        return Pose(tilt=(1 - e("back")) * 88, show=quick)
    if name == "blur":
        return Pose(blur=(1 - e("out")) * 26, show=e("out"), sx=1.08 - 0.08 * e("out"), sy=1.08 - 0.08 * e("out"))
    if name == "stretch":
        return Pose(sy=max(0.02, e("back")), show=quick)
    if name == "widen":
        return Pose(sx=max(0.02, e("back")), show=quick)
    if name == "stamp":
        s = 1 + 0.9 * (1 - e("snap"))
        return Pose(sx=s, sy=s, turn=(1 - e("snap")) * 9, show=clamp(u * 5))
    if name == "scatter":
        far, a = (1 - e("expo")) * 700, k * 2 * math.pi
        return Pose(x=far * math.cos(a), y=far * math.sin(a), turn=(1 - e("expo")) * (k - 0.5) * 360, show=quick)
    if name == "wipe":
        return Pose(reveal=("wipe", e("inout")))
    if name == "unmask":
        return Pose(y=(1 - e("expo")) * tall * 1.15, reveal=("rise", 1.0))
    if name == "type":
        return Pose(show=1.0 if u > 0 else 0.0)
    if name == "glitch":
        if u >= 1:
            return Pose()
        j = math.floor(u * 6)
        return Pose(x=(paint.rand(j + k) - 0.5) * 90 * (1 - u), sx=1 + (paint.rand(j * 3 + k) - 0.5) * 0.5 * (1 - u), show=1.0 if (j + int(k * 9)) % 3 else 0.35)
    raise Problem(f"`{name}` is not a way to arrive. Known: {', '.join(WAYS)}")


WAYS = "fade pop slam rise drop left right spin swing flip blur stretch widen stamp scatter wipe unmask type glitch draw none".split()
_LENGTH = {"type": 0.01, "slam": 0.24, "stamp": 0.2, "pop": 0.32, "drop": 0.6, "swing": 0.8, "fade": 0.25, "blur": 0.45, "wipe": 0.45, "draw": 0.6, "glitch": 0.3, "scatter": 0.6, "spin": 0.5}
LOOPS = "float wiggle pulse spin swing shake voice blink drift".split()


def _idle(name: str, t: float, env: dict, k: float) -> Pose:
    if name == "float":
        return Pose(y=9 * math.sin(t * 2.4 + k * 6), turn=0.8 * math.sin(t * 1.7 + k * 9))
    if name == "wiggle":
        j = math.floor(t * 8)
        return Pose(turn=(paint.rand(j + k * 50) - 0.5) * 5, x=(paint.rand(j * 2 + k * 9) - 0.5) * 4, y=(paint.rand(j * 3 + k * 7) - 0.5) * 4)
    if name == "pulse":
        s = 1 + 0.045 * math.sin(t * 6.3)
        return Pose(sx=s, sy=s)
    if name == "spin":
        return Pose(turn=t * 60)
    if name == "swing":
        return Pose(turn=5 * math.sin(t * 3.1 + k * 6))
    if name == "shake":
        return Pose(x=5 * math.sin(t * 61 + k), y=4 * math.sin(t * 53 + k * 3))
    if name == "voice":
        s = 1 + 0.16 * env["a"]
        return Pose(sx=s, sy=s)
    if name == "blink":
        return Pose(show=1.0 if (t * 2) % 1 < 0.6 else 0.15)
    if name == "drift":
        return Pose(x=14 * paint.noise(t * 0.5, k * 9), y=14 * paint.noise(t * 0.5, k * 9 + 5))
    raise Problem(f"`{name}` is not a loop. Known: {', '.join(LOOPS)}")


# ---------------------------------------------------------------- text blocks


@dataclass
class _Char:
    glyph: paint.Glyph
    x: float
    y: float
    strong: bool
    word: int
    row: int
    tall: float


class Words:
    """A block of text, laid out once: rows, emphasised parts, and the place of every character around the block's middle."""

    def __init__(self, text: str, style: Type, align: str = "center", lead: float = 1.18, strong: Type | None = None, upright: bool = False):
        self.style, self.chars = style, []
        big = strong or style
        rows, inside = [], False
        for raw in text.split("\n"):
            parts = []
            for k, piece in enumerate(raw.split("*")):
                inside = not inside if k else inside
                if piece:
                    parts.append((piece, inside))
            rows.append(parts)
        if upright:
            self._columns(rows, style, lead)
            return
        y, placed, widest = 0.0, [], 0.0
        for r, parts in enumerate(rows):
            size = max([(big if s else style).size for _, s in parts] or [style.size])
            x, row = 0.0, []
            for piece, s in parts:
                kind = big if s else style
                glyphs, wide = paint.line(piece, kind)
                lead_in = (len(piece) - len(piece.lstrip(" "))) * 0
                for g in glyphs:
                    row.append(_Char(g, x + g.x + lead_in, 0.0, s, 0, r, kind.size))
                x += wide + kind.track * kind.size + (len(piece) - len(piece.rstrip(" "))) * 0
            x -= style.track * style.size
            y += size * (0.88 if r == 0 else lead)
            for c in row:
                c.y = y
            placed.append((row, x))
            widest = max(widest, x)
        self.wide, self.tall = widest, y + style.size * 0.12
        word = 0
        for row, wide in placed:
            move = {"left": 0.0, "right": widest - wide}.get(align, (widest - wide) / 2) - widest / 2
            before, end = None, 0.0
            for c in row:
                latin = ord(c.glyph.text) < 0x2E80
                if before is None or not latin or not before or c.x - end > c.tall * 0.12:
                    word += 1
                before, end = latin, c.x + c.glyph.wide
                c.x, c.y, c.word = c.x + move, c.y - self.tall / 2, word
                self.chars.append(c)
            word += 1
        self.rows = len(rows)

    def _columns(self, rows: list, style: Type, lead: float) -> None:
        """Chinese set upright, columns from right to left."""
        columns = [[(ch, s) for piece, s in parts for ch in piece if ch != " "] for parts in rows]
        step, gap = style.size * 1.06, style.size * lead
        self.tall, self.wide, self.rows = max(len(c) for c in columns) * step, gap * len(columns) - (gap - style.size), len(columns)
        k = 0
        for r, column in enumerate(columns):
            cx = self.wide / 2 - style.size / 2 - r * gap
            for j, (ch, s) in enumerate(column):
                glyphs, wide = paint.line(ch, style)
                k += 1
                for g in glyphs:
                    self.chars.append(_Char(g, cx - wide / 2, -self.tall / 2 + j * step + style.size * 0.88, s, k, r, style.size))

    @property
    def box(self) -> tuple[float, float, float, float]:
        return -self.wide / 2, -self.tall / 2, self.wide / 2, self.tall / 2


def _draw_char(canvas: skia.Canvas, c: _Char, brush: skia.Paint) -> None:
    canvas.drawString(c.glyph.text, c.x, c.y - c.glyph.shift, c.glyph.font, brush)


# ---------------------------------------------------------------- one layer

_SHAPES = {"icon", "path", "rect", "circle", "line", "poly", "star"}
_KINDS = "text icon path rect circle line poly star image panel person footage shader voice group".split()
_KNOWN = set(
    """text icon path rect circle line poly star image panel person footage shader voice group
    x y scale sx sy rotate skew tilt opacity blur fill stroke width dash trim glow shadow blend z at for until in out by gap
    loop repeat stagger clip anchor align size font latin track lead lean bold radius strong box note solid smooth inner points sides fit
    upright rough colors count detail tint focus hard name from form""".split()
)
_BLEND = {
    "add": skia.BlendMode.kPlus, "screen": skia.BlendMode.kScreen, "multiply": skia.BlendMode.kMultiply, "overlay": skia.BlendMode.kOverlay,
    "difference": skia.BlendMode.kDifference, "darken": skia.BlendMode.kDarken, "lighten": skia.BlendMode.kLighten, "color": skia.BlendMode.kColor,
    "softlight": skia.BlendMode.kSoftLight, "exclusion": skia.BlendMode.kExclusion, "erase": skia.BlendMode.kDstOut,
}  # fmt: skip


class Layer:
    """One thing on the screen, ready to be drawn at any moment of its scene."""

    def __init__(self, spec: dict, world: World, depth: int = 0):
        try:
            self._read(spec, world, depth)
        except (TypeError, ValueError, KeyError, IndexError, AttributeError, ArithmeticError) as e:
            raise Problem(f"The layer {json.dumps(spec, ensure_ascii=False)[:110]} cannot be read ({type(e).__name__}: {e}). See skills/effects/references/layers.md") from None

    def _read(self, spec: dict, world: World, depth: int) -> None:
        if not isinstance(spec, dict):
            raise Problem(f"A layer is an object such as {{\"text\": \"hello\"}}, not {str(spec)[:50]}")
        kinds = [k for k in _KINDS if k in spec]
        if len(kinds) != 1:
            raise Problem(f"A layer draws exactly one of {', '.join(_KINDS)}. This one has {kinds or 'none'}: {str(spec)[:90]}")
        unknown = [k for k in spec if k not in _KNOWN]
        if unknown:
            raise Problem(f"A layer does not know `{unknown[0]}`. Known: {', '.join(sorted(_KNOWN))}")
        self.kind, self.spec, self.world, self.owner, look = kinds[0], spec, world, 0, world.look
        self.start = self._moment(spec.get("at", 0.0), "at")
        end = self._moment(spec["until"], "until") if "until" in spec else self.start + float(spec["for"]) if "for" in spec else world.length
        self.end = min(max(end, self.start), world.length + 0.001) if depth == 0 else max(end, self.start)
        self.x, self.y = self._moving(spec.get("x", WIDTH / 2 if depth == 0 else 0), "x"), self._moving(spec.get("y", HEIGHT / 2 if depth == 0 else 0), "y")
        scale = spec.get("scale", 1)
        self.scale, self.sx, self.sy = self._moving(scale, "scale"), self._moving(spec.get("sx", 1), "sx"), self._moving(spec.get("sy", 1), "sy")
        self.turn, self.skew = self._moving(spec.get("rotate", 0), "rotate"), self._moving(spec.get("skew", 0), "skew")
        tilt = spec.get("tilt", [0, 0])
        both = isinstance(tilt, list) and len(tilt) == 2 and (not isinstance(tilt[0], list) or bool(tilt[0]) and isinstance(tilt[0][0], list))  # else: keyframes for the first of the two
        self.tilt = [self._moving(v, "tilt") for v in (tilt if both else [tilt, 0])]
        self.opacity, self.blur = self._moving(spec.get("opacity", 1), "opacity"), self._moving(spec.get("blur", 0), "blur")
        self.radius = float(spec.get("radius", 0))
        self.width = self._moving(spec.get("width", 8), "width")
        default_fill = {"text": "ink", "icon": "accent", "path": None, "rect": "accent", "circle": "accent", "poly": "accent", "star": "accent", "voice": "accent"}.get(self.kind)
        fill = spec.get("fill", None if "stroke" in spec and self.kind != "text" else default_fill)
        self.fill = Ink(fill, look, self._spoken) if fill not in (None, "none", False) else None
        stroke = spec.get("stroke", "accent" if self.kind in ("path", "line") and "fill" not in spec else None)
        self.stroke = Ink(stroke, look, self._spoken) if stroke not in (None, "none", False) else None
        self.trim = [self._moving(v, "trim") for v in spec["trim"]] if "trim" in spec else None
        self.dash = [float(v) for v in spec["dash"]] if "dash" in spec else None
        glow = spec.get("glow")
        self.glow = (Ink(glow[0] if isinstance(glow, list) else (spec.get("stroke") or fill or "accent"), look), min(max(float(glow[1] if isinstance(glow, list) else glow), 0.0), 150.0)) if glow else None
        self.shadow = look.shadow(spec["shadow"]) if spec.get("shadow") else None
        if spec.get("blend") and spec["blend"] not in _BLEND:
            raise Problem(f"`{spec['blend']}` is not a blend. Known: {', '.join(_BLEND)}")
        self.blend = _BLEND.get(spec.get("blend"))
        self.z = spec.get("z", "front")
        if self.z not in ("back", "front", "over", "top"):
            raise Problem("`z` is back (behind the speaker), front, over (above every other effect), or top (above the captions too)")
        self.count, self.stagger = int(spec.get("repeat", 1)), float(spec.get("stagger", 0.0))
        if not 1 <= self.count <= 400:
            raise Problem("`repeat` can make 1 to 400 copies")
        loops = spec.get("loop", [])
        self.loops = [loops] if isinstance(loops, str) else list(loops)
        for name in self.loops:
            _idle(name, 0.0, {"a": 0.0}, 0.0)
        self.arrive = self._way(spec.get("in", "look" if self.kind in ("text", "icon", "image", "panel") else "none"), look, True)
        leave = spec.get("out", "fade" if ("for" in spec or "until" in spec) and self.end < world.length - 0.05 else "none")
        self.leave = self._way(leave, look, False)
        self.clip = spec.get("clip")
        try:
            self._prepare(spec, look, depth)
        except (TypeError, ValueError, KeyError, IndexError) as e:
            what = f"{str(spec[self.kind])[:60]}"
            hint = " Its size has to be plain numbers. To let it grow, move or differ, use `scale`, `x`, `y`, for example \"scale\": \"0.6 + 0.8*rand(i)\"." if self.kind in _SHAPES | {"panel", "image", "footage", "voice"} else ""
            raise Problem(f"The layer `{self.kind}` cannot use {what} ({e}).{hint}") from None
        if spec.get("anchor"):
            self.anchor = self._anchor(spec["anchor"])
        else:
            self.anchor = (0.0, 0.0)

    # ---------------------------------------------------- reading the description

    def _spoken(self, phrase: str) -> float:
        """When a phrase is said, counted from the start of this layer."""
        return self._moment(phrase, "a keyframe") - self.start

    def _moving(self, spec, name: str):
        return moving(spec, name, self._spoken)

    def _moment(self, spec, name: str) -> float:
        if isinstance(spec, (int, float)) and not isinstance(spec, bool):
            return float(spec)
        if isinstance(spec, str):
            text, shift = spoken(spec)
            t = self.world.when(text)
            if t is None:
                raise Problem(f"`{name}`: “{text}” is not said in this scene. Use words from its captions, or seconds.")
            return t + shift
        raise Problem(f"`{name}` is a time in seconds or words that are said in the scene")

    def _way(self, spec, look, arriving: bool) -> dict | None:
        if spec in ("none", None, False):
            return None
        way = dict(spec) if isinstance(spec, dict) else {"name": spec}
        if way.get("name") == "look":
            way = {**look.motion["enter" if arriving else "leave"], **{k: v for k, v in way.items() if k != "name"}}
        name = way["name"]
        if name not in WAYS:
            raise Problem(f"`{name}` is not a way to arrive. Known: {', '.join(WAYS)}")
        if name == "none":
            return None
        if name == "draw" and self.kind in ("group", "panel", "image", "person", "footage", "shader", "voice"):
            name = way["name"] = "blur"  # only lines can be drawn
        way.setdefault("by", self.spec.get("by", "char" if name in ("type", "scatter") else "all"))
        way.setdefault("gap", float(self.spec.get("gap", 0.045 if way["by"] == "char" else 0.09)))
        way["for"] = max(0.02, float(way.get("for", _LENGTH.get(name, 0.4) * (1.0 if arriving else 0.6) * look.motion.get("tempo", 1.0))))
        if way.get("ease") and way["ease"] not in paint.EASE:
            raise Problem(f"`{way['ease']}` is not an easing. Known: {', '.join(paint.EASE)}")
        return way

    def _anchor(self, name: str) -> tuple[float, float]:
        x0, y0, x1, y1 = self.box
        x = -x0 if "left" in name else -x1 if "right" in name else -(x0 + x1) / 2
        y = -y0 if "top" in name else -y1 if "bottom" in name else -(y0 + y1) / 2
        return x, y

    def _prepare(self, spec: dict, look, depth: int) -> None:
        kind, value = self.kind, spec[self.kind]
        self.path = self.words = self.picture = None
        self.box = (0.0, 0.0, 0.0, 0.0)
        if kind == "text":
            style = look.type(spec.get("font", "title"), min(max(float(spec.get("size", 120)), 1.0), 4000.0))
            extra = {k: (float(spec[k]) if k != "latin" else spec[k]) for k in ("track", "lean", "bold", "latin") if k in spec}
            if extra:
                from dataclasses import replace

                style = replace(style, **extra)
            strong = spec.get("strong", {})
            strong = {"fill": strong} if isinstance(strong, str) else dict(strong)
            text = str(value)
            if spec.get("count") is not None:
                last = spec["count"][-1][1] if isinstance(spec["count"], list) else spec["count"]
                text = text.replace("#", spec.get("form", "{:,.0f}").format(float(last))) if isinstance(last, (int, float)) else text
            room = spec.get("fit")
            if room:
                style = paint.fit(text.replace("*", ""), style, float(room))
            big = style.at(style.size * float(strong.get("scale", 1.0)))
            if strong.get("font"):
                big = look.type(strong["font"], big.size)
            self.words = Words(text, style, spec.get("align", "center"), float(spec.get("lead", 1.18)), big, bool(spec.get("upright")))
            self.strong = Ink(strong.get("fill", "accent"), look, self._spoken)
            self.strong_box = strong.get("box")
            self.size, self.box = style.size, self.words.box
            self.rolling = None
            if spec.get("count") is not None:  # a figure that runs up to the text's own number
                self.rolling = (self._moving(spec["count"], "count"), spec.get("form", "{:,.0f}"), style, big, {})
            self.plate = self._plate(spec["box"], look) if spec.get("box") else None
            self.bold = style.bold
        elif kind == "icon":
            size = float(spec.get("size", 200))
            self.path = skia.Path(paint.icon(str(value), spec.get("solid", True)))
            self.path.transform(skia.Matrix.Scale(size / 256, size / 256))
            self.box = (-size / 2, -size / 2, size / 2, size / 2)
        elif kind == "path":
            self.path = paint.svg(str(value))
            if "size" in spec:  # drawn in any units, shown at this size around its own middle
                b = self.path.computeTightBounds()
                k = float(spec["size"]) / max(b.width(), b.height(), 1e-6)
                self.path = skia.Path(self.path)
                self.path.offset(-b.centerX(), -b.centerY())
                self.path.transform(skia.Matrix.Scale(k, k))
        elif kind == "rect":
            w, h = (float(v) for v in value)
            self.path, self.box = skia.Path(), (-w / 2, -h / 2, w / 2, h / 2)
            self.path.addRoundRect(skia.Rect.MakeLTRB(*self.box), self.radius, self.radius)
        elif kind == "circle":
            rx, ry = (float(v) for v in (value if isinstance(value, list) else (value, value)))
            self.path = skia.Path()
            self.path.addOval(skia.Rect.MakeLTRB(-rx, -ry, rx, ry))
        elif kind == "line":
            self.path = paint.polyline(value, bool(spec.get("smooth")))
        elif kind == "poly":
            self.path = paint.polygon(_few(spec.get("sides", 6), 3), float(value))
        elif kind == "star":
            self.path = paint.star(_few(spec.get("points", 5), 2), float(value), float(spec.get("inner", float(value) * 0.45)))
        elif kind == "image":
            self.picture = picture(self.world.folder, str(value))
            w, h = (float(v) for v in spec["size"]) if "size" in spec else self._natural()
            self.box = (-w / 2, -h / 2, w / 2, h / 2)
        elif kind in ("panel", "footage", "voice"):
            size = value if isinstance(value, list) else spec.get("size", [800, 200])
            w, h = float(size[0]), float(size[1])
            self.box = (-w / 2, -h / 2, w / 2, h / 2)
            self.path = skia.Path()
            self.path.addRoundRect(skia.Rect.MakeLTRB(*self.box), self.radius, self.radius)
        elif kind == "shader":
            self.effect = _shader(str(value))
            w, h = (float(v) for v in spec.get("size", [WIDTH, HEIGHT]))
            self.box = (-w / 2, -h / 2, w / 2, h / 2)
        elif kind == "group":
            if depth > 5:
                raise Problem("Groups can be nested five deep")
            life = World(**{**self.world.__dict__, "length": max(0.0, self.end - self.start)})
            life.when = lambda phrase: None if (t := self.world.when(phrase)) is None else t - self.start
            self.children = [Layer(child, life, depth + 1) for child in value]
            self.apart = any(child.blend is _BLEND["erase"] for child in self.children)  # what is erased is only the group itself
        if self.path is not None and self.box == (0.0, 0.0, 0.0, 0.0):
            b = self.path.computeTightBounds()
            self.box = (b.left(), b.top(), b.right(), b.bottom())
        if not all(abs(v) < 12_000 for v in self.box):
            raise Problem(f"The layer `{kind}` is far larger than the screen, which is {WIDTH} x {HEIGHT}")
        if spec.get("rough") and self.path is not None:
            self.path = paint.wobble(self.path, min(max(float(spec["rough"]), 0.0), 30.0), self.world.seed)
        self.measure = None
        if self.trim or (self.arrive and self.arrive["name"] == "draw") or (self.leave and self.leave["name"] == "draw"):
            if kind == "text":
                self.path = skia.Path()
                for c in self.words.chars:
                    shape = c.glyph.font.getPath(c.glyph.font.unicharToGlyph(ord(c.glyph.text)))
                    if shape is not None:
                        self.path.addPath(shape, c.x, c.y - c.glyph.shift)
            self.measure = _Measured(self.path)

    def _natural(self) -> tuple[float, float]:
        w, h = self.picture.width(), self.picture.height()
        k = min(860 / w, 900 / h)
        return w * k, h * k

    def _plate(self, spec, look) -> dict:
        plate = dict(spec) if isinstance(spec, dict) else {"fill": spec}
        plate["ink"] = Ink(plate.get("fill", "accent"), look)
        plate.setdefault("pad", [self.size * 0.30, self.size * 0.12])
        plate.setdefault("radius", look.radius * 0.6)
        return plate

    # ---------------------------------------------------- drawing

    def alive(self, scene_t: float) -> bool:
        return self.start <= scene_t < self.end + (self.count - 1) * self.stagger

    def draw(self, canvas: skia.Canvas, scene_t: float, env: dict) -> None:
        """Paint this layer as it is scene_t seconds into its scene."""
        try:
            for i in range(self.count):
                t = scene_t - self.start - i * self.stagger
                life = self.end - self.start
                if 0 <= t < life or (0 <= t and life == 0):
                    self._one(canvas, {**env, "t": t, "p": t / life if life else 0.0, "i": float(i), "n": float(self.count), "length": life})
        except (TypeError, ValueError, KeyError, IndexError, AttributeError, ArithmeticError) as e:
            raise Problem(f"The layer {json.dumps(self.spec, ensure_ascii=False)[:110]} cannot be drawn {scene_t:.1f} s into its scene ({type(e).__name__}: {e})") from None

    def _one(self, canvas: skia.Canvas, env: dict) -> None:
        t, life = env["t"], env["length"]
        show = clamp(at(self.opacity, env))
        blur = at(self.blur, env)
        whole, chars = Pose(), None
        k = paint.rand(env["i"] + self.world.seed * 0.37)
        tall = self.box[3] - self.box[1]
        sketch = 1.0
        for way, clock in ((self.arrive, t), (self.leave, life - t)):
            if not way or clock >= way["for"] + (way["gap"] * 80 if way["by"] != "all" else 0):
                continue
            if way["name"] == "draw":
                sketch = min(sketch, ease(way.get("ease", "inout"), clock / way["for"]))
            elif way["by"] != "all" and self.kind == "text":
                chars = (way, clock)
            else:
                p = _pose(way["name"], clamp(clock / way["for"]), way.get("ease"), max(tall, 80.0), k)
                whole = Pose(whole.x + p.x, whole.y + p.y, whole.sx * p.sx, whole.sy * p.sy, whole.turn + p.turn, whole.show * p.show, whole.blur + p.blur, whole.tilt + p.tilt, p.reveal or whole.reveal)
        for name in self.loops:
            p = _idle(name, t, env, k)
            whole = Pose(whole.x + p.x, whole.y + p.y, whole.sx * p.sx, whole.sy * p.sy, whole.turn + p.turn, whole.show * p.show, whole.blur, whole.tilt, whole.reveal)
        show *= whole.show
        blur = min(max(blur + whole.blur, 0.0), 160.0)
        scale = at(self.scale, env)
        sx, sy = (min(max(v, -400.0), 400.0) for v in (scale * at(self.sx, env) * whole.sx, scale * at(self.sy, env) * whole.sy))
        if show <= 0.004 or abs(sx) < 0.003 or abs(sy) < 0.003:
            return
        canvas.save()
        canvas.translate(at(self.x, env) + whole.x, at(self.y, env) + whole.y)
        if self.clip:
            self._cut(canvas, env)
        turn = at(self.turn, env) + whole.turn
        if turn:
            canvas.rotate(turn)
        skew = at(self.skew, env)
        if skew:
            canvas.skew(math.tan(math.radians(-skew)), 0)
        tx, ty = at(self.tilt[0], env) + whole.tilt, at(self.tilt[1], env)
        if tx or ty:
            canvas.concat(_perspective(tx, ty))
        self.stretch = None
        if self.stroke and self.path is not None and self.kind in _SHAPES and abs(abs(sx) - abs(sy)) > 1e-3 * abs(sx):  # a line that is made longer does not get fatter
            canvas.scale(scale, scale)
            self.stretch = (sx / scale, sy / scale)
        elif sx != 1 or sy != 1:
            canvas.scale(sx, sy)
        canvas.translate(*(self.anchor if not self.stretch else (self.anchor[0] * self.stretch[0], self.anchor[1] * self.stretch[1])))
        if whole.reveal:
            x0, y0, x1, y1 = self.box
            pad = (y1 - y0) * 0.14 + 6
            if whole.reveal[0] == "wipe":
                canvas.clipRect(skia.Rect.MakeLTRB(x0 - pad, y0 - pad, x0 - pad + (x1 - x0 + 2 * pad) * whole.reveal[1], y1 + pad), skia.ClipOp.kIntersect, True)
            else:
                canvas.clipRect(skia.Rect.MakeLTRB(x0 - pad, y0 - pad - whole.y / max(sy, 0.01), x1 + pad, y1 + pad * 0.4 - whole.y / max(sy, 0.01)), skia.ClipOp.kIntersect, True)
        parts = self.kind in ("group", "panel", "person", "image", "footage") or (self.fill and self.stroke) or self.shadow or self.glow or (self.kind == "text" and getattr(self, "plate", None))
        layered = blur > 0.4 or self.blend is not None or (show < 0.996 and parts) or (self.kind == "group" and self.apart)
        if layered:
            brush = skia.Paint(Alpha=int(show * 255))
            if blur > 0.4:
                brush.setImageFilter(skia.ImageFilters.Blur(blur, blur))
            if self.blend is not None:
                brush.setBlendMode(self.blend)
            x0, y0, x1, y1 = self.box
            room = 60 + blur * 3 + (self.shadow["blur"] * 3 + abs(self.shadow["y"]) if self.shadow else 0) + (self.glow[1] * 3 if self.glow else 0) + (at(self.width, env) if self.stroke else 0)
            bounds = None if self.kind in ("group", "person") else skia.Rect.MakeLTRB(x0 - room, y0 - room, x1 + room, y1 + room)
            canvas.saveLayer(bounds, brush)
            show = 1.0
        getattr(self, f"_draw_{self.kind}")(canvas, env, show, chars, sketch)
        if layered:
            canvas.restore()
        canvas.restore()

    def _cut(self, canvas: skia.Canvas, env: dict) -> None:
        c = self.clip
        shape = skia.Path()
        if "circle" in c:
            r = at(self._moving(c["circle"], "clip"), env)
            shape.addCircle(0, 0, max(0.0, r))
        elif "rect" in c:
            w, h = (at(self._moving(v, "clip"), env) for v in c["rect"])
            shape.addRoundRect(skia.Rect.MakeXYWH(-w / 2, -h / 2, max(0, w), max(0, h)), float(c.get("radius", 0)), float(c.get("radius", 0)))
        elif "path" in c:
            shape = skia.Path(paint.svg(c["path"]))
        else:
            raise Problem('`clip` is {"circle": r}, {"rect": [w, h]} or {"path": "M..."}')
        if "x" in c or "y" in c:
            shape.offset(at(self._moving(c.get("x", 0), "clip"), env), at(self._moving(c.get("y", 0), "clip"), env))
        canvas.clipPath(shape, skia.ClipOp.kIntersect, True)

    # -------------------------------- shapes

    def _shape(self, canvas: skia.Canvas, env: dict, show: float, path: skia.Path, sketch: float = 1.0) -> None:
        line = at(self.width, env)
        if self.stretch:
            path = skia.Path(path)
            path.transform(skia.Matrix.Scale(*self.stretch))
        trimmed = path
        if self.measure:
            a, b = (at(v, env) for v in self.trim) if self.trim else (0.0, 1.0)
            b = a + (b - a) * sketch
            if a > 0.0005 or b < 0.9995:
                trimmed = self.measure.part(clamp(a), clamp(b))
                if self.stretch:
                    trimmed.transform(skia.Matrix.Scale(*self.stretch))
        if self.shadow and (self.fill or self.stroke):
            s = self.shadow
            brush = skia.Paint(AntiAlias=True, Color=_c4(s["color"], s["alpha"] * show))
            if s["blur"]:
                brush.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, s["blur"]))
            if not self.fill:
                brush.setStyle(skia.Paint.kStroke_Style)
                brush.setStrokeWidth(line)
            canvas.save()
            canvas.translate(s["x"], s["y"])
            canvas.drawPath(trimmed if not self.fill else path, brush)
            canvas.restore()
        for soft in ([self.glow] if self.glow else []) + [None]:
            if self.fill and (sketch > 0.6 or not self.stroke):
                brush = (soft[0] if soft else self.fill).paint(env, self.box, show * (clamp((sketch - 0.6) / 0.4) if self.stroke or sketch < 1 else 1.0))
                if soft:
                    brush.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, soft[1]))
                canvas.drawPath(path, brush)
            if self.stroke or (sketch < 1 and self.fill):
                ink = soft[0] if soft else (self.stroke or self.fill)
                brush = ink.paint(env, self.box, show if self.stroke else show * (1 - clamp((sketch - 0.6) / 0.4)))
                brush.setStyle(skia.Paint.kStroke_Style)
                brush.setStrokeWidth(line)
                brush.setStrokeCap(skia.Paint.kButt_Cap if self.spec.get("hard") else skia.Paint.kRound_Cap)
                brush.setStrokeJoin(skia.Paint.kMiter_Join if self.spec.get("hard") else skia.Paint.kRound_Join)
                if self.dash:
                    brush.setPathEffect(skia.DashPathEffect.Make(self.dash, env["t"] * -60 if "march" in str(self.spec.get("note", "")) else 0))
                if soft:
                    brush.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, soft[1]))
                canvas.drawPath(trimmed, brush)

    def _draw_path(self, canvas, env, show, chars, sketch) -> None:
        self._shape(canvas, env, show, self.path, sketch)

    _draw_icon = _draw_rect = _draw_circle = _draw_line = _draw_poly = _draw_star = _draw_path

    def _draw_panel(self, canvas, env, show, chars, sketch) -> None:
        self.world.look.panel(canvas, self.box, self.spec.get("fill", "card"), self.world.seed, self.radius or None)

    # -------------------------------- text

    def _draw_text(self, canvas, env, show, chars, sketch) -> None:
        if self.rolling:
            value, form, style, big, known = self.rolling
            text = str(self.spec["text"]).replace("#", form.format(at(value, env)))
            if text not in known:
                known[text] = Words(text, style, self.spec.get("align", "center"), float(self.spec.get("lead", 1.18)), big)
            self.words = known[text]
        if self.measure and sketch < 1 or self.trim:
            self._shape(canvas, env, show, self.path, sketch)
            return
        poses = self._poses(chars) if chars else None
        if self.plate and (not poses or max(p.show for p in poses) > 0):
            self._draw_plate(canvas, env, show, poses)
        if self.strong_box:
            self._draw_strong_box(canvas, env, show, poses)
        line, fat = at(self.width, env), self.bold * self.size
        brushes = []
        if self.shadow:
            s = self.shadow
            brush = skia.Paint(AntiAlias=True, Color=_c4(s["color"], s["alpha"] * show))
            if s["blur"]:
                brush.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, s["blur"]))
            if self.stroke or fat:
                brush.setStyle(skia.Paint.kStrokeAndFill_Style if self.fill else skia.Paint.kStroke_Style)
                brush.setStrokeWidth((2 * line if self.stroke and self.fill else line if self.stroke else 0) + fat)
                brush.setStrokeJoin(skia.Paint.kRound_Join)
            brushes.append((brush, brush, s["x"], s["y"]))
        if self.glow:
            brush = self.glow[0].paint(env, self.box, show)
            brush.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, self.glow[1]))
            if not self.fill:
                brush.setStyle(skia.Paint.kStroke_Style)
                brush.setStrokeWidth(line)
            brushes.append((brush, brush, 0, 0))
        if self.stroke:
            brush = self.stroke.paint(env, self.box, show)
            brush.setStyle(skia.Paint.kStroke_Style)
            brush.setStrokeWidth((2 * line if self.fill else line) + fat)  # under a fill only the outer half shows
            brush.setStrokeJoin(skia.Paint.kRound_Join)
            brushes.append((brush, brush, 0, 0))
        if self.fill:
            plain, strong = self.fill.paint(env, self.box, show), self.strong.paint(env, self.box, show)
            if fat:
                for b in (plain, strong):
                    b.setStyle(skia.Paint.kStrokeAndFill_Style)
                    b.setStrokeWidth(fat)
                    b.setStrokeJoin(skia.Paint.kRound_Join)
            brushes.append((plain, strong, 0, 0))
        for plain, strong, dx, dy in brushes:
            if dx or dy:
                canvas.save()
                canvas.translate(dx, dy)
            for j, c in enumerate(self.words.chars):
                brush = strong if c.strong else plain
                if not poses:
                    _draw_char(canvas, c, brush)
                    continue
                p = poses[j]
                if p.show <= 0.004:
                    continue
                canvas.save()
                mx, my = c.x + c.glyph.wide / 2, c.y - c.tall * 0.38
                if p.reveal:
                    canvas.clipRect(skia.Rect.MakeLTRB(c.x - c.tall, c.y - c.tall * 1.02, c.x + c.glyph.wide + c.tall, c.y + c.tall * 0.2), skia.ClipOp.kIntersect, True)
                canvas.translate(mx + p.x, my + p.y)
                if p.turn:
                    canvas.rotate(p.turn)
                if p.tilt:
                    canvas.concat(_perspective(p.tilt, 0))
                canvas.scale(max(p.sx, 0.01), max(p.sy, 0.01))
                canvas.translate(-mx, -my)
                if p.show < 0.996 or p.blur > 0.5:
                    faded = skia.Paint(brush)
                    faded.setAlphaf(brush.getAlphaf() * p.show)
                    if p.blur > 0.5:
                        faded.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, p.blur / 2))
                    _draw_char(canvas, c, faded)
                else:
                    _draw_char(canvas, c, brush)
                canvas.restore()
            if dx or dy:
                canvas.restore()

    def _poses(self, chars: tuple[dict, float]) -> list[Pose]:
        way, clock = chars
        order = {"char": lambda j, c: j, "word": lambda j, c: c.word, "row": lambda j, c: c.row, "line": lambda j, c: c.row}.get(way["by"])
        if order is None:
            raise Problem("`by` is char, word, line or all")
        return [
            _pose(way["name"], clamp((clock - order(j, c) * way["gap"]) / way["for"]), way.get("ease"), c.tall, paint.rand(j + 0.5))
            for j, c in enumerate(self.words.chars)
        ]

    def _rows(self) -> list[tuple[float, float, float, float]]:
        found: dict[int, list[float]] = {}
        for c in self.words.chars:
            b = found.setdefault(c.row, [1e9, 1e9, -1e9, -1e9])
            b[0], b[1] = min(b[0], c.x), min(b[1], c.y - c.tall * 0.88)
            b[2], b[3] = max(b[2], c.x + c.glyph.wide), max(b[3], c.y + c.tall * 0.12)
        return [tuple(b) for _, b in sorted(found.items())]

    def _draw_plate(self, canvas, env, show, poses) -> None:
        plate, (px, py) = self.plate, self.plate["pad"]
        boxes = self._rows() if plate.get("by") == "line" else [self.box]
        for k, (x0, y0, x1, y1) in enumerate(boxes):
            u = 1.0
            if poses:
                mine = [p for p, c in zip(poses, self.words.chars) if plate.get("by") != "line" or c.row == k]
                u = ease("expo", max((p.show for p in mine), default=0.0))
            box = skia.Rect.MakeLTRB(x0 - px, y0 - py, x0 - px + (x1 - x0 + 2 * px) * u, y1 + py)
            if plate.get("panel"):
                self.world.look.panel(canvas, (box.left(), box.top(), box.right(), box.bottom()), plate.get("fill", "accent"), self.world.seed + k, plate["radius"])
            else:
                canvas.save()
                if plate.get("skew"):
                    canvas.translate(0, (y0 + y1) / 2)
                    canvas.skew(math.tan(math.radians(-plate["skew"])), 0)
                    canvas.translate(0, -(y0 + y1) / 2)
                canvas.drawRoundRect(box, plate["radius"], plate["radius"], plate["ink"].paint(env, self.box, show))
                canvas.restore()

    def _draw_strong_box(self, canvas, env, show, poses) -> None:
        ink = Ink(self.strong_box if isinstance(self.strong_box, str) else self.strong_box.get("fill", "accent"), self.world.look)
        runs: list[list] = []
        for j, c in enumerate(self.words.chars):
            if c.strong:
                if runs and runs[-1][0] == c.row and runs[-1][5] == j - 1:
                    runs[-1][3], runs[-1][5] = c.x + c.glyph.wide, j
                else:
                    runs.append([c.row, c.x, c.y - c.tall * 0.94, c.x + c.glyph.wide, c.y + c.tall * 0.18, j, j])
        for _, x0, y0, x1, y1, _last, first in runs:
            u = ease("expo", poses[first].show) if poses else ease("expo", env["t"] / 0.3)
            pad = self.size * 0.09
            canvas.drawRoundRect(skia.Rect.MakeLTRB(x0 - pad, y0, x0 - pad + (x1 - x0 + 2 * pad) * u, y1), self.world.look.radius * 0.4, self.world.look.radius * 0.4, ink.paint(env, self.box, show))

    # -------------------------------- pictures

    def _draw_image(self, canvas, env, show, chars, sketch) -> None:
        x0, y0, x1, y1 = self.box
        image, box = self.picture, skia.Rect.MakeLTRB(x0, y0, x1, y1)
        w, h = image.width(), image.height()
        fit = self.spec.get("fit", "cover")
        k = (max if fit == "cover" else min)((x1 - x0) / w, (y1 - y0) / h)
        fx, fy = self.spec.get("focus", [0.5, 0.5])
        zoom = 1 + 0.06 * env["p"] if fit == "cover" else 1.0
        cw, ch = (x1 - x0) / k / zoom, (y1 - y0) / k / zoom
        if fit == "cover":
            source = skia.Rect.MakeXYWH(clamp(fx * w - cw / 2, 0, w - cw), clamp(fy * h - ch / 2, 0, h - ch), cw, ch)
            place = box
        else:
            source, place = skia.Rect.MakeWH(w, h), skia.Rect.MakeXYWH(-w * k / 2, -h * k / 2, w * k, h * k)
        shape = skia.Path()
        shape.addRoundRect(place, self.radius, self.radius)
        if self.shadow or self.stroke:
            keep, bounds = self.fill, self.box
            self.fill, self.box = Ink("black", self.world.look), (place.left(), place.top(), place.right(), place.bottom())
            self.measure = None
            if self.shadow:
                stroke, self.stroke = self.stroke, None
                canvas.save()
                if not image.isOpaque():  # keep the frame's black backing out of transparent parts of a logo
                    canvas.clipPath(shape, skia.ClipOp.kDifference, True)
                self._shape(canvas, env, show, shape)
                canvas.restore()
                self.stroke = stroke
            if self.stroke:
                self.fill = None
                glow, self.glow, shadow, self.shadow = self.glow, None, self.shadow, None
                self._shape(canvas, env, show, shape)
                self.glow, self.shadow = glow, shadow
            self.fill, self.box = keep, bounds
        canvas.save()
        if self.radius:
            canvas.clipPath(shape, skia.ClipOp.kIntersect, True)
        canvas.drawImageRect(image, source, place, skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear), skia.Paint(AntiAlias=True, Alphaf=show))
        canvas.restore()

    def _draw_footage(self, canvas, env, show, chars, sketch) -> None:
        got = self.world.footage(env["T"])
        if got is None:
            return
        pixels, k = got
        tall, wide = pixels.shape[:2]
        x0, y0, x1, y1 = self.box
        want = (x1 - x0) / (y1 - y0)
        cw, ch = (wide, wide / want) if wide / want <= tall else (tall * want, tall)
        fy = env["face_y"] * k
        top = clamp(fy - ch * 0.45, 0, tall - ch)
        left = clamp(env["face_x"] * k - cw / 2, 0, wide - cw)
        canvas.save()
        if self.radius:
            canvas.clipPath(self.path, skia.ClipOp.kIntersect, True)
        brush = skia.Paint(AntiAlias=True, Alphaf=show)
        if self.spec.get("tint"):
            c, _ = _solid(self.spec["tint"], self.world.look)
            brush.setColorFilter(_duotone(c))
        canvas.drawImageRect(paint.image(pixels), skia.Rect.MakeXYWH(left, top, cw, ch), skia.Rect.MakeLTRB(*self.box), skia.SamplingOptions(skia.FilterMode.kLinear), brush)
        canvas.restore()
        if self.stroke:
            keep, self.fill = self.fill, None
            self._shape(canvas, env, show, self.path)
            self.fill = keep

    def _draw_person(self, canvas, env, show, chars, sketch) -> None:
        """The speaker without the background: as a picture, as a silhouette (fill), or with an outline (stroke)."""
        got = self.world.person(env["T"])
        if got is None:
            return
        pixels, k = got
        line = at(self.width, env)
        fx, fy = env["face_x"], env["face_y"]
        canvas.translate(-fx, -fy)  # x and y move the speaker away from where they are
        canvas.scale(1 / k, 1 / k)
        sampling = skia.SamplingOptions(skia.FilterMode.kLinear)
        if self.stroke or self.shadow:
            r = max(1, int(round(line * k)))
            alpha = pixels[..., 3]
            if self.stroke:
                fat = cv2.dilate(alpha, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
                fat = cv2.GaussianBlur(fat, (0, 0), 1.2)
                outline = _stencil(fat, self.stroke.first)
                canvas.drawImage(paint.image(outline), 0, 0, sampling)
        if self.fill and "fill" in self.spec:
            silhouette = _stencil(pixels[..., 3], self.fill.first)
            canvas.drawImage(paint.image(silhouette), 0, 0, sampling, skia.Paint(Alphaf=show))
        else:
            canvas.drawImage(paint.image(pixels), 0, 0, sampling, skia.Paint(Alphaf=show))

    # -------------------------------- others

    def _draw_voice(self, canvas, env, show, chars, sketch) -> None:
        x0, y0, x1, y1 = self.box
        count, kind, T = _few(self.spec.get("count", 28), 2), self.spec["voice"], env["T"]
        kind = kind if isinstance(kind, str) else "bars"
        brush = self.fill.paint(env, self.box, show)
        if kind == "bars":
            step = (x1 - x0) / count
            for j in range(count):
                far = abs(j - (count - 1) / 2) / (count / 2)
                v = self.world.voice(T - far * 0.28) * (1 - 0.55 * far) * (0.7 + 0.3 * paint.rand(j + math.floor(T * 12)))
                h = max(step * 0.5, (y1 - y0) * v)
                canvas.drawRoundRect(skia.Rect.MakeXYWH(x0 + j * step + step * 0.22, -h / 2, step * 0.56, h), step * 0.28, step * 0.28, brush)
        elif kind == "wave":
            points = []
            for j in range(count * 3 + 1):
                u = j / (count * 3)
                v = self.world.voice(T - abs(u - 0.5) * 0.3) * math.sin(math.pi * u)
                points.append([x0 + (x1 - x0) * u, (y1 - y0) / 2 * v * math.sin(u * 40 - T * 14)])
            brush.setStyle(skia.Paint.kStroke_Style)
            brush.setStrokeWidth(at(self.width, env))
            brush.setStrokeCap(skia.Paint.kRound_Cap)
            canvas.drawPath(paint.polyline(points, True), brush)
        elif kind == "ring":
            r0 = min(x1 - x0, y1 - y0) / 2 * 0.62
            brush.setStyle(skia.Paint.kStroke_Style)
            brush.setStrokeWidth(at(self.width, env))
            brush.setStrokeCap(skia.Paint.kRound_Cap)
            for j in range(count * 2):
                a = math.pi * j / count
                v = self.world.voice(T - (j % 7) * 0.03) * (0.5 + 0.5 * paint.rand(j + math.floor(T * 10)))
                r1 = r0 * (1.04 + 0.55 * v)
                canvas.drawLine(r0 * math.cos(a), r0 * math.sin(a), r1 * math.cos(a), r1 * math.sin(a), brush)
        else:
            raise Problem("`voice` is bars, wave or ring")

    def _draw_shader(self, canvas, env, show, chars, sketch) -> None:
        x0, y0, x1, y1 = self.box
        k = clamp(float(self.spec.get("detail", 0.34)), 0.1, 1.0)
        w, h = max(2, int((x1 - x0) * k)), max(2, int((y1 - y0) * k))
        colors = [_solid(c, self.world.look)[0] for c in self.spec.get("colors", ["accent", "accent2", "ground"])][:3]
        colors += [colors[-1]] * (3 - len(colors))
        data = np.float32([w, h, env["t"], env["p"], env["a"], 0, *[v / 255 for c in colors for v in (*c, 255)]])
        small = paint.Sheet(w, h)
        small.canvas.drawPaint(skia.Paint(Shader=self.effect.makeShader(skia.Data.MakeWithCopy(data.tobytes()))))
        canvas.drawImageRect(paint.image(small.pixels), skia.Rect.MakeWH(w, h), skia.Rect.MakeLTRB(*self.box), skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(Alphaf=show))

    def _draw_group(self, canvas, env, show, chars, sketch) -> None:
        for child in self.children:
            if child.alive(env["t"]):
                child.draw(canvas, env["t"], env)


class _Measured:
    """A shape that can be drawn part by part, all of its strokes together."""

    def __init__(self, path: skia.Path):
        self.contours = []
        measure = skia.PathMeasure(path, False)
        while True:
            length = measure.getLength()
            if length > 0:
                piece = skia.Path()
                measure.getSegment(0, length, piece, True)
                self.contours.append((skia.PathMeasure(piece, False), length))
            if not measure.nextContour():
                break

    def part(self, a: float, b: float) -> skia.Path:
        out = skia.Path()
        for measure, length in self.contours:
            measure.getSegment(length * a, length * b, out, True)
        return out


def _perspective(tilt_x: float, tilt_y: float, far: float = 1500.0) -> skia.Matrix:
    """A flat thing turned in space: around the horizontal axis like a table top, around the upright axis like a door."""
    a, b = math.radians(tilt_x), math.radians(tilt_y)
    return skia.Matrix.MakeAll(
        math.cos(b), 0, 0, math.sin(a) * math.sin(b), math.cos(a), 0, math.sin(b) * math.cos(a) / far, -math.sin(a) / far, 1
    )


def _stencil(alpha: np.ndarray, rgb: RGB) -> np.ndarray:
    """Return the buffer so the caller can keep it alive through the draw."""
    out = np.empty((*alpha.shape, 4), np.uint8)
    for k in range(3):
        out[..., k] = cv2.LUT(alpha, np.arange(256, dtype=np.float32).__mul__(rgb[k] / 255).astype(np.uint8))
    out[..., 3] = alpha
    return out


@lru_cache(maxsize=16)
def _duotone(rgb: RGB) -> skia.ColorFilter:
    """Grey picture, dark parts black, light parts in the colour."""
    r, g, b = (0.2126, 0.7152, 0.0722)
    rows = []
    for k in range(3):
        s = 0.25 + rgb[k] / 255 * 1.0
        rows += [r * s, g * s, b * s, 0, 0]
    return skia.ColorFilters.Matrix(rows + [0, 0, 0, 1, 0])


@lru_cache(maxsize=32)
def _shader(code: str) -> skia.RuntimeEffect:
    head = "uniform float2 size; uniform float t; uniform float p; uniform float a; uniform float pad; uniform float4 c1; uniform float4 c2; uniform float4 c3;\n"
    try:
        return skia.RuntimeEffect.MakeForShader(head + code)
    except (RuntimeError, ValueError) as e:
        raise Problem(f"The shader does not compile: {str(e)[:300]}") from None


# Live layers keep their pictures. Hold only a few extra images between previews.
@lru_cache(maxsize=8)
def _load(path: Path, _stamp: tuple[int, ...]) -> skia.Image:
    try:
        data = path.read_bytes()
        # UNCHANGED preserves PNG alpha, but would ignore a phone photo's EXIF orientation.
        jpeg = data.startswith(b"\xff\xd8")
        flags = cv2.IMREAD_COLOR if jpeg else cv2.IMREAD_UNCHANGED
        pixels = cv2.imdecode(np.frombuffer(data, np.uint8), flags) if data and (not jpeg or b"\xff\xd9" in data) else None
    except (OSError, cv2.error):
        pixels = None
    if pixels is None:
        raise Problem(f"The picture {path} cannot be read. Use a JPG or PNG file.")
    if pixels.dtype != np.uint8:
        pixels = cv2.convertScaleAbs(pixels, alpha=1 / 257)
    transparent = pixels.ndim == 3 and pixels.shape[2] == 4
    if transparent:  # premultiply before resizing so hidden colours cannot bleed into the edges
        pixels = cv2.cvtColor(cv2.cvtColor(pixels, cv2.COLOR_BGRA2RGBA), cv2.COLOR_RGBA2mRGBA)
    h, w = pixels.shape[:2]
    most = max(h, w)
    if most > 2400:
        size = (max(1, round(w * 2400 / most)), max(1, round(h * 2400 / most)))
        pixels = cv2.resize(pixels, size, interpolation=cv2.INTER_AREA)
    if not transparent:
        pixels = cv2.cvtColor(pixels, cv2.COLOR_GRAY2RGBA if pixels.ndim == 2 else cv2.COLOR_BGR2RGBA)
    # A cached picture outlives this array. Only borrow pixels when drawing a frame immediately.
    alpha = skia.kPremul_AlphaType if transparent else skia.kOpaque_AlphaType
    return skia.Image.fromarray(pixels, colorType=skia.kRGBA_8888_ColorType, alphaType=alpha, copy=True)


def picture(folder: Path, name: str) -> skia.Image:
    path = Path(name).expanduser()
    path = path if path.is_absolute() else folder / path
    try:
        info = path.stat()
    except OSError:
        info = None
    if info is None or not stat.S_ISREG(info.st_mode):
        raise Problem(f"There is no picture at {path}")
    return _load(path, (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns))
