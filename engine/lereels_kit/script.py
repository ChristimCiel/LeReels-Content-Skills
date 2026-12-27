# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""The editing script: a plain text file that *is* the edit.

A line that stays is in the video, a deleted line is cut, a moved line moves the picture and the sound with it.
Each line keeps the number of the words it came from, so the engine always knows which piece of the recording it is.

    012 | 24.6 | pour it slowly | ? pour / poor
    ^     ^      ^                ^
    number, second in the recording, caption, note from the engine
"""

from __future__ import annotations

import re
import warnings
from dataclasses import dataclass, field
from functools import lru_cache

from . import Problem
from .languages import CHINESE, ENGLISH, Language, spoken_in
from .text import _converter, align, amounts, caption_stop, is_han, joined, likeness, mostly_english, negations, numbers, ordinary, places, simplified_left, tidy, units

MOST = 7  # one Han character, English word or figure per slot
ENGLISH_TARGET = 6
_ENGLISH_ROOM = 16.0  # visual width in Han equivalents, separate from the word limit
FILLERS = {"um", "uh", "er", "erm", "uhm", "hmm", "mm", "嗯", "呃", "額", "啊", "欸", "誒", "哦", "喔", "唉"}
# A word in Latin letters or a figure, with everything that belongs to it.
_LATIN = re.compile(r"[$€£#@]?[A-Za-z0-9À-ɏ]+(?:[.'’&+\-/:,%][A-Za-z0-9À-ɏ]+)*[%+#°]*[?!]*")
_FIGURE = re.compile(r"[$€£]?[\d.,%]+|[一二三四五六七八九十百千萬兩半幾]+")


@dataclass
class Line:
    """One caption, and the words of the recording it covers."""

    ids: list[str]
    text: str
    note: str = ""
    row: int = 0
    words: list[int] = field(default_factory=list)  # which heard words stay, in order
    timed: list[tuple[str, int | None]] = field(default_factory=list)  # caption unit -> heard word
    span: tuple[int, int] = (0, 0)  # all words of its number, kept or not

    @property
    def id(self) -> str:
        return "+".join(self.ids)

    @property
    def plain(self) -> str:
        return self.text.replace("*", "")


# ---------------------------------------------------------------- first draft


def length(text: str) -> float:
    """How long a caption is, in Chinese characters. Two Latin letters or figures count as one."""
    total = 0.0
    for c in text.replace("*", ""):
        total += 1.0 if ord(c) > 0x2E7F and c not in "「」『』《》〈〉（）？！" else 0.5 if ord(c) > 0x2E7F else 0.25 if c == " " else 0.5
    return total


def _jieba():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        import jieba

    jieba.setLogLevel(60)
    return jieba


def _for_segmentation(text: str) -> str:
    """Use the tokenizer's script without shifting offsets or changing the display text."""
    plain = _converter("t2s").convert(text)
    return plain if len(plain) == len(text) else text


@lru_cache(maxsize=2048)
def word_spans(text: str) -> tuple[tuple[int, int], ...]:
    """The words of a caption as (first, last + 1) positions. Latin words and figures stay whole."""
    plain = _for_segmentation(text)
    spans, at = [], 0
    for m in [*_LATIN.finditer(plain), None]:
        end = m.start() if m else len(plain)
        for piece in _jieba().cut(plain[at:end]) if plain[at:end].strip() else ():
            if piece.strip():
                spans.append((at, at + len(piece)))
            at += len(piece)
        if m:
            spans.append(m.span())
            at = m.end()
    whole: list[tuple[int, int]] = []
    for a, b in spans:  # a figure keeps its unit, also behind a space: 92 degrees, 92 度, 2017 年, 四年
        unit = b - a == 1 and is_han(text[a]) or text[a:b] in CHINESE.units or text[a:b].lower() in ENGLISH.units
        if whole and unit and not text[whole[-1][1] : a].strip() and _FIGURE.fullmatch(text[whole[-1][0] : whole[-1][1]]):
            whole[-1] = (whole[-1][0], b)
        else:
            whole.append((a, b))
    return tuple(whole)


