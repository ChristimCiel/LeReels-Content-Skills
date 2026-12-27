# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""The caption rule: seven characters or words at most, with a new cue at each phrase boundary."""

import random
import re
import unittest

import talk

from lereels_kit import cut, script
from lereels_kit.script import MOST, length, short_lines
from lereels_kit.text import units

MARKS = re.compile(r"[，。、；：,;]|(?<!\d)\.|\.(?!\d)")


class Rule(unittest.TestCase):
    def test_every_stop_starts_a_new_line(self):
        self.assertEqual(short_lines("其實會苦，問題不是豆子。是水溫"), ["其實會苦", "問題不是豆子", "是水溫"])
        self.assertEqual(short_lines("真的嗎？我不信！"), ["真的嗎？", "我不信！"])

    def test_figures_keep_their_point_and_comma(self):
        self.assertEqual(short_lines("漲了 3.5 倍，賺 1,200 元"), ["漲了 3.5 倍", "賺 1,200 元"])

    def test_one_word_and_one_character_before_a_stop_are_still_a_cue(self):
        self.assertEqual(short_lines("好，懂？再說！先看：左邊；右邊…完成。"), ["好", "懂？", "再說！", "先看", "左邊", "右邊", "完成"])
        self.assertEqual(short_lines("A,B.C;D:E—F/G…H?! (I) «J»"), ["A", "B", "C", "D", "E", "F", "G", "H?!", "I", "J"])
        self.assertEqual(short_lines("看☕️再喝"), ["看", "再喝"])
        self.assertEqual(short_lines("*Really? Yes!*"), ["*Really*?", "*Yes*!"])

    def test_six_is_a_target_and_seven_is_a_hard_limit(self):
        for text in ("You can do this at home", "We can go to the park now", "給你一杯熱咖啡"):
            self.assertEqual(short_lines(text), [text])
        for text in ("I am on my way to see it", "手沖咖啡喝起來苦", "我想用 AI 做一支影片", "in a car on a bus on a plane"):
            rows = short_lines(text)
            self.assertGreater(len(rows), 1)
            self.assertTrue(all(0 < len(units(row)) <= 7 for row in rows), rows)
            self.assertEqual([u for row in rows for u in units(row)], units(text))

    def test_word_internal_marks_are_not_separators(self):
        self.assertEqual(short_lines("It's pour-over, at 2:30. Pay $1,200.50!"), ["It's pour-over", "at 2:30", "Pay $1,200.50!"])
        self.assertEqual(short_lines("Don’t add 3.5 grams; add 15%."), ["Don’t add 3.5 grams", "add 15%"])

    def test_nothing_is_longer_than_seven_characters(self):
        for text in ("這家店從我爺爺那一代就開始賣豆漿到現在還在", "這是我在 Merrydew 工作的時候學到最重要的一件事", "2017 年他們一狀告到紐約的聯邦地方法院去", "一二三四五六七八九十一二三四五六七八九十"):
            for row in short_lines(text):
                self.assertLessEqual(length(row), MOST, row)

    def test_no_character_gets_lost(self):
        dice, stock = random.Random(3), "手沖咖啡會苦問題不是豆子是水溫我們專門收購古董懷錶修好賣給喜歡的人"
        for _ in range(60):
            text = "".join(dice.choice(stock) if dice.random() > 0.1 else "，" for _ in range(dice.randint(3, 40)))
            self.assertEqual("".join(short_lines(text)).replace(" ", ""), text.replace("，", ""))

    def test_words_and_units_stay_whole(self):
        self.assertTrue(any("15 公分" in r for r in short_lines("今天有 15 公分的湯匙")))
        rows = short_lines("我們把水溫調到剛剛好的 92 度再開始沖")
        self.assertTrue(any("92 度" in row for row in rows), rows)
        rows = short_lines("他們專門去收購百年以上的古董懷錶")
        self.assertTrue(any("古董懷錶" in row for row in rows), rows)

    def test_emphasis_survives_a_break(self):
        rows = short_lines("這個品牌跟它*一點關聯都沒有*真的很誇張")
        self.assertTrue(all(row.count("*") % 2 == 0 for row in rows), rows)
        self.assertEqual("".join(re.findall(r"\*([^*]+)\*", "".join(rows))), "一點關聯都沒有")


