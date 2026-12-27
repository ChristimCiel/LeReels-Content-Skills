# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Use tiny local archives to simulate a failed or interrupted setup and its retry."""

import hashlib
import io
import os
import tarfile
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from lereels_kit import Problem, listen

FILES = {"model.int8.onnx": b"model", "tokens.txt": b"tokens"}


def archive(contents):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:bz2") as bundle:
        for filename, data in contents.items():
            member = tarfile.TarInfo(f"model/{filename}")
            member.size = len(data)
            bundle.addfile(member, io.BytesIO(data))
    return buffer.getvalue()


class ModelSetup(unittest.TestCase):
    def setUp(self):
        root = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(mock.patch.dict(os.environ, {"LEREELS_HOME": root}))
        self.data = archive(FILES)
        self.info = {
            "file": "mini", "sizes": tuple(map(len, FILES.values())),
            "sha256": hashlib.sha256(self.data).hexdigest(), "megabytes": 1,
        }
        self.enterContext(mock.patch.dict(listen.MODELS, {"mini": self.info}))
        self.enterContext(mock.patch.dict(listen.PAIRS, {"en": ("mini",)}))
        self.enterContext(mock.patch.object(listen.shutil, "which", return_value="curl"))
        self.fetch = self.enterContext(mock.patch.object(listen.subprocess, "run", side_effect=self._download))
        self.folder = listen.model_folder("mini")

    def _download(self, args, **kwargs):
        Path(args[args.index("--output") + 1]).write_bytes(self.data)
        return SimpleNamespace(returncode=0)

    def setup_models(self):
        listen.download_models("en", say=lambda _: None)

    def test_interruption_after_one_file_then_retry(self):
        original = listen.shutil.copyfileobj

        def partial(source, target, length):
            if Path(target.name).name == "tokens.txt":
                raise KeyboardInterrupt
            original(source, target, length)

        with mock.patch.object(listen.shutil, "copyfileobj", side_effect=partial):
            with self.assertRaises(KeyboardInterrupt):
                self.setup_models()
        self.assertEqual(list(self.folder.parent.iterdir()), [])
        self.assertEqual(listen.missing_models("en"), ["mini"])
        self.setup_models()
        self.assertEqual(listen.missing_models("en"), [])
        self.setup_models()
        self.assertEqual(self.fetch.call_count, 2)

    def test_truncated_legacy_installation_is_repaired_in_place(self):
        self.folder.mkdir(parents=True)
        for file in FILES:
            (self.folder / file).write_bytes(b"x")
        notes = self.folder / "notes"
        notes.write_bytes(b"keep")
        self.assertEqual(listen.missing_models("en"), ["mini"])
        self.setup_models()
        self.assertEqual(notes.read_bytes(), b"keep")
        for file, data in FILES.items():
            self.assertEqual((self.folder / file).read_bytes(), data)

    def test_incomplete_or_damaged_archive_never_publishes(self):
        self.data = archive({"model.int8.onnx": b"model"})
        with self.assertRaisesRegex(Problem, "damaged"):
            self.setup_models()
        self.info["sha256"] = hashlib.sha256(self.data).hexdigest()
        with self.assertRaisesRegex(Problem, "incomplete"):
            self.setup_models()
        self.assertEqual(list(self.folder.parent.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
