# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""The `lereels` command. Its answers are short, and each one says what to do next."""

from __future__ import annotations

import argparse
import errno
import json
import os
import re
import sys
import time
from pathlib import Path

from . import Problem, __version__

STEPS = """\
usage: lereels <command>

  doctor                      is everything installed?
  setup [--lang en|zh] [--ffmpeg]
                              download the speech models for English (267 MB) or Mandarin (241 MB), and FFmpeg if asked

  listen FILE [--out DIR] [--terms A,B] [--lang en|zh] [--photo FACE.jpg]
                              read a video or a sound recording once and write DIR/script.txt
  looks DIR [--feel bold|clean|story|tech] [--hook "FIRST ROW|SECOND ROW"] [--count 4] [--again N]
                              draw new looks on the person's own picture: DIR/looks.jpg
  plan DIR --energy high|normal|calm --goal comment|save|follow|share|link|remember [--look A|mine] [--hook "…|…"]
                              the first complete storyboard: DIR/board.json
  plan DIR --captions [--pace original|calm|normal|tight] [--look A]
                              only captions on the full picture, no effects
  check DIR                   is it true, can it be read, will people stay?
  preview DIR                 the storyboard as one picture, and the receipt: DIR/preview.jpg, DIR/receipt.jpg
  receipt DIR                 everything on the screen, and where it was said: DIR/receipt.jpg
  frames DIR SCENE            ten stills of one scene, to see how something moves: DIR/frames.jpg
  render DIR [--draft]        the finished video, captions file, cover and receipt, then checked again
  keep DIR                    remember this look: `looks` offers it first next time, and `--look mine` uses it
  srt DIR                     only the captions file, without a video

  effects [NAME]              the built-in effects; with a name, its layers as a start for your own
  icons WORD                  symbols for a word (in English)
  sounds                      the sound effects
  selftest                    does this computer draw what the released version draws?

Several videos from one recording: copy the lines for the second one from DIR/script.txt into DIR/b.txt and add
`--name b` to every command. It gets files of its own: b.json, b-look.json, b-preview.jpg, b.mp4.
"""
_LETTERS = "ABCDEFGH"


def _open(args, scale: float = 1.0):
    from .project import open_stage
    from .render import Job

    job = Job(args.folder, args.script, args.board, args.look, None, scale, args.video)
    return job, open_stage(job)


def _next(args, step: str) -> str:
    """The command for the next step, for the same video."""
    return f"`lereels {step} {args.folder}" + (f" --name {args.video}`" if args.video else "`")


def _tell(review, plan) -> None:
    from .media import FPS

    for title, notes in (("FIX", review.stop), ("ASK THE PERSON", review.ask), ("TIP", review.tips)):
        for note in dict.fromkeys(notes):
            print(f"{title}: {note}")
    if not review.stop:
        whole = plan.seconds - plan.tail / FPS + plan.removed
        print(f"OK: {plan.seconds:.1f} s of video from {whole:.1f} s of recording, {len(plan.cues)} captions, all short enough to read")


def _doctor() -> int:
    from . import listen, media

    fine = True
    print(f"LeReels Content Skills {__version__}, Python {sys.version.split()[0]}, {os.cpu_count()} cores")
    try:
        print(f"ok       FFmpeg: {media.ffmpeg()}")
        if "libx264" not in media.run("-encoders").stdout.decode("utf-8", "replace"):
            fine = False
            print("MISSING  this FFmpeg cannot write H.264 (libx264). Run `lereels setup --ffmpeg` for a copy that can.")
    except Problem as problem:
        fine = False
        print(f"MISSING  {problem}")
    ready = [code for code in listen.PAIRS if not listen.missing_models(code)]
    for code in listen.PAIRS:
        size, name = listen.megabytes(listen.missing_models(code)), listen.SPOKEN[code]
        if not size:
            print(f"ok       speech models for {name}")
        else:
            print(f"{'-      ' if ready else 'MISSING'}  speech models for {name} ({size} MB, from github.com/k2-fsa/sherpa-onnx): `lereels setup --lang {code}`")
    fine = fine and bool(ready)
    print("READY" if fine else "Ask the person before installing anything, and tell them the size.")
    return 0 if fine else 1


def _setup(language: str, ffmpeg: bool) -> int:
    from . import listen, media
    from .project import own_mark

    if ffmpeg:
        mark = media.home() / "own-ffmpeg"
        mark.parent.mkdir(parents=True, exist_ok=True)
        mark.touch()
        print("A private FFmpeg will be used from the next command on.")
    listen.download_models(language)
    own_mark()
    print(f"The speech models for {listen.SPOKEN[language]} are ready.")
    return 0


