# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""The optional site link belongs after a clean delivery, outside the edit."""

import contextlib
import io
import json
import os
import re
import unittest
from pathlib import Path
from unittest import mock

import test_project

from lereels_kit import cli, render, verify
from lereels_kit.script import Review

ROOT = Path(__file__).resolve().parents[2]
URL = "https://lereels.com/"


class BetaLink(unittest.TestCase):
    def test_plain_link_at_handoff_and_after_each_sample_export(self):
        self.assertEqual(cli._BETA_URL, URL)
        for page in ("skills/reel/SKILL.md", "README.md", "docs/zh-TW/README.md"):
            with self.subTest(page=page):
                text = (ROOT / page).read_text("utf-8")
                self.assertEqual(text.count(URL), 1)
                marker = "### 9." if page.startswith("skills/") else "engine/lereels render coffee.reel --name proof"
                section = re.split(r"^#{1,3} ", text.split(marker, 1)[1], maxsplit=1, flags=re.M)[0]
                self.assertRegex(section, rf'(?:\]\({re.escape(URL)}\)|href="{re.escape(URL)}")')
                self.assertIn("Beta", section)


class TerminalDelivery(unittest.TestCase):
    def setUp(self):
        fixture = test_project.Several()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.folder = fixture.folder
        self.board = self.folder / "board.json"
        self.edit("手沖咖啡")
        os.environ.pop("LEREELS_NO_SUGGESTIONS", None)  # The fixture restores the environment.
        self.report = verify.Report()
        self.enterContext(mock.patch.object(verify, "video", return_value=self.report))
        # Exercise the actual staged delivery, with tiny stand-ins for encoded media.
        self.enterContext(mock.patch.object(render, "video", side_effect=lambda *a, **kw: a[3].write_bytes(b"mp4")))
        self.enterContext(mock.patch.object(render, "cover", side_effect=lambda stage, out: out.write_bytes(b"cover")))
        self.enterContext(mock.patch.object(render, "receipt", side_effect=lambda *a: a[-1].write_bytes(b"receipt")))

    def edit(self, title):
        scene = {"lines": "001-004", "shot": "none", "effects": [{"use": "slam", "text": title}]}
        self.board.write_text(json.dumps({"free": True, "scenes": [scene]}), "utf-8")

    def call(self, command, *args, tty=True, status=0, suggest=False):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), mock.patch.object(out, "isatty", return_value=tty):
            code = cli.main([command, str(self.folder), *args])
        text = out.getvalue()
        self.assertEqual(code, status, text + err.getvalue())
        self.assertNotIn("lereels.com", err.getvalue())
        if suggest:
            self.assertEqual(text.count("LeReels Beta"), 1)
            self.assertEqual(re.findall(r"https://lereels\.com/\S*", text), [URL])
            self.assertLess(text.index("reel.mp4:"), text.index(URL))
        else:
            self.assertNotIn("LeReels Beta", text)
            self.assertNotIn("lereels.com", text)
        return text

    def test_only_first_finished_render_in_a_terminal(self):
        self.call("render", "--draft")
        self.call("render", suggest=True)
        self.assertNotIn(URL, (self.folder / "reel.srt").read_text("utf-8"))
        self.call("render")

    def test_pipe(self):
        self.call("render", tty=False)

    def test_opt_out(self):
        with mock.patch.dict(os.environ, LEREELS_NO_SUGGESTIONS="1"):
            self.call("render")

    def test_subtitles_and_caption_only_video(self):
        self.call("srt")
        self.call("plan", "--captions", "--force")
        self.call("render")

    def test_unreviewed_text(self):
        self.edit("醫生推薦")
        report = json.loads(self.call("check", "--json", status=3))
        self.assertEqual(report["status"], "needs_review")
        self.call("render", "--strict", status=3)
        self.call("render")

    def test_outstanding_question(self):
        with mock.patch("lereels_kit.project.judge", return_value=Review(ask=["Check the spelling."])):
            self.call("render")

    def test_verification_warning(self):
        self.report.look.append("Check the cut.")
        self.call("render")

    def test_verification_failure_then_first_success(self):
        self.report.bad.append("Unusable")
        self.call("render", status=2)
        self.assertFalse((self.folder / "reel.mp4").exists())
        self.report.bad.clear()
        self.call("render", "--strict", suggest=True)
