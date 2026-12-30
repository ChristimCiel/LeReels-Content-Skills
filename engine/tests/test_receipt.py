# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""The receipt: nothing on the screen goes unlisted, and nothing passes the check that nobody said."""

import contextlib
import copy
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import cv2
import test_project

from lereels_kit import Problem, cli, effects, project, receipt, render, sample, script
from lereels_kit.board import Board, review, spoken_words
from lereels_kit.languages import CHINESE, ENGLISH
from lereels_kit.looks import DIRECTIONS, draw_look
from lereels_kit.stage import Stage
from lereels_kit.text import amounts, called, han_names, names, ordinary, places, units


def shown_with(stage, effect, scene=2):
    """The sample's storyboard with one effect of ours, ready to be judged."""
    raw = copy.deepcopy(stage.board.raw)
    raw["scenes"][scene]["effects"] = [effect, {"use": "punch"}]
    made = Board(raw, stage.plan.cues, stage.plan.seconds, stage.look, Path("."), True)
    return made, Stage(stage.take, stage.plan, made, stage.look, stage.reel, stage.level, 0.25)


class Truth(unittest.TestCase):
    """The check reads what is drawn, not only what the storyboard says."""

    @classmethod
    def setUpClass(cls):
        cls.stage = sample.stage("bold", "high")

    def stops(self, effect, stage=None):
        stage = stage or self.stage
        made, drawn = shown_with(stage, effect)
        found = review(made, drawn, spoken_words(stage.plan.cues), [])
        return " ".join(x for x in found.stop if "said" in x), " ".join(found.ask)

    def refused(self, word, effect):
        with self.subTest(effect=effect):
            self.assertIn(word, self.stops(effect)[0])

    def test_effect_help_cannot_be_pasted_into_a_finished_edit(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(cli.main(["effects", "title"]), 0)
        help_text = output.getvalue()
        self.assertNotRegex(help_text, "coffee|咖啡|水溫")
        title = json.loads(help_text.split("in a storyboard: ")[1].splitlines()[0])
        self.assertIn("<LR:", title["text"])
        for effect in (title, {"made": "custom", "layers": [{"group": [{"text": title["text"]}]}]}):
            with self.assertRaisesRegex(Problem, "replace effect placeholders"):
                shown_with(self.stage, {**effect, "confirmed": True})

    def test_figures_nobody_said(self):
        counter = {"text": "# cups", "count": [[0, 0], [1, 500]], "form": "{:.0f}", "size": 90}
        self.refused("500", {"use": "count", "value": "500 cups"})
        self.refused("500", {"made": "Counter", "layers": [counter]})
        self.refused("500", {"made": "Counter in a group", "layers": [{"group": [{"rect": [90, 90]}, {"group": [counter]}]}]})
        self.refused("40", {"made": "Rests on the way", "layers": [{"text": "#", "count": [[0, 0], [1, 40], [2, 40], [3, 92]], "form": "{:.0f}"}]})
        self.refused("80", {"use": "bars", "items": [{"text": "water", "value": 80}, {"text": "coffee", "value": 92}]})
        self.refused("2 (“twice", {"use": "slam", "text": "twice as good"})
        self.refused("1000000", {"use": "slam", "text": "$1M"})
        self.refused("5", {"use": "title", "text": "5 mistakes"})

    def test_second_is_not_two(self):
        self.refused("nobody said 2", {"use": "slam", "text": "2 cups"})
        for fine in ("Step 2", "2", "92°", "3 steps", "15 g"):
            with self.subTest(text=fine):
                self.assertEqual(self.stops({"use": "slam", "text": fine})[0], "")

    def test_names_nobody_said(self):
        for text in ("Starbucks", "starbucks", "like Starbucks", "Starbucks\nlied", "*Starbucks*"):
            self.refused("starbucks was not said", {"use": "slam", "text": text})
        self.refused("apple was not said", {"use": "slam", "text": "ask Apple"})
        self.assertEqual(self.stops({"use": "slam", "text": "Doctor's orders"})[0], "")  # ordinary words are free, and end up on the receipt

    def test_a_confirmed_effect_passes(self):
        self.assertEqual(self.stops({"use": "slam", "text": "500 cups", "confirmed": True})[0], "")

    def test_a_chinese_name_is_asked_about(self):
        stage = sample.stage("bold", "high", language="zh")
        self.assertIn("星巴克", self.stops({"use": "slam", "text": "星巴克"}, stage)[1])
        self.assertEqual(self.stops({"use": "slam", "text": "水溫最重要"}, stage)[1], "")
        self.assertIn("500", self.stops({"use": "slam", "text": "500 杯"}, stage)[0])


class Words(unittest.TestCase):
    def test_the_same_word_under_other_names(self):
        for a, b in (("10k", "10000"), ("first", "1"), ("2nd", "2"), ("steps", "step"), ("°", "degrees"), ("%", "percent"), ("g", "grams"), ("twelve", "12"), ("blame", "blaming"), ("sec", "seconds"), ("度", "°")):
            with self.subTest(a=a, b=b):
                self.assertTrue(called(a).names & called(b).names)
        for a, b in (("15", "50"), ("hot", "hotter"), ("celsius", "fahrenheit"), ("no", "not")):
            with self.subTest(a=a, b=b):
                self.assertFalse(called(a).names & called(b).names)

    def test_amounts_and_places(self):
        self.assertEqual((amounts("Step 3 of 5"), places("Step 3 of 5")), (["5"], {"3"}))
        self.assertEqual((amounts("第一步 15 克"), places("第一步 15 克")), (["15"], {"1"}))
        self.assertEqual(amounts("half off, twice a day, double tap"), ["0.5", "2"])
        self.assertEqual(amounts("10k views, $1M"), ["10000", "1000000"])

    def test_ordinary_words_are_no_names(self):
        for text in ("Stop blaming the beans", "Your bio is boring", "DM me", "Cold DMs work", "Before / After", "Overproofed", "Don't scroll yet", "Q4 plan", "Shoot in 4K"):
            with self.subTest(text=text):
                self.assertEqual(names(text, True), [])
        self.assertEqual(names("Lost in Lisbon", True), ["lisbon"])
        self.assertEqual(names("Merrydew's watches", True), ["merrydew"])
        self.assertTrue(ordinary("pour-over") and ordinary("unfollow") and not ordinary("Rolex"))

    def test_chinese_names(self):
        self.assertEqual(han_names("愛馬仕 的秘密"), ["愛馬仕"])
        self.assertEqual(han_names("別怪豆子"), [])


class Receipt(unittest.TestCase):
    def test_nothing_on_the_screen_goes_unlisted(self):
        """Every built-in effect, in every direction: what is drawn stands on the receipt, or it is a caption or a mark."""
        for direction in DIRECTIONS:
            for language in ("en", "zh"):
                stage = sample.stage(direction, language=language)
                listed = [receipt._flat(x.text) for x in receipt.trace(stage.board, receipt.Recording(stage.take, [], stage.board.tongue), [])]
                for s in stage.board.scenes:
                    said = receipt._flat("".join(c.text for c in s.cues))
                    for x in (x for layer in s.layers for x in receipt._drawn(layer.spec, layer.owner, layer.start, s)):
                        flat = receipt._flat(x.text)
                        with self.subTest(direction=direction, language=language, scene=s.index + 1, text=x.text):
                            self.assertTrue(not flat or flat in said or any(flat in one or not flat.replace(one, "") for one in listed) or flat in ("vs", *map(str, range(1, 9)), *(f"{k:02d}" for k in range(1, 9))))

    def test_every_effect_with_text_is_read(self):
        scene = SimpleNamespace(cues=[], t0=0.0, t1=4.0, when=lambda phrase: 1.0)
        for name, example in sample.EXAMPLES.items():
            made = effects.EFFECTS[name](sample.scene(), **example)
            scene.raw = {"effects": [{"use": name, **example}]}
            scene.layers = [SimpleNamespace(spec=spec, owner=0, start=0.0) for spec in made.get("layers", [])]
            found = [receipt._flat(x.text) for x in receipt.shown(scene) if x.at is not None]
            for text in receipt.written({"use": name, **example}):
                with self.subTest(effect=name, text=text):
                    self.assertIn(receipt._flat(text.partition("@")[0]), found)

    def test_what_was_said_and_what_was_not(self):
        stage = sample.stage("bold", "high")
        recording = receipt.Recording(stage.take, [], stage.board.tongue)
        for text, said in (
            ("92°", True), ("15 g", True), ("30 sec", True), ("*3* steps", True), ("How hot is\nyour water?", True), ("bitterness gone", True),
            ("92 °C", False), ("Hotter is worse", False), ("Is hotter better?", False), ("not bitter", False), ("the water is not the problem", False), ("Doctor approved", False), ("water hot", False),
        ):  # fmt: skip
            with self.subTest(text=text):
                self.assertEqual(recording.find(text).said, said)
        self.assertEqual(recording.find("Doctor approved").when, None)
        self.assertEqual(recording.find("92 °C").fresh, ["celsius"])
        self.assertFalse(recording.find("How hot is yours?").said)

    def test_corrected_mandarin_question_spanning_two_lines(self):
        phrase = "你平常都用幾度的水"
        words = [{"t": c, "a": k * .2, "b": (k + 1) * .2, "p": ""} for k, c in enumerate(phrase)]
        lines = [SimpleNamespace(timed=[(phrase[k], k) for k in r], words=list(r), ids=[str(r.start)], plain=text)
                 for r, text in [(range(3), "你平常"), (range(3, len(phrase)), "都用幾度的水？")]]
        recording = receipt.Recording({"words": words}, lines, sample.stage("bold", language="zh").board.tongue)
        self.assertTrue(recording.find("你平常\n都用幾度的水？").said)
        self.assertFalse(recording.find(phrase).said)

    def test_split_question_ends_at_the_mark_even_after_a_glue_word(self):
        for tongue, first, last, following, mark in (
            (ENGLISH, "You", "trust it", "Try again", "?"),
            (CHINESE, "真的", "有效", "明天再試", "？"),
        ):
            phrase = tongue.join([first, last])
            end = len(units(phrase))
            words = [{"t": t, "a": k * 0.2, "b": (k + 1) * 0.2, "p": ""} for k, t in enumerate(units(phrase) + units(following))]
            spans = [{"id": "001", "from": 0, "to": end}, {"id": "002", "from": end, "to": len(words)}]
            take = {"words": words, "notes": [], "lines": spans}
            for heard, caption in (("", ""), (mark, mark), ("", mark), (mark, "")):
                with self.subTest(phrase=phrase, heard=heard, caption=caption):
                    words[end - 1]["p"] = heard
                    lines, _ = script.read(f"001 | {first}\n001 | {last}{caption}\n002 | {following}", take)
                    recording = receipt.Recording(take, lines, tongue)
                    self.assertEqual(recording.find(f"*{first}\n{last}{mark}*\n").said, bool(heard or caption))
                    self.assertEqual(recording.find(phrase).said, not (heard or caption))
                    self.assertTrue(recording.find(following).said)
                    corrections = [f"{last}{heard} → {last}{caption}"] if heard != caption else []
                    self.assertEqual(receipt.corrected(lines, take), corrections)

    def test_both_forms_reach_review_in_either_order(self):
        def check(fixture, effects, expected):
            scene = {"lines": "001", "shot": "none", "effects": effects}
            (fixture.folder / "board.json").write_text(json.dumps({"free": True, "scenes": [scene]}), "utf-8")
            code, text = fixture.lereels("check", "--json")
            report = json.loads(text)
            status = (3, "needs_review") if any(kind == "new" for _, kind in expected) else (0, "pass")
            self.assertEqual((code, report["status"]), status, text)
            self.assertEqual([(x["text"], x["kind"]) for x in report["receipt"]], expected)

        for said, new in (("有效？", "有效"), ("It works", "It works?")):
            fixture = test_project.Several()
            self.addCleanup(fixture.doCleanups)
            with mock.patch("talk.TALK", [(said, 1.0)]):
                fixture.setUp()
            self.assertEqual(fixture.lereels("plan", "--captions", "--look", "bold")[0], 0)

            check(fixture, [{"use": "slam", "text": said}, {"use": "slam", "text": f"*{said}*"}], [(said, "said")])
            pair = [(said, "said"), (new, "new")]
            for expected in (pair, pair[::-1]):
                with self.subTest(expected=expected):
                    texts = [t for t, _ in expected]
                    check(fixture, [{"use": "slam", "text": t} for t in texts], expected)
                    check(fixture, [{"use": "swap", "wrong": texts[0], "right": texts[1]}], expected)
                    check(fixture, [{"use": "words", "lines": texts}], [(new, "new")])  # the original caption needs no second entry
            with mock.patch("lereels_kit.render.video") as video:
                self.assertEqual(fixture.lereels("render", "--strict")[0], 3)
                video.assert_not_called()

    def test_a_lost_not_turns_a_sentence_around(self):
        words, t = [], 0.0
        for unit, mark in (("It's", ""), ("not", ""), ("the", ""), ("beans", "."), ("It's", ""), ("the", ""), ("water", ".")):
            words.append({"t": unit, "a": t, "b": t + 0.3, "p": mark})
            t += 0.4
        recording = receipt.Recording({"words": words}, [], sample.stage("bold").board.tongue)
        self.assertFalse(recording.find("It's the beans").said)
        self.assertTrue(recording.find("It's the water").said)
        self.assertTrue(recording.find("Not the beans").said)

    def test_a_corrected_caption_replaces_what_was_misheard(self):
        """The computer heard 2021 twice, but the first time it was 2020, and a name came out as two words."""
        words = [{"t": t, "a": k * 0.5, "b": k * 0.5 + 0.4, "p": p} for k, (t, p) in enumerate((("In", ""), ("2021", ","), ("in", ""), ("2021", ","), ("merry", ""), ("dew", ".")))]
        rows = ([("In", 0), ("2020", 1)], [("in", 2), ("2021", 3)], [("Merrydew", 4)])
        lines = [SimpleNamespace(timed=row, words=[i for _, i in row] + [5] * (row[0][0] == "Merrydew"), ids=[f"{k:03d}"], plain=" ".join(u for u, _ in row)) for k, row in enumerate(rows)]
        recording = receipt.Recording({"words": words}, lines, sample.stage("bold").board.tongue)
        self.assertEqual([(f.said, f.quote) for f in map(recording.find, ("2020", "2021", "Merrydew"))], [(True, "In 2020"), (True, "in 2021"), (True, "Merrydew")])
        self.assertEqual(receipt.corrected(lines, {"words": words}), ["In 2021 → In 2020", "merry dew → Merrydew"])

    def test_the_picture(self):
        stage = sample.stage("comic", "high")
        items = receipt.trace(stage.board, receipt.Recording(stage.take, [], stage.board.tongue), [])
        with tempfile.TemporaryDirectory() as tmp:
            one, two = Path(tmp) / "1.jpg", Path(tmp) / "2.jpg"
            render.receipt(stage, items, ["at merry dew → at Merrydew"], one)
            render.receipt(stage, items, ["at merry dew → at Merrydew"], two)
            self.assertEqual(one.read_bytes(), two.read_bytes())
            self.assertEqual(cv2.imread(str(one)).shape[1], 1000)
            render.receipt(stage, [], [], one)


class Kept(unittest.TestCase):
    """A look a person keeps is offered first in the next video."""

    def test_keep(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"LEREELS_HOME": tmp}):
            folder = Path(tmp) / "a.reel"
            (folder / ".work").mkdir(parents=True)
            (folder / ".work" / "take.json").write_text("{}")
            current = project.Project(folder)
            self.assertIsNone(project.kept(current))
            self.assertEqual(cli.main(["keep", str(folder)]), 2)  # there is no look yet
            look = draw_look(5, "retro")
            (folder / "look.json").write_text(json.dumps(look))
            self.assertEqual(cli.main(["keep", str(folder)]), 0)
            self.assertEqual(project.kept(current), json.loads(json.dumps(look)))
            self.assertIsNone(project.kept(project.Project(Path(tmp) / "b.reel")))
            self.assertFalse((Path(tmp) / "look.json").exists())
            self.assertEqual(cli.main(["keep", str(folder), "--forget"]), 0)
            self.assertIsNone(project.kept(current))
            self.assertTrue(current.look.exists())

    def test_no_two_looks_are_the_same(self):
        seen = {json.dumps({k: v for k, v in draw_look(seed * 7919).items() if k != "seed"}, sort_keys=True) for seed in range(1500)}
        self.assertEqual(len(seen), 1500)


if __name__ == "__main__":
    unittest.main()