def common(word: str) -> bool:
    """Whether a Chinese word stands in the dictionary. The splitter also guesses words, and some of its guesses are none."""
    jieba = _jieba()
    jieba.initialize()
    return jieba.dt.FREQ.get(_converter("t2s").convert(word), 0) > 0


# Soft preferences only. Punctuation, long pauses, explicit rows and vocabulary
# boundaries take precedence. Both transcription and script edits use these.
_PARALLEL = re.compile(r"越.{1,2}?越.|又.{1,2}?又.|既.{1,2}?又.|並不(?:是|會|能)?|並沒有|每個人|不但|而且|不是|而是|如果|就會|才會|才有|才能|就能|以為|覺得|認為")
_PREDICATES = ("以為", "認為", "覺得", "表示", "發現", "知道", "相信", "記得")
_RESULT = ("就會", "就能", "就要", "就可以", "才會", "才能", "才有", "才可以", "才開始", "才知道", "並不", "並沒有", "而是", "而且", "但是", "所以", "因為", "反而")


def _hangs(before: list[str], after: list[str], tongue: Language) -> float:
    """Cost of a cue boundary between the two stretches of speech."""
    if not before or not after:
        return 0.0
    dangling = before[-1].lower() in tongue.bad_end or tongue.join(before[-2:]).lower() in tongue.bad_end
    orphan = after[0].lower() in tongue.bad_start or tongue.join(after[:2]).lower() in tongue.bad_start
    cost = 0.0
    if tongue.code == "zh":
        left, right = "".join(before), "".join(after[:MOST])
        # 為 in 以為 is part of the verb. 才 in 才會 introduces the result.
        if left.endswith(_PREDICATES):
            dangling = False
            cost -= 0.8
        if right.startswith(_RESULT) or (left.startswith("如果") and right.startswith("就")):
            orphan = False
            cost -= 0.9
        if left.endswith(("越", "又", "既", "才", "不但", "而且")) and not left.endswith(
            ("人才", "天才", "剛才", "方才", "口才", "超越", "跨越")
        ):
            dangling = True
        if any(m.start() < len(left) < m.end() for m in _PARALLEL.finditer(left + right)):
            cost += 2.6
    elif re.fullmatch(r"[$€£]?(?!(?:1[5-9]|20)\d\d$)[\d.,]+", before[-1]):  # 3 | steps
        cost += 3.2
    return cost + (2.4 if dangling else 0.0) + (3.0 if orphan else 0.0)


def _density(text: str) -> float:
    """One shared seven-slot budget for mixed speech. Long English words can need an earlier break."""
    parts = units(text.replace("*", ""))
    width = length(text.rstrip("?!？！"))
    if any(is_han(p) for p in parts):
        return max(len(parts), width)
    return max(len(parts), width * MOST / _ENGLISH_ROOM)


def fits_caption(text: str) -> bool:
    """Never split one indivisible name or figure into fragments to meet the width target."""
    return _density(text) <= MOST or len(units(text.replace("*", ""))) == 1


def _split_long(text: str) -> list[str]:
    """Break between whole words. Keep emphasis and prefer a balanced pair to a one-word tail."""
    if fits_caption(text):
        return [text]
    bare, tongue = text.replace("*", ""), spoken_in(text)
    stops = [0]
    for a, b in word_spans(bare):
        if is_han(bare[a]) and b - a > MOST:
            stops.extend(range(a + MOST, b, MOST))
        stops.append(b)
    if stops[-1] != len(bare):
        stops.append(len(bare))
    best: dict[int, tuple[float, int]] = {0: (0.0, 0)}
    for k, end in enumerate(stops[1:], 1):
        after = units(bare[end : stops[min(k + MOST, len(stops) - 1)]])
        for j in range(k - 1, -1, -1):
            start = stops[j]
            part = bare[start:end].strip()
            if not part or start not in best:
                continue
            size = _density(part)
            if size > MOST and j < k - 1:
                break
            cost = ((size - ENGLISH_TARGET) / 2.2) ** 2 + (6 if size < 2 else 0)
            if end < len(bare):
                cost += _hangs(units(part), after, tongue)
            best[end] = min(best.get(end, (float("inf"), 0)), (best[start][0] + cost, start))
    cuts, at = [], len(bare)
    while at:
        cuts.append((best[at][1], at))
        at = best[at][1]
    marked = _flags(text)
    return [part for x, y in cuts[::-1] if (part := _with_stars(bare[x:y], marked[x:y]))]


