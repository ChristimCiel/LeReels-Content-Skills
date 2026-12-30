# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Read-only reports. A review names one particular edit and never changes the storyboard."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from pathlib import Path
from urllib.parse import urlsplit

import cv2

from . import Problem, __version__, script
from .receipt import shown
from .project import Opened, account, judge, recording_digest
from .versions import referenced_assets

CODES = {"pass": 0, "blocked": 1, "error": 2, "needs_review": 3}


def revision(opened: Opened, job, receipt: list[dict], corrections: list) -> str:
    """Bind the decision to both the inputs and the text the speaker actually saw."""
    project = opened.project
    files = [Path(job.script) if job.script else project.script, project.take_file, project.sound]
    for path in (project.picture, project.photo):
        if path.is_file():
            files.append(path)
    for name in sorted(set(referenced_assets(opened.board.raw))):
        files.append(project.folder / Path(name).expanduser())
    # Phone clips may use a normalized working copy. Review what the renderer actually opens too.
    files.extend(sorted({clip.file for clip in opened.stage.cutaways.values() if clip.file.parent != project.folder}))
    state = [__version__, project.name, opened.board.raw, opened.look.raw, receipt, corrections]
    # A new line break or timing changes what the viewer sees, even with an unchanged source file.
    state.append([(cue.id, cue.text, cue.t0, cue.t1) for cue in opened.plan.cues])
    for file in files:
        if not file.is_file():
            raise Problem(f"Missing input: {file.name}")
        state.append(recording_digest(file))
    return hashlib.sha256(json.dumps(state, sort_keys=True, allow_nan=False).encode()).hexdigest()


def broll_notes(opened: Opened):
    """Repeat the same source and usage limits at review and render time."""
    for scene in opened.board.scenes:
        if "broll" in scene.raw:
            source = scene.raw["broll_source"]
            clip = scene.raw["broll"]
            terms = scene.raw.get("broll_terms", "")
            if not isinstance(terms, str) or "/" in clip or any(
                not field.isprintable() or "\\" in field or field.startswith(("/", "~/")) for field in (clip, source, terms)
            ):
                raise Problem("Use a local clip name and single-line public B-roll credits.")
            if source != "creator":
                url = urlsplit(source)
                if not url.hostname or url.username is not None or url.query or url.fragment:
                    raise Problem("Use a public HTTPS asset page without credentials, query or fragment.")
            usage = "creator footage" if source == "creator" else f"NON-COMMERCIAL ONLY · {source}"
            if terms:
                usage += f" · {terms}"
            yield f"Review B-roll {scene.t0:.2f}–{scene.t1:.2f}s: {clip} · {usage}"


def broll_header(video: Path) -> str:
    return f"LeReels B-roll · video SHA-256 {recording_digest(video)}"


def save_broll_notes(video: Path, notes: list[str], revision_id: str, approved: bool) -> None:
    status = "reviewed" if approved else "pending review"
    lines = [broll_header(video), f"Edit {revision_id} · {status}", *notes]
    video.with_suffix(".broll.txt").write_text("\n".join(lines) + "\n", "utf-8")


def questions(opened: Opened, findings, items, corrections) -> list[str]:
    """Return unanswered questions without reading the media again."""
    reasons = list(dict.fromkeys(findings.ask))
    if any(item.kind != "said" for item in items) or opened.board.raw.get("confirmed") or any(
        effect.get("confirmed") for scene in opened.board.scenes for effect in scene.raw.get("effects", [])
    ):
        reasons.append("Read the unspoken or manually confirmed text with the speaker.")
    reasons.extend(broll_notes(opened))
    manual = list(dict.fromkeys(line.id for line in opened.lines if script._confirmed(line)))
    if manual:
        reasons.append(f"Review manually confirmed script lines: {', '.join(manual)}.")
    if corrections:
        reasons.append("Check the corrected captions against the recording.")
    return reasons


def report(job, opened: Opened, reviewed: str | None = None) -> dict:
    findings = judge(opened)
    items, corrections = account(opened)
    receipt = [asdict(item) for item in items]
    key = revision(opened, job, receipt, corrections)
    reasons = questions(opened, findings, items, corrections)
    if reviewed is not None and reviewed != key:
        reasons.append("The reviewed revision does not match this edit. Review the current preview again.")
    if findings.stop:
        status = "blocked"
    elif reasons and reviewed != key:
        status = "needs_review"
    else:
        status = "pass"
    return {
        "schema": 1, "status": status, "revision": key, "reviewed": reviewed == key,
        "version": opened.project.name, "seconds": opened.plan.seconds,
        "blocked": list(dict.fromkeys(findings.stop)), "review": reasons, "tips": list(dict.fromkeys(findings.tips)),
        "receipt": receipt, "corrections": corrections,
    }


def emit(data: dict) -> int:
    print(json.dumps(data, ensure_ascii=False, allow_nan=False))
    return CODES[data["status"]]


def check(args, opener) -> int:
    """One JSON value on stdout even if an input cannot be opened."""
    try:
        job, opened = opener(args, 0.3)
        data = report(job, opened, args.reviewed)
    except (Problem, OSError, EOFError, cv2.error, ValueError, TypeError, KeyError, IndexError, AttributeError, ArithmeticError) as error:
        return emit({"schema": 1, "status": "error", "error": str(error)})
    return emit(data)


def compare(before: Opened, after: Opened) -> list[str]:
    """Use source line IDs rather than ordinal numbers. Describe edits, not encoded pixel differences."""
    def scenes(opened):
        return {tuple(c.id for c in s.cues): s for s in opened.board.scenes}

    def span(scene):
        return f"{scene.t0:.2f}-{scene.t1:.2f}s" if scene else "none"

    def globals_of(opened):
        return {k: v for k, v in opened.board.raw.items() if k != "scenes"}

    def captions(opened):
        # A split caption can reuse a source ID. Keep every display line in order.
        lines = {}
        for cue in opened.plan.cues:
            lines.setdefault(cue.id, []).append(cue.text)
        return lines

    differences = []
    if globals_of(before) != globals_of(after) or before.look.raw != after.look.raw:
        differences.append("Global settings or look changed. Review the whole video.")
    old_lines, new_lines = captions(before), captions(after)
    for line in dict.fromkeys([*old_lines, *new_lines]):
        old, new = old_lines.get(line, []), new_lines.get(line, [])
        if old != new:
            differences.append(f"Caption {line}: {old!r} -> {new!r}")
    first, second = scenes(before), scenes(after)
    for ids in dict.fromkeys([*first, *second]):
        a, b = first.get(ids), second.get(ids)
        if a and b and a.raw == b.raw and a.cues == b.cues and (
            a.index, a.seed, a.flip, a.shot, a.cut, a.t0, a.t1
        ) == (b.index, b.seed, b.flip, b.shot, b.cut, b.t0, b.t1):
            continue
        kind = "added" if not a else "removed" if not b else "timing changed" if span(a) != span(b) else "changed"
        differences.append(f"Lines {ids[0]}-{ids[-1]} {kind}: {span(a)} -> {span(b)}")
        if a and b:
            old, new = ([item.row for item in shown(scene)] for scene in (a, b))
            if old != new:
                differences.append(f"On-screen text: {old!r} -> {new!r}")
    if before.plan.frames != after.plan.frames or before.plan.pieces != after.plan.pieces:
        differences.append("The cut changed. Recheck later captions and sound.")
    return differences
