# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Previewing a draft should require editorial review, not hand-coding a missing effect."""

import json
import unittest
from pathlib import Path

from lereels_kit import sample
from lereels_kit.board import Board, dump, review, spoken_words
from lereels_kit.cut import Cue
from lereels_kit.plan import openings, quick_board, sentence_ends
from lereels_kit.stage import Stage
from lereels_kit.text import units


def short(rows):
    step = 11 / len(rows)
    cues = [Cue(f"{i + 1:03d}", row, i * step, (i + 1) * step, [(u, i * step + j / 8) for j, u in enumerate(units(row))]) for i, row in enumerate(rows)]
    words = [{"a": c.t0, "b": c.t1, "p": "."} for c in cues]
    return cues, words, {c.id: {"to": i + 1} for i, c in enumerate(cues)}


class QuickPlan(unittest.TestCase):
    def test_coffee_drafts_can_be_staged_and_checked_without_manual_json(self):
        for language in ("en", "zh"):
            for energy in ("calm", "normal", "high"):
                for picture in (True, False):
                    with self.subTest(language=language, energy=energy, picture=picture):
                        stage = sample.stage("bold", energy, 0.2, 40, picture, language=language)
                        cues, take = stage.plan.cues, stage.take
                        args = cues, take["words"], {x["id"]: x for x in take["lines"]}, stage.look, energy, "remember", picture, 1.0
                        raw = quick_board(*args)
                        self.assertEqual(raw, json.loads(dump(quick_board(*args))))
                        self.assertNotIn("free", raw)
                        board = Board(raw, cues, stage.plan.seconds, stage.look, Path("."), picture)
                        self.assertTrue({"hook", "setup", "point", "rehook", "turn", "payoff", "closing"} <= {s.role for s in board.scenes})
                        self.assertTrue(all(s.t1 - s.t0 >= 1.2 for s in board.scenes))
                        drawn = Stage(take, stage.plan, board, stage.look, stage.reel, stage.level, 0.2)
                        self.assertEqual(review(board, drawn, spoken_words(cues), []).stop, [])
                        custom = [e for s in board.scenes for e in s.raw["effects"] if "made" in e]
                        self.assertEqual(len(custom), 1 if energy == "calm" else 2)
                        for effect in custom:
                            self.assertNotIn("use", effect)
                            self.assertNotIn("confirmed", effect)
                            self.assertTrue(effect["why"] and effect["sounds"])
                            self.assertTrue(any("text" in layer for layer in effect["layers"]))
                            self.assertTrue(any("rect" in layer for layer in effect["layers"]))

    def test_twelve_seconds_without_a_measure_or_icon_keeps_a_real_speech_pattern(self):
        args = short(["We waited", "it felt strange", "we tried again", "nothing shifted", "then we paused", "and we knew"])
        look = sample.scene().look
        for energy in ("calm", "normal", "high"):
            raw = quick_board(*args, look, energy, "remember", True, 1.0, False)
            board = Board(raw, args[0], 12, look, Path("."))
            self.assertEqual(review(board, None, spoken_words(args[0]), []).stop, [])
            self.assertEqual((board.scenes[0].role, board.scenes[-1].role), ("hook", "closing"))
            self.assertLessEqual(len(board.scenes), len(args[0]))
            accent = next(e for s in raw["scenes"] for e in s["effects"] if "made" in e)
            self.assertTrue(any("voice" in layer for layer in accent["layers"]))
            self.assertGreater(len({layer["at"] for layer in accent["layers"] if "rect" in layer}), 1)

    def test_title_budget_does_not_leave_the_start_of_the_next_phrase(self):
        cues, words, ids = short(["A blue sky", "above the hills", "look for the", "smallest house", "The light", "is still on"])
        words[0]["p"], words[1]["p"], words[2]["p"] = "", ",", ""
        board = quick_board(cues, words, ids, sample.scene().look, "calm", "remember", True, 1.0)
        title = board["scenes"][0]["effects"][0]["text"]
        suggestion = openings(cues, sentence_ends(cues, words, ids))[0]
        self.assertEqual(title.replace("*", ""), "A blue sky\nabove the hills")
        self.assertEqual(suggestion, title.replace("*", ""))

    def test_comparison_survives_a_pause_and_explicit_hook_still_wins(self):
        rows = ["Most people think", "the hotter", "the better", "that is wrong", "too hot", "it turns bitter", "try again"]
        cues, words, ids = short(rows)
        words[0]["p"] = ""
        args = cues, words, ids, sample.scene().look, "calm", "remember", True, 1.0

        def title(**kwargs):
            line = quick_board(*args, **kwargs)["scenes"][0]["effects"][0]["text"]
            return " ".join(line.replace("*", "").split())

        self.assertEqual(title(), "Most people think the hotter the better")
        self.assertEqual(title(hook="Keep|*your kettle*"), "Keep your kettle")

    def test_rehook_keeps_the_spoken_measure_with_its_qualifier(self):
        for measure, qualifier in (("to 225 grams", "of water"), ("to 92 degrees", "Celsius")):
            rows = ["Start here", "grab a scale", "fill the cup", measure, qualifier, "brew slowly", "enjoy"]
            board = quick_board(*short(rows), sample.scene().look, "calm", "remember", True, 1.0)
            rehook = next(s for s in board["scenes"] if s["role"] == "rehook")
            self.assertEqual(rehook["effects"][0]["text"], measure[3:] + "\n" + qualifier)

    def test_a_long_measure_wraps_without_splitting_the_number_and_unit(self):
        rows = ["Start here", "grab a scale", "fill the cup", "let it bloom for 30 seconds", "pour slowly", "brew slowly", "enjoy"]
        board = quick_board(*short(rows), sample.scene().look, "calm", "remember", True, 1.0)
        rehook = next(s for s in board["scenes"] if s["role"] == "rehook")
        self.assertEqual(rehook["effects"][0]["text"], "let it bloom\nfor 30 seconds")

    def test_voice_only_typing_does_not_drop_the_last_word(self):
        rows = ["How hot?", "Most people", "Too hot and it turns bitter", "Just right", "the water", "turns sweet", "try again"]
        board = quick_board(*short(rows), sample.scene().look, "calm", "remember", False, 1.0)
        typed = [e["text"] for s in board["scenes"] for e in s["effects"] if e.get("use") == "typed"]
        self.assertIn(rows[2], typed)

    def test_two_lines_keep_the_title_and_ending(self):
        cues, words, ids = short(["A quiet moment", "take it in"])
        cues[0].t1 = cues[1].t0 = 3.0
        cues[1].t1 = 6.0
        cues[1].units = [(u, t - 2.5) for u, t in cues[1].units]
        look = sample.scene().look
        raw = quick_board(cues, words, ids, look, "calm", "remember", True, 1.0)
        board = Board(raw, cues, 7, look, Path("."))
        self.assertEqual([s.role for s in board.scenes], ["hook", "closing"])
        self.assertEqual(review(board, None, spoken_words(cues), []).stop, [])

    def test_splitting_a_caption_does_not_duplicate_a_scene(self):
        cues, words, ids = short(["Soft", "sound", "light", "shade", "dark", "dawn"])
        cues[1].id = cues[0].id
        look = sample.scene().look
        raw = quick_board(cues, words, ids, look, "calm", "save", True, 1.0, False, "Watch|the light")
        board = Board(raw, cues, 12, look, Path("."))
        self.assertEqual([c for s in board.scenes for c in s.cues], cues)
        self.assertIn(cues[1], board.scenes[0].cues)
        self.assertIn("Watch", board.hook)
        self.assertNotIn("cutout", [s.shot for s in board.scenes])
