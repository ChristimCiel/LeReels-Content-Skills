# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Real files through the installed FFmpeg: sideways phone video, one-sided sound, HDR colours, loudness."""

import subprocess
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from lereels_kit import Problem, media


def make_export(path):
    """Temporary color and silence, with edit lists for the publishing preflight."""
    media.run(
        "-y", "-f", "lavfi", "-i", "color=s=540x960:r=30",
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "4",
        "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac",
        "-use_editlist", "1", "-metadata", "comment=Made with LeReels", path,
    )


class Files(unittest.TestCase):
    def setUp(self):
        self.box = tempfile.TemporaryDirectory()
        self.dir = Path(self.box.name)

    def tearDown(self):
        self.box.cleanup()

    def make(self, name, *args):
        out = self.dir / name
        subprocess.run([media.ffmpeg(), "-v", "error", "-y", *map(str, args), str(out)], check=True)
        return out

    def clip(self, name="a.mp4", size="640x360", sound="sine=frequency=300:sample_rate=48000", extra=()):
        return self.make(
            name,
            "-f",
            "lavfi",
            "-i",
            f"testsrc2=s={size}:r=25",
            "-f",
            "lavfi",
            "-i",
            sound,
            "-t",
            2,
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            *extra,
        )

    def test_working_copy_is_steady_and_upright(self):
        info = media.probe(self.clip())
        self.assertEqual((info.width, info.height, info.has_sound, info.transfer), (640, 360, True, "sdr"))
        out = self.dir / "w.mp4"
        media.working_copy(self.dir / "a.mp4", out, info)
        reel = cv2.VideoCapture(str(out))
        self.assertEqual(round(reel.get(cv2.CAP_PROP_FPS)), 30)
        self.assertAlmostEqual(reel.get(cv2.CAP_PROP_FRAME_COUNT), 60, delta=2)

    def test_large_video_is_reduced(self):
        self.assertEqual(media.working_size(media.Info(1, 2160, 3840, True, "sdr")), (1296, 2304))
        self.assertEqual(media.working_size(media.Info(1, 3840, 2160, True, "sdr")), (2560, 1440))

    def test_one_sided_microphone(self):
        self.clip("s.mp4", extra=("-af", "pan=stereo|c0=c0|c1=0*c0"))
        sound = media.read_sound(self.dir / "s.mp4")
        self.assertGreater(np.abs(sound).max(), 0.1)

    def test_missing_file_and_missing_sound(self):
        with self.assertRaises(Problem):
            media.probe(self.dir / "nothing.mp4")
        mute = self.make("m.mp4", "-f", "lavfi", "-i", "testsrc2=s=320x240:r=30", "-t", 1, "-c:v", "libx264", "-pix_fmt", "yuv420p")
        self.assertFalse(media.probe(mute).has_sound)

    def test_hdr_colours_come_back(self):
        """HLG made from known colours returns to those colours; only the brightest highlights are rolled off."""
        colours = (
            np.array(
                [[200, 200, 200], [128, 128, 128], [60, 60, 60], [224, 172, 140], [180, 120, 95], [90, 140, 80], [60, 90, 170]]
            )
            / 255
        )
        to_709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])
        nits = np.clip(colours**2.2 @ np.linalg.inv(to_709).T, 0, None) * 203
        luma = (nits @ [0.2627, 0.6780, 0.0593] / 1000) ** (1 / 1.2)
        scene = nits / 1000 * luma[:, None] ** -0.2
        signal = np.where(
            scene <= 1 / 12, np.sqrt(3 * scene), 0.17883277 * np.log(np.maximum(12 * scene - 0.28466892, 1e-9)) + 0.55991073
        )
        with tempfile.TemporaryDirectory() as tmp:
            table = np.loadtxt(media._tone_map("hlg", Path(tmp)), skiprows=1).reshape(33, 33, 33, 3)
        for want, coded in zip(colours, signal):
            r, g, b = coded * 32
            i, f = np.floor([b, g, r]).astype(int), np.array([b, g, r]) % 1
            got = sum(
                table[i[0] + x, i[1] + y, i[2] + z]
                * np.prod([f[0] if x else 1 - f[0], f[1] if y else 1 - f[1], f[2] if z else 1 - f[2]])
                for x in (0, 1)
                for y in (0, 1)
                for z in (0, 1)
            )
            self.assertLess(np.abs(got - want).max(), 0.03, want)

    def test_parts_and_sound_become_one_video(self):
        t = np.arange(media.RATE * 4) / media.RATE
        voice = np.sin(2 * np.pi * 220 * t) * (0.03 + 0.03 * np.sin(2 * np.pi * 3 * t))
        media.write_wav(self.dir / "v.wav", voice.astype(np.float32))
        loud, _ = media.measure_loudness(self.dir / "v.wav")
        parts = [self.dir / "0.mp4", self.dir / "1.mp4"]
        for part in parts:
            with media.Writer(part, (108, 192)) as writer:
                for k in range(60):
                    writer.add(np.full((192, 108, 3), k * 3, np.uint8))
        media.join(parts, self.dir / "v.wav", -14 - loud, self.dir / "o.mp4", "test")
        after, peak = media.measure_loudness(self.dir / "o.mp4")
        self.assertAlmostEqual(after, -14, delta=1.0)
        self.assertLess(peak, 0)
        self.assertEqual((media.probe(self.dir / "o.mp4").width, media.probe(self.dir / "o.mp4").height), (108, 192))
        self.assertFalse((self.dir / "o.parts.txt").exists())


if __name__ == "__main__":
    unittest.main()
