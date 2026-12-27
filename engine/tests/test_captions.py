# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""The caption rule: eight characters at most, no commas, no full stops, a new line wherever one would be."""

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
        self.assertEqual(short_lines("真的嗎？我不信！"), ["真的嗎？我不信！"])

    def test_figures_keep_their_point_and_comma(self):
        self.assertEqual(short_lines("漲了 3.5 倍，賺 1,200 元"), ["漲了 3.5 倍", "賺 1,200 元"])

    def test_nothing_is_longer_than_eight_characters(self):
        for text in ("這家店從我爺爺那一代就開始賣豆漿到現在還在", "這是我在 Merrydew 工作的時候學到最重要的一件事", "2017 年他們一狀告到紐約的聯邦地方法院去", "一二三四五六七八九十一二三四五六七八九十"):
            for row in short_lines(text):
                self.assertLessEqual(length(row), MOST, row)

    def test_no_character_gets_lost(self):
        dice, stock = random.Random(3), "手沖咖啡會苦問題不是豆子是水溫我們專門收購古董懷錶修好賣給喜歡的人"
        for _ in range(60):
            text = "".join(dice.choice(stock) if dice.random() > 0.1 else "，" for _ in range(dice.randint(3, 40)))
            self.assertEqual("".join(short_lines(text)).replace(" ", ""), text.replace("，", ""))

    def test_words_and_units_stay_whole(self):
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


if __name__ == "__main__":
    unittest.main()
