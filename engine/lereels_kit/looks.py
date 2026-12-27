# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Looks: a new one for every video. A look is drawn from an art direction, a seed and the colours of the recording,
so two people practically never get the same one. The result is a plain dictionary that a person or an AI may edit."""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

import numpy as np
import skia

from . import Problem, paint
from .color import RGB, contrast, from_hex, lab, lch, mix, oklch, readable, to_hex
from .paint import Type

# For every direction: what it offers. A draw picks one entry of each list, then varies colours, sizes and angles.
# Its name and its description are in languages.py, because a person reads them.
#   title / caption fonts: (font, Latin font, extra weight, tracking, slant)
DIRECTIONS: dict[str, dict] = {
    "bold": {
        "feel": "bold",
        "title": [("sans", "Anton", 0, -0.02, 0), ("sans", "ArchivoBlack", 0, -0.02, 0), ("sans", "Placard", 0, -0.02, 0), ("sans", "Anton", 0, -0.02, 0.12)],
        "caption": [("sans", "ArchivoBlack", 0, 0, 0), ("sans", "Anton", 0, 0, 0)],
        "skin": ["block"], "radius": (0, 6), "shadow": ["none", "hard"],
        "enter": ["slam", "left", "unmask", "stretch"], "tempo": (0.8, 1.0),
        "cuts": ["whip", "blocks", "push", "zoom"], "captions": ["box", "pop", "scale", "band"],
        "ground": ["flat", "stripes", "letters", "split"], "shots": ["full", "cutout", "top", "close", "side"],
        "texture": [{}, {"grain": 0.05}], "grade": ["crisp", "plain", "punch"], "sounds": "punch", "mark": "block",
    },
    "sticker": {
        "feel": "bold",
        "title": [("round", "Fredoka", 0, 0, 0), ("round", "Candy", 0, 0, 0), ("sans", "Diner", 0, 0, 0), ("marker", "Fredoka", 0.035, 0, 0)],
        "caption": [("round", "Fredoka", 0, 0.01, 0), ("sans", "Candy", 0, 0.01, 0)],
        "skin": ["sticker"], "radius": (30, 56), "shadow": ["soft", "lift"],
        "enter": ["pop", "spin", "swing", "drop"], "tempo": (0.9, 1.15),
        "cuts": ["iris", "push", "drop", "whip"], "captions": ["sticker", "pop", "word"],
        "ground": ["dots", "blobs", "checker", "rays", "confetti"], "shots": ["cutout", "full", "card", "corner", "cutout"],
        "texture": [{}], "grade": ["bright", "plain"], "sounds": "pop", "mark": "marker",
    },
    "comic": {
        "feel": "bold",
        "title": [("marker", "Bangers", 0.02, 0, 0.1), ("round", "Bangers", 0, 0, 0.10), ("sans", "Bangers", 0, 0, 0.12)],
        "caption": [("marker", "Bangers", 0.03, 0.01, 0), ("sans", "Bangers", 0, 0, 0.06)],
        "skin": ["comic"], "radius": (0, 14), "shadow": ["hard"],
        "enter": ["slam", "pop", "stamp"], "tempo": (0.75, 0.95),
        "cuts": ["zoom", "flash", "blocks", "whip"], "captions": ["comic", "pop", "scale"],
        "ground": ["halftone", "rays", "speed"], "shots": ["full", "cutout", "close", "card"],
        "texture": [{"halftone": 0.10}, {}], "grade": ["punch", "crisp"], "sounds": "punch", "mark": "marker",
    },
    "neon": {
        "feel": "tech",
        "title": [("round", "Diner", 0, 0.02, 0), ("sans", "Diner", 0, 0.02, 0), ("marker", "Unbounded", 0.02, 0.02, 0)],
        "caption": [("round", "Diner", 0, 0.01, 0), ("sans", "SpaceGrotesk", 0, 0.01, 0)],
        "skin": ["neon"], "radius": (18, 44), "shadow": ["glow"],
        "enter": ["glitch", "blur", "draw", "fade"], "tempo": (0.9, 1.2),
        "cuts": ["flash", "glitch", "zoom", "ink"], "captions": ["glow", "word", "karaoke"],
        "ground": ["mesh", "grid", "rings"], "shots": ["full", "cutout", "card", "close"],
        "texture": [{"grain": 0.05, "vignette": 0.45}, {"scan": 0.06, "vignette": 0.4}], "grade": ["night", "violet"], "sounds": "tech", "mark": "neon",
    },
    "cinema": {
        "feel": "story",
        "title": [("serif", "Salon", 0, 0.08, 0), ("serif", "DMSerifDisplay", 0, 0.12, 0), ("note", "Salon", 0.02, 0.14, 0), ("sans", "BebasNeue", 0, 0.18, 0)],
        "caption": [("serif", "Salon", 0, 0.05, 0), ("note", "SpaceGrotesk", 0.012, 0.05, 0)],
        "skin": ["film"], "radius": (0, 4), "shadow": ["soft"],
        "enter": ["blur", "fade", "unmask"], "tempo": (1.25, 1.6),
        "cuts": ["dip", "leak", "ink", "cut"], "captions": ["plain", "fade", "karaoke"],
        "ground": ["mesh", "flat", "smoke"], "shots": ["full", "full", "close", "card", "none"],
        "texture": [{"grain": 0.09, "vignette": 0.4, "bars": 0.055}, {"grain": 0.08, "vignette": 0.5, "leak": 0.35}], "grade": ["teal", "amber", "faded", "mono"], "sounds": "film", "mark": "pencil",
    },
    "clean": {
        "feel": "clean",
        "title": [("sans", "SpaceGrotesk", 0, -0.01, 0), ("sans", "Syne", 0, -0.01, 0), ("round", "Fredoka", 0, 0, 0)],
        "caption": [("sans", "SpaceGrotesk", 0, 0, 0), ("note", "SpaceGrotesk", 0.02, 0.01, 0)],
        "skin": ["soft", "line"], "radius": (18, 44), "shadow": ["lift", "soft"],
        "enter": ["rise", "left", "fade", "widen"], "tempo": (0.95, 1.2),
        "cuts": ["push", "wipe", "cut", "iris"], "captions": ["band", "plain", "word", "box"],
        "ground": ["flat", "grid", "dots", "mesh"], "shots": ["full", "card", "top", "corner", "side"],
        "texture": [{}], "grade": ["plain", "bright"], "sounds": "soft", "mark": "block",
    },
    "glass": {
        "feel": "clean",
        "title": [("sans", "Syne", 0, 0, 0), ("sans", "Unbounded", 0, 0, 0), ("round", "Fredoka", 0, 0, 0)],
        "caption": [("sans", "Syne", 0, 0, 0), ("round", "Fredoka", 0, 0, 0)],
        "skin": ["glass"], "radius": (32, 64), "shadow": ["soft"],
        "enter": ["blur", "rise", "pop"], "tempo": (1.0, 1.25),
        "cuts": ["zoom", "push", "ink", "iris"], "captions": ["glass", "word", "plain"],
        "ground": ["blurred", "mesh", "bubbles"], "shots": ["full", "card", "close", "corner"],
        "texture": [{}, {"grain": 0.03}], "grade": ["bright", "plain", "violet"], "sounds": "soft", "mark": "block",
    },
    "pixel": {
        "feel": "tech",
        "title": [("pixel", "Arcade", 0.02, 0, 0)],
        "caption": [("pixel", "Arcade", 0.015, 0, 0)],
        "skin": ["pixel"], "radius": (0, 0), "shadow": ["hard"],
        "enter": ["type", "pop", "glitch"], "tempo": (0.9, 1.1),
        "cuts": ["mosaic", "blocks", "flash"], "captions": ["typed", "pixelbox"],
        "ground": ["pixels", "checker", "stars"], "shots": ["card", "full", "corner", "cutout"],
        "texture": [{"scan": 0.10}, {}], "grade": ["punch", "crisp"], "sounds": "arcade", "mark": "block", "stepped": True,
    },
    "hud": {
        "feel": "tech",
        "title": [("sans", "Cockpit", 0, 0.03, 0), ("note", "JetBrainsMono", 0.02, 0.04, 0), ("sans", "JetBrainsMono", 0, 0.02, 0)],
        "caption": [("sans", "JetBrainsMono", 0, 0.02, 0), ("note", "JetBrainsMono", 0.02, 0.03, 0)],
        "skin": ["hud"], "radius": (0, 8), "shadow": ["glow", "none"],
        "enter": ["type", "glitch", "wipe", "stretch"], "tempo": (0.8, 1.0),
        "cuts": ["glitch", "wipe", "flash", "blocks"], "captions": ["typed", "band", "word"],
        "ground": ["grid", "radar", "stars"], "shots": ["full", "card", "corner", "close", "top"],
        "texture": [{"scan": 0.08, "vignette": 0.35}, {"grain": 0.05, "vignette": 0.3}], "grade": ["cold", "night"], "sounds": "tech", "mark": "block",
    },
    "note": {
        "feel": "story",
        "title": [("hand", "PatrickHand", 0.045, 0, 0), ("marker", "CaveatBrush", 0.01, 0, 0), ("round", "PatrickHand", 0, 0, 0)],
        "caption": [("hand", "PatrickHand", 0.045, 0.01, 0), ("marker", "PatrickHand", 0.018, 0, 0)],
        "skin": ["paper"], "radius": (0, 8), "shadow": ["lift", "soft"],
        "enter": ["swing", "drop", "wipe", "stamp"], "tempo": (1.0, 1.2),
        "cuts": ["page", "push", "drop", "cut"], "captions": ["strip", "marker", "pop"],
        "ground": ["paper", "lined", "board", "kraft"], "shots": ["card", "full", "cutout", "corner", "top"],
        "texture": [{"grain": 0.04}], "grade": ["warm", "plain", "faded"], "sounds": "paper", "mark": "pencil",
    },
    "retro": {
        "feel": "story",
        "title": [("round", "Diner", 0, 0, 0), ("sans", "BebasNeue", 0, 0.03, 0), ("serif", "DMSerifDisplay", 0, 0, 0)],
        "caption": [("round", "Diner", 0, 0.01, 0), ("sans", "Diner", 0, 0, 0)],
        "skin": ["retro"], "radius": (16, 40), "shadow": ["hard", "soft"],
        "enter": ["unmask", "stretch", "pop", "left"], "tempo": (1.0, 1.2),
        "cuts": ["wipe", "iris", "push", "leak"], "captions": ["outline", "band", "pop"],
        "ground": ["rays", "waves", "stripes", "sun"], "shots": ["card", "full", "cutout", "top"],
        "texture": [{"grain": 0.08}, {"grain": 0.06, "leak": 0.25}], "grade": ["amber", "faded", "warm"], "sounds": "film", "mark": "marker",
    },
    "news": {
        "feel": "clean",
        "title": [("sans", "ArchivoBlack", 0, 0, 0), ("sans", "BebasNeue", 0, 0.01, 0), ("sans", "Anton", 0, 0, 0.1)],
        "caption": [("sans", "ArchivoBlack", 0, 0, 0)],
        "skin": ["bar"], "radius": (0, 10), "shadow": ["soft", "none"],
        "enter": ["wipe", "left", "unmask", "widen"], "tempo": (0.8, 1.0),
        "cuts": ["wipe", "blocks", "whip", "flash"], "captions": ["band", "box", "bar"],
        "ground": ["stripes", "grid", "split", "globe"], "shots": ["full", "top", "card", "side", "corner"],
        "texture": [{}], "grade": ["crisp", "plain"], "sounds": "punch", "mark": "block",
    },
    "poster": {
        "feel": "clean",
        "title": [("sans", "Unbounded", 0, -0.03, 0), ("sans", "Syne", 0, -0.02, 0), ("sans", "BebasNeue", 0, -0.02, 0)],
        "caption": [("sans", "Syne", 0, 0, 0), ("sans", "SpaceGrotesk", 0, 0, 0)],
        "skin": ["block", "line"], "radius": (0, 0), "shadow": ["none"],
        "enter": ["unmask", "stretch", "left", "wipe"], "tempo": (0.9, 1.1),
        "cuts": ["push", "blocks", "wipe", "cut"], "captions": ["inverse", "scale", "plain"],
        "ground": ["split", "flat", "circles", "letters"], "shots": ["side", "full", "cutout", "top", "close"],
        "texture": [{"grain": 0.05}, {}], "grade": ["mono", "crisp", "plain"], "sounds": "punch", "mark": "block",
    },
    "editorial": {
        "feel": "story",
        "title": [("serif", "Salon", 0, 0.01, 0), ("serif", "DMSerifDisplay", 0, 0.03, 0), ("note", "DMSerifDisplay", 0.016, 0.06, 0)],
        "caption": [("serif", "Salon", 0, 0.02, 0)],
        "skin": ["line"], "radius": (0, 0), "shadow": ["none", "soft"],
        "enter": ["unmask", "fade", "wipe"], "tempo": (1.1, 1.4),
        "cuts": ["wipe", "dip", "push", "cut"], "captions": ["plain", "marker", "karaoke"],
        "ground": ["paper", "flat", "circles"], "shots": ["card", "full", "side", "none"],
        "texture": [{"grain": 0.04}], "grade": ["warm", "faded", "plain"], "sounds": "paper", "mark": "pencil",
    },
}  # fmt: skip
# How a video opens: (shot, style of the title, what goes with it). The first second decides, so this is where looks differ most.
OPENINGS: dict[str, list[tuple[str, str, str]]] = {
    "bold": [("full", "block", "punch"), ("full", "stack", "trail"), ("cutout", "lower", "behind"), ("full", "lower", "rays"), ("full", "cards", "shake"), ("top", "stack", "shake"), ("full", "tiles", "punch"), ("side", "stack", "shake")],
    "sticker": [("cutout", "tiles", "burst"), ("full", "tiles", "outline"), ("full", "bars", "trail"), ("cutout", "stack", "burst"), ("top", "tiles", "burst"), ("full", "couplet", "burst")],
    "comic": [("cutout", "stack", "shake"), ("full", "stack", "rays"), ("full", "bars", "shake"), ("full", "lower", "rays"), ("full", "cards", "shake"), ("cutout", "tiles", "burst"), ("full", "block", "outline")],
    "neon": [("full", "stack", "focus"), ("cutout", "stack", "rays"), ("full", "couplet", "focus"), ("full", "contrast", "trail"), ("full", "draw", "focus")],
    "cinema": [("full", "couplet", "push"), ("full", "contrast", "push"), ("full", "cards", "push"), ("full", "lower", "push"), ("top", "contrast", "push")],
    "clean": [("full", "contrast", "push"), ("top", "stack", "push"), ("side", "stack", "push"), ("full", "block", "push"), ("full", "typed", "push"), ("cutout", "lower", "behind")],
    "glass": [("full", "bars", "focus"), ("full", "contrast", "focus"), ("cutout", "stack", "push"), ("full", "typed", "focus"), ("top", "bars", "push")],
    "pixel": [("full", "typed", "shake"), ("cutout", "stack", "burst"), ("top", "tiles", "burst"), ("full", "bars", "shake"), ("full", "tiles", "burst")],
    "hud": [("full", "typed", "focus"), ("full", "contrast", "focus"), ("top", "stack", "sway"), ("full", "bars", "sway"), ("cutout", "contrast", "rays")],
    "note": [("cutout", "stack", "push"), ("full", "tiles", "push"), ("full", "bars", "push"), ("top", "stack", "push"), ("cutout", "tiles", "push"), ("full", "couplet", "push")],
    "retro": [("cutout", "stack", "rays"), ("full", "bars", "rays"), ("top", "stack", "push"), ("full", "couplet", "push"), ("cutout", "contrast", "rays")],
    "news": [("full", "block", "punch"), ("full", "bars", "push"), ("top", "stack", "punch"), ("side", "stack", "punch"), ("full", "lower", "punch"), ("full", "contrast", "punch")],
    "poster": [("side", "stack", "push"), ("full", "block", "push"), ("cutout", "lower", "behind"), ("full", "couplet", "focus"), ("full", "lower", "focus"), ("full", "cards", "push"), ("cutout", "contrast", "push")],
    "editorial": [("full", "couplet", "push"), ("side", "stack", "push"), ("full", "contrast", "push"), ("top", "contrast", "push"), ("cutout", "contrast", "push")],
}  # fmt: skip
# On which other grounds a scene of this direction may stand, so that a video changes colour now and then.
TURNS: dict[str, list[str]] = {
    "bold": ["accent", "ink", "accent2"], "sticker": ["accent2", "accent", "accent3"], "comic": ["accent2", "accent", "accent3"], "clean": ["accent", "ink"], "pixel": ["accent", "ink"], "note": ["ink", "accent"],
    "retro": ["accent", "accent3", "accent2"], "news": ["accent", "ink"], "poster": ["accent", "ink", "accent2"], "editorial": ["ink", "accent"], "neon": [], "cinema": [], "glass": [], "hud": [],
}  # fmt: skip
FEELS = {"bold": "large type, strong contrast, powerful moves", "clean": "white space, clear, professional", "story": "film, handwriting, retro, a little slower", "tech": "light, interfaces, games"}


# ---------------------------------------------------------------- colours


def _far(a: RGB, b: RGB) -> float:
    return float(np.linalg.norm(lab(np.array(a)) - lab(np.array(b))))


def _palette(name: str, ground_kind: str, dice: random.Random, hues: list[tuple[float, float, float]]) -> dict[str, RGB]:
    """Colours for one direction. The recording's own colours decide the main hue about two times out of three."""
    own = [h for _, c, h in hues if c > 0.035]
    if own and dice.random() < 0.66:
        base = own[0] if dice.random() < 0.7 or len(own) < 2 else own[1]
        base += dice.choice([0, 0, 180, 150, 210, 30, -30]) + dice.uniform(-9, 9)
    else:
        base = dice.uniform(0, 360)
    base %= 360
    turns = [150, 180, 210, 120, 240, 90, 270, 60]
    dice.shuffle(turns)
    vivid = lambda h: oklch(_bright(h), 0.24, h)  # noqa: E731
    near = lambda *hs, much=9: (dice.choice(hs) + dice.uniform(-much, much)) % 360  # one of these hues, never exactly the same twice  # noqa: E731

    def accents(ground: RGB, count: int = 3, first: float | None = None) -> list[RGB]:
        """Strong colours that stand apart from the ground and from each other. Muddy ones never get in."""
        pool = [vivid(h) for h in ([first] if first is not None else []) + [(base + t) % 360 for t in turns] + [98, 28, 200, 330]]
        found: list[RGB] = []
        for need in (0.30, 0.24, 0.18, 0.0):
            for color in pool:
                if len(found) < count and color not in found and _far(color, ground) >= need and all(_far(color, f) >= min(need, 0.2) for f in found):
                    found.append(color)
        return found

    near_black, near_white = oklch(dice.uniform(0.15, 0.21), 0.02, base), oklch(dice.uniform(0.965, 0.985), 0.008, base)
    c: dict[str, RGB] = {}
    if name in ("bold", "poster"):
        style = dice.choice(["color", "color", "dark", "color", "dark", "light"] if name == "bold" else ["light", "color", "light", "dark"])
        ground = {"color": vivid(base), "dark": near_black, "light": near_white}[style]
        one, two, three = accents(ground, 3, None if style == "color" else base)
        c.update(ground=ground, accent=one, accent2=readable(ground) if style == "color" else two, accent3=three)
        c.update(ink=readable(ground), card=near_white if style != "light" else near_black)
    elif name == "sticker":
        sunny = 75 < base < 125  # a pale yellow turns drab, a strong one shines
        ground = oklch(dice.uniform(0.90, 0.94) if sunny else dice.uniform(0.82, 0.91), dice.uniform(0.15, 0.19) if sunny else dice.uniform(0.08, 0.13), min(base, 104) if sunny else base) if dice.random() < 0.65 else vivid(base)
        one, two, three = accents(ground)
        c.update(ground=ground, ink=oklch(0.24, 0.06, base), card=(255, 255, 255), accent=one, accent2=two, accent3=three)
    elif name == "comic":
        ground = vivid(near(base, base, 98, 28, 235))
        one, two, _ = accents(ground, 3, near(28, 98, 235, 330, 150))
        c.update(ground=ground, ink=(17, 17, 20), card=(255, 255, 255), accent=one, accent2=two, accent3=oklch(0.89, 0.18, 98))
    elif name == "neon":
        c.update(ground=oklch(dice.uniform(0.13, 0.19), 0.06, base), ink=oklch(0.97, 0.02, base), card=oklch(0.21, 0.07, base))
        c.update(accent=oklch(0.80, 0.24, base + turns[0]), accent2=oklch(0.78, 0.23, base + turns[0] + dice.choice([70, 110, -80])), accent3=oklch(0.86, 0.18, base))
    elif name == "cinema":
        warm = near(75, 60, 40, 195, 25, 150, 218, 345)
        c.update(ground=oklch(0.14, 0.015, warm), ink=oklch(0.95, 0.02, 85), card=oklch(0.19, 0.02, warm), accent=oklch(0.80, 0.11, warm), accent2=oklch(0.66, 0.10, (warm + 160) % 360), accent3=oklch(0.9, 0.05, 90))
    elif name == "clean":
        c.update(ground=oklch(dice.uniform(0.955, 0.98), dice.uniform(0.004, 0.02), base), ink=oklch(0.22, 0.03, base), card=(255, 255, 255))
        clear = base if not 56 < base < 128 else 42 if base < 92 else 146  # yellow that can be read on white is mustard
        c.update(accent=oklch(min(_bright(clear), 0.66), 0.23, clear), accent2=oklch(0.87, 0.09, base + turns[0]), accent3=vivid(base + turns[0]))
    elif name == "glass":
        c.update(ground=oklch(0.40, 0.10, base), ink=(255, 255, 255), card=oklch(0.50, 0.07, base), accent=oklch(0.88, 0.17, base + turns[0]), accent2=oklch(0.84, 0.14, base + turns[1]), accent3=oklch(0.7, 0.18, base))
    elif name == "pixel":
        ground = dice.choice([oklch(0.24, 0.10, base), oklch(0.31, 0.11, base), oklch(0.18, 0.03, base)])
        one, two, _ = accents(ground)
        c.update(ground=ground, ink=oklch(0.97, 0.02, 100), card=oklch(0.14, 0.04, base), accent=one, accent2=oklch(0.88, 0.19, 95), accent3=two)
    elif name == "hud":
        glow = near(145, 195, 75, 50, 120, base, base)
        c.update(ground=oklch(0.15, 0.03, glow), ink=oklch(0.95, 0.03, glow), card=oklch(0.12, 0.03, glow), accent=oklch(0.84, 0.20, glow), accent2=oklch(0.72, 0.21, (glow + dice.choice([150, 180, 210])) % 360), accent3=oklch(0.6, 0.10, glow))
    elif name == "note":
        board = ground_kind == "board"
        kraft = ground_kind == "kraft"
        ground = oklch(dice.uniform(0.28, 0.36), 0.05, dice.choice([165, 155, 250, 262])) if board else oklch(dice.uniform(0.80, 0.85), 0.065, 74) if kraft else oklch(dice.uniform(0.94, 0.975), dice.uniform(0.012, 0.04), dice.uniform(70, 105))
        c.update(ground=ground, ink=oklch(0.96, 0.01, 90) if board else oklch(0.27, 0.03, 260), card=oklch(0.985, 0.012, 90))
        c.update(accent=vivid(near(25, 258, 148, 330, 45, 295, 205)), accent2=oklch(0.90, 0.15, near(98, 128, 20, 330, 230)), accent3=vivid(near(200, 300, 40, 140)))
    elif name == "retro":
        a, b, d, e = (near(h, much=7) for h in dice.choice([(45, 85, 28, 195), (28, 78, 195, 60), (195, 80, 35, 30), (60, 28, 190, 85), (150, 85, 30, 60), (10, 90, 250, 200), (250, 75, 20, 85)]))
        light = dice.random() < 0.6
        c.update(ground=oklch(dice.uniform(0.91, 0.945), dice.uniform(0.04, 0.065), dice.uniform(76, 98)) if light else oklch(0.55, 0.14, a), ink=oklch(0.30, 0.07, 40) if light else oklch(0.97, 0.04, 90), card=oklch(0.96, 0.045, 90))
        c.update(accent=oklch(0.64, 0.19, a) if light else oklch(0.86, 0.15, b), accent2=oklch(0.82, 0.155, b) if light else oklch(0.42, 0.08, e), accent3=oklch(0.55, 0.12, d))
    elif name == "news":
        ground = oklch(dice.uniform(0.22, 0.34), 0.11, dice.choice([260, 250, 20, 285, 215]))
        c.update(ground=ground, ink=(255, 255, 255), card=(255, 255, 255), accent=accents(ground, 1, near(27, 27, 98, 45, 150, 340))[0], accent2=oklch(0.89, 0.18, 98), accent3=oklch(0.55, 0.17, 255))
        if _far(c["accent"], c["accent2"]) < 0.15:
            c["accent2"] = (255, 255, 255)
    else:  # editorial
        c.update(ground=oklch(dice.uniform(0.92, 0.96), dice.uniform(0.012, 0.03), dice.uniform(60, 100)), ink=oklch(0.20, 0.02, 60), card=oklch(0.975, 0.012, 85))
        c.update(accent=oklch(0.48, 0.16, near(28, 150, 260, 350, base, base)), accent2=oklch(0.84, 0.08, near(28, 95, 200, 330)), accent3=oklch(0.65, 0.08, 80))
    return c


