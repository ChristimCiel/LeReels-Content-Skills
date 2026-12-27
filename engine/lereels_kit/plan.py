# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""The first storyboard: a complete, playable plan made from the script alone, so that nobody starts from an empty page.
It knows the shape that keeps people watching. The AI that reads it then makes it clever."""

from __future__ import annotations

import json
import random
import re

from . import Problem, effects
from .board import ENERGY
from .cut import Cue, find
from .languages import Language, spoken_in
from .looks import DIRECTIONS, TURNS, Look
from .script import common, length, three_rows, two_rows, word_spans
from .text import is_han, names, numbers, units

# In which shots an effect of the first draft looks its best.
FITS = {
    "icons": "top corner cutout side", "count": "top cutout corner side", "steps": "top corner", "tag": "full close side card", "behind": "full cutout close", "slam": "full close cutout top", "stamp": "full card cutout top",
    "echo": "full cutout top", "ribbon": "full card cutout close", "rehook": "full cutout top close", "words": "none corner top",
}  # fmt: skip


def _tongue(cues: list[Cue]) -> Language:
    return spoken_in(" ".join(c.text for c in cues))


def _group(cues: list[Cue], ends: set[int], energy: str, tongue: Language) -> list[tuple[int, int]]:
    """Captions into scenes: a new one where a sentence ends or the thought turns, never too short or too long."""
    low, high = ENERGY[energy]["scene"]
    found, start = [], 0
    for k in range(len(cues)):
        last = k == len(cues) - 1
        if not last and cues[k + 1].id == cues[k].id:  # two halves of one line stay together
            continue
        life = (cues[k + 1].t0 if not last else cues[k].t1) - cues[start].t0
        after = "" if last else cues[k + 1].text.replace("*", "")
        turn = bool(tongue.turns.match(after))
        limit = 3.4 if not found else high
        if last or (life >= low and (k in ends or turn)) or life >= limit or (not last and cues[k + 1].t1 - cues[start].t0 > high * 1.25):
            found.append((start, k))
            start = k + 1
    if len(found) > 2 and cues[found[-1][1]].t1 - cues[found[-1][0]].t0 < 2.2:  # an ending needs time
        a, b = found.pop(), found.pop()
        found.append((b[0], a[1]))
    return found


def key_word(cues: list[Cue], most: float = 4.0) -> str:
    """The word of a scene that deserves to be large. A speaker's own name is not it."""
    if not cues:
        return ""
    tongue = _tongue(cues)
    cues = [c for c in cues if not tongue.greeting.match(c.text.replace("*", ""))] or cues
    marked = [m for c in cues for m in re.findall(r"\*([^*]+)\*", c.text)]
    for m in marked:
        if length(m) <= most:
            return m.strip()
    best, score = "", 0.0
    for c in cues:
        text = c.text.replace("*", "")
        for a, b in word_spans(text):
            word = text[a:b].strip("？！?! ")
            if word.lower().replace("’", "'") in tongue.dull or not word or length(word) > most or re.match(r"[$€£]?\d", word):
                continue
            value = length(word) + (0.6 if not is_han(word[0]) else 0) + (0.4 if b == len(text) else 0) - (0 if not is_han(word[0]) or common(word) else 0.9)
            value -= 0.8 if tongue.code == "en" and re.search("(?:ed|ing|ly)$", word) else 0  # what something is says more than what somebody did
            if length(word) >= 1.5 and value > score:
                best, score = word, value
    text = cues[0].text.replace("*", "")
    if best or tongue.code == "zh":
        return best or text[:4]
    kept = (marked[0] if marked else text).split()
    while len(kept) > 1 and kept[0].lower() in tongue.dull:  # rather `92 degrees` than `to`
        kept.pop(0)
    return _short(" ".join(kept), 6)


