# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Where the speaker's face is, so that the picture is framed around it and nothing covers it."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

from .media import run

MODEL = Path(__file__).parents[1] / "assets" / "face_finder.onnx"
EVERY = 30  # frames between two looks


@lru_cache(maxsize=4)
def _finder(width: int, height: int):
    return cv2.FaceDetectorYN.create(str(MODEL), "", (width, height), 0.7)


def biggest(image: np.ndarray, side: int = 360) -> list[float] | None:
    """The largest face in a BGR picture as [x, y, width, height], in shares of the picture."""
    h, w = image.shape[:2]
    if max(h, w) > side:
        image = cv2.resize(image, (round(w * side / max(h, w)), round(h * side / max(h, w))), interpolation=cv2.INTER_AREA)
        h, w = image.shape[:2]
    _, found = _finder(w, h).detect(image)
    if found is None:
        return None
    x, y, fw, fh = max(found, key=lambda f: f[2] * f[3])[:4]
    return [round(float(v), 4) for v in (x / w, y / h, fw / w, fh / h)]


def find(video: str | Path, size: tuple[int, int]) -> list[list[float] | None]:
    """One reading for every second of the working copy. Only its key frames are decoded, so this is quick."""
    scale = 360 / max(size)
    w, h = round(size[0] * scale / 2) * 2, round(size[1] * scale / 2) * 2
    raw = run(
        "-skip_frame", "nokey", "-i", video, "-vf", f"fps=1:start_time=0,scale={w}:{h}", "-pix_fmt", "bgr24", "-f", "rawvideo", "-"
    ).stdout
    pictures = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)
    return [biggest(picture.copy()) for picture in pictures]


def between(found: list[list[float] | None], first: int, last: int) -> list[float] | None:
    """The usual face position over a stretch of frames of the recording."""
    near = [f for f in found[first // EVERY : last // EVERY + 1] if f] or [f for f in found if f]
    return np.median(near, axis=0).tolist() if near else None


def usual(found: list[list[float] | None]) -> list[float] | None:
    near = [f for f in found if f]
    return np.median(near, axis=0).tolist() if near else None
