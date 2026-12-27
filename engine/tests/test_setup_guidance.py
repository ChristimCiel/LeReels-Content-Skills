# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""First-run instructions must work without network access or a system FFmpeg."""

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from lereels_kit import cli, listen, media


class SetupGuidance(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, LEREELS_HOME=str(self.home), LEREELS_FFMPEG=""))
        self.enterContext(patch("shutil.which", return_value=None))
        self.enterContext(patch("subprocess.run", side_effect=AssertionError("unexpected external command")))
        media.ffmpeg.cache_clear()
        self.addCleanup(media.ffmpeg.cache_clear)

    def command(self, status, *args):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            result = cli.main(list(args))
        self.assertEqual(result, status, output.getvalue())
        return output.getvalue()

    def test_missing_curl_explains_recovery_before_writing_or_downloading(self):
        for action, status, extra in (("doctor", 1, []), ("setup", 2, ["--ffmpeg"])):
            output = self.command(status, action, "--lang", "zh", *extra)
            self.assertIn("brew install curl", output)
            self.assertIn("apt install curl", output)
            self.assertNotIn("Downloading sherpa", output)
            self.assertEqual(list(self.home.iterdir()), [])

    def test_installed_models_do_not_require_curl(self):
        with patch.object(listen, "missing_models", side_effect=lambda code: [] if code == "zh" else ["parakeet"]):
            output = self.command(1, "doctor")
            self.assertIn("engine/lereels setup --lang zh --ffmpeg", output)
            self.assertNotIn("--lang en", output)
            self.assertNotIn("curl", output)
            self.command(0, "setup", "--lang", "zh", "--ffmpeg")
            self.assertTrue((self.home / "own-ffmpeg").is_file())
            with patch.object(media, "ffmpeg", return_value="ffmpeg"), patch.object(media, "run", return_value=SimpleNamespace(stdout=b"libx264")):
                self.assertIn("READY for Mandarin", self.command(0, "doctor", "--lang", "zh"))

    def test_missing_ffmpeg_or_encoder_preserves_requested_language(self):
        for code, other in (("zh", "en"), ("en", "zh")):
            with self.subTest(language=code):
                command = f"engine/lereels setup --lang {code} --ffmpeg"
                output = self.command(1, "doctor", "--lang", code)
                self.assertIn(command, output)
                self.assertNotIn(f"--lang {other}", output)
                with patch.object(media, "ffmpeg", return_value="ffmpeg"), patch.object(media, "run", return_value=SimpleNamespace(stdout=b"")):
                    output = self.command(1, "doctor", "--lang", code)
                    self.assertIn("libx264", output)
                    self.assertIn(command, output)
                    self.assertNotIn(f"--lang {other}", output)

    def test_unspecified_language_offers_both_commands(self):
        output = self.command(1, "doctor")
        for code in ("en", "zh"):
            self.assertIn(f"engine/lereels setup --lang {code} --ffmpeg", output)
        self.assertNotIn("setup --ffmpeg", output)

    def test_listen_uses_the_recording_language_for_missing_ffmpeg(self):
        take = self.home / "take.wav"
        take.write_bytes(b"placeholder")
        output = self.command(2, "listen", str(take), "--lang", "zh")
        self.assertIn("engine/lereels setup --lang zh --ffmpeg", output)
        self.assertNotIn("--lang en", output)


if __name__ == "__main__":
    unittest.main()
