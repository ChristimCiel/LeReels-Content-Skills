# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""The folder of one video: what the person sees on top, the working files in .work."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import platform
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from . import Problem, __version__, faces, listen, media, person, script
from .board import Board, load, review, spoken_words
from .color import hues
from .cut import Plan, Voice, build
from .languages import ENERGIES
from .looks import Look, draw_look, draw_several
from .receipt import Item, Recording, corrected, trace
from .script import Review
from .stage import Reel, Stage, Still
from .text import joined
from .versions import Version, _state


class Project(Version):
    """The folder of one recording. A further video made from the same recording has a name and files of its own."""

    def __init__(self, folder: str | Path, name: str | None = None):
        super().__init__(folder, name)
        self.picture = self.work / "picture.mp4"
        self.photo = self.work / "photo.png"
        self.sound = self.work / "sound.npy"

    @classmethod
    def open(cls, folder: str | Path, name: str | None = None) -> Project:
        project = cls(folder, name)
        if not project.take_file.is_file():
            raise Problem(f"{folder} is not a LeReels project. Start one with `lereels listen <recording>`.")
        with project.lock():
            project.observe()
        return project

    def take(self) -> dict:
        return json.loads(self.take_file.read_text("utf-8"))

    def level(self) -> np.ndarray:
        return listen.loudness(np.load(self.sound, mmap_mode="r"), media.RATE)

    def reel(self):
        """The moving picture, a photo that stands in for it, or nothing."""
        if self.picture.is_file():
            return Reel(self.picture)
        if self.photo.is_file():
            photo = cv2.imread(str(self.photo))
            if photo is None:
                raise Problem("Cannot read the working portrait. Restore the project from a complete backup.")
            return Still(cv2.cvtColor(photo, cv2.COLOR_BGR2RGB))
        return None

    # ------------------------------------------------------------ looks

    def seed(self) -> int:
        """A number that belongs to this recording on this computer, so two people never start from the same place."""
        print_ = hashlib.sha256(np.load(self.sound)[:: media.RATE // 50].tobytes() + own_mark() + (self.name or "").encode()).digest()
        return int.from_bytes(print_[:4], "big")

    def hues(self, take: dict) -> list:
        reel = self.reel()
        if reel is None:
            return []
        seconds = take["seconds"]
        spots = [0.1, 0.35, 0.6, 0.85] if isinstance(reel, Reel) else [0.0]
        pictures, found = [], []
        for u in spots:
            n = int(seconds * u * media.FPS)
            pictures.append(cv2.resize(reel.frame(n), (180, 320), interpolation=cv2.INTER_AREA))
            found.append(faces.between(take["faces"], n, n + 30))
        return hues(pictures, found)

    def draw_looks(self, count: int, feel: str | None, again: int = 0) -> list[dict]:
        """New looks for this recording, none of them like the ones this person used lately."""
        take, own = self.take(), kept(self)
        return draw_several(self.seed() + again * 7919, count, self.hues(take), [*recent(self.folder.parent), *([own["direction"]] if own else [])], feel)


def own_mark() -> bytes:
    """What tells this computer from every other one. `lereels setup` writes it."""
    mark = media.home() / "id"
    if not mark.is_file():
        try:
            media.home().mkdir(parents=True, exist_ok=True)
            mark.write_text(os.urandom(8).hex())
        except OSError:  # an app that only lets a command write into the folder it works in
            return platform.node().encode()
    return mark.read_bytes()


def kept_file(project: Project) -> Path:
    """The look a person wants to be known by. It comes first when they choose, and `--look mine` takes it."""
    return project.work / "saved-look.json"


def kept(project: Project) -> dict | None:
    try:
        return json.loads(kept_file(project).read_text("utf-8"))
    except (OSError, ValueError):
        return None


def _diary() -> Path:
    return media.home() / "history.json"


def recent(beside: Path | None = None) -> list[str]:
    """The directions of the last videos: from the diary, and from the videos in the same folder, because not every app
    lets the engine write a diary."""
    try:
        found = json.loads(_diary().read_text("utf-8"))["directions"][-4:]
    except (OSError, ValueError, KeyError):
        found = []
    for file in sorted(beside.glob("*.reel/look.json"), key=lambda p: p.stat().st_mtime)[-4:] if beside else []:
        try:
            found.append(json.loads(file.read_text("utf-8"))["direction"])
        except (OSError, ValueError, KeyError):
            continue
    return found


def remember(direction: str) -> None:
    try:
        known = json.loads(_diary().read_text("utf-8"))["directions"]
    except (OSError, ValueError, KeyError):
        known = []
    if not known or known[-1] != direction:
        with contextlib.suppress(OSError):
            _diary().write_text(json.dumps({"directions": [*known, direction][-20:]}), "utf-8")


# ---------------------------------------------------------------- reading a recording


def recording_digest(path: Path) -> str:
    """Identify a local take without storing its path or sharing a fingerprint."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def start(recording: str | Path | list[str], folder: str | Path | None, terms: list[str], language: str, photo: str | None = None, say=print) -> Project:
    """Check one recording, then prepare its working copy, words, faces and first script together."""
    from . import preflight

    recording = preflight.primary(recording)
    target = Path(folder).expanduser() if folder else recording.with_suffix(".reel")
    info = preflight.inspect(recording, target, photo)
    original = _state([recording])
    digest = recording_digest(recording)
    clock, filmed = time.time(), info.width > 0
    clear = media.read_sound(recording, 16_000)
    if language == "auto":
        language = listen.language_of(clear, 16_000)
    else:
        listen.need_models(language)
    with preflight.staging(target) as staged:
        project = Project(staged)
        project.work.mkdir(parents=True, exist_ok=False)
        with ThreadPoolExecutor(1) as beside:  # the picture is prepared while the words are recognised
            picture = beside.submit(media.working_copy, recording, project.picture, info) if filmed else None
            sound = media.read_sound(recording)
            np.save(project.sound, sound)
            words, notes = listen.transcribe(clear, 16_000, language)
            voice = Voice(listen.loudness(sound, media.RATE), words)
            for i, word in enumerate(words):
                word["b"] = round(voice.end(i), 3)
            lines, text = script.draft(words, notes, terms)
            if picture:
                picture.result()
        size, found = (media.working_size(info), None) if filmed else ((0, 0), [])
        if filmed:
            found = faces.find(project.picture, size)
        elif photo:
            size, found = _portrait(Path(photo).expanduser(), project.photo)
        if _state([recording]) != original:
            raise Problem("The recording changed while listening. Choose a stable local file and listen again.")
        take = {
            "recording_sha256": digest,
            "kit": __version__,
            "recording": recording.name,
            "seconds": round(len(sound) / media.RATE, 3),
            "size": size,
            "language": language,
            "terms": terms,
            "words": words,
            "notes": notes,
            "lines": lines,
            "faces": found,
            "cut": _cuts_out(project, found),
        }
        project.take_file.write_text(json.dumps(take, ensure_ascii=False), "utf-8")
        project.script.write_text(text, "utf-8")
    kind = ", HDR turned into ordinary colour" if info.transfer != "sdr" else ""
    what = f"{info.width}x{info.height} video" if filmed else "sound" + (" with a photo of the speaker" if photo else "")
    say(f"Read {info.seconds:.0f} s of {what} in {time.time() - clock:.0f} s{kind}: {len(words)} words in {listen.SPOKEN[language]}, {len(lines)} lines")
    return Project(target)


def _cuts_out(project: Project, found: list) -> bool:
    """Whether words and colours can stand behind the speaker, judged from a few moments of the recording."""
    reel, seen = project.reel(), [k for k, face in enumerate(found) if face]
    if reel is None or not seen:
        return False
    spots = sorted({seen[round(j * (len(seen) - 1) / 7)] for j in range(8)})
    return person.clean([reel.frame(k * media.FPS) for k in spots], [found[k] for k in spots])


def _portrait(photo: Path, out: Path) -> tuple[tuple[int, int], list]:
    """A photo of the speaker for a sound recording, cut to the shape of the screen around the face."""
    picture = cv2.imread(str(photo))
    if picture is None:
        raise Problem(f"The photo {photo} cannot be read. Use a JPG or PNG file.")
    h, w = picture.shape[:2]
    face = faces.biggest(picture) or [0.36, 0.24, 0.28, 0.22]
    cw = min(w, h * 9 / 16)
    ch = cw * 16 / 9
    x, y = min(max((face[0] + face[2] / 2) * w - cw / 2, 0), w - cw), min(max((face[1] + face[3] / 2) * h - ch * 0.42, 0), h - ch)
    part = cv2.resize(picture[int(y) : int(y + ch), int(x) : int(x + cw)], (1080, 1920), interpolation=cv2.INTER_AREA if cw > 1080 else cv2.INTER_CUBIC)
    cv2.imwrite(str(out), part)
    return (1080, 1920), [faces.biggest(part)]


# ---------------------------------------------------------------- opening it again


@dataclass
class Opened:
    project: Project
    take: dict
    plan: Plan
    look: Look
    board: Board
    stage: Stage
    review: Review
    lines: list


def cut_script(project: Project, take: dict, file: Path, pace: str, tail: float) -> tuple[list, Review, Plan]:
    if not file.is_file():
        more = f". Copy the lines for the video “{project.name}” from script.txt into it" if project.name and file == project.script else ""
        raise Problem(f"There is no script at {file}{more}")
    lines, found = script.read(file.read_text("utf-8"), take)
    return lines, found, build(lines, take, project.level(), pace, found, tail)


def timing(raw):
    """Use one timing policy for rendering, review and subtitle export, including existing boards."""
    energy = ENERGIES.get(str(raw.get("energy")), raw.get("energy"))
    pace = raw.get("pace", "tight" if energy == "high" else "normal")
    tail = raw.get("tail", 1.2 if raw.get("scenes") and raw.get("rules") != "captions" else 0.0)
    return pace, float(tail)


def open_stage(job, raw_board: dict | None = None, raw_look: dict | None = None) -> Opened:
    """Script + look + storyboard -> everything the renderer needs, with all complaints collected."""
    project = Project.open(job.folder, job.name)
    take = project.take()
    raw = raw_board if raw_board is not None else load(Path(job.board) if job.board else project.board)
    project.active_board = raw
    if raw_look is None:
        file = Path(job.look) if job.look else project.look
        if job.look and not file.is_file():
            raise Problem(f"There is no look at {file}. Check --look or use the project's own look.")
        raw_look = json.loads(file.read_text("utf-8")) if file.is_file() else draw_look(project.seed(), None, project.hues(take), recent())
    pace, tail = timing(raw)
    lines, found, plan = cut_script(project, take, Path(job.script) if job.script else project.script, job.pace or pace, tail)
    if not plan.cues:
        raise Problem("No caption matches the recording: " + "; ".join(found.stop[:3]))
    raw_look = {**raw_look, "words": _key_words(plan)}
    look, reel = Look(raw_look), project.reel()
    if reel is None and any(take.get("size", ())):
        raise Problem("The picture is missing. Restore the complete project including the .work folder.")
    board = Board(raw, plan.cues, plan.seconds, look, project.folder, reel is not None)
    stage = Stage(take, plan, board, look, reel, project.level(), job.scale)
    project.unchanged()
    return Opened(project, take, plan, look, board, stage, found, lines)


def judge(opened: Opened) -> Review:
    """Script and storyboard together: what must be fixed, what must be asked, and advice."""
    heard = joined([w["t"] for w in opened.take["words"]]) + " " + " ".join(n["alt"] for n in opened.take["notes"])
    # A glossary helps with spelling. It is not approval for new screen text.
    more = review(opened.board, opened.stage, heard + " " + spoken_words(opened.plan.cues), opened.board.raw.get("confirmed", []))
    both = Review(opened.review.stop + more.stop, opened.review.ask + more.ask, opened.review.tips + more.tips)
    return both


def account(opened: Opened) -> tuple[list[Item], list[str]]:
    """The receipt: every text on the screen with its place in the recording, and the captions that correct what was heard."""
    known = opened.board.raw.get("confirmed", [])
    return trace(opened.board, Recording(opened.take, opened.lines, opened.board.tongue), known), corrected(opened.lines, opened.take)


def _key_words(plan: Plan) -> list[str]:
    """Whole words for the background: the emphasised captions first. A figure there would look like a mistake once another one is said."""
    from .languages import spoken_in
    from .plan import key_word

    found = [c for c in plan.cues if "*" in c.text] + plan.cues
    dull = spoken_in(" ".join(c.text for c in plan.cues)).dull
    return list(dict.fromkeys(w for w in (key_word([c]) for c in found[:24]) if 1.5 <= script.length(w) <= 5 and w.lower() not in dull and not any(ch.isdigit() for ch in w)))[:8]
