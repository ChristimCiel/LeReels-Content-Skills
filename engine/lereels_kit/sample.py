# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""A small made-up talk and a drawn speaker: for the self-test, and to show what each effect is made of."""

from __future__ import annotations

import json
import random
from pathlib import Path

import cv2
import numpy as np
import skia

from . import Problem, effects, paint
from .looks import DIRECTIONS, Look, draw_look

TALK = {  # (words, stop after them)
    "en": [
        ("Why does your coffee", ""), ("taste so bitter", "?"), ("Most people think", ""), ("hotter is better", "."), ("But the problem", ""), ("is the water", "."), ("I used to boil mine", ","), ("and it tasted awful", "."), ("Here are three steps", "."),
        ("First", ","), ("cool it to 92 degrees", "."), ("Second", ","), ("weigh 15 grams", "."), ("Third", ","), ("let it bloom", ""), ("for 30 seconds", "."), ("The bitterness is gone", "."), ("How hot is your water", "?"), ("Tell me below", "."),
    ],
    "zh": [
        ("手沖咖啡為什麼會苦", "？"), ("很多人以為", ""), ("水越燙越香", "。"), ("其實問題出在水溫", "，"), ("我以前也用滾水", "，"), ("喝起來又苦又澀", "。"), ("今天教你三個步驟", "。"),
        ("第一步", "，"), ("把水溫降到92度", "。"), ("第二步", "，"), ("粉和水一比十五", "。"), ("第三步", "，"), ("先悶蒸30秒", "。"), ("苦味就不見了", "。"), ("你平常用幾度的水", "？"), ("留言告訴我", "。"),
    ],
}  # fmt: skip
WORDS = {"en": ["water", "bitter", "coffee"], "zh": ["水溫", "手沖", "苦味"]}  # what stands in the background
EXAMPLES: dict[str, dict] = {
    "title": {"text": "Bitter coffee?\n*Not the beans*"}, "behind": {"text": "Too hot"}, "slam": {"text": "Bitter"}, "swap": {"wrong": "Hotter is better", "right": "92° is enough"}, "pile": {"words": ["bitter", "sour", "burnt"]}, "echo": {"text": "Water"},
    "typed": {"text": "why is my coffee bitter"}, "chat": {"items": [">Why is it so bitter?", "Your water is too hot"]}, "stamp": {"text": "Wrong"}, "ribbon": {"text": "Stop boiling it"}, "ticker": {"text": "Water at 92 degrees", "label": "Tip"}, "words": {"lines": ["No more", "bitterness"]},
    "quote": {"text": "Fix the water\nand the beans *speak*", "by": "my teacher"}, "list": {"items": ["Water at 92°", "The right ratio", "Let it bloom"]}, "count": {"value": "92°", "label": "water"}, "versus": {"left": "Boiling\nbitter", "right": "92°\nsweet", "win": "right"},
    "steps": {"items": [{"when": "1", "text": "cool it"}, {"when": "2", "text": "weigh it"}, {"when": "3", "text": "let it bloom"}]}, "bars": {"items": [{"text": "boiling", "value": 100, "show": "100°"}, {"text": "pour-over", "value": 92, "show": "92°", "main": True}]},
    "tag": {"text": "Bloom", "note": "a little water first"}, "icons": {"items": [{"icon": "thermometer-hot", "text": "water"}, {"icon": "coffee-bean", "text": "beans"}, {"icon": "timer", "text": "time"}]}, "photo": {"file": "photo.jpg", "caption": "my kettle"},
    "trail": {}, "outline": {}, "focus": {}, "rays": {}, "freeze": {"text": "Hold on"}, "clones": {}, "note": {"text": "that's me"}, "burst": {}, "punch": {}, "push": {}, "shake": {}, "sway": {},
    "rehook": {"text": "Step three\nis the secret"}, "closing": {"text": "Fix the water\n*no more bitter*", "ask": "Tell me yours"}, "recap": {"items": ["92°", "15 grams", "bloom"]}, "wave": {},
}  # fmt: skip


