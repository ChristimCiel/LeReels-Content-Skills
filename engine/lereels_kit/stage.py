# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Puts one frame together: background, speaker, effects behind and in front, captions, transitions, film texture."""

from __future__ import annotations

import hashlib
import math
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

import cv2
import numpy as np
import skia

from . import Problem, faces, grounds, layout, media, paint, person
from .captions import Caption
from .color import mix
from .cut import Plan
from .decor import decor
from .layers import Layer, World
from .looks import Look
from .media import FPS
from .paint import HEIGHT, WIDTH, Sheet, clamp, ease

PUNCH = 1.10  # how much closer the picture gets after a visible jump
Box = tuple[float, float, float, float]


# ---------------------------------------------------------------- shots: where the speaker is, and where there is room


@dataclass(frozen=True)
class Window:
    """Where the recording is shown. Sizes are pixels of the 1080 x 1920 screen."""

    x: float = 0
    y: float = 0
    w: float = WIDTH
    h: float = HEIGHT
    radius: float = 0
    turn: float = 0
    face: float = 0.41  # the middle of the face, as a share of the window's height
    close: float = 1.0  # extra zoom
    arch: bool = False
    cut: bool = False  # only the person, on the look's background
    show: bool = True
    caption: float = 1330
    zone: Box = (80, 1010, 920, 230)  # x, y, width, height that effects may fill
    beside: Box | None = None  # the place next to a small picture of the speaker, where a heading stands
    fitted: bool = False

    def fit(self, size: tuple[int, int]) -> Window:
        """Contain the entire recording without changing the slots for captions and effects."""
        if not self.show:
            return self
        w, h = size
        scale = min(self.w / w, self.h / h)
        return replace(self, x=self.x + (self.w - w * scale) / 2, y=self.y + (self.h - h * scale) / 2,
                       w=w * scale, h=h * scale, turn=0, radius=0, arch=False, cut=False, close=1, fitted=True)

    @property
    def full(self) -> bool:
        return self.show and not self.cut and self.w >= WIDTH and self.h >= HEIGHT


SHOTS = "full close wide card top bottom corner side cutout none".split()


def windows(look: Look, shot: str, flip: bool, has_picture: bool) -> Window:
    """The window for a shot in this look. `flip` mirrors it, so the same shot can come back differently."""
    r, frame, y = look.radius, look.raw.get("window", {}), float(look.raw["caption"].get("y", 1330))
    if not has_picture:
        shot = "none"
    if shot == "full":
        return Window(caption=y)
    if shot == "wide":
        return Window(caption=y, close=0.92)
    if shot == "close":
        return Window(caption=y + 30, close=1.22, face=0.42)
    if shot == "card":
        shape, tilt = frame.get("shape", "box"), float(frame.get("tilt", 0)) * (-1 if flip else 1)
        if shape == "arch":
            return Window(130, 330, 820, 1010, 410, 0, 0.47, 1.0, True, caption=1440, zone=(70, 130, 940, 190))
        if shape == "wide":
            return Window(50, 440, 980, 800, r, 0, 0.46, 1.0, caption=1360, zone=(70, 140, 940, 270))
        return Window(80, 330, 920, 1000, r, tilt if shape == "tilt" else 0, 0.45, 1.0, caption=1440, zone=(70, 130, 940, 180))
    if shot == "top":
        return Window(0, 0, WIDTH, 860, 0, 0, 0.50, 1.0, caption=955, zone=(70, 1060, 940, 560))
    if shot == "bottom":
        return Window(0, 880, WIDTH, 1040, 0, 0, 0.42, 1.0, caption=1440, zone=(70, 210, 940, 600))
    if shot == "corner":
        round_ = look.skin in ("sticker", "soft", "glass", "neon", "retro", "film")
        size = 330
        return Window(680 if not flip else 70, 150, size, size if round_ else 380, size / 2 if round_ else r, 0, 0.50, 1.12, caption=1440, zone=(70, 560, 940, 760), beside=(70 if not flip else 430, 180, 580, 330))
    if shot == "side":
        return Window(430 if not flip else 0, 0, 650, HEIGHT, 0, 0, 0.42, 1.0, caption=1400, zone=(30, 260, 380, 980) if not flip else (670, 260, 380, 980))
    if shot == "cutout":
        return Window(face=0.545, close=1.0, cut=True, caption=1420, zone=(70, 170, 940, 520))
    if shot == "none":
        return Window(show=False, caption=1400, zone=(70, 280, 940, 960))
    raise Problem(f"There is no shot `{shot}`. Known: {', '.join(SHOTS)}")


def _between(a: Window, b: Window, u: float) -> Window:
    if a == b or u >= 1:
        return b
    go = lambda name: getattr(a, name) + (getattr(b, name) - getattr(a, name)) * u  # noqa: E731
    return replace(b, **{n: go(n) for n in ("x", "y", "w", "h", "radius", "turn", "face", "close", "caption")})


# ---------------------------------------------------------------- grading


def _grade(name: str) -> tuple[np.ndarray | None, np.ndarray | None]:
    """A colour mood as a saturation matrix and one curve per channel."""
    sat, contrast, lift, gains, shadows = {
        "plain": (1.0, 1.0, 0.0, (1, 1, 1), (0, 0, 0)),
        "crisp": (1.08, 1.10, 0.0, (1, 1, 1), (0, 0, 0)),
        "punch": (1.24, 1.16, 0.0, (1, 1, 1), (0, 0, 0)),
        "bright": (1.10, 1.02, 0.03, (1.03, 1.03, 1.03), (4, 4, 4)),
        "warm": (1.04, 1.03, 0.01, (1.05, 1.0, 0.93), (3, 1, 0)),
        "cold": (0.95, 1.10, 0.0, (0.95, 1.0, 1.07), (0, 2, 8)),
        "teal": (1.02, 1.14, 0.0, (1.06, 1.0, 0.94), (-8, 4, 12)),
        "amber": (1.0, 1.05, 0.02, (1.05, 1.0, 0.91), (8, 3, -2)),
        "faded": (0.80, 0.92, 0.06, (1.02, 1.0, 0.97), (12, 10, 12)),
        "mono": (0.0, 1.18, 0.0, (1, 1, 1), (0, 0, 0)),
        "night": (0.92, 1.12, -0.03, (0.93, 0.98, 1.10), (0, 0, 14)),
        "violet": (1.0, 1.10, -0.02, (1.01, 0.965, 1.05), (8, 0, 18)),
    }.get(name, (1.0, 1.0, 0.0, (1, 1, 1), (0, 0, 0)))
    matrix = None
    if abs(sat - 1) > 0.01:
        grey = np.array([0.2126, 0.7152, 0.0722])
        matrix = (np.outer(np.ones(3), grey) * (1 - sat) + np.eye(3) * sat).astype(np.float32)
    x = np.linspace(0, 1, 256)
    curve = np.clip((x - 0.46) * contrast + 0.46 + lift, 0, 1)
    table = np.stack([np.clip(curve * gains[k] * 255 + shadows[k] * (1 - x) ** 2, 0, 255) for k in range(3)], axis=-1)
    flat = np.abs(table - np.linspace(0, 255, 256)[:, None]).max() < 1.5
    return matrix, None if flat else table.astype(np.uint8).reshape(256, 1, 3)


