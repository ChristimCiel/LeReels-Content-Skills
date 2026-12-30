# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""One recording, several videos: every one of them has files of its own."""

import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from talk import take

from lereels_kit import cli, media, script
from lereels_kit.project import Project, recent


class Several(unittest.TestCase):
    def setUp(self):
        box = tempfile.TemporaryDirectory()
        self.addCleanup(box.cleanup)
        home = mock.patch.dict(os.environ, {"LEREELS_HOME": str(Path(box.name) / "home")})
        home.start()
        self.addCleanup(home.stop)
        self.folder = Path(box.name) / "talk.reel"
        (self.folder / ".work").mkdir(parents=True)
        made, _ = take()
        words = made["words"]
        sound, noise = np.zeros(int((words[-1]["a"] + 1) * media.RATE), np.float32), np.random.default_rng(1)
        for w in words:
            a, b = int(w["a"] * media.RATE), int(w.get("b", w["a"] + 0.19) * media.RATE)
            sound[a:b] = noise.normal(0, 0.1, b - a)
        np.save(self.folder / ".work" / "sound.npy", sound)
        lines, text = script.draft(words, [], [])
        whole = {"kit": "0", "recording": "talk.m4a", "seconds": len(sound) / media.RATE, "size": [0, 0], "language": "zh", "terms": [], "words": words, "notes": [], "lines": lines, "faces": [], "cut": False}
        (self.folder / ".work" / "take.json").write_text(json.dumps(whole, ensure_ascii=False), "utf-8")
        (self.folder / "script.txt").write_text(text, "utf-8")

    def lereels(self, *args, folder=None) -> tuple[int, str]:
        with contextlib.redirect_stdout(io.StringIO()) as said:
            code = cli.main([args[0], str(folder or self.folder), *args[1:]])
        return code, said.getvalue()

    def test_edited_subtitles_follow_the_board_and_reject_a_conflicting_override(self):
        self.assertEqual(self.lereels("plan", "--captions", "--pace", "calm")[0], 0)
        board = self.folder / "board.json"
        self.assertEqual(self.lereels("srt")[0], 0)
        other = self.folder / "other.srt"
        self.assertEqual(self.lereels("srt", "--board", str(board), "--out", str(other))[0], 0)
        self.assertEqual(other.read_bytes(), (self.folder / "captions.srt").read_bytes())
        self.assertEqual(self.lereels("srt", "--board", str(board), "--pace", "tight")[0], 2)

    def test_a_named_video_leaves_the_first_one_alone(self):
        rows = [row for row in (self.folder / "script.txt").read_text("utf-8").splitlines() if row[:1].isdigit()]
        (self.folder / "b.txt").write_text("\n".join(rows[3:12]), "utf-8")
        self.assertEqual(self.lereels("plan", "--energy", "calm")[0], 0)
        first = (self.folder / "board.json").read_text("utf-8")
        code, said = self.lereels("plan", "--name", "b", "--energy", "calm")
        self.assertEqual(code, 0, said)
        self.assertIn("--name b", said)  # the next step is for the same video
        self.assertTrue((self.folder / "b.json").is_file() and (self.folder / "b-look.json").is_file())
        self.assertEqual((self.folder / "board.json").read_text("utf-8"), first)
        self.assertNotEqual(Project(self.folder).seed(), Project(self.folder, "b").seed())

    def test_the_receipt(self):
        self.assertEqual(self.lereels("plan", "--energy", "calm")[0], 0)
        code, said = self.lereels("receipt")
        self.assertEqual(code, 0, said)
        self.assertRegex(said, r"(?m)^SAID +\d+:\d\d  scene \d")
        self.assertRegex(said, r"\d+ texts on the screen: \d+ were said, \d+ were not")
        self.assertTrue((self.folder / "receipt.jpg").is_file())
        board = json.loads((self.folder / "board.json").read_text("utf-8"))
        board["scenes"][0]["effects"][0] = {"use": "slam", "text": "醫生推薦"}
        (self.folder / "board.json").write_text(json.dumps(board, ensure_ascii=False), "utf-8")
        self.assertRegex(self.lereels("receipt")[1], r"(?m)^NOT SAID .*醫生推薦")
        self.assertIn("were not", self.lereels("check")[1])

    def test_captions_alone_have_nothing_to_account_for(self):
        self.assertEqual(self.lereels("plan", "--captions")[0], 0)
        self.assertIn("0 texts on the screen", self.lereels("receipt")[1])

    def test_a_look_to_be_known_by(self):
        code, said = self.lereels("plan", "--energy", "calm", "--look", "mine")
        self.assertEqual(code, 2)  # nothing was kept yet
        self.assertIn("lereels keep", said)
        self.lereels("plan", "--energy", "calm", "--look", "retro")
        look = json.loads((self.folder / "look.json").read_text("utf-8"))
        self.assertEqual(look["direction"], "retro")
        self.assertEqual(self.lereels("keep")[0], 0)
        code, said = self.lereels("looks", "--count", "2")
        self.assertEqual(code, 0, said)
        self.assertRegex(said, r"(?m)^A .*The look this person kept$")
        offers = json.loads(Project(self.folder).offers.read_text("utf-8"))
        self.assertEqual((len(offers), offers[0]), (2, look))
        self.assertNotEqual(offers[1]["direction"], "retro")
        self.lereels("plan", "--name", "b", "--script", str(self.folder / "script.txt"), "--energy", "calm", "--look", "mine")
        self.assertEqual(json.loads((self.folder / "b-look.json").read_text("utf-8")), look)

    def test_a_second_video_may_take_a_style_from_the_first_sheet(self):
        self.lereels("looks", "--count", "2")
        shutil.copy(self.folder / "script.txt", self.folder / "c.txt")
        code, said = self.lereels("plan", "--name", "c", "--captions", "--look", "B")
        self.assertEqual(code, 0, said)
        offers = json.loads(Project(self.folder).offers.read_text("utf-8"))
        self.assertEqual(json.loads((self.folder / "c-look.json").read_text("utf-8")), offers[1])

    def test_an_app_that_only_lets_us_write_into_the_working_folder(self):
        """Codex runs commands like that. A second video still gets another style, and only `keep` has to ask."""
        with mock.patch.dict(os.environ, {"LEREELS_HOME": str(self.folder / "script.txt" / "home")}):  # nobody can write there
            for name in ("one", "two"):
                folder = shutil.copytree(self.folder, self.folder.parent / f"{name}.reel")
                code, said = self.lereels("plan", "--energy", "calm", folder=folder)
                self.assertEqual(code, 0, said)
            looks = [json.loads((self.folder.parent / f"{name}.reel" / "look.json").read_text("utf-8"))["direction"] for name in ("one", "two")]
            self.assertNotEqual(*looks)
            self.assertEqual(recent(self.folder.parent), looks)
            self.assertEqual(Project(self.folder).seed(), Project(self.folder).seed())
            with mock.patch("pathlib.Path.mkdir", side_effect=PermissionError(1, "Operation not permitted", "/home/look.json")):
                code, said = self.lereels("keep", "--name", "b")
                self.assertEqual(code, 2)  # there is no look for b
                shutil.copy(self.folder.parent / "one.reel" / "look.json", self.folder / "look.json")
                code, said = self.lereels("keep")
            self.assertEqual(code, 2)
            self.assertIn("run it again with permission", said)

    def test_a_look_nobody_knows_is_explained(self):
        for name in ("A", "shiny"):  # A is a letter on the style sheet, and there is none yet
            code, said = self.lereels("plan", "--energy", "calm", "--look", name)
            self.assertEqual(code, 2)
            self.assertIn("lereels looks", said)
            self.assertIn("retro", said)
        self.assertFalse((self.folder / "board.json").exists())

    def test_a_missing_script_is_explained(self):
        code, said = self.lereels("plan", "--name", "c")
        self.assertEqual(code, 2)
        self.assertIn("script.txt", said)
        self.assertEqual(self.lereels("plan", "--name", "../c")[0], 2)


if __name__ == "__main__":
    unittest.main()
