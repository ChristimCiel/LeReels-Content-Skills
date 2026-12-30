# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""The storyboard: which part of the script is which scene, what happens in it, and whether it holds an audience."""

from __future__ import annotations

import itertools
import json
import random
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from . import Problem, effects, layout, paint
from .cut import Cue, find
from .grounds import KINDS
from .languages import ENERGIES, spoken_in
from .layers import Layer, World
from .looks import Look
from .paint import HEIGHT, WIDTH
from .receipt import shown, written
from .script import Review, length, two_rows
from .sounds import LEVEL, Hit
from .text import CJK, amounts, han_names, mostly_english, names, places, simplified_left, units

ROLES = ("hook", "setup", "point", "proof", "turn", "rehook", "payoff", "closing")
# What the person asked for at the start. `change` is the longest time without anything new on the screen.
ENERGY = {
    "high": dict(change=2.8, rehook=13.0, sound=1.15, scene=(1.5, 3.6), own=2, kinds=7),
    "normal": dict(change=4.5, rehook=17.0, sound=0.80, scene=(2.4, 5.2), own=2, kinds=5),
    "calm": dict(change=8.0, rehook=24.0, sound=0.45, scene=(3.6, 7.5), own=1, kinds=3),
}
LOWEST = 1520.0  # below this line the apps put their own buttons and texts


