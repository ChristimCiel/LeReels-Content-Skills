# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""From the script to the cut: which frames of the recording play, in which order, and when each word is heard."""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from dataclasses import dataclass, field

import numpy as np

from .listen import HOP, quiet_level, quiet_runs
from .media import FPS, RATE, SAMPLES_PER_FRAME
from .script import FILLERS, Line, Review, emphasis, length
from .text import joined, tidy, units

# Seconds of air kept after a word, before a word, and the longest pause inside a sentence and between sentences.
PACES = {
    "tight": dict(tail=0.06, head=0.05, pause=0.14, stop=0.20),
    "normal": dict(tail=0.10, head=0.07, pause=0.26, stop=0.36),
    "calm": dict(tail=0.16, head=0.10, pause=0.46, stop=0.64),
    "original": dict(tail=0.10, head=0.07, pause=1e9, stop=1e9),  # only deleted lines are cut, every pause stays
}
FADE = 0.006  # seconds; short enough to be inaudible, long enough to avoid a click


class Voice:
    """Finds the real start and end of a word from the loudness of the recording."""

    def __init__(self, level: np.ndarray, words: list[dict]):
        self.level, self.words = level, words
        self.limit = quiet_level(level)
        self.runs = quiet_runs(level, self.limit, 0.05)
        self._starts, self._ends = [a for a, _ in self.runs], [b for _, b in self.runs]
        self.length = len(level) * HOP

    def _onset(self, i: int) -> float:
        return self.words[i]["a"] if i < len(self.words) else self.length

    def end(self, i: int) -> float:
        """When word i stops sounding: the first silence after it, or the quietest moment before the next word."""
        at, b = self._onset(i), self._onset(i + 1) + 0.05
        a = at + 0.07
        k = bisect_left(self._starts, a)
        if k and self._ends[k - 1] > a:  # it is silent where the word is said to begin
            silent, loud = self._starts[k - 1], self._ends[k - 1]
            if loud - at > 0.3 and at - silent < 0.2 and silent > (self._onset(i - 1) if i else 0.0):  # a short last word, noted when it was already over
                return silent
        if k < len(self.runs) and self._starts[k] < b:
            return self._starts[k]
        return min(self.dip(i)[0], b) if i + 1 < len(self.words) else min(a + 0.30, self.length)

    def start(self, i: int) -> float:
        """When word i starts sounding: the end of the silence in front of it, or the quietest moment there."""
        at = self._onset(i)
        k = bisect_right(self._ends, at + 0.12) - 1
        if k >= 0 and self._ends[k] > at - 0.25 and self._starts[k] < at + 0.02:
            return self._ends[k]
        return self.dip(i - 1)[0] if i else max(0.0, at - 0.05)

    def dip(self, i: int) -> tuple[float, float]:
        """The quietest moment between word i and the next one, and how far it drops below the voice around it."""
        at = self._onset(i + 1)
        lo, hi = int(max(self._onset(i) + 0.05, at - 0.12) / HOP), int((at + 0.05) / HOP)
        window = self.level[lo : max(hi, lo + 1)]
        if not len(window):
            return at, 0.0
        around = self.level[max(0, lo - 25) : hi + 25]
        k = int(np.argmin(window))
        return (lo + k) * HOP, float(np.percentile(around, 75) - window[k])


@dataclass
class Piece:
    """Frames src0 up to src1 of the recording, shown from frame out0 of the video."""

    src0: int
    src1: int
    out0: int = 0
    jump: bool = False  # the picture visibly jumps where this piece starts

    @property
    def frames(self) -> int:
        return self.src1 - self.src0


@dataclass
class Cue:
    """One caption with the moment it appears and disappears, in seconds of the finished video."""

    id: str
    text: str
    t0: float
    t1: float
    units: list[tuple[str, float]] = field(default_factory=list)
    strong: set[int] = field(default_factory=set)


@dataclass
class Plan:
    pieces: list[Piece]
    cues: list[Cue]
    frames: int
    removed: float  # seconds of the recording that are not in the video
    tail: int = 0  # frames after the last word: the picture rests, nothing is heard

    @property
    def seconds(self) -> float:
        return self.frames / FPS


