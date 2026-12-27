# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""English recordings: the first script, what it may say, the second listening, and the tables of every language."""

import re
import unittest
from dataclasses import fields

import numpy as np

from lereels_kit import board, cut, languages, listen, script
from lereels_kit.cut import Voice
from lereels_kit.languages import CHINESE, ENGLISH, LANGUAGES
from lereels_kit.listen import HOP
from lereels_kit.looks import DIRECTIONS
from lereels_kit.paint import icon_names
from lereels_kit.text import CJK, negations, numbers, places, units

# What is said, and the pause after it in seconds.
TALK = [
    ("If your coffee tastes bitter, it's probably not the beans.", 1.6),
    ("um", 0.5),
    ("I'm Mia, and here are 3 steps to fix it.", 1.4),
    ("First, dial your kettle.", 1.1),
    ("First, dial your kettle to 92 degrees Celsius.", 0.9),
    ("Second, 15 grams of coffee to 225 grams of water.", 1.2),
    ("Most people think hotter is better.", 1.0),
]


def take() -> tuple[dict, np.ndarray]:
    """The words with their times, and the loudness that goes with them."""
    words, loud, at = [], [], 0.6
    for text, pause in TALK:
        for raw in text.split():
            word = raw.rstrip(".,")
            words.append({"s": word, "t": word, "a": round(at, 3), "p": raw[len(word) :]})
            long = 0.14 + 0.035 * len(word)
            loud.append((at, at + long))
            at += long
        at += pause
    level = np.full(int((at + 0.5) / HOP), -68.0) + np.random.default_rng(5).random(int((at + 0.5) / HOP)) * 3
    for a, b in loud:
        span = np.s_[int(a / HOP) : int(b / HOP)]
        level[span] = -20 - 9 * np.cos(np.linspace(0, 2 * np.pi, len(level[span])))
    voice = Voice(level, words)
    for i, word in enumerate(words):
        word["b"] = round(voice.end(i), 3)
    lines, _ = script.draft(words, [], [])
    return {"words": words, "notes": [], "lines": lines, "terms": [], "language": "en"}, level


