# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Backgrounds: painted once per scene, a little larger than the screen, and then kept in slow motion."""

from __future__ import annotations

import math

import cv2
import numpy as np
import skia

from . import Problem, paint
from .color import RGB, contrast, lch, mix, oklch
from .looks import Look
from .paint import HEIGHT, WIDTH, rand

SPARE = 1.14  # how much larger than the screen a background is painted
# How each kind moves: (sideways, upwards, turning) per second, and how much it breathes.
MOTION = {"rays": (0, 0, 5.0, 0), "sun": (0, 0, 3.0, 0), "speed": (0, 0, 0, 0.05), "stripes": (22, 0, 0, 0), "letters": (-16, 0, 0, 0), "checker": (14, 14, 0, 0), "dots": (12, 9, 0, 0), "halftone": (0, 0, 0, 0.02),
          "grid": (0, 20, 0, 0), "stars": (0, 16, 0, 0), "pixels": (0, 18, 0, 0), "confetti": (0, -22, 0, 0), "radar": (0, 0, 0, 0.02), "waves": (24, 0, 0, 0), "rings": (0, 0, 0, 0.03)}  # fmt: skip


def _color(rgb: RGB, a: float = 1.0) -> int:
    return skia.ColorSetARGB(int(255 * a + 0.5), *rgb)


def _fill(rgb: RGB, a: float = 1.0, **more) -> skia.Paint:
    return skia.Paint(AntiAlias=True, Color=_color(rgb, a), **more)


def _near(look: Look, step: float) -> RGB:
    """The ground a little lighter or darker, whichever way there is room."""
    l, c, h = lch(look.colors["ground"])
    return oklch(l + step if l < 0.5 else l - step, c, h)


def _beside(look: Look, *names: str) -> RGB:
    """The first of these colors on which the look's own type can still be read. Large shapes lie behind words."""
    return next((look.colors[n] for n in names if contrast(look.colors[n], look.colors["ink"]) >= 3), _near(look, 0.10))


def paint_ground(look: Look, kind: str, seed: int, scale: float, picture: np.ndarray | None = None) -> np.ndarray:
    """RGBA pixels of a background: SPARE times the screen, or a square that fills the screen at every angle if it turns."""
    w, h = WIDTH * SPARE, HEIGHT * SPARE
    if kind in MOTION and MOTION[kind][2]:
        w = h = math.hypot(WIDTH, HEIGHT) * 1.01
    if kind not in KINDS:
        raise Problem(f"There is no background `{kind}`. Known: {', '.join(KINDS)}")
    if kind == "blurred" and picture is not None:
        small = cv2.GaussianBlur(cv2.resize(picture, (54, 96), interpolation=cv2.INTER_AREA), (0, 0), 6)
        big = cv2.resize(small, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_CUBIC)
        tone = np.array(look.colors["ground"], np.float32)
        out = np.clip(big[..., :3].astype(np.float32) * 0.72 + tone * 0.28, 0, 255).astype(np.uint8)
        return np.dstack([out, np.full(out.shape[:2], 255, np.uint8)])
    sheet = paint.Sheet(int(w * scale), int(h * scale), scale)
    c = sheet.canvas
    c.drawColor(_color(look.colors["ground"]))
    KINDS[kind](look, c, w, h, seed)
    return sheet.pixels


def _none(look, c, w, h, seed):
    glow = skia.GradientShader.MakeRadial((w * (0.3 + 0.4 * rand(seed)), h * 0.32), h * 0.75, [_color(_near(look, -0.05)), _color(look.colors["ground"])])
    c.drawPaint(skia.Paint(Shader=glow))


def _stripes(look, c, w, h, seed):
    wide, angle = 70 + 90 * rand(seed), [-45, 45, -30, 90, 0][int(rand(seed + 1) * 5)]
    c.save()
    c.translate(w / 2, h / 2)
    c.rotate(angle)
    brush = _fill(_near(look, 0.045))
    for k in range(-40, 40):
        c.drawRect(skia.Rect.MakeXYWH(k * wide * 2, -2400, wide, 4800), brush)
    c.restore()