def scene(full: bool = False, seed: int = 1) -> effects.Scene:
    """A neutral scene of four seconds in which every phrase is said somewhere."""
    look = Look({**draw_look(7, "bold"), "seed": 7})
    zone = (80, 1010, 920, 230) if full else (70, 280, 940, 960)
    return effects.Scene(look, 4.0, lambda phrase: 0.4 + (sum(map(ord, phrase)) % 20) / 10, zone, (540, 780, 470), full, full, 1330, seed, dice=random.Random(seed))


def take(language: str = "en") -> tuple[dict, np.ndarray]:
    """What `listen` would have found in the talk, and its loudness."""
    from .script import draft
    from .text import is_han, units

    words, t = [], 0.3
    for text, stop in TALK[language]:
        said = units(text)
        for k, word in enumerate(said):
            long = 0.17 if is_han(word) or word.isdigit() else 0.12 + 0.045 * len(word)
            words.append({"t": word, "s": word, "a": round(t, 3), "b": round(t + long, 3), "p": stop if k == len(said) - 1 else ""})
            t += long + 0.02
        t += {"": 0.02, "，": 0.16, ",": 0.16}.get(stop, 0.34)
    lines, _ = draft(words, [], [])
    level = np.full(int((t + 0.6) * 100), -62.0, np.float32)
    for w in words:
        a, b = int(w["a"] * 100), int(w["b"] * 100)
        level[a:b] = -22 - 6 * np.abs(np.linspace(-1, 1, b - a))
    return {"words": words, "notes": [], "lines": lines, "terms": [], "seconds": len(level) / 100, "size": (1080, 1920), "faces": [[0.352, 0.27, 0.296, 0.215]], "language": language}, level