def _bright(hue: float) -> float:
    """How light a hue has to be to look its strongest: yellow is light, blue is deep."""
    return 0.66 + 0.19 * math.exp(-(((hue - 102 + 180) % 360 - 180) / 42) ** 2) + 0.06 * math.exp(-(((hue - 150 + 180) % 360 - 180) / 40) ** 2) - 0.07 * math.exp(-(((hue - 268 + 180) % 360 - 180) / 38) ** 2)


def _finish(c: dict[str, RGB]) -> dict[str, RGB]:
    """The colours that follow from the others, and a last check that every text can be read."""
    if contrast(c["ink"], c["ground"]) < 5:
        c["ink"] = readable(c["ground"])
    c["type"] = c["ink"] if contrast(c["ink"], c["card"]) >= 6 else readable(c["card"])
    c["onaccent"], c["onaccent2"] = readable(c["accent"]), readable(c["accent2"])
    c["line"] = mix(c["ground"], c["ink"], 0.16)
    c["muted"] = mix(c["type"], c["card"], 0.38)
    # The accent as text on a card, and on a picture: it may have to be deeper there, or lighter.
    strong = [c[k] for k in ("accent", "accent3", "accent2")]
    c["mark"] = next((x for x in strong if contrast(x, c["card"]) >= 3.1), None) or _toward(c["accent"], c["card"])
    if contrast(c["mark"], c["card"]) < 2.6:
        c["mark"] = c["type"]
    lively = [x for x in strong if lch(x)[0] >= 0.74 and lch(x)[1] >= 0.11]
    c["spark"] = lively[0] if lively else min((oklch(0.90, 0.19, 100), oklch(0.88, 0.20, 128), oklch(0.86, 0.14, 195), oklch(0.80, 0.16, 62)), key=lambda x: abs((lch(x)[2] - lch(c["accent"])[2] + 180) % 360 - 180))
    c["lit"], c["white"], c["black"], c["shade"] = (255, 255, 255), (255, 255, 255), (12, 12, 15), mix(c["ground"], (0, 0, 0), 0.72)
    return c


