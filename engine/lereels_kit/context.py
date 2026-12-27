# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Ground an assistant's spelling decisions in one recording. No model calls or file writes."""

from __future__ import annotations

import json
import re
from collections import defaultdict

from . import Problem, script
from .languages import CHINESE
from .phonetics import english_alternatives, is_homophone
from .text import CJK, MEASURES, amounts, han_names, joined, negations, numbers, places, simplified_left, units


def sound_hints(take):
    """Offer candidates, including disagreements that sound identical to the listeners."""
    words = take["words"]
    hints = []
    for line in take["lines"]:
        for i in range(line["from"], line["to"]):
            word = words[i]
            if alternative := word.get("sound_alike"):
                end = i + alternative["length"]
                before = "".join(w["t"] for w in words[i:end])
                if before != alternative["text"]:
                    hints.append({"id": line["id"], "heard": before, "other": [alternative["text"]], "source": "second listener"})
            if take["language"] == "en" and (others := english_alternatives(word["t"])):
                hints.append({"id": line["id"], "heard": word["t"], "other": list(others), "source": "possible spellings"})
    return hints


def read_proposal(stream):
    """Use stdin, never an executable command or a path supplied in a transcript."""
    if stream.isatty():
        raise Problem("Pipe one JSON object from the assistant into --context.")
    data = stream.read(131073)
    if len(data.encode("utf-8")) > 131072:
        raise Problem("Keep the editorial proposal under 128 KiB.")

    def fields(items):
        if len(dict(items)) != len(items):
            raise Problem("Duplicate field in the editorial proposal.")
        return dict(items)

    try:
        proposal = json.loads(data, object_pairs_hook=fields)
    except (ValueError, RecursionError):
        raise Problem("Expected one JSON object with revision, claim, anchors and edits.") from None
    if not isinstance(proposal, dict):
        raise Problem("The editorial proposal must be a JSON object.")
    return proposal


def _plain(value, limit=320):
    return isinstance(value, str) and 0 < len(value) <= limit and value.isprintable() and value.strip() == value


def _validate(proposal, revision, source):
    if not isinstance(proposal, dict) or set(proposal) != {"revision", "claim", "anchors", "edits"}:
        raise Problem("Supply revision, claim, anchors and edits only.")
    if proposal["revision"] != revision:
        raise Problem("The transcript or script changed. Read the current version and reconsider the corrections.")
    if not _plain(proposal["claim"]) or not units(proposal["claim"]):
        raise Problem("State the supported point of this recording in one short sentence.")
    anchors, edits = proposal["anchors"], proposal["edits"]
    if (not isinstance(anchors, list) or not anchors or not all(isinstance(k, str) and k in source for k in anchors)
            or len(set(anchors)) != len(anchors)):
        raise Problem("Cite distinct, original line IDs for the claim and its limits.")
    if not isinstance(edits, list) or len(edits) > len(source):
        raise Problem("Supply an array with at most one spelling decision per original line.")
    targets = set()
    for change in edits:
        if (not isinstance(change, dict) or set(change) != {"id", "before", "after", "evidence", "reason"}
                or not all(_plain(v, 320 if k == "reason" else 64) for k, v in change.items())
                or not units(change["reason"])):
            raise Problem("Each edit needs id, before, after, evidence and a short reason.")
        key = change["id"]
        if key in targets or key not in source:
            raise Problem("Use one edit per original line ID.")
        if change["evidence"] not in anchors or change["evidence"] == key:
            raise Problem("Cite a different supporting line from the anchors for every edit.")
        targets.add(key)
    if any(change["evidence"] in targets for change in edits):
        raise Problem("Support a spelling with an independent line, not another proposed correction.")


