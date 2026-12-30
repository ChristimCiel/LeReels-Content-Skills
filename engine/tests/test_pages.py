# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""The pages people read first: every link and picture is there, and every translation says the same as the front page."""

import json
import re
import unittest
from pathlib import Path
from urllib.parse import unquote

from lereels_kit import __version__, effects, listen, sounds
from lereels_kit.looks import DIRECTIONS

ROOT = Path(__file__).resolve().parents[2]
TRANSLATIONS = sorted(p.relative_to(ROOT).as_posix() for p in ROOT.glob("docs/*/README.md"))
PAGES = ["README.md", *TRANSLATIONS, "AGENTS.md", "CHANGELOG.md", "CONTRIBUTING.md", "LICENSE.md", "THIRD_PARTY.md", "TRADEMARKS.md"]
TEXTS = {p: (ROOT / p).read_text("utf-8") for p in PAGES}
FENCE = re.compile(r"^```(\w*)\n(.*?)^```", re.S | re.M)
PICTURE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)|<img src=\"([^\"]+)\"[^>]*?alt=\"([^\"]*)\"")


def prose(text):
    return FENCE.sub("", text)


def links(text):
    found = re.findall(r"\]\(([^)\s]+)\)|(?:href|src)=\"([^\"]+)\"|^\[[\w-]+\]: (\S+)", prose(text), re.M)
    return [next(filter(None, one)) for one in found]


def anchors(text):
    """The names GitHub gives to the headings of a page."""
    out = []
    for heading in re.findall(r"^#{1,6} (.+)$", prose(text), re.M):
        plain = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading).replace("`", "").strip().lower()
        name = re.sub(r"[^\w\- ]", "", plain).replace(" ", "-")
        out.append(name if name not in out else f"{name}-{sum(o == name or o.startswith(name + '-') for o in out)}")
    return out


def shape(text):
    return re.findall(r"^#{1,6}(?= )|^<h1|^<details>|^\|(?=[- |]+\|$)|^- |^\d\. ", prose(text), re.M)


