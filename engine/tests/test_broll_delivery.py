# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Keep the B-roll source notes and the reviewed MP4 together."""

import hashlib
import json
import unittest
from unittest import mock

import test_project
from lereels_kit import media, render, verify


class BrollDelivery(unittest.TestCase):
    def setUp(self):
        fixture = test_project.Several()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.call, self.folder = fixture.lereels, fixture.folder
        self.assertEqual(self.call("plan", "--captions")[0], 0)
        self.board = self.folder / "board.json"
        self.data = json.loads(self.board.read_text("utf-8"))
        self.scene = {"lines": "001", "effects": [], "broll": "door.mp4", "broll_source": "creator"}
        self.data["scenes"] = [self.scene]
        self.board.write_text(json.dumps(self.data), "utf-8")
        media.run("-f", "lavfi", "-i", "color=c=white:s=64x64:r=10:d=30", "-an", self.folder / "door.mp4")
        self.findings = verify.Report()
        self.enterContext(mock.patch.object(verify, "video", return_value=self.findings))
        self.enterContext(mock.patch.object(render, "video", side_effect=lambda *a, **kw: a[3].write_bytes(b"mp4")))
        self.enterContext(mock.patch.object(render, "cover", side_effect=lambda stage, out: out.write_bytes(b"cover")))

    def test_receipt_follows_review_and_staged_delivery(self):
        self.scene.update(broll_source="https://example.org/door", broll_terms="Credit camera operator")
        self.board.write_text(json.dumps(self.data), "utf-8")
        self.assertEqual(self.call("render", "--draft")[0], 0)
        draft = (self.folder / "draft.broll.txt").read_text("utf-8")
        self.assertIn("pending review", draft)
        self.assertIn("NON-COMMERCIAL ONLY", draft)
        self.assertIn(self.scene["broll_terms"], draft)
        self.assertIn(self.scene["broll_source"], draft)
        self.assertNotIn(str(self.folder), draft)
        revision = json.loads(self.call("check", "--json")[1])["revision"]
        self.assertEqual(self.call("render", "--reviewed", revision)[0], 0)
        notes = self.folder / "reel.broll.txt"
        previous = notes.read_text("utf-8")
        self.assertIn(hashlib.sha256(b"mp4").hexdigest(), previous)
        self.assertIn(revision + " · reviewed", previous)
        self.scene.update(broll_source="creator", broll_terms="Film by Kai")
        self.board.write_text(json.dumps(self.data), "utf-8")
        self.findings.bad.append("decode failure")
        self.assertNotEqual(self.call("render")[0], 0)
        self.assertEqual(notes.read_text("utf-8"), previous)
        self.findings.bad.clear()
        self.assertEqual(self.call("render")[0], 0)
        current = notes.read_text("utf-8")
        self.assertIn("Film by Kai", current)
        self.assertNotIn("NON-COMMERCIAL", current)
        self.data["scenes"] = []
        self.board.write_text(json.dumps(self.data), "utf-8")
        self.assertNotEqual(self.call("render")[0], 0)
        self.assertEqual(notes.read_text("utf-8"), current)
        self.assertEqual(self.call("render", "--out", str(self.folder / "other.mp4"))[0], 0)
        self.assertFalse((self.folder / "other.broll.txt").exists())

    def test_avoid_private_links_and_unrelated_files(self):
        self.scene.update(broll_source="https://example.org/door?token=private", broll_terms="credit")
        self.board.write_text(json.dumps(self.data), "utf-8")
        code, message = self.call("render")
        self.assertNotEqual(code, 0)
        self.assertNotIn("?token=private", message)
        self.scene.update(broll_source="creator")
        self.board.write_text(json.dumps(self.data), "utf-8")
        stray = self.folder / "reel.broll.txt"
        stray.write_text("someone else's notes", "utf-8")
        self.assertNotEqual(self.call("render")[0], 0)
        self.assertEqual(stray.read_text("utf-8"), "someone else's notes")
        self.assertFalse((self.folder / "reel.mp4").exists())
