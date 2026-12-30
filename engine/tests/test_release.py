# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""What has to be true of the repository before a version is published."""

import json
import re
import runpy
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

from lereels_kit import __version__

ROOT = Path(__file__).resolve().parents[2]


class Release(unittest.TestCase):
    def test_empty_invocation_needs_no_setup_or_local_media(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp) / "unused"
            start = ROOT / "engine/lereels"
            run = subprocess.run([start], cwd=temp, env={"HOME": temp, "LEREELS_HOME": str(home)},
                                 capture_output=True, text=True, check=True)
            self.assertIn("brief blank", run.stdout)
            self.assertIn("提示詞", run.stdout)
            self.assertFalse(home.exists())
            self.assertEqual(list(Path(temp).iterdir()), [])

    def test_only_the_reviewed_font_matches_the_recorded_update(self):
        guard = runpy.run_path(str(ROOT / ".github/check_paths.py"))
        font = (ROOT / guard["PIXEL"]).read_bytes()
        self.assertFalse(guard["allowed"](guard["PIXEL"]))
        self.assertFalse(guard["allowed"]("engine/assets/fonts/other.ttf"))
        check = guard["matches_font"]

        def verify(data, mode=b"100644", digest=guard["NEW_PIXEL_SHA256"]):
            def read(op, *args):
                if op == "ls-tree":
                    return mode + b" blob "
                return str(len(data)).encode() if args[0] == "-s" else data

            with patch.dict(check.__globals__, git=read):
                return check("test", 1461524, digest)

        self.assertTrue(verify(font))
        self.assertFalse(verify(font, mode=b"100755"))
        self.assertFalse(verify(font, digest=guard["OLD_PIXEL_SHA256"]))
        self.assertFalse(verify(font[:-1]))
        self.assertFalse(verify(bytes([font[0] ^ 1]) + font[1:]))

    def test_no_bundled_video_or_tutorial_project(self):
        for area in ("docs", "examples", "skills", "engine/assets"):
            for path in (ROOT / area).rglob("*"):
                self.assertNotIn(path.suffix.lower(), {".mp4", ".mov", ".webm", ".gif"}, path)
        for guide in [ROOT / "AGENTS.md", ROOT / "CLAUDE.md", *ROOT.glob("skills/**/*.md"), ROOT / "README.md", *ROOT.glob("docs/*/README.md")]:
            self.assertNotRegex(guide.read_text("utf-8"), r"examples/coffee|coffee\.reel|render-the-sample", guide)

    def test_plugin_guides_work_without_source_pages_or_bundled_media(self):
        helper = runpy.run_path(str(ROOT / "engine/plugin_copy.py"))
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp).resolve() / "copy"
            helper["stage"](ROOT, target)
            for guide in target.rglob("*.md"):
                text = guide.read_text("utf-8")
                for href in re.findall(r'(?:\]\(|(?:href|src)=")([^\s)"]+)', text):
                    if href.startswith(("http://", "https://", "mailto:", "#")):
                        continue
                    linked = (guide.parent / re.split(r"[?#]", href)[0]).resolve()
                    with self.subTest(page=guide.name, link=href):
                        self.assertTrue(linked.is_relative_to(target) and linked.is_file())
            for path, marker in (("docs/publishing.md", "Plugin copy"), ("docs/zh-TW/publishing.md", "外掛副本")):
                guide = (target / path).read_text("utf-8")
                self.assertIn(marker, guide.split("engine/lereels publish ../my.reel/proof.mp4")[0])
            self.assertFalse((target / "examples").exists())

    def test_plugin_copy_uses_an_explicit_file_list_and_ignores_local_work(self):
        helper = runpy.run_path(str(ROOT / "engine/plugin_copy.py"))
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "clean"
            helper["stage"](ROOT, target)
            actual = sorted(p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file())
            self.assertEqual(actual, sorted(helper["FILES"]))
            self.assertFalse(any(f.endswith((".mp4", ".wav", ".srt", ".log")) for f in actual))
            for name in ("skills", "engine/lereels_kit", "engine/assets", ".claude-plugin"):
                for src in (ROOT / name).rglob("*"):
                    if src.is_file() and src.suffix in (".py", ".md", ".json", ".ttf", ".onnx"):
                        self.assertTrue((target / src.relative_to(ROOT)).is_file(), src.name)
            self.assertEqual((target / "engine/lereels").stat().st_mode & 0o777, 0o700)
            with self.assertRaises(FileExistsError):
                helper["stage"](ROOT, target)
            (target / ".env").write_text("private")
            (target / "skills/private.txt").write_text("private")
            copy = target.parent / "second"
            helper["stage"](target, copy)
            self.assertFalse((copy / ".env").exists() or (copy / "skills/private.txt").exists())
            (target / "AGENTS.md").unlink()
            (target / "AGENTS.md").symlink_to(target / ".env")
            with self.assertRaises(ValueError):
                helper["stage"](target, target.parent / "linked")
            self.assertFalse((target.parent / "linked").exists())

    def test_every_file_names_the_same_version(self):
        plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text("utf-8"))
        market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text("utf-8"))
        project = tomllib.loads((ROOT / "engine/pyproject.toml").read_text("utf-8"))
        lock = tomllib.loads((ROOT / "engine/uv.lock").read_text("utf-8"))
        local = [package["version"] for package in lock["package"] if package["name"] == project["project"]["name"]]
        self.assertEqual(local, [__version__])
        found = {plugin["version"], market["metadata"]["version"], project["project"]["version"], __version__}
        self.assertEqual(found, {__version__})
        self.assertIn(f"## {__version__}", (ROOT / "CHANGELOG.md").read_text("utf-8"))
        recovery = (ROOT / "skills/reel/references/install.md").read_text("utf-8")
        self.assertIn(f"**{__version__}**", recovery)
        self.assertIn(f'repo={plugin["repository"]}.git', recovery)
        self.assertIn(f"ref=v{__version__}-preview.1", recovery)
        self.assertIn('git ls-remote --exit-code --refs "$repo" "refs/tags/$ref"', recovery)
        self.assertIn('ref=main', recovery)
        self.assertIn('git clone --depth 1 --branch "$ref" --single-branch "$repo" "$kit"', recovery)

    def test_the_apps_can_install_it(self):
        self.assertFalse((ROOT / "bin").exists(), "the Claude app refuses a plugin with a top-level bin folder")
        repo = json.loads((ROOT / ".claude-plugin/plugin.json").read_text("utf-8"))["repository"]
        remote = f"{repo}/blob/main/"
        recovery = "skills/reel/references/install.md"
        for skill in (ROOT / "skills").iterdir():
            text = (skill / "SKILL.md").read_text("utf-8")
            self.assertRegex(text, rf"(?m)\A---\nname: {re.escape(skill.name)}\n")
            # A user may install one skill without its siblings. Check both recovery paths.
            self.assertIn(remote + recovery, "\n".join(text.splitlines()[:12]), skill.name)
            local = re.search(r"\[installation recovery\]\(([^)]+)\)", text)
            self.assertIsNotNone(local, skill.name)
            self.assertEqual((skill / local[1]).resolve(), ROOT / recovery)
            for path in re.findall(r"((?:[\w.-]+/)*references/[\w.-]+\.md)", text.replace(remote, "../../")):
                reference = (skill / path).resolve()
                self.assertTrue(reference.is_relative_to(ROOT / "skills") and reference.is_file(), f"{skill.name}: {path}")

    def test_it_starts_without_uv_and_without_writing_once_it_is_set_up(self):
        """Codex lets a command write into the working folder only."""
        start, env = ROOT / "engine/lereels", {"PATH": "/usr/bin:/bin", "HOME": "/dev/null"}
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            (home / "env/bin").mkdir(parents=True)
            (home / "env/bin/python").symlink_to(sys.executable)
            for part in ("pyvenv.cfg", "lib"):
                (home / "env" / part).symlink_to(Path(sys.prefix) / part)
            files = b"".join((ROOT / "engine" / name).read_bytes() for name in ("uv.lock", "requirements.txt"))
            mark = subprocess.run(["cksum"], input=files, capture_output=True).stdout.split()[0].decode()
            (home / "env" / f"ready-{mark}").touch()
            before = sorted(home.rglob("*"))
            done = subprocess.run([start, "effects", "count"], env={**env, "LEREELS_HOME": str(home)}, capture_output=True, text=True)
            self.assertEqual((done.returncode, done.stderr), (0, ""))
            self.assertIn('"use": "count"', done.stdout)
            self.assertEqual(sorted(home.rglob("*")), before)
        done = subprocess.run([start, "doctor"], env={**env, "LEREELS_HOME": "/dev/null/home"}, capture_output=True, text=True)
        self.assertEqual(done.returncode, 2)
        self.assertRegex(done.stdout, r"STOP: LeReels has to set itself up in /dev/null/home once")

    def test_no_file_is_too_big_for_the_plugin_directory(self):
        for path in ROOT.rglob("*"):
            if path.is_file() and not any(part == ".git" or part.endswith(".reel") for part in path.relative_to(ROOT).parts):
                self.assertLess(path.stat().st_size, 5 * 1024 * 1024, path)


if __name__ == "__main__":
    unittest.main()
