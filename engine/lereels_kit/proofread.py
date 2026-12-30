# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Give an editor the whole source and traceable local evidence. Never invent a takeaway or approve an edit."""

from __future__ import annotations

import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path
from shlex import quote

import numpy as np

from . import Problem, listen, media, script
from .context import contextual_copy, sound_hints
from .project import Project, recording_digest
from .text import is_han, likeness, negations, units


def _ids(value, source):
    keys = list(dict.fromkeys(part.strip().zfill(3) for part in value.split(",")))
    if any(not re.fullmatch(r"[0-9]{1,4}", part.strip()) for part in value.split(",")) or any(k not in source for k in keys):
        raise Problem("Choose original line IDs separated by commas, for example 001,003.")
    return keys


def _source(take):
    """Use the take's original numbering. Redrafting would invalidate references in older projects."""
    words, rows = take["words"], {}
    notes = sorted(take["notes"], key=lambda n: n["from"])
    pos, uncertain_until = 0, 0
    for line in take["lines"]:
        a, b = line["from"], line["to"]
        part = words[a:b]
        key = line["id"]
        if not (0 <= a < b <= len(words)) or key in rows:
            raise Problem("Check the original transcript and its line ranges.")
        alternatives = []
        while pos < len(notes) and notes[pos]["from"] < b:
            note = notes[pos]
            start, end = note["from"], note["to"]
            if note.get("uncertain"):
                uncertain_until = max(uncertain_until, end)
            heard = script._caption(words[start:end])
            other = note["alt"]
            alternatives.append({
                "heard": heard, "other": other, "added": note.get("added", False),
                "number": bool(note.get("number")), "uncertain": bool(note.get("uncertain")),
                "polarity": negations(heard) != negations(other) if not note.get("added") else bool(negations(other)),
            })
            pos += 1
        rows[key] = {"id": key, "start": part[0]["a"], "end": part[-1]["b"],
                     "text": script._caption(part), "alternatives": alternatives, "uncertain": uncertain_until > a}
    return rows


def _terms(terms, source):
    """A possible spelling from this project's vocabulary is a lead, never sufficient to replace speech."""
    hints = []
    tokens = [(row["id"], u) for row in source.values() for u in units(row["text"])]
    for term in dict.fromkeys(terms):
        target = units(term)
        if not target:
            continue
        for i in range(len(tokens) - len(target) + 1):
            span = tokens[i : i + len(target)]
            seen = [u for _, u in span]
            if seen == target:
                continue
            if all(a.casefold() == b.casefold() or (is_han(a) and is_han(b) and likeness(a, b) >= 0.95)
                   for a, b in zip(seen, target)):
                hints.append({"ids": list(dict.fromkeys(k for k, _ in span)), "heard": seen, "term": term})
    return hints


def _copy(text, take, source, lines):
    """Only alter whole, unedited rows with exactly one matching generated question. Never clear a human note."""
    raw = text.splitlines(keepends=True)
    by_id = defaultdict(set)
    for line in lines:
        for key in line.ids:
            by_id[key].add(line.row)
    protected = {u.lower() for t in take.get("terms", []) for u in units(t)}
    protected.update(w["t"].lower() for w in take["words"] if w["t"] != w["t"].lower())
    repairs = []
    for key, row in source.items():
        if row["uncertain"] or len(by_id[key]) != 1 or len(row["alternatives"]) != 1:
            continue
        index = next(iter(by_id[key])) - 1
        alt = row["alternatives"][0]
        if any(alt[x] for x in ("added", "polarity", "number", "uncertain")):
            continue
        word, other = alt["heard"], alt["other"]
        if not script.repeated_spelling(word, other, protected):
            continue
        body = raw[index].rstrip("\r\n")
        fields = [s.strip() for s in body.split("|")]
        if len(fields) != 4 or fields[0] != key or fields[2:] != [row["text"], f"? {word} / {other}"]:
            continue
        pattern = rf"(?<![\w'’-]){word}(?![\w'’-])"
        if len(re.findall(pattern, row["text"])) != 1:
            continue
        revised = re.sub(pattern, other, row["text"])
        raw[index] = " | ".join([key, fields[1], revised]) + raw[index][len(body):]
        repairs.append({"id": key, "before": row["text"], "after": revised, "reason": "repeated letters + second reading"})
    return "".join(raw), repairs


def _relisten(project, take, rows):
    if len(rows) > 12:
        raise Problem("Choose at most 12 original lines for one replay.")
    if not project.sound.is_file() or project.sound.is_symlink():
        raise Problem("Restore the project's own audio before replaying a line.")
    sound = np.load(project.sound, mmap_mode="r", allow_pickle=False)
    duration = len(sound) / media.RATE
    windows = [(max(0, r["start"]), min(duration, r["end"])) for r in rows]
    readings = listen.relisten(sound, media.RATE, take["language"], windows)
    for row, found in zip(rows, readings, strict=True):
        row["readings"] = found


def _evidence(source, lines, keys):
    """Flag missing or changed support without inferring speaker intent from word overlap."""
    result = []
    for key in keys:
        written = [x.plain for x in lines if key in x.ids]
        original = source[key]["text"]
        tokens = [u for text in written for u in units(text)]
        # Compare written signs, units and qualifiers too. Word tokenizers can drop a minus or currency sign.
        same = re.sub(r"\s+", "", original) == re.sub(r"\s+", "", "".join(written)) and units(original) == tokens
        result.append({"id": key, "text": original, "current": written,
                       "status": "missing" if not tokens else "kept" if same else "changed"})
    return result


