# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Look at and listen to the finished video, instead of trusting that it came out right."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

from . import listen, media
from .cut import Cue, Plan
from .media import FPS
from .paint import HEIGHT, WIDTH
from .script import length
from .stage import Still
from .text import align, is_han, likeness, mostly_english


@dataclass
class Report:
    good: list[str] = field(default_factory=list)
    bad: list[str] = field(default_factory=list)
    look: list[str] = field(default_factory=list)  # worth a glance by a person

    def test(self, passed: bool, right: str, wrong: str) -> None:
        (self.good if passed else self.bad).append(right if passed else wrong)


def video(out: Path, plan: Plan, stage, language: str = "en", light: np.ndarray | None = None, *, draft: bool = False) -> Report:
    report, sound = Report(), Report()
    with ThreadPoolExecutor(1) as beside:
        if draft:
            listening = beside.submit(_draft_sound, out, plan, sound)
        else:
            listening = beside.submit(_sound, out, plan, sound, language, stage.board.raw.get("pace", ""))
        still = stage.board.raw.get("quiet") and (stage.reel is None or isinstance(stage.reel, Still))
        _picture(out, plan, report, draft=draft, allow_still=still)
        listening.result()
    if light is not None:
        where = flashes(light)
        report.test(not where, "no fast flashing", "fast flashing at " + ", ".join(f"{t:.1f} s" for t in where[:5]) + ". It can cause a seizure: take out a flash, rays or a glitch there.")
    report.good, report.bad, report.look = report.good + sound.good, report.bad + sound.bad, report.look + sound.look
    if not draft:
        _captions(plan.cues, report)
        _face(stage, report)
    return report


def _draft_sound(out: Path, plan: Plan, report: Report) -> None:
    """Decode the audio track, including its end. Never run speech recognition on a draft."""
    sound = media.read_sound(out, 16_000)
    seconds = len(sound) / 16_000
    report.test(abs(seconds - plan.seconds) <= 0.1, "audio matches the edit length", f"audio lasts {seconds:.2f} s instead of {plan.seconds:.2f} s")
    report.test(np.any(np.abs(sound) > 1e-5), "audible signal present", "the draft is silent")


