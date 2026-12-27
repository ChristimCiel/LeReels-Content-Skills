# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""The language of layers, and every built-in effect in every direction."""

import copy
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from lereels_kit import Problem, effects, paint, sample
from lereels_kit.board import Board
from lereels_kit.languages import LANGUAGES
from lereels_kit.layers import _BLEND, LOOPS, WAYS, Layer, World, moving, spoken
from lereels_kit.looks import DIRECTIONS, Look, draw_look
from lereels_kit.paint import EASE
from lereels_kit.stage import Stage


def world(look=None, **more):
    return World(look or Look(draw_look(3, "bold")), 4.0, **{"when": lambda phrase: {"水溫": 1.0, "豆子": 2.0}.get(phrase), **more})


def picture(spec, t=2.0, where=None, wide=540, tall=960):
    """One layer, drawn alone."""
    sheet = paint.Sheet(wide, tall, wide / 1080)
    env = {"t": t, "T": t, "p": 0.5, "i": 0.0, "n": 1.0, "a": 0.6, "W": 1080.0, "H": 1920.0, "face_x": 540.0, "face_y": 780.0, "face_h": 470.0, "seed": 3.0, "pi": np.pi, "length": 4.0}
    layer = Layer(spec, where or world())
    if layer.alive(t):
        layer.draw(sheet.canvas, t, env)
    return sheet.pixels.copy()


