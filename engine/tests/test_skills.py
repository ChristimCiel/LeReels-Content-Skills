# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""What the skills tell an AI has to be true: every name, every command, every example."""

import json
import re
import unittest
from pathlib import Path

import numpy as np

from lereels_kit import board, cli, effects, grounds, layout, paint, sample, sounds
from lereels_kit.languages import CHINESE, ENGLISH
from lereels_kit.layers import _KNOWN, LOOPS, WAYS, Layer, World
from lereels_kit.looks import DIRECTIONS, FEELS, Look, draw_look
from lereels_kit.script import ENGLISH_TARGET, MOST, parse
from lereels_kit.stage import CUTS, SHOTS

ROOT = Path(__file__).resolve().parents[2]
TEXTS = {p.relative_to(ROOT).as_posix(): p.read_text("utf-8") for p in [*ROOT.glob("skills/**/*.md"), *ROOT.glob("*.md")]}
BOARD, LAYERS = TEXTS["skills/storyboard/references/board.md"], TEXTS["skills/effects/references/layers.md"]


def examples(text):
    return [json.loads(block) for block in re.findall(r"```json\n(\{\"made\".*?)```", text, re.S) if "..." not in block]


class Texts(unittest.TestCase):
    def test_every_link_leads_somewhere(self):
        for name, text in TEXTS.items():
            for link in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", text):
                if not link.startswith(("http", "mailto")):
                    self.assertTrue(((ROOT / name).parent / link.partition("?")[0]).resolve().exists(), f"{name}: {link}")

    def test_every_command_exists(self):
        known = set(re.findall(r"^  (\w+)", cli.STEPS, re.M))
        for name, text in TEXTS.items():
            for command in re.findall(r"(?:^|`|engine/)lereels (\w+)", text, re.M):
                self.assertIn(command, known, name)

    def test_the_storyboard_reference_is_complete(self):
        for name in [*SHOTS, *CUTS, *grounds.KINDS, *effects.EFFECTS, *board.ROLES, *board.ENERGY]:
            self.assertRegex(BOARD, rf"`{name}`", name)
        self.assertIn(f"{len(effects.EFFECTS)} built-in effects", TEXTS["skills/storyboard/SKILL.md"])
        self.assertIn(f"{len(effects.EFFECTS)} built-in effects", TEXTS["skills/effects/SKILL.md"])

    def test_the_layer_reference_is_complete(self):
        for name in [*WAYS, *LOOPS, *paint.EASE, *sounds.LEVEL, *paint.FONTS]:
            self.assertRegex(LAYERS, rf"[`\s]{name}[`\s]", name)
        for key in _KNOWN - {"by", "gap", "colors", "count", "form", "focus", "fit", "inner", "points", "sides", "solid", "smooth", "tint", "detail", "size", "name", "note", "latin", "from"}:
            self.assertIn(key, LAYERS, key)

    def test_reel_starts_from_the_creators_take(self):
        reel = TEXTS["skills/reel/SKILL.md"]
        entry = reel.split("---", 2)[1]
        self.assertRegex(entry, r"(?i)(without a prompt|no prompt)")
        self.assertRegex(entry, r"(?i)(file|attachment)")
        self.assertNotRegex(reel, r"frames \S+ \d+")
        for marker in ("File only", "Quick", "Director", "--json --source FILE",
                       "source_verified", "delivery.pauses", "--quiet", "--goal remember"):
            self.assertIn(marker, reel)
        for page in ("questions.md", "questions.zh-TW.md"):
            guide = TEXTS[f"skills/reel/references/{page}"]
            for marker in ("Quick", "delivery.pauses", "--quiet", "--goal remember"):
                self.assertIn(marker, guide, page)
            self.assertNotRegex(guide, r"frames \S+ \d+")

    def test_assisted_export_rechecks_the_approved_edit(self):
        for skill in ("reel", "rough-cut", "captions", "check"):
            text = TEXTS[f"skills/{skill}/SKILL.md"]
            with self.subTest(skill=skill):
                checked = re.search(r"lereels check [^\n`]+--json --reviewed REVISION", text)
                rendered = re.search(r"lereels render [^\n`]+--strict --reviewed REVISION", text)
                self.assertIsNotNone(checked)
                self.assertIsNotNone(rendered)
                self.assertLess(checked.start(), rendered.start())

    def test_the_questions_match_the_engine(self):
        for language, page in ((ENGLISH, "questions.md"), (CHINESE, "questions.zh-TW.md")):
            text = TEXTS[f"skills/reel/references/{page}"]
            for name in [*language.feels.values(), *language.energies.values()]:
                self.assertIn(f"**{name.capitalize()}**", text)
            for direction in DIRECTIONS:
                self.assertIn(language.looks[direction][0].lower(), text.lower())
            for word in [*FEELS, *board.ENERGY]:
                self.assertRegex(text, rf"[` ]{word}`", f"{page}: {word}")

    def test_the_caption_rules_are_written_down(self):
        for name in ("skills/captions/SKILL.md", "AGENTS.md", "skills/reel/references/script.md", "skills/check/SKILL.md"):
            with self.subTest(file=name):
                self.assertIn(f"{ENGLISH_TARGET} English words per cue, with a maximum of {MOST}", TEXTS[name])
                self.assertIn(f"at most {MOST} Chinese characters per cue", TEXTS[name])
                self.assertRegex(TEXTS[name], r"(?i)(every|each) punctuation break")
        self.assertIn(f"At most {MOST} characters in a line", TEXTS["skills/captions/references/traditional-chinese.md"])

    def test_safe_area_guides_match_the_canvas(self):
        for name in ("skills/effects/references/layers.md", "skills/storyboard/references/board.md",
                     "docs/review.md", "README.md", "docs/zh-TW/README.md"):
            with self.subTest(file=name):
                guide = (ROOT / name).read_text("utf-8")
                self.assertIn(f"{paint.WIDTH} × {paint.HEIGHT}", guide)
                self.assertIn(f"x = {layout.LEFT}–{layout.RIGHT}", guide)
                self.assertIn(f"y = {layout.TOP}–{layout.BOTTOM}", guide)

    def test_caption_examples_match_manual_edits(self):
        for name in ("skills/captions/SKILL.md", "skills/captions/references/traditional-chinese.md"):
            table = TEXTS[name].split("| Speech or manual edit | Successive cues |", 1)[1].split("\n\n", 1)[0]
            rows = re.findall(r"^\| (.+?) \| (.+?) \|$", table, re.M)
            self.assertGreaterEqual(len(rows), 2, name)
            for speech, expected in rows:
                with self.subTest(file=name, speech=speech):
                    lines = parse(f"012 | 24.6 | {speech}")
                    self.assertEqual([line.text for line in lines], expected.split("<br>"))
                    self.assertTrue(all(line.id == "012" for line in lines))


