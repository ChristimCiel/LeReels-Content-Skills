# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""The storyboard's rules: only the truth on the screen, a hook, rehooks and an ending, enough going on, nothing in the way."""

import copy
import json
import re
import unittest
from pathlib import Path

import numpy as np

from lereels_kit import Problem, board, cli, decor, person, sample
from lereels_kit.board import Board, dump, load, review, spoken_words
from lereels_kit.cut import Cue
from lereels_kit.looks import DIRECTIONS, Look, draw_look
from lereels_kit.plan import _figure, _hook, first_board, hook_rows, key_word
from lereels_kit.script import three_rows
from lereels_kit.stage import Stage
from lereels_kit.text import CJK, units

OWN = {"made": "Thermometer", "why": "It rises when the water is mentioned", "layers": [{"line": [[0, 0], [0, -300]], "stroke": "accent", "width": 40, "x": 900, "y": 1500, "in": {"name": "draw", "for": 0.6}}], "sounds": [["riser", 0, 0.5]]}


def judge(stage, raw, take=None):
    made = Board(raw, stage.plan.cues, stage.plan.seconds, stage.look, Path("."), stage.reel is not None)
    drawn = Stage(take or stage.take, stage.plan, made, stage.look, stage.reel, stage.level * 0 - 30, 0.25)
    return review(made, drawn, spoken_words(stage.plan.cues), [])


class Framing(unittest.TestCase):
    def test_landscape_is_fitted_only_by_default_on_new_plans(self):
        self.assertTrue(cli._fit({"size": [960, 540]}, None))
        self.assertFalse(cli._fit({"size": [960, 540]}, "crop"))
        self.assertFalse(cli._fit({"size": [540, 960]}, None))
        self.assertFalse(cli._fit({"size": [0, 0]}, None))
        with self.assertRaises(Problem):
            cli._fit({"size": [0, 0]}, "fit")

    def test_fitting_a_captions_only_board_does_not_add_graphics(self):
        base = sample.stage("bold", "calm", scale=0.25)
        take = {**base.take, "size": [960, 540], "faces": []}
        raw = {"rules": "captions", "framing": "fit", "scenes": []}
        made = Board(raw, base.plan.cues, base.plan.seconds, base.look, Path("."), True)
        stage = Stage(take, base.plan, made, base.look, base.reel, base.level, 0.25)
        self.assertTrue(stage.captions)
        for scene in made.scenes:
            self.assertTrue(scene.window.fitted)
            self.assertFalse(scene.decor)
            self.assertFalse(scene.layers)

    def test_fit_protects_the_whole_frame_during_camera_motion(self):
        base = sample.stage("bold", "calm", scale=0.25)
        take = {**base.take, "size": [960, 540], "faces": []}
        raw = {"framing": "fit", "scenes": [{"shot": "top", "lines": "001", "effects": [{"use": "push"}]}]}
        made = Board(raw, base.plan.cues, base.plan.seconds, base.look, Path("."), True)
        stage = Stage(take, base.plan, made, base.look, base.reel, base.level, 0.25)
        scene = made.scenes[0]
        w = scene.window
        self.assertTrue(w.fitted)
        self.assertAlmostEqual(w.w / w.h, 16 / 9)
        self.assertEqual(stage._crop(0, w, 1.4), (0, 0, 960, 540))
        scene.moves.append({"move": "shake", "at": 0.0})
        stage.frame.fill(0)
        stage.frame[:, 0] = 255
        edge = stage.frame.copy()
        stage._shake(scene, 0.0)
        np.testing.assert_array_equal(stage.frame, edge)
        for t in (0, 0.2, 0.5):
            matrix = stage._matrix(scene, w, 0, t, 1)
            for dx, dy in ((0, 0), (1, 1)):
                source = matrix @ [w.x + dx * w.w - 0.5, w.y + dy * w.h - 0.5, 1]
                np.testing.assert_allclose(source, [dx * 960 - 0.5, dy * 540 - 0.5], atol=0.001)
        with self.assertRaises(Problem):
            Board({**raw, "framing": "fitx"}, base.plan.cues, base.plan.seconds, base.look, Path("."), True)