class Draft(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.take, cls.level = take()
        cls.draft = script.draft(cls.take["words"], [], [])[1]
        cls.rows = [r.split(" | ") for r in cls.draft.splitlines() if r[:1].isdigit()]
        cls.said = {r[2]: r[0] for r in cls.rows}

    def test_captions_are_short_and_whole(self):
        for row in self.rows:
            self.assertLessEqual(len(row[2].split()), 7, row)
            self.assertTrue(script.fits_caption(row[2]), row)
            self.assertNotRegex(row[2], r"[.,;:]$")
        self.assertFalse([r for r in self.rows if r[2].split()[-1].lower() in ("the", "a", "to", "of", "your", "is")], self.draft)

    def test_a_figure_stays_with_what_it_counts(self):
        text = "\n".join(r[2] for r in self.rows)
        for whole in ("3 steps", "92 degrees", "15 grams", "225 grams"):
            self.assertIn(whole, text)

    def test_a_false_start_and_a_filler_are_marked(self):
        again = [r[2] for r in self.rows if r[-1].startswith("= said again in")]
        self.assertEqual(again, ["First", "dial your kettle"], self.draft)
        self.assertTrue(any(r[-1].startswith("~ um") for r in self.rows), self.draft)

    def test_everything_around_the_captions_is_english_too(self):
        self.assertNotRegex(self.draft, f"[{CJK}]")
        self.assertIn("(a pause of", self.draft)

    def judge(self, old, new, note=""):
        self.assertIn(old, self.draft)
        text = "\n".join(re.sub(r" \| [=~] .*", "", row).replace(old, new) + (f" | {note}" if note and old in row else "") for row in self.draft.splitlines())
        return script.read(text, self.take)[1]

    def test_the_draft_itself_is_allowed(self):
        self.assertEqual(self.judge("beans", "beans").stop, [])

    def test_wrong_figures_and_turned_meanings_are_refused(self):
        self.assertIn("95", " ".join(self.judge("92 degrees", "95 degrees").stop))
        self.assertIn("turns the meaning around", " ".join(self.judge("not the beans", "the beans").stop))
        self.assertEqual(self.judge("92 degrees", "95 degrees", "confirmed").stop, [])

    def test_words_nobody_said_are_refused_and_a_spelling_is_not(self):
        self.assertTrue(self.judge("hotter is better", "espresso beats everything").stop)
        self.assertEqual(self.judge("Celsius", "celsius").stop, [])
        self.assertIn("Maya", " ".join(self.judge("I'm Mia", "I'm Maya").ask))

    def test_a_filler_that_is_deleted_is_no_longer_heard(self):
        text = "\n".join(r for r in re.sub(r" \| [=~] .*", "", self.draft).replace("um I'm", "I'm").splitlines())
        lines, review = script.read(text, self.take)
        plan = cut.build(lines, self.take, self.level, "tight", review)
        um = next(w for w in self.take["words"] if w["t"] == "um")
        self.assertFalse([p for p in plan.pieces if p.src0 / 30 < um["a"] + 0.05 < p.src1 / 30])


class Timing(unittest.TestCase):
    def test_a_word_noted_too_late_or_too_early_still_ends_with_its_own_sound(self):
        level = np.full(int(4 / HOP), -68.0) + np.random.default_rng(3).random(int(4 / HOP))
        for a, b in ((0.5, 1.0), (2.0, 2.5), (3.0, 3.4)):
            level[int(a / HOP) : int(b / HOP)] = -20
        ends = lambda *starts: [Voice(level, [{"a": s} for s in starts]).end(i) for i in range(len(starts))]  # noqa: E731
        self.assertAlmostEqual(ends(0.5, 1.01, 2.0, 3.0)[1], 1.0, delta=0.05)  # "it" was over when it was noted
        self.assertAlmostEqual(ends(0.5, 1.85, 3.0)[1], 2.5, delta=0.05)  # "First" was noted before it began
        level[int(1.0 / HOP) : int(1.86 / HOP)] = -20  # a pause of only 0.14 s
        self.assertAlmostEqual(ends(0.5, 1.9, 3.0)[1], 2.5, delta=0.05)


class Words(unittest.TestCase):
    def test_words_stay_whole(self):
        whole = lambda t: [t[a:b] for a, b in script.word_spans(t)]  # noqa: E731
        self.assertEqual(whole("it's don't stop"), ["it's", "don't", "stop"])
        self.assertEqual(whole("to 92 degrees now"), ["to", "92 degrees", "now"])
        self.assertEqual(whole("save $1,500 or 20%"), ["save", "$1,500", "or", "20%"])

    def test_numbers_and_places_in_a_row(self):
        self.assertEqual(numbers("two million"), ["2000000"])
        self.assertEqual(places("First the water. Second, the beans."), {"1", "2"})

    def test_negations(self):
        self.assertEqual([negations(t) for t in ("it isn't the beans", "never mind", "not only that", "nothing but water")], [1, 1, 0, 0])


class SecondListening(unittest.TestCase):
    def notes(self, heard, other):
        return [(n["alt"], n["number"]) for n in listen._second_opinion_english([{"s": w} for w in heard.split()], other)]

    def test_spellings_and_little_words_are_no_news(self):
        self.assertEqual(self.notes("the color of 92 degrees", "colour of ninety two degrees"), [])
        self.assertEqual(self.notes("it tastes bitter", "it tastes bitteritter"), [])

    def test_another_word_or_figure_is(self):
        self.assertEqual(self.notes("pour the water", "poor the water"), [("poor", False)])
        self.assertEqual(self.notes("use 15 grams", "use fifty grams"), [("50", True)])

    def test_repeated_endings_in_the_visible_caption_are_flagged(self):
        for word, suggestion in [("turnurn", "turn"), ("rightright", "right"), ("putut", "put")]:
            with self.subTest(word=word):
                self.assertEqual(self.notes("please " + word, "please " + suggestion), [(suggestion, False)])
                self.assertEqual(self.notes(word, word), [])
        self.assertEqual(self.notes("window", "wind"), [])
        self.assertEqual(self.notes("500500", "500"), [("500", True)])

    def test_figures_are_written_the_way_captions_show_them(self):
        def shown(text):
            words = [{"s": w.rstrip(",."), "p": w[len(w.rstrip(",.")) :], "a": 0.2 * k} for k, w in enumerate(text.split())]
            return " ".join(w["s"] + w["p"] for w in listen._figures(words))

        for said, seen in {
            "to ninety two degrees Celsius.": "to 92 degrees Celsius.",
            "fifty percent of five hundred dollars": "50% of $500",
            "in twenty nineteen I began": "in 2019 I began",
            "two million views": "2 million views",
            "one thing and two more": "one thing and two more",
            "twelve thousand people": "12,000 people",
        }.items():
            self.assertEqual(shown(said), seen)


class Tables(unittest.TestCase):
    def test_every_language_says_everything(self):
        for one in LANGUAGES.values():
            for field in fields(one):
                self.assertTrue(getattr(one, field.name) or field.name == "signs", f"{one.code}: {field.name}")
            for name in ("roles", "energies", "feels", "looks", "effects", "asks"):
                self.assertEqual(set(getattr(one, name)), set(getattr(ENGLISH, name)), f"{one.code}: {name}")
        self.assertEqual(set(ENGLISH.roles), set(board.ROLES))
        self.assertEqual(set(ENGLISH.energies), set(board.ENERGY))
        self.assertEqual(set(ENGLISH.looks), set(DIRECTIONS))

    def test_every_symbol_exists(self):
        known = set(icon_names())
        for one in LANGUAGES.values():
            self.assertEqual(sorted({s for s in one.icons.values() if s not in known}), [], one.code)

    def test_english_is_the_default(self):
        self.assertIs(languages.of(None), ENGLISH)
        self.assertIs(languages.spoken_in("Why does your coffee taste bitter?"), ENGLISH)
        self.assertIs(languages.spoken_in("這家 Merrydew 的錶"), CHINESE)
        self.assertNotRegex(repr({f.name: getattr(ENGLISH, f.name) for f in fields(ENGLISH) if f.name != "question"}), f"[{CJK}]")

    def test_what_a_person_says_leads_to_the_right_key(self):
        self.assertEqual((languages.FEELS["bold"], languages.FEELS["大膽"]), ("bold", "bold"))
        self.assertEqual((languages.ENERGIES["strong"], languages.ENERGIES["強烈"]), ("high", "high"))

    def test_units(self):
        self.assertEqual(units("it's 92 degrees"), ["it's", "92", "degrees"])


if __name__ == "__main__":
    unittest.main()
