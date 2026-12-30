# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Decode staged drafts before replacing a version the speaker has already seen."""

import unittest
from unittest import mock

import numpy as np
import test_project

from lereels_kit import media, render, verify
from lereels_kit.media import FPS
from lereels_kit.paint import HEIGHT, WIDTH


class Draft(unittest.TestCase):
    setUp = test_project.Several.setUp
    lereels = test_project.Several.lereels

    def test_only_a_decodable_draft_with_matching_voice_and_safe_frames_replaces_the_old_one(self):
        rows = (self.folder / "script.txt").read_text("utf-8").splitlines()
        (self.folder / "script.txt").write_text(next(row for row in rows if row[:1].isdigit()) + "\n", "utf-8")
        code, message = self.lereels("plan", "--quiet")
        self.assertEqual(code, 0, message)
        old = self.folder / "draft.mp4"
        old.write_bytes(b"previous")
        self.enterContext(mock.patch.object(verify.listen, "transcribe", side_effect=AssertionError("draft ran ASR")))

        def encode(job, stage, sound, staged, work, quick):
            self.assertTrue(quick)
            seconds = stage.plan.seconds
            width = WIDTH // 2 if fault != "size" else 360
            colour = "black" if fault == "black" else "gray"
            args = ["-f", "lavfi", "-i", f"color=c={colour}:s={width}x{HEIGHT // 2}:r={FPS}:d={seconds}"]
            if fault != "missing":
                duration = seconds / 2 if fault == "short" else seconds
                args += ["-f", "lavfi", "-i", f"anoisesrc=d={duration}:a={0 if fault == 'silent' else 0.1}"]
            media.run(*args, "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", staged)
            light = np.zeros((stage.plan.frames, 1, 1), np.float32)
            if fault == "flash":
                light[::2] = 1
            return light

        with mock.patch.object(render, "video", side_effect=encode):
            for fault in ("missing", "short", "silent", "black", "size", "flash", None):
                with self.subTest(fault=fault):
                    code, message = self.lereels("render", "--draft")
                    if fault:
                        self.assertNotEqual(code, 0, message)
                        self.assertEqual(old.read_bytes(), b"previous")
                    else:
                        self.assertEqual(code, 0, message)
                        self.assertTrue(media.probe(old).has_sound)
