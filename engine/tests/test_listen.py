# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""How the models' raw pieces become words. The models themselves are not needed."""

import unittest
from types import SimpleNamespace
from unittest import mock

import numpy as np

from lereels_kit import Problem, listen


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

    def test_tiny_differences_still_matter_for_negation_and_figures(self):
        for said, other, alt, number in [
            (["可", "行"], "不可行", "不", False),
            (["沒", "有", "用"], "有用", "", False),
            (["不", "能"], "部能", "部", False),
            (["1", "年"], "年", "", True),
            (["年"], "2年", "2", True),
            (["-5", "度"], "5度", "5", True),
            (["5", "度"], "負五度", "-5", True),
            (["5%", "的"], "5的", "5", True),
        ]:
            with self.subTest(said=said, other=other):
                notes = listen._second_opinion([{"s": s} for s in said], other)
                self.assertEqual([(n["alt"], n["number"]) for n in notes], [(alt, number)])
        self.assertEqual(listen._second_opinion([{"s": "-5"}, {"s": "度"}], "−5度"), [])
        self.assertEqual(listen._second_opinion([{"s": "-5"}, {"s": "度"}], "负五度"), [])
        self.assertEqual(listen._second_opinion([{"s": "看"}], "看看"), [])

    def test_english_truncations_do_not_hide_negation_or_amounts(self):
        for said, other, number in [
            ("cannot", "can", False), ("can't", "can", False), ("can’t", "cant", False),
            ("-5", "5", True), ("€50", "$50", True), ("5%", "5", True),
        ]:
            with self.subTest(said=said, other=other):
                notes = listen._second_opinion_english([{"s": said}], other)
                self.assertEqual([(n["alt"], n["number"]) for n in notes], [(other, number)])
        self.assertEqual(listen._second_opinion_english([{"s": "don't"}], "don’t"), [])
        self.assertEqual(listen._second_opinion_english([{"s": "$50"}], "fifty dollars"), [])

    def test_silence_finder(self):
        rate = 16_000
        t = np.arange(rate * 3) / rate
        sound = np.where((t > 1) & (t < 2), 0.0005, 0.3) * np.sin(2 * np.pi * 200 * t)
        level = listen.loudness(sound.astype(np.float32), rate)
        runs = listen.quiet_runs(level, listen.quiet_level(level))
        self.assertEqual(len(runs), 1)
        self.assertAlmostEqual(runs[0][0], 1.0, delta=0.05)
        self.assertAlmostEqual(runs[0][1], 2.0, delta=0.05)


def result(text="", event="Speech"):
    tokens = ["▁" + word for word in text.split()]
    return SimpleNamespace(text=text, tokens=tokens, timestamps=[0.1 * k for k in range(len(tokens))], event=event)