def _kept_words(lines: list[Line], words: list[dict], voice: Voice, whole: bool, review: Review) -> list[int]:
    """Words that stay audible. Fixing a typo never cuts sound; removing fillers or a longer stretch does, unless whole lines are wanted."""
    kept: list[int] = []
    at = 0
    while at < len(lines):
        group = [lines[at]]
        while at + len(group) < len(lines) and lines[at + len(group)].ids == lines[at].ids:
            group.append(lines[at + len(group)])
        at += len(group)
        shown = sorted({w for line in group for w in line.words})
        if not shown:
            continue
        first, last = group[0].span
        if whole:
            kept += range(first, last)
            continue
        stays, i = [], first
        while i < last:
            if i in shown:
                stays.append(i)
                i += 1
                continue
            j = i
            while j < last and j not in shown:
                j += 1
            gone = [words[k]["t"] for k in range(i, j)]
            filler = all(g.lower() in FILLERS for g in gone)
            clean = min(voice.dip(i - 1)[1] if i else 99.0, voice.dip(j - 1)[1] if j < len(words) else 99.0)
            if (filler and clean > 7) or len(gone) >= 3:
                if clean <= 7:
                    review.tips.append(
                        f"{group[0].id}: cutting “{joined(gone)}” runs through connected speech. Listen to that join."
                    )
            else:
                stays += range(i, j)
            i = j
        kept += stays
    return kept