@dataclass
class Scene:
    """One scene, in seconds of the finished video."""

    index: int
    first: int  # captions it covers
    last: int
    t0: float
    t1: float
    role: str
    shot: str
    cut: str
    raw: dict
    seed: int
    flip: bool = False
    ground: str = ""
    ground_seed: int = 1
    captions: bool = True
    caption_y: float = 0.0
    tone: str = ""  # accent, accent2, accent3 or ink: the scene stands on that colour
    look: Look | None = None  # the video's look, or its turned version
    window: object = None
    layers: list[Layer] = field(default_factory=list)
    moves: list[dict] = field(default_factory=list)
    hits: list[Hit] = field(default_factory=list)
    hush: list[list[float]] = field(default_factory=list)  # stretches without captions, because the words stand elsewhere
    back: bool = False
    fixed_back: bool = False
    decor: list[Layer] = field(default_factory=list)
    placements: dict[int, layout.Placement] = field(default_factory=dict)
    cues: list[Cue] = field(default_factory=list)
    board: object = None
    doing: str = ""  # the effect that is being built, for messages

    def when(self, phrase: str) -> float | None:
        """Seconds from the start of the scene until a phrase is spoken in it."""
        t = find(phrase.replace("*", ""), self.cues)
        return None if t is None else max(0.0, t - self.t0)

    def prepare(self, world: World) -> None:
        """Turn the wished-for effects into layers, camera moves and sounds. Where nobody chose a place for the
        captions, they move down until they are clear of the chin, also while the camera comes closer."""
        self._build(world)
        window = self.window
        if self.captions and window.show and (window.full or window.cut) and not self.raw.get("caption_y"):
            size = float(world.look.raw["caption"].get("size", 108))
            faces_ = [world.face((self.t1 - self.t0) * u) for u in (0.1, 0.35, 0.6, 0.85, 0.98)]
            low = min(max(mid + 0.5 * tall for _, mid, tall in faces_) + size * 0.62 - 8, LOWEST)
            if low > (self.caption_y or window.caption) + 4:
                self.caption_y = low
                self._build(world)
        if self.board.safe_area:
            y = self.caption_y or window.caption
            self.caption_y = layout.caption_y(layout.viewport(self.board.meter), y)
            if self.caption_y != y:
                self._build(world)

    def _build(self, world: World) -> None:
        self.doing = ""
        try:
            self._make(world)
        except Problem as e:
            raise e if str(e).startswith("scene ") else Problem(f"scene {self.index + 1}{self.doing}: {e}") from None
        except (TypeError, AttributeError, ValueError, KeyError, IndexError, ArithmeticError) as e:
            raise Problem(f"scene {self.index + 1}{self.doing}: a value is of the wrong kind ({type(e).__name__}: {str(e)[:120]}). See `lereels effects NAME` or skills/effects/references/layers.md") from None

    def _make(self, world: World) -> None:
        window, board = self.window, self.board
        self.layers, self.moves, self.hits, self.hush = [], [], [], []
        stage = effects.Scene(
            look=world.look, length=self.t1 - self.t0, when=self.when, zone=window.zone, face=world.face(min(0.3, self.t1 - self.t0)), full=window.full or window.cut, shown=window.show,
            caption_y=self.caption_y or window.caption, seed=self.seed, goal=board.goal, hook=board.hook, dice=random.Random(self.seed), cut=window.cut, beside=window.beside, cuts=world.cuts, tongue=board.tongue, safe_area=board.safe_area,
        )  # fmt: skip
        if window.cut:  # the person alone leaves the upper part free, but words there stand on the plain background
            stage.full = False
            x, y, w, h = window.zone
            stage.zone = (x, y, w, min(max(stage.top - y - 26, 260), h))
        made, wishes = [], self.raw.get("effects", [])
        stage.headed = any(isinstance(w, dict) and w.get("heading") for w in wishes)
        for k, wish in enumerate(wishes):
            self.doing = f", {str(wish.get('use') or wish.get('made'))[:30]}" if isinstance(wish, dict) else ""
            stage.seed = self.seed + k * 3
            stage.alone = not any(isinstance(w, dict) and w.get("use", "") not in effects.CAMERA | effects.PERSON | {"burst", "wave", "ticker"} for w in wishes if w is not wish)
            stage.leaves = isinstance(wish, dict) and "until" in wish
            made.append(self._one(wish, stage))
        for one in made:
            for m in one.get("moves", []):
                if m.get("move") not in ("punch", "push", "shake", "sway", "tilt", "focus", "freeze"):
                    raise Problem(f"scene {self.index + 1}: a move is punch, push, shake, sway, tilt, focus or freeze, not {m.get('move')}")
                self.moves.append({**{k: v for k, v in m.items() if v is not None}, **{k: float(m[k]) for k in ("for", "to", "from", "much") if m.get(k) is not None}, "at": stage.time(m.get("at", 0))})
        for k, one in enumerate(made):
            if one.get("captions") is False:
                self.captions = False
            for spec in one.get("layers", []):
                self.layers.append(Layer(spec, world))
                self.layers[-1].owner = k
            self.hush += [[stage.time(a), stage.time(b)] for a, b in one.get("hush", [])]
            self.layers.sort(key=lambda x: "person" in x.spec and x.z == "front", reverse=True)  # words stay on top of a cut-out speaker
            for name, at, *gain in one.get("sounds", []):
                if name not in LEVEL:
                    raise Problem(f"scene {self.index + 1}: there is no sound `{name}`. Known: {', '.join(LEVEL)}")
                self.hits.append(Hit(name, self.t0 + stage.time(at), float(gain[0]) if gain else 1.0))

        for wish in wishes:  # large words that are being said at that moment need no caption saying them again
            if wish.get("use") in ("title", "closing") and isinstance(wish.get("text"), str):
                button = f"|{wish.get('ask') or board.tongue.asks[board.goal]}" if wish["use"] == "closing" else ""
                shown, start = _bare_words(wish["text"] + button), stage.time(wish.get("at", 0))
                self.hush += [[c.t0 - self.t0, c.t1 - self.t0] for c in self.cues if len(_bare_words(c.text)) > 2 and _bare_words(c.text) in shown and c.t0 - self.t0 > start - 0.4]

    def _one(self, wish: dict, stage) -> dict:
        where = f"scene {self.index + 1}"
        if not isinstance(wish, dict):
            raise Problem(f'{where}: an effect is {{"use": "name", ...}} or {{"made": "a name of its own", "layers": [...]}}')
        if any("<LR:" in text for text in written(wish)):
            raise Problem(f"{where}: replace effect placeholders with words from this recording before previewing.")
        if "confirmed" in wish and not isinstance(wish["confirmed"], bool):
            raise Problem(f"{where}: use a boolean for an effect's confirmed field.")
        if "use" in wish:
            name = wish["use"]
            if name not in effects.EFFECTS:
                raise Problem(f"{where}: there is no effect `{name}`. Known: {', '.join(effects.EFFECTS)}")
            if name in effects.PERSON and not stage.shown:
                raise Problem(f"{where}: `{name}` needs the speaker in the picture, but this scene does not show them")
            more = {k: v for k, v in wish.items() if k not in ("use", "dx", "dy", "grow", "why", "until", "confirmed") and not (k == "heading" and stage.beside)}
            if "from" in more:
                more["start"] = more.pop("from")
            try:
                one = effects.EFFECTS[name](stage, **more)
            except (TypeError, AttributeError, ValueError, KeyError, IndexError, ArithmeticError) as e:
                raise Problem(f"{where}: `{name}` cannot be used like this: {str(e).split('() ')[-1]}. See `lereels effects {name}`") from None
            except Problem as e:
                raise Problem(f"{where}, {name}: {e}") from None
        elif "made" in wish:
            one = {k: wish.get(k, []) for k in ("layers", "moves", "sounds", "hush")}
            if not one["layers"] and not one["moves"]:
                raise Problem(f"{where}: the effect “{wish['made']}” has no layers yet")
            if wish.get("captions") is False:
                one["captions"] = False
        else:
            raise Problem(f'{where}: an effect needs "use" (built in) or "made" (your own)')
        if stage.beside and wish.get("heading"):
            one = {**one, "layers": [effects.heading_beside(stage, str(wish["heading"])), *one.get("layers", [])]}
        brief = "use" in wish and "for" in wish and "more" not in effects.EFFECTS[wish["use"]].__code__.co_varnames  # it does not know `for` by itself
        if "until" in wish or brief:  # everything this effect shows is gone again at that moment
            end, kept = stage.time(wish["until"]) if "until" in wish else stage.time(wish.get("at", 0)) + float(wish["for"]), []
            for spec in one.get("layers", []):
                start = stage.time(spec.get("at", 0))
                if start < end - 0.05:
                    own = start + float(spec["for"]) if "for" in spec else stage.time(spec["until"]) if "until" in spec else 1e9
                    kept.append({**{k: v for k, v in spec.items() if k != "for"}, "until": min(end, own)})
            one = {**one, "layers": kept}
        if any(k in wish for k in ("dx", "dy", "grow")):
            moved = []
            for spec in one.get("layers", []):
                inner = {"x": WIDTH / 2, "y": HEIGHT / 2, **spec}
                z = inner.pop("z", "front")
                g = float(wish.get("grow", 1))
                moved.append({"group": [inner], "x": float(wish.get("dx", 0)) + 540 * (1 - g), "y": float(wish.get("dy", 0)) + 960 * (1 - g), "scale": g, "z": z})
            one = {**one, "layers": moved}
        return one