# Similar sounds can express opposite advice. Compare the edited position,
# not just the total number of negatives in a sentence.
_PROTECTED = frozenset("零〇一二三四五六七八九十兩百千萬億第半正負不沒無非未別勿莫禁否只才僅除若或許須需限應可必最超至少多更買賣增減升降左右前後高低")
_IDENTITY = re.compile(r"(?:姓名|姓|叫|名字|綽號|品牌|公司|地名|人名|我是|名叫|named|called|my name is|brand)\s*[:：]?\s*$", re.I)


_FIXED_PHRASES = {
    "應該", "應當", "務必", "可以", "不得", "可能", "必須", "如果", "除非", "否則", "才會", "不可以",
    "上午", "下午", "中午", "凌晨", "晚上", "早上", "小時", "美金", "美元", "日圓", "台幣", "臺幣",
    "公升", "毫升", "小於", "大於", "等於", "之前", "之後", "公斤", "每年", "每月", "每天",
}
_UNITS = set(CHINESE.units) | set(MEASURES) | {"byte", "bytes", "bit", "bits", "hertz", "watts"}
_FIXED_PHRASES.update(w for w in _UNITS if len(w) > 1 and not w.isascii())


def _overlap(tokens, phrase, changed):
    """Match whole words across cue boundaries, including a term that an edit would create."""
    size = len(phrase)
    return bool(size) and any(
        tokens[k:k + size] == phrase and any(k <= i < k + size for i in changed)
        for k in range(max(0, min(changed) - size + 1), min(max(changed) + 1, len(tokens) - size + 1))
    )


def _protected(take, start, before, after, original, revised):
    language = take["language"]
    old, new = units(before), units(after)
    if not old or len(old) != len(new):
        return True
    targets = [u.casefold() for u in take.get("terms", []) if u]
    # Include the longest glossary entry and the preceding words, even
    # when a name, unit or condition begins at the end of another cue.
    terms = [units(t) for t in targets]
    radius = max(6, max(map(len, terms), default=0))
    left = max(0, start - radius)
    nearby = [w["t"].casefold() for w in take["words"][left:start + len(old) + radius]]
    offset = start - left
    revised_tokens = nearby.copy()
    revised_tokens[offset:offset + len(old)] = [w.casefold() for w in new]
    changed = {offset + i for i, (a, b) in enumerate(zip(old, new)) if a != b}
    if not changed or nearby[offset:offset + len(old)] != [w.casefold() for w in old]:
        return True
    for tokens in (nearby, revised_tokens):
        if any(_overlap(tokens, term, changed) for term in terms):
            return True
        if language == "zh" and any(_overlap(tokens, list(t), changed) for t in _FIXED_PHRASES):
            return True
        for i in changed:
            if tokens[i] in _UNITS and (language == "en" or (i and re.search(r"[0-9一二兩三四五六七八九十百千萬億每半幾]", tokens[i - 1]))):
                return True
    preceding = joined(nearby[:offset])

    if any(test(original) != test(revised) for test in (amounts, numbers, places, negations)):
        return True
    if _IDENTITY.search(preceding):
        return True
    if language == "en":
        return not (before.islower() and after.islower()) or "one" in (before, after)
    changed = {c for a, b in zip(before, after) if a != b for c in (a, b)}
    if changed & (_PROTECTED | MEASURES.keys()) or simplified_left(after):
        return True
    return bool(han_names(original) or han_names(revised))


def _position(text, before, language, span, notes):
    if language == "en":
        # A substring of a contraction, name or hyphenated word is not a word.
        pattern = rf"(?<![\w'’./-]){re.escape(before)}(?![\w'’./-])"
    elif language == "zh" and re.fullmatch(f"[{CJK}]{{1,7}}", before):
        pattern = re.escape(before)
    else:
        return None
    starts = [m.start() for m in re.finditer(f"(?={pattern})", text)]
    if len(starts) > 1 and len(notes) == 1:
        # The second reader may have located a single disputed occurrence.
        # _matching_note still has to verify its exact span and both spellings.
        starts = [k for k in starts if span["from"] + len(units(text[:k])) == notes[0]["from"]]
    return starts[0] if len(starts) == 1 else None


