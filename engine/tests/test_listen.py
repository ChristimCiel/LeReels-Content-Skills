# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""How the models' raw pieces become words. The models themselves are not needed."""

import unittest

import numpy as np

from lereels_kit import listen


def words(pieces):
    return [(u["s"], u["p"]) for u in listen._to_units(pieces, [0.1 * k for k in range(len(pieces))], 0.0)]


class Pieces(unittest.TestCase):
    def test_chinese_with_names_and_figures(self):
        self.assertEqual(
            words(["跟", "mer", "ry", "dew", "的", "，", "2", "0", "1", "7", "年", "。"]),
            [("跟", ""), ("merrydew", ""), ("的", "，"), ("2017", ""), ("年", "。")],
        )

    def test_english_words_and_figures_stay_apart(self):
        self.assertEqual(
            words([" set", " to", " ", "9", "2", " de", "grees", "."]), [("set", ""), ("to", ""), ("92", ""), ("degrees", ".")]
        )

    def test_decimals_and_percent(self):
        self.assertEqual(words(["4", ".", "5", "倍"]), [("4.5", ""), ("倍", "")])
        self.assertEqual(words(["3", "5", "%", "的"])[0], ("35%", ""))

    def test_punctuation_may_be_attached_to_the_model_token(self):
        self.assertEqual(words(["▁Wait,", "▁is", "▁it?", "▁Yes!"]), [("Wait", ","), ("is", ""), ("it", "?"), ("Yes", "!")])
        self.assertEqual(words(["好。", "走", "！"]), [("好", "。"), ("走", "！")])
        self.assertEqual(words(["don", "’", "t", "▁pay", "▁$", "1", ",", "200", "."]), [("don’t", ""), ("pay", ""), ("$1,200", ".")])

    def test_two_listeners(self):
        heard = [{"s": s} for s in ["2021", "年", "地", "方", "法", "院"]]
        note = listen._second_opinion(heard, "二零二零年地方法院")
        self.assertEqual([(n["from"], n["alt"], n["number"]) for n in note], [(0, "2020", True)])
        self.assertEqual(listen._second_opinion([{"s": s} for s in ["225", "克"]], "兩百二十五克"), [])

    def test_silence_finder(self):
        rate = 16_000
        t = np.arange(rate * 3) / rate
        sound = np.where((t > 1) & (t < 2), 0.0005, 0.3) * np.sin(2 * np.pi * 200 * t)
        level = listen.loudness(sound.astype(np.float32), rate)
        runs = listen.quiet_runs(level, listen.quiet_level(level))
        self.assertEqual(len(runs), 1)
        self.assertAlmostEqual(runs[0][0], 1.0, delta=0.05)
        self.assertAlmostEqual(runs[0][1], 2.0, delta=0.05)


if __name__ == "__main__":
    unittest.main()