def _flags(text: str) -> list[bool]:
    """For every character except the asterisks: is it emphasised?"""
    found, inside = [], False
    for c in text:
        if c == "*":
            inside = not inside
        else:
            found.append(inside)
    return found


def _with_stars(bare: str, marked: list[bool]) -> str:
    out, inside = "", False
    lead = len(bare) - len(bare.lstrip())
    bare, marked = bare.strip(), marked[lead:]
    for c, on in zip(bare, marked):
        if on != inside:
            out += "*"
            inside = on
        out += c
    return out + ("*" if inside else "")


def short_lines(text: str) -> list[str]:
    """Punctuation always ends the cue. A question or exclamation stays attached to its words."""
    bare, marked = text.replace("*", ""), _flags(text)
    found, at = [], 0
    for end in range(len(bare) + 1):
        if end < len(bare) and not caption_stop(bare, end):
            continue
        clause = _with_stars(bare[at:end], marked[at:end])
        if clause:
            found += _split_long(re.sub(r"\s+", " ", clause))
        if end < len(bare) and bare[end] in "?!？！" and found:
            found[-1] += bare[end]
        at = end + 1
    return found


def _word_ends(words: list[dict], terms: list[str]) -> set[int]:
    """Positions where a Chinese word ends, so that a caption never breaks a word in two."""
    jieba = _jieba()
    for term in terms:
        jieba.add_word(_for_segmentation(term))
    ends, at, run = set(), 0, []
    for i, word in enumerate(words + [{"s": "", "p": ""}]):
        if word["s"] and is_han(word["s"][0]):
            run.append(word["s"])
            if not word["p"]:
                continue
            at = i + 1
        elif run:
            at = i
        if run:
            start = at - len(run)
            for piece in jieba.cut(_for_segmentation("".join(run))):
                start += len(piece)
                ends.add(start)
            run = []
        if word["s"] and not is_han(word["s"][0]):
            ends.add(i + 1)
    # A pause or punctuation can still force a boundary, but avoid placing a
    # measure like 15 克 or 42 公分 on opposite sides of an ordinary wrap.
    for i, word in enumerate(words[:-1], 1):
        if not _FIGURE.fullmatch(word["t"]) or word["p"]:
            continue
        if words[i]["t"].lower() in ENGLISH.units:
            ends.discard(i)
        else:
            after = "".join(w["t"] for w in words[i : i + 4])
            measure = next((u for u in CHINESE.units if after.startswith(u)), "")
            ends.difference_update(range(i, i + len(measure)))
    return ends