def _matching_note(take, span, notes, before, after, offset, note):
    """Resolve only a single exact auto-generated alternative, never a user's comment."""
    if not notes:
        return not note
    if len(notes) != 1 or note != f"? {before} / {after}":
        return False
    item = notes[0]
    return (not any(item.get(k) for k in ("uncertain", "number", "added")) and item["alt"] == after
            and item["from"] == span["from"] + offset and item["to"] == item["from"] + len(units(before))
            and item["to"] <= span["to"] and script._caption(take["words"][item["from"]:item["to"]]) == before)


def _replace(take, span, raw, original, change, notes):
    """Return a single corrected raw line or a reason to leave it untouched."""
    language = take["language"]
    before, after = change["before"], change["after"]
    fields = [s.strip() for s in raw.split("|")]
    if len(fields) not in (3, 4) or fields[0] != span["id"] or fields[2] != original:
        return None, "Edited or joined line"
    pos = _position(original, before, language, span, notes)
    if pos is None or not is_homophone(before, after, language):
        return None, "Not a unique, supported sound-alike"
    revised = original[:pos] + after + original[pos + len(before):]
    offset = len(units(original[:pos]))
    if _protected(take, span["from"] + offset, before, after, original, revised):
        return None, "Check a name, term, amount, unit or qualification"
    if not _matching_note(take, span, notes, before, after, offset, fields[3] if len(fields) == 4 else ""):
        return None, "Conflicting reading or existing note"
    if not script.fits_caption(revised) or script.short_lines(revised) != [revised]:
        return None, "Requires a new caption break"
    return " | ".join([fields[0], fields[1], revised]), revised


def contextual_copy(proposal, revision, text, take, source):
    """The assistant supplies meaning. Enforce the evidence, spelling and timing contract locally."""
    _validate(proposal, revision, source)
    current, old_review = script.read(text, take)
    by_id = defaultdict(list)
    for line in current:
        for key in line.ids:
            by_id[key].append(line)
    for key in proposal["anchors"]:
        found = by_id[key]
        if len(found) != 1 or found[0].id != key or found[0].plain != source[key]["text"]:
            raise Problem("The supporting lines must be present in their original wording.")
    raw = text.splitlines(keepends=True)
    spans = {s["id"]: s for s in take["lines"]}
    repairs, deferred = [], []
    for item in proposal["edits"]:
        key, evidence = item["id"], item["evidence"]
        span = spans[key]
        support = spans[evidence]
        found = by_id[key]
        if (len(found) != 1 or found[0].id != key or source[key]["uncertain"]
                or source[evidence]["uncertain"] or by_id[evidence][0].note.startswith("?")
                or any(n["from"] < support["to"] and n["to"] > support["from"] for n in take["notes"])):
            deferred.append({"id": key, "reason": "Recheck the original line and its evidence"})
            continue
        index = found[0].row - 1
        body = raw[index].rstrip("\r\n")
        notes = [n for n in take["notes"] if n["from"] < span["to"] and n["to"] > span["from"]]
        original = source[key]["text"]
        updated, result = _replace(take, span, body, original, item, notes)
        if updated is None:
            deferred.append({"id": key, "reason": result})
            continue
        raw[index] = updated + raw[index][len(body):]
        repairs.append({"id": key, "before": original, "after": result, "reason": item["reason"], "evidence": evidence})

    revised = "".join(raw)
    checked, new_review = script.read(revised, take)

    def alignment(lines):
        return [(line.ids, line.words, [i for _, i in line.timed]) for line in lines]

    if (alignment(current) != alignment(checked) or set(new_review.stop) - set(old_review.stop)
            or set(new_review.ask) - set(old_review.ask)):
        raise Problem("A proposed correction changes timing or needs review. Recheck it before creating a copy.")
    return revised, repairs, deferred