def _listen(args) -> int:
    from .project import start

    terms = [t.strip() for t in re.split(r"[,，、]", args.terms or "") if t.strip()]
    project = start(args.file, args.out, terms, args.lang, args.photo)
    print(f"NEXT: correct {project.script} (it is the edit: delete a line and it is cut), then `lereels looks {project.folder}`")
    return 0


def _looks(args) -> int:
    from .languages import FEELS, of
    from .looks import DIRECTIONS, Look
    from .plan import first_board
    from .project import Project, cut_script, kept, open_stage
    from .render import Job, looks_sheet

    feel = FEELS.get((args.feel or "").lower())
    if args.feel and not feel:
        raise Problem(f"`--feel` is one of: {', '.join(dict.fromkeys(FEELS.values()))}")
    project = Project.open(args.folder, args.video)
    take = project.take()
    offers, own = project.draw_looks(max(2, min(args.count, 6)), feel, args.again), kept() if not args.again else None
    if own:
        offers = [own, *offers[:-1]]
    _, _, plan = cut_script(project, take, Path(args.script) if args.script else project.script, "normal", 0.0)
    ids, stages = {x["id"]: x for x in take["lines"]}, []
    for raw in offers:
        draft = first_board(plan.cues, take["words"], ids, Look(raw), "high", "comment", project.reel() is not None, 0.0, take.get("cut", True), args.hook)
        stages.append(open_stage(Job(args.folder, args.script, None, None, "normal", 0.3, args.video), raw_board=draft, raw_look=raw).stage)
    out = Path(args.out) if args.out else project.file("looks.jpg")
    looks_sheet(stages, out, own=bool(own))
    project.offers.write_text(json.dumps(offers, ensure_ascii=False), "utf-8")
    for letter, raw in zip(_LETTERS, offers):
        label, about = of(take["language"]).looks[raw["direction"]]
        print(f"{letter} {label} ({raw['direction']}, {DIRECTIONS[raw['direction']]['feel']}): {about}" + (". The look this person kept" if raw is own else ""))
    print(f"NEXT: show {out} and let the person choose a letter, more looks (--again {args.again + 1}), or say what should be different. Then {_next(args, 'plan')[:-1]} --look A --energy ... --goal ...`")
    return 0


def _plan(args) -> int:
    from .board import dump
    from .languages import FEELS
    from .looks import DIRECTIONS, Look
    from .media import FPS
    from .plan import first_board, openings, sentence_ends
    from .project import Project, cut_script, kept, remember

    project = Project.open(args.folder, args.video)
    take = project.take()
    sheet = next((p.offers for p in (project, Project(args.folder)) if p.offers.is_file()), None)  # a second video may take a style from the first sheet
    if args.look == "mine":
        raw = kept()
        if not raw:
            raise Problem("No look was kept yet. `lereels keep DIR` remembers the look of a video.")
    elif args.look and args.look.upper() in _LETTERS and sheet:
        offers = json.loads(sheet.read_text("utf-8"))
        k = _LETTERS.index(args.look.upper())
        if k >= len(offers):
            raise Problem(f"There are only {len(offers)} looks: {', '.join(_LETTERS[: len(offers)])}")
        raw = offers[k]
    elif args.look and Path(args.look).is_file():
        raw = json.loads(Path(args.look).read_text("utf-8"))
    elif project.look.is_file() and not args.look:
        raw = json.loads(project.look.read_text("utf-8"))
    else:
        word = (args.look or "").lower()
        feel = FEELS.get(word) or (word if word in DIRECTIONS else None)
        if word and not feel:
            raise Problem(f"There is no look `{args.look}`. Run {_next(args, 'looks')} and use a letter from it, or one of: {', '.join(dict.fromkeys([*FEELS.values(), *DIRECTIONS]))}")
        raw = project.draw_looks(1, feel)[0]
    if project.board.exists() and not args.force:
        raise Problem(f"{project.board} already exists. Edit it, or add --force to start the storyboard again.")
    project.look.write_text(json.dumps(raw, ensure_ascii=False, indent=1) + "\n", "utf-8")
    remember(raw["direction"])
    pace = args.pace or ("original" if args.captions else {"high": "tight"}.get(args.energy, "normal"))
    _, review, plan = cut_script(project, take, Path(args.script) if args.script else project.script, pace, 1.2)
    if not plan.cues:
        raise Problem("No caption matches the recording: " + "; ".join(review.stop[:3]))
    if args.captions:
        project.board.write_text(json.dumps({"rules": "captions", "pace": pace, "scenes": []}, ensure_ascii=False, indent=1) + "\n", "utf-8")
        print(f"{project.board}: captions only, {len(plan.cues)} of them, {plan.seconds - plan.tail / FPS:.0f} s, look {raw['direction']}, pace {pace}")
        print(f"NEXT: {_next(args, 'check')}, then {_next(args, 'preview')}")
        return 0
    ids = {x["id"]: x for x in take["lines"]}
    board = first_board(plan.cues, take["words"], ids, Look(raw), args.energy, args.goal, project.reel() is not None, 1.2, take.get("cut", True), args.hook)
    project.board.write_text(dump(board), "utf-8")
    print(f"{project.board}: {len(board['scenes'])} scenes, {plan.seconds:.0f} s, look {raw['direction']}, energy {args.energy}")
    for k, line in enumerate(openings(plan.cues, sentence_ends(plan.cues, take["words"], ids)), 1):
        print(f"opening {k} (only a start, write sharper ones): {line.replace(chr(10), ' / ')}")
    print(f"NEXT: this plan is safe but generic. Rewrite the words, let the person choose the opening line, and invent your own effects (skills/effects/SKILL.md). Then {_next(args, 'check')}.")
    return 0