def _toward(color: RGB, surface: RGB) -> RGB:
    """The same hue, moved away from a surface until it can be read there."""
    l, k, h = lch(color)
    step = -0.02 if lch(surface)[0] > 0.6 else 0.02
    while contrast(color, surface) < 3.1 and 0.2 < l < 0.97:
        l += step
        color = oklch(l, k, h)
    return color


# ---------------------------------------------------------------- drawing a new look


def draw_look(seed: int, direction: str | None = None, hues: list | None = None, avoid: list[str] | None = None, feel: str | None = None) -> dict:
    """A complete look. The same seed and recording always give the same one."""
    dice = random.Random(f"lereels {seed}")
    if direction is None:
        pool = [d for d in DIRECTIONS if feel in (None, "", DIRECTIONS[d]["feel"])] or list(DIRECTIONS)
        fresh = [d for d in pool if d not in (avoid or [])] or pool
        direction = dice.choice(fresh)
    if direction not in DIRECTIONS:
        raise Problem(f"There is no direction `{direction}`. Known: {', '.join(DIRECTIONS)}")
    offer = DIRECTIONS[direction]
    title, caption = dice.choice(offer["title"]), dice.choice(offer["caption"])
    shots = list(offer["shots"])
    dice.shuffle(shots)
    keys = ("font", "latin", "bold", "track", "lean")
    enter = dice.sample(offer["enter"], min(3, len(offer["enter"])))
    mode = dice.choice(offer["captions"])
    ground = dice.choice(offer["ground"])
    colors = {k: to_hex(v) for k, v in _finish(_palette(direction, ground, dice, hues or [])).items()}
    return {
        "direction": direction,
        "seed": seed,
        "colors": colors,
        "title": dict(zip(keys, title)),
        "caption": {
            **dict(zip(keys, caption)),
            "mode": mode,
            "size": dice.choice([104, 108, 112, 118]) if direction not in ("cinema", "editorial", "hud") else dice.choice([82, 88, 94]),
            "y": dice.choice([1290, 1320, 1350]),
            "strong": dice.choice(["spark", "spark", "accent2"]) if direction != "news" else "accent2",
        },
        "skin": dice.choice(offer["skin"]),
        "radius": round(dice.uniform(*offer["radius"])),
        "border": dice.choice([4, 6, 8, 10]),
        "shadow": dice.choice(offer["shadow"]),
        "light": dice.choice([-1, 1]) * dice.uniform(0.5, 1.0),
        "motion": {"enter": enter, "tempo": round(dice.uniform(*offer["tempo"]), 2), "by": dice.choice(["all", "all", "word", "char"]), "stepped": bool(offer.get("stepped"))},
        "cuts": dice.sample(offer["cuts"], min(3, len(offer["cuts"]))),
        "ground": ground,
        "shots": list(dict.fromkeys(shots)),
        "window": {"shape": dice.choice(["box", "box", "arch", "tilt", "wide"]), "tilt": round(dice.uniform(-4, 4), 1)},
        "texture": dict(dice.choice(offer["texture"])),
        "grade": dice.choice(offer["grade"]),
        "sounds": {"kit": offer["sounds"], "seed": dice.randrange(10_000)},
        "mark": offer["mark"],
        "meter": dice.choice(["none", "none", "top", "bottom", "parts"]),
        "opening": list(dice.choice(OPENINGS[direction])),
    }