def _bare_words(text: str) -> str:
    return re.sub(r"[*？！?!\s]", "", text).lower()


class Board:
    """The whole storyboard, bound to the captions of the cut."""

    def __init__(self, raw: dict, cues: list[Cue], seconds: float, look: Look, folder: Path, has_picture: bool = True):
        known = raw.get("confirmed", [])
        if not isinstance(known, list) or not all(isinstance(item, str) and item.strip() for item in known):
            raise Problem("Use a list of confirmed words at the top of the storyboard.")
        self.raw, self.cues, self.look, self.folder, self.has_picture = raw, cues, look, folder, has_picture
        self.safe_area = raw.get("safe_area", False)  # Existing boards have already been composed by hand.
        if not isinstance(self.safe_area, bool):
            raise Problem("Use true or false for storyboard safe_area.")
        if raw.get("framing", "crop") not in ("fit", "crop"):
            raise Problem("Choose fit or crop for storyboard framing.")
        energy = str(raw.get("energy", "normal")).lower()
        self.energy = ENERGIES.get(energy, energy)
        self.tongue = spoken_in(" ".join(c.text for c in cues))
        if self.energy not in ENERGY:
            raise Problem(f"`energy` is high, normal or calm, not {raw.get('energy')}")
        self.goal = raw.get("goal", "comment")
        if self.goal not in effects._ASKS:
            raise Problem(f"`goal` is one of: {', '.join(effects._ASKS)}")
        self.meter = raw.get("meter", look.raw.get("meter", "none"))
        self.music = raw.get("music")
        self.scenes = self._scenes(raw.get("scenes", []), seconds, has_picture)
        self.hook = next((str(e.get("text", "")) for s in self.scenes[:1] for e in s.raw.get("effects", []) if e.get("use") in ("title", "behind", "slam")), "")
        self.parts = [s.t0 for s in self.scenes if s.role in ("hook", "point", "rehook", "closing", "payoff")] or [0.0]
        for s in self.scenes:
            s.board = self

    def _scenes(self, wishes: list, seconds: float, has_picture: bool) -> list[Scene]:
        cues, order = self.cues, []
        for c in cues:
            for part in c.id.split("+"):
                if part not in order:
                    order.append(part)
        where: dict[str, list[int]] = {}
        for k, c in enumerate(cues):
            for part in c.id.split("+"):
                where.setdefault(part, []).append(k)
        ranges, after = [], -1
        for n, wish in enumerate(wishes, 1):
            if not isinstance(wish, dict) or "lines" not in wish:
                raise Problem(f'scene {n} needs "lines", for example "012-015"')
            text = str(wish["lines"]).replace(" ", "").replace("–", "-").replace("~", "-")
            a, _, b = text.partition("-")
            ends = []
            for part in (a.split("+")[0].split(",")[0], (b or a).split("+")[-1].split(",")[-1]):
                part = part.zfill(3)
                if part not in where:
                    raise Problem(f"scene {n}: line {part} is not in the script (it may have been cut). The script has {order[0]} to {order[-1]}.")
                ends.append(part)
            first, last = where[ends[0]][0], where[ends[1]][-1]
            if last < first:
                raise Problem(f"scene {n}: {text} runs backwards")
            if first <= after:
                raise Problem(f"scene {n} starts at {ends[0]}, but the scene before it already covers that line. Scenes follow the script without overlapping.")
            if first > after + 1:  # lines nobody planned get a quiet scene of their own
                ranges.append((after + 1, first - 1, {"effects": []}))
            ranges.append((first, last, wish))
            after = last
        if after < len(cues) - 1:
            ranges.append((after + 1, len(cues) - 1, {"effects": []}))
        shots, cuts = self.look.raw.get("shots") or ["full"], self.look.raw.get("cuts") or ["cut"]
        if self.raw.get("rules") == "captions":  # nothing but captions: one long scene is cut into pages for the preview
            shots, cuts = ["full"], ["cut"]
            step = 8
            ranges = [(a, min(a + step, len(cues)) - 1, {"effects": [], "role": "point"}) for a in range(0, len(cues), step)] if not wishes else ranges
        found: list[Scene] = []
        for k, (a, b, wish) in enumerate(ranges):
            t0 = 0.0 if k == 0 else cues[a].t0
            t1 = cues[ranges[k + 1][0]].t0 if k + 1 < len(ranges) else seconds
            if "broll" in wish:
                if wish.get("broll_fit", "contain") not in ("contain", "cover"):
                    raise Problem(f"scene {k + 1}: use contain or cover for broll_fit.")
                source = wish.get("broll_source")
                terms = wish.get("broll_terms")
                if source != "creator" and not (
                    isinstance(source, str) and source.startswith("https://") and source[8:].strip()
                    and isinstance(terms, str) and terms.strip()
                ):
                    raise Problem("B-roll needs broll_source set to creator or an HTTPS source with broll_terms.")
            role = wish.get("role") or ("hook" if k == 0 else "closing" if k == len(ranges) - 1 else "point")
            if role not in ROLES:
                raise Problem(f"scene {k + 1}: `role` is one of {', '.join(ROLES)}, not {role}")
            seed = int(self.look.raw.get("seed", 1)) % 9973 + k * 31
            shot = wish.get("shot") or (shots[k % len(shots)] if has_picture else "none")
            cut = wish.get("cut") or ("cut" if k == 0 else cuts[k % len(cuts)] if role in ("rehook", "turn", "payoff", "closing") else "cut")
            from .stage import CUTS, SHOTS

            if shot not in SHOTS:
                raise Problem(f"scene {k + 1}: there is no shot `{shot}`. Known: {', '.join(SHOTS)}")
            if cut not in CUTS:
                raise Problem(f"scene {k + 1}: there is no cut `{cut}`. Known: {', '.join(CUTS)}")
            tone = str(wish.get("tone", ""))
            if tone not in ("", "accent", "accent2", "accent3", "ink"):
                raise Problem(f"scene {k + 1}: `tone` is accent, accent2, accent3 or ink, not {tone}")
            ground = wish.get("ground", "")
            if ground and ground not in KINDS:
                raise Problem(f"scene {k + 1}: there is no background `{ground}`. Known: {', '.join(KINDS)}")
            captions = wish.get("captions", True)
            found.append(Scene(k, a, b, t0, t1, role, shot, cut, wish, seed, bool(wish.get("flip", k % 2 == 1)), ground, seed % 7 if not ground else seed, captions is not False, float(wish.get("caption_y", 0)), tone=tone, cues=cues[a : b + 1]))
        return found