def _letters(look, c, w, h, seed):
    words = look.raw.get("words") or ["!"]
    style = look.type("title", 520 + 260 * rand(seed))
    brush = _fill(_near(look, 0.05))
    y, k = 0.0, 0
    while y < h + style.size:
        x = -style.size * rand(seed + k * 3)
        while x < w:
            text = words[k % len(words)][:1].upper()
            c.drawString(text, x, y + style.size * 0.8, paint.line(text, style)[0][0].font if paint.line(text, style)[0] else skia.Font(), brush)
            x += style.size * 1.02
            k += 1
        y += style.size * 0.98


def _split(look, c, w, h, seed):
    pair = ("accent2", "accent3") if rand(seed) < 0.3 else ("accent3", "accent2")
    tone, kind = _fill(_beside(look, *pair) if look["direction"] == "poster" else _near(look, 0.07)), int(rand(seed + 2) * 3)
    if kind == 0:
        c.drawRect(skia.Rect.MakeXYWH(0, h * (0.52 + 0.1 * rand(seed + 1)), w, h), tone)
    elif kind == 1:
        path = skia.Path()
        path.addPoly([skia.Point(0, h * 0.35), skia.Point(w, h * 0.18), skia.Point(w, h), skia.Point(0, h)], True)
        c.drawPath(path, tone)
    else:
        c.drawRect(skia.Rect.MakeXYWH(w * (0.58 + 0.1 * rand(seed + 1)), 0, w, h), tone)


def _dots(look, c, w, h, seed):
    step, r = 58 + 40 * rand(seed), 5 + 6 * rand(seed + 1)
    brush = _fill(_near(look, 0.08))
    for j in range(int(h / step) + 2):
        for i in range(int(w / step) + 2):
            c.drawCircle(i * step + (j % 2) * step / 2, j * step, r, brush)