class Pages(unittest.TestCase):
    def test_every_link_and_picture_leads_somewhere(self):
        for page, text in TEXTS.items():
            for link in links(text):
                if re.match(r"https?://|mailto:", link):
                    continue
                path, _, anchor = link.partition("#")
                target = (ROOT / page).parent / unquote(path.partition("?")[0]) if path else ROOT / page
                with self.subTest(page=page, link=link):
                    self.assertTrue(target.exists())
                    if anchor:
                        self.assertIn(unquote(anchor), anchors(target.read_text("utf-8")))

    def test_every_picture_is_described(self):
        for page, text in TEXTS.items():
            pictures = PICTURE.findall(text)
            self.assertEqual(len(pictures), len(re.findall(r"!\[|<img ", text)), page)
            for a, b, c, d in pictures:
                if "icon.png" not in b + c:  # the name stands right below it
                    self.assertTrue(a or d, f"{page}: {b or c}")

    def test_every_translation_has_the_same_parts(self):
        """The same sections, commands and links."""
        self.assertIn("docs/zh-TW/README.md", TRANSLATIONS)

        def same(page):  # links with a prepared text and the names of sections differ from language to language
            home, found = (ROOT / page).parent, []
            for link in links(TEXTS[page]):
                if link.startswith("#"):
                    continue
                link = re.sub(r"\?(?!raw).*|#.*", "", link)
                if not link.startswith("http"):
                    path, mark, query = link.partition("?")
                    link = (home / path).resolve().relative_to(ROOT).as_posix() + mark + query
                    link = "the other languages" if link in ("README.md", *TRANSLATIONS) else re.sub(r"\.[a-z]{2}(-[A-Z]{2})?(?=\.md$)", "", link)
                    link = re.sub(r"^docs/[\w-]+/images/", "docs/images/", link)
                found.append(link)
            return sorted(found)

        for page in TRANSLATIONS:
            with self.subTest(page=page):
                self.assertEqual(shape(TEXTS["README.md"]), shape(TEXTS[page]))
                one, two = ([b for b in FENCE.findall(TEXTS[p]) if "my-take" not in b[1]] for p in ("README.md", page))
                self.assertEqual(one, two)
                self.assertEqual(same("README.md"), same(page))

    def test_everything_but_the_translations_is_in_english(self):
        """Other scripts only where they have a job: words people may say to start a skill, and the rules for Chinese captions."""
        needed = {"skills/captions/references/traditional-chinese.md", "skills/reel/references/questions.zh-TW.md"}
        files = [p for end in ("md", "json", "txt", "svg") for p in ROOT.rglob(f"*.{end}")]
        for path in files:
            name = path.relative_to(ROOT).as_posix()
            if name in needed or name.startswith(("docs/zh-TW/", "engine/assets/", ".git/")) or ".reel/" in name:
                continue
            text = re.sub(r"「[^」]*」|繁體中文", "", path.read_text("utf-8"))
            with self.subTest(file=name):
                self.assertEqual(re.findall(r"[\u2e80-\u9fff]+", text), [])

    def test_native_install_commands_and_short_start(self):
        plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text("utf-8"))
        marketplace = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text("utf-8"))
        repo = plugin["repository"].removeprefix("https://github.com/")
        name, source = plugin["name"], marketplace["name"]
        for page in ("README.md", *TRANSLATIONS):
            with self.subTest(page=page):
                text = TEXTS[page]
                blocks = FENCE.findall(text)
                self.assertEqual(blocks[:2], [
                    ("sh", f"claude plugin install {name} --marketplace {repo}\n"),
                    ("sh", f"codex plugin marketplace add {repo} && codex plugin add {name}@{source}\n"),
                ])
                kind, prompt = blocks[2]
                self.assertEqual(kind, "text")
                self.assertEqual(prompt.strip(), "LeReels")
                self.assertEqual(plugin["description"], marketplace["plugins"][0]["description"])
                self.assertIn(prompt.strip(), plugin["description"])
                self.assertIn("my-take.mp4", text[:text.index(prompt)])
                self.assertIn("engine/lereels proofread ../my.reel --name proof --json --source ../my-take.wav", text)
                self.assertIn("source_verified", text)
                archive = f'{plugin["repository"]}/archive/refs/heads/main.zip'
                self.assertIn(archive, links(text))
                self.assertLess(text.index(prompt), text.index(archive))
                self.assertLess(text.index(archive), text.index("engine/lereels setup"))

    def test_manual_setup_and_reel_use_explicit_languages(self):
        skill = (ROOT / "skills/reel/SKILL.md").read_text("utf-8")
        for code, models in listen.PAIRS.items():
            setup, check = f"lereels setup --lang {code}", f"lereels doctor --lang {code}"
            self.assertIn(f"`{setup}`", skill)
            self.assertIn(f"`{check}`", skill)
            for page in ("README.md", *TRANSLATIONS):
                with self.subTest(page=page, language=code):
                    self.assertIn(f"{listen.megabytes(models)} MB | `engine/{setup}` | `engine/{check}`", TEXTS[page])

    def test_the_front_page_is_up_to_date(self):
        for page in ("README.md", "docs/zh-TW/README.md"):
            text = TEXTS[page]
            self.assertEqual(set(re.findall(r"\b\d+\.\d+\.\d+\b", re.search(r"badge/version-\S+.*", text)[0])), {__version__}, page)
            self.assertRegex(text, rf"\*\*(Version:\*\* |版本\*\*：){re.escape(__version__)}\D", page)
            self.assertIn(f"**{__version__}**", text.split("plugin.json", 1)[1].split("```sh", 1)[0], page)
            for count, words in ((len(effects.EFFECTS), r" (effects|種特效)"), (len(sounds.LEVEL), r" (sounds|種音效)"), (len(DIRECTIONS), r" (art directions|個風格方向)")):
                self.assertRegex(text, rf"\b{count}{words}", page)


if __name__ == "__main__":
    unittest.main()
