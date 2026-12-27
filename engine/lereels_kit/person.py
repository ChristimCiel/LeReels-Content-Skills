# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Cuts the speaker out of the picture, so that words, colours and pictures can stand behind them."""

from __future__ import annotations

from functools import lru_cache

import cv2
import numpy as np

from .paint import ASSETS

MODEL = ASSETS / "person_finder.tflite"
SIDE = 256


@lru_cache(maxsize=1)
def _net():
    return cv2.dnn.readNetFromTFLite(str(MODEL))


def rough(frame: np.ndarray) -> np.ndarray:
    """Where the person is, as 256 x 256 shares between 0 and 1. The frame is RGB."""
    net = _net()
    net.setInput(cv2.dnn.blobFromImage(cv2.resize(frame, (SIDE, SIDE), interpolation=cv2.INTER_AREA), 1 / 255.0))
    return net.forward().reshape(SIDE, SIDE)


def holds(mask: np.ndarray, face: list[float]) -> float:
    """How much of the face a rough mask covers, from 0 to 1."""
    x, y, w, h = (v * SIDE for v in face)
    inside = mask[max(0, int(y + 0.10 * h)) : int(y + 0.95 * h), max(0, int(x + 0.14 * w)) : int(x + 0.86 * w)]
    return float((inside > 0.5).mean()) if inside.size else 0.0


def clean(pictures: list[np.ndarray], faces: list[list[float] | None]) -> bool:
    """Whether the speaker can be cut out of this recording: in most samples the whole face belongs to the person and the
    upper corners do not. Drawn figures, masks or very dark rooms can fail, and then nothing should rely on it."""
    good = seen = 0
    for picture, face in zip(pictures, faces):
        if not face:
            continue
        mask = rough(picture)
        corners = np.concatenate([mask[:18, :18].ravel(), mask[:18, -18:].ravel()]) > 0.5
        seen += 1
        good += holds(mask, face) > 0.94 and float(corners.mean()) < 0.6
    return seen > 0 and good >= 0.75 * seen


def bust(face: list[float], size: tuple[int, int]) -> np.ndarray:
    """A soft head and shoulders around the face, for recordings in which the real outline cannot be found."""
    w, h = size
    x, y, fw, fh = face[0] * w, face[1] * h, face[2] * w, face[3] * h
    cx, out = x + fw / 2, np.zeros((h, w), np.uint8)
    cv2.ellipse(out, (int(cx), int(y + 0.40 * fh)), (int(0.80 * fw), int(0.88 * fh)), 0, 0, 360, 255, -1)
    side = [(0.46, 0.9), (1.55, 1.75), (2.0, 2.6)]
    points = [(cx - a * fw, y + b * fh) for a, b in side] + [(cx - 2.1 * fw, h), (cx + 2.1 * fw, h)] + [(cx + a * fw, y + b * fh) for a, b in reversed(side)]
    cv2.fillPoly(out, [np.array(points, np.int32)], 255)
    return cv2.GaussianBlur(out, (0, 0), max(2.0, 0.16 * fw))


def fine(frame: np.ndarray, mask: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """The rough mask pulled onto the real edges of the picture, as 0-255 at the given (width, height)."""
    grey = cv2.cvtColor(cv2.resize(frame, size, interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
    soft = cv2.resize(mask, size, interpolation=cv2.INTER_LINEAR)
    r = (max(3, size[0] // 34) | 1,) * 2
    blur = lambda x: cv2.blur(x, r)  # noqa: E731
    m_grey, m_soft = blur(grey), blur(soft)
    a = (blur(grey * soft) - m_grey * m_soft) / (blur(grey * grey) - m_grey * m_grey + 2e-4)
    b = m_soft - a * m_grey
    out = blur(a) * grey + blur(b)
    return np.clip((out - 0.38) * (255 / 0.36), 0, 255).astype(np.uint8)