class Whole(unittest.TestCase):
    """The first draft and the finished captions of a whole talk."""

    @classmethod
    def setUpClass(cls):
        cls.take, cls.level = talk.take()

    def test_the_draft_already_follows_the_rule(self):
        _, text = script.draft(self.take["words"], [], [])
        for line in script.parse(text):
            self.assertLessEqual(length(line.text), MOST, line.text)
            self.assertIsNone(MARKS.search(line.text), line.text)

    def test_captions_in_the_video_follow_the_rule(self):
        lines, review = script.read(talk.SCRIPT.format(**talk.names(self.take)), self.take)
        plan = cut.build(lines, self.take, self.level, "normal", review)
        for cue in plan.cues:
            self.assertLessEqual(length(cue.text), MOST, cue.text)
            self.assertIsNone(MARKS.search(cue.text), cue.text)
            self.assertGreaterEqual(cue.t1 - cue.t0, 0.4, cue.text)

    def test_the_captions_file_follows_the_rule(self):
        lines, review = script.read(talk.SCRIPT.format(**talk.names(self.take)), self.take)
        rows = [r for r in cut.srt(cut.build(lines, self.take, self.level, "normal", review).cues).splitlines() if r and "-->" not in r and not r.isdigit()]
        self.assertTrue(rows)
        for row in rows:
            self.assertLessEqual(length(row), MOST, row)

    def test_units_of_the_captions_are_those_that_were_said(self):
        lines, review = script.read(talk.SCRIPT.format(**talk.names(self.take)), self.take)
        self.assertEqual(review.stop, [])
        self.assertIn("92", [u for line in lines for u in units(line.plain)])

    def test_a_manual_punctuation_edit_splits_burned_cues_and_srt_without_recutting_audio(self):
        source = talk.names(self.take)["first"]
        def make(text):
            lines, review = script.read(f"{source} | | {text}", self.take)
            plan = cut.build(lines, self.take, self.level, "original", review)
            self.assertEqual(review.stop, [])
            return plan

        before, after = make("手沖咖啡喝起來苦"), make("手沖，*咖啡*？喝起來苦！")
        self.assertEqual(before.pieces, after.pieces)
        self.assertEqual([cue.text for cue in after.cues], ["手沖", "*咖啡*？", "喝起來苦！"])
        self.assertEqual([part.splitlines()[2] for part in cut.srt(after.cues).strip().split("\n\n")], ["手沖", "咖啡？", "喝起來苦！"])
        self.assertEqual(after.cues[1].strong, {0, 1})
        for cue, following in zip(after.cues, after.cues[1:]):
            self.assertLess(cue.t0, cue.t1)
            self.assertLessEqual(cue.t1, following.t0)

    def test_first_draft_honours_a_comma_without_a_pause(self):
        words = [dict(t=t, s=t, p=p, a=i * 0.2, b=(i + 1) * 0.2) for i, (t, p) in enumerate(zip("好就走", "，。！"))]
        _, text = script.draft(words, [], [])
        self.assertEqual([line.text for line in script.parse(text)], ["好", "就", "走！"])

    def test_first_draft_keeps_the_number_and_measure_together(self):
        for value, measure in [("15", "克"), ("42", "公分")]:
            words = [dict(t=t, s=t, p="", a=i * 0.2, b=(i + 1) * 0.2) for i, t in enumerate([*"第二步", value, *measure, *"咖啡粉"])]
            _, text = script.draft(words, [], [])
            self.assertTrue(any(value + measure in line.text for line in script.parse(text)), text)


if __name__ == "__main__":
    unittest.main()