def draw_several(seed: int, count: int, hues: list | None, avoid: list[str], feel: str | None = None) -> list[dict]:
    """Looks that differ from each other: another direction, another main font, another background each time. `feel` may
    also be the name of a single direction."""
    dice, found, used = random.Random(f"several {seed}"), [], []
    names = [d for d in DIRECTIONS if feel in (None, "", DIRECTIONS[d]["feel"])] or [d for d in DIRECTIONS if d == feel]
    others = [d for d in DIRECTIONS if d not in names]
    dice.shuffle(names)
    dice.shuffle(others)
    fresh = [d for d in names if d not in avoid] + [d for d in names if d in avoid] + others
    for k in range(count):
        name = fresh[k % len(fresh)]
        best = max((draw_look(seed * 97 + k * 13 + tries * 1009, name, hues) for tries in range(6)), key=lambda look: min([difference(look, o) for o in found] or [1.0]))
        found.append(best)
        used.append(name)
    return found


def difference(a: dict, b: dict) -> float:
    """How different two looks are, from 0 (the same) to 1."""
    parts = [
        (a["direction"] != b["direction"], 3.0),
        (a["title"]["font"] != b["title"]["font"], 1.5),
        (a["title"]["latin"] != b["title"]["latin"], 0.5),
        (a["caption"]["mode"] != b["caption"]["mode"], 1.5),
        (a["ground"] != b["ground"], 1.0),
        (a["skin"] != b["skin"], 0.7),
        (a["cuts"] != b["cuts"], 0.5),
        (a["opening"][0] != b["opening"][0], 1.4),
        (a["opening"][1] != b["opening"][1], 1.8),
        (a["motion"]["enter"][0] != b["motion"]["enter"][0], 0.8),
        (a["shots"][:2] != b["shots"][:2], 0.6),
        (a["grade"] != b["grade"], 0.4),
        (_apart(a["colors"]["accent"], b["colors"]["accent"]), 1.8),
        (_apart(a["colors"]["ground"], b["colors"]["ground"]), 1.8),
    ]
    return sum(float(v) * w for v, w in parts) / sum(w for _, w in parts)