class Language(unittest.TestCase):
    def test_every_kind_of_layer_draws_something(self):
        for spec in (
            {"text": "水溫"}, {"icon": "coffee"}, {"path": "M0 0 L200 0 L100 200 Z"}, {"rect": [200, 100]}, {"circle": 90}, {"line": [[0, 0], [200, 90]]}, {"poly": 90, "sides": 5}, {"star": 90}, {"panel": [300, 200]},
            {"voice": "bars", "size": [400, 200]}, {"voice": "wave", "size": [400, 200]}, {"voice": "ring", "size": [400, 400]}, {"group": [{"circle": 50}]},
            {"shader": "half4 main(float2 q) { return half4(c1.rgb, 1); }", "size": [300, 300]},
        ):  # fmt: skip
            self.assertGreater(int((picture(spec)[..., 3] > 0).sum()), 200, spec)

    def test_every_way_to_arrive_and_leave(self):
        for way in WAYS:
            for by in ("all", "char", "word", "line"):
                spec = {"text": "手沖 咖啡\n水溫", "in": {"name": way, "by": by}, "out": way, "for": 3}
                for t in (0.02, 0.2, 1.5, 2.9):
                    picture(spec, t)
                self.assertGreater(int((picture(spec, 1.6)[..., 3] > 0).sum()), 1000, way)
            picture({"rect": [200, 100], "in": way, "out": way, "for": 3}, 0.1)

    def test_loops_blends_tilt_and_erase(self):
        for loop in LOOPS:
            picture({"rect": [200, 100], "loop": loop})
        for blend in _BLEND:
            picture({"rect": [200, 100], "blend": blend})
        flat, tilted = picture({"rect": [600, 600]}), picture({"rect": [600, 600], "tilt": [60, 0]})
        self.assertLess(int((tilted[..., 3] > 0).sum()), int((flat[..., 3] > 0).sum()) * 0.7)
        bitten = picture({"group": [{"rect": [600, 600]}, {"circle": 200, "blend": "erase"}]})
        self.assertEqual(int(bitten[480, 270, 3]), 0)
        self.assertGreater(int(bitten[480 - 130, 270 - 130, 3]), 200)

    def test_numbers_formulas_and_keyframes(self):
        env = {"t": 0.5, "i": 2.0}
        self.assertEqual(moving(7), 7.0)
        self.assertAlmostEqual(moving("10 + i*3")(env), 16)
        self.assertAlmostEqual(moving([[0, 0], [1, 10, "linear"]])(env), 5)
        self.assertAlmostEqual(moving([["水溫", 0], ["水溫+1", 10, "linear"]], "y", lambda p: 1.0 + spoken(p)[1])({"t": 1.5}), 5)
        self.assertEqual(spoken("一點關聯-0.25"), ("一點關聯", -0.25))
        for how in EASE:
            self.assertAlmostEqual(moving([[0, 0], [1, 1, how]])({"t": 1.0}), 1.0, delta=0.02, msg=how)

    def test_a_formula_is_never_code(self):
        for bad in ("__import__('os')", "open('x')", "(1).__class__", "[1][0]", "lambda: 1", "t if", "'a'*3", "globals()", "x := 3"):
            with self.assertRaises(Problem, msg=bad):
                moving(bad)

    def test_mistakes_are_explained(self):
        for bad in (
            {"text": "a", "rect": [1, 1]}, {"text": "a", "colour": "red"}, {"text": "a", "fill": "pinkish"}, {"text": "a", "in": "teleport"}, {"text": "a", "at": "沒說過"}, {"icon": "no-such-symbol"}, {"rect": [9, 9], "loop": "dance"},
            {"rect": [9, 9], "blend": "magic"}, {"rect": [9, 9], "z": "sky"}, {"rect": [9, 9], "repeat": 5000}, {"image": "nothing.png"}, {"shader": "nonsense"}, {"x": 3}, "水溫",
        ):  # fmt: skip
            with self.assertRaises(Problem, msg=str(bad)):
                picture(bad)

    # An AI writes these effects. Whatever it gets wrong, it has to read what to change, not a crash.
    WRONG = ("abc", "", [], {}, None, -1, 0, 1e9, [1], "10+", [[0, 1]], [["不存在", 1], [1, 2]], {"a": 1}, True, "#12", "accent/x", [[0, "a"], [1, "b"]])

    def test_wrong_values_never_crash(self):
        fine = (
            {"text": "漲 *三倍*", "size": 200, "x": 540, "fill": "ink", "strong": {"fill": "accent"}, "box": {"fill": "card"}, "in": {"name": "rise", "by": "char"}, "loop": "float", "count": [[0, 0], [1, 3]], "fit": 800, "font": "title"},
            {"icon": "gavel", "size": 200, "y": [[0, 1], [1, 900, "back"]], "rotate": 3, "scale": 1.1, "tilt": [10, 10], "opacity": 0.5, "blur": 2, "stroke": "black", "width": 4, "shadow": "soft", "glow": 10, "at": 0, "for": 2, "clip": {"circle": 100}},
            {"path": "M0 0 L100 0", "dash": [4, 5], "trim": [0, 1], "rough": 1, "repeat": 3, "stagger": 0.1}, {"rect": [100, 50], "radius": 5}, {"star": 40, "points": 5, "inner": 10}, {"poly": 40, "sides": 5}, {"voice": "bars", "size": [300, 60], "count": 9},
        )  # fmt: skip
        for spec in fine:
            for key in spec:
                for wrong in self.WRONG:
                    with self.subTest(key=key, wrong=wrong):
                        try:
                            picture({**copy.deepcopy(spec), key: copy.deepcopy(wrong)}, 0.5, wide=108, tall=192)
                        except Problem:
                            pass

    def test_words_that_are_said_set_the_time(self):
        self.assertEqual(Layer({"circle": 9, "at": "水溫+0.5"}, world()).start, 1.5)
        self.assertEqual(Layer({"circle": 9, "at": "水溫", "until": "豆子"}, world()).end, 2.0)


