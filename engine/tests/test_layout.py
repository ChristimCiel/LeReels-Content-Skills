# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Screen-space checks for readable overlays, separate from the full-bleed picture."""

import unittest
from pathlib import Path

import cv2
import numpy as np

from lereels_kit import Problem
from lereels_kit.board import Board, review
from lereels_kit.captions import MODES
from lereels_kit.cut import Cue, Piece, Plan
from lereels_kit.looks import Look, draw_look
from lereels_kit.stage import Stage, Still
from lereels_kit.text import units

LOOK = draw_look(11, "bold")


def stage(*, safe=True, mode="plain", meter="none", scale=0.5, shot="full", y=1520, captions=True, effects=()):
    look = Look({**LOOK, "grade": "plain", "texture": {}, "caption": {**LOOK["caption"], "mode": mode, "size": 118}})
    text = "*WWW* WWW WWW WWW" if shot == "side" else "*水溫*決定咖啡風味"
    cue = Cue("001", text, 0, 4, [(word, i * 0.2) for i, word in enumerate(units(text.replace("*", "")))], {0})
    plan = Plan([Piece(0, 120)], [cue], 120, 0)
    scene = dict(lines="001", shot=shot, captions=captions, caption_y=y, effects=list(effects))
    spec = dict(scenes=[scene], meter=meter, decor=False)
    if safe is not None:
        spec["safe_area"] = safe
    board = Board(spec, plan.cues, plan.seconds, look, Path("."))
    take = {"size": [1080, 1920], "faces": []}
    return Stage(take, plan, board, look, Still(np.zeros((1920, 1080, 3), np.uint8)), np.zeros(400), scale)


def ink(s, t=1.9):
    """Render the overlay pass on transparent pixels. Include shadows and antialiasing."""
    s.canvas.clear(0)
    s._write(t, s.board.scenes[0], t, True)
    return cv2.extractChannel(s.frame, 3)


class SafeArea(unittest.TestCase):
    def assert_inside(self, mask):
        scale = mask.shape[1] / 1080
        x, y, w, h = cv2.boundingRect(mask)
        self.assertGreater(np.count_nonzero(mask > 127), 500 * scale**2)
        self.assertGreaterEqual(x, 60 * scale)
        self.assertGreaterEqual(y, 150 * scale)
        self.assertLessEqual(x + w, 1020 * scale)
        self.assertLessEqual(y + h, 1540 * scale)
        return x, y, w, h

    def test_all_caption_modes_at_both_edges(self):
        for mode in MODES:
            for shot, y in (("full", 1520), ("side", 150)):
                with self.subTest(mode=mode, shot=shot):
                    s = stage(mode=mode, shot=shot, y=y)
                    self.assert_inside(ink(s))
                    self.assert_inside(ink(s, 0.1))

    def test_first_frame_of_oversized_entrances_at_export_size(self):
        for mode in ("comic", "outline", "strip"):
            with self.subTest(mode=mode):
                s = stage(mode=mode, scale=1)
                self.assert_inside(ink(s, 0))

    def test_meters_remain_visible_and_advance(self):
        for kind in ("top", "parts", "bottom"):
            with self.subTest(kind=kind):
                s = stage(meter=kind, captions=False)
                s.board.parts = [0, 1, 2.5]
                early, late = ink(s, 0.5), ink(s, 3)
                self.assert_inside(early)
                _, y, w, h = self.assert_inside(late)
                self.assertGreater(w, 400)
                if kind == "bottom":
                    self.assertEqual(y + h, 1540 * s.scale)
                else:
                    self.assertEqual(y, 150 * s.scale)
                self.assertGreater(np.count_nonzero(late > 200), np.count_nonzero(early > 200))

    def test_legacy_boards_keep_the_original_layout(self):
        legacy = ink(stage(safe=None, mode="bar"))
        np.testing.assert_array_equal(legacy, ink(stage(safe=False, mode="bar")))
        self.assertGreater(np.count_nonzero(legacy[770:]), 500)
        self.assert_inside(ink(stage(mode="bar")))
        with self.assertRaisesRegex(Problem, "safe_area"):
            stage(safe="false")

    def test_a_moving_group_is_repositioned_whole_and_can_be_replayed(self):
        badge = [{"rect": [240, 110], "fill": "white"}, {"text": "92", "size": 72, "fill": "black", "in": "none"}]
        group = {"group": [{"group": badge}], "x": [[0, 30], [2, 1050]], "y": 1740}
        s = stage(captions=False, effects=[{"made": "badge", "layers": [group]}])
        first = s.draw(0).copy()
        last = s.draw(60).copy()
        boxes = [self.assert_inside(cv2.extractChannel(frame, 0)) for frame in (first, last)]
        self.assertGreater(boxes[1][0] - boxes[0][0], 200)
        self.assertGreater(boxes[0][2], 70)
        self.assertAlmostEqual(boxes[0][2], boxes[1][2], delta=1)
        np.testing.assert_array_equal(first, s.draw(0))

    def test_lower_thirds_leave_the_caption_clear(self):
        caption = ink(stage(mode="bar"))
        for kind in ("ticker", "ribbon"):
            with self.subTest(kind=kind):
                s = stage(mode="bar", effects=[{"use": kind, "text": "Cool the water"}])
                scene = s.board.scenes[0]
                s.canvas.clear(0)
                s._layers(scene, 1.9, "front", s._env(scene, 1.9))
                overlay = cv2.extractChannel(s.frame, 3)
                self.assert_inside(overlay)
                self.assertFalse(np.any((overlay > 0) & (caption > 0)))
                np.testing.assert_array_equal(ink(s), np.maximum(overlay, caption))

    def test_full_frame_artwork_still_reaches_every_edge(self):
        for z in ("back", "over"):
            with self.subTest(z=z):
                art = {"rect": [1080, 1920], "z": z, "fill": "white"}
                s = stage(captions=False, effects=[{"made": "wash", "layers": [art]}])
                scene = s.board.scenes[0]
                s.canvas.clear(0)
                s._layers(scene, 1, z, s._env(scene, 1))
                self.assertTrue(np.all(s.frame[..., 3] == 255))

    def test_title_below_top_shot_does_not_jump_on_the_speaker(self):
        title = {"use": "title", "text": "手沖咖啡\n*喝起來苦*", "style": "stack"}
        s = stage(shot="top", y=955, effects=[title])
        scene = s.board.scenes[0]
        s.canvas.clear(0)
        s._layers(scene, 1, "front", s._env(scene, 1))
        _, y, _, _ = self.assert_inside(cv2.extractChannel(s.frame, 3))
        self.assertGreater(y, 955 * s.scale)

    def test_inspection_separates_overlays_and_flags_missing_artwork(self):
        card = {"panel": [210, 80], "x": 400, "y": 350, "in": "none", "z": "over"}
        effects = [{"made": name, "layers": [card], "why": "Compare the two readings."} for name in ("first", "second")]
        s = stage(effects=effects)
        self.assertIn("lie on top of each other", " ".join(review(s.board, s, "", []).stop))
        effects[0]["layers"] = [{**card, "x": 9000}]
        s = stage(effects=effects)
        self.assertIn("no visible artwork", " ".join(review(s.board, s, "", []).stop))


if __name__ == "__main__":
    unittest.main()