class English(unittest.TestCase):
    ROWS = ["Most people", "blame the beans", "when their", "coffee tastes bitter", "it is almost", "always the water", "step one", "set your water to 92", "step two", "use 15 grams", "of coffee",
            "I learned this from", "James in 2019 and", "I never went back", "What temperature", "do you use?"]  # fmt: skip

    def test_an_english_recording_gets_an_english_storyboard(self):
        cues = [Cue(f"{k + 1:03d}", row, k * 1.5, k * 1.5 + 1.5, [(u, k * 1.5 + 0.2 * n) for n, u in enumerate(units(row))]) for k, row in enumerate(self.ROWS)]
        words = [{"p": "." if k in (5, 10, 13, 15) else "", "a": c.t0, "b": c.t1 - 0.2} for k, c in enumerate(cues)]
        ids = {c.id: {"to": k + 1} for k, c in enumerate(cues)}
        for direction in DIRECTIONS:
            for energy in board.ENERGY:
                for picture in (True, False):
                    with self.subTest(direction=direction, energy=energy, picture=picture):
                        raw = first_board(cues, words, ids, Look(draw_look(3, direction)), energy, "save", picture, 1.0)
                        used = [e for s in raw["scenes"] for e in s["effects"]]
                        self.assertEqual([e for e in used if re.search(f"[{CJK}]", json.dumps(e, ensure_ascii=False))], [])
                        self.assertIn("Save this", [e.get("ask") for e in used])

    def test_english_words_are_free_but_names_and_figures_are_not(self):
        stage = sample.stage("bold", "high")

        def stops(text):
            raw = copy.deepcopy(stage.board.raw)
            raw["scenes"][2]["effects"] = [{"use": "slam", "text": text, "at": 0}, {"use": "punch"}]
            made = Board(raw, stage.plan.cues, stage.plan.seconds, stage.look, Path("."), True)
            drawn = Stage(stage.take, stage.plan, made, stage.look, stage.reel, stage.level * 0 - 30, 0.25)
            return " ".join(s for s in review(made, drawn, " ".join(self.ROWS), []).stop if "slam" in s)

        self.assertNotIn("was not said", stops("Save this"))
        self.assertIn("rolex was not said", stops("like a Rolex"))
        self.assertIn("nobody said 500", stops("500 cups"))


