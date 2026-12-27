# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""From a stage to files: the video, its sound, the cover, and the sheets people choose from."""

from __future__ import annotations

import math
import multiprocessing
import os
import random
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import skia

from . import Problem, __version__, faces, media, paint, sounds
from .board import ENERGY
from .color import contrast
from .cut import Plan, cut_sound
from .layers import spoken
from .media import FPS, RATE
from .paint import HEIGHT, WIDTH, Type
from .stage import CUT_SOUNDS, Stage

VOICE = "highpass=f=70,acompressor=threshold=0.09:ratio=2.6:attack=12:release=160:knee=5"
NAME = "LeReels"  # stands on the receipt. A fork gives itself a name of its own
LOUD = -14.0  # what Instagram, TikTok and YouTube play back without turning it down


@dataclass(frozen=True)
class Job:
    """What a helper process needs to build the same stage again."""

    folder: str
    script: str | None
    board: str | None
    look: str | None
    pace: str | None
    scale: float
    name: str | None = None


def _draw_part(job: Job, first: int, last: int, out: str, quick: bool, threads: int) -> np.ndarray:
    from .project import open_stage

    cv2.setNumThreads(1)
    stage = open_stage(job).stage
    step, light = max(1, round(40 * job.scale)), []
    with media.Writer(out, (stage.w, stage.h), quick, threads) as writer:
        for n in range(first, last):
            frame = stage.draw(n)
            light.append(frame[step // 2 :: step, step // 2 :: step, :3].copy())
            writer.add(cv2.cvtColor(frame, cv2.COLOR_RGBA2RGB))
    return np.stack(light)


def _room() -> int:
    """How many helpers fit into this computer's memory: each needs well under one gigabyte with its FFmpeg."""
    try:
        return max(1, int(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30 / 1.2))
    except (AttributeError, OSError, ValueError):
        return 4


def video(job: Job, stage: Stage, sound: np.ndarray, out: Path, work: Path, quick: bool = False) -> np.ndarray:
    """Write the finished video. Several processes draw parts of it at the same time.
    Returns how bright every frame is on a coarse grid, to check for flashing."""
    frames, cores = stage.plan.frames, os.cpu_count() or 2
    helpers = max(1, min(cores, 6, _room(), math.ceil(frames / 90)))
    starts = [round(s.t0 * FPS) for s in stage.board.scenes]
    edges = [0]
    for k in range(1, helpers):  # split where a scene begins, near an even share
        want = frames * k / helpers
        near = min(starts, key=lambda s: abs(s - want))
        edges.append(near if edges[-1] < near < frames and abs(near - want) < frames / helpers / 3 else int(want))
    edges.append(frames)
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        parts = [Path(tmp) / f"{k}.mp4" for k in range(helpers)]
        tasks = [(job, a, b, str(p), quick, max(1, cores // helpers)) for a, b, p in zip(edges, edges[1:], parts)]
        if helpers == 1:
            seen = [_draw_part(*tasks[0])]
        else:
            with multiprocessing.get_context("spawn").Pool(helpers) as pool:
                seen = pool.starmap(_draw_part, tasks)
        wav = Path(tmp) / "sound.wav"
        gain = soundtrack(stage, sound, wav)
        media.join(parts, wav, gain, out, f"Made with LeReels Content Skills {__version__}")
    colour = np.concatenate(seen).astype(np.float32) / 255
    line = np.where(colour <= 0.04045, colour / 12.92, ((colour + 0.055) / 1.055) ** 2.4)
    return line @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def hits(stage: Stage) -> list[sounds.Hit]:
    """Every sound of the video: those of the effects and those of the cuts, cleaned up."""
    found = []
    for scene in stage.board.scenes:
        found += scene.hits
        name = CUT_SOUNDS.get(scene.cut)
        if name and scene.index:
            found.append(sounds.Hit(name, max(0.0, scene.t0 - (0.08 if name in ("whoosh", "swish", "air") else 0.0)), 0.8))
    room = {"high": 0.13, "normal": 0.22, "calm": 0.6}[stage.board.energy]
    return sounds.tidy(found, stage.plan.seconds, room)


def soundtrack(stage: Stage, sound: np.ndarray, wav: Path) -> float:
    """Voice, effects and music as one file. Returns the gain that brings it to the loudness platforms expect."""
    voice = media.filtered(cut_sound(sound, stage.plan), VOICE)
    kit = stage.look["sounds"]
    share = float(stage.board.raw.get("sound", ENERGY[stage.board.energy]["sound"]))
    track = sounds.mix(voice, hits(stage), kit["kit"], int(kit["seed"]), share)
    if stage.board.music:
        file = Path(stage.board.music).expanduser()
        track = sounds.add_music(track, voice, file if file.is_absolute() else stage.board.folder / file)
    media.write_wav(wav, track)
    gain = 0.0
    for _ in range(4):  # the limiter takes a little back, so measure behind it
        loud, _peak = media.measure_loudness(wav, media.finish(gain))
        if not np.isfinite(loud) or abs(LOUD - loud) < 0.2:
            break
        gain = float(np.clip(gain + LOUD - loud, -20, 30))
    return gain


# ---------------------------------------------------------------- stills


def _beats(spec, scene) -> list[float]:
    """The moments, tied to spoken words, at which something changes inside an effect."""
    found = []
    if isinstance(spec, dict):
        for key, value in spec.items():
            found += _beats([[value, 0]] if key == "at" else value, scene)
    elif isinstance(spec, list):
        for value in spec:
            if isinstance(value, list) and len(value) in (2, 3) and isinstance(value[0], str):
                words, shift = spoken(value[0])
                t = scene.when(words) if words else None
                found += [] if t is None else [t + shift]
            found += _beats(value, scene)
    return found


def ready(scene) -> float:
    """The moment at which a scene shows everything it has."""
    life = scene.t1 - scene.t0
    beats = [b for e in scene.raw.get("effects", []) if "made" in e for b in _beats(e["layers"], scene) if b < life - 0.3]
    marks = [min(x.start + 0.8, x.end - 0.1) for x in scene.layers if x.end - x.start > 0.35] + [b + 0.4 for b in beats] or [life * 0.55]
    best = max(marks, key=lambda t: (sum(x.start + 0.3 <= t <= x.end - 0.05 for x in scene.layers) + sum(b < t for b in set(beats)), -abs(t - life * 0.6)))
    return scene.t0 + min(max(best, min(0.6, life * 0.7)), max(life - 0.08, 0))


def still(stage: Stage, t: float) -> np.ndarray:
    return stage.draw(min(max(int(t * FPS), 0), stage.plan.frames - 1)).copy()


def view(stage: Stage, scene) -> np.ndarray:
    """A still of a scene for a sheet: everything is there, and the recording is not blown out or dark at that moment."""
    best = ready(scene)
    if stage.reel is None or not scene.window.show:
        return still(stage, best)
    bright = lambda t: float(stage._source(scene, min(int(t * FPS), stage.plan.frames - 1))[1][::16, ::16].mean())  # noqa: E731
    if not hasattr(stage, "usual"):
        ends = stage.plan.seconds - stage.plan.tail / FPS
        stage.usual = max(float(np.median([bright(ends * u) for u in (0.12, 0.3, 0.5, 0.7, 0.88)])), 1.0)
    for step in (0, 0.25, -0.25, 0.5, -0.5, 0.8, -0.8, 1.2, -1.2):
        t = best + step
        if scene.t0 + 0.25 <= t < scene.t1 - 0.04 and 0.75 < bright(t) / stage.usual < 1.22:
            return still(stage, t)
    return still(stage, best)


def cover(stage: Stage, out: Path) -> None:
    """A picture for the profile page: the hook with everything on it, and the eyes open."""
    scene = stage.board.scenes[0]
    around, best = ready(scene), None
    if stage.reel is not None and scene.window.show:
        for n in range(int(around * FPS), int(min(scene.t1 - 0.1, around + 1.4) * FPS), 4):
            frame = stage._source(scene, n)[1]
            found = faces.biggest(cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))
            if found:
                x, y, w, h = (int(v * s) for v, s in zip(found, (frame.shape[1], frame.shape[0]) * 2))
                eyes = cv2.cvtColor(frame[max(0, y + h // 5) : y + h // 2, max(0, x) : x + w], cv2.COLOR_RGB2GRAY)
                sharp = float(cv2.Laplacian(cv2.resize(eyes, (120, 40)), cv2.CV_32F).var()) if eyes.size else 0.0
                best = max(best or (0.0, around), (sharp, n / FPS))
    picture = still(stage, best[1] if best else around)
    cv2.imwrite(str(out), cv2.cvtColor(picture, cv2.COLOR_RGBA2BGR), [cv2.IMWRITE_JPEG_QUALITY, 93])


class _Page:
    """A light sheet with small pictures and notes."""

    def __init__(self, wide: int, tall: int, tone=(246, 246, 248)):
        self.sheet = paint.Sheet(wide, tall)
        self.canvas = self.sheet.canvas
        self.canvas.drawColor(skia.ColorSetRGB(*tone))

    @staticmethod
    def style(size: float, bold: bool = False) -> Type:
        return Type("sans" if bold else "note", "SpaceGrotesk", size, 0, 0.01)

    def text(self, words: str, x: float, y: float, size: float, tone=(40, 44, 54), bold: bool = False, room: float = 0) -> float:
        """Write a line, shortened to the room it has. Returns where it ends."""
        style = self.style(size, bold)
        if room and paint.width(words, style) > room:
            while words and paint.width(words + "…", style) > room:
                words = words[:-1]
            words = words.rstrip(" ,、") + "…"
        for g in paint.line(words, style)[0]:
            self.canvas.drawString(g.text, x + g.x, y - g.shift, g.font, skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(*tone)))
        return x + paint.width(words, style)

    def picture(self, pixels: np.ndarray, x: float, y: float, wide: int, tall: int, round_: float = 12) -> None:
        small = cv2.resize(pixels, (wide, tall), interpolation=cv2.INTER_AREA)
        self.canvas.save()
        self.canvas.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, wide, tall), round_, round_), skia.ClipOp.kIntersect, True)
        self.canvas.drawImage(paint.image(small), x, y)
        self.canvas.restore()

    def box(self, x, y, w, h, tone, r=6, a=255) -> None:
        self.canvas.drawRoundRect(skia.Rect.MakeXYWH(x, y, w, h), r, r, skia.Paint(AntiAlias=True, Color=skia.ColorSetARGB(a, *tone)))

    def save(self, out: Path) -> None:
        cv2.imwrite(str(out), cv2.cvtColor(self.sheet.pixels, cv2.COLOR_RGBA2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])


_TONES = {"hook": (255, 77, 77), "setup": (150, 156, 170), "point": (62, 124, 255), "proof": (20, 164, 148), "turn": (255, 153, 0), "rehook": (240, 80, 180), "payoff": (150, 90, 240), "closing": (32, 180, 90)}


def clock(t: float) -> str:
    t = round(t, 1)
    return f"{int(t // 60)}:{t % 60:04.1f}"


def storyboard(stage: Stage, out: Path) -> list[str]:
    """One picture of the whole plan: every scene, what it is for, what happens in it, and where the sounds are."""
    board, wide, tall, gap = stage.board, 252, 448, 22
    columns = 6 if len(board.scenes) > 12 else max(4, math.ceil(len(board.scenes) / 2))
    rows = math.ceil(len(board.scenes) / columns)
    cell, head, foot = tall + 130, 86, 116
    page = _Page(columns * (wide + gap) + gap, head + rows * cell + foot)
    tongue = board.tongue
    page.text(tongue.title.format(scenes=len(board.scenes), seconds=stage.plan.seconds, look=tongue.looks[stage.look["direction"]][0], energy=tongue.energies[board.energy]), gap, 54, 32, bold=True)
    notes, short = [], stage.plan.seconds < 60
    for k, scene in enumerate(board.scenes):
        x, y = gap + (k % columns) * (wide + gap), head + (k // columns) * cell
        page.picture(view(stage, scene), x, y, wide, tall)
        tone = _TONES[scene.role]
        when = tongue.span.format(a=f"{scene.t0:.1f}", b=f"{scene.t1:.1f}") if short else f"{clock(scene.t0)}–{clock(scene.t1)}"
        end = page.text(f"{k + 1} {tongue.roles[scene.role]}", x + 18, y + tall + 34, 24, tone, True)
        page.text(when, end + 10, y + tall + 33, 17, (110, 116, 128), room=x + wide - end - 6)
        used = [tongue.effects.get(e.get("use", ""), "") or f"★{e.get('made', '')}" for e in scene.raw.get("effects", [])]
        whole = tongue.joiner.join(u.replace(" ", "\u00a0") for u in used) or tongue.only  # a name stays in one row
        lines = _wrap(whole, page.style(19), wide - 20)[:2]
        for j, line in enumerate(lines):
            page.text(line.replace("\u00a0", " "), x + 18, y + tall + 62 + 24 * j, 19, room=wide - 20)
        page.box(x, y + tall + 10, 8, 56 + 24 * len(lines), tone, 4)
        said = " ".join(c.text.replace("*", "") for c in scene.cues)
        page.text(said, x + 18, y + tall + 62 + 24 * len(lines), 17, (120, 126, 138), room=wide - 20)
        notes.append(f"{k + 1} {tongue.roles[scene.role]} {clock(scene.t0)}-{clock(scene.t1)} {scene.shot}: {tongue.joiner.join(used) or '-'}")
    y, room = head + rows * cell + 26, page.sheet.pixels.shape[1] - 2 * gap
    for scene in board.scenes:
        page.box(gap + room * scene.t0 / stage.plan.seconds, y, max(2, room * (scene.t1 - scene.t0) / stage.plan.seconds - 3), 30, _TONES[scene.role], 5)
    for hit in hits(stage):
        if hit.name != "key":
            page.box(gap + room * hit.at / stage.plan.seconds, y + 38, 3, 16, (90, 96, 110), 1)
    page.text(tongue.legend, gap, y + 80, 19, (110, 116, 128), room=room)
    page.save(out)
    return notes


def strip(stage: Stage, first: float, last: float, out: Path, count: int = 10) -> None:
    """The same stretch as a row of stills, to see how something moves."""
    wide, tall, gap, columns = 288, 512, 12, 5
    rows = math.ceil(count / columns)
    page = _Page(columns * (wide + gap) + gap, rows * (tall + 40) + gap, (32, 33, 38))
    for k in range(count):
        t = first + (last - first) * (k + 0.5) / count
        x, y = gap + (k % columns) * (wide + gap), gap + (k // columns) * (tall + 40)
        page.picture(still(stage, t), x, y, wide, tall, 6)
        page.text(f"{t:.2f} s", x + 4, y + tall + 26, 20, (220, 222, 230))
    page.save(out)


def looks_sheet(stages: list[Stage], out: Path, names: str = "ABCDEFGH", own: bool = False) -> None:
    """Several looks on the person's own recording, to choose from. With `own`, the first one is the look they kept."""
    wide, tall, gap, rows = 300, 533, 24, 3
    top = 148
    page = _Page(len(stages) * (wide + gap) + gap, top + rows * (tall + 14) + 10)
    for k, stage in enumerate(stages):
        x, scenes = gap + k * (wide + gap), stage.board.scenes
        page.box(x, 26, 52, 52, stage.look.colors["accent"], 12)
        page.text(names[k], x + 14, 65, 38, stage.look.colors["onaccent"], True)
        label, about = stage.board.tongue.looks[stage.look["direction"]]
        page.text(stage.board.tongue.own if own and k == 0 else label, x + 66, 64, 34, bold=True)
        for j, row in enumerate(_wrap(about, page.style(19), wide)[:2]):
            page.text(row, x, 104 + j * 26, 19, (100, 106, 120), room=wide)
        picks = _varied(scenes, rows)
        for j, scene in enumerate(picks):
            page.picture(view(stage, scene), x, top + j * (tall + 14), wide, tall, 10)
    page.save(out)


def receipt(stage: Stage, items: list, changed: list[str], out: Path) -> None:
    """Everything that stands on the screen as a till receipt: what was said, and when, and what was not."""
    tongue, colors, wide, edge, pad = stage.board.tongue, stage.look.colors, 1000, 70, 54
    labels, grey, ink, white = tongue.receipt, (112, 112, 120), (24, 24, 28), (255, 255, 255)
    left, right, tab = edge + pad, wide - edge - pad, edge + pad + 48
    mono = lambda size, bold=False: Type("sans" if bold else "note", "JetBrainsMono", size, 0.022 if bold else 0)  # noqa: E731
    airy = lambda words: words.replace(" ", "  ")  # a till prints every character equally wide, also a space  # noqa: E731
    split = lambda words, size, room, bold=False: [r.strip() for r in _wrap(airy(words), mono(size, bold), room)]  # noqa: E731
    lines: list[tuple] = []  # what is drawn at which height, once the length of the paper is known
    y = 158.0

    def put(words: str, size: float, x: float = left, tone=ink, bold: bool = False, side: float = 0.0) -> None:
        words = airy(words) if "  " not in words else words
        lines.append(("text", words, mono(size, bold), tone, x - side * paint.width(words, mono(size, bold)), y))

    def rule() -> None:
        nonlocal y
        lines.append(("rule", y - 12))
        y += 50

    put(labels["title"], 68, wide / 2, bold=True, side=0.5)
    y += 58
    for row in split(labels["about"], 27, right - left - 40):
        put(row, 27, wide / 2, grey, side=0.5)
        y += 38
    y += 10
    rule()
    for kind in ("said", "confirmed", "new"):
        mine = [x for x in items if x.kind == kind]
        if not mine and kind == "confirmed":
            continue
        tone = white if kind == "new" else ink
        if kind == "new":
            lines.append(("band", y - 39))
        put(labels[kind], 32, tone=tone, bold=True)
        put(str(len(mine)), 32, right, tone, True, 1.0)
        y += 58
        if kind == "new" and mine:
            put(labels["read"], 26, tone=grey)
            y += 52
        if not mine:
            put(labels["none"], 32, tab, grey)
            y += 60
        for x in mine:
            when = clock(x.when)[:-2] if x.when is not None else ""
            put(str(x.scene), 24, tone=grey)
            if kind == "said":
                put(when, 32, right, side=1.0)
            rows = split(x.text, 36, right - tab - (130 if kind == "said" else 0), True)
            quote = labels["quote"].format(x.quote) if x.quote and (kind != "said" or _bare(x.quote) != _bare(x.text)) else ""
            beside = tab + paint.width(rows[0], mono(36, True)) + 28
            if kind == "said" and quote and len(rows) == 1 and beside + paint.width(airy(quote), mono(24)) < right - 130:
                put(quote, 24, beside, grey)
                quote = ""
            for row in rows:
                put(row, 36, tab, bold=True)
                y += 44
            if quote:
                close = "" if kind == "said" else f"{labels['close']} {when} "
                for row in split(close + quote, 24, right - tab)[:2]:
                    put(row, 24, tab, grey)
                    y += 33
            y += 21 if quote or kind != "said" else 13
        y += 6
        rule()
    put(f"{labels['captions']} {len(stage.plan.cues)}", 32, bold=True)
    put(labels["changed"].format(n=len(changed)) if changed else labels["as said"], 26, right, grey, side=1.0)
    y += 48
    shown = changed if len(changed) < 10 else [*changed[:8], labels["more"].format(n=len(changed) - 8)]
    for change in shown:
        put(change, 26, tab, grey)
        y += 36
    y += 6
    rule()
    for row in split(labels["foot"], 22, right - left):
        put(row, 22, wide / 2, grey, side=0.5)
        y += 31
    bars_, low = y + 14, y + 176
    y = bars_ + 104
    put(NAME, 22, wide / 2, side=0.5)
    back = next((colors[k] for k in ("accent", "accent2") if contrast(colors[k], white) > 1.7), ink)
    page = _Page(wide, int(low + 50), back)
    teeth = 43
    step = (wide - 2 * edge) / teeth
    paper = skia.Path()
    paper.moveTo(edge, 62)
    for k in range(teeth):
        paper.lineTo(edge + step * (k + 0.5), 50)
        paper.lineTo(edge + step * (k + 1), 62)
    for k in range(teeth, 0, -1):
        paper.lineTo(edge + step * k, low - 12)
        paper.lineTo(edge + step * (k - 0.5), low)
    paper.lineTo(edge, low - 12)
    paper.close()
    page.canvas.drawPath(paper, skia.Paint(AntiAlias=True, Color=skia.ColorSetARGB(90, 0, 0, 0), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14)))
    page.canvas.drawPath(paper, skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(253, 252, 248)))
    for kind, *what in lines:
        if kind == "rule":
            for k in range(int((right - left + 9) / 18)):
                page.box(left + k * 18, what[0], 9, 3, (186, 184, 180), 0)
        elif kind == "band":
            page.box(left - 18, what[0], right - left + 36, 56, ink, 6)
        else:
            words, style, tone, x, at = what
            for g in paint.line(words, style)[0]:
                page.canvas.drawString(g.text, x + g.x, at - g.shift, g.font, skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(*tone)))
    dice, x = random.Random(" ".join(i.text for i in items)), wide / 2 - 190.0
    while x < wide / 2 + 184:  # the bars mean nothing, but the same video always gets the same ones
        bar = dice.choice((3, 3, 6, 9))
        page.box(x, bars_, bar, 66, ink, 0)
        x += bar + dice.choice((3, 5, 8))
    page.save(out)


def _bare(text: str) -> str:
    return re.sub(r"[^\w]", "", text).lower()


def _wrap(text: str, style: Type, room: float) -> list[str]:
    """Rows that fit into a width, broken after a mark or between words."""
    rows = [""]
    for part in text.replace("，", "，|").replace("、", "、|").replace(" ", " |").split("|"):
        if paint.width((rows[-1] + part).rstrip(), style) > room and rows[-1]:
            rows.append("")
        rows[-1] += part
    return [r.rstrip() for r in rows]


def _varied(scenes: list, count: int) -> list:
    """The hook, and the scenes that differ most from it."""
    found = [scenes[0]]
    rest = scenes[1:]
    while rest and len(found) < count:
        best = max(rest, key=lambda s: (all(s.shot != f.shot for f in found), len(s.layers) > 1, -s.index))
        found.append(best)
        rest.remove(best)
    return found


__all__ = ["Job", "video", "storyboard", "strip", "looks_sheet", "cover", "soundtrack", "hits", "still", "ready", "WIDTH", "HEIGHT", "RATE", "Plan", "Problem"]