def _draft_lines(words: list[dict], ends: set[int], tongue: Language) -> list[tuple[int, int]]:
    """Choose caption breaks: at every comma and full stop, at real pauses, and otherwise between words, before a line gets too long."""
    n = len(words)
    pause = [words[i]["a"] - words[i - 1]["b"] if i else 0.0 for i in range(n)] + [9.0]
    text = lambda a, b: _caption(words[a:b])  # noqa: E731

    def must(i: int) -> bool:
        return bool(words[i]["p"]) or pause[i + 1] > 0.55

    # Limit the look-ahead to this phrase, even if a repeated word after
    # a comma happens to look like the second half of a construction.
    following = [n] * (n + 1)
    for i in range(n - 1, -1, -1):
        following[i] = i + 1 if must(i) else following[i + 1]

    # Even a custom term must wrap when the term itself exceeds the hard limit.
    edge = 0
    for stop in sorted(ends | {n}):
        while stop - edge > MOST:
            edge += MOST
            ends.add(edge)
        edge = stop
    stops = sorted({e for e in ends if 0 < e <= n} | {n} | {i + 1 for i in range(n) if must(i)})
    best: dict[int, tuple[float, int]] = {0: (0.0, 0)}
    places = [0, *stops]
    for k, end in enumerate(stops, 1):
        choice = None
        for j in range(k - 1, -1, -1):
            start = places[j]
            if start not in best or end > following[start]:
                break
            long = _density(text(start, end))
            if long > MOST and choice:
                break
            cost = ((long - ENGLISH_TARGET) / (2.6 if long < ENGLISH_TARGET else 1.8)) ** 2 + (30 * (long - MOST) if long > MOST else 0) + 0.8
            cost -= 1.6 if pause[end] > 0.30 else 0.8 if pause[end] > 0.16 else 0.0
            for i in range(start, end - 1):
                cost += 2.5 if pause[i + 1] > 0.30 else 0.0
            if not must(end - 1):
                before = [w["t"] for w in words[start:end]]
                after = [w["t"] for w in words[end : min(end + MOST, following[end])]]
                cost += _hangs(before, after, tongue)
                # A spoken correction after a breath can be a complete short
                # sentence. Don't force a split after an unfinished thought.
                if (
                    tongue.code == "en" and pause[end] > 0.16 and min(len(before), len(after)) >= 2
                    and after[0].lower().replace("’", "'") in {"that's", "here's"}
                    and before[-1].lower() not in tongue.bad_end | {"think", "thought", "know", "say", "said", "guess"}
                ):
                    cost -= 4.8
            total = best[start][0] + cost
            if choice is None or total < choice[0]:
                choice = (total, start)
        best[end] = choice
    cuts, at = [], n
    while at:
        cuts.append((best[at][1], at))
        at = best[at][1]
    return cuts[::-1]


def _repeats(texts: list[list[str]], near: int = 1) -> dict[int, int]:
    """Lines that are said again soon after: a false start or a second take. Maps the earlier line to the later one.
    Three units say little when they come again, so they only count within the next `near` lines."""
    found = {}
    for i, mine in enumerate(texts):
        if len(mine) < 3:
            continue
        for j in range(i + 1, min(i + 9, len(texts))):
            later = texts[j] + (texts[j + 1] if j + 1 < len(texts) else [])
            size = min(len(mine), len(later))
            same = sum(likeness(a, b) >= 0.95 for a, b in zip(mine, later[:size]))
            if same / len(mine) >= 0.75 and (len(mine) >= 4 or j <= i + near):
                found[i] = j
                break
    for i, j in sorted(found.items(), reverse=True):  # the short lines in front of it, if they are said again as well
        while i and i - 1 not in found and texts[i - 1] == texts[j - 1]:
            i, j = i - 1, j - 1
            found[i] = j
    return found


def draft(words: list[dict], notes: list[dict], terms: list[str]) -> tuple[list[dict], str]:
    """The first version of the script. Returns the numbered lines and the text file."""
    tongue = spoken_in(joined([w["t"] for w in words]))
    spans = _draft_lines(words, _word_ends(words, terms), tongue)
    lines = [{"id": f"{k:03d}", "from": a, "to": b} for k, (a, b) in enumerate(spans, 1)]
    again = _repeats([[w["t"].lower() for w in words[a:b]] for a, b in spans], 1 if tongue.code == "zh" else 3)
    rows, previous = [], 0.0
    for k, line in enumerate(lines):
        body = words[line["from"] : line["to"]]
        remarks: list[str] = []
        doubts: dict[str, list[str]] = {}
        for note in notes:
            if note.get("uncertain") and note["from"] < line["to"] and note["to"] > line["from"]:
                remarks.append("? 只有一次辨識聽到這段，請重聽" if tongue.code == "zh" else "? Only one recognizer heard this passage. Listen again.")
                continue
            if line["from"] <= note["from"] < line["to"]:
                said = joined([w["t"] for w in words[note["from"] : note["to"]]])
                if not note["alt"]:
                    remarks.append(tongue.unsaid.format(said=said))
                elif note["added"]:
                    remarks.append(tongue.missed.format(said=said, alt=note["alt"]))
                elif note["alt"] not in doubts.setdefault(said, []):
                    doubts[said].append(note["alt"])
        remarks += [f"? {said} / {' / '.join(others)}" for said, others in doubts.items()]
        if k in again:
            remarks.append(tongue.again.format(id=lines[again[k]]["id"]))
        extra = [w["t"] for w in body if w["t"].lower() in FILLERS and len(body) > 1]
        if extra or all(w["t"].lower() in FILLERS for w in body):
            remarks.append("~ " + tongue.joiner.join(dict.fromkeys(extra or [body[0]["t"]])))
        gap = body[0]["a"] - previous
        if k and gap > 1.5:
            rows.append(tongue.pause.format(gap=gap))
        previous = body[-1]["b"]
        rows.append(f"{line['id']} | {body[0]['a']:.1f} | {_caption(body)}" + (" | " + "; ".join(remarks) if remarks else ""))
    return lines, tongue.head + "\n" + "\n".join(rows) + "\n"