def _icons(cues: list[Cue], tongue: Language) -> list[dict]:
    found, seen, symbols = [], set(), tongue.icons
    for c in cues:
        text = c.text.replace("*", "")
        if tongue.code != "zh":  # whole words, in the singular or the plural
            for spoken in units(text):
                word = spoken.lower()
                symbol = symbols.get(word) or symbols.get(re.sub("ies$", "y", word)) or symbols.get(re.sub("e?s$", "", word)) or symbols.get(re.sub("s$", "", word))
                if symbol and symbol not in seen:
                    seen.add(symbol)
                    found.append({"icon": symbol, "text": spoken, "say": spoken})
                    break
            continue
        for word in sorted(symbols, key=len, reverse=True):
            if word in text and symbols[word] not in seen:
                spoken = next((text[a:b] for a, b in word_spans(text) if word in text[a:b]), word)
                if not common(spoken) and len(word) > 1:
                    spoken = word
                if spoken in tongue.dull or spoken[0] in "一這那每兩幾" or len(spoken) < 2 or not common(spoken) or (len(word) == 1 and len(spoken) > 2):
                    continue
                seen.add(symbols[word])
                found.append({"icon": symbols[word], "text": spoken[:5], "say": spoken})
                break
    return found[:4]


_ORDER = re.compile(r"(?:第|\b(?:step|part|number|no|chapter|day|week|episode|level|version|page|lesson|rule|tip|reason|round|top))\s*$", re.I)


def _figure(cues: list[Cue]) -> dict | None:
    """A quantity worth counting up to, but not a year, an order (step 2, 第 2 步) or a part of a name (iPhone 15)."""
    tongue = _tongue(cues)
    for c in cues:
        text = c.text.replace("*", "")
        m = re.search(r"(?<![A-Za-z\d.,])([$€£]?)(\d[\d,]*(?:\.\d+)?)\s*", text)
        if not m or _ORDER.search(text[: m.start()]) or re.search(r"\b[A-Za-z]*[A-Z][A-Za-z]*\s*$", text[1 : m.start()]):
            continue
        latin = tongue.code != "zh"
        unit = max((u for u in tongue.units if text[m.end() :].lower().startswith(u) and not (latin and re.match("[a-z]", text[m.end() + len(u) :], re.I))), key=len, default="")
        if (unit in ("年", "") and not m[1] and re.fullmatch(r"(?:1[5-9]|20)\d\d", m[2])) or float(m[2].replace(",", "")) < 2:
            continue
        sign = tongue.signs.get(unit) or (unit if unit in ("%", "°") and latin else "")
        return {"use": "count", "value": f"{m[1]}{m[2]}{sign}" if sign else f"{m[1]}{m[2]} {unit}".strip(), "at": m[2] + ("%" if unit == "%" and latin else "")}
    return None


def _years(cues: list[Cue], tongue: Language) -> list[dict]:
    found = []
    for k, c in enumerate(cues):
        m = tongue.year.search(c.text)
        if m:
            rest = re.sub(rf"(?:\b(?:in|since|by|from|until)\s+)?{re.escape(m[0])}", " ", " ".join(x.text for x in cues[k : k + 3]).replace("*", ""), flags=re.I)
            found.append({"when": m[1], "text": _short(rest, 7), "say": m[1]})
    return found


def _short(text: str, most: float) -> str:
    """The first words of a text, up to a length, never cut inside a word."""
    out = ""
    text = re.sub(r"\s+", " ", text).strip()
    for _, b in word_spans(text):
        if length(text[:b]) > most:
            break
        out = text[:b]
    return out.strip() or text[: int(most)]