# ---------------------------------------------------------------- reading


def load(path: Path) -> dict:
    if not path.is_file():
        raise Problem(f"There is no storyboard at {path}. `lereels plan` writes the first one.")
    try:
        raw = json.loads(path.read_text("utf-8"))
    except json.JSONDecodeError as e:
        raise Problem(f"{path.name} is not valid JSON at line {e.lineno}: {e.msg}") from None
    if not isinstance(raw, dict):
        raise Problem(f"{path.name} has to be one JSON object")
    return raw


def _own(effect: dict, room: str) -> str:
    """An effect of one's own, with one line for every layer, and for every part of a group."""
    plain = lambda v: json.dumps(v, ensure_ascii=False)  # noqa: E731

    def rows(layers: list, deep: str) -> str:
        out = []
        for layer in layers:
            if isinstance(layer, dict) and isinstance(layer.get("group"), list) and len(plain(layer)) > 160:
                rest = plain({k: v for k, v in layer.items() if k != "group"})[1:-1]
                out.append(f'{deep}{{"group": [\n{rows(layer["group"], deep + "  ")}\n{deep}]' + (f", {rest}" if rest else "") + "}")
            else:
                out.append(deep + plain(layer))
        return ",\n".join(out)

    parts = [f'{plain(k)}: [\n{rows(v, room + "  ")}\n{room}]' if k == "layers" and isinstance(v, list) and v else f"{plain(k)}: {plain(v)}" for k, v in effect.items()]
    return "{" + ", ".join(parts) + "}"


