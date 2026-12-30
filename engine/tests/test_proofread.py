# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""The editor can check context before a plan exists, without changing the source or approving any text."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from lereels_kit import cli, listen, media, proofread
from lereels_kit.project import Project


class Proofread(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "first take.reel"
        self.project = Project(self.folder)
        self.project.work.mkdir(parents=True)
        self.proof = self.folder / "proof.txt"
        self.take = {
            "language": "en", "terms": [],
            "words": [{"s": s, "t": s, "a": k / 2, "b": k / 2 + 0.3, "p": ""}
                      for k, s in enumerate("turnurn it off only if it is ready".split())],
            "lines": [{"id": "001", "from": 0, "to": 3}, {"id": "002", "from": 3, "to": 8}],
            "notes": [{"from": 0, "to": 1, "alt": "turn", "number": False, "added": False}],
        }
        self.script = "# One take\n001 | 0.0 | turnurn it off | ? turnurn / turn\n002 | 1.5 | only if it is ready\n"
        self.save()

    def save(self):
        self.project.script.write_text(self.script, "utf-8")
        self.project.take_file.write_text(json.dumps(self.take), "utf-8")

    def call(self, *args, code=0):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            actual = cli.main(["proofread", str(self.folder), "--json", *args])
        self.assertEqual(actual, code, out.getvalue())
        result = json.loads(out.getvalue())
        self.assertEqual(result["schema"], 1)
        return result

    def test_source_match_happens_before_writing_and_works_across_renames(self):
        from lereels_kit.project import recording_digest

        original = self.folder.parent / "voice.wav"
        original.write_bytes(b"first word - one - last word")
        self.take.update(recording=original.name, recording_sha256=recording_digest(original))
        self.save()
        moved = original.rename(self.folder.parent / "renamed.wav")
        good = self.call("--source", str(moved))
        self.assertTrue(good["source_verified"])
        self.assertNotIn(self.take["recording_sha256"], json.dumps(good))
        self.assertNotIn(str(moved), json.dumps(good))
        moved.write_bytes(b"first word - two - last word")
        error = self.call("--source", str(moved), "--save-as", "proof", code=2)
        self.assertIn("Different recording", error["error"])
        self.assertFalse(self.proof.exists())

    def test_unverified_legacy_script_still_opens(self):
        self.assertIsNone(self.call()["source_verified"])
        self.assertIn("older project", self.call("--source", "absent.wav", code=2)["error"])

    def test_delivery_uses_original_evidence_without_guessing_a_personality(self):
        self.take["words"][3]["a"] = 1.94
        self.save()
        data = self.call()["delivery"]
        self.assertEqual(data["pauses"], [{"after": "001", "seconds": 0.64}])
        self.assertEqual(data["words_per_minute"], round(8 * 60 / 3.8))
        self.assertEqual(proofread._delivery({}, "en"), {})
        self.assertEqual(proofread._delivery({"001": {"start": 1, "end": 3, "text": "好慢啊"}}, "zh")["han_per_minute"], 90)

    def test_resume_identifies_the_take_alongside_its_words(self):
        self.take.update(recording="first take.wav", seconds=4.2)
        self.save()
        report = self.call()
        self.assertEqual(report["recording"], "first take.wav")
        self.assertEqual(report["recording_seconds"], 4.2)
        self.assertEqual(report["source"][1]["text"], "only if it is ready")
        self.assertIn("first take.wav", proofread.summary(report))

    def test_read_only_then_copy_one_backed_repair(self):
        before = self.project.take_file.read_bytes()
        with mock.patch.object(listen, "_recognizer", side_effect=AssertionError):
            view = self.call()
            self.assertEqual(view["status"], "review")
            self.assertEqual(view["repairs"][0]["after"], "turn it off")
            self.assertFalse(self.proof.exists())
            result = self.call("--expect", view["revision"], "--save-as", "proof")
        self.assertEqual(result["saved_as"], "proof")
        self.assertEqual(self.project.script.read_text(), self.script)
        self.assertEqual(self.project.take_file.read_bytes(), before)
        self.assertEqual(self.proof.read_text(), self.script.replace("turnurn it off | ? turnurn / turn", "turn it off"))
        self.assertEqual(self.proof.stat().st_mode & 0o077, 0)
        self.assertEqual(self.call("--name", "proof")["repairs"], [])
        self.assertFalse(self.project.board.exists())

    def test_repairs_require_unchanged_unambiguous_text(self):
        for changed in ("*turnurn* it off", "turnurn it on", "turn it off"):
            self.project.script.write_text(self.script.replace("turnurn it off", changed))
            self.assertFalse(self.call()["repairs"])
        for note in ("confirmed", "? turnurn / turn; keep this", "?", "? change something else"):
            self.project.script.write_text(self.script.replace("? turnurn / turn", note))
            self.assertFalse(self.call()["repairs"])
        self.take["terms"] = ["Turnurn"]
        self.save()
        self.assertFalse(self.call()["repairs"])
        self.take["terms"] = []
        self.take["notes"].append({**self.take["notes"][0], "alt": "turns"})
        self.save()
        self.assertFalse(self.call()["repairs"])

    def test_primary_only_speech_stays_flagged_across_line_breaks(self):
        self.take["notes"] = [{"from": 0, "to": 7, "alt": "", "number": False, "added": False, "uncertain": True}]
        self.save()
        self.assertTrue(all(row["uncertain"] for row in self.call()["source"]))
        self.take["words"][2]["p"] = ","
        spans, draft = proofread.script.draft(self.take["words"], self.take["notes"], [])
        self.assertGreaterEqual(len(spans), 2)
        for line in proofread.script.parse(draft):
            if int(line.id) <= 2:
                self.assertIn("Only one recognizer", line.note)

    def test_sentence_case_does_not_create_spurious_name_questions(self):
        for before, after, alt in [("H", "Here", "here"), ("putut", "Put", "")]:
            self.take["words"][0].update(t=before, s=before)
            self.take["notes"][0]["alt"] = alt
            _, report = proofread.script.read(f"001 | 0.0 | {after} it off", self.take)
            self.assertFalse(report.ask, report.ask)
        self.take["words"][0].update(t="M", s="M")
        self.take["notes"][0]["alt"] = "Mia"
        _, report = proofread.script.read("001 | 0.0 | Mia it off", self.take)
        self.assertTrue(any("Mia" in msg for msg in report.ask))

    def test_does_not_guess_at_names_figures_polarity_or_tense(self):
        for word, alt in [("No", "nope"), ("notnot", "not"), ("ten ten", "ten"), ("tenten", "ten"),
                          ("look", "looked"), ("HereHere", "Here"), ("H", "here"), ("Kep", "keep"), ("noon", "no")]:
            with self.subTest(word=word):
                self.assertFalse(proofread.script.repeated_spelling(word, alt, set()))
        for word, alt in [("cheheck", "check"), ("rightright", "right")]:
            self.assertTrue(proofread.script.repeated_spelling(word, alt, set()))

    def test_unflagged_homophone_across_cues_is_only_a_hint(self):
        self.take["language"] = "zh"
        self.take["terms"] = ["手沖咖啡"]
        self.take["notes"] = []
        for word, char in zip(self.take["words"], "先看受衝咖啡水溫", strict=True):
            word["s"] = word["t"] = char
        self.script = "001 | 0.0 | 先看受\n002 | 1.5 | 衝咖啡水溫\n"
        self.save()
        report = self.call("--save-as", "proof")
        self.assertEqual(report["term_hints"][0]["ids"], ["001", "002"])
        self.assertEqual(report["term_hints"][0]["term"], "手沖咖啡")
        self.assertEqual(self.proof.read_text(), self.script)

    def test_evidence_keeps_original_ids_and_exposes_a_dropped_condition(self):
        self.call("--save-as", "proof")
        view = self.call("--name", "proof", "--anchors", "1,002")
        self.assertEqual([x["status"] for x in view["anchors"]], ["changed", "kept"])
        self.proof.write_text("001 | 0.0 | turn it off\n")
        view = self.call("--name", "proof", "--anchors", "002", code=1)
        self.assertEqual(view["status"], "missing")
        self.assertEqual(view["source"][1]["text"], "only if it is ready")
        self.assertEqual(view["anchors"][0]["status"], "missing")
        self.assertEqual(len(view["script"]), 1)

    def test_sign_question_and_qualification_changes_are_visible(self):
        for original, after in [("-5", "5"), ("ready?", "ready"), ("only if ready", "if ready"), ("safe", "not safe")]:
            rows = {"001": {"text": original}}
            item = proofread._evidence(rows, [proofread.script.Line(["001"], after)], ["001"])[0]
            self.assertEqual(item["status"], "changed")

    def test_replay_is_targeted_and_never_uses_a_reading_as_permission(self):
        np.save(self.project.sound, np.zeros(media.RATE * 4, np.float32))
        found = [{"model": "reader", "start": 1, "end": 4, "text": "confirmed"}]
        with mock.patch.object(listen, "relisten", return_value=[found]) as replay:
            view = self.call("--relisten", "002,002")
            self.assertEqual(replay.call_args.args[1:], (media.RATE, "en", [(1.5, 3.8)]))
        self.assertNotIn("readings", view["source"][0])
        self.assertEqual(view["source"][1]["readings"], found)
        self.assertEqual(self.project.script.read_text(), self.script)
        self.assertFalse(self.proof.exists())

    def test_stale_review_and_prior_work_remain_untouched(self):
        rev = self.call()["revision"]
        self.project.script.write_text(self.script + "# revised\n")
        self.call("--save-as", "proof", "--expect", rev, code=2)
        self.assertFalse(self.proof.exists())
        self.proof.write_text("mine")
        self.call("--save-as", "proof", code=2)
        self.assertEqual(self.proof.read_text(), "mine")
        self.project.board.write_text('{"scenes":[]}')
        self.assertIn("variant", self.call("--save-as", "other", code=2)["error"])
        self.assertFalse((self.folder / "other.txt").exists())
        self.assertIsNone(self.call()["saved_as"])

    def test_invalid_ids_and_unsafe_destinations_do_not_write(self):
        for bad in ("003", "no", "1,,2", ""):
            self.call("--relisten", bad, code=2)
            self.call("--anchors", bad, code=2)
        for name in ("script", "../elsewhere", "", "look"):
            self.call("--save-as", name, code=2)
        self.proof.symlink_to(self.project.script)
        self.call("--save-as", "proof", code=2)
        self.assertEqual(self.project.script.read_text(), self.script)