def _caption(words: list[dict]) -> str:
    """Heard words as a caption. Only what is not Chinese needs a space in between."""
    apart = lambda before, now: not is_han(before["t"][-1]) and not is_han(now["t"][0])  # noqa: E731
    return tidy("".join((" " if i and apart(words[i - 1], w) else "") + w["t"] + "".join(c for c in w["p"] if c in "?!？！") for i, w in enumerate(words)))


# ---------------------------------------------------------------- reading it back


def parse(text: str) -> list[Line]:
    found = []
    for row, raw in enumerate(text.splitlines(), 1):
        body = raw.strip()
        if not body or body.startswith("#"):
            continue
        parts = [p.strip() for p in body.split("|")]
        ids = parts[0].replace("＋", "+").split("+")
        if len(parts) < 2 or not all(re.fullmatch(r"\d{1,4}", i.strip()) for i in ids):
            raise Problem(f"script line {row} is not `number | second | caption`: {body[:40]}")
        rest = parts[1:]
        if len(rest) > 1 and re.fullmatch(r"\d*\.?\d*", rest[0]):
            rest = rest[1:]
        note = " ".join(rest[1:]).strip()
        for k, part in enumerate(short_lines(rest[0]) or [rest[0]]):  # commas, full stops and long lines become new captions
            found.append(Line([i.strip().zfill(3) for i in ids], part, note if not k else "", row))
    if not found:
        raise Problem("The script has no lines left, so there would be no video")
    return found


_ASTERISKS = re.compile(r"\*([^*]+)\*")


def emphasis(text: str) -> tuple[list[str], set[int]]:
    """The caption's units and which of them are marked with *asterisks*."""
    all_units, strong, at = [], set(), 0
    for m in _ASTERISKS.finditer(text):
        all_units += units(text[at : m.start()])
        inside = units(m[1])
        strong.update(range(len(all_units), len(all_units) + len(inside)))
        all_units += inside
        at = m.end()
    return all_units + units(text[at:]), strong


@dataclass
class Review:
    """What stops the video, what the person should confirm, and what is only advice."""

    stop: list[str] = field(default_factory=list)
    ask: list[str] = field(default_factory=list)
    tips: list[str] = field(default_factory=list)


def _confirmed(line: Line) -> bool:
    return bool(re.fullmatch(r"已確認|confirmed|ok", line.note.strip(), re.I))


