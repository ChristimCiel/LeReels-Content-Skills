# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""The script and the cut, on the made-up recording in talk.py."""

import unittest

import numpy as np
import talk

from lereels_kit import Problem, cut, script
from lereels_kit.media import FPS, SAMPLES_PER_FRAME


class Edit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.take, cls.level = talk.take()
        cls.id = talk.names(cls.take)
        cls.text = talk.SCRIPT.format(**cls.id)

    def read(self, text):
        return script.read(text, self.take)

    def swap(self, old, new):
        self.assertIn(old, self.text)
        return self.read(self.text.replace(old, new))[1]

    def plan(self, text, pace="normal"):
        lines, review = self.read(text)
        self.assertEqual(review.stop, [])
        return cut.build(lines, self.take, self.level, pace, review)

    def test_good_script_passes(self):
        _, review = self.read(self.text)
        self.assertEqual((review.stop, review.ask), ([], []))

    def test_first_draft_marks_the_false_start(self):
        _, draft = script.draft(self.take["words"], [], [])
        marked = [row for row in draft.splitlines() if " = " in row or "| = " in row]
        self.assertTrue(any("第一步先把水" in row for row in marked), draft)

    def test_first_draft_keeps_words_whole(self):
        lines, _ = script.draft(self.take["words"], [], ["咖啡粉"])
        ends = {line["to"] for line in lines}
        words = "".join(w["t"] for w in self.take["words"])
        self.assertNotIn(words.index("咖啡喝") + 1, ends)

    def test_wrong_number_is_refused(self):
        self.assertTrue(any("95" in s for s in self.swap("92 度", "95 度").stop))

    def test_number_may_be_written_in_chinese(self):
        self.assertEqual(self.swap("15 克", "十五克").stop, [])

    def test_confirmed_number_passes(self):
        text = self.text.replace("水溫調到 92 度", "水溫調到 95 度 | 已確認")
        self.assertEqual(self.read(text)[1].stop, [])

    def test_confirmation_only_covers_its_script_row_even_when_captions_wrap(self):
        source = self.id["one"]
        first, second = f"{source} | | 第一步", f"{source} | | 先把水溫調到 95 度"
        _, review = self.read(f"{first} | 已確認\n{second}")
        self.assertTrue(any("script line 2" in s and "95" in s for s in review.stop))
        lines, review = self.read(f"{first}\n{second} | 已確認")
        self.assertEqual((review.stop, review.ask), ([], []))
        self.assertGreater(sum(line.row == 2 for line in lines), 1)
        original, _ = self.read(f"{first}\n{second}".replace("95", "92"))
        self.assertEqual([line.words for line in lines], [line.words for line in original])

    def test_a_step_number_in_a_confirmed_row_cannot_back_a_temperature(self):
        source = self.id["one"]
        _, review = self.read(f"{source} | | 第一步 | confirmed\n{source} | | 先把水溫調到 1 度 Acme")
        self.assertIn("number 1", " ".join(review.stop))
        self.assertIn("Acme", " ".join(review.ask))

    def test_a_neighbour_cannot_confirm_a_changed_negation(self):
        source = self.id["blame"]
        for first, second in (
            ("通常 | confirmed", "是豆子的問題"),  # omitted at the boundary
            ("通常是豆子", "的問題 | OK"),
            ("通常不是 | 已確認", "豆子沒有問題"),
        ):
            with self.subTest(first=first, second=second):
                _, review = self.read(f"{source} | | {first}\n{source} | | {second}")
                self.assertIn("turns the meaning", " ".join(review.stop))
        _, review = self.read(f"{source} | | 通常是豆子 | confirmed\n{source} | | 的問題")
        self.assertEqual(review.stop, [])

    def test_negations_on_opposite_sides_of_a_confirmation_do_not_cancel_out(self):
        source = self.id["blame"]
        _, review = self.read(f"{source} | | 通常是\n{source} | | 豆子 | confirmed\n{source} | | 沒有問題")
        self.assertEqual(sum("turns the meaning" in s for s in review.stop), 2)

    def test_number_backed_by_the_second_listener_is_asked(self):
        take = {
            **self.take,
            "notes": [
                {
                    "from": next(i for i, w in enumerate(self.take["words"]) if w["s"] == "2019"),
                    "to": 0,
                    "alt": "2018",
                    "number": True,
                }
            ],
        }
        _, review = script.read(self.text.replace("2019 年", "2018 年"), take)
        self.assertEqual(review.stop, [])
        self.assertTrue(any("2018" in a for a in review.ask))

    def test_dropping_a_negation_is_refused(self):
        self.assertTrue(any("turns the meaning" in s for s in self.swap("*不是豆子*", "*都是豆子*").stop))

    def test_leaving_out_a_negation_is_refused(self):
        self.assertTrue(any("turns the meaning" in s for s in self.swap("*不是豆子*", "是豆子").stop))

    def test_word_may_move_to_the_neighbouring_caption(self):
        a, b = self.id["hot"], self.id["fine"]
        text = self.text.replace(
            f"{a} | | 水太燙 就會*又苦又澀*\n{b} | | 水溫剛好 才會有甜味",
            f"{a} | | 水太燙 就會又苦又澀 水溫\n{b} | | 剛好 才會有甜味",
        )
        self.assertNotEqual(text, self.text)
        lines, review = self.read(text)
        self.assertEqual((review.stop, review.ask), ([], []))
        moved, kept = cut.build(lines, self.take, self.level, "normal", review), self.plan(self.text)
        self.assertEqual(moved.frames, kept.frames)
        cue = next(c for c in moved.cues if c.id == b)
        self.assertGreater(cue.t0, next(c for c in kept.cues if c.id == b).t0 + 0.2)

    def test_paraphrase_is_refused(self):
        self.assertTrue(self.swap("2023 年開了自己的店", "2023 年創立個人品牌").stop)

    def test_invented_words_are_refused(self):
        self.assertTrue(self.swap("再挑豆子", "再挑豆子 免費送你一包").stop)

    def test_typo_fix_passes(self):
        words = [dict(w, t={"悶": "門", "蒸": "爭"}.get(w["t"], w["t"])) for w in self.take["words"]]
        self.assertEqual(script.read(self.text, {**self.take, "words": words})[1].stop, [])

    def test_open_question_and_simplified_characters_are_refused(self):
        self.assertTrue(self.swap("喝起來苦", "喝起來苦 | ? 苦 / 哭").stop)
        self.assertTrue(self.swap("喝起來苦", "喝起来苦").stop)

    def test_unknown_or_repeated_numbers(self):
        with self.assertRaises(Problem):
            self.read("999 | | 沒有這句")
        self.assertTrue(self.read(self.text + "001 | | 手沖咖啡喝起來苦\n")[1].stop)

    def test_pauses_and_removed_lines_are_cut(self):
        plan = self.plan(self.text)
        self.assertLess(plan.seconds, 26)
        self.assertGreater(plan.removed, 8)
        kept = np.zeros(int(self.take["seconds"] * FPS) + 2, bool)
        for p in plan.pieces:
            kept[p.src0 : p.src1] = True
        words = "".join(w["t"] for w in self.take["words"])
        start = next(
            i
            for i, w in enumerate(self.take["words"])
            if words.startswith("第一步先把水第一步", sum(len(x["t"]) for x in self.take["words"][:i]))
        )
        for word in self.take["words"][start : start + 6]:  # the false start is gone
            self.assertFalse(kept[int((word["a"] + 0.08) * FPS)], word)

    def test_filler_between_sentences_is_cut(self):
        plan = self.plan(self.text)
        filler = next(w for w in self.take["words"] if w["t"] == "呃")
        at = int((filler["a"] + 0.08) * FPS)
        self.assertFalse(any(p.src0 <= at < p.src1 for p in plan.pieces))

    def test_faster_pace_is_shorter(self):
        lengths = [self.plan(self.text, pace).seconds for pace in ("tight", "normal", "calm")]
        self.assertEqual(lengths, sorted(lengths))
        self.assertLess(lengths[0], lengths[2])

    def test_original_timing_keeps_everything(self):
        _, text = script.draft(self.take["words"], [], [])
        lines, review = script.read(text, self.take)
        plan = cut.build(lines, self.take, self.level, "original", review)
        self.assertEqual(len(plan.pieces), 1)
        self.assertAlmostEqual(plan.seconds, self.take["seconds"], delta=0.05)
        rows = [r for r in text.splitlines() if r[:1].isdigit()]
        shorter = cut.build(script.read("\n".join(rows[:3] + rows[4:]), self.take)[0], self.take, self.level, "original", review)
        self.assertEqual(len(shorter.pieces), 2)

    def test_moved_line_plays_first(self):
        rows = self.text.strip().splitlines()
        plan = self.plan("\n".join([rows[-1], *rows[:-1]]))
        first = self.take["words"].index(next(w for w in self.take["words"] if w["t"] == "所"))
        self.assertLessEqual(plan.pieces[0].src0 / FPS, self.take["words"][first]["a"])
        self.assertGreater(plan.pieces[0].src0, plan.pieces[1].src0)
        self.assertEqual([c.text for c in plan.cues[:2]], ["所以先顧水溫", "再挑豆子"])

    def test_split_line_becomes_two_captions(self):
        first = self.id["first"]
        # The eight-character source already wraps. Compare a short phrase with an explicit split.
        source = f"{first} | | 手沖咖啡喝起來"
        split = f"{first} | | 手沖咖啡\n{first} | | 喝起來"
        self.assertEqual([c.text for c in self.plan(source).cues], ["手沖咖啡喝起來"])
        self.assertEqual([c.text for c in self.plan(split).cues], ["手沖咖啡", "喝起來"])

    def test_captions_follow_each_other(self):
        plan = self.plan(self.text)
        for a, b in zip(plan.cues, plan.cues[1:]):
            self.assertLess(a.t0, a.t1)
            self.assertLessEqual(a.t1, b.t0 + 1e-6)
        self.assertLessEqual(plan.cues[-1].t1, plan.seconds + 1e-6)

    def test_sound_and_picture_have_the_same_length(self):
        plan = self.plan(self.text)
        sound = np.ones(int(self.take["seconds"] * 48_000), np.float32)
        self.assertEqual(len(cut.cut_sound(sound, plan)), plan.frames * SAMPLES_PER_FRAME)
        self.assertEqual(plan.frames, sum(p.frames for p in plan.pieces))


if __name__ == "__main__":
    unittest.main()