class Picture:
    """A drawn person who talks and nods a little: a stand-in for a recording."""

    def __init__(self):
        self.shown, self.last = -1, None

    def frame(self, n: int) -> np.ndarray:
        if n != self.shown:
            self.shown, self.last = n, cv2.cvtColor(self._draw(n / 30), cv2.COLOR_RGBA2RGB)
        return self.last

    @staticmethod
    def _draw(t: float) -> np.ndarray:
        sheet = paint.Sheet(1080, 1920)
        c = sheet.canvas
        fill = lambda r, g, b, a=255: skia.Paint(AntiAlias=True, Color=skia.ColorSetARGB(a, r, g, b))  # noqa: E731
        line = lambda wide, r, g, b: skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(r, g, b), Style=skia.Paint.kStroke_Style, StrokeWidth=wide, StrokeCap=skia.Paint.kRound_Cap)  # noqa: E731
        box = skia.Rect.MakeXYWH
        # a room: a wall, a window with evening light, a shelf, a plant
        c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 0), (900, 1920)], [skia.ColorSetRGB(233, 221, 203), skia.ColorSetRGB(196, 174, 150)])))
        c.drawRoundRect(box(70, 170, 250, 430), 14, 14, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([(0, 170), (0, 600)], [skia.ColorSetRGB(132, 176, 196), skia.ColorSetRGB(246, 206, 160)])))
        c.drawRect(box(188, 170, 12, 430), fill(247, 240, 228))
        c.drawRect(box(70, 372, 250, 12), fill(247, 240, 228))
        c.drawRect(box(770, 420, 310, 20), fill(142, 98, 66))
        for k, (tone, tall) in enumerate([((62, 112, 104), 150), ((214, 116, 78), 128), ((240, 232, 214), 142), ((88, 96, 138), 118)]):
            c.drawRoundRect(box(800 + k * 50, 420 - tall, 42, tall), 6, 6, fill(*tone))
        for k in range(5):
            leaf = skia.Path()
            leaf.moveTo(1035, 1240)
            a = -2.3 + k * 0.42 + 0.02 * paint.noise(t * 0.6, k + 20)
            x, y = 1035 + 330 * np.cos(a), 1240 + 330 * np.sin(a)
            leaf.quadTo((1035 + x) / 2 - 60, (1240 + y) / 2 - 30, x, y)
            leaf.quadTo((1035 + x) / 2 + 50, (1240 + y) / 2 + 50, 1035, 1240)
            c.drawPath(leaf, fill(66 + k * 8, 118 + k * 6, 92))
        dx, dy, turn = 10 * paint.noise(t * 0.8, 1), 8 * paint.noise(t * 1.3, 2), 2.4 * paint.noise(t * 0.9, 3)
        head = lambda: (c.save(), c.translate(540 + dx, 760 + dy), c.rotate(turn))  # noqa: E731
        head()
        c.drawRoundRect(box(-226, -300, 452, 520), 210, 210, fill(52, 36, 34))  # hair behind the neck
        c.restore()
        body = skia.Path()
        body.moveTo(96, 1980)
        body.cubicTo(110, 1330, 190, 1190, 430, 1130)
        body.lineTo(650, 1130)
        body.cubicTo(890, 1190, 970, 1330, 984, 1980)
        body.close()
        c.drawPath(body, fill(46, 92, 96))
        c.drawRoundRect(box(458, 930, 164, 250), 74, 74, fill(222, 166, 136))
        shirt = skia.Path()
        shirt.moveTo(420, 1122)
        shirt.lineTo(540, 1330)
        shirt.lineTo(660, 1122)
        shirt.lineTo(622, 1100)
        shirt.quadTo(540, 1190, 458, 1100)
        shirt.close()
        c.drawPath(shirt, fill(247, 241, 230))
        c.drawLine(540, 1330, 540, 1980, line(6, 34, 72, 76))
        for side in (-1, 1):
            lapel = skia.Path()
            lapel.moveTo(540 + side * 122, 1118)
            lapel.lineTo(540 + side * 214, 1260)
            lapel.lineTo(540 + side * 150, 1300)
            lapel.lineTo(540 + side * 4, 1420)
            lapel.lineTo(540, 1326)
            lapel.close()
            c.drawPath(lapel, fill(60, 112, 114))
        head()
        for side in (-1, 1):
            c.drawOval(box(side * 186 - 27, -4, 54, 84), fill(228, 174, 144))
        face = skia.Path()
        face.moveTo(-184, -60)
        face.cubicTo(-190, 90, -130, 236, 0, 238)
        face.cubicTo(130, 236, 190, 90, 184, -60)
        face.cubicTo(180, -240, -180, -240, -184, -60)
        c.drawPath(face, fill(242, 194, 164))
        hair = skia.Path()
        hair.moveTo(-206, 30)
        hair.cubicTo(-246, -290, 246, -300, 206, 30)
        hair.cubicTo(186, -70, 150, -128, 96, -150)
        hair.cubicTo(30, -96, -110, -80, -168, -92)
        hair.cubicTo(-186, -60, -196, -20, -206, 30)
        c.drawPath(hair, fill(52, 36, 34))
        shut = 0.10 if (t % 3.1) > 2.98 else 1.0
        lift = 5 * paint.noise(t * 1.7, 5)
        for side in (-1, 1):
            c.drawOval(box(side * 76 - 24, 6 - 25 * shut, 48, 50 * shut), fill(44, 32, 32))
            if shut == 1.0:
                c.drawCircle(side * 76 + 8, -4, 7, fill(255, 255, 255))
            brow = skia.Path()
            brow.moveTo(side * 76 - 38, -52 - lift)
            brow.quadTo(side * 76, -70 - lift, side * 76 + 38, -52 - lift)
            c.drawPath(brow, line(11, 66, 46, 42))
            c.drawCircle(side * 118, 84, 31, fill(238, 120, 104, 88))
        nose = skia.Path()
        nose.moveTo(-6, 34)
        nose.quadTo(-20, 74, 10, 76)
        c.drawPath(nose, line(8, 214, 152, 122))
        wide = 0.18 + 0.82 * abs(np.sin(t * 9.0)) * (0.5 + 0.5 * paint.noise(t * 2.1, 7) ** 2)
        mouth = skia.Path()
        mouth.moveTo(-56, 130)
        mouth.quadTo(0, 144, 56, 130)
        mouth.quadTo(0, 150 + 84 * wide, -56, 130)
        c.drawPath(mouth, fill(140, 44, 50))
        c.drawPath(mouth, line(7, 140, 44, 50))
        c.restore()
        return sheet.pixels


# Exclusive word ends of the captions used to draw selftest.png. Keep the rendering
# comparison on the same input when the automatic caption splitter changes.
_REFERENCE_ENDS = {
    "en": (3, 5, 7, 10, 13, 16, 19, 21, 24, 27, 28, 31, 32, 33, 35, 38, 39, 42, 43, 46, 49, 51, 53, 55, 58, 61),
    "zh": (4, 9, 16, 19, 27, 34, 41, 49, 52, 59, 62, 69, 72, 77, 83, 86, 91, 96),
}