def _apart(a: str, b: str) -> float:
    return min(1.0, _far(from_hex(a), from_hex(b)) / 0.28)


# ---------------------------------------------------------------- using a look


class Look:
    """A look with everything the drawing code asks it for."""

    def __init__(self, raw: dict):
        self.raw = raw
        try:
            self.colors: dict[str, RGB] = {k: from_hex(v) for k, v in raw["colors"].items()}
            self.radius, self.skin, self.border = float(raw["radius"]), raw["skin"], float(raw.get("border", 6))
            enter = raw["motion"]["enter"]
            self.enters = [enter] if isinstance(enter, str) else list(enter)
        except (KeyError, ValueError, TypeError) as e:
            raise Problem(f"This look is incomplete: {e}. Draw a new one with `lereels looks`.") from None
        missing = [k for k in ("ground", "ink", "card", "accent", "accent2", "accent3") if k not in self.colors]
        if missing:
            raise Problem(f"This look has no colour for {missing[0]}")
        base = {k: self.colors[k] for k in ("ground", "ink", "card", "accent", "accent2", "accent3")}
        self.colors = {**_finish(base), **self.colors}
        if self.skin not in SKINS:
            raise Problem(f"There is no skin `{self.skin}`. Known: {', '.join(SKINS)}")
        tempo = float(raw["motion"].get("tempo", 1.0))
        self.motion = {"enter": {"name": self.enters[0]}, "leave": {"name": "fade"}, "tempo": tempo}
        self._turned: dict[str, Look] = {}

    def turned(self, to: str) -> Look:
        """The same look for one scene on another ground: accent, accent2, accent3 or ink."""
        if to not in self._turned:
            c = self.colors
            ground = c[to]
            rest = [c[k] for k in ("accent", "accent2", "accent3", "ground", "card", "ink") if k != to]
            lively = [x for x in rest if contrast(x, ground) >= 2.4] or [readable(ground)]
            ink = next((x for x in (c["ink"], c["ground"], c["card"]) if contrast(x, ground) >= 7), readable(ground))
            card = c["card"] if contrast(c["card"], ground) >= 1.5 and c["card"] != lively[0] else mix(ground, ink, 0.14)
            base = {"ground": ground, "ink": ink, "card": card, "accent": lively[0], "accent2": lively[1 % len(lively)], "accent3": lively[2 % len(lively)]}
            self._turned[to] = Look({**self.raw, "colors": {k: to_hex(v) for k, v in base.items()}})
        return self._turned[to]

    @classmethod
    def load(cls, path: Path) -> Look:
        try:
            return cls(json.loads(path.read_text("utf-8")))
        except json.JSONDecodeError as e:
            raise Problem(f"{path.name} is not valid JSON: {e}") from None

    def __getitem__(self, key: str):
        return self.raw[key]

    def enter(self, k: int) -> str:
        return self.enters[k % len(self.enters)]

    def type(self, role: str, size: float) -> Type:
        """title, caption, note and figure follow the look; a font can also be asked for by its own name."""
        if role in ("title", "caption"):
            spec = self.raw[role]
            return Type(spec["font"], spec.get("latin"), size, float(spec.get("bold", 0)), float(spec.get("track", 0)), float(spec.get("lean", 0)))
        if role == "note":
            serif = self.raw["title"]["font"] == "serif"
            font = {"hand": "hand", "pixel": "pixel"}.get(self.raw["caption"]["font"], "note")
            return Type(font, None if serif else self.raw["caption"].get("latin"), size, 0.012 if font != "pixel" else 0.0, 0.02)
        if role in paint.FONTS:
            return Type(role, self.raw["title"].get("latin"), size)
        raise Problem(f"There is no font `{role}`. Use title, caption, note, or one of: {', '.join(paint.FONTS)}")

    def shadow(self, spec) -> dict:
        if isinstance(spec, dict):
            return {"x": spec.get("x", 0), "y": spec.get("y", 10), "blur": spec.get("blur", 16), "color": self.colors.get(spec.get("color", "black"), (0, 0, 0)), "alpha": spec.get("alpha", 0.35)}
        kind, side = (spec if isinstance(spec, str) else self.raw["shadow"]), self.raw.get("light", 1.0)
        if kind == "hard":
            return {"x": 10 * side, "y": 11, "blur": 0, "color": self.colors["black"], "alpha": 1.0}
        if kind == "glow":
            return {"x": 0, "y": 0, "blur": 22, "color": self.colors["accent"], "alpha": 0.8}
        if kind == "lift":
            return {"x": 4 * side, "y": 14, "blur": 12, "color": (0, 0, 0), "alpha": 0.30}
        return {"x": 0, "y": 12, "blur": 26, "color": (0, 0, 0), "alpha": 0.42 if kind != "none" else 0.22}

    def panel(self, canvas: skia.Canvas, box: tuple[float, float, float, float], fill="card", seed: int = 1, radius: float | None = None) -> None:
        SKINS[self.skin](self, canvas, skia.Rect.MakeLTRB(*box), fill if isinstance(fill, str) else "card", seed, self.radius if radius is None else radius)

    def on(self, fill: str) -> str:
        """The text colour that belongs on a surface."""
        return {"card": "type", "accent": "onaccent", "accent2": "onaccent2", "ground": "ink"}.get(fill, "type")


