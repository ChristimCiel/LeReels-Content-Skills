# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Publishing preflight stays offline. A separate verified output must never replace another file."""

import hashlib
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from lereels_kit import Problem, publish_media as mp

SAMPLE = Path(__file__).resolve().parents[2] / "examples/coffee/reel.mp4"
VIDEO = "  Stream #0:0(und): Video: h264 (High), yuv420p(progressive), 1080x1920, 3200 kb/s, 30 fps"
AUDIO = "  Stream #0:1(und): Audio: aac (LC), 48000 Hz, stereo, fltp, 129 kb/s"


def box(tag, data):
    return (len(data) + 8).to_bytes(4) + tag + data


def sample(ms, edits=False):
    mvhd = box(b"mvhd", bytes(12) + (1000).to_bytes(4) + ms.to_bytes(4))
    trak = box(b"trak", box(b"edts", box(b"elst", bytes(8))) if edits else b"")
    # Tag-like strings in video data have no effect on the container.
    return box(b"ftyp", b"isom") + box(b"moov", mvhd + trak) + box(b"mdat", b"edts elst")


class PublishMedia(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.path = self.folder / "local sample.mp4"
        self.path.write_bytes(sample(3000))
        self.output = self.folder / "copy.mp4"

    def test_real_export_is_prepared_and_rechecked_without_altering_input(self):
        self.path.write_bytes(SAMPLE.read_bytes())
        digest = hashlib.sha256(self.path.read_bytes()).digest()
        self.assertIn("540x960", mp.inspect(self.path, "youtube", strict=True))
        self.assertIn("--prepare", mp.inspect(self.path, "threads"))
        with self.assertRaisesRegex(Problem, "--prepare"):
            mp.inspect(self.path, "instagram", strict=True)
        summary = mp.prepare(self.path, self.output, "instagram")
        self.assertEqual(digest, hashlib.sha256(self.path.read_bytes()).digest())
        self.assertIn("540x960", summary)
        self.assertNotIn("--prepare", summary)
        for platform in ("instagram", "threads"):
            self.assertEqual(summary, mp.inspect(self.output, platform, strict=True))
        self.assertNotIn(b"Made with LeReels", self.output.read_bytes())

    def test_malformed_header_link_or_missing_file_never_runs_ffmpeg(self):
        with patch.object(mp, "_ffmpeg") as run:
            for data in [b"", b"bad", bytes(3) + b"\x03ftyp", sample(9999)[:-1], box(b"ftyp", b"isom") * 4097]:
                self.path.write_bytes(data)
                with self.assertRaises(Problem):
                    mp.inspect(self.path, "threads")
            self.output.symlink_to(SAMPLE)
            for path in (self.output, self.folder, self.folder / "missing.mp4"):
                with self.assertRaises(Problem):
                    mp.inspect(path, "youtube")
            run.assert_not_called()

    def test_bounds_and_edit_lists(self):
        with patch.object(mp, "_ffmpeg", return_value=VIDEO + "\n" + AUDIO):
            for platform, inside, outside in [
                ("instagram", [3000, 900000], [2999, 900001]),
                ("threads", [1, 300000], [0, 300001]),
            ]:
                for ms in inside:
                    self.path.write_bytes(sample(ms))
                    self.assertIn("1080x1920", mp.inspect(self.path, platform, strict=True))
                for ms in outside:
                    self.path.write_bytes(sample(ms))
                    with self.assertRaises(Problem):
                        mp.inspect(self.path, platform)
            self.path.write_bytes(sample(5000, edits=True))
            self.assertIn("edit lists", mp.inspect(self.path, "threads"))
            self.assertNotIn("--prepare", mp.inspect(self.path, "youtube"))
            with patch.object(mp, "_META", {"instagram": (900, 1, 25000)}), self.assertRaisesRegex(Problem, "size"):
                mp.inspect(self.path, "instagram")

    def test_missing_tracks_frame_rate_size_and_video_bitrate(self):
        for video in ("", VIDEO.replace("30 fps", "22 fps"), VIDEO.replace("1080x", "1921x"), VIDEO.replace("3200", "25001")):
            with patch.object(mp, "_ffmpeg", return_value=video + "\n" + AUDIO), self.assertRaises(Problem):
                mp.inspect(self.path, "instagram")
        with patch.object(mp, "_ffmpeg", return_value=VIDEO), self.assertRaises(Problem):
            mp.inspect(self.path, "youtube")

    def test_audio_tolerance_and_header_order(self):
        with patch.object(mp, "_ffmpeg", return_value=VIDEO + "\n" + AUDIO.replace("129", "192")):
            self.assertIn("128 kbps", mp.inspect(self.path, "instagram"))
            with self.assertRaisesRegex(Problem, "--prepare"):
                mp.inspect(self.path, "threads", strict=True)
        blob = sample(5000)
        at = blob.index(b"mdat") - 4
        self.path.write_bytes(blob[:12] + blob[at:] + blob[12:at])
        with patch.object(mp, "_ffmpeg", return_value=VIDEO + "\n" + AUDIO):
            self.assertIn("front", mp.inspect(self.path, "instagram"))

    def test_only_local_file_protocol_and_sanitized_errors(self):
        result = subprocess.CompletedProcess([], 1, stderr=b"private metadata")
        with patch.object(mp.subprocess, "run", return_value=result) as run, self.assertRaises(Problem) as seen:
            mp.inspect(self.path, "youtube")
        args = run.call_args.args[0]
        self.assertEqual(args[args.index("-protocol_whitelist") + 1], "file")
        self.assertEqual(args[args.index("-f") + 1], "mov")
        self.assertEqual(args[args.index("-i") + 1], str(self.path))
        self.assertNotIn("private", str(seen.exception))
        self.assertNotIn(self.path.name, str(seen.exception))

    def test_no_overwrite_even_if_another_process_creates_the_target(self):
        self.output.write_bytes(b"keep")
        for path, platform in [(self.path, "threads"), (self.output, "instagram"), (self.folder / "new.mp4", "youtube")]:
            with self.assertRaises(Problem):
                mp.prepare(self.path, path, platform)
        self.assertEqual(self.output.read_bytes(), b"keep")
        self.output.unlink()

        def remux(path, *args, **kwargs):
            Path(args[-1]).write_bytes(sample(3000))
            self.output.write_bytes(b"another writer")

        with patch.object(mp, "_inspect", return_value=("ok", 3)), patch.object(mp, "_ffmpeg", remux), self.assertRaises(Problem):
            mp.prepare(self.path, self.output, "threads")
        self.assertEqual(self.output.read_bytes(), b"another writer")
        self.assertEqual(set(self.folder.iterdir()), {self.path, self.output})

    def test_incomplete_or_shortened_copy_is_not_delivered(self):
        with patch.object(mp, "_inspect", side_effect=[("ok", 3), ("bad", 2)]), patch.object(mp, "_ffmpeg"), self.assertRaisesRegex(Problem, "duration"):
            mp.prepare(self.path, self.output, "instagram")
        self.assertEqual(list(self.folder.iterdir()), [self.path])