def stage(direction: str, energy: str = "high", scale: float = 0.25, seed: int = 11, picture: bool = True, language: str = "en", *, reference: bool = False):
    """The sample talk with its automatic storyboard, ready to be drawn."""
    from . import cut
    from . import script as scripts
    from .board import Board
    from .plan import first_board
    from .stage import Stage

    known, level = take(language)
    if reference:
        words, ends = known["words"], _REFERENCE_ENDS[language]
        if ends[-1] != len(words):
            raise Problem("The sample speech no longer matches the reference captions.")
        lines, review = [], scripts.Review()
        for k, (a, b) in enumerate(zip((0, *ends[:-1]), ends), 1):
            timed = [(words[i]["t"], i) for i in range(a, b)]
            lines.append(scripts.Line([f"{k:03d}"], scripts._caption(words[a:b]), words=list(range(a, b)), timed=timed, span=(a, b)))
        known["lines"] = [{"id": line.id, "from": line.span[0], "to": line.span[1]} for line in lines]
    else:
        _, text = scripts.draft(known["words"], [], [])
        lines, review = scripts.read(text, known)
    plan = cut.build(lines, known, level, "tight", review, 1.0)
    reel = Picture() if picture else None
    raw = {**draw_look(seed, direction, [(0.6, 0.08, 60), (0.5, 0.06, 165)]), "words": WORDS[language]}
    look = Look(raw)
    layout = first_board(plan.cues, known["words"], {x["id"]: x for x in known["lines"]}, look, energy, "comment", picture, 1.0)
    if reference and language == "en":
        # Like _REFERENCE_ENDS, retain the recorded line wrap for the renderer
        # comparison only. A change to the actual question must still fail.
        ending = next(effect for effect in layout["scenes"][-1]["effects"] if effect.get("use") == "closing")
        recorded = "How hot is\nyour water?"
        if ending["text"].split() != recorded.split():
            raise Problem("The closing question no longer matches the reference recording.")
        ending["text"] = recorded
    board = Board(layout, plan.cues, plan.seconds, look, Path("."), picture)
    return Stage(known, plan, board, look, reel, level, scale)


# ---------------------------------------------------------------- does this computer draw the same?

KNOWN = Path(__file__).with_name("selftest.png")
_WIDE, _TALL = 54, 96


def selftest() -> int:
    """Draw the sample in every direction, small, and compare the pictures with the released ones."""
    tiles = []
    for direction in DIRECTIONS:
        for language, moments in (("en", 4), ("zh", 2)):
            s = stage(direction, language=language, reference=True)
            for t in np.linspace(0.8, s.plan.seconds - 0.5, moments):
                frame = cv2.cvtColor(s.draw(int(t * 30)), cv2.COLOR_RGBA2RGB)
                tiles.append(cv2.resize(frame, (_WIDE, _TALL), interpolation=cv2.INTER_AREA))
    sheet = np.vstack([np.hstack(tiles[k : k + 6]) for k in range(0, len(tiles), 6)])
    if not KNOWN.is_file():
        cv2.imwrite(str(KNOWN), cv2.cvtColor(sheet, cv2.COLOR_RGB2BGR))
        print(f"recorded {len(tiles)} pictures")
        return 0
    before = cv2.cvtColor(cv2.imread(str(KNOWN)), cv2.COLOR_BGR2RGB)
    if before.shape != sheet.shape:
        raise Problem("The recorded pictures belong to another version. Delete selftest.png and run this again.")
    apart = np.abs(before.astype(np.int16) - sheet.astype(np.int16)).mean(axis=2)
    same = sum(float(apart[r * _TALL : (r + 1) * _TALL, k * _WIDE : (k + 1) * _WIDE].mean()) < 1.5 for r in range(len(DIRECTIONS)) for k in range(6))
    print(f"{same} of {len(tiles)} pictures look like those of the released version")
    if same < len(tiles):
        print("Look at a preview before you trust this computer's result.")
    return 0 if same == len(tiles) else 1


__all__ = ["EXAMPLES", "json", "scene", "selftest", "stage", "take", "Picture"]