class LocalReadings(unittest.TestCase):
    def setUp(self):
        self.sound = np.zeros(48_000 * 4, np.float32)
        self.available = self.enterContext(mock.patch.object(listen, "missing_models", return_value=[]))
        self.models = self.enterContext(mock.patch.object(listen, "_recognizer", side_effect=lambda name, *_: name))
        self.decode = self.enterContext(mock.patch.object(listen, "_decode"))
        self.download = self.enterContext(mock.patch.object(listen, "download_models", side_effect=AssertionError))

    def test_second_listener_cannot_erase_a_primary_chunk(self):
        for other in (result("ignored", "BGM"), result("")):
            with self.subTest(other=other), mock.patch.object(listen, "_speech_chunks", return_value=[(0, 1), (1, 3), (3, 4)]):
                self.decode.side_effect = [result("first"), result("first"), result("keep this"), other, result("last"), result("last")]
                heard, notes = listen.transcribe(self.sound, 48_000)
                self.assertEqual([(w["t"], w["a"]) for w in heard], [("first", 0), ("keep", 1), ("this", 1.1), ("last", 3)])
                self.assertEqual(notes, [{"from": 1, "to": 3, "alt": "", "number": False, "added": False, "uncertain": True}])

    def test_primary_non_speech_stays_out(self):
        self.decode.side_effect = [result("ignored", "BGM"), result("last"), result("last")]
        with mock.patch.object(listen, "_speech_chunks", return_value=[(0, 1), (1, 4)]):
            heard, notes = listen.transcribe(self.sound, 48_000)
        self.assertEqual([(w["t"], w["a"]) for w in heard], [("last", 1)])
        self.assertEqual(notes, [])

    def test_relisten_keeps_order_clips_context_and_reuses_both_models(self):
        self.decode.side_effect = [result("Near"), result("ignored", "BGM"), result("Wide"), result("Far")] * 2
        rows = listen.relisten(self.sound, 48_000, "en", [(3, 4), (0, 0.5)])
        self.assertEqual([call.args[0] for call in self.models.call_args_list], list(listen.PAIRS["en"]))
        self.assertEqual([r["text"] for r in rows[0]], ["Near", "", "Wide", "Far"])
        self.assertEqual([(r["start"], r["end"]) for r in rows[0]], [(2.75, 4)] * 2 + [(1.5, 4)] * 2)
        self.assertEqual([(r["start"], r["end"]) for r in rows[1]], [(0, 0.75)] * 2 + [(0, 2)] * 2)
        self.assertEqual(self.decode.call_count, 8)
        for row in rows:
            self.assertEqual([r["model"] for r in row], list(listen.PAIRS["en"]) * 2)
        for call, entry in zip(self.decode.call_args_list, rows[0] + rows[1], strict=True):
            name, audio, rate = call.args
            self.assertEqual((name, rate), (entry["model"], 48_000))
            self.assertEqual(len(audio), round((entry["end"] - entry["start"]) * rate))
            self.assertEqual(audio.dtype, np.float32)

    def test_relisten_mandarin_and_no_speech(self):
        self.decode.side_effect = [result("说话"), result("忽略", "Applause")] * 2
        rows = listen.relisten(self.sound.astype(np.float64), 16_000, "zh", [(1, 2)])
        self.assertEqual([r["text"] for r in rows[0]], ["說話", "", "說話", ""])
        self.assertEqual([r["model"] for r in rows[0]], list(listen.PAIRS["zh"]) * 2)

    def test_invalid_input_never_starts_a_model(self):
        for bad in [(0,), (0, 1, 2), (-1, 1), (1, 1), (1, 0), ("0", 1), (False, 1), (0, 5), (float("nan"), 1), (0, float("inf"))]:
            with self.subTest(bad=bad), self.assertRaises(Problem):
                listen.relisten(self.sound, 48_000, "en", [(0, 1), bad])
        for audio, rate, lang, spans in [
            (self.sound, 48_000, "fr", [(0, 1)]),
            (self.sound, 0, "en", [(0, 1)]),
            (self.sound, 48_000, "en", [(0, 1)] * 13),
            (self.sound, 8_000, "en", [(0, 21)]),
            (self.sound[:, None], 48_000, "en", [(0, 1)]),
            (np.full(48_000, np.nan), 48_000, "en", [(0, 1)]),
            (np.full(48_000, 1e100), 48_000, "en", [(0, 1)]),
        ]:
            with self.subTest(rate=rate, lang=lang, spans=spans), self.assertRaises(Problem):
                listen.relisten(audio, rate, lang, spans)
        self.assertEqual(listen.relisten(self.sound, 48_000, "en", []), [])
        self.models.assert_not_called()
        self.decode.assert_not_called()

    def test_missing_models_never_trigger_downloads(self):
        self.available.return_value = ["parakeet"]
        with self.assertRaisesRegex(Problem, "not on this computer"):
            listen.relisten(self.sound, 48_000, "en", [(0, 1)])
        self.models.assert_not_called()
        self.download.assert_not_called()


if __name__ == "__main__":
    unittest.main()
