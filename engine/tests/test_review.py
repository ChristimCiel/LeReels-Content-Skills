# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Exercise the CLI against generated speech timings without sending or storing a report."""

import json
import unittest
from unittest import mock

import cv2
import numpy as np
import test_project

from lereels_kit.versions import referenced_assets


class ReviewFlow(unittest.TestCase):
    def setUp(self):
        fixture = test_project.Several()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.call, self.folder = fixture.lereels, fixture.folder
        self.board = self.folder / "board.json"

    def status(self, code, word, *flags):
        actual, text = self.call("check", "--json", *flags)
        data = json.loads(text)
        self.assertEqual((actual, data["status"], data["schema"]), (code, word, 1), text)
        return data

    def caption_id(self, text, caption):
        # A wrap earlier in the recording can renumber the rest of the draft.
        rows = [line.split(" | ") for line in text.splitlines() if line[:3].isdigit()]
        matches = [row[0] for row in rows if row[2] == caption]
        self.assertEqual(len(matches), 1, caption)
        return matches[0]

    def change_title(self, text, **fields):
        board = json.loads(self.board.read_text("utf-8"))
        board["free"] = True  # Isolate content policy from the synthetic draft’s visual style.
        board["scenes"][0]["effects"][0] = {"use": "slam", "text": text, **fields}
        self.board.write_text(json.dumps(board), "utf-8")

    def test_error_and_clean_check(self):
        self.status(2, "error")
        self.assertEqual(self.call("plan", "--captions")[0], 0)
        data = self.status(0, "pass")
        self.assertFalse(data["reviewed"])
        self.assertEqual(data["receipt"], [])
        self.board.write_text("invalid", "utf-8")
        self.status(2, "error")

    def test_speaker_must_review_every_change(self):
        self.assertEqual(self.call("plan", "--energy", "calm")[0], 0)
        self.change_title("醫生推薦")
        data = self.status(3, "needs_review")
        self.assertTrue(any(x["kind"] == "new" for x in data["receipt"]))
        rev = data["revision"]
        self.assertTrue(self.status(0, "pass", "--reviewed", rev)["reviewed"])
        self.assertEqual(self.call("variant", "--name", "edited")[0], 0)
        self.status(3, "needs_review", "--reviewed", rev, "--name", "edited")
        self.assertIn("No differences", self.call("compare", "--name", "edited")[1])
        self.change_title("新的結尾", confirmed=True)
        changed = self.status(3, "needs_review", "--reviewed", rev)
        self.assertNotEqual(rev, changed["revision"])
        self.assertIn("Lines", self.call("compare", "--name", "edited")[1])
        with mock.patch("lereels_kit.render.video") as video:
            self.assertEqual(self.call("render", "--strict")[0], 3)
            self.assertEqual(self.call("render", "--reviewed", rev)[0], 3)
            video.assert_not_called()

    def test_review_cannot_bypass_a_block(self):
        self.call("plan", "--energy", "calm")
        self.change_title("$999999")
        data = self.status(1, "blocked")
        self.assertTrue(any("999999" in issue for issue in data["blocked"]))
        self.status(1, "blocked", "--reviewed", data["revision"])

    def test_spelling_hints_never_confirm_unspoken_names_or_figures(self):
        self.assertEqual(self.call("plan", "--energy", "calm")[0], 0)
        take = self.folder / ".work/take.json"
        take.write_text(json.dumps({**json.loads(take.read_text("utf-8")), "terms": ["Velqora", "999999"]}), "utf-8")
        for label in ("Velqora", "999999"):
            with self.subTest(label=label):
                self.change_title(label)
                blocked = self.status(1, "blocked")
                self.assertTrue(any(label.lower() in issue.lower() for issue in blocked["blocked"]))
                self.assertTrue(any(x["text"] == label and x["kind"] == "new" for x in blocked["receipt"]))
                self.status(1, "blocked", "--reviewed", blocked["revision"])
                self.change_title(label, confirmed=True)
                explicit = self.status(3, "needs_review")
                self.assertTrue(any(x["text"] == label and x["kind"] == "confirmed" for x in explicit["receipt"]))
                self.assertFalse(explicit["reviewed"])

    def test_media_changes_invalidate_approval(self):
        self.call("plan", "--captions")
        rev = self.status(0, "pass")["revision"]
        with (self.folder / ".work/sound.npy").open("ab") as sound:
            sound.write(b"changed")
        self.status(3, "needs_review", "--reviewed", rev)
        data = {"scenes": [{"effects": [{"use": "photo", "file": "still.png"}, {"layers": [{"image": "drawing.png"}]}]}], "music": "audio.wav"}
        self.assertEqual(set(referenced_assets(data)), {"still.png", "drawing.png", "audio.wav"})

    def test_cutaway_review_and_pixels(self):
        from lereels_kit.project import open_stage
        from lereels_kit.render import Job

        self.call("plan", "--captions")
        raw = json.loads(self.board.read_text())
        clip = self.folder / "door.mp4"
        scene = {"lines": "001", "effects": []}
        raw["scenes"] = [scene]
        scene.update(broll=clip.name, broll_in=0.5)
        self.board.write_text(json.dumps(raw))
        self.status(2, "error")
        scene["broll_source"] = "https://example.org/door"
        self.board.write_text(json.dumps(raw))
        self.status(2, "error")
        scene["broll_terms"] = "Credit camera operator"
        self.board.write_text(json.dumps(raw))
        self.status(2, "error")

        def write_clip(color):
            writer = cv2.VideoWriter(str(clip), cv2.VideoWriter_fourcc(*"mp4v"), 10, (128, 64))
            for n in range(300):
                frame = np.zeros((64, 128, 3), np.uint8)
                if n >= 5:
                    frame[:] = color
                    frame[:, :24] = (0, 230, 0)
                writer.write(frame)
            writer.release()

        write_clip((0, 0, 240))
        data = self.status(3, "needs_review")
        self.assertIn("NON-COMMERCIAL ONLY", str(data["review"]))
        self.status(0, "pass", "--reviewed", data["revision"])
        stage = open_stage(Job(str(self.folder), None, None, None, None, 0.2)).stage
        frame = stage.draw(3)
        self.assertGreater(frame[192, 108, 0], 180)
        self.assertGreater(frame[192, 12, 1], 180)  # subject at the far left survives landscape fitting
        scene["broll_fit"] = "cover"
        self.board.write_text(json.dumps(raw))
        cropped = open_stage(Job(str(self.folder), None, None, None, None, 0.2)).stage
        self.assertGreater(cropped.draw(3)[20, 20, 0], 180)
        # A silent insert must keep white text readable even when the main take is audio only.
        first = cropped.captions[0]
        with mock.patch.object(first, "draw", wraps=first.draw) as draw:
            cropped.draw(round(first.cue.t0 * 30) + 1)
            self.assertTrue(draw.call_args.args[3])
        scene["broll_fit"] = "invalid"
        self.board.write_text(json.dumps(raw))
        self.status(2, "error")
        scene.pop("broll_fit")
        self.board.write_text(json.dumps(raw))
        write_clip((240, 0, 0))
        self.status(3, "needs_review", "--reviewed", data["revision"])
        scene.update(broll_source="creator", broll_in=31)
        self.board.write_text(json.dumps(raw))
        self.status(2, "error")
        scene.update(broll_in=0, broll="../door.mp4")
        self.board.write_text(json.dumps(raw))
        self.status(2, "error")

    def test_cutaway_phone_timing_and_working_copy(self):
        from types import SimpleNamespace

        from lereels_kit import media
        from lereels_kit.stage import Cutaway

        # Red for one second at 30 fps, blue for two at 10 fps. The average
        # rate would hold the first colour long after the actual cut.
        original = self.folder / "phone.mov"
        media.run(
            "-f", "lavfi", "-i", "color=red:s=96x64:r=30:d=1",
            "-f", "lavfi", "-i", "color=blue:s=96x64:r=10:d=2",
            "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0", "-fps_mode", "vfr", "-c:v", "libx264", original,
        )
        scene = SimpleNamespace(raw={"broll": original.name, "broll_in": 0.8}, t0=3.0, t1=4.0, index=2)
        with mock.patch.object(media, "working_copy", wraps=media.working_copy) as prepare:
            clip = Cutaway(self.folder, scene)
            self.assertEqual(clip.file.parent, self.folder / ".work")
            frame = np.empty((160, 90, 4), np.uint8)
            for t, channel in ((0.2, 2), (0.2 - 1 / media.FPS, 0), (0.25, 2)):
                clip.paint(frame, t)
                self.assertGreater(frame[80, 45, channel], 180)
            self.assertEqual(Cutaway(self.folder, scene).file, clip.file)
            prepare.assert_called_once()

    def test_verification_failure_preserves_previous_delivery(self):
        self.call("plan", "--captions")
        final = self.folder / "reel.mp4"
        final.write_bytes(b"previous")
        with mock.patch("lereels_kit.render.video"), mock.patch("lereels_kit.render.cover"), mock.patch("lereels_kit.verify.video") as verify:
            verify.return_value.bad = ["unusable"]
            self.assertNotEqual(self.call("render")[0], 0)
        self.assertEqual(final.read_bytes(), b"previous")
        self.assertFalse(final.with_suffix(".srt").exists())

    def test_explicit_look_and_working_files_must_be_readable(self):
        self.call("plan", "--captions")
        self.status(2, "error", "--look", str(self.folder / "nowhere.json"))
        take = self.folder / ".work/take.json"
        original = take.read_bytes()
        take.write_text(json.dumps({**json.loads(original), "size": [540, 960]}), "utf-8")
        self.status(2, "error")
        take.write_bytes(original)
        photo = self.folder / ".work/photo.png"
        photo.touch()
        self.status(2, "error")
        photo.unlink()
        (self.folder / ".work/sound.npy").write_bytes(b"")
        self.status(2, "error")

    def test_a_note_cannot_silently_change_a_negative_to_a_positive(self):
        self.call("plan", "--captions")
        script = self.folder / "script.txt"
        text = script.read_text("utf-8")
        original_id = self.caption_id(text, "不是豆子的問題")
        for note in ("not confirmed", "unconfirmed", "not OK", "OK?"):
            with self.subTest(note=note):
                script.write_text(text.replace("不是豆子的問題", "是豆子的問題 | " + note), "utf-8")
                self.status(1, "blocked")
        script.write_text(text.replace("不是豆子的問題", "是豆子的問題 | confirmed"), "utf-8")
        data = self.status(3, "needs_review")
        self.assertIn(f"Review manually confirmed script lines: {original_id}.", data["review"])

    def test_string_false_is_not_an_approval(self):
        self.call("plan", "--energy", "calm")
        self.change_title("$999999", confirmed="false")
        self.status(2, "error")
        self.board.write_text('{"confirmed": "false", "scenes": []}', "utf-8")
        self.status(2, "error")

    def test_compare_warns_about_downstream_reseed_after_a_split(self):
        self.call("plan", "--energy", "calm")
        board = json.loads(self.board.read_bytes())
        board["scenes"] = [{"lines": ids, "shot": "none"} for ids in ("001-003", "004-006", "007-009")]
        self.board.write_text(json.dumps(board), "utf-8")
        self.assertEqual(self.call("variant", "--name", "split")[0], 0)
        board["scenes"][:1] = [{"lines": ids, "shot": "none"} for ids in ("001", "002-003")]
        (self.folder / "split.json").write_text(json.dumps(board), "utf-8")
        code, message = self.call("compare", "--name", "split")
        self.assertEqual(code, 0, message)
        self.assertIn("004-006 changed", message)

    def test_compare_shows_caption_only_replacement_with_no_effects(self):
        self.assertEqual(self.call("plan", "--captions")[0], 0)
        self.assertEqual(self.call("variant", "--name", "edited")[0], 0)
        target = self.folder / "edited.txt"
        original = target.read_text("utf-8")
        original_id = self.caption_id(original, "不是豆子的問題")
        ending_id = self.caption_id(original, "再挑豆子")
        target.write_text(original.replace("豆子", "荳子"), "utf-8")
        code, message = self.call("compare", "--name", "edited")
        self.assertEqual(code, 0)
        self.assertIn(f"Caption {original_id}: ['不是豆子的問題'] -> ['不是荳子的問題']", message)
        self.assertIn(f"Caption {ending_id}: ['再挑豆子'] -> ['再挑荳子']", message)

    def test_updated_receipt_invalidates_an_earlier_review_of_identical_files(self):
        self.call("plan", "--energy", "calm")
        self.change_title("醫生推薦")
        with mock.patch("lereels_kit.review.account", return_value=([], [])):
            previous = json.loads(self.call("check", "--json")[1])
        latest = self.status(3, "needs_review", "--reviewed", previous["revision"])
        self.assertNotEqual(previous["revision"], latest["revision"])
        self.assertFalse(latest["reviewed"])

    def test_failed_receipt_does_not_replace_a_good_preview(self):
        self.call("plan", "--energy", "calm")
        self.change_title("測試")
        preview = self.folder / "preview.jpg"
        preview.write_bytes(b"old")
        with mock.patch("lereels_kit.render.receipt", side_effect=OSError("disk full")):
            self.assertEqual(self.call("preview")[0], 2)
        self.assertEqual(preview.read_bytes(), b"old")

    def test_external_preview_waits_for_its_matching_receipt(self):
        self.call("plan", "--energy", "calm")
        root = self.folder.parent / "outside" / "frame.jpg"
        with mock.patch("lereels_kit.render.receipt", side_effect=OSError("disk full")):
            self.assertEqual(self.call("preview", "--out", str(root))[0], 2)
        self.assertFalse(root.exists())
        self.assertFalse((self.folder / "receipt.jpg").exists())

    def test_blocked_preview_preserves_the_previous_pair(self):
        self.call("plan", "--energy", "calm")
        self.change_title("567891")
        for path in ("preview.jpg", "receipt.jpg"):
            (self.folder / path).write_bytes(b"old")
        self.assertEqual(self.call("preview")[0], 1)
        for path in ("preview.jpg", "receipt.jpg"):
            self.assertEqual((self.folder / path).read_bytes(), b"old")