def first_board(cues: list[Cue], words: list[dict], ids: dict[str, dict], look: Look, energy: str, goal: str, has_picture: bool, tail: float, outline: bool = True, hook: str | None = None) -> dict:
    """Scenes with roles, shots, cuts and effects. `words` and `ids` tell where sentences end in the recording,
    `outline` whether the speaker can be cut out of the picture, and `hook` is an opening line that is already chosen."""
    if not cues:
        raise Problem("There are no captions to plan. Keep at least one spoken line in the script.")
    dice = random.Random(int(look.raw.get("seed", 1)) + 5)
    ends = sentence_ends(cues, words, ids)
    tongue = _tongue(cues)
    groups = _group(cues, ends, energy, tongue)
    n, limit = len(groups), ENERGY[energy]["rehook"]
    roles = ["point"] * n
    roles[0], roles[-1] = "hook", "closing"
    since = 0.0
    for k in range(1, n - 1):
        a, b = groups[k]
        said, t0 = [c.text.replace("*", "") for c in cues[a : b + 1]], cues[a].t0
        ahead = cues[groups[k + 1][0]].t0
        good = tongue.turns.match(said[0]) or any(tongue.asking.search(r) for r in said)
        if (t0 - since > limit * 0.72 and good) or ahead - since > limit * 1.1:
            roles[k], since = "rehook", t0
        elif tongue.turns.match(said[0]):
            roles[k] = "turn"
        elif k == 1:
            roles[k] = "setup"
    shots = [s for s in look.raw["shots"] if s != "none"] or ["full"]
    opening = list(look.raw.get("opening") or ["full", "stack", "push"])
    cuts, used, before, scenes = list(look.raw["cuts"]), {}, [], []
    behind = set() if outline else {"cutout"} | effects.PERSON - {"focus", "rays"}
    if not outline:
        shots = [s for s in shots if s != "cutout"] or ["full", "card"]
        opening = ["full" if opening[0] == "cutout" else opening[0], opening[1], "punch" if opening[2] in behind else opening[2]]
    unlike = behind | {"cinema": {"stamp", "ribbon", "clones", "burst", "shake"}, "editorial": {"stamp", "ribbon", "clones", "burst", "trail", "shake"}, "clean": {"stamp", "clones"}, "glass": {"stamp"}}.get(look["direction"], set())
    again = list(tongue.rehooks)
    dice.shuffle(again)
    quiet = [q for q in {"high": ["punch", "trail", "focus", "rays", "sway", "shake", "clones", "outline"], "normal": ["push", "focus", "punch", "rays", "sway", "outline"], "calm": ["push", "sway", "focus"]}[energy] if q not in behind]
    dice.shuffle(quiet)
    beside = {"cutout": ["trail", "rays", "burst", "punch", "shake", "push"], "full": quiet, "close": quiet}  # what goes together with a shot
    small = ["push", "sway", "punch"] if energy != "high" else ["punch", "shake", "burst", "sway", "push"]

    seconds = cues[-1].t1 + tail
    turns, turned, grounds = list(TURNS[look["direction"]]), 0, [g for g in DIRECTIONS[look["direction"]]["ground"] if g != "blurred"]
    dice.shuffle(turns)

    def fresh(options: list[str]) -> str:
        """The option used least so far, and never one that has become a habit."""
        left = [o for o in options if used.get(o, 0) < effects.habit(o, seconds)] or sorted(effects.CAMERA)
        return min(left, key=lambda o: (used.get(o, 0), left.index(o)))

    for k, (a, b) in enumerate(groups):
        part, role = cues[a : b + 1], roles[k]
        rows, word, wishes = [c.text.replace("*", "") for c in part], key_word(part), []
        if role == "hook":
            line = hook_rows(hook) if hook else _hook(cues, ends)
            if opening[1] == "typed":
                wishes.append({"use": "typed", "text": line.replace("\n", " ").replace("*", "")})
            else:
                wishes.append({"use": "title", "text": line, "style": opening[1]})
            if has_picture and opening[2] == "behind":
                wishes.append({"use": "behind", "text": key_word(cues[: max(b + 1, 6)], 4)})
            elif has_picture and (energy != "calm" or opening[2] in ("push", "sway", "focus")):
                wishes.append({"use": opening[2]})
                used[opening[2]] = used.get(opening[2], 0) + 1
        elif role == "closing":
            late = [c.text.replace("*", "") for c in cues[int(len(cues) * 0.6) + 1 :]]
            asked = [j for j, r in enumerate(late) if re.search("[？?]", r)]
            last = "\n".join(late[max(0, asked[-1] - 1) : asked[-1] + 1]) if asked and tongue.code == "zh" else _asked(late, tongue, {e - int(len(cues) * 0.6) - 1 for e in ends})
            wishes.append({"use": "closing", "text": last if length(last) > 5 else two_rows(key_word(cues[: max(6, n)], 6)), "ask": tongue.asks[goal]})
        elif role == "rehook":
            asked = _asked(rows, tongue, {e - a for e in ends})
            wishes.append({"use": "rehook", "text": asked if length(asked) >= 4 else again.pop(0) if again else tongue.rehooks[1]})
        else:
            years, figure, symbols = _years(part, tongue), _figure(part), _icons(part, tongue)
            name = [w for w in names("\n".join(rows), tongue.code == "en") if len(w) > 2]
            if len(years) >= 2 and used.get("steps", 0) < 1:
                wishes.append({"use": "steps", "items": years})
            elif figure and used.get("count", 0) < 2:
                wishes.append(figure)
            elif len(symbols) >= 2 and used.get("icons", 0) < 2:
                wishes.append({"use": "icons", "items": symbols})
            elif name and used.get("tag", 0) < 2 and energy != "calm":
                shown = next(u for r in rows for u in units(r) if u.lower() == name[0])
                wishes.append({"use": "tag", "text": shown, "at": shown})
            elif energy != "calm" or k % 3 == 1:
                kind = fresh([q for q in dice.sample(["behind", "slam", "stamp", "echo", "ribbon"], 5) if q not in unlike]) if has_picture else fresh(["slam", "echo", "stamp"])
                wishes.append({"use": kind, "text": word, "at": word if any(word in c.text.replace("*", "") for c in part) else 0})
        shot = "none"
        if has_picture:
            wanted = wishes[0]["use"] if wishes else ""
            good = [s for s in FITS.get(wanted, "full close card side cutout" if wanted else "full close card").split() if s not in behind]
            pool = [opening[0]] if k == 0 else ["full", *[s for s in shots if s == "cutout"]] if role == "closing" else [s for s in shots if s in good] or good[:2]
            pool = [s for s in pool if not (len(before) > 1 and before[-1] == before[-2] == s)] or ["close" if before[-1] == "full" else "full"]
            shot = min(pool, key=lambda s: (before[-1:] == [s], before.count(s), pool.index(s)))
        before.append(shot)
        if shot in ("top", "corner", "side", "none") and wishes and isinstance(wishes[0].get("at"), str):  # half a screen must not wait for a word
            said = (find(wishes[0]["at"], part) or part[0].t0) - part[0].t0
            if said > 0.9:
                wishes[0]["at"] = 0
        if shot == "corner" and wishes and wishes[0]["use"] in ("icons", "steps", "count", "tag") and word not in json.dumps(wishes[0], ensure_ascii=False):
            wishes[0]["heading"] = two_rows(word)
        want = {"high": 2, "normal": 1 if k % 2 else 2, "calm": 1 if k % 2 else 0}[energy]
        if k == 0:
            want = max(want, 1)
        while len(wishes) < want:
            more = fresh([q for q in beside.get(shot, small) if q not in unlike and (energy != "calm" or q in quiet)] or ["push"]) if has_picture else "wave" if not used.get("wave") else "burst"
            if any(w["use"] == more for w in wishes):
                more = "punch" if has_picture else "burst"
            at = word if word and any(word in c.text.replace("*", "") for c in part) else 0
            wishes.append({"use": more, **({"at": at} if more not in ("push", "sway", "wave") else {})})
            used[more] = used.get(more, 0) + 1
        if not has_picture and role not in ("hook", "closing"):
            wishes = _unseen(part, wishes, word, scenes, used, seconds, energy, tongue)
        for w in wishes[:1]:
            used[w["use"]] = used.get(w["use"], 0) + 1
        middle = next((c for c in part[1:] if c.t0 - part[0].t0 > (ENERGY[energy]["change"] * 0.55)), None)
        if has_picture and middle and part[-1].t1 - part[0].t0 > ENERGY[energy]["change"] * 1.3 and len(wishes) < 4:  # a long scene gets something new on the way
            pool = {"full": ["focus", "punch", "outline", "trail", "push"], "close": ["punch", "focus", "push"], "cutout": ["trail", "punch", "shake", "push"]}.get(shot, ["push", "punch", "shake", "burst"])
            pool = [q for q in pool if q not in unlike and all(w["use"] != q for w in wishes) and used.get(q, 0) < effects.habit(q, seconds) and (energy != "calm" or q in ("push", "focus"))]
            extra = min(pool, key=lambda q: (used.get(q, 0), pool.index(q)), default=None)
            if extra:
                wishes.append({"use": extra, "at": middle.text.replace("*", "").rstrip("？！?!")})
                used[extra] = used.get(extra, 0) + 1
        cut = "cut"
        if k:
            cut = cuts[k % len(cuts)] if role in ("rehook", "turn", "closing") or shot != before[-2 if len(before) > 1 else -1] and (energy == "high" or k % 2 == 0) else "cut"
        first, last = cues[a].id.split("+")[0], cues[b].id.split("+")[-1]
        scene = {"lines": first if first == last else f"{first}-{last}", "role": role, "shot": shot, "cut": cut}
        if shot in ("cutout", "card", "top", "bottom", "corner", "none") and k and (role in ("rehook", "turn", "payoff") and energy != "calm" or not has_picture and k % 2):
            if turns:  # another colour now and then keeps the eyes awake
                scene["tone"] = turns[turned % len(turns)]
                turned += 1
        if not has_picture and k % 3 == 2:
            scene["ground"] = grounds[k // 3 % len(grounds)]
        scenes.append({**scene, "effects": wishes})
    return {"energy": energy, "goal": goal, "tail": tail, "scenes": scenes}


def _asked(rows: list[str], tongue: Language, ends: set[int] | None = None) -> str:
    """The question in some captions, in two rows. In English it often begins a caption or two before its mark.
    `ends` are the captions with which a sentence ends."""
    if tongue.code == "zh":
        return two_rows(next((r for r in rows if re.search("[？?]", r)), ""))
    ends = ends or set()
    for end in sorted(range(len(rows)), key=lambda j: ("?" not in rows[j], -j)):
        if "?" not in rows[end] and not (end in ends and tongue.question.search(rows[end])):
            continue
        start = end
        while start and start - 1 not in ends and not re.search("[!?]", rows[start - 1]) and length(" ".join(rows[start - 1 : end + 1])) <= 18:
            start -= 1
        whole = " ".join(rows[start : end + 1])
        if start and start - 1 not in ends and not tongue.question.search(whole):  # too long, and what is left makes no sense alone
            continue
        return two_rows(whole.rstrip("?") + "?")
    return ""


def _unseen(part: list[Cue], wishes: list[dict], word: str, scenes: list[dict], used: dict[str, int], seconds: float, energy: str, tongue: Language) -> list[dict]:
    """A scene of a sound recording. There is no face to look at, so the spoken words themselves are the picture, in turn
    with symbols, figures and other ways to set a word."""
    before, said = [e.get("use") for s in scenes[-1:] for e in s["effects"]], [c.text.replace("*", "") for c in part]
    main = wishes[0] if wishes and wishes[0]["use"] in ("steps", "count", "icons", "rehook") else None
    if not main and "words" not in before:
        main = {"use": "words", "lines": said}
    if not main:
        pieces = [w for t in said for a, b in word_spans(t) if (w := t[a:b].strip("？！?! ")) and w.lower() not in tongue.dull and 1.5 <= length(w) <= 5]
        if pieces and (find(pieces[0], part) or 1e9) - part[0].t0 > 1.0:  # nothing would lie there for too long
            pieces = []
        ways = {"typed": {"text": _short(" ".join(said), 12)}, "echo": {"text": word}, "slam": {"text": word}, "ribbon": {"text": word}}
        if len(pieces) >= 3:
            ways["pile"] = {"words": list(dict.fromkeys(pieces))[:5]}
        way = min(ways, key=lambda q: (used.get(q, 0), list(ways).index(q)))
        main = {"use": way, **ways[way]}
        used[way] = used.get(way, 0) + 1
    out = [main]
    then = next((j for j in range(1, len(part)) if part[j].t0 - part[0].t0 > 1.3 and part[j].id != part[j - 1].id), None)
    if main["use"] in ("rehook", "typed", "echo", "slam", "ribbon") and then and part[-1].t1 - part[0].t0 > ENERGY[energy]["change"] * 0.9:
        main["until"] = said[then].rstrip("？！?!")  # a long scene goes on with the words themselves
        return [main, {"use": "words", "lines": said[then:]}]
    often = {"wave": effects.habit("wave", seconds) + 4, "shake": effects.habit("shake", seconds), "burst": effects.habit("burst", seconds), "ticker": 2}
    left = [q for q in often if used.get(q, 0) < often[q] and (q not in before or q == "shake")]
    if energy != "calm" and left:
        partner = min(left, key=lambda q: used.get(q, 0) / often[q])
        out.append({"use": partner, **({"text": word} if partner == "ticker" else {})})
        used[partner] = used.get(partner, 0) + 1
    return out


def _hook(cues: list[Cue], ends: set[int] | None = None) -> str:
    """A first line for the first screen: the sharpest question of the opening third, or the first words."""
    if not cues:
        return ""
    tongue = _tongue(cues)
    text = [c.text.replace("*", "") for c in cues]
    early = min(len(text), max(4, round(len(text) * 0.45)))
    line = _asked(text[:early], tongue, ends).replace("\n", " ") if tongue.code != "zh" else ""
    for k in range(early if tongue.code == "zh" else 0):
        if text[k].endswith("？") or tongue.question.search(text[k]):
            a = b = k
            while b + 1 < len(text) and not text[b].endswith("？") and length("".join(text[a : b + 2])) <= 12:
                b += 1
            if not text[b].endswith("？") and not tongue.question.search(text[k]):
                continue
            while a > 0 and cues[a - 1].id == cues[a].id and length("".join(text[a - 1 : b + 1])) <= 13:
                a -= 1
            joined = "".join(text[a : b + 1]).partition("？")[0]
            if length(joined) >= 4:
                line = joined + "？"
                break
    line = tongue.trail.sub("", tongue.lead_in.sub("", line))
    if not line and tongue.code != "zh":  # a sentence runs over several captions: as many of them as two rows can hold
        b = 0
        while b + 1 < len(text) and b not in (ends or ()) and length(tongue.join(text[: b + 2])) <= 18:
            b += 1
        line = tongue.join(text[: b + 1])
    if not line:  # no question: whole captions only, because a sentence that breaks off looks like a mistake
        long = [k for k in range(min(early + 1, len(text))) if length(text[k]) >= 4]
        point = next((k for k in long if "*" in cues[k].text), None)
        first = next((k for k in long if point is None or k < point), None)
        if first is not None and point is not None:
            return f"{text[first]}\n*{text[point]}*"
        line = text[first if first is not None else point or 0]
    return hook_rows(three_rows(line) if tongue.code != "zh" and len(line) > 24 else two_rows(line))


def hook_rows(line: str) -> str:
    """The opening line in one or two rows (written with | or a real line break). The second usually carries the point."""
    rows = [r.strip() for r in re.split(r"[|｜／\n]| / ", line.strip()) if r.strip()]
    if any("*" in r for r in rows):
        return "\n".join(rows)
    return "\n".join([*rows[:-1], f"*{rows[-1]}*"]) if rows else line


def openings(cues: list[Cue], ends: set[int] | None = None) -> list[str]:
    """Rough starting points for the opening line. The AI should write better ones."""
    if not cues:
        return []
    text, tongue = [c.text.replace("*", "") for c in cues], _tongue(cues)
    asked = [q for k, t in enumerate(text) if re.search("[？?]", t) and length(q := _asked(text[: k + 1], tongue, ends)) >= 5][:1]
    figure = [" ".join(text[k : k + (1 if tongue.code == "zh" or k in (ends or ()) else 2)]) for k, t in enumerate(text) if numbers(t) and length(t) >= 4][:1]
    return list(dict.fromkeys([_hook(cues, ends).replace("*", ""), *asked, *[two_rows(_short(t, 14)) for t in [*figure, " ".join(text[:2])]]]))[:3]


def sentence_ends(cues: list[Cue], words: list[dict], ids: dict[str, dict]) -> set[int]:
    """The captions with which a sentence ends in the recording: at a full stop, or where the speaker rests."""

    def over(k: int) -> bool:
        if k + 1 < len(cues) and cues[k + 1].id == cues[k].id:
            return False
        after = ids[cues[k].id.split("+")[-1]]["to"]
        return words[after - 1]["p"][:1] in tuple("。？！.?!") or after >= len(words) or words[after]["a"] - words[after - 1]["b"] > 0.7

    return {k for k in range(len(cues)) if over(k)}
