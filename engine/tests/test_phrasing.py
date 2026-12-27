# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Read the same thoughts in recognition, manual edits, titles and final subtitles."""

import unittest

import talk

from lereels_kit import cut, script
from lereels_kit.text import _converter, units


def spoken(text, *, pause=0.0, boundary=0, mark="", simplified=False, terms=()):
    words = []
    for i, t in enumerate(units(text)):
        a = i * 0.2 + (pause if i >= boundary else 0)
        s = _converter("t2s").convert(t) if simplified else t
        words.append(dict(s=s, t=t, a=a, b=a + 0.2, p=mark if i + 1 == boundary else ""))
    spans, draft = script.draft(words, [], list(terms))
    return [line.text for line in script.parse(draft)], spans


class Phrasing(unittest.TestCase):
    def test_manual_and_spoken_phrases_keep_both_halves_intact(self):
        for expected in [
            ["很多人以為", "水越燙越香"],
            ["水太燙", "就會又苦又澀"],
            ["水溫剛好", "才會有甜味"],
            ["我們以為", "價格越低越好"],
            ["燈光太暗", "就會又黑又糊"],
            ["等你準備好了", "才會出發"],
            ["如果你今天有空", "就一起出門"],
            ["如果客戶", "沒有續約", "就不能算成長"],
            ["這筆錢", "並不是每個人", "都拿得到"],
            ["她不但聰明", "而且很用功"],
            ["他既有耐心", "又很親切"],
        ]:
            text = "".join(expected)
            with self.subTest(text=text):
                self.assertEqual(script.short_lines(text), expected)
                for simple in (True, False):
                    rows, spans = spoken(text, simplified=simple)
                    self.assertEqual(rows, expected)
                    self.assertEqual([text[x["from"]:x["to"]] for x in spans], expected)

    def test_breaks_and_long_pauses_take_priority(self):
        self.assertEqual(script.short_lines("水太燙就會，*又苦又澀*！"), ["水太燙就會", "*又苦又澀*！"])
        for hard in (dict(mark="，"), dict(pause=0.7)):
            lines, _ = spoken("水太燙就會又苦又澀", boundary=5, **hard)
            self.assertEqual(lines, ["水太燙就會", "又苦又澀"])
        self.assertEqual(script.short_lines("水太燙*就會又苦又澀*"), ["水太燙", "*就會又苦又澀*"])

    def test_correction_is_a_separate_thought_only_with_a_breath(self):
        self.assertEqual(spoken("the better that's wrong", boundary=2, pause=0.24)[0], ["the better", "that's wrong"])
        self.assertEqual(spoken("the better that's wrong")[0], ["the better that's wrong"])
        self.assertEqual(spoken("I think that's true", boundary=2, pause=0.24)[0], ["I think that's true"])
        self.assertEqual(spoken("my favorite that's all", boundary=2, pause=0.25)[0], ["my favorite", "that's all"])

    def test_titles_prefer_natural_breaks_within_the_same_width(self):
        self.assertEqual(script.two_rows("水溫剛好才會有甜味"), "水溫剛好\n才會有甜味")
        self.assertEqual(script.two_rows("How hot is your water?"), "How hot\nis your water?")

    def test_terms_override_a_preferred_boundary_but_keep_the_original_spelling(self):
        rows, _ = spoken("我想介紹星際水溫計給你", simplified=True, terms=["星際水溫計"])
        self.assertTrue(any("星際水溫計" in row for row in rows), rows)
        self.assertEqual("".join(rows), "我想介紹星際水溫計給你")

    def test_reflow_changes_no_audio_and_srt_uses_the_same_caption_edges(self):
        take, levels = talk.take()
        identifier = talk.names(take)["hot"]

        def build(text):
            lines, review = script.read(f"{identifier} | | {text}", take)
            result = cut.build(lines, take, levels, "original", review)
            self.assertEqual(review.stop, [])
            return result

        manual = build("水太燙就會又，苦又澀")
        automatic = build("水太燙就會*又苦又澀*")
        self.assertEqual(manual.pieces, automatic.pieces)
        self.assertEqual([c.text for c in automatic.cues], ["水太燙", "就會*又苦又澀*"])
        self.assertEqual([c.splitlines()[2] for c in cut.srt(automatic.cues).strip().split("\n\n")], ["水太燙", "就會又苦又澀"])
        first, second = automatic.cues
        self.assertLess(first.t0, first.t1)
        self.assertLessEqual(first.t1, second.t0)
        self.assertLess(second.t0, second.t1)
