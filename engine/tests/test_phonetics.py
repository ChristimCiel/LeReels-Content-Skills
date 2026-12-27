# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Bound the phonetic gate independently from a writer's choice of wording."""

import unittest

from lereels_kit.phonetics import english_alternatives, is_homophone


class Phonetics(unittest.TestCase):
    def test_phrase_context_selects_the_reading_of_a_polyphonic_character(self):
        for before, after in (("銀航", "銀行"), ("音月", "音樂"), ("躁音", "噪音"), ("簡輯", "剪輯"), ("原型", "圓形")):
            with self.subTest(before=before):
                self.assertTrue(is_homophone(before, after, "zh"))
                self.assertTrue(is_homophone(after, before, "zh"))
        for before, after in (("銀型", "銀行"), ("航星", "行星"), ("音勒", "音樂")):
            self.assertFalse(is_homophone(before, after, "zh"))

    def test_mandarin_preserves_unchanged_latin_text_and_figures(self):
        self.assertTrue(is_homophone("用 AI 簡輯 3.5 秒", "用 AI 剪輯 3.5 秒", "zh"))
        for after in ("用 AI 剪輯 35 秒", "用 AI 剪輯 3,5 秒", "用 ai 剪輯 3.5 秒", "用 AI 剪接 3.5 秒"):
            self.assertFalse(is_homophone("用 AI 簡輯 3.5 秒", after, "zh"))

    def test_near_misses_and_unreadable_characters_are_not_evidence(self):
        for before, after in (("收錄", "收入"), ("飛機", "灰機"), ("旅行", "旅遊"), ("容量", "容"), ("預約", "預約！"),
                              ("銀型", "銀形態"), ("早安", "朝安"), ("\U0003134e", "\U0003134f")):
            with self.subTest(before=before, after=after):
                self.assertFalse(is_homophone(before, after, "zh"))

    def test_english_groups_are_symmetric_and_keep_sentence_case(self):
        self.assertEqual(english_alternatives("Their"), ("There", "They're"))
        self.assertEqual(english_alternatives("THEY’RE"), ("THEIR", "THERE"))
        for before, after in (("brake", "break"), ("flour", "flower"), ("write", "right"), ("sales", "sails"),
                              ("chord", "cord"), ("queue", "cue"), ("principal", "principle"), ("Its", "It’s"),
                              ("whose", "who's"), ("your", "you're"), ("Their", "They’re")):
            with self.subTest(before=before):
                self.assertTrue(is_homophone(before, after, "en"))
                self.assertTrue(is_homophone(after, before, "en"))

    def test_only_supported_word_changes_are_admitted(self):
        for before, after in (("advice", "advise"), ("lose", "loose"), ("quite", "quiet"), ("its", "Its"),
                              ("your", "You're"), ("your", "you are"), ("we're", "were"), ("their", "their"),
                              ("it's", "it’s"), ("know", "no"), ("won", "one"), ("cant", "can't"), ("cue", "cues")):
            with self.subTest(before=before, after=after):
                self.assertFalse(is_homophone(before, after, "en"))
        for word in ("bY", "bare!", "brake\n", "two", "good bye", "2", "", None):
            self.assertEqual(english_alternatives(word), ())
        self.assertFalse(is_homophone("下次", "下次", "zh"))
        self.assertFalse(is_homophone("", "", "en"))
        self.assertFalse(is_homophone("sale", "sail", "zh"))
        self.assertFalse(is_homophone("sale", "sail", "fr"))
        self.assertFalse(is_homophone("用", None, "zh"))