def _blobs(look, c, w, h, seed):
    tones = [_near(look, 0.06), mix(look.colors["ground"], look.colors["accent2"], 0.35), mix(look.colors["ground"], look.colors["accent"], 0.22)]
    for k in range(6):
        cx, cy, r = w * rand(seed + k), h * rand(seed + k * 7 + 1), 170 + 240 * rand(seed + k * 3)
        points = [[cx + r * (0.8 + 0.35 * rand(seed + k * 11 + j)) * math.cos(j * math.pi / 4), cy + r * (0.8 + 0.35 * rand(seed + k * 11 + j)) * math.sin(j * math.pi / 4)] for j in range(8)]
        path = skia.Path()
        path.moveTo((points[-1][0] + points[0][0]) / 2, (points[-1][1] + points[0][1]) / 2)
        for a, b in zip(points, points[1:] + points[:1]):
            path.quadTo(a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        c.drawPath(path, _fill(tones[k % 3]))


def _checker(look, c, w, h, seed):
    step = [90, 135, 180][int(rand(seed) * 3)]
    brush = _fill(_near(look, 0.055))
    for j in range(int(h / step) + 2):
        for i in range(int(w / step) + 2):
            if (i + j) % 2:
                c.drawRect(skia.Rect.MakeXYWH(i * step, j * step, step, step), brush)


def _rays(look, c, w, h, seed):
    n, tone = int(10 + 12 * rand(seed)), mix(look.colors["ground"], look.colors["accent2"], 0.34) if rand(seed + 1) < 0.5 else _near(look, 0.07)
    _fan(c, w / 2, h * 0.5, n, _fill(tone))


def _fan(c, cx, cy, n, brush):
    path = skia.Path()
    for k in range(n):
        a, b = 2 * math.pi * k / n, 2 * math.pi * (k + 0.5) / n
        path.moveTo(cx, cy)
        path.lineTo(cx + 2600 * math.cos(a), cy + 2600 * math.sin(a))
        path.lineTo(cx + 2600 * math.cos(b), cy + 2600 * math.sin(b))
        path.close()
    c.drawPath(path, brush)


def _confetti(look, c, w, h, seed):
    tones = [look.colors[k] for k in ("accent", "accent2", "accent3", "card")]
    for k in range(70):
        c.save()
        c.translate(w * rand(seed + k), h * rand(seed + k * 3 + 1))
        c.rotate(360 * rand(seed + k * 5))
        s, brush = 12 + 26 * rand(seed + k * 7), _fill(tones[k % 4], 0.9)
        if k % 4 == 0:
            c.drawRect(skia.Rect.MakeXYWH(-s, -s / 3, 2 * s, s * 0.66), brush)
        elif k % 4 == 1:
            c.drawCircle(0, 0, s * 0.6, brush)
        else:
            c.drawPath(paint.polygon(3, s) if k % 4 == 2 else paint.star(4, s * 1.2, s * 0.4), brush)
        c.restore()


def _halftone(look, c, w, h, seed):
    tone, step = _fill(look.colors["black"], 0.16) if rand(seed) < 0.5 else _fill(mix(look.colors["ground"], look.colors["accent2"], 0.6)), 34
    turned = rand(seed + 1) < 0.5
    for j in range(int(h / step) + 2):
        for i in range(int(w / step) + 2):
            u = (i * step / w + (1 - j * step / h)) / 2 if turned else abs(j * step / h - 0.5) * 2
            r = step * 0.62 * max(0.0, u - 0.18)
            if r > 1:
                c.drawCircle(i * step + (j % 2) * step / 2, j * step, r, tone)


def _speed(look, c, w, h, seed):
    path = skia.Path()
    for k in range(90):
        a, wide, near = 2 * math.pi * rand(seed + k), 0.006 + 0.018 * rand(seed + k * 3), 520 + 330 * rand(seed + k * 5)
        cx, cy = w / 2, h * 0.45
        path.moveTo(cx + near * math.cos(a), cy + near * 1.35 * math.sin(a))
        path.lineTo(cx + 2600 * math.cos(a - wide), cy + 2600 * math.sin(a - wide))
        path.lineTo(cx + 2600 * math.cos(a + wide), cy + 2600 * math.sin(a + wide))
        path.close()
    c.drawPath(path, _fill(look.colors["black"], 0.88))


def _mesh(look, c, w, h, seed):
    for k, name in enumerate(["accent", "accent3", "accent2", "accent"]):
        share = (0.30 if lch(look.colors["ground"])[0] > 0.6 else 0.36) * (0.7 + 0.6 * rand(seed + k * 9))
        cx, cy, r = w * rand(seed + k), h * (0.1 + 0.8 * rand(seed + k * 3 + 1)), h * (0.28 + 0.25 * rand(seed + k * 5))
        c.drawPaint(skia.Paint(Dither=True, Shader=skia.GradientShader.MakeRadial((cx, cy), r, [_color(look.colors[name], share), _color(look.colors[name], 0)])))


def _grid(look, c, w, h, seed):
    step, tone = [72, 96, 120][int(rand(seed) * 3)], _near(look, 0.075) if lch(look.colors["ground"])[0] > 0.4 else mix(look.colors["ground"], look.colors["accent"], 0.24)
    brush = _fill(tone, 1, Style=skia.Paint.kStroke_Style, StrokeWidth=2)
    for i in range(int(w / step) + 2):
        c.drawLine(i * step, 0, i * step, h, brush)
    for j in range(int(h / step) + 2):
        c.drawLine(0, j * step, w, j * step, brush)


def _rings(look, c, w, h, seed):
    cx, cy = w * (0.3 + 0.4 * rand(seed)), h * (0.3 + 0.3 * rand(seed + 1))
    for k in range(9):
        tone = look.colors[["accent", "accent2"][k % 2]]
        for blur, a in ((14, 0.5), (0, 0.8)):
            brush = _fill(tone, a * (1 - k / 10), Style=skia.Paint.kStroke_Style, StrokeWidth=5)
            if blur:
                brush.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
            c.drawCircle(cx, cy, 150 + k * 150, brush)


def _smoke(look, c, w, h, seed):
    for k in range(3):
        noise = skia.PerlinNoiseShader.MakeFractalNoise(0.0012 + 0.0008 * k, 0.0020, 4, seed + k)
        r, g, b = (v / 255 for v in look.colors["accent" if k else "accent3"])
        tint = skia.ColorFilters.Matrix([0, 0, 0, 0, r, 0, 0, 0, 0, g, 0, 0, 0, 0, b, 0.26, 0, 0, 0, -0.08])  # the noise decides how thick it is
        c.drawPaint(skia.Paint(Shader=noise, ColorFilter=tint))


def _bubbles(look, c, w, h, seed):
    _mesh(look, c, w, h, seed)
    for k in range(11):
        x, y, r = w * rand(seed + k * 2), h * rand(seed + k * 5 + 1), 50 + 190 * rand(seed + k * 7) ** 2
        c.drawCircle(x, y, r, _fill((255, 255, 255), 0.10))
        c.drawCircle(x, y, r, _fill((255, 255, 255), 0.30, Style=skia.Paint.kStroke_Style, StrokeWidth=2))


def _pixels(look, c, w, h, seed):
    s = 36
    for j in range(int(h / s) + 1):
        for i in range(int(w / s) + 1):
            v = rand(seed + i * 3.3 + j * 71.7)
            if v > 0.86:
                c.drawRect(skia.Rect.MakeXYWH(i * s, j * s, s, s), _fill(_near(look, 0.05 + 0.08 * (v > 0.96))))


def _stars(look, c, w, h, seed):
    for k in range(150):
        r, a = 1.5 + 4 * rand(seed + k * 7) ** 3, 0.25 + 0.6 * rand(seed + k * 9)
        c.drawRect(skia.Rect.MakeXYWH(w * rand(seed + k), h * rand(seed + k * 3 + 1), r * 2, r * 2), _fill(look.colors["ink"], a))


def _radar(look, c, w, h, seed):
    _grid(look, c, w, h, seed)
    cx, cy, tone = w / 2, h * 0.42, look.colors["accent"]
    for k in range(1, 6):
        c.drawCircle(cx, cy, k * 190, _fill(tone, 0.26, Style=skia.Paint.kStroke_Style, StrokeWidth=2))
    for k in range(72):
        a, long = math.radians(k * 5), 26 if k % 6 == 0 else 12
        c.drawLine(cx + 570 * math.cos(a), cy + 570 * math.sin(a), cx + (570 + long) * math.cos(a), cy + (570 + long) * math.sin(a), _fill(tone, 0.4, StrokeWidth=3))


def _fibres(look, c, w, h, seed, strength):
    """The surface of paper: a hint of unevenness, and fine grain."""
    for size, seed_, share in ((0.004, seed, 0.09), (0.55, seed + 1, 0.42)):
        noise = skia.PerlinNoiseShader.MakeFractalNoise(size, size, 3, seed_)
        grey = skia.ColorFilters.Matrix([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, strength * share])
        c.drawPaint(skia.Paint(Shader=noise, BlendMode=skia.BlendMode.kSoftLight, ColorFilter=grey))


def _paper(look, c, w, h, seed):
    _fibres(look, c, w, h, seed, 0.55)


def _lined(look, c, w, h, seed):
    _fibres(look, c, w, h, seed, 0.4)
    square = rand(seed) < 0.5
    brush = _fill(mix(look.colors["ground"], look.colors["accent3"], 0.30), 1, StrokeWidth=2)
    for j in range(int(h / 64) + 1):
        c.drawLine(0, j * 64, w, j * 64, brush)
    if square:
        for i in range(int(w / 64) + 1):
            c.drawLine(i * 64, 0, i * 64, h, brush)
    else:
        c.drawLine(120, 0, 120, h, _fill(look.colors["accent"], 0.5, StrokeWidth=4))


def _board(look, c, w, h, seed):
    _fibres(look, c, w, h, seed, 0.8)
    for k in range(5):
        path = paint.polyline([[w * rand(seed + k), h * rand(seed + k * 3)], [w * rand(seed + k * 5), h * rand(seed + k * 7)], [w * rand(seed + k * 9), h * rand(seed + k * 11)]], True)
        c.drawPath(path, skia.Paint(AntiAlias=True, Color=_color(look.colors["ink"], 0.05), Style=skia.Paint.kStroke_Style, StrokeWidth=130, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 60)))


