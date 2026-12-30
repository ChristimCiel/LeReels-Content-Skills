# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Quiet plans keep the speaker's pace and remove decorative motion, independently of the chosen look."""

import unittest

import numpy as np
import test_project

from lereels_kit.media import FPS
from lereels_kit.project import open_stage
from lereels_kit.render import Job, hits


class Quiet(unittest.TestCase):
    setUp = test_project.Several.setUp
    lereels = test_project.Several.lereels

    def test_plain_still_captions_without_a_hook_or_sound_cues(self):
        code, message = self.lereels("plan", "--quiet", "--look", "comic")
        self.assertEqual(code, 0, message)
        opened = open_stage(Job(str(self.folder), None, None, None, None, 0.3))
        self.assertEqual(opened.board.raw["pace"], "original")
        self.assertEqual(opened.plan.tail, 0)
        self.assertEqual(opened.board.goal, "remember")
        self.assertEqual(opened.board.meter, "none")
        self.assertEqual(hits(opened.stage), [])
        self.assertTrue(all(s.role == "point" and not s.decor and not s.layers and s.cut == "cut" for s in opened.board.scenes))
        self.assertEqual(opened.stage.look["direction"], "comic")
        self.assertTrue(all(c.mode == "plain" for c in opened.stage.captions))
        cue = next(c for c in opened.plan.cues if c.t1 - c.t0 > 0.3)
        first = int(cue.t0 * FPS) + 1
        np.testing.assert_array_equal(opened.stage.draw(first).copy(), opened.stage.draw(first + 6))
        self.assertIn("0 texts on the screen", self.lereels("receipt")[1])

    def test_rejects_an_added_hook_or_call_to_action_and_respects_explicit_pace(self):
        for conflicting in ("--hook", "--goal"):
            code, message = self.lereels("plan", "--quiet", conflicting, "comment")
            self.assertNotEqual(code, 0, message)
            self.assertIn("--quiet", message)
            self.assertFalse((self.folder / "board.json").exists())
        code, message = self.lereels("plan", "--quiet", "--pace", "calm")
        self.assertEqual(code, 0, message)
        self.assertEqual(open_stage(Job(str(self.folder), None, None, None, None, 0.3)).board.raw["pace"], "calm")
