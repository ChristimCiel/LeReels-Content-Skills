# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""First-use checks on a machine that has already run the launcher."""

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from lereels_kit import cli, listen, media


class FirstUse(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, LEREELS_HOME=str(self.home), LEREELS_FFMPEG=""))
        self.enterContext(patch.object(listen, "download_models", side_effect=AssertionError("unexpected setup")))
        media.ffmpeg.cache_clear()
        self.addCleanup(media.ffmpeg.cache_clear)

    def command(self, status, *args):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            result = cli.main(list(args))
        self.assertEqual(result, status, output.getvalue())
        self.assertNotIn("READY", output.getvalue())
        return output.getvalue()

    def test_bad_override_reports_both_repairs_without_starting_setup(self):
        os.environ["LEREELS_FFMPEG"] = str(self.home / "missing")
        with patch.object(listen, "missing_models", side_effect=lambda code: [] if code == "en" else ["paraformer"]):
            output = self.command(1, "doctor", "--lang", "zh")
        self.assertNotIn("ok       FFmpeg", output)
        self.assertIn("LEREELS_FFMPEG", output)
        self.assertIn("engine/lereels setup --lang zh --ffmpeg", output)
        self.assertIn("78 MB", output)
        self.assertNotIn("--lang en", output)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_private_binary_failure_and_incompatible_encoder(self):
        (self.home / "own-ffmpeg").touch()
        with patch.object(media, "ffmpeg", side_effect=RuntimeError("cannot find binary")):
            output = self.command(1, "doctor", "--lang", "en")
            self.assertIn(str(self.home / "env"), output)
        with patch.object(media, "ffmpeg", return_value="ffmpeg"), patch.object(
            media, "run", return_value=SimpleNamespace(stdout=b" V..... libx264rgb ")
        ):
            output = self.command(1, "doctor", "--lang", "en")
            self.assertIn("cannot write H.264", output)
            self.assertNotIn("ok       FFmpeg", output)

    def test_missing_speech_library_is_detected_before_listening(self):
        with patch.dict(sys.modules, {"sherpa_onnx": None}), patch.object(media, "run") as run:
            output = self.command(1, "doctor", "--lang", "en")
            run.assert_not_called()
        self.assertIn("sherpa_onnx", output)
        self.assertIn("Ask before downloading", output)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_empty_environment_gets_recovery_instead_of_a_traceback(self):
        result = subprocess.run(
            [sys.executable, "-S", "-m", "lereels_kit.cli", "doctor", "--lang", "zh"],
            cwd=Path(cli.__file__).resolve().parents[1],
            env={**os.environ, "PYTHONPATH": ".", "PYTHONDONTWRITEBYTECODE": "1"},
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertIn(str(self.home / "env"), result.stdout)
        self.assertIn("engine/lereels doctor", result.stdout)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_multiple_photos_need_one_voice_over_and_one_photo(self):
        still = str(Path(cli.__file__).with_name("selftest.png"))
        with patch.object(media, "probe") as probe:
            output = self.command(2, "listen", still, still, "--out", str(self.home / "project"))
            probe.assert_not_called()
        self.assertIn("voice-over", output)
        self.assertIn("engine/lereels listen AUDIO --photo PICTURE", output)
        self.assertEqual(list(self.home.iterdir()), [])