def _check(args) -> int:
    from .project import account, judge

    _, opened = _open(args, 0.3)
    review = judge(opened)
    _tell(review, opened.plan)
    board = opened.board
    if board.raw.get("rules") == "captions":
        print("NEXT: " + ("fix these lines, then check again" if review.stop else f"{_next(args, 'preview')}, or {_next(args, 'srt')} for a captions file alone"))
        return 1 if review.stop else 0
    used = [e for s in board.scenes for e in s.raw.get("effects", [])]
    print(f"{len(board.scenes)} scenes, {len(used)} effects ({sum('made' in e for e in used)} of your own), {sum(s.role == 'rehook' for s in board.scenes)} rehooks, look {opened.look['direction']}")
    print(f"{_summary(account(opened)[0])} (`lereels receipt` lists them)")
    print("NEXT: " + ("fix these lines, then check again" if review.stop else _next(args, "preview")))
    return 1 if review.stop else 0


def _summary(items: list) -> str:
    fresh = sum(x.kind == "new" for x in items)
    return f"{len(items)} texts on the screen: {len(items) - fresh} were said, {fresh} were not"


def _slip(opened, out: Path) -> tuple[list, list[str]]:
    """Write the receipt as a picture."""
    from .project import account
    from .render import receipt

    items, changed = account(opened)
    receipt(opened.stage, items, changed, out)
    return items, changed


def _receipt(args) -> int:
    from .render import clock

    _, opened = _open(args, 0.3)
    out = Path(args.out) if args.out else opened.project.file("receipt.jpg")
    items, changed = _slip(opened, out)
    words = {"said": "SAID", "confirmed": "CONFIRMED", "new": "NOT SAID"}
    for x in items:
        when = clock(x.when)[:-2] if x.when is not None else "-"
        print(f"{words[x.kind]:9s} {when:>5s}  scene {x.scene}  {x.text}" + (f"  “{x.quote}”" if x.quote else ""))
    for change in changed:
        print(f"CORRECTED {change}")
    print(f"{out}: {_summary(items)}")
    print("NEXT: show it together with the storyboard, and ask the person to read what they did not say")
    return 0


def _keep(args) -> int:
    from .project import Project, kept_file

    project = Project.open(args.folder, args.video)
    if not project.look.is_file():
        raise Problem(f"{project.folder} has no look yet. Choose one with `lereels plan`.")
    kept_file().parent.mkdir(parents=True, exist_ok=True)
    kept_file().write_text(project.look.read_text("utf-8"), "utf-8")
    print(f"Kept in {kept_file()}. `lereels looks` offers it first from now on, and `lereels plan DIR --look mine` uses it. Delete that file to forget it.")
    return 0


def _preview(args) -> int:
    from .project import judge
    from .render import storyboard

    _, opened = _open(args, 0.35)
    review = judge(opened)
    _tell(review, opened.plan)
    out = Path(args.out) if args.out else opened.project.file("preview.jpg")
    for note in storyboard(opened.stage, out):
        print(note)
    if review.stop:
        print(f"NEXT: {out} is only for you. Fix the lines above before the person sees it")
        return 1
    if opened.board.raw.get("rules") != "captions":
        slip = opened.project.file("receipt.jpg")
        print(f"{slip}: {_summary(_slip(opened, slip)[0])}")
    print(f"NEXT: look at {out} yourself first. When it is good, show it with the receipt and let the person choose: render, another look, or change one scene")
    return 0