def read(text: str, take: dict) -> tuple[list[Line], Review]:
    """Match every caption with the words it came from, and check that it still says what was said."""
    lines, words, known = parse(text), take["words"], {x["id"]: x for x in take["lines"]}
    review = Review()
    groups: list[list[Line]] = []
    for line in lines:
        for i in line.ids:
            if i not in known:
                raise Problem(f"script line {line.row}: there is no number {i} in this recording")
        if groups and groups[-1][-1].ids == line.ids:
            groups[-1].append(line)
        else:
            groups.append([line])
    seen: dict[str, int] = {}
    for group in groups:
        for i in group[0].ids:
            if i in seen:
                review.stop.append(
                    f"{i} is used twice (script lines {seen[i]} and {group[0].row}). Keep the parts of a split line together."
                )
            seen[i] = group[0].row
        order = [int(i) for i in group[0].ids]
        if order != list(range(order[0], order[0] + len(order))):
            review.stop.append(f"{group[0].id}: only neighbouring lines can be joined")
    terms = {t.lower() for t in take.get("terms", [])}
    paired = [_pair(group, words, known) for group in groups]
    for first, second in zip(paired, paired[1:]):
        if first.heard and second.heard and first.heard[-1] + 1 == second.heard[0] and first.pairs and second.pairs:
            _move_borders(first, second, words)
    for group in paired:
        _judge(group, words, take["notes"], terms, review)
    for line in lines:
        name = line.id
        if not units(line.plain):
            review.stop.append(f"{name} is empty. Delete the line if it should be cut.")
        if line.text.count("*") % 2:
            review.stop.append(f"{name}: an asterisk is missing its partner")
        left = simplified_left(line.plain)
        if left:
            review.stop.append(f"{name} still has Simplified characters: {left}")
        if line.note.startswith("?") and not _confirmed(line):
            review.stop.append(f"{name} still has an open question: {line.note}. Fix the caption, then delete the note.")
        elif line.note.startswith("="):
            review.tips.append(f"{name} is said again later ({line.note}). Usually only the last take stays.")
    marked = [x for x in lines if "*" in x.text]
    if len(marked) > max(2, 0.4 * len(lines)):
        review.tips.append(f"{len(marked)} of {len(lines)} captions are emphasised. When everything stands out, nothing does.")
    return lines, review


@dataclass
class _Group:
    """The captions that share one number, the words heard there, and which belongs to which."""

    lines: list[Line]
    heard: list[int]
    fresh: list[tuple[int, str]]  # which of the lines, and the caption unit
    pairs: list[tuple[int | None, int | None]]  # heard word, position in fresh

    @property
    def name(self) -> str:
        return self.lines[0].id


def _pair(lines: list[Line], words: list[dict], known: dict) -> _Group:
    heard = list(range(known[lines[0].ids[0]]["from"], known[lines[0].ids[-1]]["to"]))
    fresh = [(k, u) for k, line in enumerate(lines) for u in emphasis(line.text)[0]]
    pairs = align([words[i]["t"] for i in heard], [u for _, u in fresh])
    return _Group(lines, heard, fresh, [(None if i is None else heard[i], j) for i, j in pairs])


def _move_borders(first: _Group, second: _Group, words: list[dict]) -> None:
    """Allow a word to move over the border between two neighbouring captions, as a better line break often needs."""

    def same(unit: str, i: int) -> bool:
        return likeness(unit, words[i]["t"]) >= 0.95

    while True:
        extra = [k for k, (i, _) in enumerate(first.pairs) if i is None]
        gone = [k for k, (_, j) in enumerate(second.pairs) if j is None]
        if extra and gone and gone[0] == 0 and all(i is None for i, _ in first.pairs[extra[-1] :]):  # taken over from the next line
            start = extra[-1]
            while start and first.pairs[start - 1][0] is None:
                start -= 1
            j, i = first.pairs[start][1], second.pairs[0][0]
            if same(first.fresh[j][1], i):
                first.pairs[start] = (i, j)
                first.heard.append(second.heard.pop(0))
                second.pairs.pop(0)
                continue
        extra = [k for k, (i, _) in enumerate(second.pairs) if i is None]
        gone = [k for k, (_, j) in enumerate(first.pairs) if j is None]
        if extra and gone and gone[-1] == len(first.pairs) - 1 and extra[0] == 0:  # handed on to the next line
            stop = 0
            while stop + 1 < len(second.pairs) and second.pairs[stop + 1][0] is None:
                stop += 1
            j, i = second.pairs[stop][1], first.pairs[-1][0]
            if same(second.fresh[j][1], i):
                second.pairs[stop] = (i, j)
                second.heard.insert(0, first.heard.pop())
                first.pairs.pop()
                continue
        return