def dump(raw: dict) -> str:
    """JSON that a person can read: one line for every effect, and for every layer of an own one."""
    out = ["{"]
    for key, value in raw.items():
        if key == "scenes":
            continue
        out.append(f"  {json.dumps(key)}: {json.dumps(value, ensure_ascii=False)},")
    out.append('  "scenes": [')
    for k, scene in enumerate(raw["scenes"]):
        head = {a: b for a, b in scene.items() if a != "effects"}
        out.append("    " + json.dumps(head, ensure_ascii=False)[:-1] + ', "effects": [')
        rows = scene.get("effects", [])
        out += ["      " + (_own(e, "      ") if isinstance(e, dict) and "made" in e else json.dumps(e, ensure_ascii=False)) + ("," if j < len(rows) - 1 else "") for j, e in enumerate(rows)]
        out.append("    ]}" + ("," if k < len(raw["scenes"]) - 1 else ""))
    return "\n".join([*out, "  ]", "}"]) + "\n"


# ---------------------------------------------------------------- judging


def _plain(word: str) -> str:
    return re.sub(r"['’]s$", "", word.lower())


def review(board: Board, stage, said: str, known: list[str]) -> Review:
    """Is it true, can it be read, and will people stay? `said` is everything that was said, `known` what the person confirmed."""
    out, energy = Review(), ENERGY[board.energy]
    free = bool(board.raw.get("free"))
    heard, rows = {n for text in (said, *known) for n in amounts(text)}, {n for text in (said, *known) for n in places(text)}
    heard |= {"0.5"} if "50" in heard else {"50"} if "0.5" in heard else set()
    spoken = {_plain(u) for text in (said, *known) for u in units(text)}
    english = mostly_english(said)  # every word is Latin then, and a name can only be told from a word by its capital letter or a dictionary
    fine = {"vs", "ok", "no", "yes", "wow", "qa", "faq", "tip", "tips", "vip", "diy", "ai", "app", "logo", "new", "top", "end", "stop"}
    need = out.stop if not free else out.tips
    for s in board.scenes:
        name, effects_ = f"scene {s.index + 1}", s.raw.get("effects", [])
        for x in shown(s):
            wish, bare = effects_[x.effect], x.text.replace("*", "")
            effect = wish.get("use") or f"“{wish.get('made')}”"
            if wish.get("confirmed"):
                continue
            counted = {str(len(wish["items"]))} if isinstance(wish.get("items"), list) else set()  # `both courts` over two points is a count, not a claim
            alone = not re.search(rf"[A-Za-z{CJK}%$€£°]", bare)  # a figure by itself may be the number of a step
            fresh = [n for n in amounts(bare) if n not in heard | counted | (rows if alone else set())] + [n for n in places(bare) if n not in heard | rows]
            if fresh:
                out.stop.append(f"{name}, {effect}: nobody said {', '.join(fresh)} (“{x.row[:40]}”). Use figures from the recording, or ask the person and add \"confirmed\": true.")
            found = names(bare, english)
            if english and wish.get("use") == "tag" and bare[:1].isupper():  # what stands on a name tag is a name, also its first word
                found = [*names(f"a {bare.split()[0]}", True), *found]
            strange = list(dict.fromkeys(n for n in found if _plain(n) not in spoken and n not in fine and len(n) > 1))
            if strange:
                out.stop.append(f"{name}, {effect}: {', '.join(strange)} was not said. Ask the person, then add \"confirmed\": true.")
            guessed = [n for n in dict.fromkeys(han_names(bare)) if n not in said.replace(" ", "") and not any(n in k for k in known)]
            if guessed:
                out.ask.append(f"{name}, {effect}: {', '.join(guessed)} looks like a name, and nobody said it in the recording. Ask the person, or use their own words.")
            left = simplified_left(bare)
            if left:
                out.stop.append(f"{name}, {effect}: Simplified characters: {left}")
            if re.search(r"[，。、；]|(?<!\d),|,(?!\d)|(?<=[A-Za-z])\.(?=\s|$)", bare):
                out.stop.append(f"{name}, {effect}: no commas or full stops on the screen: “{bare[:24]}”. Start a new row with \\n instead.")
            if wish.get("use") in ("title", "slam", "rehook", "behind", "closing") and any(length(r) > 10 for r in bare.split("\n")):
                longest = max(bare.split("\n"), key=length)
                suggested = two_rows(longest).splitlines()
                hint = "Shorten the title or split it across more rows."
                if all(length(r) <= 10 for r in suggested):
                    hint = "Try shorter rows: " + " / ".join(suggested)
                out.stop.append(f"{name}, {effect}: a title row is too wide. {hint}")
    if not board.safe_area:
        out.tips.append('Legacy layout. Check the edges or try "safe_area": true on a copy and review it again.')
    if board.raw.get("rules") == "captions":
        return out
    _frame(board, energy, need, out)
    if stage is not None:
        _sight(board, stage, need, out)
    return out