class Reel:
    """Reads frames of the working copy in any order."""

    strict = False

    def __init__(self, file: Path):
        self.reel, self.at = cv2.VideoCapture(str(file), cv2.CAP_FFMPEG), 0
        if not self.reel.isOpened():
            raise Problem(f"The working copy {file} is missing. Run `lereels listen` again.")
        self.last: np.ndarray | None = None
        self.shown = -1

    def frame(self, n: int) -> np.ndarray:
        if n == self.shown:
            return self.last
        if not 0 <= n - self.at <= 40:
            if not self.reel.set(cv2.CAP_PROP_POS_FRAMES, n) and self.strict:
                raise Problem(f"Cannot seek to B-roll frame {n}. Check the selected clip.")
            self.at = n
        while self.at < n:
            if not self.reel.grab() and self.strict:
                raise Problem(f"Cannot read B-roll frame {self.at}. Check the selected clip.")
            self.at += 1
        good, image = self.reel.read()
        self.at += 1
        if not good and self.strict:
            raise Problem(f"Cannot decode B-roll frame {n}. Check the selected clip.")
        if good:
            self.last = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        self.shown = n
        return self.last


class Cutaway(Reel):
    """Silent, scene-length insert from a local clip. The main recording supplies the sound."""

    strict = True

    def __init__(self, folder: Path, scene):
        name = scene.raw["broll"]
        if not isinstance(name, str) or Path(name).name != name or Path(name).suffix.lower() not in (".mp4", ".mov"):
            raise Problem("Use a local MP4 or MOV filename for broll.")
        path = folder / name
        if path.is_symlink() or not path.is_file():
            raise Problem(f"Provide a regular B-roll file in the project: {name}")
        with path.open("rb") as stream:
            if stream.read(8)[4:] not in (b"ftyp", b"moov", b"mdat", b"wide", b"free"):
                raise Problem(f"Expected an MP4 or MOV clip: {name}")
        start = scene.raw.get("broll_in", 0)
        if type(start) not in (int, float) or not math.isfinite(start) or start < 0:
            raise Problem("broll_in must be a non-negative time in seconds.")
        try:
            super().__init__(path)
        except Problem:
            raise Problem(f"Cannot open B-roll {name}. Provide a readable MP4 or MOV.") from None
        self.file = path
        self.rate = self.reel.get(cv2.CAP_PROP_FPS)
        info = media.probe(path)
        if not info.width:
            raise Problem(f"Expected a video track in {name}.")
        # A phone's average fps does not give the time of each frame. Share the
        # main video's upright SDR conversion across checks and render workers.
        if not self.rate.is_integer() or info.transfer != "sdr" or self.reel.get(cv2.CAP_PROP_ORIENTATION_META):
            self.reel.release()
            with path.open("rb") as stream:
                key = hashlib.file_digest(stream, "sha256").hexdigest()
            self.file = folder / ".work" / f"broll-{key}.mp4"
            if self.file.is_symlink():
                raise Problem("Use a local B-roll working copy without links.")
            if not self.file.exists():
                with tempfile.TemporaryDirectory(dir=self.file.parent) as temp:
                    copy = Path(temp) / "clip.mp4"
                    media.working_copy(path, copy, info)
                    copy.replace(self.file)
            super().__init__(self.file)
            self.rate = FPS
        self.contain = scene.raw.get("broll_fit", "contain") == "contain"
        self.start = start
        frames = self.reel.get(cv2.CAP_PROP_FRAME_COUNT)
        if not 0 < self.rate <= 1000 or not math.isfinite(frames) or (start + scene.t1 - scene.t0) * self.rate > frames + 1e-5:
            raise Problem(f"Choose a longer B-roll clip or an earlier in-point for scene {scene.index + 1}: {name}")

    def paint(self, frame: np.ndarray, seconds: float) -> None:
        picture = self.frame(math.floor((self.start + seconds) * self.rate + 1e-6))
        h, w = frame.shape[:2]
        rows, cols = picture.shape[:2]
        if self.contain:
            box = Window(w=w, h=h).fit((cols, rows))
            x, y = round(box.x), round(box.y)
            w, h = max(1, round(box.w)), max(1, round(box.h))
            frame[:] = (0, 0, 0, 255)
            frame = frame[y:y+h, x:x+w]
        else:
            scale = max(w / cols, h / rows)
            cw, ch = max(1, round(w / scale)), max(1, round(h / scale))
            x, y = (cols - cw) // 2, (rows - ch) // 2
            picture = picture[y:y+ch, x:x+cw]
        cv2.cvtColor(cv2.resize(picture, (w, h), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2RGBA, dst=frame)


class Still:
    """A photo in place of a video, for sound recordings."""

    def __init__(self, picture: np.ndarray):
        self.picture = picture

    def frame(self, n: int) -> np.ndarray:
        return self.picture


# ---------------------------------------------------------------- the stage


class Stage:
    """Everything needed to draw any frame of the finished video, at full size or smaller."""

    def __init__(self, take: dict, plan: Plan, board, look: Look, reel, level: np.ndarray, scale: float = 1.0):
        # Keep the selected type and colours. A quiet edit must not change a saved look for another version.
        self.quiet = board.raw.get("quiet", False)
        if self.quiet:
            caption = {**look.raw["caption"], "mode": "plain", "still": True}
            look = Look({**look.raw, "caption": caption, "ground": "flat", "texture": {}, "grade": "plain"})
        self.take, self.plan, self.board, self.look, self.reel, self.scale = take, plan, board, look, reel, scale
        self.cutaways = {}
        for scene in board.scenes:
            if "broll" in scene.raw:
                self.cutaways[scene.index] = Cutaway(board.folder, scene)
            elif any(key in scene.raw for key in ("broll_in", "broll_source", "broll_terms", "broll_fit")):
                raise Problem("Specify a B-roll clip for this scene.")
        self.cuts = bool(take.get("cut", True))  # the speaker can be cut out of the picture cleanly
        self.w, self.h = int(round(WIDTH * scale)), int(round(HEIGHT * scale))
        self.size = tuple(take["size"]) if reel else (WIDTH, HEIGHT)
        self.grow = min(2.0, WIDTH / self.size[0]) if reel and self.size[0] < 1000 and scale > 0.6 else 1.0  # small recordings are enlarged once, well
        self.size = (int(round(self.size[0] * self.grow)), int(round(self.size[1] * self.grow)))
        self.sheet = Sheet(self.w, self.h, scale)
        self.frame, self.canvas = self.sheet.pixels, self.sheet.canvas
        self.starts = [p.out0 for p in plan.pieces]
        self.matrix, self.curve = _grade(look["grade"])
        self.level = _voice(level)
        self.zooms, self.places = self._framing() if reel else ([], [])
        self._grounds: dict[tuple, np.ndarray] = {}
        self._memo: dict[tuple, object] = {}
        self._texture()
        self._old: tuple[int, np.ndarray] | None = None
        self.sharp = reel is not None and take["size"][0] < 1000
        self.room = layout.viewport(board.meter) if board.safe_area else None
        for k, scene in enumerate(board.scenes):
            scene.window = windows(look, scene.shot, scene.flip, reel is not None)
            if board.raw.get("framing") == "fit":
                scene.window = scene.window.fit(self.size)
            if self.room:
                window = scene.window
                scene.window = replace(window, zone=self.room.cut(window.zone),
                                       beside=self.room.cut(window.beside) if window.beside else None,
                                       caption=layout.caption_y(self.room, window.caption))
            scene.look = look.turned(scene.tone) if scene.tone and not scene.window.full else look
            scene.prepare(self.world(scene))
            if self.room:
                scene.placements = layout.compose(scene, self.room, self._env)
            plain_fit = scene.window.fitted and board.raw.get("rules") == "captions"
            scene.decor = []
            if not scene.window.full and not plain_fit and board.raw.get("decor", True):
                specs = decor(scene.look, scene, k + 1, len(board.scenes))
                # Discard the whole decorative strip if it repeats words or
                # icons off-canvas. Bare background patterns may bleed.
                if self.room and any({"text", "icon", "group", "image"} & spec.keys() for spec in specs):
                    specs = []
                extra = [Layer({**spec}, self.world(scene)) for spec in specs]
                for layer in extra:
                    layer.end = 1e9
                scene.decor = extra
            scene.back = any(layer.z == "back" for layer in scene.layers)
            scene.fixed_back = bool(self.room) and any(layer.z == "back" and layout.protected(layer) for layer in scene.layers)
        dress = {k: s.look for s in board.scenes for k in range(s.first, s.last + 1)}
        self.captions = [Caption(c, dress.get(k, look), k + 1) for k, c in enumerate(plan.cues)]

    # ------------------------------------------------------------ what effects may ask

    def world(self, scene) -> World:
        return World(
            look=scene.look,
            length=scene.t1 - scene.t0,
            when=scene.when,
            face=lambda t: self.face(scene, t),
            voice=lambda t: self.voice(scene.t0 + t),
            person=lambda t: self._cutting(scene, t),
            footage=lambda t: self._plain(scene, t),
            folder=self.board.folder,
            seed=scene.seed,
            cuts=self.cuts,
        )

    def voice(self, t: float) -> float:
        """How loud the speaker is at second t of the video, from 0 to 1."""
        return float(self.level[min(max(int(self.source_time(t) * 100), 0), len(self.level) - 1)])

    def source_time(self, t: float) -> float:
        n = min(max(int(t * FPS), 0), self.plan.frames - 1)
        piece = self.plan.pieces[int(np.searchsorted(self.starts, n, side="right")) - 1]
        return (piece.src0 + n - piece.out0) / FPS

    def face(self, scene, t: float) -> tuple[float, float, float]:
        """Middle and height of the face on the screen, t seconds into a scene."""
        if self.reel is None or not scene.window.show:
            return 540.0, 640.0, 420.0
        n = min(max(int((scene.t0 + t) * FPS), 0), self.plan.frames - 1)
        window, zoom = scene.window, self._zoom(scene, t, n)[0]
        x, y, cw, ch = self._crop(self._piece(n), window, zoom)
        fx, fy, tall = self.places[self._piece(n)]
        return window.x + (fx - x) / cw * window.w, window.y + (fy - y) / ch * window.h, tall / ch * window.h

    # ------------------------------------------------------------ framing

    def _framing(self) -> tuple[list[float], list[tuple[float, float, float]]]:
        """For every piece of the cut: how close the picture is, and where the face is in the recording."""
        w, h = self.size
        home = faces.usual(self.take["faces"]) or [0.36, 0.24, 0.28, 0.22]
        across = min(h, w * HEIGHT / WIDTH)
        near = float(np.clip(0.27 * across / max(home[3] * h, 1), 1.0, 1.4))  # someone far from the camera is brought closer
        zooms, places, zoom, since = [], [], 1.0, 0.0
        for piece in self.plan.pieces:
            here = faces.between(self.take["faces"], piece.src0, piece.src1) or home
            moved = max(abs(here[0] + here[2] / 2 - home[0] - home[2] / 2), abs(here[1] + here[3] / 2 - home[1] - home[3] / 2))
            x, y, fw, fh = here if moved > 0.07 else home
            if piece.jump and not self.quiet and piece.out0 / FPS - since > 1.8:  # a closer view hides the jump in the picture
                zoom, since = (PUNCH if zoom == 1.0 else 1.0), piece.out0 / FPS
            zooms.append(zoom * near)
            places.append(((x + fw / 2) * w, (y + fh / 2) * h, fh * h))
        return zooms, places

    def _piece(self, n: int) -> int:
        return int(np.searchsorted(self.starts, n, side="right")) - 1

    def _crop(self, piece: int, window: Window, zoom: float) -> Box:
        """The part of the recording to show: x, y, width, height."""
        w, h = self.size
        if window.fitted:
            return 0, 0, w, h
        aspect = window.w / window.h
        cw, ch = (w, w / aspect) if w / aspect <= h else (h * aspect, h)
        k = max(zoom * window.close, 1.0)
        cw, ch = cw / k, ch / k
        cx, cy, tall = self.places[piece]
        x = min(max(cx - cw / 2, 0), w - cw)
        if window.cut:  # the picture may slide down, because nothing but the person is shown
            return x, min(cy - ch * window.face, h - ch), cw, ch
        y = min(cy - ch * window.face, cy - tall * (0.98 if window.full else 0.86))  # room for the hair comes before everything else
        return x, min(max(y, 0), h - ch), cw, ch

    def _zoom(self, scene, t: float, n: int) -> tuple[float, float, float, float]:
        """Camera at a moment: zoom, sideways, upwards and turn."""
        zoom, dx, dy, turn = self.zooms[self._piece(n)] if self.zooms else 1.0, 0.0, 0.0, 0.0
        for m in scene.moves:
            u, kind = t - m["at"], m["move"]
            if u < 0:
                continue
            life, left = m.get("for", 99.0), m["at"] + m.get("for", 99.0) - t
            if kind == "punch":
                go = ease(m.get("ease", "snap"), u / m.get("speed", 0.16)) * (ease("out", left / 0.18) if left < 0.18 else 1.0)
                zoom *= 1 + (m.get("to", 1.18) - 1) * (go if left > 0 else 0)
            elif kind == "push":
                zoom *= m.get("from", 1.0) + (m.get("to", 1.10) - m.get("from", 1.0)) * clamp(u / min(life, scene.t1 - scene.t0 - m["at"] + 0.01))
            elif kind == "sway":
                k = m.get("much", 1.0)
                zoom *= 1 + 0.02 * k
                dx, dy, turn = dx + 11 * k * paint.noise(t * 0.7, 3), dy + 9 * k * paint.noise(t * 0.8, 8), turn + 0.6 * k * paint.noise(t * 0.5, 5)
            elif kind == "tilt":
                turn += m.get("to", 4) * ease("back", u / 0.3) * (1 if left > 0.2 else clamp(left / 0.2))
                zoom *= 1 + abs(m.get("to", 4)) * 0.013
        if scene.window is not None and not scene.window.full:  # a small window has no room for big steps
            base = self.zooms[self._piece(n)] if self.zooms else 1.0
            zoom = base * (1 + (zoom / base - 1) * 0.4)
        return zoom, dx, dy, turn

    # ------------------------------------------------------------ the recording

    def _source(self, scene, n: int) -> tuple[int, np.ndarray]:
        """The recording's frame for frame n of the video, graded."""
        n = min(n, self.plan.frames - self.plan.tail - 1)  # after the last word the picture rests
        t = n / FPS - scene.t0
        for m in scene.moves:
            if m["move"] == "freeze" and m["at"] <= t < m["at"] + m.get("for", 0.8):
                n = min(int(math.ceil((scene.t0 + m["at"]) * FPS)), self.plan.frames - 1)
        piece = self.plan.pieces[self._piece(n)]
        at = piece.src0 + n - piece.out0
        if ("source", at) not in self._memo:
            picture = self.reel.frame(at)
            if self.sharp:
                picture = cv2.addWeighted(picture, 1.45, cv2.GaussianBlur(picture, (5, 5), 1.4), -0.45, 0)
            if self.matrix is not None:
                picture = cv2.transform(picture, self.matrix)
            if self.curve is not None:
                picture = cv2.LUT(picture, self.curve)
            little = picture if max(picture.shape[:2]) < 1100 else cv2.resize(picture, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_LINEAR)
            if self.grow > 1:
                picture = cv2.resize(picture, self.size, interpolation=cv2.INTER_CUBIC)
            self._forget()
            self._memo["little", at] = little
            self._memo["source", at] = picture
        return at, self._memo["source", at]

    def _forget(self) -> None:
        self._memo = {}

    def _mask(self, at: int, picture: np.ndarray) -> np.ndarray:
        """Where the person is in the recording's frame, 0-255 on a smaller grid."""
        if ("mask", at) not in self._memo:
            little = self._memo["little", at]
            w, h = self.size
            k = 360 / min(w, h)
            size = (int(w * k), int(h * k))
            rough, face = person.rough(little) if self.cuts else None, self._seen(at)
            good = rough is not None and person.holds(rough, face) > 0.6  # in a single bad frame, a soft shape is better than a hole in the face
            self._memo["mask", at] = person.fine(little, rough, size) if good else person.bust(face, size)
        return self._memo["mask", at]

    def _seen(self, at: int) -> list[float]:
        """The face in the recording's frame, moving smoothly from one reading to the next."""
        found = self.take["faces"]
        k, u = at // faces.EVERY, at % faces.EVERY / faces.EVERY
        a = faces.between(found, at, at) or [0.36, 0.24, 0.28, 0.22]
        b = found[k + 1] if k + 1 < len(found) and found[k + 1] else a
        return [x + (y - x) * u for x, y in zip(a, b)]

    def _matrix(self, scene, window: Window, n: int, t: float, k: float) -> np.ndarray:
        """Screen (times k) to recording."""
        zoom, dx, dy, turn = (1.0, 0.0, 0.0, 0.0) if window.fitted else self._zoom(scene, t, n)
        x, y, cw, ch = self._crop(self._piece(n), window, zoom)
        s = cw / window.w
        cx, cy = window.x + window.w / 2 + dx, window.y + window.h / 2 + dy
        a = math.radians(window.turn + turn)
        c, d = math.cos(a) * s, math.sin(a) * s
        m = np.array([[c, d, x + cw / 2 - c * cx - d * cy], [-d, c, y + ch / 2 + d * cx - c * cy]])
        m[:, :2] /= k
        m[:, 2] += (m[:, :2].sum(axis=1) - np.array([1, 1])) / 2
        return m.astype(np.float32)

    @staticmethod
    def _warp(picture: np.ndarray, m: np.ndarray, size: tuple[int, int], border=cv2.BORDER_REPLICATE) -> np.ndarray:
        shrink = float(np.hypot(m[0, 0], m[1, 0]))
        while shrink > 1.7:
            picture = cv2.resize(picture, (picture.shape[1] // 2, picture.shape[0] // 2), interpolation=cv2.INTER_AREA)
            m, shrink = m / 2, shrink / 2
        return cv2.warpAffine(picture, m, size, flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=border)

    def _cutting(self, scene, t: float) -> tuple[np.ndarray, float] | None:
        """The person alone, as they stand on the screen: premultiplied RGBA at half size."""
        if self.reel is None or not scene.window.show:
            return None
        n = min(max(int(round((scene.t0 + t) * FPS)), 0), self.plan.frames - 1)
        at, picture = self._source(scene, n)
        key = ("cutting", at, n)
        if key not in self._memo:
            k, window = 0.5 * self.scale, self._window(scene, t)
            m = self._matrix(scene, window, n, t, k)
            size = (self.w // 2, self.h // 2)
            rgb = self._warp(picture, m, size)
            mask = self._mask(at, picture)
            grid = mask.shape[1] / picture.shape[1]
            alpha = cv2.warpAffine(mask, m * grid, size, flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=0)
            out = np.empty((*alpha.shape, 4), np.uint8)
            out[..., :3] = cv2.multiply(rgb, cv2.merge([alpha] * 3), scale=1 / 255)
            out[..., 3] = alpha
            self._memo[key] = out
        return self._memo[key], 0.5 * self.scale

    def _plain(self, scene, t: float) -> tuple[np.ndarray, float] | None:
        """The recording as a full screen would show it, at half size, for copies of it inside effects."""
        if self.reel is None:
            return None
        n = min(max(int(round((scene.t0 + t) * FPS)), 0), self.plan.frames - 1)
        at, picture = self._source(scene, n)
        key = ("plain", at, n)
        if key not in self._memo:
            m = self._matrix(scene, Window(), n, t, 0.5 * self.scale)
            self._memo[key] = cv2.cvtColor(self._warp(picture, m, (self.w // 2, self.h // 2)), cv2.COLOR_RGB2RGBA)
        return self._memo[key], 0.5 * self.scale

    # ------------------------------------------------------------ backgrounds and texture

    def _ground(self, scene, t: float) -> None:
        kind = scene.ground or self.look["ground"]
        key = (kind, scene.ground_seed, scene.tone)
        if key not in self._grounds:
            picture = None
            if kind == "blurred" and self.reel is not None:
                memo, self._memo = self._memo, {}
                picture = self._source(scene, int(scene.t0 * FPS))[1]
                self._memo = memo
            if len(self._grounds) > 3:
                self._grounds.pop(next(iter(self._grounds)))
            self._grounds[key] = grounds.paint_ground(scene.look, kind, scene.ground_seed, self.scale, picture)
        grounds.move(self._grounds[key], kind, 0 if self.quiet else scene.t0 * 0.3 + t, self.scale, self.frame, self.look["motion"].get("stepped", False))

    def _texture(self) -> None:
        spec, (w, h) = self.look.raw.get("texture", {}), (self.w, self.h)
        shade = np.ones((h, w), np.float32)
        if spec.get("vignette"):
            y, x = np.mgrid[0:h, 0:w].astype(np.float32)
            far = np.hypot((x / w - 0.5) * 1.25, (y / h - 0.46) * 1.15)
            shade *= 1 - spec["vignette"] * np.clip((far - 0.32) / 0.55, 0, 1) ** 1.6
        if spec.get("scan"):
            step = max(2, int(round(6 * self.scale)))
            shade[np.arange(h) % step < max(1, step // 3)] *= 1 - spec["scan"] * 2.2
        self.shade = None if shade.min() > 0.995 else cv2.merge([(shade * 255).astype(np.uint8)] * 3 + [np.full((h, w), 255, np.uint8)])
        self.grain = []
        if spec.get("grain"):
            dice = np.random.default_rng(7)
            for _ in range(5):
                n = dice.normal(0, spec["grain"] * 78, (h // 2 + 1, w // 2 + 1)).astype(np.float32)
                n = cv2.resize(n, (w, h), interpolation=cv2.INTER_LINEAR)
                up, down = np.clip(n, 0, 60).astype(np.uint8), np.clip(-n, 0, 60).astype(np.uint8)
                zero = np.zeros_like(up)
                self.grain.append((cv2.merge([up, up, up, zero]), cv2.merge([down, down, down, zero])))
        self.leak = None
        if spec.get("leak"):
            y, x = np.mgrid[0:64, 0:36].astype(np.float32)
            blob = np.exp(-(((x - 33) / 13) ** 2 + ((y - 14) / 26) ** 2)) + 0.6 * np.exp(-(((x - 2) / 9) ** 2 + ((y - 52) / 17) ** 2))
            tone = np.array(mix((255, 120, 40), self.look.colors["accent"], 0.3), np.float32)
            self.leak = np.dstack([np.clip(blob * tone[k] * spec["leak"], 0, 255) for k in range(3)] + [np.zeros_like(blob)]).astype(np.uint8)

    def _finish(self, n: int) -> None:
        frame = self.frame
        if self.leak is not None:
            drift = int(6 * math.sin(n / 47))
            cv2.add(frame, cv2.resize(np.roll(self.leak, drift, axis=0), (self.w, self.h), interpolation=cv2.INTER_LINEAR), dst=frame)
        if self.shade is not None:
            cv2.multiply(frame, self.shade, dst=frame, scale=1 / 255)
        if self.grain:
            up, down = self.grain[(n // 2 * 3) % 5]  # every second frame: looks like film and keeps the file small
            cv2.add(frame, up, dst=frame)
            cv2.subtract(frame, down, dst=frame)
        bars = self.look.raw.get("texture", {}).get("bars")
        if bars:
            tall = int(self.h * bars)
            frame[:tall, :, :3] = 0
            frame[-tall:, :, :3] = 0
        frame[..., 3] = 255

    # ------------------------------------------------------------ one frame

    def scene_at(self, t: float) -> int:
        k = int(np.searchsorted([s.t0 for s in self.board.scenes], t + 1e-6, side="right")) - 1
        return max(0, k)

    def draw(self, n: int) -> np.ndarray:
        """Frame n of the video as RGBA pixels. The same memory is used again for the next frame."""
        t = n / FPS
        k = self.scene_at(t)
        scene = self.board.scenes[k]
        inside = t - scene.t0
        self._scene(scene, n, inside)
        u = 1.0
        if k and scene.cut not in ("cut", "morph") and inside < CUTS[scene.cut][1]:
            u = (inside + 1 / FPS) / CUTS[scene.cut][1]
            new = self.frame.copy()
            old = self._before(k, n)
            if scene.fixed_back or self.board.scenes[k - 1].fixed_back:
                # Behind-subject lettering is already composited into these frames.
                cv2.addWeighted(old, 1 - clamp(u), new, clamp(u), 0, dst=self.frame)
            else:
                CUTS[scene.cut][0](self, old, new, clamp(u), scene)
        if not (u < 1 and self.board.scenes[k - 1].fixed_back):
            self._shake(scene, inside)
        self._write(t, scene, inside, u >= 0.5)
        self._finish(n)
        return self.frame

    def _before(self, k: int, n: int) -> np.ndarray:
        """The last picture of the scene before scene k, without its captions."""
        if self._old is None or self._old[0] != k:
            before = self.board.scenes[k - 1]
            last = max(int(math.ceil(self.board.scenes[k].t0 * FPS - 1e-6)) - 1, 0)
            memo, self._memo = self._memo, {}
            self._scene(before, last, last / FPS - before.t0)
            self._memo = memo
            self._old = (k, self.frame.copy())
        return self._old[1]

    def _window(self, scene, t: float) -> Window:
        k = self.board.scenes.index(scene) if not hasattr(scene, "index") else scene.index
        if scene.cut == "morph" and k and t < 0.42:
            before = self.board.scenes[k - 1].window
            if before.show and scene.window.show and before.cut == scene.window.cut:
                return _between(before, scene.window, ease("back" if self.look.motion["tempo"] < 1.15 else "expo", t / 0.42))
        return scene.window

    def _env(self, scene, t: float) -> dict:
        x, y, tall = self.face(scene, t)
        return {"T": t, "t": t, "p": 0.0, "i": 0.0, "n": 1.0, "a": self.voice(scene.t0 + t), "W": float(WIDTH), "H": float(HEIGHT), "pi": math.pi,
                "face_x": x, "face_y": y, "face_h": tall, "seed": float(scene.seed), "length": scene.t1 - scene.t0}  # fmt: skip

    def _layers(self, scene, t: float, z: str, env: dict) -> None:
        window = scene.window
        for layer in scene.layers:
            if layer.z == z and layer.alive(t):
                self.canvas.save()
                if layer.kind == "person" and window.show and not window.full and not window.cut:  # they stay inside their window
                    self.canvas.clipRect(skia.Rect.MakeXYWH(window.x, window.y, window.w, window.h))
                layout.draw(self.canvas, scene, layer, t, env)
                self.canvas.restore()

    def _scene(self, scene, n: int, t: float) -> None:
        window, frame, env = self._window(scene, t), self.frame, self._env(scene, t)
        if scene.index in self.cutaways:
            self.cutaways[scene.index].paint(frame, t)
            if not self.room:
                self._layers(scene, t, "front", env)
                self._layers(scene, t, "over", env)
            return
        if window.show and self.reel is not None:
            at, picture = self._source(scene, n)
        focus = next((m for m in scene.moves if m["move"] == "focus" and m["at"] <= t < m["at"] + m.get("for", 99)), None)
        if window.full:
            view = self._warp(picture, self._matrix(scene, window, n, t, self.scale), (self.w, self.h))
            if focus:
                k = ease("out", (t - focus["at"]) / 0.22)
                cv2.cvtColor(self._dim(view, focus, k), cv2.COLOR_RGB2RGBA, dst=frame)
            else:
                cv2.cvtColor(view, cv2.COLOR_RGB2RGBA, dst=frame)
            if scene.back and any(x.z == "back" and x.alive(t) for x in scene.layers) or focus:
                self._layers(scene, t, "back", env)
                self._person(view, scene, window, n, t, at, picture)
        else:
            self._ground(scene, t)
            for layer in scene.decor:
                if layer.start <= t:
                    self.canvas.save()
                    layer.draw(self.canvas, t, env)
                    self.canvas.restore()
            if not window.show or window.cut:
                self._layers(scene, t, "back", env)
            if window.show:
                (self._sticker if window.cut else self._framed)(scene, window, n, t, at, picture, env)
        if not self.room:
            self._layers(scene, t, "front", env)
            self._layers(scene, t, "over", env)

    def _dim(self, view: np.ndarray, focus: dict, k: float) -> np.ndarray:
        kind = focus.get("kind", "dark")
        if kind == "blur":
            small = cv2.GaussianBlur(cv2.resize(view, (self.w // 8, self.h // 8), interpolation=cv2.INTER_AREA), (0, 0), 3.2)
            other = cv2.convertScaleAbs(cv2.resize(small, (self.w, self.h), interpolation=cv2.INTER_LINEAR), alpha=0.82)
        elif kind == "mono":
            other = cv2.convertScaleAbs(cv2.cvtColor(cv2.cvtColor(view, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB), alpha=0.72)
        elif kind == "color":
            grey, tone = cv2.cvtColor(view, cv2.COLOR_RGB2GRAY), self.look.colors[focus.get("fill", "accent")]
            table = np.stack([np.linspace(c * 0.45, min(255, c * 1.12), 256) for c in tone], axis=-1).astype(np.uint8).reshape(256, 1, 3)
            other = cv2.LUT(cv2.merge([grey] * 3), table)
        else:
            other = cv2.convertScaleAbs(view, alpha=0.30)
        return cv2.addWeighted(view, 1 - k, other, k, 0) if k < 1 else other

    def _alpha(self, scene, window: Window, n: int, t: float, at: int, picture: np.ndarray) -> np.ndarray:
        mask = self._mask(at, picture)
        grid = mask.shape[1] / picture.shape[1]
        m = self._matrix(scene, window, n, t, self.scale) * grid
        return cv2.warpAffine(mask, m, (self.w, self.h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=0)

    def _blend(self, view: np.ndarray, alpha: np.ndarray) -> None:
        """Lay a picture (RGB) over the frame where alpha says so."""
        rows = np.flatnonzero(alpha.max(axis=1))
        if not len(rows):
            return
        a, b = int(rows[0]), int(rows[-1]) + 1
        part, over = self.frame[a:b], cv2.cvtColor(view[a:b], cv2.COLOR_RGB2RGBA)
        m = cv2.merge([alpha[a:b]] * 4)
        cv2.add(cv2.multiply(over, m, scale=1 / 255), cv2.multiply(part, cv2.bitwise_not(m), scale=1 / 255), dst=part)

    def _tint(self, rgb: tuple[int, int, int], alpha: np.ndarray, share: float = 1.0) -> None:
        """Lay one colour over the frame where alpha says so."""
        rows = np.flatnonzero(alpha.max(axis=1))
        if not len(rows):
            return
        a, b = int(rows[0]), int(rows[-1]) + 1
        ramp = np.arange(256, dtype=np.float32) * share
        table = np.stack([*(ramp * c / 255 for c in rgb), ramp], axis=-1).astype(np.uint8).reshape(256, 1, 4)
        over, part = cv2.LUT(cv2.merge([alpha[a:b]] * 4), table), self.frame[a:b]
        cv2.add(over, cv2.multiply(part, cv2.bitwise_not(cv2.merge([over[..., 3]] * 4)), scale=1 / 255), dst=part)

    def _person(self, view: np.ndarray, scene, window: Window, n: int, t: float, at: int, picture: np.ndarray) -> None:
        self._blend(view, self._alpha(scene, window, n, t, at, picture))

    def _sticker(self, scene, window: Window, n: int, t: float, at: int, picture: np.ndarray, env: dict) -> None:
        """The person alone on the background, with the outline this look likes."""
        alpha = self._alpha(scene, window, n, t, at, picture)
        skin, line = scene.look.skin, 0
        tone = {"sticker": "white", "comic": "black", "paper": "white", "neon": "accent", "retro": "card", "pixel": "ink"}.get(skin)
        if tone:
            line = {"sticker": 15, "comic": 11, "paper": 13, "neon": 7, "retro": 11, "pixel": 9}[skin]
            small = cv2.resize(alpha, (self.w // 2, self.h // 2), interpolation=cv2.INTER_AREA)
            r = max(1, int(round(line * self.scale / 2)))
            fat = cv2.dilate(small, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
            fat = cv2.resize(cv2.GaussianBlur(fat, (0, 0), 0.9), (self.w, self.h), interpolation=cv2.INTER_LINEAR)
            if skin == "neon":
                wide = cv2.resize(cv2.GaussianBlur(cv2.resize(fat, None, fx=0.25, fy=0.25), (0, 0), 7 * self.scale), (self.w, self.h))
                self._tint(scene.look.colors["accent"], wide, 0.8)
            self._tint(scene.look.colors[tone], fat)
        view = self._warp(picture, self._matrix(scene, window, n, t, self.scale), (self.w, self.h))
        self._blend(view, alpha)

    def _framed(self, scene, window: Window, n: int, t: float, at: int, picture: np.ndarray, env: dict) -> None:
        """The recording inside a window, with this look's frame around it. Effects marked `back` go between the two."""
        canvas, look = self.canvas, scene.look
        box = skia.Rect.MakeXYWH(window.x, window.y, window.w, window.h)
        shape = skia.Path()
        if window.arch:
            shape.addRoundRect(skia.Rect.MakeXYWH(window.x, window.y, window.w, window.h + window.radius), window.radius, window.radius)
            floor = skia.Path()
            floor.addRect(box)
            shape = skia.Op(shape, floor, skia.PathOp.kIntersect_PathOp)
        else:
            shape.addRoundRect(box, window.radius, window.radius)
        turn = skia.Matrix()
        turn.setRotate(window.turn, box.centerX(), box.centerY())
        shape.transform(turn)
        edge = window.w < WIDTH and window.h < HEIGHT
        if edge:
            self._frame_back(shape, look)
        mask = Sheet(self.w, self.h, self.scale)
        mask.canvas.drawPath(shape, skia.Paint(AntiAlias=True, Color=skia.ColorWHITE))
        alpha = cv2.extractChannel(mask.pixels, 3)
        self._blend(self._warp(picture, self._matrix(scene, window, n, t, self.scale), (self.w, self.h)), alpha)
        if scene.back and any(x.z == "back" and x.alive(t) for x in scene.layers):
            canvas.save()
            canvas.clipPath(shape, skia.ClipOp.kIntersect, True)
            self._layers(scene, t, "back", env)
            canvas.restore()
            own = self._alpha(scene, window, n, t, at, picture)
            self._blend(self._warp(picture, self._matrix(scene, window, n, t, self.scale), (self.w, self.h)), cv2.multiply(own, alpha, scale=1 / 255))
        if edge:
            line = {"comic": ("black", 11), "sticker": ("white", 16), "neon": ("accent", 6), "pixel": ("ink", 10), "hud": ("accent", 3), "paper": ("white", 22), "retro": ("card", 12), "glass": ("white", 4), "line": ("ink", 3)}.get(look.skin)
            if line:
                brush = skia.Paint(AntiAlias=True, Color=skia.ColorSetARGB(255, *look.colors[line[0]]), Style=skia.Paint.kStroke_Style, StrokeWidth=line[1])
                if look.skin == "neon":
                    soft = skia.Paint(brush)
                    soft.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14))
                    soft.setStrokeWidth(14)
                    canvas.drawPath(shape, soft)
                canvas.drawPath(shape, brush)

    def _frame_back(self, shape: skia.Path, look: Look) -> None:
        side = look["light"]
        if look.skin in ("comic", "pixel", "block", "retro") and look["shadow"] in ("hard", "soft"):
            tone = {"comic": "black", "pixel": "black", "block": "accent", "retro": "accent3"}[look.skin]
            self.canvas.save()
            self.canvas.translate(22 * side, 24)
            self.canvas.drawPath(shape, skia.Paint(AntiAlias=True, Color=skia.ColorSetARGB(255, *look.colors[tone])))
            self.canvas.restore()
        elif look.skin not in ("line", "hud"):
            soft = skia.Paint(AntiAlias=True, Color=skia.ColorSetARGB(95, 0, 0, 0), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 30))
            self.canvas.save()
            self.canvas.translate(0, 22)
            self.canvas.drawPath(shape, soft)
            self.canvas.restore()

    def _shake(self, scene, t: float) -> None:
        if scene.window.fitted or scene.fixed_back:
            return
        dx = dy = turn = 0.0
        for m in scene.moves:
            if m["move"] == "shake" and 0 <= t - m["at"] < m.get("for", 0.35):
                u = 1 - (t - m["at"]) / m.get("for", 0.35)
                f = math.floor((t - m["at"]) * FPS)
                dx += (paint.rand(f * 1.7 + 1) - 0.5) * 2 * m.get("much", 16) * u
                dy += (paint.rand(f * 2.3 + 5) - 0.5) * 2 * m.get("much", 16) * u
                turn += (paint.rand(f * 3.1 + 9) - 0.5) * 0.09 * m.get("much", 16) * u
        if dx or dy:
            m = cv2.getRotationMatrix2D((self.w / 2, self.h / 2), turn, 1.0)
            m[:, 2] += [dx * self.scale, dy * self.scale]
            self.frame[...] = cv2.warpAffine(self.frame, m, (self.w, self.h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

    # ------------------------------------------------------------ captions and the parts that stay

    def _write(self, t: float, scene, inside: float, settled: bool) -> None:
        if self.room:
            # Transitions and camera shake should move the footage, not the reading area.
            env = self._env(scene, inside)
            self._layers(scene, inside, "front", env)
            self._layers(scene, inside, "over", env)
        if settled and scene.captions and not any(a <= inside < b for a, b in scene.hush):
            cue = next((k for k, c in enumerate(self.plan.cues) if c.t0 <= t < c.t1), None)
            if cue is not None:
                window = scene.window
                y = scene.caption_y or window.caption
                flood = any(x.z == "over" and x.kind == "rect" and x.alive(inside) for x in scene.layers)
                over = (
                    scene.index in self.cutaways or flood or window.full or window.cut or scene.shot == "side"
                    or (window.show and window.x <= 0 and window.y <= y <= window.y + window.h and window.w >= 640)
                )
                split = scene.shot == "side" and window.show
                if self.room:
                    layout.caption(self.canvas, self.room, self.captions[cue], t, y, over, split)
                else:
                    self.captions[cue].draw(self.canvas, t, y, over, split=split)
        self._layers(scene, inside, "top", self._env(scene, inside))
        self._meter(t, scene.look)

    def _meter(self, t: float, look: Look) -> None:
        kind, share = self.board.meter, clamp(t / self.plan.seconds)
        if kind == "none":
            return
        flat = lambda name, a=1.0: skia.Paint(AntiAlias=True, Color=skia.ColorSetARGB(int(a * 255), *look.colors[name]))  # noqa: E731
        if kind in ("top", "bottom"):
            y = 0 if kind == "top" else HEIGHT - 12
            x, width = 0, WIDTH
            if self.room:
                y = layout.TOP if kind == "top" else layout.BOTTOM - 12
                x, width = self.room.left, self.room.width
            self.canvas.drawRect(skia.Rect.MakeXYWH(x, y, width, 12), flat("black", 0.35))
            self.canvas.drawRect(skia.Rect.MakeXYWH(x, y, width * share, 12), flat("spark"))
        else:
            marks = self.board.parts or [0.0]
            ends = [*marks[1:], self.plan.seconds]
            gap = min(10, (WIDTH - 160) / (2 * len(marks)))
            room = WIDTH - 160 - gap * (len(marks) - 1)
            x = 80.0
            y = layout.TOP if self.room else 96
            for a, b in zip(marks, ends):
                w = room * (b - a) / self.plan.seconds
                self.canvas.drawRoundRect(skia.Rect.MakeXYWH(x, y, w, 9), 5, 5, flat("white", 0.38))
                done = w * clamp((t - a) / max(b - a, 0.01))
                if done > 3:
                    self.canvas.drawRoundRect(skia.Rect.MakeXYWH(x, y, done, 9), 5, 5, flat("spark"))
                x += w + gap


def _voice(level: np.ndarray) -> np.ndarray:
    """Loudness in decibels, every hundredth of a second, as 0 (silent) to 1 (loud)."""
    low, high = np.percentile(level, 15), np.percentile(level, 96)
    out = np.clip((level - low) / max(high - low, 6), 0, 1)
    kernel = np.hanning(9)
    return np.convolve(out, kernel / kernel.sum(), mode="same").astype(np.float32)


# ---------------------------------------------------------------- transitions: (function, seconds)


def _slide(stage: Stage, picture: np.ndarray, dx: float, dy: float, zoom: float = 1.0) -> np.ndarray:
    m = np.float32([[zoom, 0, dx + stage.w * (1 - zoom) / 2], [0, zoom, dy + stage.h * (1 - zoom) / 2]])
    return cv2.warpAffine(picture, m, (stage.w, stage.h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def _whip(stage, old, new, u, scene):
    side = -1 if scene.flip else 1
    v = ease("inout", u)
    if u < 0.5:
        out = _slide(stage, old, side * -v * 1.1 * stage.w, 0)
    else:
        out = _slide(stage, new, side * (1 - v) * 1.1 * stage.w, 0)
    k = int(stage.w * 0.20 * math.sin(math.pi * u)) | 1
    stage.frame[...] = cv2.blur(out, (max(k, 1), 1))


def _push(stage, old, new, u, scene):
    v, up = ease("expo", u), scene.seed % 3 == 0
    side = -1 if scene.flip else 1
    if up:
        d = int(round(v * stage.h))
        stage.frame[: stage.h - d], stage.frame[stage.h - d :] = old[d:], new[:d]
    else:
        d = int(round(v * stage.w))
        if side > 0:
            stage.frame[:, : stage.w - d], stage.frame[:, stage.w - d :] = old[:, d:], new[:, :d]
        else:
            stage.frame[:, d:], stage.frame[:, :d] = old[:, : stage.w - d], new[:, stage.w - d :]


def _zoom_cut(stage, old, new, u, scene):
    if u < 0.45:
        k = u / 0.45
        out = _slide(stage, old, 0, 0, 1 + 0.55 * k * k)
        sigma = 1 + 9 * k
    else:
        k = (1 - u) / 0.55
        out = _slide(stage, new, 0, 0, 1 + 0.35 * k * k)
        sigma = 1 + 8 * k * k
    small = cv2.resize(out, (stage.w // 4, stage.h // 4), interpolation=cv2.INTER_AREA)
    soft = cv2.resize(cv2.GaussianBlur(small, (0, 0), sigma * stage.scale), (stage.w, stage.h), interpolation=cv2.INTER_LINEAR)
    stage.frame[...] = cv2.addWeighted(out, 0.35, soft, 0.65, 0)


def _flash(stage, old, new, u, scene):
    a = (1 - ease("out", u)) * 0.9
    tone = mix(stage.look.colors["white"], stage.look.colors["accent"], 0.18)
    flat = np.empty_like(new)
    flat[:] = (*tone, 255)
    stage.frame[...] = cv2.addWeighted(new, 1 - a, flat, a, 0)


def _reveal(stage, old, new, shape: skia.Path, edges: list[tuple[skia.Path, str]]):
    """New picture inside the shape, old one outside, coloured edges on top."""
    mask = Sheet(stage.w, stage.h, stage.scale)
    mask.canvas.drawPath(shape, skia.Paint(AntiAlias=True, Color=skia.ColorWHITE))
    stage.frame[...] = old
    stage._blend(cv2.cvtColor(new, cv2.COLOR_RGBA2RGB), cv2.extractChannel(mask.pixels, 3))
    for edge, tone in edges:
        stage.canvas.drawPath(edge, skia.Paint(AntiAlias=True, Color=skia.ColorSetARGB(255, *stage.look.colors[tone])))


def _poly(points) -> skia.Path:
    path = skia.Path()
    path.addPoly([skia.Point(*p) for p in points], True)
    return path


def _wipe(stage, old, new, u, scene):
    v, lean = ease("inout", u), [0, 340, -340][scene.seed % 3]
    x = -700 + v * (WIDTH + 1400)
    strip = lambda a, b: _poly([(a + lean / 2, -20), (b + lean / 2, -20), (b - lean / 2, HEIGHT + 20), (a - lean / 2, HEIGHT + 20)])  # noqa: E731
    _reveal(stage, old, new, strip(-3000, x), [(strip(x, x + 90), "accent"), (strip(x + 90, x + 130), "accent2")])


def _blocks(stage, old, new, u, scene):
    """Coloured bars run across the screen, and the new picture is behind them."""
    stage.frame[...] = old if u < 0.5 else new
    tones, rows = ["accent", "accent2", "accent3"], 5
    for j in range(rows):
        shift = clamp((u * 1.5 - j * 0.09) / 1.05)
        x0 = -WIDTH * 1.15 + ease("inout", shift) * WIDTH * 2.35
        if j % 2 != int(scene.flip):
            x0 = WIDTH - x0 - WIDTH * 1.15
        stage.canvas.drawRect(skia.Rect.MakeXYWH(x0, j * HEIGHT / rows - 1, WIDTH * 1.15, HEIGHT / rows + 2), skia.Paint(Color=skia.ColorSetARGB(255, *stage.look.colors[tones[j % 3]])))


def _iris(stage, old, new, u, scene):
    x, y, _ = stage.face(scene, 0.0)
    r, circle = ease("inout", u) * 2300, lambda q: skia.Path.Circle(x, y, max(q, 0.1))  # noqa: E731
    ring = lambda a, b: skia.Op(circle(b), circle(a), skia.PathOp.kDifference_PathOp)  # noqa: E731
    _reveal(stage, old, new, circle(r - 90), [(ring(r - 90, r - 30), "accent2"), (ring(r - 30, r + 40), "accent")])


def _glitch(stage, old, new, u, scene):
    out, f = (old if u < 0.4 else new).copy(), int(u * 9)
    for j in range(9):
        y0, tall = int(paint.rand(f * 7 + j) * stage.h), int((0.02 + 0.09 * paint.rand(f * 3 + j * 5)) * stage.h)
        d = int((paint.rand(f * 11 + j * 2) - 0.5) * 0.34 * stage.w * (1 - abs(2 * u - 1) * 0.5))
        out[y0 : y0 + tall] = np.roll(out[y0 : y0 + tall], d, axis=1)
    d = int(stage.w * 0.016 * (1 - u)) + 1
    out[..., 0], out[..., 2] = np.roll(out[..., 0], d, axis=1), np.roll(out[..., 2], -d, axis=1)
    stage.frame[...] = out


def _ink(stage, old, new, u, scene):
    """The new picture bleeds through like ink on paper."""
    key = ("ink", scene.seed)
    if key not in stage._grounds:
        dice = np.random.default_rng(scene.seed)
        total = sum(cv2.resize(dice.random((3 * 2**k, 2 * 2**k), np.float32), (stage.w // 4, stage.h // 4), interpolation=cv2.INTER_CUBIC) / 1.8**k for k in range(5))
        total = (total - total.min()) / (total.max() - total.min())
        stage._grounds[key] = cv2.resize(total, (stage.w, stage.h), interpolation=cv2.INTER_LINEAR)
    noise, level = stage._grounds[key], ease("inout", u) * 1.16 - 0.08
    alpha = np.clip((level - noise) * (255 / 0.05), 0, 255).astype(np.uint8)
    edge = np.clip(255 - np.abs(level - noise - 0.0) * (255 / 0.05), 0, 255).astype(np.uint8)
    stage.frame[...] = old
    stage._blend(cv2.cvtColor(new, cv2.COLOR_RGBA2RGB), alpha)
    stage._tint(stage.look.colors["accent"], edge, 0.8)


def _dip(stage, old, new, u, scene):
    if u < 0.4:
        stage.frame[...] = cv2.convertScaleAbs(old, alpha=1 - u / 0.4)
    else:
        stage.frame[...] = cv2.convertScaleAbs(new, alpha=(u - 0.4) / 0.6)


def _leak(stage, old, new, u, scene):
    out, a = cv2.addWeighted(old, 1 - ease("inout", u), new, ease("inout", u), 0), math.sin(math.pi * u)
    y, x = np.mgrid[0:48, 0:27].astype(np.float32)
    blob = np.exp(-(((x - 27 * u * 1.3) / 11) ** 2 + ((y - 20) / 26) ** 2)) * a
    glow = np.dstack([np.clip(blob * c * 1.15, 0, 255) for c in (255, 150, 62)] + [np.zeros_like(blob)]).astype(np.uint8)
    stage.frame[...] = cv2.add(out, cv2.resize(glow, (stage.w, stage.h), interpolation=cv2.INTER_CUBIC))


def _mosaic(stage, old, new, u, scene):
    source, k = (old, u / 0.5) if u < 0.5 else (new, (1 - u) / 0.5)
    side = max(1, int(ease("inout", k) * 90 * stage.scale))
    small = cv2.resize(source, (max(1, stage.w // side), max(1, stage.h // side)), interpolation=cv2.INTER_AREA)
    stage.frame[...] = cv2.resize(small, (stage.w, stage.h), interpolation=cv2.INTER_NEAREST)


def _drop(stage, old, new, u, scene):
    """The new picture falls onto the old one like a print on a table."""
    v = ease("bounce", u)
    zoom, dy, turn = 1.0, -(1 - v) * stage.h * 1.1, (1 - ease("out", u)) * (-9 if scene.flip else 9)
    m = cv2.getRotationMatrix2D((stage.w / 2, stage.h / 2), turn, zoom)
    m[1, 2] += dy
    dark = cv2.convertScaleAbs(old, alpha=1 - 0.5 * v)
    alpha = cv2.warpAffine(np.full((stage.h, stage.w), 255, np.uint8), m, (stage.w, stage.h), flags=cv2.INTER_LINEAR)
    stage.frame[...] = dark
    stage.frame[..., 3] = 255
    stage._blend(cv2.cvtColor(cv2.warpAffine(new, m, (stage.w, stage.h), flags=cv2.INTER_LINEAR), cv2.COLOR_RGBA2RGB), alpha)


def _page(stage, old, new, u, scene):
    d = int(round(ease("inout", u) * stage.w))
    stage.frame[...] = new
    if d < stage.w:
        stage.frame[:, : stage.w - d] = old[:, d:]
        reach = int(70 * stage.scale)
        a, b = stage.w - d, min(stage.w, stage.w - d + reach)
        if b > a:
            fall = np.linspace(0.45, 1.0, reach, dtype=np.float32)[: b - a][None, :, None]
            stage.frame[:, a:b, :3] = (stage.frame[:, a:b, :3] * fall).astype(np.uint8)


CUTS: dict[str, tuple[Callable | None, float]] = {
    "cut": (None, 0.0), "morph": (None, 0.0), "whip": (_whip, 0.27), "push": (_push, 0.40), "zoom": (_zoom_cut, 0.27), "flash": (_flash, 0.22), "wipe": (_wipe, 0.40), "blocks": (_blocks, 0.45), "iris": (_iris, 0.42),
    "glitch": (_glitch, 0.27), "ink": (_ink, 0.45), "dip": (_dip, 0.45), "leak": (_leak, 0.5), "mosaic": (_mosaic, 0.36), "drop": (_drop, 0.55), "page": (_page, 0.42),
}  # fmt: skip
# The sound that belongs to each of them.
CUT_SOUNDS = {"whip": "whoosh", "push": "swish", "zoom": "whoosh", "flash": "shutter", "wipe": "swish", "blocks": "whoosh", "iris": "swish", "glitch": "glitch", "ink": "air", "dip": "boom", "leak": "air", "mosaic": "blip", "drop": "thud", "page": "paper"}  # fmt: skip