def _judge(group: _Group, words: list[dict], notes: list[dict], terms: set[str], review: Review) -> None:
    """Hand every caption its words, and complain where it says something else."""
    for i, j in group.pairs:
        if j is not None:
            k, unit = group.fresh[j]
            group.lines[k].timed.append((unit, i))
            if i is not None:
                group.lines[k].words.append(i)
    if group.heard:
        for line in group.lines:
            line.span = (group.heard[0], group.heard[-1] + 1)

    # A note belongs to one written row, including its automatic wraps. Keep the
    # shared alignment, but check each stretch on either side of a confirmed row.
    confirmed = {line.row for line in group.lines if _confirmed(line)}
    if not confirmed:
        _check(group, group.pairs, words, notes, terms, review)
        return
    start = 0
    for at, (_, j) in enumerate(group.pairs):
        if j is None:  # an omitted word at a boundary still needs checking
            continue
        k, _ = group.fresh[j]
        if group.lines[k].row in confirmed:
            if start < at:
                _check(group, group.pairs[start:at], words, notes, terms, review)
            start = at + 1
    if start < len(group.pairs):
        _check(group, group.pairs[start:], words, notes, terms, review)


def repeated_spelling(word, other, protected):
    """One exact duplicated run inside an unknown lowercase word, when there is a unique ordinary spelling."""
    if not all(re.fullmatch("[a-z]{3,48}", w) and w not in protected and not (amounts(w) or places(w) or negations(w))
               for w in (word, other)):
        return False
    if ordinary(word) or not ordinary(other):
        return False
    candidates = set()
    for match in re.finditer(r"(?=([a-z]{2,})\1)", word):
        shorter = word[:match.start()] + word[match.start() + len(match[1]):]
        if ordinary(shorter):
            candidates.add(shorter)
    return candidates == {other}