def _frame(board: Board, energy: dict, need: list[str], out: Review) -> None:
    """Hook, rehooks, ending, rhythm and variety."""
    scenes, seconds = board.scenes, board.scenes[-1].t1
    used = [(s, e) for s in scenes for e in s.raw.get("effects", [])]
    first = scenes[0]
    if first.role != "hook" or not any(written(e) for e in first.raw.get("effects", [])):
        need.append("The first scene has no hook on the screen. Give it a `title`, `behind` or `slam` with the sharpest line, at the very start.")
    if first.t1 > 5.0:
        need.append(f"The first scene lasts {first.t1:.1f} s. The hook has to be over within 4 s, so split the scene.")
    if scenes[-1].role != "closing" or not any(e.get("use") == "closing" or e.get("made") for e in scenes[-1].raw.get("effects", [])):
        need.append("The last scene has no ending. Use `closing`, or your own effect that answers the hook and asks for one thing.")
    marks = [s.t0 for s in scenes if s.role in ("hook", "rehook", "turn", "payoff", "closing")] + [seconds]
    for a, b in zip(marks, marks[1:]):
        if b - a > energy["rehook"] * 1.25 and seconds > 20:
            need.append(f"From {a:.0f} s to {b:.0f} s nothing catches the attention again. Make a scene around {(a + b) / 2:.0f} s a `rehook`: a question, a promise, or a turn.")
    for s in scenes:
        count = len(s.raw.get("effects", []))
        if board.energy == "high" and count < 2 and s.t1 - s.t0 > 1.2:
            need.append(f"scene {s.index + 1} has {count} effect{'s' * (count != 1)}. With strong energy every scene carries two or three.")
        if count > 4:
            need.append(f"scene {s.index + 1} has {count} effects. More than four fight each other: keep the best three.")
    if board.energy != "high":
        wide, least = (3, 2) if board.energy == "normal" else (3, 1)
        for k in range(0, max(1, len(scenes) - wide + 1)):
            group = scenes[k : k + wide]
            if sum(len(s.raw.get("effects", [])) for s in group) < min(least, len(group)):
                need.append(f"scenes {k + 1} to {k + len(group)} have fewer than {least} effects together. {'Two or three' if least == 2 else 'At least one'} for every three scenes keeps people watching.")
                break
    own = sum("made" in e for _, e in used)
    wanted = energy["own"] if seconds > 20 else 1
    if own < wanted:
        need.append(f"{own} of {wanted} effects are your own. Invent {wanted - own} more from what this recording talks about (skills/effects/SKILL.md), so that no other video looks like it.")
    kinds: dict[str, int] = {}
    for _, e in used:
        if "use" in e:
            kinds[e["use"]] = kinds.get(e["use"], 0) + 1
    for name, n in kinds.items():
        most = effects.habit(name, seconds, energy["rehook"])
        if not board.has_picture:  # with nobody to look at, the words themselves are the picture
            most = {"words": len(scenes), "wave": most + 4}.get(name, most)
        if n > most:
            need.append(f"`{name}` is used {n} times. After {most} times it is a habit: replace some of them.")
    if len(kinds) + own < min(energy["kinds"], len(used)):
        out.tips.append(f"Only {len(kinds) + own} different effects. {energy['kinds']} or more keep it fresh.")
    for a, b, c in zip(scenes, scenes[1:], scenes[2:]):
        if a.shot == b.shot == c.shot and a.shot != "none":
            need.append(f"scenes {a.index + 1} to {c.index + 1} all use the shot `{a.shot}`. Change one of them.")
            break
    quiet = _still(board)
    limit = energy["change"]
    long = [(a, b) for a, b in quiet if b - a > limit * 1.35]
    if long:
        need.append("Nothing new appears " + ", ".join(f"from {a:.1f} to {b:.1f} s" for a, b in long[:4]) + f". With this energy {limit:.0f} s is the limit: add an effect, a camera move or a cut there.")


