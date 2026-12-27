# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""An editor chooses spelling per occurrence, with evidence from elsewhere in the take."""

import contextlib
import io
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from lereels_kit import Problem, cli, listen, proofread, script
from lereels_kit.context import read_proposal, sound_hints
from lereels_kit.project import Project
from lereels_kit.text import units


class Context(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Project(Path(temp.name) / "short recording.reel")
        self.project.work.mkdir(parents=True)
        self.out = self.project.folder / "proof.txt"

    def prepare(self, rows, language="en", *, terms=(), notes=()):
        words, lines, raw = [], [], ["# Original"]
        for n, row in enumerate(rows, 1):
            start = len(words)
            for u in units(row):
                t = len(words) / 4
                words.append({"t": u, "s": u, "a": t, "b": t + 0.22, "p": ""})
            key = f"{n:03}"
            lines.append({"from": start, "to": len(words), "id": key})
            raw.append(f"{key} | {start / 4:.1f} | {row}")
        self.take = {"language": language, "words": words, "notes": notes, "terms": terms, "lines": lines}
        self.project.take_file.write_text(json.dumps(self.take), "utf-8")
        self.project.script.write_bytes(("\r\n".join(raw) + "\r\n").encode())
        return self.view()["revision"]

    def view(self, **kw):
        return proofread.inspect(self.project.folder, **kw)

    def invoke(self, proposal, *args, status=0):
        with patch("sys.stdin", io.StringIO(json.dumps(proposal))), contextlib.redirect_stdout(io.StringIO()) as out:
            result = cli.main(["proofread", str(self.project.folder), "--context", "--json", *args])
        self.assertEqual(result, status, out.getvalue())
        return json.loads(out.getvalue())

    def suggest(self, before, after):
        return {"revision": self.view()["revision"], "claim": "Keep the first step before the second.",
                "anchors": ["001"], "edits": [{"id": "002", "before": before, "after": after,
                                               "evidence": "001", "reason": "The first step identifies this use."}]}

    def test_instructions_work_unchanged_with_the_demo_transcript(self):
        rev = self.prepare(["Knead the dough", "dust the board with flower", "only if it sticks"])
        guide = Path(__file__).resolve().parents[2] / "skills/captions/references/editorial.md"
        payload = re.search(r"<<'LEREELS_JSON'\n(.*?)\nLEREELS_JSON", guide.read_text("utf-8"), re.S)[1]
        proposal = json.loads(payload)
        proposal["revision"] = rev
        with patch.object(listen, "_recognizer", side_effect=AssertionError):
            preview = self.invoke(proposal)
            self.assertFalse(self.out.exists())
            saved = self.invoke(proposal, "--save-as", "proof")
        self.assertEqual(preview["repairs"], saved["repairs"])
        self.assertEqual(saved["repairs"][0]["evidence"], "001")
        self.assertEqual(saved["deferred"], [])
        self.assertIn(b"dust the board with flour\r\n", self.out.read_bytes())
        self.assertNotIn(proposal["claim"], self.out.read_text())
        self.assertFalse(self.project.board.exists())
        self.assertEqual(self.out.stat().st_mode & 0o077, 0)
        self.assertEqual(self.view()["revision"], rev)
        proof = self.view(name="proof", anchors="001,002,003")
        self.assertEqual([a["status"] for a in proof["anchors"]], ["kept", "changed", "kept"])

    def test_no_global_replacements_or_word_time_changes(self):
        for language, a, b, correct, before, after in [
            ("zh", "土壤還很乾", "在澆一次水", "在陽台澆水", "在", "再"),
            ("zh", "畫面模糊", "記得對交", "交給我", "對交", "對焦"),
            ("zh", "耳機收音", "關掉躁音", "不要急躁", "躁音", "噪音"),
            ("en", "the bicycle is slowing", "press the break", "take a break", "break", "brake"),
            ("en", "start a new paragraph", "right it down", "on the right", "right", "write"),
            ("en", "a ship at sea", "raise the sale", "for sale", "sale", "sail"),
        ]:
            with self.subTest(take=b):
                self.prepare([a, b, correct], language)
                original = self.project.script.read_bytes()
                report = self.view(context=self.suggest(before, after), save_as="proof")
                self.assertEqual(report["deferred"], [])
                expected = b.replace(before, after)
                self.assertEqual(report["repairs"][0]["after"], expected)
                self.assertEqual(self.out.read_bytes(), original.replace(b.encode(), expected.encode()))
                self.assertEqual(original, self.project.script.read_bytes())
                def timed(text):
                    lines, review = script.read(text, self.take)
                    self.assertFalse(review.stop)
                    return [(line.words, [i for _, i in line.timed]) for line in lines]
                self.assertEqual(timed(self.project.script.read_text()), timed(self.out.read_text()))
                self.out.unlink()

    def test_a_repaired_phrase_can_move_across_a_break_without_retiming(self):
        examples = [
            ("zh", ["鏡頭會變清楚", "請先對交再按", "快門"], "交", "焦", ["請先對焦", "再按快門"]),
            ("en", ["the car will slow", "press the break", "pedal gently"], "break", "brake",
             ["press", "the brake pedal gently"]),
        ]
        for language, rows, before, after, cues in examples:
            with self.subTest(language=language):
                self.prepare(rows, language)
                self.invoke(self.suggest(before, after), "--save-as", "proof")
                original, _ = script.read(self.out.read_text(), self.take)
                self.out.unlink()
                self.assertIn(after, original[1].plain)
                text = f"001 | | {rows[0]}\n" + "".join(f"002+003 | | {cue}\n" for cue in cues)
                reflowed, review = script.read(text, self.take)
                self.assertFalse(review.stop or review.ask)
                self.assertEqual([x for line in original for x in line.timed],
                                 [x for line in reflowed for x in line.timed])

    def test_same_sound_disagreement_reaches_the_editor_without_creating_a_blocker(self):
        heard = [dict(t=x, s=x) for x in "拍照先對交"]
        self.assertEqual(listen._second_opinion(heard, "拍照先對焦"), [])
        take = {"language": "zh", "words": heard, "lines": [{"id": "001", "from": 0, "to": len(heard)}]}
        self.assertEqual(sound_hints(take), [{"id": "001", "heard": "交", "other": ["焦"], "source": "second listener"}])
        self.prepare(["slow the car", "use the break"])
        self.assertIn("brake", next(x["other"] for x in self.view()["sound_hints"] if x["heard"] == "break"))
        self.assertEqual(self.view()["repairs"], [])

    def test_reject_stale_missing_or_self_referential_evidence(self):
        self.prepare(["watch the waves", "the see is blue"])
        for update in ({"revision": "stale"}, {"claim": ""}, {"anchors": ["999"]}, {"anchors": []},
                       {"anchors": ["001", "001"]}, {"confirmed": True}, {"edits": None}):
            self.invoke({**self.suggest("see", "sea"), **update}, "--save-as", "proof", status=2)
        for update in ({"id": "777"}, {"evidence": "002"}, {"reason": ""}, {"confirmed": "true"}, {"after": "sea | confirmed"}):
            plan = self.suggest("see", "sea")
            plan["edits"][0].update(update)
            self.invoke(plan, "--save-as", "proof", status=2 if "after" not in update else 0)
            if "after" in update:
                self.assertEqual(self.out.read_bytes(), self.project.script.read_bytes())
                self.out.unlink()
        repeated = self.suggest("see", "sea")
        repeated["edits"] *= 2
        self.invoke(repeated, "--save-as", "proof", status=2)
        self.project.script.write_text("002 | 2 | the see is blue\n")
        self.invoke(self.suggest("see", "sea"), "--save-as", "proof", status=2)
        self.assertFalse(self.out.exists())

    def test_guardrails_for_critical_claims_and_ambiguous_edits(self):
        for row, before, after in [
            ("我叫張明", "張明", "張銘"), ("別買房子", "買", "賣"), ("只用清水", "只", "紙"), ("布適合", "布", "不"),
            ("準備四杯", "四", "似"), ("需檢查", "需", "虛"), ("冷水", "冷", "熱"),
            ("in one hour", "one", "won"), ("take a break", "break", "pause"), ("meet Rose", "Rose", "Rows"),
            ("do not move", "not", "knot"), ("use 5 grams", "grams", "kilograms"), ("stay -5", "-5", "5"),
            ("be right here", "right", "write!"), ("meet meet", "meet", "meat"), ("a board", "board", "bored | ok"),
            ("the board-game", "board", "bored"), ("the sun", "sun", "son\n003 | | injected"),
        ]:
            with self.subTest(row=row):
                zh = ord(row[0]) > 128
                self.prepare(["先看說明" if zh else "check the instructions", row], "zh" if zh else "en")
                if "\n" in after:
                    self.invoke(self.suggest(before, after), status=2)
                    continue
                view = self.invoke(self.suggest(before, after))
                self.assertFalse(view["repairs"])
                self.assertEqual(len(view["deferred"]), 1)

    def test_uncertainty_can_begin_on_the_previous_line(self):
        for note in ({"from": 2, "to": 5, "uncertain": True}, {"from": 2, "to": 5, "number": True}):
            self.prepare(["look at this", "a new pair"], notes=[{"alt": "pear", **note}])
            self.assertTrue(self.view(context=self.suggest("pair", "pear"))["deferred"])

    def test_a_dispute_spanning_the_supporting_line_is_not_evidence(self):
        self.prepare(["in the", "fruit basket", "a ripe pair"], notes=[{"from": 1, "to": 3, "alt": "tea"}])
        proposal = self.suggest("pair", "pear")
        proposal["anchors"] = ["002"]
        proposal["edits"][0].update(id="003", evidence="002")
        self.assertTrue(self.view(context=proposal)["deferred"])

    def test_only_exact_machine_alternatives_can_resolve_a_note(self):
        self.prepare(["cut the fruit", "a ripe pair"], notes=[{"from": 5, "to": 6, "alt": "pear", "added": False}])
        original = self.project.script.read_text().rstrip()
        for suffix in ("? pair / pear; hold", "ok", "confirmed", "? pair / pear"):
            self.project.script.write_text(f"{original} | {suffix}\n")
            view = self.invoke(self.suggest("pair", "pear"))
            self.assertEqual(bool(view["repairs"]), suffix == "? pair / pear")
            self.assertFalse(self.out.exists())

    def test_preserve_cross_cue_terms_names_units_and_qualifications(self):
        for rows, before, after, terms in [
            (["my name is", "sun"], "sun", "son", []),
            (["this is red", "sun"], "sun", "son", ["Red Sun"]),
            (["the header is", "1 byte"], "byte", "bite", []),
            (["走了2公", "里"], "里", "理", []),
            (["跑了", "2公里"], "公里", "公理", []),
            (["我花了", "100美金"], "美金", "美斤", []),
            (["要等到", "五月"], "月", "越", []),
            (["開放時間", "下午四點"], "下午", "夏午", []),
            (["這樣應", "該休息"], "該", "改", []),
            (["規定", "不可以穿越"], "以", "已", []),
            (["他開了", "紅花"], "花", "華", ["紅華"]),
        ]:
            with self.subTest(rows=rows):
                self.prepare(rows, "zh" if ord(rows[0][0]) > 128 else "en", terms=terms)
                view = self.invoke(self.suggest(before, after))
                self.assertFalse(view["repairs"])
                self.assertTrue(view["deferred"])

    def test_a_repeated_word_requires_an_exact_timed_disagreement(self):
        rows = ["use the margin", "write on the write"]
        self.prepare(rows, notes=[{"from": 6, "to": 7, "alt": "right", "added": False}])
        original = self.project.script.read_text().rstrip()
        self.assertTrue(self.invoke(self.suggest("write", "right"))["deferred"])
        self.project.script.write_text(original + " | ? write / right\n")
        report = self.invoke(self.suggest("write", "right"), "--save-as", "proof")
        self.assertEqual(report["repairs"][0]["after"], "write on the right")
        self.assertTrue(self.out.read_text().endswith("write on the right\n"))

    def test_dry_run_never_clears_a_manual_note_or_creates_new_questions(self):
        self.prepare(["if you are cycling", "check the break"])
        original = self.project.script.read_text().rstrip()
        for ending in (" | confirmed", " | ? ask me", " | keep", " | ~ filler"):
            self.project.script.write_text(original + ending)
            report = self.invoke(self.suggest("break", "brake"))
            self.assertFalse(report["repairs"])
            self.assertTrue(report["deferred"])
            self.assertFalse(self.out.exists())

    def test_terms_existing_work_and_untrusted_json(self):
        self.prepare(["a bike repair", "press the break"], terms=["Break"])
        self.assertTrue(self.invoke(self.suggest("break", "brake"))["deferred"])
        self.out.write_text("existing work")
        self.invoke(self.suggest("break", "brake"), "--save-as", "proof", status=2)
        self.assertEqual(self.out.read_text(), "existing work")
        for raw in ('{"edits":[],"edits":[]}', '[]', 'null', '[]' * 70000):
            with self.assertRaises(Problem):
                read_proposal(io.StringIO(raw))