def _check(
    group: _Group, pairs: list[tuple[int | None, int | None]], words: list[dict], notes: list[dict], terms: set[str], review: Review
) -> None:
    """Compare unconfirmed caption units with just their part of the recording."""
    fresh = [group.fresh[j] for _, j in pairs if j is not None]
    if not fresh:  # only omissions inside a confirmed stretch
        return
    name = group.name
    if len(fresh) < len(group.fresh):
        first, last = group.lines[fresh[0][0]].row, group.lines[fresh[-1][0]].row
        name += f" (script line {first})" if first == last else f" (script lines {first}-{last})"
    heard = [i for i, _ in pairs if i is not None]
    audible: list[int] = []
    hidden: list[int] = []
    for i, j in [*pairs, (None, None)]:
        if i is not None and j is None:
            hidden.append(i)
            continue
        if len(hidden) < 3:  # too short to be cut, so it is still heard; a stutter does not count
            audible += [h for h in hidden if h + 1 >= len(words) or words[h + 1]["t"] != words[h]["t"]]
        hidden = []
        if i is not None:
            audible.append(i)
    whole, before = joined([words[i]["t"] for i in heard]), joined([words[i]["t"] for i in sorted(audible)])
    after = joined([u for _, u in fresh])
    others = [n for n in notes if n["from"] in heard]
    # A number may be written another way or dropped with a cut, but it may not turn into another number.
    new_numbers = [n for n in numbers(after) if n not in numbers(whole)]
    if new_numbers:
        listed = ", ".join(new_numbers)
        backed = {n for o in others for n in numbers(o["alt"])}
        if all(n in backed for n in new_numbers):
            other = ", ".join(numbers(whole)) or "no number"
            review.ask.append(f"{name}: the caption says {listed}. One listening heard that, the other heard {other}.")
        else:
            review.stop.append(
                f"{name}: the number {listed} was not said. If the person confirmed it, write `confirmed` in the note column."
            )
    english = mostly_english(whole)  # then a unit is a whole word, so fewer of them say more
    if negations(after) != negations(before):
        review.stop.append(
            f"{name}: a word such as {'not or never' if english else '不 or 沒'} was added or removed, which turns the meaning around. If that is right, write `confirmed` in the note column."
        )
    changed = [(words[i]["t"], group.fresh[j][1]) for i, j in pairs if i is not None and j is not None]
    changed = [(a, b) for a, b in changed if a.lower() != b.lower()]
    added = [group.fresh[j][1] for i, j in pairs if i is None]
    counts = (lambda u: not re.search(r"\d", u)) if english else (lambda u: is_han(u[0]))  # noqa: E731
    backed = " ".join(o["alt"] for o in others).lower()
    backed_by = set(units(backed)) if english else backed
    strange = [f"{a}→{b}" for a, b in changed if counts(a) and counts(b) and likeness(a, b) < (0.5 if english else 0.3) and b.lower() not in backed_by]
    plain_added = [u for u in added if counts(u) and u.lower() not in backed_by]
    unheard, spoken = len(strange) + len(plain_added), max(1, sum(bool(counts(u)) for _, u in fresh))
    if len(plain_added) >= (3 if english else 4):
        review.stop.append(f"{name}: “{joined(plain_added)}” was not said")
    elif unheard >= (2 if english else 3) and unheard >= 0.4 * spoken:
        some = ", ".join([*strange, *plain_added][:4])
        review.stop.append(
            f"{name}: this does not sound like what was said ({some}). Captions follow the voice; if the person confirmed it, write `confirmed` in the note column."
        )
    new_names = [b for a, b in changed if likeness(a, b) < (0.8 if english else 0.45)] + added
    new_names = [u for u in new_names if not is_han(u[0]) and u.lower() not in terms and not re.search(r"\d", u) and (not english or u[0].isupper())]
    # A corrected sentence opener can be capitalized without being a name.
    # Keep the correction in the receipt. Only skip the duplicate spelling
    # question when a common word is backed by the other reading or a repeat.
    if english and len(fresh) > 1 and heard and new_names:
        initial = fresh[0][1]
        lower = initial.lower()
        if initial in new_names and initial.istitle() and ordinary(initial) and (
            (lower in ENGLISH.dull and lower in backed_by) or repeated_spelling(words[heard[0]]["t"], lower, terms)
        ):
            new_names.remove(initial)
    if new_names:
        review.ask.append(f"{name}: check the spelling of {', '.join(dict.fromkeys(new_names))}")


def all_text(lines: list[Line]) -> str:
    return "\n".join(line.plain for line in lines)


def two_rows(text: str) -> str:
    """One line for a title as two rows of similar length."""
    if length(text) <= 5.5:
        return text
    tongue = spoken_in(text)

    def cost(b: int) -> float:
        left, right = text[:b].strip(), text[b:].strip()
        # Prefer an intact phrase when two layouts are similarly balanced.
        return abs(length(left) - length(right)) / 2 + min(2.0, _hangs(units(left), units(right), tongue))

    cut = min((b for _, b in word_spans(text)[:-1]), key=cost, default=0)
    if not cut and all(is_han(ch) or ch in "？！" for ch in text):  # one long word, such as the name of an office
        cut = len(text) // 2
    return f"{text[:cut].strip()}\n{text[cut:].strip()}" if cut else text


def three_rows(text: str) -> str:
    """A longer line for a title as three rows, if that lets the letters grow. Otherwise it stays at two."""
    two, ends, tongue = two_rows(text), [b for _, b in word_spans(text)], spoken_in(text)
    split = lambda ab: (text[: ab[0]].strip(), text[ab[0] : ab[1]].strip(), text[ab[1] :].strip())  # noqa: E731

    def cost(rows: tuple[str, ...]) -> float:
        loose = sum(row.split()[-1].lower() in tongue.bad_end for row in rows[:-1])
        return max(map(length, rows)) + 0.6 * loose + 0.02 * sum(length(r) ** 2 for r in rows)

    options = [split((a, b)) for k, a in enumerate(ends[:-1]) for b in ends[k + 1 : -1]]
    best = min(options, key=cost, default=None)
    return "\n".join(best) if best and max(map(length, best)) < 0.8 * max(map(length, two.split("\n"))) else two