def _flat(look: Look, name: str, alpha: float = 1.0, **more) -> skia.Paint:
    share = 1.0
    if "/" in name:
        name, _, a = name.partition("/")
        share = float(a)
    rgb = from_hex(name) if name.startswith("#") else look.colors[name]
    return skia.Paint(AntiAlias=True, Color=skia.ColorSetARGB(int(255 * alpha * share + 0.5), *rgb), **more)


def _soft(canvas: skia.Canvas, r: skia.Rect, k: float, dx: float, dy: float, blur: float, alpha: float) -> None:
    brush = skia.Paint(AntiAlias=True, Color=skia.ColorSetARGB(int(alpha * 255), 0, 0, 0), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    canvas.drawRoundRect(r.makeOffset(dx, dy), k, k, brush)


def _block(look, canvas, r, fill, seed, k):
    if look["shadow"] == "hard":
        canvas.drawRect(r.makeOffset(14 * look["light"], 14), _flat(look, "accent" if fill != "accent" else "ink"))
    canvas.drawRoundRect(r, k, k, _flat(look, fill))


def _soft_card(look, canvas, r, fill, seed, k):
    _soft(canvas, r, k, 0, 18, 26, 0.20)
    canvas.drawRoundRect(r, k, k, _flat(look, fill))


def _sticker(look, canvas, r, fill, seed, k):
    edge = 11
    _soft(canvas, r.makeOutset(edge, edge), k + edge, 3 * look["light"], 12, 12, 0.32)
    canvas.drawRoundRect(r.makeOutset(edge, edge), k + edge, k + edge, _flat(look, "white"))
    canvas.drawRoundRect(r, k, k, _flat(look, fill if fill != "card" else "card"))


def _comic(look, canvas, r, fill, seed, k):
    canvas.drawRoundRect(r.makeOffset(15 * look["light"], 16), k, k, _flat(look, "black"))
    canvas.drawRoundRect(r, k, k, _flat(look, fill))
    canvas.save()
    canvas.clipRect(r)
    dot = _flat(look, "accent2" if fill == "card" else "black", 0.20)
    for j in range(9):
        for i in range(9 - j):
            canvas.drawCircle(r.right() - i * 24 - (j % 2) * 12, r.bottom() - j * 20, max(0.5, 9 - (i + j) * 0.95), dot)
    canvas.restore()
    canvas.drawRoundRect(r, k, k, _flat(look, "black", Style=skia.Paint.kStroke_Style, StrokeWidth=look.border + 3, StrokeJoin=skia.Paint.kMiter_Join))


def _neon(look, canvas, r, fill, seed, k):
    canvas.drawRoundRect(r, k, k, _flat(look, fill, 0.80 if fill == "card" else 0.92))
    for blur, alpha, wide in ((18, 0.9, 10), (6, 0.9, 6), (0, 1.0, 4)):
        brush = _flat(look, "accent" if fill != "accent" else "accent2", alpha, Style=skia.Paint.kStroke_Style, StrokeWidth=wide)
        if blur:
            brush.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
        else:
            brush.setColor(skia.ColorSetARGB(255, *mix(look.colors["accent" if fill != "accent" else "accent2"], (255, 255, 255), 0.6)))
        canvas.drawRoundRect(r, k, k, brush)


def _film(look, canvas, r, fill, seed, k):
    canvas.drawRoundRect(r, k, k, _flat(look, fill, 0.72 if fill == "card" else 0.95))
    canvas.drawRect(skia.Rect.MakeXYWH(r.left(), r.top(), r.width(), 3), _flat(look, "accent", 0.9))


def _glass(look, canvas, r, fill, seed, k):
    _soft(canvas, r, k, 0, 20, 34, 0.26)
    tone = look.colors["white"] if fill == "card" else look.colors.get(fill, look.colors["accent"])
    alpha = (0.34, 0.14) if fill == "card" else (0.92, 0.74)
    shade = skia.GradientShader.MakeLinear([(r.left(), r.top()), (r.right(), r.bottom())], [skia.ColorSetARGB(int(a * 255), *tone) for a in alpha])
    if fill == "card":
        canvas.drawRoundRect(r, k, k, _flat(look, "ground", 0.46))
    canvas.drawRoundRect(r, k, k, skia.Paint(AntiAlias=True, Shader=shade))
    rim = skia.GradientShader.MakeLinear([(r.left(), r.top()), (r.right(), r.bottom())], [skia.ColorSetARGB(230, 255, 255, 255), skia.ColorSetARGB(40, 255, 255, 255)])
    canvas.drawRoundRect(r.makeInset(1.5, 1.5), k, k, skia.Paint(AntiAlias=True, Shader=rim, Style=skia.Paint.kStroke_Style, StrokeWidth=3))


def _steps(r: skia.Rect, s: float) -> skia.Path:
    path = skia.Path()
    x0, y0, x1, y1 = r.left(), r.top(), r.right(), r.bottom()
    points = [(x0 + 2 * s, y0), (x1 - 2 * s, y0), (x1 - 2 * s, y0 + s), (x1 - s, y0 + s), (x1 - s, y0 + 2 * s), (x1, y0 + 2 * s), (x1, y1 - 2 * s), (x1 - s, y1 - 2 * s), (x1 - s, y1 - s), (x1 - 2 * s, y1 - s),
              (x1 - 2 * s, y1), (x0 + 2 * s, y1), (x0 + 2 * s, y1 - s), (x0 + s, y1 - s), (x0 + s, y1 - 2 * s), (x0, y1 - 2 * s), (x0, y0 + 2 * s), (x0 + s, y0 + 2 * s), (x0 + s, y0 + s), (x0 + 2 * s, y0 + s)]  # fmt: skip
    path.addPoly([skia.Point(*p) for p in points], True)
    return path


def _pixel(look, canvas, r, fill, seed, k):
    s = 9.0
    canvas.drawPath(_steps(r.makeOutset(s, s), s), _flat(look, "ink"))
    canvas.drawPath(_steps(r, s), _flat(look, fill))
    canvas.drawRect(skia.Rect.MakeXYWH(r.left() + 2 * s, r.bottom() - s, r.width() - 4 * s, s), _flat(look, "black", 0.35))


def _hud(look, canvas, r, fill, seed, k):
    canvas.drawRect(r, _flat(look, fill, 0.74 if fill == "card" else 0.95))
    tone, arm = "accent" if fill != "accent" else "ink", min(46.0, r.width() / 4, r.height() / 3)
    canvas.drawRect(r, _flat(look, tone, 0.35, Style=skia.Paint.kStroke_Style, StrokeWidth=2))
    brush = _flat(look, tone, Style=skia.Paint.kStroke_Style, StrokeWidth=6)
    for x, sx in ((r.left(), 1), (r.right(), -1)):
        for y, sy in ((r.top(), 1), (r.bottom(), -1)):
            path = skia.Path()
            path.moveTo(x + sx * arm, y)
            path.lineTo(x, y)
            path.lineTo(x, y + sy * arm)
            canvas.drawPath(path, brush)
    if r.width() > 420:
        for j in range(12):
            canvas.drawRect(skia.Rect.MakeXYWH(r.right() - 150 + j * 11, r.top() - 14, 5, 6 if j % 3 else 12), _flat(look, tone, 0.8))


def _paper(look, canvas, r, fill, seed, k):
    base = skia.Path()
    base.addRect(r)
    edge = paint.wobble(base, 2.6, seed)
    canvas.save()
    canvas.translate(4 * look["light"], 13)
    canvas.drawPath(edge, skia.Paint(AntiAlias=True, Color=skia.ColorSetARGB(80, 0, 0, 0), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 13)))
    canvas.restore()
    canvas.drawPath(edge, _flat(look, fill))
    if r.width() > 300 and r.height() > 170:
        canvas.save()
        canvas.translate(r.centerX() + (paint.rand(seed) - 0.5) * r.width() * 0.5, r.top())
        canvas.rotate((paint.rand(seed + 3) - 0.5) * 14)
        canvas.drawRect(skia.Rect.MakeXYWH(-92, -25, 184, 50), _flat(look, "accent2", 0.78))
        canvas.restore()


