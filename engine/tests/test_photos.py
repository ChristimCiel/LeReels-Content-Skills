# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Static pictures must keep their pixels from the first preview to the last frame."""

import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np
import skia

from lereels_kit import Problem, effects, paint, sample
from lereels_kit.layers import Layer, World, _load, picture
from lereels_kit.stage import windows


class Photos(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(_load.cache_clear)
        self.folder = Path(temp.name)
        self.world = World(sample.scene().look, 4.0, folder=self.folder)

    def draw(self, name, **options):
        layer = Layer({"image": name, "size": [120, 160], "x": 60, "y": 80, "in": "none", "fit": "contain", **options}, self.world)
        sheet = paint.Sheet(120, 160)
        sheet.canvas.clear(skia.ColorWHITE)
        layer.draw(sheet.canvas, 1.0, {})
        return sheet.pixels

    def test_jpegs_own_their_pixels_even_after_the_decoder_reuses_its_buffer(self):
        for w, h in ((300, 400), (1152, 1536)):
            with self.subTest(width=w):
                name = f"picture-{w}.jpg"
                raw = np.full((h, w, 3), [34, 117, 185], np.uint8)
                raw[: h // 2, w // 2 :] = [143, 232, 73]
                self.assertTrue(cv2.imwrite(str(self.folder / name), raw))
                # Overwrite the exact source buffer. This catches borrowing even on systems
                # where a dangling pointer happens to remain readable after collection.
                with patch.object(skia.Image, "fromarray", wraps=skia.Image.fromarray) as make:
                    image = picture(self.folder, name)
                    make.call_args.args[0].fill(0)
                self.assertIs(picture(self.folder, name), image)
                for fit in ("cover", "contain"):
                    frame = self.draw(name, fit=fit)
                    np.testing.assert_allclose(frame[120, 30], [185, 117, 34, 255], atol=2)
                    np.testing.assert_allclose(frame[40, 90], [73, 232, 143, 255], atol=2)

    def test_only_live_contiguous_frames_are_borrowed(self):
        frame = np.full((40, 60, 4), [90, 50, 25, 255], np.uint8)
        with patch.object(skia.Image, "fromarray", wraps=skia.Image.fromarray) as make:
            paint.image(frame)
            self.assertFalse(make.call_args.kwargs["copy"])
            image = paint.image(frame[:, ::2])
            make.call_args.args[0].fill(0)
        sheet = paint.Sheet(30, 40)
        sheet.canvas.drawImage(image, 0, 0)
        np.testing.assert_array_equal(sheet.pixels[20, 15], frame[20, 30])

    def test_jpeg_exif_orientation_is_applied_before_fitting(self):
        raw = np.full((60, 80, 3), [0, 0, 255], np.uint8)
        raw[:, 40:] = [255, 0, 0]
        jpg = cv2.imencode(".jpg", raw)[1].tobytes()
        # A little-endian TIFF directory with EXIF orientation 6 (90 degrees clockwise).
        exif = b"Exif\0\0II*\0" + struct.pack("<IHHHIII", 8, 1, 274, 3, 1, 6, 0)
        (self.folder / "phone.jpg").write_bytes(jpg[:2] + b"\xff\xe1" + struct.pack(">H", len(exif) + 2) + exif + jpg[2:])
        image = picture(self.folder, "phone.jpg")
        self.assertEqual((image.width(), image.height()), (60, 80))
        frame = self.draw("phone.jpg")
        np.testing.assert_allclose(frame[20, 60], [255, 0, 0, 255], atol=2)
        np.testing.assert_allclose(frame[140, 60], [0, 0, 255, 255], atol=2)

    def test_transparent_png_is_premultiplied_once_even_with_a_shadow(self):
        raw = np.full((160, 120, 4), [10, 66, 180, 128], np.uint8)
        raw[:80, :, 3] = 0
        self.assertTrue(cv2.imwrite(str(self.folder / "logo.png"), raw))
        for shadow in (None, "soft"):
            frame = self.draw("logo.png", shadow=shadow)
            np.testing.assert_array_equal(frame[40, 60], [255, 255, 255, 255])
            np.testing.assert_allclose(frame[120, 60], [217, 160, 132, 255], atol=1)

    def test_large_grayscale_png_is_scaled_without_losing_its_tone(self):
        raw = np.full((3000, 1500), 257 * 136, np.uint16)
        self.assertTrue(cv2.imwrite(str(self.folder / "gray.png"), raw))
        image = picture(self.folder, "gray.png")
        self.assertEqual((image.width(), image.height()), (1200, 2400))
        np.testing.assert_array_equal(self.draw("gray.png")[80, 60], [136, 136, 136, 255])

    def test_replacing_a_picture_invalidates_the_cached_preview(self):
        for name, value in (("current.png", 65), ("replacement.png", 220)):
            self.assertTrue(cv2.imwrite(str(self.folder / name), np.full((30, 50), value, np.uint8)))
        self.assertEqual(self.draw("current.png")[80, 60, 0], 65)
        (self.folder / "replacement.png").replace(self.folder / "current.png")
        self.assertEqual(self.draw("current.png")[80, 60, 0], 220)

    def test_side_shots_put_the_photo_mark_and_caption_beside_the_speaker(self):
        scene = sample.scene()
        for flipped in (False, True):
            scene.zone = windows(scene.look, "side", flipped, True).zone
            x, _, width, _ = scene.zone
            layers = effects.photo(scene, "photo.jpg", caption="coffee", mark=[0.4, 0.4, 0.2, 0.2])["layers"]
            self.assertEqual([layer["x"] for layer in layers], [x + width / 2] * 3)

    def test_bad_pictures_have_actionable_errors(self):
        with self.assertRaisesRegex(Problem, "no picture"):
            picture(self.folder, "missing.png")
        jpg = cv2.imencode(".jpg", np.zeros((60, 80, 3), np.uint8))[1].tobytes()
        for name, data in (("bad.png", b"unreadable"), ("empty.jpg", b""), ("truncated.jpg", jpg[:-2])):
            (self.folder / name).write_bytes(data)
            with self.subTest(name=name), self.assertRaisesRegex(Problem, "Use a JPG or PNG"):
                self.draw(name)