def _kraft(look, c, w, h, seed):
    _fibres(look, c, w, h, seed, 1.0)
    for k in range(260):
        x, y, a = w * rand(seed + k), h * rand(seed + k * 3 + 1), 360 * rand(seed + k * 7)
        c.drawLine(x, y, x + 16 * math.cos(a), y + 16 * math.sin(a), _fill(look.colors["ink"], 0.10, StrokeWidth=2))


def _waves(look, c, w, h, seed):
    tones = [look.colors[k] for k in ("accent", "accent2", "accent3")]
    y0 = h * (0.80 + 0.05 * rand(seed))
    for k in range(5):
        path = skia.Path()
        path.moveTo(-60, h + 80)
        for j in range(26):
            x = -60 + j * w / 20
            path.lineTo(x, y0 + k * 66 + 38 * math.sin(j * 0.62 + seed))
        path.lineTo(w + 260, h + 80)
        path.close()
        c.drawPath(path, _fill(tones[k % 3]))


def _sun(look, c, w, h, seed):
    _fan(c, w / 2, h * 0.5, 18, _fill(mix(look.colors["ground"], look.colors["accent2"], 0.45)))
    for k, name in enumerate(["accent3", "accent", "accent2"]):
        c.drawCircle(w / 2, h * 0.5, 620 - k * 130, _fill(look.colors[name]))