def _still(board: Board) -> list[tuple[float, float]]:
    """Stretches in which nothing new happens on the screen, captions aside."""
    marks = {0.0, board.scenes[-1].t1}
    for s in board.scenes:
        marks.add(s.t0)
        for layer in s.layers:
            marks.add(s.t0 + layer.start)
        for m in s.moves:
            marks.add(s.t0 + m["at"])
            if m["move"] == "push":
                marks.add((s.t0 + m["at"] + s.t1) / 2)
    ordered = sorted(marks)
    return list(zip(ordered, ordered[1:]))


def _sight(board: Board, stage, need: list[str], out: Review) -> None:
    """Paint only the effects, small, and see whether they leave the screen, the face and the captions alone."""
    k = 0.2
    w, h = int(WIDTH * k), int(HEIGHT * k)
    for s in board.scenes if not stage.cuts else []:
        what = _outline(s)
        if what:
            need.append(f"scene {s.index + 1}: {what} cuts the speaker out of the picture, and that does not look clean in this recording. Use the shot full, close, card, top or corner, and nothing behind the speaker.")
    for s in board.scenes:
        if s.shot == "bottom" and s.captions and not s.raw.get("caption_y"):
            out.tips.append(f"scene {s.index + 1}: check mouth and caption placement in frames. Set caption_y in free space if needed.")
        if s.t1 - s.t0 < 0.9 and any(e.get("use") in ("typed", "rehook") for e in s.raw.get("effects", [])):
            out.tips.append(f"scene {s.index + 1}: short animation. Check the last frame for incomplete text or use static lettering.")
        if "broll" not in s.raw and s.shot in ("top", "bottom", "corner", "side", "none"):
            empty = _bare(s, stage)
            if empty > 1.2:
                where, instead = ("the screen shows nothing but its background", "") if s.shot == "none" else ("the space beside the speaker stays empty", ", or use the shot full, close or cutout")
                need.append(f"scene {s.index + 1}: {where} for {empty:.1f} s. Let something arrive at the start of the scene{instead}.")
        text_layers = [x for x in s.layers if x.z != "back" and x.kind in ("text", "group", "panel", "image", "icon", "voice")]
        if board.safe_area:
            for index, wish in enumerate(s.raw.get("effects", [])):
                if wish.get("made") and index not in s.placements and any(x.owner == index and layout.protected(x) for x in s.layers):
                    need.append(f"scene {s.index + 1}: no visible artwork found for {wish['made']}. Check position, timing and opacity.")
        if not text_layers:
            continue
        life, wishes = s.t1 - s.t0, s.raw.get("effects", [])
        times = [life * (j + 0.5) / 7 for j in range(7)]
        name, faces, caption = f"scene {s.index + 1}", 0, 0
        outside: list[str] = []
        above: dict[tuple[int, int], int] = {}

        def group(layer):
            return -1 if layer.z == "over" and not board.safe_area else layer.owner

        for t in times:
            env, each = stage._env(s, t), {}
            for owner in dict.fromkeys(group(x) for x in text_layers if x.alive(t)):
                sheet = paint.Sheet(w + 80, h, 1.0)
                sheet.canvas.translate(40, 0)
                sheet.canvas.scale(k, k)
                for layer in text_layers:
                    if layer.alive(t) and owner == group(layer):
                        sheet.canvas.save()
                        layout.draw(sheet.canvas, s, layer, t, env)
                        sheet.canvas.restore()
                each[owner] = sheet.pixels[..., 3].copy()
            alpha = np.maximum.reduce(list(each.values())) if each else np.zeros((h, w + 80), np.uint8)
            for a, b in itertools.combinations(sorted(q for q in each if q >= 0), 2):
                one, two = each[a] > 150, each[b] > 150
                small = min(int(one.sum()), int(two.sum()))
                loose = any(wishes[q].get("use") == "stamp" for q in (a, b))  # a stamp may land on the edge of something
                if small and int((one & two).sum()) / small > (0.45 if loose else 0.18):
                    above[a, b] = above.get((a, b), 0) + 1
            for x in text_layers:
                if not board.safe_area and x.kind == "text" and x.alive(t) and not x.loops and x.turn == 0.0 and type(x.x) is float and t - x.start > 0.6 and x.count == 1 and not x.clip:
                    left, right = x.x + x.anchor[0] + x.words.wide * -0.5 * _k(x), x.x + x.anchor[0] + x.words.wide * 0.5 * _k(x)
                    if left < -6 or right > WIDTH + 6:
                        outside.append(str(x.spec["text"])[:12].replace("\n", " "))
            if "broll" not in s.raw and s.window.show and (s.window.full or board.safe_area and stage.take.get("faces") and any(stage.take["faces"])):
                fx, fy, tall = stage.face(s, t)
                box = alpha[max(0, int((fy - tall * 0.40) * k)) : int((fy + tall * 0.42) * k), max(0, int((fx - tall * 0.30) * k)) + 40 : int((fx + tall * 0.30) * k) + 40]
                faces += box.size > 0 and float((box > 150).mean()) > 0.34
            if s.captions and not any(a <= t < b for a, b in s.hush):
                y = s.caption_y or s.window.caption
                size = float(board.look.raw["caption"].get("size", 108))
                band = alpha[int((y - size * 0.55) * k) : int((y + size * 0.5) * k), 40 + int(170 * k) : 40 + int(910 * k)]
                caption += band.size > 0 and float((band > 130).mean()) > 0.16
        for (a, b), times_ in above.items():
            if times_ * life / 7 > 0.4:
                first, second = (wishes[q].get("use") or f"“{wishes[q].get('made')}”" for q in (a, b))
                need.append(f"{name}: {first} and {second} lie on top of each other. Move one with dy, end the first with \"until\", or drop one.")
        if outside:
            need.append(f"{name}: “{outside[0]}” runs off the screen. Make it shorter, smaller, or break it into rows.")
        if faces >= 5 and life > 1.6:
            need.append(f"{name}: the effects cover the speaker's face for most of the scene. Move them (dx, dy), or use a shot with more room: top, corner, card, cutout.")
        if caption >= 3:
            need.append(f"{name}: an effect lies on the captions. Move it with dy, or set \"captions\": false if it says the same words.")