def _frames(args) -> int:
    from .render import strip

    _, opened = _open(args, 0.4)
    scenes = opened.board.scenes
    if args.at is not None:
        first, last = args.at, args.at + args.seconds
    else:
        if not 1 <= args.scene <= len(scenes):
            raise Problem(f"There are scenes 1 to {len(scenes)}")
        first, last = scenes[args.scene - 1].t0, scenes[args.scene - 1].t1
    out = Path(args.out) if args.out else opened.project.file("frames.jpg")
    strip(opened.stage, first, last, out)
    print(f"{out}: {first:.1f} to {last:.1f} s")
    return 0


def _render(args) -> int:
    import numpy as np

    from . import cut, render, verify
    from .project import judge

    job, opened = _open(args, 0.5 if args.draft else 1.0)
    review = judge(opened)
    _tell(review, opened.plan)
    if review.stop:
        return 1
    project, stage = opened.project, opened.stage
    out = Path(args.out) if args.out else project.file("draft.mp4") if args.draft else project.folder / f"{args.video or 'reel'}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    clock = time.time()
    light = render.video(job, stage, np.load(project.sound), out, project.work, quick=args.draft)
    if args.draft:
        print(f"{out}: a small draft in {time.time() - clock:.0f} s. Watch it with the person, then {_next(args, 'render')}")
        return 0
    render.cover(stage, out.with_name(out.stem + "-cover.jpg"))
    out.with_suffix(".srt").write_text(cut.srt(opened.plan.cues), "utf-8")
    if opened.board.raw.get("rules") == "captions":
        print(f"{out}: rendered in {time.time() - clock:.0f} s, with {out.stem}.srt and {out.stem}-cover.jpg")
    else:
        items, _ = _slip(opened, out.with_name(out.stem + "-receipt.jpg"))
        print(f"{out}: rendered in {time.time() - clock:.0f} s, with {out.stem}.srt, {out.stem}-cover.jpg and {out.stem}-receipt.jpg")
        print(_summary(items))
    report = verify.video(out, opened.plan, stage, opened.take["language"], light)
    for title, notes in (("ok      ", report.good), ("LOOK    ", report.look), ("FAILED  ", report.bad)):
        for note in notes:
            print(f"{title} {note}")
    return 1 if report.bad else 0


def _srt(args) -> int:
    from . import cut
    from .project import Project, cut_script

    project = Project.open(args.folder, args.video)
    _, review, plan = cut_script(project, project.take(), Path(args.script) if args.script else project.script, args.pace, 0.0)
    _tell(review, plan)
    if review.stop:
        return 1
    out = Path(args.out) if args.out else project.file("captions.srt")
    out.write_text(cut.srt(plan.cues), "utf-8")
    print(f"{out}: {len(plan.cues)} captions, timed for a video of {plan.seconds:.1f} s")
    return 0


def _effects(name: str | None) -> int:
    import inspect

    from . import effects, sample

    if not name:
        for key, make in effects.EFFECTS.items():
            print(f"{key:9s} {inspect.getdoc(make).splitlines()[0]}")
        print("\n`lereels effects NAME` shows its settings and its layers. Your own effects are written in the same layers: skills/effects/references/layers.md")
        return 0
    if name not in effects.EFFECTS:
        raise Problem(f"There is no effect `{name}`. Known: {', '.join(effects.EFFECTS)}")
    make = effects.EFFECTS[name]
    settings = [f"{p.name}" + ("" if p.default is inspect.Parameter.empty else f" = {p.default!r}") for p in list(inspect.signature(make).parameters.values())[1:] if p.kind is not p.VAR_KEYWORD]
    print(f"{name}: {inspect.getdoc(make)}")
    print(f"settings: {', '.join(settings)}")
    example = sample.EXAMPLES[name]
    print("in a storyboard: " + json.dumps({"use": name, **example}, ensure_ascii=False))
    print("what it is made of here (copy it, change it, give it a name: that is an effect of your own):")
    for part, rows in make(sample.scene(), **example).items():
        if isinstance(rows, list) and rows:
            print(f'"{part}": [')
            print(",\n".join("  " + json.dumps(_short_numbers(row), ensure_ascii=False) for row in rows))
            print("]")
    return 0