def _globe(look, c, w, h, seed):
    cx, cy, r, tone = w * 0.5, h * 0.42, 560, _near(look, 0.10)
    brush = _fill(tone, 1, Style=skia.Paint.kStroke_Style, StrokeWidth=4)
    c.drawCircle(cx, cy, r, brush)
    for k in range(1, 5):
        c.drawOval(skia.Rect.MakeXYWH(cx - r * k / 5, cy - r, 2 * r * k / 5, 2 * r), brush)
        y = r * k / 5
        x = math.sqrt(r * r - y * y)
        c.drawLine(cx - x, cy - y, cx + x, cy - y, brush)
        c.drawLine(cx - x, cy + y, cx + x, cy + y, brush)
    c.drawLine(cx - r, cy, cx + r, cy, brush)


def _circles(look, c, w, h, seed):
    r = 340 + 260 * rand(seed)
    x, y = w * (0.15 + 0.7 * rand(seed + 1)), h * (0.18 + 0.5 * rand(seed + 2))
    pair = ("accent2", "accent") if rand(seed + 3) < 0.5 else ("accent", "accent2")
    c.drawCircle(x, y, r, _fill(_beside(look, *pair), 0.92) if look["direction"] == "poster" else _fill(look.colors[pair[0]], 0.28))
    if rand(seed + 4) < 0.6:
        c.drawCircle(w - x, y + h * 0.34, r * 0.5, _fill(_near(look, 0.10)))


KINDS = {
    "flat": _none, "stripes": _stripes, "letters": _letters, "split": _split, "dots": _dots, "blobs": _blobs, "checker": _checker, "rays": _rays, "confetti": _confetti, "halftone": _halftone,
    "speed": _speed, "mesh": _mesh, "grid": _grid, "rings": _rings, "smoke": _smoke, "bubbles": _bubbles, "pixels": _pixels, "stars": _stars, "radar": _radar, "paper": _paper, "lined": _lined, "board": _board,
    "kraft": _kraft, "waves": _waves, "sun": _sun, "globe": _globe, "circles": _circles, "blurred": _mesh,
}  # fmt: skip


def move(ground: np.ndarray, kind: str, t: float, scale: float, out: np.ndarray, stepped: bool = False) -> None:
    """Copy the visible part of a background into a frame, a little further along every time."""
    h, w = out.shape[:2]
    dx, dy, turn, breathe = MOTION.get(kind, (6, 4, 0, 0))
    if stepped:
        t = math.floor(t * 8) / 8
    room_x, room_y = ground.shape[1] - w, ground.shape[0] - h
    if not turn and not breathe:
        swing = lambda v, room: room / 2 + room / 2 * (2 / math.pi) * math.asin(math.sin(v * scale / max(room, 1) * 2)) * 0.96  # noqa: E731
        x, y = int(swing(dx * t, room_x)), int(swing(dy * t, room_y))
        out[...] = ground[y : y + h, x : x + w]
        return
    zoom = 1.0 + breathe * math.sin(t * 2.2)
    m = cv2.getRotationMatrix2D((w / 2 + room_x / 2, h / 2 + room_y / 2), turn * t, zoom)
    m[0, 2] -= room_x / 2
    m[1, 2] -= room_y / 2
    cv2.warpAffine(ground, m, (w, h), dst=out, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