def _outline(s: Scene) -> str | None:
    """What in this scene needs the speaker cut out of the picture."""
    if not s.window.show:
        return None
    if s.window.cut:
        return "the shot cutout"
    names = [w.get("use") or f"“{w.get('made')}”" for w in s.raw.get("effects", []) if isinstance(w, dict)]
    return next((names[x.owner] if 0 <= x.owner < len(names) else "an effect" for x in s.layers if '"person"' in json.dumps(x.spec)), "behind" if "behind" in names else None)


def _bare(s: Scene, stage) -> float:
    """The longest stretch in which the free part of a divided screen shows nothing but its background."""
    k, step, longest, now = 0.12, 0.3, 0.0, 0.0
    x, y, w, h = s.window.zone
    for j in range(int((s.t1 - s.t0) / step)):
        t = (j + 0.5) * step
        sheet = paint.Sheet(int(WIDTH * k), int(HEIGHT * k), k)
        env = stage._env(s, t)
        for layer in s.layers:
            if layer.kind != "person" and layer.alive(t):
                sheet.canvas.save()
                layer.draw(sheet.canvas, t, env)
                sheet.canvas.restore()
        part = sheet.pixels[int(y * k) : int((y + h) * k), int(x * k) : int((x + w) * k), 3]
        now = now + step if float((part > 60).mean()) < 0.012 else 0.0
        longest = max(longest, now)
    return longest


def _k(layer: Layer) -> float:
    return layer.scale if type(layer.scale) is float else 1.0


def spoken_words(cues: list[Cue]) -> str:
    return " ".join(c.text.replace("*", "") for c in cues)
