# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""A hundred people, a hundred different videos, and all of them can be read."""

import itertools
import math
import unittest

import cv2
import numpy as np
import skia

from lereels_kit import grounds, paint, sounds
from lereels_kit.captions import Caption, _draw_char
from lereels_kit.color import contrast
from lereels_kit.cut import Cue
from lereels_kit.looks import DIRECTIONS, OPENINGS, TURNS, Look, difference, draw_look, draw_several


class Variety(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hundred = [draw_look(seed) for seed in range(100, 200)]

    def test_a_hundred_looks_are_a_hundred_looks(self):
        apart = [difference(a, b) for a, b in itertools.combinations(self.hundred, 2)]
        self.assertGreater(min(apart), 0.10)
        self.assertGreater(float(np.median(apart)), 0.55)
        self.assertGreaterEqual(len({x["direction"] for x in self.hundred}), len(DIRECTIONS) - 1)
        self.assertGreater(len({(x["direction"], x["title"]["font"], x["caption"]["mode"], x["ground"], *x["opening"]) for x in self.hundred}), 90)
        self.assertGreater(len({x["colors"]["accent"] for x in self.hundred}), 90)

    def test_the_same_seed_gives_the_same_look(self):
        self.assertEqual(draw_look(77), draw_look(77))
        self.assertNotEqual(draw_look(77), draw_look(78))

    def test_four_offers_are_four_directions(self):
        for seed in range(12):
            offers = draw_several(seed, 4, None, [])
            self.assertEqual(len({x["direction"] for x in offers}), 4)

    def test_recent_directions_are_avoided(self):
        lately = ["bold", "sticker", "comic", "neon"]
        for seed in range(12):
            self.assertFalse({x["direction"] for x in draw_several(seed, 4, None, lately)} & set(lately))

    def test_a_feeling_is_respected(self):
        for feel in ("bold", "clean", "story", "tech"):
            offers = draw_several(5, 3, None, [], feel)
            self.assertTrue(all(DIRECTIONS[x["direction"]]["feel"] == feel for x in offers), feel)
        self.assertEqual([draw_several(seed, 1, None, ["retro"], "retro")[0]["direction"] for seed in range(4)], ["retro"] * 4)

    def test_every_direction_is_complete(self):
        self.assertEqual(set(OPENINGS), set(DIRECTIONS))
        self.assertEqual(set(TURNS), set(DIRECTIONS))
        self.assertTrue(all(DIRECTIONS[d]["sounds"] in sounds.KITS for d in DIRECTIONS))


class Readable(unittest.TestCase):
    # WCAG asks for a contrast of 3 for large letters. Nothing on these screens is smaller than that.
    PAIRS = (("ink", "ground", 3.5), ("type", "card", 3.5), ("onaccent", "accent", 3), ("onaccent2", "accent2", 3), ("mark", "card", 2.5))

    def test_text_can_be_read_in_every_look(self):
        for direction in DIRECTIONS:
            for seed in range(30):
                look = Look(draw_look(seed, direction, [(0.6, 0.08, seed * 12)]))
                for text, ground, least in self.PAIRS:
                    self.assertGreaterEqual(contrast(look.colors[text], look.colors[ground]), least, f"{direction} {seed}: {text} on {ground}")

    def test_text_can_be_read_when_a_scene_changes_colour(self):
        for direction, tones in TURNS.items():
            for seed in range(20):
                look = Look(draw_look(seed, direction))
                for tone in tones:
                    turned = look.turned(tone)
                    for text, ground, least in self.PAIRS:
                        self.assertGreaterEqual(contrast(turned.colors[text], turned.colors[ground]), min(least, 3), f"{direction} {seed} {tone}: {text} on {ground}")


    def test_captions_stand_out_from_what_lies_behind_them(self):
        """Measured on the finished picture: every letter against the pixels right next to it."""
        cue = Cue(id="001", text="水溫*最重要*了嗎", t0=0.0, t1=1.6, units=[(ch, 0.1 * i) for i, ch in enumerate("水溫最重要了嗎")], strong=[])
        for k, direction in enumerate(DIRECTIONS):
            plain = Look(draw_look(k * 31 + 7, direction, [(0.6, 0.08, k * 57)]))
            for look, mode in itertools.product([plain, *map(plain.turned, TURNS[direction])], DIRECTIONS[direction]["captions"]):
                caption, ground = Caption(cue, look, 3, mode), skia.ColorSetRGB(*look.colors["ground"])
                page = paint.Sheet(1080, 360, 0.5)
                page.canvas.clear(ground)
                caption.draw(page.canvas, 1.55, 200, False)
                now = caption._active(1.55)  # the word being spoken may jump a little
                for j, char in enumerate(caption.words.chars):
                    letter = paint.Sheet(1080, 360, 0.5)
                    letter.canvas.translate(540, 200)
                    letter.canvas.rotate(caption.turn)
                    _draw_char(letter.canvas, char, skia.Paint(AntiAlias=True, Color=skia.ColorWHITE))
                    core = (letter.pixels[..., 0] > 200).astype(np.uint8)
                    near = cv2.dilate(core, np.ones((7, 7))) - cv2.dilate(core, np.ones((3, 3)))
                    if j not in now and core.sum() > 12:
                        ink, around = (tuple(np.median(page.pixels[m > 0][:, :3], axis=0)) for m in (core, near))
                        self.assertGreater(contrast(ink, around), 1.7, f"{direction}, {mode}, {look.colors['ground']}")


class Backgrounds(unittest.TestCase):
    def test_a_turning_background_fills_the_screen_at_every_angle(self):
        turning = [kind for kind, (_, _, turn, _) in grounds.MOTION.items() if turn]
        self.assertTrue(turning)
        for kind in turning:
            sheet = grounds.paint_ground(Look(draw_look(3, "comic")), kind, 5, 0.25)
            self.assertGreaterEqual(min(sheet.shape[:2]), math.hypot(1080, 1920) * 0.25, kind)


class Sounds(unittest.TestCase):
    def test_every_sound_in_every_kit(self):
        for kit in sounds.KITS:
            for name in sounds.LEVEL:
                x = sounds.sound(name, kit, 3)
                self.assertEqual(x.ndim, 2, name)
                self.assertTrue(np.isfinite(x).all(), f"{kit} {name}")
                self.assertGreater(np.abs(x).max(), 0.05, f"{kit} {name}")
                self.assertLess(len(x) / 48_000, 3.5, f"{kit} {name}")

    def test_videos_do_not_share_their_sounds(self):
        a, b = sounds.sound("whoosh", "punch", 3), sounds.sound("whoosh", "punch", 4)
        self.assertFalse(len(a) == len(b) and np.allclose(a, b))

    def test_crowded_sounds_are_thinned_out(self):
        hits = [sounds.Hit("tick", 1.0), sounds.Hit("boom", 1.03), sounds.Hit("pop", 1.05), sounds.Hit("ding", 2.0), sounds.Hit("ding", 99.0)]
        self.assertEqual([h.name for h in sounds.tidy(hits, 10.0, 0.13)], ["boom", "ding"])

    def test_no_sound_means_only_the_voice(self):
        voice = np.sin(np.arange(48_000) / 30).astype(np.float32) * 0.1
        self.assertTrue(np.array_equal(sounds.mix(voice, [sounds.Hit("boom", 0.2)], "punch", 1, 0)[:, 0], voice))
        self.assertFalse(np.array_equal(sounds.mix(voice, [sounds.Hit("boom", 0.2)], "punch", 1, 1)[:, 0], voice))


if __name__ == "__main__":
    unittest.main()
