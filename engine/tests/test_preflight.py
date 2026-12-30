# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Recording and language decisions without speech models or personal media."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import numpy as np

from lereels_kit import Problem, cli, listen, media, preflight, project

RATE = 16_000
EN = "If you need extra time we can wait for you"
ZH = "我們今天一起去公園散步"


def signal():
    sound = np.zeros(3 * RATE, np.float32)
    sound[RATE : 2 * RATE] = 0.1
    return sound


def heard(text, lang="en", event="Speech"):
    return SimpleNamespace(text=text, lang=f"<|{lang}|>", event=f"<|{event}|>")


class Language(unittest.TestCase):
    def setUp(self):
        self.enterContext(mock.patch.object(listen, "missing_models", return_value=[]))
        self.model = self.enterContext(mock.patch.object(listen, "_recognizer"))
        self.decode = self.enterContext(mock.patch.object(listen, "_decode"))

    def detect(self, *answers):
        self.decode.side_effect = answers
        return listen.language_of(signal(), RATE)

    def test_silence_and_faint_noise_never_start_a_model(self):
        for sound in (np.zeros(RATE), np.zeros(0), signal() * 0.0001, np.full(RATE, 0.1)):
            with self.assertRaisesRegex(Problem, "NO SPEECH"):
                listen.language_of(sound, RATE)
        with self.assertRaisesRegex(Problem, "NO SPEECH"):
            listen.transcribe(np.zeros(RATE), RATE, "en")
        self.model.assert_not_called()

    def test_typed_noise_or_music_is_not_a_transcript(self):
        for answer in (heard(""), heard(EN, "nospeech"), heard(EN, event="BGM"), heard(EN, event="Applause")):
            with self.assertRaisesRegex(Problem, "NO SPEECH"):
                self.detect(answer)

    def test_only_confirmed_languages_continue(self):
        for lang, words in (("en", EN), ("zh", ZH)):
            self.assertEqual(self.detect(heard(words, lang), heard(words, lang)), lang)

    def test_strong_evidence_of_an_unsupported_language(self):
        cases = [
            ("ja", "Japanese"), ("ko", "Korean"), ("yue", "Cantonese"), ("fr", "French"),
            ("es", "es"),
        ]
        for code, name in cases:
            with self.assertRaisesRegex(Problem, f"UNSUPPORTED LANGUAGE.*{name}"):
                self.detect(heard("text", code))
        for words in ("おはようございます", "안녕하세요"):
            with self.assertRaisesRegex(Problem, "UNSUPPORTED LANGUAGE"):
                self.detect(heard(words))

    def test_a_latin_alphabet_or_an_english_tag_is_not_enough(self):
        for answer in (
            heard("Bonjour tout le monde je suis ici pour parler de la pluie"),
            heard("La vida es corta y quiero contar una historia"),
            heard("1 2 3 4 5 6"), heard("um um um um um um"),
            heard("Short clip"), heard(EN, "unknown"), heard(ZH, "en"), heard(EN, "zh"),
            SimpleNamespace(text=EN),
        ):
            with self.assertRaisesRegex(Problem, "LANGUAGE UNCERTAIN.*--lang en.*--lang zh"):
                self.detect(answer)

    def test_independent_recognizer_vetoes_guesses(self):
        with self.assertRaisesRegex(Problem, "LANGUAGE UNCERTAIN"):
            self.detect(heard(EN), heard("The rain in a second season"))

    def test_mixed_inputs_require_manual_selection(self):
        with mock.patch.object(listen, "_chunks", return_value=[(0, 1), (1, 2)]):
            with self.assertRaisesRegex(Problem, "LANGUAGE UNCERTAIN"):
                self.detect(heard(EN), heard(ZH, "zh"))