class Frame(unittest.TestCase):
    """The rules, tried on the English sample."""

    language = "en"
    WRONG_FIGURE = "95 degrees"
    WRONG_ROWS = (("Bitter, not the beans", "no commas"), ("Bitter. Not the beans", "no commas"), ("Why does your coffee always taste so bitter", "a title row is too wide"))
    WORDS = ["the water", "the beans"]
    TOO_WIDE = "water water"

    @classmethod
    def setUpClass(cls):
        cls.stage = sample.stage("bold", "high", language=cls.language)
        cls.raw = copy.deepcopy(cls.stage.board.raw)
        for k in (1, 3):  # the first draft leaves the inventing to the AI
            cls.raw["scenes"][k]["effects"] = [*cls.raw["scenes"][k]["effects"][:2], OWN]

    def refuse(self, change, word):
        raw = copy.deepcopy(self.raw)
        change(raw)
        stops = judge(self.stage, raw).stop
        self.assertTrue(any(word in s for s in stops), f"expected {word!r} in {stops}")

    def test_the_first_draft_with_own_effects_passes(self):
        self.assertEqual(judge(self.stage, self.raw).stop, [])

    def test_the_first_draft_alone_asks_for_own_effects(self):
        stops = judge(self.stage, self.stage.board.raw).stop
        self.assertEqual(len(stops), 1, stops)
        self.assertIn("your own", stops[0])

    def test_a_figure_nobody_said(self):
        self.refuse(lambda b: b["scenes"][2]["effects"].append({"use": "tag", "text": self.WRONG_FIGURE}), "nobody said 95")

    def test_a_name_nobody_said(self):
        self.refuse(lambda b: b["scenes"][2]["effects"].append({"use": "tag", "text": "Starbucks"}), "starbucks was not said")

    def test_a_confirmed_figure_passes(self):
        raw = copy.deepcopy(self.raw)
        raw["scenes"][2]["effects"] = [{"use": "slam", "text": self.WRONG_FIGURE, "confirmed": True}, {"use": "punch"}]
        self.assertFalse([s for s in judge(self.stage, raw).stop if "95" in s])

    def test_commas_wrong_characters_and_long_rows(self):
        for text, answer in self.WRONG_ROWS:
            self.refuse(lambda b: b["scenes"][0]["effects"].__setitem__(0, {"use": "title", "text": text}), answer)  # noqa: B023

    def test_the_hook_is_missing(self):
        self.refuse(lambda b: b["scenes"][0].update(effects=[{"use": "punch"}, {"use": "shake"}]), "no hook")

    def test_the_ending_is_missing(self):
        self.refuse(lambda b: b["scenes"][-1].update(effects=[{"use": "punch"}, {"use": "shake"}]), "no ending")

    def test_nothing_catches_the_attention_again(self):
        def change(b):
            for s in b["scenes"][1:-1]:
                s["role"] = "point"

        if self.stage.plan.seconds > 20:
            self.refuse(change, "nothing catches the attention again")

    def test_too_little_and_too_much(self):
        self.refuse(lambda b: b["scenes"][2].update(effects=[{"use": "punch"}]), "two or three")
        self.refuse(lambda b: b["scenes"][2].update(effects=[{"use": q} for q in ("punch", "shake", "sway", "push", "burst")]), "More than four")

    def test_the_same_shot_all_the_time(self):
        self.refuse(lambda b: [s.update(shot="full") for s in b["scenes"]], "all use the shot `full`")

    def test_the_same_effect_all_the_time(self):
        self.refuse(lambda b: [s["effects"].append({"use": "burst"}) for s in b["scenes"]], "it is a habit")

    def test_effects_on_top_of_each_other(self):
        self.refuse(lambda b: b["scenes"][2].update(shot="top", effects=[{"use": "slam", "text": self.WORDS[0], "at": 0}, {"use": "list", "items": self.WORDS, "at": 0}]), "lie on top of each other")

    def test_text_that_leaves_the_screen(self):
        self.refuse(lambda b: b["scenes"][2]["effects"].append({"made": "x", "layers": [{"text": self.TOO_WIDE, "size": 400, "y": 500, "in": "none"}]}), "runs off the screen")

    def test_freedom_turns_rules_into_advice(self):
        raw = {**copy.deepcopy(self.raw), "free": True}
        raw["scenes"][0]["effects"] = []
        found = judge(self.stage, raw)
        self.assertEqual(found.stop, [])
        self.assertTrue(any("no hook" in t for t in found.tips))

    def test_wrong_words_are_explained(self):
        for change in (
            {"shot": "sideways"}, {"cut": "explode"}, {"ground": "lava"}, {"tone": "pink"}, {"role": "boss"}, {"lines": "900"}, {"effects": [{"use": "magic"}]}, {"effects": [{"use": "slam"}]},
            {"effects": [{"made": "nothing"}]}, {"effects": [{"use": "slam", "text": "water", "at": "never said this"}]}, {"effects": [{"use": "burst", "kind": "cake"}]},
        ):  # fmt: skip
            raw = copy.deepcopy(self.raw)
            raw["scenes"][2].update(change)
            with self.assertRaises(Problem, msg=str(change)):
                judge(self.stage, raw)
        for change in ({"energy": "wild"}, {"goal": "money"}):
            with self.assertRaises(Problem, msg=str(change)):
                judge(self.stage, {**copy.deepcopy(self.raw), **change})

    def test_a_board_can_be_written_and_read(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "board.json"
            file.write_text(dump(self.raw), "utf-8")
            self.assertEqual(load(file), self.raw)
            file.write_text("{", "utf-8")
            with self.assertRaises(Problem):
                load(file)


class FrameInChinese(Frame):
    """The same rules, tried on the Chinese sample."""

    language = "zh"
    WRONG_FIGURE = "95 度"
    WRONG_ROWS = (("會苦，不是豆子", "no commas"), ("这杯咖啡", "Simplified"), ("手沖咖啡為什麼每次喝起來都很苦", "a title row is too wide"))
    WORDS = ["水溫", "豆子"]
    TOO_WIDE = "水溫水溫水溫"


class Outline(unittest.TestCase):
    """Recordings in which the speaker cannot be cut out cleanly: drawn figures, masks, very dark rooms."""

    def draft(self, direction, outline):
        stage = sample.stage(direction, "normal")
        take = {**stage.take, "cut": outline}
        raw = first_board(stage.plan.cues, take["words"], {x["id"]: x for x in take["lines"]}, stage.look, "normal", "comment", True, 1.0, outline)
        return stage, take, raw

    def test_the_draft_leaves_out_what_needs_the_outline(self):
        for direction in DIRECTIONS:
            stage, take, raw = self.draft(direction, False)
            self.assertFalse([s for s in judge(stage, raw, take).stop if "own" not in s], direction)

    def test_a_cut_out_is_refused(self):
        stage, take, raw = self.draft("bold", False)
        raw["scenes"][1]["shot"] = "cutout"
        raw["scenes"][2] = {**raw["scenes"][2], "shot": "full", "effects": [{"use": "trail"}]}
        stops = " ".join(judge(stage, raw, take).stop)
        self.assertIn("scene 2: the shot cutout cuts the speaker out", stops)
        self.assertIn("scene 3: trail cuts the speaker out", stops)

    def test_the_soft_stand_in_covers_the_face(self):
        mask = person.bust([0.35, 0.3, 0.3, 0.2], (360, 640))
        self.assertGreater(int(mask[200:310, 140:220].min()), 200)
        self.assertLess(int(mask[:60].max()), 12)

    def test_a_picture_without_a_person_is_not_cut(self):
        noise = np.random.default_rng(1).integers(0, 255, (640, 360, 3), np.uint8)
        self.assertFalse(person.clean([noise] * 4, [[0.3, 0.3, 0.4, 0.3]] * 4))
        self.assertFalse(person.clean([noise], [None]))


class Figure(unittest.TestCase):
    def test_a_figure_keeps_its_own_unit_only(self):
        said = {"to 92 degrees": "92°", "save $500 a month": "$500", "85 percent of people": "85%", "about 85% of them": "85%", "in 30 seconds": "30 seconds", "2,400 followers": "2,400 followers", "3 steps to fix it": "3 steps", "it took 40 tries": "40"}
        for text, value in said.items():
            self.assertEqual(_figure([Cue("001", text, 0, 1)])["value"], value)
        said = {"第二步15克咖啡粉": "15 克", "有 100 萬人看過": "100 萬人", "佔了85%的人": "85 %", "賣了1,200元": "1,200 元", "只要 3.5 倍": "3.5 倍"}
        for text, value in said.items():
            self.assertEqual(_figure([Cue("001", text, 0, 1)])["value"], value)

    def test_years_orders_and_names_are_no_quantities(self):
        for text in ("2019 年我開始", "第 2 步", "第12集", "iPhone 15 Pro", "GPT5 出來了", "in 2019 I began", "step 2 is easy", "the iPhone 15 is out", "top 10"):
            self.assertIsNone(_figure([Cue("001", text, 0, 1)]), text)


class Opening(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cues = sample.stage("bold", "high", language="zh").plan.cues

    def test_a_question_that_runs_over_several_captions_stays_whole(self):
        plan = sample.stage("bold", "high").plan
        self.assertEqual(_hook(plan.cues).replace("*", "").replace("\n", " "), "Why does your coffee taste so bitter?")
        self.assertEqual(sample.stage("bold", "high").board.raw["scenes"][-1]["effects"][0]["text"].replace("*", "").replace("\n", " "), "How hot is your water?")

    def test_the_default_line_is_never_half_a_sentence(self):
        rows = ["If your coffee", "tastes bitter", "it's probably", "not the beans"]
        cues = [Cue(f"{k + 1:03d}", row, k, k + 1) for k, row in enumerate(rows)]
        self.assertEqual(_hook(cues, {1, 3}), "If your coffee\n*tastes bitter*")

    def test_long_titles_get_three_rows_only_if_the_letters_grow(self):
        self.assertEqual(three_rows("Why does your coffee taste so bitter?"), "Why does your\ncoffee taste\nso bitter?")
        self.assertEqual(three_rows("If your coffee tastes bitter"), "If your coffee\ntastes bitter")

    def test_a_chosen_line_becomes_two_rows(self):
        self.assertEqual(hook_rows("Bitter?|Blame the water"), "Bitter?\n*Blame the water*")
        self.assertEqual(hook_rows("手沖會苦|都怪水溫"), "手沖會苦\n*都怪水溫*")
        self.assertEqual(hook_rows("手沖會苦 / *都怪*水溫"), "手沖會苦\n*都怪*水溫")
        self.assertEqual(hook_rows("都怪水溫"), "*都怪水溫*")

    def test_the_default_never_breaks_off_in_the_middle(self):
        said = "".join(c.text.replace("*", "") for c in self.cues)
        for row in _hook(self.cues).replace("*", "").split("\n"):
            self.assertIn(row.rstrip("？"), said)

    def test_the_speakers_own_name_is_not_the_key_word(self):
        mine = copy.copy(self.cues[0])
        mine.text = "大家好 我是阿禾"
        self.assertNotIn("阿禾", key_word([mine, self.cues[1]]))
        rows = [Cue("001", "I'm Mia", 0, 1), Cue("002", "and here are", 1, 2), Cue("003", "the secrets", 2, 3)]
        self.assertEqual(key_word(rows), "secrets")

    def test_a_title_that_is_being_said_has_no_caption(self):
        stage = sample.stage("bold", "high", language="zh")
        raw = copy.deepcopy(stage.board.raw)
        first = stage.board.scenes[0].cues[0].text.replace("*", "")
        raw["scenes"][0]["effects"] = [{"use": "title", "text": first}]
        made = Board(raw, stage.plan.cues, stage.plan.seconds, stage.look, Path("."), True)
        Stage(stage.take, stage.plan, made, stage.look, stage.reel, stage.level, 0.25)
        self.assertLess(made.scenes[0].hush[-1][0], 0.1)


class Dress(unittest.TestCase):
    def test_every_dress_can_be_drawn_and_takes_its_turn(self):
        for direction, ways in decor._DRESS.items():
            stage = sample.stage(direction, "high")
            scene = next(s for s in stage.board.scenes if not s.window.full and not s.window.cut)
            shown = {repr([sorted(spec) for spec in decor.decor(scene.look, scene, k, 9)]) for k in range(1, 9)}
            self.assertGreater(len(shown), 1, direction)
            self.assertGreater(len(ways), 1, direction)


class Drafts(unittest.TestCase):
    """The automatic storyboard is good enough to be shown, in every direction, with every energy, with and without a picture."""

    def test_every_direction(self):
        for k, direction in enumerate(DIRECTIONS):
            for energy in ("high", "normal", "calm"):
                for picture in (True, False):
                    with self.subTest(direction=direction, energy=energy, picture=picture):
                        stage = sample.stage(direction, energy, 0.2, 40 + k, picture)
                        found = review(stage.board, stage, spoken_words(stage.plan.cues), [])
                        self.assertEqual([s for s in found.stop if "your own" not in s], [])
                        roles = [s.role for s in stage.board.scenes]
                        self.assertEqual((roles[0], roles[-1]), ("hook", "closing"))

    def test_strong_energy_has_two_or_three_effects_in_every_scene(self):
        stage = sample.stage("comic", "high")
        for scene in stage.board.raw["scenes"]:
            self.assertIn(len(scene["effects"]), (2, 3, 4), scene)

    def test_captions_alone(self):
        stage = sample.stage("clean")
        plain = Board({"rules": "captions", "scenes": []}, stage.plan.cues, stage.plan.seconds, stage.look, Path("."))
        self.assertTrue(all(s.shot == "full" and not s.raw["effects"] for s in plain.scenes))
        self.assertEqual(review(plain, None, spoken_words(stage.plan.cues), []).stop, [])


if __name__ == "__main__":
    unittest.main()

__all__ = ["board"]