def _picture(out: Path, plan: Plan, report: Report, *, draft: bool = False, allow_still: bool = False) -> None:
    reel = cv2.VideoCapture(str(out), cv2.CAP_FFMPEG)
    size = (int(reel.get(cv2.CAP_PROP_FRAME_WIDTH)), int(reel.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    expected = (WIDTH // 2, HEIGHT // 2) if draft else (WIDTH, HEIGHT)
    fps = reel.get(cv2.CAP_PROP_FPS)
    count, dark, black, still, longest, before = 0, 0, 0, 0, 0, None
    while reel.grab():
        if count % 6 == 0:
            small = cv2.resize(reel.retrieve()[1], (180, 320), interpolation=cv2.INTER_AREA)
            dark = dark + 1 if small.mean() < 8 else 0  # a dip to black between two scenes is over within two looks
            black = max(black, dark)
            still = still + 1 if before is not None and np.abs(small.astype(np.int16) - before).mean() < 0.004 else 0
            longest, before = max(longest, still), small.astype(np.int16)
        count += 1
    reel.release()
    report.test(
        size == expected and abs(count - plan.frames) <= 1 and abs(fps - FPS) < 0.1,
        f"{size[0]}x{size[1]}, {FPS} fps, {count / FPS:.1f} s",
        f"the file is {size[0]}x{size[1]} at {fps:.2f} fps with {count} frames; expected {expected[0]}x{expected[1]} at {FPS} fps with {plan.frames} frames",
    )
    report.test(black < 3, "no black stretch", f"the picture stays black for {black * 6 / FPS:.1f} s")
    if not allow_still:
        report.test(longest * 6 < 1.5 * FPS, "the picture never freezes", f"the picture stands still for {longest * 6 / FPS:.1f} s")


def _sound(out: Path, plan: Plan, report: Report, language: str, pace: str) -> None:
    loud, peak = media.measure_loudness(out)
    report.test(
        -16.0 <= loud <= -12.5 and peak <= -0.3,
        f"loudness {loud:.1f} LUFS, peak {peak:.1f} dB",
        f"loudness {loud:.1f} LUFS, peak {peak:.1f} dB: it should be between -16 and -12.5 LUFS, with a peak below -0.3 dB",
    )
    sound = media.read_sound(out, 16_000)
    level = listen.loudness(sound, 16_000)
    if pace != "original":
        pauses = [a for a, b in listen.quiet_runs(level, listen.quiet_level(level), 1.1) if b < plan.seconds - 0.8]
        where = ", ".join(f"{a:.1f} s" for a in pauses[:5])
        report.test(not pauses, "no pause longer than 1.1 s", f"long pauses at {where}")
    heard, _ = listen.transcribe(sound, 16_000, language, twice=False)
    want = [(u, t, cue.id) for cue in plan.cues for u, t in cue.units]
    lost: list[tuple[str, float, str]] = []
    english = mostly_english(" ".join(u for u, _, _ in want))
    counts = (lambda u: not u[0].isdigit()) if english else is_han  # figures are written in too many ways  # noqa: E731
    step = 160  # compare in stretches, so that a long video stays quick
    for a in range(0, len(want), step):
        part = want[a : a + step]
        t0, t1 = part[0][1] - 1.0, part[-1][1] + 1.0
        got = [w["t"] for w in heard if t0 <= w["a"] <= t1]
        for i, j in align([u for u, _, _ in part], got):
            if i is not None and counts(part[i][0]) and (j is None or likeness(part[i][0], got[j]) < 0.5):
                lost.append(part[i])
    joins = [p.out0 / FPS for p in plan.pieces[1:]]
    near = [x for x in lost if any(abs(x[1] - j) < 0.45 for j in joins)]
    total = max(1, sum(bool(counts(u)) for u, _, _ in want))
    share, parts = 1 - len(lost) / total, "words" if english else "caption characters"
    report.test(
        share >= 0.85,
        f"listened again: {share:.0%} of the {parts} are heard in the finished sound",
        f"only {share:.0%} of the {parts} are heard in the finished sound; the cut may have removed speech",
    )
    groups: dict[str, str] = {}
    for unit, _, name in near:
        groups[name] = groups.get(name, "") + (" " + unit if english else unit)
    clipped = [f"{name} “{text.strip()}”" for name, text in groups.items() if len(text) >= 2]
    if clipped:
        report.look.append("Listen to the cut at " + ", ".join(clipped[:6]) + ". These words were not recognised next to a join.")


def _captions(cues: list[Cue], report: Report) -> None:
    short = [c.id for c in cues if c.t1 - c.t0 < 0.4]
    fast = [c.id for c in cues if length(c.text) / max(c.t1 - c.t0, 0.1) > 11.5]  # 11 Chinese characters or 23 letters a second
    report.test(
        not short,
        f"{len(cues)} captions, all long enough to read",
        f"captions shown for under 0.4 s: {', '.join(short[:8])}. Check timing and keep punctuation breaks.",
    )
    if fast:
        report.look.append(f"Very fast captions: {', '.join(fast[:8])}")


def _face(stage, report: Report) -> None:
    """Where the recording fills the screen, the caption must stay below the chin."""
    low = []
    for scene in stage.board.scenes:
        window = scene.window
        if not (scene.captions and window.show and (window.full or window.cut)):
            continue
        _, middle, tall = stage.face(scene, (scene.t1 - scene.t0) * 0.6)
        if middle + 0.5 * tall > (scene.caption_y or window.caption) - stage.look.raw["caption"].get("size", 108) * 0.62 + 24:
            low.append(str(scene.index + 1))
    if low:
        report.look.append(f"The captions touch the chin in scene {', '.join(low[:8])}. Give these scenes another shot: top, card or corner.")
    else:
        report.good.append("captions stay clear of the face")


def flashes(light: np.ndarray) -> list[float]:
    """Moments at which a quarter of the screen flashes more than three times within one second (WCAG 2.3.1).
    `light` is the relative luminance of every frame on a coarse grid, from 0 to 1."""
    turns = np.zeros(light.shape, np.uint8)
    high, low, way = light[0].copy(), light[0].copy(), np.zeros(light.shape[1:], np.int8)
    for k in range(1, len(light)):
        now = light[k]
        high, low = np.maximum(high, now), np.minimum(low, now)
        up = (now - low >= 0.10) & (low < 0.80) & (way != 1)
        down = (high - now >= 0.10) & (now < 0.80) & (way != -1) & ~up
        turns[k] = up | down
        way[up], way[down] = 1, -1
        high[up | down], low[up | down] = now[up | down], now[up | down]
    total = np.cumsum(turns, axis=0, dtype=np.int32)
    found: list[float] = []
    for k in range(len(light)):
        count = total[k] - (total[k - FPS] if k >= FPS else 0)
        if float((count > 6).mean()) >= 0.25 and (not found or k / FPS - found[-1] > 1.0):
            found.append(k / FPS)
    return found