class Inputs(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.file = self.root / "source file.wav"
        self.file.write_bytes(b"recording")
        self.out = self.root / "result"
        self.probe = self.enterContext(mock.patch.object(media, "probe", return_value=media.Info(3, 0, 0, True, "sdr")))
        self.sound = self.enterContext(mock.patch.object(media, "read_sound", return_value=signal()))
        self.enterContext(mock.patch.object(listen, "need_models"))
        self.auto = self.enterContext(mock.patch.object(listen, "language_of", return_value="en"))
        self.transcribe = self.enterContext(mock.patch.object(listen, "transcribe"))
        self.transcribe.return_value = ([{"s": "hello", "t": "hello", "a": 0.1, "p": ""}], [])

    def run_cli(self, *options):
        with contextlib.redirect_stdout(io.StringIO()) as log:
            code = cli.main(["listen", str(self.file), *map(str, options), "--out", str(self.out)])
        return code, log.getvalue()

    def test_replacing_the_source_while_listening_leaves_no_project(self):
        result = self.transcribe.return_value

        def switch_take(*args):
            replacement = self.file.with_suffix(".other")
            replacement.write_bytes(b"different")
            replacement.replace(self.file)
            return result

        self.transcribe.side_effect = switch_take
        code, message = self.run_cli("--lang", "en")
        self.assertEqual(code, 2, message)
        self.assertIn("changed", message)
        self.assertFalse(self.out.exists())

    def test_one_primary_only(self):
        code, message = self.run_cli(self.file)
        self.assertEqual(code, 2, message)
        self.assertIn("one primary recording", message)
        with self.assertRaisesRegex(Problem, "one primary recording"):
            preflight.primary(self.root)
        self.file.write_bytes(b"")
        self.assertEqual(self.run_cli()[0], 2)
        self.probe.assert_not_called()

    def test_explicit_unsupported_language_stops_before_reading_media(self):
        code, message = self.run_cli("--lang", "fr")
        self.assertEqual(code, 2, message)
        self.assertIn("UNSUPPORTED LANGUAGE", message)
        self.assertIn("transcript for manual review", message)
        self.probe.assert_not_called()

    def test_no_sound_and_bad_photos_stop_before_recognition(self):
        with mock.patch.object(preflight.cv2, "haveImageReader", return_value=True):
            self.assertIn("voice-over", self.run_cli()[1])
        self.probe.assert_not_called()
        self.probe.return_value = media.Info(3, 640, 480, False, "sdr")
        self.assertIn("no audio track", self.run_cli()[1])
        self.probe.return_value = media.Info(3, 640, 480, True, "sdr")
        self.assertIn("omit", self.run_cli("--photo", self.file)[1])
        self.probe.return_value = media.Info(3, 0, 0, True, "sdr")
        self.assertIn("cannot be read", self.run_cli("--photo", self.file)[1])
        self.sound.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_occupied_and_linked_destinations_are_preserved(self):
        self.out.mkdir()
        keep = self.out / "notes.txt"
        keep.write_bytes(b"original")
        self.assertEqual(self.run_cli()[0], 2)
        self.assertEqual(keep.read_bytes(), b"original")
        linked = self.root / "linked"
        linked.symlink_to(self.out, target_is_directory=True)
        self.out = linked
        self.assertEqual(self.run_cli()[0], 2)
        self.probe.assert_not_called()

    def test_no_results_from_a_failed_or_interrupted_listening(self):
        self.auto.side_effect = Problem("LANGUAGE UNCERTAIN")
        self.assertEqual(self.run_cli()[0], 2)
        self.transcribe.assert_not_called()
        self.transcribe.side_effect = Problem("NO SPEECH")
        self.assertEqual(self.run_cli("--lang", "zh")[0], 2)
        self.assertEqual(list(self.root.iterdir()), [self.file])

    def test_late_collision_is_never_overwritten(self):
        with self.assertRaisesRegex(Problem, "--out"):
            with preflight.staging(self.out) as temp:
                temp.mkdir()
                self.out.mkdir()
                (self.out / "script.txt").write_bytes(b"existing")
        self.assertEqual((self.out / "script.txt").read_bytes(), b"existing")
        self.assertEqual(set(self.root.iterdir()), {self.file, self.out})

    def test_manual_choice_and_publish_once(self):
        self.out.mkdir()
        code, message = self.run_cli("--lang", "en")
        self.assertEqual(code, 0, message)
        self.auto.assert_not_called()
        take = project.Project.open(self.out).take()
        self.assertEqual(take["recording"], self.file.name)
        self.assertEqual(take["language"], "en")
        self.assertEqual(self.run_cli()[0], 2)
        self.assertEqual(self.file.read_bytes(), b"recording")


if __name__ == "__main__":
    unittest.main()
