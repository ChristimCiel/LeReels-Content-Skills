# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""What has to be true of the repository before a version is published."""

import json
import re
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

from lereels_kit import __version__

ROOT = Path(__file__).resolve().parents[2]


class Release(unittest.TestCase):
    def test_every_file_names_the_same_version(self):
        plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text("utf-8"))
        market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text("utf-8"))
        project = tomllib.loads((ROOT / "engine/pyproject.toml").read_text("utf-8"))
        found = {plugin["version"], market["metadata"]["version"], project["project"]["version"], __version__}
        self.assertEqual(found, {__version__})
        self.assertIn(f"## {__version__}", (ROOT / "CHANGELOG.md").read_text("utf-8"))

    def test_the_apps_can_install_it(self):
        self.assertFalse((ROOT / "bin").exists(), "the Claude app refuses a plugin with a top-level bin folder")
        for skill in (ROOT / "skills").iterdir():
            text = (skill / "SKILL.md").read_text("utf-8")
            self.assertRegex(text, rf"(?m)\A---\nname: {re.escape(skill.name)}\n")
            for path in re.findall(r"references/[\w-]+\.md", text):
                self.assertTrue((skill / path).exists() or (ROOT / "skills/reel" / path).exists(), f"{skill.name}: {path}")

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