def _delivery(source, language):
    """Measure gaps in the original speech, independent of script edits or the creator's identity."""
    rows = list(source.values())
    if not rows or rows[-1]["end"] <= rows[0]["start"]:
        return {}
    span = rows[-1]["end"] - rows[0]["start"]
    count = sum(len(units(row["text"])) for row in rows)
    gaps = [{"after": a["id"], "seconds": round(b["start"] - a["end"], 2)}
            for a, b in zip(rows, rows[1:]) if b["start"] - a["end"] >= 0.25]
    rate = "han_per_minute" if language == "zh" else "words_per_minute"
    return {rate: round(count * 60 / span), "pauses": sorted(gaps, key=lambda gap: -gap["seconds"])[:3]}


def inspect(folder, name=None, relisten=None, save_as=None, expect=None, anchors=None, context=None, original=None):
    project = Project.open(folder, name)
    if not project.script.is_file():
        raise Problem(f"Missing script: {project.script.name}. Choose a version with a script.")
    data, raw = project.take_file.read_bytes(), project.script.read_bytes()
    revision = hashlib.sha256((name or "").encode() + b"\0" + data + b"\0" + raw).hexdigest()
    if expect is not None and revision != expect:
        raise Problem("The transcript or script changed. Read the current version before making a copy.")
    take, text = json.loads(data), raw.decode("utf-8")
    if original is not None:
        from .preflight import primary

        if not take.get("recording_sha256"):
            raise Problem("This older project has no source fingerprint. Check the working copy with the speaker or listen into a fresh folder.")
        if recording_digest(primary(original)) != take["recording_sha256"]:
            raise Problem("Different recording. Stop here and select its matching project or listen into a fresh folder.")
    source = _source(take)
    lines = script.parse(text)
    if any(k not in source for line in lines for k in line.ids):
        raise Problem("The script refers to a line outside this recording. Check its original IDs.")
    if relisten is not None:
        _relisten(project, take, [source[k] for k in _ids(relisten, source)])
    evidence = _evidence(source, lines, _ids(anchors, source)) if anchors is not None else []
    revised, repairs = _copy(text, take, source, lines)
    deferred = []
    if context is not None:
        if relisten is not None or anchors is not None:
            raise Problem("Review the source separately before applying contextual corrections.")
        revised, changes, deferred = contextual_copy(context, revision, revised, take, source)
        repairs.extend(changes)
        evidence = _evidence(source, lines, context["anchors"])
    report = {
        "schema": 1, "revision": revision, "version": name, "language": take["language"],
        "status": "missing" if any(r["status"] == "missing" for r in evidence) else "review",
        "source_verified": True if original is not None else None, "delivery": _delivery(source, take["language"]),
        "recording": take.get("recording"), "recording_seconds": take.get("seconds"),
        "source": list(source.values()), "terms": take.get("terms", []),
        "term_hints": _terms(take.get("terms", []), source),
        "script": [{"id": line.id, "text": line.text, "note": line.note} for line in lines],
        "sound_hints": sound_hints(take),
        "deferred": deferred,
        "repairs": repairs, "anchors": evidence, "saved_as": save_as,
    }
    # Finish validation before creating any file. The report always describes the input revision.
    json.dumps(report, allow_nan=False)
    project.unchanged()
    if save_as is not None:
        project.script_copy(save_as, revised)
    return report


def summary(report):
    rows = ["Check the recording and topic against the request. Keep one supported takeaway and its qualifications."]
    if report.get("recording"):
        rows.append(f"Recording: {report['recording']!r} ({report['recording_seconds']} s)")
    if report.get("source_verified"):
        rows.append("The selected recording matches this project's original file.")
    delivery = report.get("delivery", {})
    for field, unit in (("words_per_minute", "words"), ("han_per_minute", "characters or mixed words")):
        if field in delivery:
            rows.append(f"Approx. {delivery[field]} {unit}/min in this take, including internal pauses.")
    for gap in delivery.get("pauses", []):
        rows.append(f"  {gap['seconds']} s gap after {gap['after']}. Check the timing against the speaker's intent.")
    for item in report["source"]:
        rows.append(f'{item["id"]}  {item["start"]:.1f}s  {item["text"]}')
        for alt in item["alternatives"]:
            rows.append(f'  check {alt["heard"]} / {alt["other"] or "(no second reading)"}')
        for voice in item.get("readings", []):
            rows.append(f'  {voice["model"]} {voice["start"]:.1f}–{voice["end"]:.1f}s  {voice["text"]}')
    for hint in report["term_hints"]:
        rows.append(f'Check spelling near {"+".join(hint["ids"])}: {hint["term"]}')
    for hint in report["sound_hints"]:
        rows.append(f'{hint["id"]}  {hint["heard"]} / {", ".join(hint["other"])} ({hint["source"]}, check in context)')
    for item in report["deferred"]:
        rows.append(f'{item["id"]}  Left unchanged: {item["reason"]}')
    for change in report["repairs"]:
        rows.append(f'{change["id"]}  {change["before"]} → {change["after"]}')
    for item in report["anchors"]:
        rows.append(f'Support {item["id"]}: {item["status"]}')
    name = report["saved_as"]
    if name:
        rows.append(f"Created {name}.txt with {len(report['repairs'])} spelling repairs. Continue with --name {quote(name)}.")
    else:
        rows.append("Read only. Use --json for the current script and all source evidence.")
    rows.append("Check meaning and unresolved readings with the recording. This is not export approval.")
    return "\n".join(rows)
