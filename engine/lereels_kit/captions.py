# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Captions: one short line at a time, set in the way this video's look asks for."""

from __future__ import annotations

import math

import skia

from . import paint
from .color import contrast, mix
from .cut import Cue
from .layers import Words, _c4, _draw_char
from .looks import Look
from .paint import WIDTH, clamp, ease
from .text import is_han

ROOM = 920  # pixels a caption may be wide
MODES = "plain fade pop scale word karaoke box band bar inverse sticker outline comic glow typed pixelbox glass strip marker".split()


class Caption:
    """One caption, laid out once and then drawn at any moment."""

    def __init__(self, cue: Cue, look: Look, seed: int, mode: str | None = None):
        spec = look.raw["caption"]
        self.cue, self.look, self.mode = cue, look, mode or spec.get("mode", "plain")
        if self.mode not in MODES:
            self.mode = "plain"
        text = cue.text
        grow = 1.28 if self.mode in ("scale", "comic", "outline") and "*" in text and cue.strong and len(cue.strong) < len(cue.units) else 1.0
        style = look.type("caption", float(spec.get("size", 108)))
        for _ in range(12):
            self.words = Words(text, style, "center", 1.12, style.at(style.size * grow))
            if self.words.wide <= ROOM:
                break
            style = style.at(max(40.0, math.floor(style.size * min(0.96, ROOM / self.words.wide))))
        self.size, self.fat = style.size, style.bold * style.size
        self.turn = (paint.rand(seed * 1.3) - 0.5) * {"sticker": 5, "comic": 6, "strip": 3}.get(self.mode, 0)
        self.said = self._moments()
        self.strong = spec.get("strong", "spark")

    def _moments(self) -> list[float]:
        """When each character is spoken."""
        chars, found, at = self.words.chars, [], 0
        plain = self.cue.text.replace("*", "").replace("\n", " ")
        k = 0
        spans = []
        for unit, t in self.cue.units:
            where = plain.find(unit, at)
            if where < 0:
                continue
            spans.append((where, where + len(unit), t))
            at = where + len(unit)
        place = [j for j, ch in enumerate(plain) if ch != " "]
        for j in range(len(chars)):
            pos = place[j] if j < len(place) else 0
            while k + 1 < len(spans) and pos >= spans[k + 1][0]:
                k += 1
            found.append(spans[k][2] if spans else self.cue.t0)
        return found

    # ------------------------------------------------------------ drawing

    def draw(self, canvas: skia.Canvas, t: float, y: float, over: bool, x: float = WIDTH / 2, split: bool = False) -> None:
        """Paint the caption at second t of the video. `over` says that it lies on the picture, not on a plain ground,
        and `split` that it lies half on one and half on the other."""
        age, left = t - self.cue.t0, self.cue.t1 - t
        if age < 0 or left < 0:
            return
        canvas.save()
        canvas.translate(x, y)
        if self.turn:
            canvas.rotate(self.turn)
        if split and self.mode in ("plain", "fade", "word", "karaoke", "box", "glow", "scale"):
            x0, y0, x1, y1 = self._box(self.size * 0.26, self.size * 0.12)
            r = min(self.look.radius, self.size * 0.4)
            canvas.drawRoundRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), r, r, self._brush_flat("black", 0.66))
        getattr(self, f"as_{self.mode}")(canvas, t, age, over)
        canvas.restore()

    def _brush(self, name: str, a: float = 1.0) -> skia.Paint:
        brush = skia.Paint(AntiAlias=True, Color=_c4(self.look.colors[name], a))
        if self.fat:
            brush.setStyle(skia.Paint.kStrokeAndFill_Style)
            brush.setStrokeWidth(self.fat)
            brush.setStrokeJoin(skia.Paint.kRound_Join)
        return brush

    def _rim(self, name: str, wide: float, a: float = 1.0, blur: float = 0.0) -> skia.Paint:
        brush = skia.Paint(AntiAlias=True, Color=_c4(self.look.colors[name], a), Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=wide + self.fat, StrokeJoin=skia.Paint.kRound_Join)
        if blur:
            brush.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
        return brush

    def _all(self, canvas: skia.Canvas, brush: skia.Paint, strong: skia.Paint | None = None, dx: float = 0, dy: float = 0) -> None:
        if dx or dy:
            canvas.save()
            canvas.translate(dx, dy)
        for c in self.words.chars:
            _draw_char(canvas, c, strong if strong is not None and c.strong else brush)
        if dx or dy:
            canvas.restore()

    def _shade(self, canvas: skia.Canvas, over: bool, a: float = 1.0) -> None:
        """What keeps light letters readable on any picture: a soft dark edge."""
        if over:
            self._all(canvas, self._rim("black", self.size * 0.15, 0.46 * a, 13), dy=4)
            self._all(canvas, self._rim("black", self.size * 0.10, 0.74 * a))

    def _colors(self, over: bool) -> tuple[str, str]:
        return ("lit", self.strong if contrast(self.look.colors[self.strong], (0, 0, 0)) > 7 else "spark") if over else ("ink", "accent" if _clear(self.look, "accent", "ground") else "ink")

    def _bright(self, edge: str, names: tuple[str, ...]) -> str | None:
        """The first of these colours that stands out against the edge around the letters."""
        return next((n for n in names if contrast(self.look.colors[n], self.look.colors[edge]) >= 4.5), None)

    def _scale(self, canvas: skia.Canvas, s: float) -> None:
        canvas.scale(max(s, 0.01), max(s, 0.01))

    def _box(self, pad_x: float, pad_y: float) -> tuple[float, float, float, float]:
        x0, x1 = -self.words.wide / 2, self.words.wide / 2
        base = self.words.chars[0].y if self.words.chars else 0
        return x0 - pad_x, base - self.size * 0.86 - pad_y, x1 + pad_x, base + self.size * 0.10 + pad_y

    # ------------------------------------------------------------ the ways to set a caption

    def as_plain(self, canvas, t, age, over):
        a = 1.0 if self.look.raw["caption"].get("still") else ease("out", age / 0.12)
        canvas.translate(0, (1 - a) * 14)
        ink, strong = self._colors(over)
        self._shade(canvas, over, a)
        self._all(canvas, self._brush(ink, a), self._brush(strong, a))

    def as_fade(self, canvas, t, age, over):
        a = ease("out", age / 0.22)
        ink, strong = self._colors(over)
        self._shade(canvas, over, a)
        brush, bold = self._brush(ink, a), self._brush(strong, a)
        if a < 0.98:
            for b in (brush, bold):
                b.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 0.5 + 9 * (1 - a)))
        self._all(canvas, brush, bold)

    def as_pop(self, canvas, t, age, over):
        self._scale(canvas, 0.78 + 0.22 * ease("back", age / 0.17))
        ink, strong = self._colors(over)
        if over:
            self._all(canvas, self._rim("black", self.size * 0.15), dy=4)
        self._all(canvas, self._brush(ink), self._brush(strong))

    def as_scale(self, canvas, t, age, over):
        ink, strong = self._colors(over)
        chars, moves = self.words.chars, []
        for group in self._groups():
            latin = not is_han(chars[group[0]].glyph.text)  # a word in letters grows as a whole, Chinese characters one by one
            for part in [group] if latin else [[j] for j in group]:
                first, last = chars[part[0]], chars[part[-1]]
                loud, since = any(chars[j].strong for j in part), t - self.said[part[0]] + 0.05
                u = ease("back", since / 0.16) if loud and since >= 0 else 1.0  # it hits the moment it is said, not before
                left, right, grow = first.x, last.x + last.glyph.wide, 0.35
                mx, my = (left + right) / 2, first.y - first.tall * 0.36
                if latin and len(chars) > len(part):  # away from the words next to it, and never off the screen
                    before, after = part[0] > 0, part[-1] + 1 < len(chars)
                    mx = mx if before and after else left if before else right
                    grow = 0.12 if before and after else min(grow, max(0.0, WIDTH / 2 - 30 - (right if before else -left)) / max(right - left, 1))
                moves.append((part, mx, my, 1 + grow * (1 - u)))
        for edge in (True, False) if over else (False,):  # first every outline, then every letter
            rim = self._rim("black", self.size * 0.12) if edge else None
            for part, mx, my, s in moves:
                canvas.save()
                canvas.translate(mx, my + (4 if edge else 0))
                canvas.scale(s, s)
                canvas.translate(-mx, -my)
                for j in part:
                    _draw_char(canvas, chars[j], rim or self._brush(strong if chars[j].strong else ink))
                canvas.restore()

    def as_word(self, canvas, t, age, over):
        ink, strong = self._colors(over)
        self._shade(canvas, over)
        now = self._active(t)
        for j, c in enumerate(self.words.chars):
            on = j in now
            canvas.save()
            if on:
                u = ease("back", (t - self.said[j] + 0.04) / 0.14)
                canvas.translate(0, -7 * u)
            _draw_char(canvas, c, self._brush(strong if on or c.strong else ink))
            canvas.restore()

    def as_karaoke(self, canvas, t, age, over):
        ink, strong = self._colors(over)
        self._shade(canvas, over)
        for c, said in zip(self.words.chars, self.said):
            u = clamp((t - said + 0.05) / 0.14)
            _draw_char(canvas, c, self._brush(strong if c.strong else ink, 0.42 + 0.58 * u))

    def _active(self, t: float) -> set[int]:
        """The word being spoken: the characters around the latest one."""
        last = max((j for j, s in enumerate(self.said) if s - 0.04 <= t), default=0)
        words = self._groups()
        return set(next((w for w in words if last in w), [last]))

    def _groups(self) -> list[list[int]]:
        if not hasattr(self, "_split"):
            from .script import word_spans

            plain = self.cue.text.replace("*", "").replace("\n", " ")
            place = [j for j, ch in enumerate(plain) if ch != " "]  # the letters are laid out without the spaces between them
            groups = [[k for k, j in enumerate(place) if a <= j < b] for a, b in word_spans(plain)]
            self._split = [g for g in groups if g and g[-1] < len(self.words.chars)] or [list(range(len(self.words.chars)))]
        return self._split

    def as_box(self, canvas, t, age, over):
        ink, _ = self._colors(over)
        groups, last = self._groups(), max((j for j, s in enumerate(self.said) if s - 0.04 <= t), default=0)
        k = next((i for i, w in enumerate(groups) if last in w), 0)
        chars, pad = self.words.chars, self.size * 0.11

        def span(g):
            return chars[g[0]].x - pad, chars[g[-1]].x + chars[g[-1]].glyph.wide + pad

        x0, x1 = span(groups[k])
        u = ease("expo", (t - self.said[groups[k][0]] + 0.04) / 0.16)
        if k:
            a0, a1 = span(groups[k - 1])
            x0, x1 = a0 + (x0 - a0) * u, a1 + (x1 - a1) * u
        else:
            m = (x0 + x1) / 2
            x0, x1 = m + (x0 - m) * u, m + (x1 - m) * u
        self._shade(canvas, over)
        y = chars[0].y
        r = min(self.look.radius, self.size * 0.3)
        canvas.drawRoundRect(skia.Rect.MakeLTRB(x0, y - self.size * 0.95, x1, y + self.size * 0.19), r, r, self._brush_flat("accent"))
        for j, c in enumerate(chars):
            on = j in groups[k]
            _draw_char(canvas, c, self._brush("onaccent" if on else self._colors(over)[1] if c.strong and over else ink))

    def _brush_flat(self, name: str, a: float = 1.0) -> skia.Paint:
        return skia.Paint(AntiAlias=True, Color=_c4(self.look.colors[name], a))

    def as_band(self, canvas, t, age, over):
        fill = "accent" if self.look["direction"] in ("news", "bold", "retro") else "card"
        text = self.look.on(fill)
        u = ease("expo", age / 0.2)
        x0, y0, x1, y1 = self._box(self.size * 0.34, self.size * 0.16)
        self._plate(canvas, (x0, y0, x0 + (x1 - x0) * u, y1), fill)
        canvas.save()
        canvas.clipRect(skia.Rect.MakeLTRB(x0, y0 - 40, x0 + (x1 - x0) * u, y1 + 40))
        self._all(canvas, self._brush(text), self._brush("mark" if fill == "card" else "accent2" if _clear(self.look, "accent2", "accent") else text))
        canvas.restore()

    def _plate(self, canvas, box, fill) -> None:
        r = min(self.look.radius, (box[3] - box[1]) / 2)
        if self.look.skin in ("block", "bar", "line", "film", "hud", "soft"):
            canvas.drawRoundRect(skia.Rect.MakeLTRB(*box).makeOffset(0, 8), r, r, skia.Paint(AntiAlias=True, Color=_c4((0, 0, 0), 0.22), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 10)))
            canvas.drawRoundRect(skia.Rect.MakeLTRB(*box), r, r, self._brush_flat(fill))
        else:
            self.look.panel(canvas, box, fill, 7, r)

    def as_bar(self, canvas, t, age, over):
        u = ease("expo", age / 0.22)
        x0, y0, x1, y1 = self._box(self.size * 0.40, self.size * 0.18)
        wide = x0 + (x1 - x0) * u
        canvas.drawRect(skia.Rect.MakeLTRB(x0, y0, wide, y1), self._brush_flat("card", 0.97))
        canvas.drawRect(skia.Rect.MakeLTRB(x0 - 16, y0, x0 + 4, y1), self._brush_flat("accent"))
        canvas.save()
        canvas.clipRect(skia.Rect.MakeLTRB(x0, y0, wide, y1))
        self._all(canvas, self._brush("type"), self._brush("mark"))
        canvas.restore()

    def as_inverse(self, canvas, t, age, over):
        u = ease("expo", age / 0.2)
        x0, y0, x1, y1 = self._box(self.size * 0.22, self.size * 0.10)
        canvas.drawRect(skia.Rect.MakeLTRB(x0, y0, x0 + (x1 - x0) * u, y1), self._brush_flat("card" if over else "ink"))
        canvas.save()
        canvas.clipRect(skia.Rect.MakeLTRB(x0, y0, x0 + (x1 - x0) * u, y1))
        self._all(canvas, self._brush("type" if over else "ground"), self._brush("mark" if over else "ground"))
        canvas.restore()

    def as_sticker(self, canvas, t, age, over):
        self._scale(canvas, 0.7 + 0.3 * ease("back", age / 0.2))
        edge = self.size * 0.24
        self._all(canvas, self._rim("black", edge, 0.30, 8), dy=9)
        self._all(canvas, self._rim("white", edge))
        dark = self.look.colors["ink"] if sum(self.look.colors["ink"]) < 330 else self.look.colors["black"]
        brush = self._brush("black")
        brush.setColor(_c4(dark, 1))
        self._all(canvas, brush, self._brush(next((n for n in ("mark", "accent", "accent2", "accent3") if _clear(self.look, n, "white")), "black")))

    def as_outline(self, canvas, t, age, over):
        canvas.translate(0, (1 - ease("expo", age / 0.2)) * 40)
        text = "lit" if over else "card"
        edge = "shade" if over else "ink" if contrast(self.look.colors["ink"], self.look.colors["card"]) >= 4.5 else "black"
        if contrast(self.look.colors[edge], self.look.colors[text]) < 4.5:
            text = "white"
        self._all(canvas, self._rim("accent3", self.size * 0.14), dx=6, dy=9)
        self._all(canvas, self._rim(edge, self.size * 0.14))
        self._all(canvas, self._brush(text), self._brush(self._bright(edge, ("accent2", "accent", "accent3")) or text))

    def as_comic(self, canvas, t, age, over):
        self._scale(canvas, 1 + 0.5 * (1 - ease("snap", age / 0.16)))
        side = self.look["light"]
        self._all(canvas, self._rim("black", self.size * 0.19), dx=7 * side, dy=9)
        self._all(canvas, self._rim("black", self.size * 0.19))
        self._all(canvas, self._brush("white"), self._brush(self._bright("black", ("accent3", "accent2", "accent")) or "spark"))

    def as_glow(self, canvas, t, age, over):
        flick = 1.0 if age > 0.2 else 0.35 + 0.65 * (math.floor(age * 26) % 2)
        tone = self.look.colors["accent"]
        if over:  # light only glows in the dark
            self._all(canvas, self._rim("black", self.size * 0.42, 0.80, 15))
        for blur, a in ((20, 0.55), (8, 0.8)) if over else ((20, 0.75), (8, 0.9)):
            brush = skia.Paint(AntiAlias=True, Color=_c4(tone, a * flick), Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=6 + self.fat, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
            self._all(canvas, brush)
        core = self._brush("white", flick)
        core.setColor(_c4(mix(tone, (255, 255, 255), 0.82), flick))
        self._all(canvas, core, self._brush("accent2", flick))

    def as_typed(self, canvas, t, age, over):
        ink, strong = self._colors(over)
        shown = [(c, s) for c, s in zip(self.words.chars, self.said) if s - 0.05 <= t]
        x0, y0, x1, y1 = self._box(self.size * 0.26, self.size * 0.14)
        if over:
            canvas.drawRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), self._brush_flat("black", 0.62))
        for c, _ in shown:
            _draw_char(canvas, c, self._brush(strong if c.strong else ink))
        end = shown[-1][0].x + shown[-1][0].glyph.wide if shown else -self.words.wide / 2
        if (age * 3) % 1 < 0.6:
            y = self.words.chars[0].y if self.words.chars else 0
            canvas.drawRect(skia.Rect.MakeXYWH(end + self.size * 0.07, y - self.size * 0.80, self.size * 0.11, self.size * 0.86), self._brush_flat(strong if over else "accent"))

    def as_pixelbox(self, canvas, t, age, over):
        x0, y0, x1, y1 = self._box(self.size * 0.40, self.size * 0.24)
        self.look.panel(canvas, (x0, y0, x1, y1), "card", 3)
        for c, s in zip(self.words.chars, self.said):
            if s - 0.05 <= t:
                _draw_char(canvas, c, self._brush(next((n for n in ("accent2", "mark") if _clear(self.look, n, "card")), "type") if c.strong else "type"))
        if (age * 2.4) % 1 < 0.5:
            mark = paint.polygon(3, 15, 90)
            mark.offset(x1 - 34, y1 - 24)
            canvas.drawPath(mark, self._brush_flat("accent2"))

    def as_glass(self, canvas, t, age, over):
        a = ease("out", age / 0.16)
        self._scale(canvas, 0.94 + 0.06 * a)
        x0, y0, x1, y1 = self._box(self.size * 0.42, self.size * 0.20)
        self.look.panel(canvas, (x0, y0, x1, y1), "card", 3, (y1 - y0) / 2)
        if over:
            canvas.drawRoundRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), (y1 - y0) / 2, (y1 - y0) / 2, self._brush_flat("black", 0.36))
        self._all(canvas, self._brush("white"), self._brush("spark"))

    def as_strip(self, canvas, t, age, over):
        u = ease("back", age / 0.24)
        canvas.rotate((1 - u) * -5)
        x0, y0, x1, y1 = self._box(self.size * 0.34, self.size * 0.16)
        self.look.panel(canvas, (x0, y0, x1, y1), "card", int(self.cue.t0 * 10), 0)
        self._all(canvas, self._brush("type"), self._brush("mark"))

    def as_marker(self, canvas, t, age, over):
        chars = self.words.chars
        if not chars:
            return
        only = any(c.strong for c in chars)
        x0, y0, x1, y1 = self._box(self.size * 0.16, 0)
        first = next((j for j, c in enumerate(chars) if c.strong), 0)
        last = max((j for j, c in enumerate(chars) if c.strong), default=len(chars) - 1)
        a, b = (chars[first].x - 10, chars[last].x + chars[last].glyph.wide + 10) if only and not over else (x0, x1)
        u = ease("inout", (t - self.said[first] + 0.06) / 0.28) if only and not over else ease("inout", age / 0.24)
        path = paint.polyline([[a, chars[0].y - self.size * 0.36], [(a + b) / 2, chars[0].y - self.size * 0.41], [b, chars[0].y - self.size * 0.35]], True)
        brush = skia.Paint(AntiAlias=True, Color=_c4(self.look.colors["accent2"], 0.96 if over else 0.85), Style=skia.Paint.kStroke_Style, StrokeWidth=self.size * (1.16 if over else 0.92))
        canvas.save()
        canvas.clipRect(skia.Rect.MakeLTRB(a - 12, -400, a - 12 + (b - a + 24) * u, 400))
        canvas.drawPath(path, brush)
        canvas.restore()
        reach = skia.Rect.MakeLTRB(a - 12, -400, a - 12 + (b - a + 24) * max(u, 0.05), 400)
        if over:
            canvas.clipRect(reach)
            return self._all(canvas, self._brush("black"), self._brush("mark" if _clear(self.look, "mark", "accent2") else "black"))
        self._all(canvas, self._brush("ink"))
        if contrast(self.look.colors["ink"], self.look.colors["accent2"]) < 4.5:  # light letters would drown in a light marker
            canvas.save()
            canvas.clipRect(reach, skia.ClipOp.kIntersect, True)
            canvas.drawPath(path, brush)
            self._all(canvas, self._brush(self.look.on("accent2")))
            canvas.restore()


def _clear(look: Look, a: str, b: str) -> bool:
    return contrast(look.colors[a], look.colors[b]) >= 3.0
