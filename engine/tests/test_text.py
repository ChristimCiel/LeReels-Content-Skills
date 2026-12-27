# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
import unittest

from lereels_kit.text import align, names, negations, numbers, simplified_left, tidy, to_traditional, units


class Text(unittest.TestCase):
    def test_numbers_agree_however_they_are_written(self):
        for han, digits in {
            "二零二零年": "2020",
            "一百二十三": "123",
            "三百五": "350",
            "三百零五": "305",
            "兩千五百萬": "25000000",
            "十五個": "15",
            "一萬兩千": "12000",
            "百分之五十": "50",
            "一點五倍": "1.5",
            "1,200 元": "1200",
        }.items():
            self.assertEqual(numbers(han), [digits], han)

    def test_everyday_words_are_not_numbers(self):
        for text in ("一直都很好", "十分好喝", "萬一下雨", "第一時間", "統一發票"):
            self.assertEqual(numbers(text), [], text)

    def test_times_are_two_numbers(self):
        self.assertEqual(numbers("九點五十分"), ["9", "50"])

    def test_english_numbers(self):
        for said, digits in {
            "ninety two degrees": "92",
            "two hundred and twenty-five grams": "225",
            "three thousand": "3000",
            "in twenty nineteen": "2019",
        }.items():
            self.assertEqual(numbers(said), [digits], said)

    def test_names_in_english_need_a_capital(self):
        self.assertEqual(names("Better coffee with Zelkov\nWater first", english=True), ["zelkov"])
        self.assertEqual(names("跟 Merrydew 的 logo"), ["merrydew", "logo"])

    def test_negations(self):
        self.assertEqual(negations("不過他沒有來"), 1)
        self.assertEqual(negations("特別好 是不是"), 0)

    def test_units_keep_names_and_figures_whole(self):
        self.assertEqual(units("買了 Merrydew 錶，4.5 倍"), ["買", "了", "Merrydew", "錶", "4.5", "倍"])

    def test_sound_alikes_meet(self):
        pairs = [(a, b) for a, b in align(list("一撞告到法院"), list("一狀告到法院"))]
        self.assertEqual(pairs, [(i, i) for i in range(6)])

    def test_traditional(self):
        self.assertEqual(to_traditional("你买了一只手表"), "你買了一隻手錶")
        self.assertEqual(simplified_left("台灣的群眾在後面吃麵"), "")
        self.assertIn("这", simplified_left("这個"))

    def test_caption_punctuation(self):
        self.assertEqual(tidy("被告是錶廠，Zelkov。4.5 倍?"), "被告是錶廠 Zelkov 4.5 倍？")


if __name__ == "__main__":
    unittest.main()