def _short_numbers(value):
    """The same description with numbers a person would write."""
    if isinstance(value, float):
        return round(value, 2) if value % 1 else int(value)
    if isinstance(value, dict):
        return {k: _short_numbers(v) for k, v in value.items() if v is not None}
    return [_short_numbers(v) for v in value] if isinstance(value, (list, tuple)) else value


def _icons(word: str) -> int:
    from .paint import icon_names

    known = icon_names()
    found = [n for n in known if word.lower() in n]
    if not found:
        import difflib

        found = difflib.get_close_matches(word.lower(), known, 12, 0.4)
    print(", ".join(found[:60]) or "nothing close; try another English word")
    return 0


def _sounds() -> int:
    from .sounds import LEVEL

    print(", ".join(LEVEL))
    return 0


def _selftest() -> int:
    from .sample import selftest

    return selftest()


def main(argv: list[str] | None = None) -> int:
    from .board import ENERGY
    from .effects import _ASKS
    from .languages import ENERGIES
    from .listen import PAIRS

    parser = argparse.ArgumentParser(prog="lereels", usage=STEPS.partition("usage: ")[2], add_help=True)
    commands = parser.add_subparsers(dest="command")
    for name in ("doctor", "sounds", "selftest"):
        commands.add_parser(name)
    fetch = commands.add_parser("setup")
    fetch.add_argument("--lang", choices=list(PAIRS), default="en")
    fetch.add_argument("--ffmpeg", action="store_true")
    commands.add_parser("effects").add_argument("name", nargs="?")
    commands.add_parser("icons").add_argument("word")
    hear = commands.add_parser("listen")
    hear.add_argument("file")
    hear.add_argument("--out")
    hear.add_argument("--terms")
    hear.add_argument("--lang", choices=[*PAIRS, "auto"], default="auto")
    hear.add_argument("--photo")
    keep = commands.add_parser("keep")
    keep.add_argument("folder")
    keep.add_argument("--name", dest="video")
    for name in ("looks", "plan", "check", "preview", "receipt", "frames", "render", "srt"):
        sub = commands.add_parser(name)
        sub.add_argument("folder")
        sub.add_argument("--name", dest="video")
        sub.add_argument("--script")
        sub.add_argument("--look")
        if name != "plan":
            sub.add_argument("--out")
            sub.add_argument("--board")
        if name == "looks":
            sub.add_argument("--feel")
            sub.add_argument("--count", type=int, default=4)
            sub.add_argument("--again", type=int, default=0)
            sub.add_argument("--hook")
        if name == "plan":
            sub.add_argument("--energy", choices=list(ENERGY), default="normal", type=lambda v: ENERGIES.get(v, v))
            sub.add_argument("--goal", choices=list(_ASKS), default="comment")
            sub.add_argument("--hook")
            sub.add_argument("--captions", action="store_true")
            sub.add_argument("--pace", choices=["tight", "normal", "calm", "original"])
            sub.add_argument("--force", action="store_true")
        if name == "frames":
            sub.add_argument("scene", type=int, nargs="?", default=1)
            sub.add_argument("--at", type=float)
            sub.add_argument("--seconds", type=float, default=1.5)
        if name == "render":
            sub.add_argument("--draft", action="store_true")
        if name == "srt":
            sub.add_argument("--pace", choices=["tight", "normal", "calm", "original"], default="original")
    args = parser.parse_args(argv)
    if not args.command:
        print(STEPS)
        return 0
    try:
        return {
            "doctor": _doctor,
            "sounds": _sounds,
            "selftest": _selftest,
            "setup": lambda: _setup(args.lang, args.ffmpeg),
            "effects": lambda: _effects(args.name),
            "icons": lambda: _icons(args.word),
            "listen": lambda: _listen(args),
            "looks": lambda: _looks(args),
            "plan": lambda: _plan(args),
            "check": lambda: _check(args),
            "preview": lambda: _preview(args),
            "receipt": lambda: _receipt(args),
            "keep": lambda: _keep(args),
            "frames": lambda: _frames(args),
            "render": lambda: _render(args),
            "srt": lambda: _srt(args),
        }[args.command]()
    except Problem as problem:
        print(f"STOP: {problem}")
        return 2
    except BrokenPipeError:  # the reader of the output left early, such as `| head`
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0
    except OSError as error:
        if error.errno not in (errno.EROFS, errno.EACCES, errno.EPERM):
            raise
        print(f"STOP: {error.filename or 'A file'}: {error.strerror}. The app that runs this command may not touch that place. Ask the person, then run it again with permission.")
        return 2


if __name__ == "__main__":
    sys.exit(main())
