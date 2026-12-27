# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Colour in a space that matches the eye (OKLCH), so that palettes can be computed instead of listed."""

from __future__ import annotations

import math

import numpy as np

RGB = tuple[int, int, int]


def _to_linear(v: np.ndarray) -> np.ndarray:
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def _to_gamma(v: np.ndarray) -> np.ndarray:
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)


_M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566], [0.0883024619, 0.2817188376, 0.6299787005]])
_M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099], [0.0259040371, 0.7827717662, -0.8086757660]])
_B1 = np.linalg.inv(_M2)
_B2 = np.linalg.inv(_M1)


def lab(rgb: np.ndarray) -> np.ndarray:
    """0-255 RGB (any shape ending in 3) to OKLab."""
    linear = _to_linear(np.asarray(rgb, np.float64) / 255)
    return np.cbrt(linear @ _M1.T) @ _M2.T


def _raw(l: float, c: float, h: float) -> np.ndarray:
    a, b = c * math.cos(math.radians(h)), c * math.sin(math.radians(h))
    return (np.array([l, a, b]) @ _B1.T) ** 3 @ _B2.T


def oklch(l: float, c: float, h: float) -> RGB:
    """Lightness 0-1, chroma 0-0.37, hue in degrees. A colour outside the screen's range keeps its hue and gets calmer."""
    low, high = 0.0, c
    if (v := _raw(l, c, h)).min() < -1e-4 or v.max() > 1 + 1e-4:
        for _ in range(18):
            mid = (low + high) / 2
            v = _raw(l, mid, h)
            low, high = (mid, high) if v.min() >= -1e-4 and v.max() <= 1 + 1e-4 else (low, mid)
        v = _raw(l, low, h)
    return tuple(int(round(float(x) * 255)) for x in _to_gamma(v))  # type: ignore[return-value]


def lch(rgb: RGB) -> tuple[float, float, float]:
    l, a, b = lab(np.array(rgb))
    return float(l), float(math.hypot(a, b)), float(math.degrees(math.atan2(b, a)) % 360)


def contrast(a: RGB, b: RGB) -> float:
    """WCAG contrast: 4.5 reads well, 3 is enough for very large letters."""
    x, y = (float(_to_linear(np.array(c) / 255) @ [0.2126, 0.7152, 0.0722]) for c in (a, b))
    return (max(x, y) + 0.05) / (min(x, y) + 0.05)


def readable(on: RGB, dark: RGB = (16, 16, 20), light: RGB = (255, 255, 255)) -> RGB:
    """The better of two text colours on a surface. Light text wins a near draw, because it looks livelier on colour."""
    return light if contrast(on, light) * 1.45 >= contrast(on, dark) else dark


def mix(a: RGB, b: RGB, t: float) -> RGB:
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))  # type: ignore[return-value]


def to_hex(rgb: RGB) -> str:
    return "#{:02X}{:02X}{:02X}".format(*rgb)


def from_hex(text: str) -> RGB:
    text = text.lstrip("#")
    if len(text) == 3:
        text = "".join(c * 2 for c in text)
    if len(text) != 6:
        raise ValueError(f"#{text} is not a colour")
    return tuple(int(text[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def hues(pictures: list[np.ndarray], skip: list[list[float] | None]) -> list[tuple[float, float, float]]:
    """The colours that make this recording itself: (lightness, chroma, hue), strongest first. Faces are left out."""
    found: list[np.ndarray] = []
    for picture, face in zip(pictures, skip):
        h, w = picture.shape[:2]
        keep = np.ones((h, w), bool)
        if face:
            x, y, fw, fh = face
            keep[int(max(0, y - 0.15) * h) : int((y + fh * 1.1) * h), int(max(0, x - fw * 0.1) * w) : int((x + fw * 1.1) * w)] = False
        found.append(lab(picture[keep][::7]))
    every = np.concatenate(found)
    chroma = np.hypot(every[:, 1], every[:, 2])
    angle = np.degrees(np.arctan2(every[:, 2], every[:, 1])) % 360
    lively = chroma > 0.025
    if lively.sum() < 50:
        return []
    weight, _ = np.histogram(angle[lively], bins=36, range=(0, 360), weights=chroma[lively])
    smooth = weight + 0.6 * (np.roll(weight, 1) + np.roll(weight, -1))
    result = []
    for _ in range(3):
        k = int(smooth.argmax())
        if smooth[k] <= 0.04 * weight.sum():
            break
        near = lively & (np.abs((angle - (k * 10 + 5) + 180) % 360 - 180) < 18)
        a, b = every[near, 1].mean(), every[near, 2].mean()
        result.append((float(every[near, 0].mean()), float(np.percentile(chroma[near], 80)), float(math.degrees(math.atan2(b, a)) % 360)))
        for d in range(-3, 4):
            smooth[(k + d) % 36] = 0
    return result