def _retro(look, canvas, r, fill, seed, k):
    canvas.drawRoundRect(r.makeOffset(10 * look["light"], 12), k, k, _flat(look, "accent3"))
    canvas.drawRoundRect(r, k, k, _flat(look, fill))
    canvas.drawRoundRect(r.makeInset(13, 13), max(0, k - 11), max(0, k - 11), _flat(look, look.on(fill), 0.75, Style=skia.Paint.kStroke_Style, StrokeWidth=4))


def _bar(look, canvas, r, fill, seed, k):
    _soft(canvas, r, k, 0, 12, 16, 0.26)
    canvas.drawRoundRect(r, k, k, _flat(look, fill))
    if fill == "card" and r.height() > 90:
        canvas.drawRect(skia.Rect.MakeXYWH(r.left(), r.top(), 18, r.height()), _flat(look, "accent"))


def _line(look, canvas, r, fill, seed, k):
    canvas.drawRoundRect(r, k, k, _flat(look, fill, 0.96))
    canvas.drawRect(skia.Rect.MakeXYWH(r.left(), r.top(), r.width(), 7), _flat(look, look.on(fill)))
    canvas.drawRect(skia.Rect.MakeXYWH(r.left(), r.bottom() - 2, r.width(), 2), _flat(look, look.on(fill)))


SKINS = {
    "block": _block, "soft": _soft_card, "sticker": _sticker, "comic": _comic, "neon": _neon, "film": _film, "glass": _glass, "pixel": _pixel,
    "hud": _hud, "paper": _paper, "retro": _retro, "bar": _bar, "line": _line,
}  # fmt: skip
