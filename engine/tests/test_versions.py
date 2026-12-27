# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Version isolation, repeatable variants and publication of complete file sets."""

import errno
import json
import os
import shutil
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

import numpy as np
import test_project

from lereels_kit import Problem
from lereels_kit.project import Project, open_stage
from lereels_kit.render import Job


class Versions(unittest.TestCase):
    # Reuse the synthetic recording and isolated home from the original project tests.
    setUp = test_project.Several.setUp
    lereels = test_project.Several.lereels

    def files(self) -> dict:
        return {p.name: p.read_bytes() for p in self.folder.iterdir() if p.is_file()}

    def plan(self, name, *options) -> int:
        return self.lereels("plan", "--captions", "--name", name, "--script", str(self.folder / "script.txt"), *options)[0]

    def test_conflicting_names_in_both_orders_even_with_force(self):
        for suffix in ("look", "draft", "captions"):
            for reverse in (False, True):
                with self.subTest(suffix=suffix, reverse=reverse):
                    base = f"clip{suffix}{int(reverse)}"
                    first, second = base, f"{base}-{suffix}"
                    if reverse:
                        first, second = second, first
                    self.assertEqual(self.plan(first), 0)
                    before = self.files()
                    self.assertEqual(self.plan(second), 2)
                    self.assertEqual(self.plan(second, "--force", "--look", "retro"), 2)
                    self.assertEqual(self.files(), before)
                    self.assertEqual(self.plan(first, "--force"), 0)

    def test_aliases_and_reserved_names_are_refused(self):
        for name in ("script", "BOARD", "Look", "Reel", "Draft", "CAPTIONS", "NUL", "con", "com1", "LPT2", "../b", ".", "a/b", "z" * 250):
            with self.subTest(name=name), self.assertRaises(Problem):
                Project(self.folder, name)
        for owner, alias in (("Mix", "mix"), ("Stra\u00dfe", "STRASSE"), ("Kid", "\uff2bid"), ("Caf\u00e9", "Cafe\u0301")):
            with self.subTest(owner=owner):
                self.assertEqual(self.plan(owner), 0)
                before = self.files()
                self.assertEqual(self.plan(alias, "--force"), 2)
                self.assertEqual(self.files(), before)

    def test_orphans_and_unidentified_files_are_left_alone(self):
        for path, names in (
            ("test-draft.mp4", ["test", "test-draft"]),
            ("b-captions.srt", ["b", "b-captions"]),
            ("x-look.json", ["x", "x-look"]),
            ("my.json", ["my"]),
            ("custom.mp4", ["custom"]),
        ):
            with self.subTest(path=path):
                (self.folder / path).write_bytes(b"untouched")
                before = self.files()
                for name in names:
                    self.assertEqual(self.plan(name, "--look", "retro", "--force"), 2)
                    self.assertEqual(self.files(), before)

    def test_forced_plan_requires_a_valid_script_and_look_before_writing(self):
        self.assertEqual(self.lereels("plan", "--captions")[0], 0)
        before = self.files()
        with mock.patch("lereels_kit.project.remember") as remember:
            self.assertEqual(self.lereels("plan", "--force", "--script", str(self.folder / "missing.txt"), "--look", "retro")[0], 2)
            self.assertEqual(self.lereels("plan", "--force", "--look", str(self.folder / "board.json"))[0], 2)
            remember.assert_not_called()
        self.assertEqual(self.files(), before)
        self.assertEqual(self.lereels("plan", "--name", "missing")[0], 2)
        self.assertEqual(self.files(), before)

    def test_linked_files_cannot_be_replaced(self):
        self.assertEqual(self.plan("a"), 0)
        a = Project.open(self.folder, "a")
        original = a.look.read_bytes()
        for link in (Path.hardlink_to, Path.symlink_to):
            with self.subTest(link=link):
                target = self.folder / "b-look.json"
                link(target, a.look)
                self.assertEqual(self.plan("b", "--force"), 2)
                self.assertEqual(a.look.read_bytes(), original)
                target.unlink()
        (self.folder / "b.json").symlink_to(self.folder / "missing")
        self.assertEqual(self.plan("b", "--force"), 2)
        self.assertFalse((self.folder / "missing").exists())

    def test_interrupted_replacement_rolls_back_both_files(self):
        self.assertEqual(self.plan("edit", "--look", "clean"), 0)
        before, replace = self.files(), os.replace

        def interrupt(source, path):
            if path.name == "edit.json":
                raise KeyboardInterrupt
            return replace(source, path)

        with mock.patch("lereels_kit.versions.os.replace", side_effect=interrupt), self.assertRaises(KeyboardInterrupt):
            self.plan("edit", "--look", "retro", "--force")
        self.assertEqual(self.files(), before)
        self.assertFalse(list(self.folder.glob(".lereels-*")))

    def test_removable_drive_without_hard_links(self):
        error = OSError(errno.ENOTSUP, "hard links unavailable")
        with mock.patch("lereels_kit.versions.os.link", side_effect=error):
            self.assertEqual(self.plan("usb", "--look", "clean"), 0)
            self.assertEqual(self.plan("usb", "--look", "retro", "--force"), 0)
            self.assertEqual(json.loads((self.folder / "usb-look.json").read_bytes())["direction"], "retro")
            before = self.files()
            with mock.patch("lereels_kit.versions.os.replace", side_effect=OSError("cannot write")):
                self.assertEqual(self.plan("usb", "--force"), 2)
            self.assertEqual(self.files(), before)

    def test_racing_plans_cannot_publish_a_mixed_pair(self):
        for names in (("cut", "cut-look"), ("x", "x"), ("Fit", "fit")):
            barrier = threading.Barrier(2, timeout=5)

            def write(i, names=names, barrier=barrier):
                project = Project.open(self.folder, names[i])
                barrier.wait()
                try:
                    project.save_plan(json.dumps({"scenes": [], "id": i}), {"direction": "retro", "id": i}, force=True)
                    return project
                except Problem:
                    return None

            with ThreadPoolExecutor(2) as pool:
                winners = list(filter(None, pool.map(write, (0, 1))))
            self.assertEqual(len(winners), 1)
            winner = winners[0]
            self.assertEqual(json.loads(winner.board.read_bytes())["id"], json.loads(winner.look.read_bytes())["id"])

    def test_variant_copies_only_edit_files_and_reproduces_the_frame(self):
        self.assertEqual(self.lereels("plan", "--energy", "calm")[0], 0)
        source = Project.open(self.folder)
        source.file("draft.mp4").write_bytes(b"old")
        source.offers.write_bytes(b"[]")
        self.assertEqual(self.lereels("variant", "--name", "b")[0], 0)
        self.assertEqual(self.lereels("variant", "--from", "b", "--name", "c")[0], 0)
        for name in ("b", "c"):
            new = Project.open(self.folder, name)
            for original, copy in ((source.script, new.script), (source.board, new.board), (source.look, new.look)):
                self.assertEqual(original.read_bytes(), copy.read_bytes())
                self.assertFalse(original.samefile(copy))
            self.assertFalse(new.file("draft.mp4").exists() or new.offers.exists())

        def frame(name):
            return open_stage(Job(str(self.folder), None, None, None, None, 0.3, name)).stage.draw(0)

        np.testing.assert_array_equal(frame(None), frame("b"))
        before = self.files()
        self.assertEqual(self.lereels("variant", "--name", "b")[0], 2)
        self.assertEqual(self.lereels("variant", "--from", "b", "--name", "b-look")[0], 2)
        self.assertEqual(self.files(), before)

    def test_variant_never_leaves_a_partial_copy(self):
        source = Project.open(self.folder)
        with self.assertRaises(Problem):
            source.variant("b")
        self.assertFalse((self.folder / "b.txt").exists())
        self.assertEqual(self.lereels("plan", "--captions")[0], 0)
        before, link = self.files(), os.link

        def fail(source, target):
            if target.name == "b.json":
                raise OSError("disk full")
            return link(source, target)

        with mock.patch("lereels_kit.versions.os.link", side_effect=fail):
            self.assertEqual(self.lereels("variant", "--name", "b")[0], 2)
        self.assertEqual(self.files(), before)
        (self.folder / "b-cover.jpg").write_bytes(b"older")
        self.assertEqual(self.lereels("variant", "--name", "b")[0], 2)
        self.assertFalse((self.folder / "b.txt").exists())

    def test_custom_destinations_and_sidecars_cannot_override_other_files(self):
        self.assertEqual(self.plan("a"), 0)
        first = Project.open(self.folder)
        arbitrary = self.folder / "mine.jpg"
        arbitrary.write_bytes(b"untouched")
        other = self.folder / "outside"
        other.symlink_to(first.work, target_is_directory=True)
        for path in (first.script, first.look, other / "scratch.mp4", first.take_file, arbitrary, self.folder / "a.mp4", self.folder / "A-preview.jpg"):
            with self.subTest(path=path), self.assertRaises(Problem):
                first.output(path)
        with self.assertRaises(Problem):
            first.output(first.file("reel.mp4"), expected=first.file("draft.mp4"))
        with self.assertRaises(Problem):
            first.output(self.folder / "custom.mp4", arbitrary)
        named = Project.open(self.folder, "a")
        with self.assertRaises(Problem):
            named.output(self.folder / "a-captions.mp4", named.file("captions.srt"), expected=self.folder / "a.mp4")
        self.assertEqual(arbitrary.read_bytes(), b"untouched")
        custom = self.folder / "different.mp4"
        self.assertEqual(first.output(custom, custom.with_suffix(".srt")), custom)

    def test_generated_names_do_not_replace_source_assets_of_any_board(self):
        project = Project.open(self.folder)
        references = {
            "scenes": [{"effects": [{"use": "photo", "file": "preview.jpg"}, {"layers": [{"image": "./frames.jpg"}]}]}],
            "music": "reel.mp4",
        }
        (self.folder / "other.json").write_text(json.dumps(references), "utf-8")
        for name in ("preview.jpg", "frames.jpg", "reel.mp4"):
            source = self.folder / name
            source.write_bytes(b"input")
            with self.subTest(name=name), self.assertRaisesRegex(Problem, "source media"):
                project.output(source)
        project.active_board = {"scenes": [{"image": "reel-cover.jpg"}]}
        with self.assertRaisesRegex(Problem, "source media"):
            project.output(self.folder / "reel-cover.jpg")

    def test_render_rollback_and_stale_inputs_and_destinations(self):
        self.assertEqual(self.lereels("plan", "--captions")[0], 0)
        project = Project.open(self.folder)
        out = self.folder / "reel.mp4"
        sub = out.with_suffix(".srt")
        out.write_bytes(b"old video")
        sub.write_bytes(b"old captions")
        before = self.files()
        with self.assertRaises(Problem), project.render_target(out, sub) as staged:
            staged.write_bytes(b"new")
        with self.assertRaises(Problem), project.render_target(out, sub) as staged:
            staged.write_bytes(b"new")
            staged.with_suffix(".srt").write_bytes(b"new captions")
            raise Problem("verification failed")
        self.assertEqual(self.files(), before)
        with self.assertRaises(Problem), project.render_target(out) as staged:
            staged.write_bytes(b"new")
            out.write_bytes(b"other writer")
        self.assertEqual(out.read_bytes(), b"other writer")
        with self.assertRaises(Problem), project.render_target(out) as staged:
            staged.write_bytes(b"new")
            project.board.write_bytes(project.board.read_bytes() + b"\n")
        self.assertEqual(out.read_bytes(), b"other writer")
        with Project.open(self.folder).render_target(out, sub) as staged:
            staged.write_bytes(b"new")
            staged.with_suffix(".srt").write_bytes(b"new captions")
        self.assertEqual((out.read_bytes(), sub.read_bytes()), (b"new", b"new captions"))
        self.assertFalse(list(self.folder.glob(".lereels-*")))

    def test_standalone_subtitles_can_precede_a_plan(self):
        project = Project.open(self.folder, "short")
        project.script.write_bytes((self.folder / "script.txt").read_bytes())
        self.assertEqual(self.lereels("srt", "--name", "short")[0], 0)
        self.assertEqual(self.lereels("plan", "--captions", "--name", "short")[0], 0)
        self.assertEqual(self.plan("short-captions", "--force"), 2)

    def test_relocated_backup_keeps_mixed_versions_independent(self):
        self.assertEqual(self.lereels("plan", "--energy", "calm")[0], 0)
        source = Project.open(self.folder)
        branch = source.variant("alternate-look")
        self.assertEqual(self.lereels("plan", "--name", branch.name, "--captions", "--force")[0], 0)
        branch.variant("second")
        backup = shutil.copytree(self.folder, self.folder.parent / "backup")
        restored = self.folder.parent / "relocated" / "restored.reel"
        shutil.copytree(backup, restored)
        with mock.patch.dict(os.environ, {"LEREELS_HOME": str(restored.parent / "new-home")}):
            for name in (None, "alternate-look", "second"):
                old = open_stage(Job(str(self.folder), None, None, None, None, 0.3, name))
                new = open_stage(Job(str(restored), None, None, None, None, 0.3, name))
                self.assertEqual(old.board.raw, new.board.raw)
                self.assertEqual(old.look.raw, new.look.raw)
                np.testing.assert_array_equal(old.stage.draw(0), new.stage.draw(0))
            fresh = Project.open(restored, "second").variant("third")
            fresh.script.write_bytes(b"edited")
            self.assertEqual(Project.open(restored, "second").script.read_bytes(), source.script.read_bytes())
            self.assertFalse((backup / "third.txt").exists())


if __name__ == "__main__":
    unittest.main()