class Examples(unittest.TestCase):
    def test_every_example_effect_can_be_drawn(self):
        found = [(name, one) for name, text in TEXTS.items() for one in examples(text)]
        self.assertGreaterEqual(len(found), 5)
        look = Look(draw_look(9, "bold"))
        for name, one in found:
            with self.subTest(file=name, effect=one["made"]):
                self.assertTrue(one["why"] and one["sounds"])
                world = World(look, 6.0, when=lambda phrase: 0.6 + (sum(map(ord, phrase)) % 30) / 10)
                shown = 0
                for spec in one["layers"]:
                    layer = Layer(spec, world)
                    for t in (0.2, 1.4, 2.8, 4.4, 5.6):
                        if layer.alive(t):
                            sheet = paint.Sheet(270, 480, 0.25)
                            env = {"t": t, "T": t, "p": 0.5, "i": 0.0, "n": 1.0, "a": 0.5, "W": 1080.0, "H": 1920.0, "face_x": 540.0, "face_y": 780.0, "face_h": 470.0, "seed": 3.0, "pi": np.pi, "length": 6.0}
                            layer.draw(sheet.canvas, t, env)
                            shown = max(shown, int((sheet.pixels[..., 3] > 60).sum()))
                self.assertGreater(shown, 500)
                for sound in one["sounds"]:
                    self.assertIn(sound[0], sounds.LEVEL)

    def test_the_shader_example_compiles(self):
        block = json.loads(re.search(r"```json\n(\{\"shader\".*?)```", LAYERS, re.S)[1])
        Layer(block, World(sample.scene().look, 3.0))

    def test_the_small_storyboard_is_valid(self):
        raw = json.loads(re.search(r"```json\n(\{\n  \"energy\".*?)```", BOARD, re.S)[1])
        for scene in raw["scenes"]:
            self.assertIn(scene["shot"], SHOTS)
            self.assertIn(scene["cut"], CUTS)
            for one in scene["effects"]:
                self.assertIn(one["use"], effects.EFFECTS)

    def test_icons_in_the_texts_exist(self):
        known = set(paint.icon_names())
        for name, text in TEXTS.items():
            for icon in re.findall(r"\"icon\": \"([\w-]+)\"", text):
                self.assertIn(icon, known, name)


if __name__ == "__main__":
    unittest.main()
