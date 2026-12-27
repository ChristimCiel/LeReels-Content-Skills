# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Short scripts and the lifetime of the opening title."""

import unittest

from lereels_kit import Problem, effects, sample
from lereels_kit.board import Scene
from lereels_kit.cut import Cue
from lereels_kit.layers import Layer, World
from lereels_kit.plan import _hook, first_board, key_word, openings


class Openings(unittest.TestCase):
    def test_empty_script_offers_no_words_and_cannot_be_planned(self):
        self.assertEqual(openings([]), [])
        self.assertEqual(_hook([]), "")
        self.assertEqual(key_word([]), "")
        with self.assertRaisesRegex(Problem, "no captions"):
            first_board([], [], {}, sample.scene().look, "calm", "save", False, 0)

    def test_one_to_four_statements_only_use_available_captions(self):
        for language in ("zh", "en"):
            lines = sample.TALK[language][2:6]
            for n in range(1, 5):
                with self.subTest(language=language, count=n):
                    cues = [Cue(str(i), row, i, i + 0.9) for i, (row, _) in enumerate(lines[:n])]
                    choices = openings(cues)
                    self.assertTrue(choices[0].strip())
                    self.assertIn(cues[0].text.replace(" ", ""), "".join(choices[0].split()))
                    words = [{"a": c.t0, "b": c.t1, "p": ""} for c in cues]
                    ids = {c.id: {"to": i + 1} for i, c in enumerate(cues)}
                    board = first_board(cues, words, ids, sample.scene().look, "calm", "save", False, 0)
                    self.assertTrue(board["scenes"])

    def test_a_single_question_keeps_its_question_mark(self):
        text, mark = sample.TALK["zh"][0]
        self.assertEqual("".join(openings([Cue("1", text + mark, 0, 1)])[0].split()), text + mark)

    def test_timed_titles_end_together_even_when_letters_arrive_separately(self):
        scene = Scene(0, 0, 0, 0, 4, "hook", "full", "cut", {}, 5)
        world = World(sample.scene().look, 4)
        for style in effects.TITLES:
            with self.subTest(style=style):
                title = {"use": "title", "text": "Bitter\ncoffee", "style": style, "at": 0.25}
                relative = scene._one({**title, "for": 2.75}, sample.scene(True))
                absolute = scene._one({**title, "until": 3.0}, sample.scene(True))
                self.assertEqual(relative["layers"], absolute["layers"])
                layers = [Layer(spec, world) for spec in relative["layers"]]
                self.assertTrue(any(layer.alive(2.9) for layer in layers))
                self.assertFalse(any(layer.alive(3.0) for layer in layers))