def build(lines: list[Line], take: dict, level: np.ndarray, pace: str, review: Review, tail: float = 0.0) -> Plan:
    words, voice, air = take["words"], Voice(level, take["words"]), PACES[pace]
    whole = pace == "original"
    kept = _kept_words(lines, words, voice, whole, review)
    pieces: list[Piece] = []
    home: dict[int, int] = {}  # heard word -> piece
    begin = 0.0 if whole and kept[0] == 0 else max(0.0, voice.start(kept[0]) - 0.10)
    member = [kept[0]]

    def close(end: float) -> None:
        a, b = int(np.floor(begin * FPS + 1e-6)), int(np.ceil(end * FPS - 1e-6))
        a, b = max(0, a), min(max(b, a + 2), int(voice.length * FPS))
        if pieces and pieces[-1].src1 >= a and pieces[-1].src0 <= a:  # still running on: nothing was removed
            pieces[-1].src1 = max(pieces[-1].src1, b)
        else:
            pieces.append(Piece(a, b))
        for w in member:
            home[w] = len(pieces) - 1

    for now, after in zip(kept, kept[1:]):
        end, next_start = voice.end(now), voice.start(after)
        if after == now + 1:
            mark = words[now]["p"]
            longest = air["stop"] if mark and mark in "。？！?!" else air["pause"]
            if next_start - end <= longest + 1 / FPS:
                member.append(after)
                continue
            close(end + longest * 0.58)
            begin = next_start - longest * 0.42
        else:
            room = voice.start(now + 1) if now + 1 < len(words) else voice.length
            close(max(end, min(end + air["tail"], room - 0.02)))
            before = voice.end(after - 1) if after else 0.0
            begin = min(next_start, max(next_start - air["head"], before + 0.02))
        member = [after]
    last = kept[-1]
    room = voice.start(last + 1) if last + 1 < len(words) else voice.length
    finish = voice.length if whole and last == len(words) - 1 else max(voice.end(last), min(voice.end(last) + 0.45, room - 0.02))
    close(finish)

    at = 0
    for k, piece in enumerate(pieces):
        piece.out0 = at
        at += piece.frames
        if k:
            gap = piece.src0 - pieces[k - 1].src1
            piece.jump = gap < 0 or gap > 0.12 * FPS
    plan = Plan(pieces, [], at, len(level) * HOP - at / FPS)
    plan.tail = int(round(tail * FPS))
    pieces[-1].src1 += plan.tail
    plan.frames += plan.tail

    def heard_at(i: int) -> float:
        piece = pieces[home[i]]
        return piece.out0 / FPS + float(np.clip(words[i]["a"] - piece.src0 / FPS, 0, piece.frames / FPS))

    for at_line, line in enumerate(lines):
        texts, strong = emphasis(line.text)
        moments = [heard_at(i) if i is not None and i in home else None for _, i in line.timed]
        solid = [k for k, m in enumerate(moments) if m is not None]
        if not solid and texts:  # a corrected name that sounds nothing like what was heard: it takes the words that are left
            near = [x for x in lines[max(0, at_line - 6) : at_line + 7] if x.ids == line.ids and x is not line]
            taken = {i for x in lines for i in x.words}
            low = max((max(x.words) for x in near if x.words and lines.index(x) < at_line), default=line.span[0] - 4)
            high = min((min(x.words) for x in near if x.words and lines.index(x) > at_line), default=line.span[1] + 3)
            spare = [i for i in range(max(0, low + 1), high) if i in home and i not in taken]
            if spare:
                line.timed = [(u, spare[min(len(spare) - 1, k * len(spare) // len(texts))]) for k, u in enumerate(texts)]
                moments = [heard_at(i) for _, i in line.timed]
                solid = list(range(len(moments)))
        if not solid:
            review.stop.append(f"{line.id}: none of this caption matches the recording")
            continue
        filled = np.interp(range(len(moments)), solid, [moments[k] for k in solid]).tolist()
        final = max(i for _, i in line.timed if i is not None and i in home)
        piece = pieces[home[final]]
        stop = piece.out0 / FPS + float(np.clip(voice.end(final) - piece.src0 / FPS, 0, piece.frames / FPS))
        plan.cues.append(Cue(line.id, line.text, max(0.0, min(filled) - 0.05), stop, list(zip(texts, filled)), strong))
    end = plan.seconds - plan.tail / FPS
    for cue, after in zip(plan.cues, plan.cues[1:] + [None]):
        limit = after.t0 if after else end
        cue.t1 = limit if limit - cue.t1 < 0.7 else cue.t1 + 0.3
    _breathe(plan.cues)
    return plan


def _breathe(cues: list[Cue]) -> None:
    """A caption nobody could read in time borrows a moment from its neighbours. Up to a sixth of a second goes unnoticed."""
    for k, cue in enumerate(cues):
        lack = min(0.7, max(0.5, 0.2 + 0.075 * length(cue.text))) - (cue.t1 - cue.t0)
        before, after = cues[k - 1] if k else None, cues[k + 1] if k + 1 < len(cues) else None
        if lack > 0 and after:
            give = min(lack, max(0.0, after.t0 - cue.t1) + float(np.clip(after.t1 - after.t0 - 0.62, 0, 0.16)))
            cue.t1 += give
            after.t0 = max(after.t0, cue.t1)
            lack -= give
        if lack > 0 and before and cue.t0 - before.t1 < 0.02:
            give = min(lack, float(np.clip(before.t1 - before.t0 - 0.62, 0, 0.16)))
            cue.t0 -= give
            before.t1 = min(before.t1, cue.t0)


def cut_sound(sound: np.ndarray, plan: Plan) -> np.ndarray:
    """The recording's sound in the order of the script, joined without clicks."""
    n = int(FADE * RATE)
    ramp = np.linspace(0, 1, n, dtype=np.float32)
    parts = []
    for piece in plan.pieces:
        part = sound[piece.src0 * SAMPLES_PER_FRAME : piece.src1 * SAMPLES_PER_FRAME]
        part = np.pad(part, (0, piece.frames * SAMPLES_PER_FRAME - len(part))).copy()
        if piece is plan.pieces[-1] and plan.tail:
            quiet = plan.tail * SAMPLES_PER_FRAME
            part[-quiet - n : -quiet] *= ramp[::-1]
            part[-quiet:] = 0
        part[:n] *= ramp
        part[-n:] *= ramp[::-1]
        parts.append(part)
    return np.concatenate(parts)


def srt(cues: list[Cue]) -> str:
    def clock(t: float) -> str:
        ms = int(round(t * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"

    return "\n".join(f"{k}\n{clock(c.t0)} --> {clock(c.t1)}\n{tidy(c.text.replace('*', ''))}\n" for k, c in enumerate(cues, 1))


def find(phrase: str, cues: list[Cue]) -> float | None:
    """The moment a phrase is spoken inside the given captions."""
    want = [u.lower() for u in units(phrase)]
    stream = [(u.lower(), t) for cue in cues for u, t in cue.units]
    for k in range(len(stream) - len(want) + 1):
        if want and [u for u, _ in stream[k : k + len(want)]] == want:
            return stream[k][1]
    return None