class Library(unittest.TestCase):
    def test_audio_ending_keeps_long_advice_in_the_original_captions(self):
        scene = sample.scene()
        scene.shown, scene.goal = False, "remember"
        result = effects.closing(scene)
        self.assertEqual([layer.get("icon") for layer in result["layers"]], ["lightbulb"])
        self.assertFalse(any("text" in layer for layer in result["layers"]))
        self.assertTrue(result.get("captions", True))
        scene.shown = True
        self.assertFalse(effects.closing(scene)["layers"])

    def test_every_effect_in_every_direction(self):
        with tempfile.TemporaryDirectory() as tmp:
            cv2.imwrite(str(Path(tmp) / "photo.jpg"), np.full((400, 300, 3), 180, np.uint8))
            for k, direction in enumerate(DIRECTIONS):
                look = Look(draw_look(60 + k, direction))
                for full in (True, False):
                    scene = sample.scene(full, 5 + k)
                    scene.look = look
                    where = world(look, when=scene.when, folder=Path(tmp))
                    for name, make in effects.EFFECTS.items():
                        with self.subTest(direction=direction, effect=name, full=full):
                            made = make(scene, **sample.EXAMPLES[name])
                            self.assertTrue(made.get("layers") or made.get("moves"), name)
                            shown = 0
                            for spec in made.get("layers", []):
                                for t in (0.3, 1.2, 2.2, 3.2):
                                    shown = max(shown, int((picture(spec, t, where, 270, 480)[..., 3] > 40).sum()))
                            if made.get("layers") and name not in ("trail", "outline", "rays", "freeze", "clones"):  # these need a speaker
                                self.assertGreater(shown, 60, name)

    def test_wrong_values_never_crash_a_storyboard(self):
        stage = sample.stage("comic", "high", 0.12)
        for k, (name, example) in enumerate(sample.EXAMPLES.items()):
            for j, key in enumerate([*example, "at", "for", "dx", "until"]):
                raw = copy.deepcopy(stage.board.raw)
                wrong = Language.WRONG[(k + j * 5) % len(Language.WRONG)]
                raw["scenes"][1]["effects"] = [{"use": name, **example, key: wrong}]
                with self.subTest(effect=name, key=key, wrong=wrong):
                    try:
                        board = Board(raw, stage.plan.cues, stage.plan.seconds, stage.look, Path("."), True)
                        Stage(stage.take, stage.plan, board, stage.look, stage.reel, stage.level, 0.12).draw(int((board.scenes[1].t0 + 0.9) * 30))
                    except Problem as problem:
                        self.assertIn("scene 2", str(problem))

    def test_every_effect_is_listed_and_has_an_example(self):
        for language in LANGUAGES.values():
            self.assertEqual(set(effects.EFFECTS), set(language.effects), language.code)
        self.assertEqual(set(effects.EFFECTS), set(sample.EXAMPLES))

    def test_long_words_stay_on_the_screen(self):
        scene = sample.scene(True)
        for name in ("title", "slam", "stamp", "rehook", "tag", "echo", "behind"):
            for text in ("Merrydew", "*Everything* changes", "Why does your\n*coffee taste bad*", "一二三四五六七八", "手沖\n咖啡為什麼會苦"):
                for spec in effects.EFFECTS[name](scene, text=text)["layers"]:
                    if "text" in spec and isinstance(spec.get("x", 540), (int, float)):
                        layer = Layer(spec, world(scene.look, when=scene.when))
                        self.assertLess(layer.words.wide, 1100, f"{name} {text}")


class Drawing(unittest.TestCase):
    def test_the_same_input_gives_the_same_pictures(self):
        one, two = sample.stage("comic", scale=0.2), sample.stage("comic", scale=0.2)
        for n in (12, 130, 300, 410):
            self.assertTrue(np.array_equal(one.draw(n), two.draw(n)), n)

    def test_frames_can_be_drawn_in_any_order(self):
        one, two = sample.stage("retro", scale=0.2), sample.stage("retro", scale=0.2)
        forward = {n: one.draw(n).copy() for n in (60, 61, 200, 330)}
        for n in (330, 61, 200, 60):
            self.assertLess(np.abs(two.draw(n).astype(int) - forward[n]).mean(), 0.6, n)

    def test_rare_names_can_be_written(self):
        look = Look(draw_look(3, "note"))
        for font in ("sans", "note", "serif", "round", "marker", "hand", "pixel"):
            for char in "喆堃珉瑄翊睿祐昀芮妤晞懋燁曄筠彣姵侑靚皓暐玟焄峮璟碁鑫淼垚陳王臺灣ㄅㄆㄇ「」…":
                glyphs, wide = paint.line(char, look.type(font, 100))
                self.assertTrue(glyphs and wide > 20, f"{font} {char}")
                self.assertNotEqual(glyphs[0].font.unicharToGlyph(ord(char)), 0, f"{font} {char}")


if __name__ == "__main__":
    unittest.main()
