# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""The receipt: every title, label and figure on the screen, and where in the recording it was said.

What nobody said gets a list of its own, so a person knows which words to read before posting. The check reads the same
texts, and stops a video that shows a figure or a name nobody said."""

from __future__ import annotations

import math
import re
from collections.abc import Iterator
from dataclasses import dataclass, field

from . import Problem
from .languages import Language
from .layers import moving, spoken
from .paint import HEIGHT, WIDTH
from .script import word_spans
from .text import CJK, MEASURES, called, is_han, joined, negations

# ---------------------------------------------------------------- what stands on the screen

_TEXTS = "text sub label heading wrong right left value show caption when ask by note".split()
_OTHER = """use made at until say why icon file image path shader kind shot goal win color fill stroke font latin in out loop z blend
align anchor by name note""".split()


@dataclass
class Shown:
    """A text that an effect puts on the screen."""

    effect: int  # which one of the scene's effects
    text: str  # as it was written, with its rows and *asterisks*
    at: float | None  # when it appears, in seconds of the scene. None: the effect found no room for it

    @property
    def row(self) -> str:
        return re.sub(r"\s+", " ", self.text.replace("*", "")).strip()


def written(spec) -> list[str]:
    """Every text that stands in the description of an effect."""
    found = []
    if isinstance(spec, dict):
        quoted = spec.get("use") in ("quote", "tag")
        for k, v in spec.items():
            if k in _OTHER and not (quoted and k in ("by", "note")):
                continue
            if isinstance(v, str) and k in _TEXTS:
                found.append(v)
            elif k == "value" and isinstance(v, (int, float)) and "show" not in spec:  # the figure at the end of a bar
                found.append(str(v))
            elif isinstance(v, (list, dict)):
                found += written([{"text": x} if isinstance(x, str) else x for x in v] if k in ("items", "words", "lines", "heads") and isinstance(v, list) else v)
    elif isinstance(spec, list):
        for v in spec:
            found += written(v)
    return found


def shown(scene) -> list[Shown]:
    """Everything the effects of a scene write on the screen: what the storyboard asks for, and what an effect adds by
    itself, such as a button. The captions follow the voice and are not part of it."""
    captions, out = {_label(c.text) for c in scene.cues}, []
    for k, wish in enumerate(scene.raw.get("effects", [])):
        drawn = [x for layer in scene.layers if layer.owner == k for x in _drawn(layer.spec, k, layer.start, scene)]
        if "made" in wish:
            out += _with_units(drawn or [Shown(k, text, None) for text in written(wish)])
            continue
        rows = [text.partition("@")[0].lstrip("> ") for text in written(wish)]
        labels = [_label(row) for row in rows]
        complete = set(labels)
        for text, label in zip(rows, labels):
            if wish["use"] == "words" and label in captions:  # the captions themselves, in large type
                continue
            mine = [x for x in drawn if _belongs(_label(x.text), label, complete)]
            out.append(Shown(k, text, min((x.at for x in mine), default=None)))
            drawn = [x for x in drawn if x not in mine]
        places = len(wish["items"]) if isinstance(wish.get("items"), list) else 0  # a list numbers its items
        for x in drawn:
            flat, asks = _label(x.text)
            if flat and (flat, asks) not in captions and flat != "vs" and not (flat.isdigit() and int(flat) <= places):
                out.append(x)
    return [x for x in out if _flat(x.text)]


def _flat(text: str) -> str:
    return re.sub(r"[^\w°%$€£]", "", text).lower()


def _question(text: str) -> bool:
    """A final question mark can precede emphasis, closing quotes or a line break."""
    return re.search(r"[?？][^\w?？]*$", text) is not None


def _label(text: str) -> tuple[str, bool]:
    """Layout and emphasis may change. A question and an assertion need separate entries."""
    return _flat(text), _question(text)


def _belongs(layer: tuple[str, bool], row: tuple[str, bool], labels: set[tuple[str, bool]]) -> bool:
    """Match complete labels first, then pieces or repetitions of a label drawn by an effect."""
    if layer in labels:
        return layer == row
    part, whole = layer[0], row[0]
    return bool(part and whole and (part in whole or not part.replace(whole, "")))


def _drawn(spec: dict, effect: int, at: float, scene) -> list[Shown]:
    """The texts in a layer and in everything it holds."""
    moment = spec.get("at")
    if isinstance(moment, str):
        words, shift = spoken(moment)
        moment = (scene.when(words) or 0.0) + shift
    at = max(at, float(moment or 0.0))
    if isinstance(spec.get("group"), list):
        return [x for part in spec["group"] if isinstance(part, dict) for x in _drawn(part, effect, at, scene)]
    if "text" not in spec:
        return []
    text = str(spec["text"])
    if spec.get("count") is None:
        return [Shown(effect, text, at)]
    return [Shown(effect, text.replace("#", figure), at) for figure in _stops(spec["count"], spec.get("form", "{:,.0f}"), scene.t1 - scene.t0)]


def _stops(count, form: str, life: float) -> list[str]:
    """The figures of a counter that can be read: the one it ends at, and those it rests at on the way."""
    env = {"t": life, "T": life, "p": 1.0, "i": 0, "n": 1, "a": 0.0, "W": WIDTH, "H": HEIGHT, "pi": math.pi, "face_x": 540.0, "face_y": 720.0, "face_h": 420.0, "seed": 1, "length": life}

    def value(spec) -> float:
        found = moving(spec, "count")
        return found if isinstance(found, float) else found(env)

    values = [value(key[1]) for key in count] if isinstance(count, list) else [value(count)]
    rests = [a for a, b in zip(values, values[1:]) if a == b and a] + values[-1:]
    return [form.format(v) for v in dict.fromkeys(rests)]


def _with_units(texts: list[Shown]) -> list[Shown]:
    """92 and °C are two layers, but one thing to read."""
    out: list[Shown] = []
    for x in texts:
        unit = x.row.lower()
        if out and (unit in MEASURES or re.fullmatch(r"°\s?[cf]|℃|℉", unit)) and re.fullmatch(r"\D?[\d.,]+", out[-1].row):
            for y in reversed(out):
                if not re.fullmatch(r"\D?[\d.,]+", y.row):
                    break
                y.text = y.row + ("" if unit in ("°", "%") else " ") + x.row
            continue
        out.append(Shown(x.effect, x.text, x.at))
    return out


# ---------------------------------------------------------------- what was said

_PART = re.compile(
    rf"°\s?[CF](?![A-Za-z])|(?:NT|US|HK)?\$|[°%％€£¥℃℉]|\d+(?:st|nd|rd|th)(?![A-Za-z])|\d[\d,]*(?:\.\d+)?(?:[kK]|M|bn)?(?![A-Za-z]*\d)|[{CJK}]|[A-Za-zÀ-ɏ]+(?:['’][A-Za-zÀ-ɏ]+)*"
)
_CELSIUS = {"°C": ("°", "celsius"), "℃": ("°", "celsius"), "°F": ("°", "fahrenheit"), "℉": ("°", "fahrenheit")}


@dataclass(frozen=True)
class _Word:
    """A word with everything it may be called: 92, ninety-two; ° and degrees; step and steps."""

    names: frozenset[str]
    first: int
    last: int


def _parts(text: str) -> list[str]:
    return [p for part in _PART.findall(text) for p in _CELSIUS.get(part.replace(" ", ""), (part,))]


def _words(parts: list[tuple[str, int]]) -> list[_Word]:
    """Parts as words. Figures that are said in several words become one."""
    out, i = [], 0
    while i < len(parts):
        j = i
        while j < len(parts) and (called(parts[j][0]).figure or j > i and parts[j][0].lower() == "and" and j + 1 < len(parts) and parts[j - 1][0].lower() in ("hundred", "thousand") and called(parts[j + 1][0]).figure):
            j += 1
        whole = called(joined([p for p, _ in parts[i:j]])) if j > i + 1 else None
        if whole and whole.figure:
            out.append(_Word(whole.names | {p.lower() for p, _ in parts[i:j]}, parts[i][1], parts[j - 1][1]))
            i = j
        else:
            out.append(_Word(called(parts[i][0]).names, parts[i][1], parts[i][1]))
            i += 1
    return out


@dataclass
class Found:
    """The place in the recording that comes closest to a text."""

    said: bool
    quote: str = ""
    when: float | None = None
    fresh: list[str] = field(default_factory=list)  # words of the text nobody said there


class Recording:
    """Everything that was said, word by word, ready to be searched."""

    def __init__(self, take: dict, lines: list, tongue: Language):
        self.heard, self.tongue, self.lines = take["words"], tongue, [line for line in lines if line.words]
        spelled = {i: unit for line in lines for unit, i in line.timed if i is not None}  # captions write names the right way
        self.home = {i: k for k, line in enumerate(self.lines) for i in line.words}  # word -> the caption that shows it
        self.questions = {i for i, word in enumerate(self.heard) if _question(word["p"])}
        self.questions.update(line.words[-1] for line in self.lines if _question(line.plain))
        self.written = [spelled.get(i, w["t"]) for i, w in enumerate(self.heard)]
        self.words = _words([(p, i) for i, w in enumerate(self.heard) for p in _parts(w["t"])])
        for k, word in enumerate(self.words):
            more = {n for i in range(word.first, word.last + 1) if i in spelled for p in _parts(spelled[i]) for n in called(p).names}
            if more - word.names:  # where the caption says something else, the computer had misheard, and only the caption counts
                self.words[k] = _Word(word.names | more if more & word.names else frozenset(more), word.first, word.last)

    def find(self, text: str, near: set[str] | None = None) -> Found:
        """Where a text was said. It counts as said when all its words come in this order close to each other, and
        neither a `not` nor a question mark was added or lost. `near` are the captions of the scene it stands in."""
        wanted = list(self._groups(text))
        # A question needs its subject and object. "How hot is yours?" is a rewrite of
        # "How hot is your water?", even though the possessive stems match.
        question = _question(text)
        firm = wanted if question else [g for g in wanted if not all(w.names & self.tongue.glue for w in g[1])] or wanted
        best, place = (0,) * 5, None
        for a in range(len(self.words)):
            k = next((k for k, (_, group) in enumerate(firm) if self._meets(group, a)), None)
            if k is None:
                continue
            hits = self._walk(firm, k, a)
            first, last = self.words[a].first, self.words[hits[max(hits)] + len(firm[max(hits)][1]) - 1].last
            home = {self.home.get(i) for i in range(first, last + 1)} - {None}
            here = bool(near) and any(set(self.lines[h].ids) & near for h in home)
            rank = (len(hits), len(hits) == len(firm) and self._same(text, first, last), here, bool(home), first - last)
            if place is None or rank > best:
                best, place = rank, (hits, first, last)
        if place is None or len(place[0]) < 0.3 * len(firm):
            return Found(False, fresh=[name for name, _ in firm])
        hits, first, last = place
        return Found(best[1], self._quote(first, last, best[1]), self.heard[first]["a"], [name for k, (name, _) in enumerate(firm) if k not in hits])

    def _same(self, text: str, first: int, last: int) -> bool:
        """Whether a place says the same: a lost `not` turns a sentence around, and so does a question mark."""
        a, b = first, last + 1
        while a and not self._stop(a - 1):
            a -= 1
        while not self._stop(b - 1):
            b += 1
        clause = joined(self.written[a:b])
        asks = b - 1 in self.questions or bool(self.tongue.question.search(clause))
        if asks and self.tongue.code == "en":
            source = joined(self.written[first:last + 1])
            if [x.lower() for x in _parts(text)] != [x.lower() for x in _parts(source)]:
                return False
        return negations(clause) == negations(text) and asks == _question(text)

    def _groups(self, text: str) -> Iterator[tuple[str, list[_Word]]]:
        """The words of a text. A Chinese word is several characters that have to stay together."""
        text = text.replace("*", "").replace("\n", " ")
        spans = word_spans(text) if any(is_han(ch) for ch in text) else ()
        found, homes = [], []
        for m in _PART.finditer(text):
            home = next((k for k, (a, b) in enumerate(spans) if a <= m.start() < b), None) if is_han(m[0][0]) else None
            for p in _CELSIUS.get(m[0].replace(" ", ""), (m[0],)):
                found.append((p, len(found)))
                homes.append(home)
        group: list[_Word] = []
        for word in [*_words(found), None]:
            home = homes[word.first] if word else None
            if group and (home is None or home != homes[group[-1].last]):
                yield joined([found[k][0] for k in range(group[0].first, group[-1].last + 1)]), group
                group = []
            if word:
                group.append(word)

    def _meets(self, group: list[_Word], a: int) -> bool:
        return a + len(group) <= len(self.words) and all(w.names & self.words[a + d].names for d, w in enumerate(group))

    def _walk(self, firm: list, k: int, a: int) -> dict[int, int]:
        """From one word that fits, the next ones that fit behind it in the same sentence: number of the word -> its place."""
        reach, hits, at = 14 if self.tongue.code == "zh" else 8, {k: a}, a + len(firm[k][1])
        end = at
        while end < min(at + reach * len(firm), len(self.words)) and not self._stop(self.words[end - 1].last, ".?!。？！", 1.2):
            end += 1
        for j in range(k + 1, len(firm)):
            q = next((q for q in range(at, min(at + reach, end)) if self._meets(firm[j][1], q)), None)
            if q is not None:
                hits[j], at = q, q + len(firm[j][1])
        return hits

    def _stop(self, i: int, marks: str = ",.?!;:，。？！、；：…", pause: float = 0.6) -> bool:
        """Whether the voice comes to a stop after a word, or the video jumps to another place there."""
        if i + 1 >= len(self.heard) or (i in self.home) != (i + 1 in self.home):
            return True
        if i in self.questions and "?" in marks:
            return True
        return self.heard[i]["p"][:1] in tuple(marks) or self.heard[i + 1]["a"] - self.heard[i].get("b", self.heard[i + 1]["a"]) > pause

    def _quote(self, first: int, last: int, exact: bool) -> str:
        """The captions in which the words stand, and their neighbours if that would say too little."""
        homes = [self.home[i] for i in range(first, last + 1) if i in self.home]
        if not homes:  # said, but cut out of the video
            a, b = max(0, first - 2), min(len(self.heard), last + 3)
            return joined(self.written[a:b])
        a, b = min(homes), max(homes)
        enough = 0 if exact else 8 if self.tongue.code == "zh" else 4
        size = lambda: sum(len(self.lines[k].words) for k in range(a, b + 1))  # noqa: E731
        while size() < enough:
            before = a > 0 and not self._stop(self.lines[a - 1].words[-1], ".?!。？！", 0.9) and self.lines[a - 1].words[-1] < self.lines[a].words[0]
            after = b + 1 < len(self.lines) and not self._stop(self.lines[b].words[-1], ".?!。？！", 0.9) and self.lines[b].words[-1] < self.lines[b + 1].words[0]
            if not (before or after):
                break
            a, b = (a - 1, b) if before else (a, b + 1)
        text = self.tongue.join([self.lines[k].plain for k in range(a, b + 1)])
        return re.sub(rf"(?<=[{CJK}])(?=[A-Za-z])|(?<=[A-Za-z])(?=[{CJK}])", " ", text)


# ---------------------------------------------------------------- the receipt


@dataclass
class Item:
    """One line of the receipt."""

    scene: int  # as it is numbered on the storyboard
    text: str
    kind: str  # said, confirmed or new
    quote: str = ""
    when: float | None = None  # in seconds of the recording


def trace(board, recording: Recording, known: list[str]) -> list[Item]:
    """Every text on the screen once, in the order of the video."""
    sure, seen, out = {n for k in known for p in _parts(k) for n in called(p).names}, set(), []
    for s in board.scenes:
        effects = s.raw.get("effects", [])
        for x in sorted((x for x in shown(s) if x.at is not None), key=lambda x: x.at):
            label = _label(x.text)
            if label in seen:
                continue
            seen.add(label)
            place = recording.find(x.text, {part for c in s.cues for part in c.id.split("+")})
            kind = "said" if place.said else "confirmed" if effects[x.effect].get("confirmed") or place.fresh and all(called(w).names & sure for w in place.fresh) else "new"
            out.append(Item(s.index + 1, x.row, kind, place.quote, place.when))
    return out


def corrected(lines: list, take: dict) -> list[str]:
    """Captions that say something else than the computer heard, usually a name it misheard: `at merry dew → at Merrydew`."""
    out = []
    for line in lines:
        pairs = [(unit, take["words"][i]["t"] if i is not None else "") for unit, i in line.timed]
        mark = take["words"][line.words[-1]]["p"] if line.words else ""
        changed = any(not any(called(p).names & called(q).names for p in _parts(unit) for q in _parts(heard)) for unit, heard in pairs)
        if changed or _question(mark) != _question(line.plain):
            source = joined([take["words"][i]["t"] for i in line.words])
            out.append(f"{source}{mark if _question(mark) else ''} → {line.plain}")
    return out


__all__ = ["Item", "Recording", "Shown", "Problem", "corrected", "shown", "trace", "written"]
