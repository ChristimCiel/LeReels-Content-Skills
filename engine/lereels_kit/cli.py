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
from shlex import quote

from . import Problem, __version__

STEPS = """\
usage: engine/lereels <command>

  doctor [--lang en|zh]       check tools and the recording's language before editing
  setup [--lang en|zh] [--ffmpeg]
                              download the speech models for English (267 MB) or Mandarin (241 MB), and FFmpeg if asked

  listen FILE [--out DIR] [--terms A,B] [--lang en|zh] [--photo FACE.jpg]
                              read a video or a sound recording once and write DIR/script.txt
  proofread DIR [--source FILE] [--json] [--relisten 001,003 | --save-as NEW | --anchors 001,003] [--context]
                              inspect the whole take, hear a passage again or make a separate working script
  looks DIR [--feel bold|clean|story|tech] [--hook "FIRST ROW|SECOND ROW"] [--count 4] [--again N]
                              draw new looks on the person's own picture: DIR/looks.jpg
  plan DIR --energy high|normal|calm --goal comment|save|follow|share|link|remember [--look A|mine] [--hook "…|…"]
                              the first complete storyboard: DIR/board.json
  plan DIR --captions [--pace original|calm|normal|tight] [--look A]
                              only captions on the full picture, no effects
  plan DIR --quiet            keep speech and pauses, use still captions and omit added effects and sounds
  plan DIR --framing fit|crop  landscape defaults to fit. Choose crop for a closer view.
  check DIR [--json]          check the edit, or return a structured review and revision
  variant DIR --name NEW [--from SOURCE]
                              copy a storyboard, script and look to a new name
  compare DIR --name NEW [--from SOURCE]
                              show changed scene ranges, cuts and style settings
  preview DIR                 the storyboard as one picture, and the receipt: DIR/preview.jpg, DIR/receipt.jpg
  receipt DIR                 everything on the screen, and where it was said: DIR/receipt.jpg
  frames DIR SCENE            ten stills of one scene, to see how something moves: DIR/frames.jpg
  render DIR [--draft] [--strict]
                               the finished video, captions file, cover and receipt, then checked again
  publish [FILE] --platform instagram|youtube|threads
                              show setup or check an MP4 offline. Use publish --help for other modes.
  keep DIR [--forget]         save or forget a look for this project only
  srt DIR                     only the captions file, without a video

  effects [NAME]              the built-in effects; with a name, its layers as a start for your own
  icons WORD                  symbols for a word (in English)
  sounds                      the sound effects
  selftest                    does this computer draw what the released version draws?

Several videos from one recording: copy the lines for the second one from DIR/script.txt into DIR/b.txt and add
`--name b` to every command. It gets files of its own: b.json, b-look.json, b-preview.jpg, b.mp4.
"""
_LETTERS = "ABCDEFGH"
_BETA_URL = "https://lereels.com/"


def _open(args, scale: float = 1.0):
    from .project import open_stage
    from .render import Job

    job = Job(args.folder, args.script, args.board, args.look, None, scale, args.video)
    return job, open_stage(job)


def _next(args, step: str) -> str:
    """The command for the next step, for the same video."""
    command = f"engine/lereels {step} {quote(str(args.folder))}"
    if args.video:
        command += f" --name {quote(args.video)}"
    if step == "compare" and getattr(args, "source", None):
        command += f" --from {quote(args.source)}"
    return f"`{command}`"


def _tell(review, plan) -> None:
    from .media import FPS

    for title, notes in (("FIX", review.stop), ("ASK THE PERSON", review.ask), ("TIP", review.tips)):
        for note in dict.fromkeys(notes):
            print(f"{title}: {note}")
    if not review.stop:
        whole = plan.seconds - plan.tail / FPS + plan.removed
        print(f"OK: {plan.seconds:.1f} s of video from {whole:.1f} s of recording, {len(plan.cues)} captions. Verify readability in playback.")


def _rebuild_environment() -> str:
    folder = Path(os.environ.get("LEREELS_HOME") or Path.home() / ".lereels") / "env"
    return (
        f"Ask before downloading packages. Rename only `{folder}` to an unused backup name, "
        "then run `engine/lereels doctor` with the same `--lang` to rebuild it. Keep the models and projects."
    )


def _doctor(language: str | None = None) -> int:
    from . import listen, media

    missing = {code: listen.missing_models(code) for code in listen.PAIRS}
    ready = [code for code, models in missing.items() if not models]
    target = language or (ready[0] if len(ready) == 1 else None)
    fine = True
    print(f"LeReels Content Skills {__version__}, Python {sys.version.split()[0]}, {os.cpu_count()} cores")
    try:
        ffmpeg = media.ffmpeg()
        if not re.search(rb"\blibx264\b", media.run("-encoders").stdout):
            raise media.FFmpegProblem("This FFmpeg cannot write H.264 (libx264).")
        print(f"ok       FFmpeg: {ffmpeg}")
    except (Problem, OSError, RuntimeError) as problem:
        fine = False
        failure = problem if isinstance(problem, media.FFmpegProblem) else media.FFmpegProblem(f"Cannot use FFmpeg: {problem}.")
        if os.environ.get("LEREELS_FFMPEG"):
            print("FIX      Correct or unset `LEREELS_FFMPEG` before retrying. It overrides the private copy.")
        elif (media.home() / "own-ffmpeg").is_file():
            print(f"FIX      Private FFmpeg is unavailable. {_rebuild_environment()}")
        print(f"MISSING  {failure.guidance(target)}")
    models_ready = language in ready if language else bool(ready)
    if not models_ready:
        try:
            listen.require_curl()
        except Problem as problem:
            print(f"MISSING  {problem}")
    for code, models in missing.items():
        size, name = listen.megabytes(models), listen.SPOKEN[code]
        if not size:
            print(f"ok       speech models for {name}")
        else:
            required = language == code if language else not ready
            label = "MISSING" if required else "optional"
            command = f": `engine/lereels setup --lang {code}`" if fine and (required or not language) else ""
            print(f"{label}  speech models for {name} ({size} MB, from github.com/k2-fsa/sherpa-onnx){command}")
    fine = fine and models_ready
    available = ", ".join(listen.SPOKEN[code] for code in ready)
    print(f"READY for {available}" if fine else "Ask the person before installing anything, and tell them the size.")
    return 0 if fine else 1


def _setup(language: str, ffmpeg: bool) -> int:
    from . import listen, media
    from .project import own_mark

    listen.download_models(language)
    if ffmpeg:
        mark = media.home() / "own-ffmpeg"
        mark.parent.mkdir(parents=True, exist_ok=True)
        mark.touch()
        print("A private FFmpeg will be used from the next command on.")
    own_mark()
    print(f"The speech models for {listen.SPOKEN[language]} are ready.")
    return 0


def _listen(args) -> int:
    from .listen import check_language
    from .media import FFmpegProblem
    from .project import start

    if args.lang != "auto":
        check_language(args.lang)
    terms = [t.strip() for t in re.split(r"[,，、]", args.terms or "") if t.strip()]
    try:
        project = start(args.file, args.out, terms, args.lang, args.photo)
    except FFmpegProblem as problem:
        raise Problem(problem.guidance(args.lang)) from None
    print(f"NEXT: use `engine/lereels proofread {quote(str(project.folder))} --json` to read the whole take. Check even lines without a ? mark. Deleting a line cuts it.")
    return 0


def _proofread(args) -> int:
    from .proofread import inspect, summary

    try:
        context = None
        if args.context:
            from .context import read_proposal

            if args.anchors is not None or args.relisten is not None:
                raise Problem("Use --context on its own or with --save-as, after reviewing the source.")
            context = read_proposal(sys.stdin)
        result = inspect(args.folder, args.video, args.relisten, args.save_as, args.expect, args.anchors, context, args.source)
    except (Problem, OSError, ValueError, KeyError, TypeError, IndexError, EOFError, AttributeError) as error:
        if not args.json:
            raise
        print(json.dumps({"schema": 1, "status": "error", "error": str(error)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, allow_nan=False) if args.json else summary(result))
    return 1 if result["status"] == "missing" else 0


def _variant(args) -> int:
    from .project import Project

    target = Project.open(args.folder, args.source).variant(args.video)
    print(f"Copied {target.script.name}, {target.board.name} and {target.look.name}. Edit the copy, then {_next(args, 'compare')}.")
    return 0


def _compare(args) -> int:
    from .project import open_stage
    from .render import Job
    from .review import compare

    def version(name):
        return open_stage(Job(args.folder, None, None, None, None, 0.3, name))

    changes = compare(version(args.source), version(args.video))
    print("\n".join(changes) if changes else "No differences in the edit.")
    print(f"NEXT: {_next(args, 'check')}, then {_next(args, 'preview')}.")
    return 0


def _output(project, args, default: Path, *sidecars: Path) -> Path:
    return project.output(Path(args.out) if args.out else default, *sidecars, expected=default)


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
    offers, own = project.draw_looks(max(2, min(args.count, 6)), feel, args.again), kept(project) if not args.again else None
    if own:
        offers = [own, *offers[:-1]]
    _, _, plan = cut_script(project, take, Path(args.script) if args.script else project.script, "normal", 0.0)
    ids, stages = {x["id"]: x for x in take["lines"]}, []
    for raw in offers:
        fit = _fit(take, None)
        draft = first_board(plan.cues, take["words"], ids, Look(raw), "high", "comment", project.reel() is not None, 0.0, not fit and take.get("cut", True), args.hook)
        draft["safe_area"] = True
        if fit:
            draft["framing"] = "fit"
        stages.append(open_stage(Job(args.folder, args.script, None, None, "normal", 0.3, args.video), raw_board=draft, raw_look=raw).stage)
    out = _output(project, args, project.file("looks.jpg"))
    with project.render_target(out, offers=offers) as staged:
        looks_sheet(stages, staged, own=bool(own))
    for letter, raw in zip(_LETTERS, offers):
        label, about = of(take["language"]).looks[raw["direction"]]
        print(f"{letter} {label} ({raw['direction']}, {DIRECTIONS[raw['direction']]['feel']}): {about}" + (". The look this person kept" if raw is own else ""))
    print(f"NEXT: show {out} and let the person choose a letter, more looks (--again {args.again + 1}), or say what should be different. Then {_next(args, 'plan')} with their chosen --look, --energy and --goal (remember for no call to action).")
    return 0


def _fit(take, framing: str | None) -> bool:
    width, height = take["size"]
    if framing == "fit" and not width:
        raise Problem("Choose a recording with a picture to use --framing fit.")
    return width > height if framing is None else framing == "fit"


def _plan(args) -> int:
    from .board import dump, load
    from .languages import FEELS
    from .looks import DIRECTIONS, Look
    from .media import FPS
    from .plan import openings, quick_board, sentence_ends
    from .project import Project, cut_script, kept, remember

    if args.quiet and (args.hook is not None or args.goal not in (None, "remember")):
        raise Problem("--quiet keeps the spoken opening and ending. Omit --hook and use --goal remember or omit --goal.")
    captions = args.captions or args.quiet
    project = Project.open(args.folder, args.video)
    if project.board.exists() and not args.force:
        raise Problem(f"{project.board} already exists. Edit it, or add --force to start the storyboard again.")
    take = project.take()
    sheet = next((p.offers for p in (project, Project(args.folder)) if p.offers.is_file()), None)  # a second video may take a style from the first sheet
    if args.look == "mine":
        raw = kept(project)
        if not raw:
            raise Problem("No look was kept yet. `engine/lereels keep DIR` remembers the look of a video.")
    elif args.look and len(args.look) == 1 and args.look.upper() in _LETTERS and sheet:
        try:
            offers = json.loads(sheet.read_text("utf-8"))
        except ValueError:
            offers = None
        if not isinstance(offers, list):
            raise Problem(f"Cannot read {sheet.name}. Run {_next(args, 'looks')} first.")
        k = _LETTERS.index(args.look.upper())
        if k >= len(offers):
            raise Problem(f"There are only {len(offers)} looks: {', '.join(_LETTERS[: len(offers)])}")
        raw = offers[k]
    elif args.look and Path(args.look).is_file():
        raw = load(Path(args.look))
    elif project.look.is_file() and not args.look:
        raw = load(project.look)
    else:
        word = (args.look or "").lower()
        feel = FEELS.get(word) or (word if word in DIRECTIONS else None)
        if word and not feel:
            raise Problem(f"There is no look `{args.look}`. Run {_next(args, 'looks')} and use a letter from it, or one of: {', '.join(dict.fromkeys([*FEELS.values(), *DIRECTIONS]))}")
        raw = project.draw_looks(1, feel)[0]
    if not isinstance(raw, dict) or not isinstance(raw.get("direction"), str) or "scenes" in raw:
        raise Problem(f"Choose a valid look from {_next(args, 'looks')}.")
    look = Look(raw)
    pace = args.pace or ("original" if captions else {"high": "tight"}.get(args.energy, "normal"))
    _, review, plan = cut_script(project, take, Path(args.script) if args.script else project.script, pace, 0.0 if captions else 1.2)
    if not plan.cues:
        raise Problem("No caption matches the recording: " + "; ".join(review.stop[:3]))
    fit = _fit(take, args.framing)
    if captions:
        board = {"rules": "captions", "pace": pace, "safe_area": True, "scenes": []}
        if args.quiet:
            board.update(quiet=True, energy="calm", goal="remember", meter="none", sound=0, decor=False)
    else:
        ids = {x["id"]: x for x in take["lines"]}
        board = quick_board(plan.cues, take["words"], ids, look, args.energy, args.goal or "comment", project.reel() is not None, 1.2, not fit and take.get("cut", True), args.hook)
        board["pace"] = pace
    if fit:
        board["framing"] = "fit"
    text = json.dumps(board, ensure_ascii=False, indent=1) + "\n" if captions else dump(board)
    project.save_plan(text, raw, args.force)
    if fit:
        print("Full frame in picture windows. Check edge detail and text size in the preview. For a closer view, ask before using --framing crop on a new edit.")
    remember(raw["direction"])
    if captions:
        print(f"{project.board}: captions only, {len(plan.cues)} of them, {plan.seconds - plan.tail / FPS:.0f} s, look {raw['direction']}, pace {pace}")
        print(f"NEXT: {_next(args, 'check')}, then {_next(args, 'preview')}")
        return 0
    print(f"{project.board}: {len(board['scenes'])} scenes, {plan.seconds:.0f} s, look {raw['direction']}, energy {args.energy}, pace {pace}")
    for k, line in enumerate(openings(plan.cues, sentence_ends(plan.cues, take["words"], ids)), 1):
        print(f"opening {k} (only a start, write sharper ones): {line.replace(chr(10), ' / ')}")
    print(f"NEXT: Review the opening, story roles and custom effects. Adapt the draft to the recording (skills/effects/SKILL.md). Then {_next(args, 'check')}.")
    return 0


def _check(args) -> int:
    from .project import account, judge

    if args.json:
        from .review import check

        return check(args, _open)
    if args.reviewed is not None:
        raise Problem("Use --reviewed with check --json.")
    _, opened = _open(args, 0.3)
    review = judge(opened)
    _tell(review, opened.plan)
    board = opened.board
    items, corrections = account(opened)
    if corrections or any(x.kind != "said" for x in items) or review.ask:
        print(f"REVIEW: technical checks alone do not approve the edit. Read the receipt and {_next(args, 'check')[:-1]} --json`.")
    if board.raw.get("rules") == "captions":
        print("NEXT: " + ("fix these lines, then check again" if review.stop else f"{_next(args, 'preview')}, or {_next(args, 'srt')} for a captions file alone"))
        return 1 if review.stop else 0
    used = [e for s in board.scenes for e in s.raw.get("effects", [])]
    print(f"{len(board.scenes)} scenes, {len(used)} effects ({sum('made' in e for e in used)} of your own), {sum(s.role == 'rehook' for s in board.scenes)} rehooks, look {opened.look['direction']}")
    print(f"{_summary(items)} (`engine/lereels receipt` lists them)")
    print("NEXT: " + ("fix these lines, then check again" if review.stop else _next(args, "preview")))
    return 1 if review.stop else 0


def _summary(items: list) -> str:
    fresh = sum(x.kind == "new" for x in items)
    said = sum(x.kind == "said" for x in items)
    return f"{len(items)} texts on the screen: {said} were said, {fresh} were not, {len(items) - said - fresh} confirmed separately"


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
    out = _output(opened.project, args, opened.project.file("receipt.jpg"))
    with opened.project.render_target(out) as staged:
        items, changed = _slip(opened, staged)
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
    from tempfile import TemporaryDirectory

    from .looks import Look
    from .project import Project, kept_file

    project = Project.open(args.folder, args.video)
    path = kept_file(project)
    with project.lock():
        if args.forget:
            path.unlink(missing_ok=True)
            print("Cleared the saved style for this project. The edit is unchanged.")
            return 0
        if not project.look.is_file():
            raise Problem(f"{project.folder} has no look yet. Choose one with `engine/lereels plan`.")
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = json.loads(project.look.read_text("utf-8"))
        Look(raw)
        with TemporaryDirectory(dir=project.work) as tmp:
            saved = Path(tmp) / path.name
            saved.write_text(json.dumps(raw, ensure_ascii=False), "utf-8")
            saved.replace(path)
    print(f"Kept in {path} for this project. Use --look mine, or `engine/lereels keep DIR --forget` to clear it.")
    return 0


def _preview(args) -> int:
    from .project import judge
    from .render import storyboard

    _, opened = _open(args, 0.35)
    review = judge(opened)
    _tell(review, opened.plan)
    out = _output(opened.project, args, opened.project.file("preview.jpg"))
    slip = opened.project.file("receipt.jpg")
    if review.stop:
        print("STOP: Fix the issues above. No new preview or receipt was published.")
        return 1
    # Stage both before publishing a custom preview, even when it lives on another drive.
    opened.project.output(slip)
    together = out.parent.resolve() == slip.parent.resolve()
    with opened.project.render_target(out, *([slip] if together else [])) as staged:
        for note in storyboard(opened.stage, staged):
            print(note)
        if together:
            items, _ = _slip(opened, staged.with_name(slip.name))
        else:
            with opened.project.render_target(slip) as receipt_path:
                items, _ = _slip(opened, receipt_path)
    print(f"{slip}: {_summary(items)}")
    print(f"NEXT: check {out} against the recording. Show it with the receipt, ask for a change or approval of this version, then use check --json before exporting")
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
    out = _output(opened.project, args, opened.project.file("frames.jpg"))
    with opened.project.render_target(out) as staged:
        strip(opened.stage, first, last, staged)
    print(f"{out}: {first:.1f} to {last:.1f} s")
    return 0


def _first_interactive_export(folder: Path, out: Path) -> bool:
    """Use existing outputs, never a tracking file or a network request."""
    if os.environ.get("LEREELS_NO_SUGGESTIONS") == "1" or not getattr(sys.stdout, "isatty", lambda: False)():
        return False
    try:
        return out.parent == folder and not out.exists() and not any(folder.glob("*-cover.jpg"))
    except OSError:
        return False


def _render(args) -> int:
    import numpy as np

    from . import cut, render, verify
    from .project import judge
    from .review import CODES, broll_header, broll_notes, questions, report, save_broll_notes

    job, opened = _open(args, 0.5 if args.draft else 1.0)
    review = judge(opened)
    _tell(review, opened.plan)
    if review.stop:
        return 1
    inserts = list(broll_notes(opened))
    for note in inserts:
        print(note)
    strict = args.strict or args.reviewed is not None
    if strict or inserts:
        result = report(job, opened, args.reviewed)
        if strict and result["status"] != "pass":
            print(f"STOP: {result['status']}. Read `check --json` and review the current revision with the speaker.")
            return CODES[result["status"]]
    project, stage = opened.project, opened.stage
    default = project.file("draft.mp4") if args.draft else project.folder / f"{args.video or 'reel'}.mp4"
    out = Path(args.out) if args.out else default
    captions = opened.board.raw.get("rules") == "captions"
    extras = []
    if not args.draft:
        extras = [out.with_suffix(".srt"), out.with_name(out.stem + "-cover.jpg")]
        if not captions:
            extras.append(out.with_name(out.stem + "-receipt.jpg"))
    manifest = out.with_suffix(".broll.txt")
    if inserts:
        extras.append(manifest)
    _output(project, args, default, *extras)
    if manifest.exists() or manifest.is_symlink():
        # Keep a stray file untouched, including when a new cut removes all inserts.
        if not inserts or not out.is_file() or manifest.is_symlink():
            raise Problem(f"Existing {manifest.name}. Choose a fresh --out for this edit.")
        with manifest.open("rb") as stream:
            if stream.readline(160) != (broll_header(out) + "\n").encode():
                raise Problem(f"{manifest.name} does not match this video. Choose a fresh --out.")
    suggest = False
    clock = time.time()
    with project.render_target(out, *extras) as staged:
        light = render.video(job, stage, np.load(project.sound), staged, project.work, quick=args.draft)
        if not args.draft:
            render.cover(stage, staged.with_name(staged.stem + "-cover.jpg"))
            staged.with_suffix(".srt").write_text(cut.srt(opened.plan.cues), "utf-8")
            if not captions:
                items, changes = _slip(opened, staged.with_name(staged.stem + "-receipt.jpg"))
                print(_summary(items))
                if _first_interactive_export(project.folder, out):
                    suggest = strict or not questions(opened, review, items, changes)
        checks = verify.video(staged, opened.plan, stage, opened.take["language"], light, draft=args.draft)
        for title, notes in (("ok      ", checks.good), ("LOOK    ", checks.look), ("FAILED  ", checks.bad)):
            for note in notes:
                print(f"{title} {note}")
        if checks.bad:
            raise Problem("Verification failed. No previous output was replaced.")
        if (strict or inserts) and report(*_open(args, 0.3), args.reviewed)["revision"] != result["revision"]:
            raise Problem("Inputs changed during rendering. Check the latest edit again.")
        if inserts:
            save_broll_notes(staged, inserts, result["revision"], result["reviewed"])
    if args.draft:
        if inserts:
            print(f"B-roll sources and usage: {manifest.name}")
        print(f"{out}: draft in {time.time() - clock:.0f} s. Review the playback. Ask before exporting the exact full edit.")
    else:
        print(f"{out}: rendered in {time.time() - clock:.0f} s, with {', '.join(p.name for p in extras)}")
        if suggest and not checks.look:
            if opened.take["language"] == "zh":
                print(f"想試試 LeReels Beta？到官網看範例、加入候補名單 → {_BETA_URL}")
            else:
                print(f"Explore LeReels Beta and join the waitlist at {_BETA_URL}")
    return 0


def _srt(args) -> int:
    from . import cut
    from .board import load
    from .project import Project, cut_script, timing

    project = Project.open(args.folder, args.video)
    board = Path(args.board) if args.board else project.board
    if args.board or (board.is_file() and not args.pace):
        pace, tail = timing(load(board))
        if args.pace and args.pace != pace:
            raise Problem("Conflicting timing. Use --board for the edited timeline or --pace alone for a separate cut.")
    else:
        pace, tail = args.pace or "original", 0.0
    _, review, plan = cut_script(project, project.take(), Path(args.script) if args.script else project.script, pace, tail)
    _tell(review, plan)
    if review.stop:
        return 1
    out = _output(project, args, project.file("captions.srt"))
    with project.render_target(out) as staged:
        staged.write_text(cut.srt(plan.cues), "utf-8")
    print(f"{out}: {len(plan.cues)} captions, timed for a video of {plan.seconds:.1f} s")
    return 0


def _effects(name: str | None) -> int:
    import inspect

    from . import effects, sample

    if not name:
        for key, make in effects.EFFECTS.items():
            print(f"{key:9s} {inspect.getdoc(make).splitlines()[0]}")
        print("\n`engine/lereels effects NAME` shows its settings and its layers. Your own effects are written in the same layers: skills/effects/references/layers.md")
        return 0
    if name not in effects.EFFECTS:
        raise Problem(f"There is no effect `{name}`. Known: {', '.join(effects.EFFECTS)}")
    make = effects.EFFECTS[name]
    settings = [f"{p.name}" + ("" if p.default is inspect.Parameter.empty else f" = {p.default!r}") for p in list(inspect.signature(make).parameters.values())[1:] if p.kind is not p.VAR_KEYWORD]
    print(f"{name}: {inspect.getdoc(make)}")
    print(f"settings: {', '.join(settings)}")
    example = sample.EXAMPLES[name]
    print("Structure only. Replace every <LR:…> field, figure, icon and file with material from this project. Omit unsupported claims.")
    print("in a storyboard: " + json.dumps({"use": name, **example}, ensure_ascii=False))
    print("layer structure only; adapt the timing and layout to this scene:")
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
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "publish":
        from . import publish

        return publish.main(argv[1:])

    try:
        from .board import ENERGY
        from .effects import _ASKS
        from .languages import ENERGIES
        from .listen import PAIRS

        # A previous installation can still have a ready marker after losing a package.
        # Check the libraries loaded lazily during transcription and proofreading too.
        if argv[:1] == ["doctor"]:
            import warnings
            from importlib import import_module

            with warnings.catch_warnings():
                warnings.simplefilter("ignore", SyntaxWarning)
                for module in ("sherpa_onnx", "jieba.posseg", "opencc", "pypinyin"):
                    import_module(module)
    except (ImportError, OSError) as error:
        print(f"STOP: Cannot load a required Python package: {error}. {_rebuild_environment()}")
        return 1 if argv[:1] == ["doctor"] else 2

    parser = argparse.ArgumentParser(prog="lereels", usage=STEPS.partition("usage: ")[2], add_help=True)
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("doctor").add_argument("--lang", choices=list(PAIRS), help="Require the models for this language.")
    for name in ("sounds", "selftest"):
        commands.add_parser(name)
    fetch = commands.add_parser("setup", description="Download missing speech models with curl. Installed models can be reused offline.")
    fetch.add_argument("--lang", choices=list(PAIRS), default="en")
    fetch.add_argument("--ffmpeg", action="store_true")
    commands.add_parser("effects").add_argument("name", nargs="?")
    commands.add_parser("icons").add_argument("word")
    hear = commands.add_parser("listen")
    hear.add_argument("file", nargs="+")
    hear.add_argument("--out")
    hear.add_argument("--terms")
    hear.add_argument("--lang", default="auto", metavar="{auto,en,zh}")
    hear.add_argument("--photo")
    proof = commands.add_parser("proofread", help="Review speech in context before planning. No account or network required.")
    proof.add_argument("folder")
    proof.add_argument("--source", metavar="FILE", help="Check the original local recording against this project.")
    proof.add_argument("--name", dest="video", help="Read this version instead of the original script.")
    proof.add_argument("--json", action="store_true", help="Include every source row, current cue and local spelling hint.")
    proof.add_argument("--context", action="store_true", help="Check the assistant's JSON on stdin against this transcript. Add --save-as NEW to apply safe homophones on a copy.")
    proof.add_argument("--expect", metavar="REVISION", help="Stop if the script or transcript changed since the previous read.")
    action = proof.add_mutually_exclusive_group()
    action.add_argument("--relisten", metavar="IDS", help="Hear up to 12 numbered passages again with the installed models.")
    action.add_argument("--save-as", metavar="NEW", help="Create a new named script before planning, with supported spelling repairs.")
    action.add_argument("--anchors", metavar="IDS", help="Check supporting lines after edits. Missing evidence returns exit 1.")
    keep = commands.add_parser("keep")
    keep.add_argument("folder")
    keep.add_argument("--forget", action="store_true", help="Forget the saved choice without deleting the current edit.")
    for name in ("variant", "compare"):
        sub = commands.add_parser(name)
        sub.add_argument("folder")
        sub.add_argument("--name", dest="video", required=True)
        sub.add_argument("--from", dest="source", help="Use a named version instead of the original.")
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
            sub.add_argument("--framing", choices=["fit", "crop"], help="Fit the picture inside its window or crop to fill it.")
            sub.add_argument("--energy", choices=list(ENERGY), default="normal", type=lambda v: ENERGIES.get(v, v))
            sub.add_argument("--goal", choices=list(_ASKS))
            sub.add_argument("--hook")
            sub.add_argument("--captions", action="store_true")
            sub.add_argument("--quiet", action="store_true", help="Use still captions without decorative effects, sound cues or added calls to action. Keep pauses unless --pace is chosen.")
            sub.add_argument("--pace", choices=["tight", "normal", "calm", "original"])
            sub.add_argument("--force", action="store_true")
        if name == "check":
            sub.add_argument("--json", action="store_true", help="Return pass (0), blocked (1), error (2) or needs_review (3).")
        if name in ("check", "render"):
            sub.add_argument("--reviewed", metavar="REVISION", help="Use the revision explicitly approved by the speaker.")
        if name == "frames":
            sub.add_argument("scene", type=int, nargs="?", default=1)
            sub.add_argument("--at", type=float)
            sub.add_argument("--seconds", type=float, default=1.5)
        if name == "render":
            sub.add_argument("--draft", action="store_true")
            sub.add_argument("--strict", action="store_true", help="Require a passing structured check before encoding.")
        if name == "srt":
            sub.add_argument("--pace", choices=["tight", "normal", "calm", "original"], help="Override automatic board timing for a separate cut.")
    args = parser.parse_args(argv)
    if not args.command:
        print(STEPS)
        return 0
    try:
        return {
            "doctor": lambda: _doctor(args.lang),
            "sounds": _sounds,
            "selftest": _selftest,
            "setup": lambda: _setup(args.lang, args.ffmpeg),
            "effects": lambda: _effects(args.name),
            "icons": lambda: _icons(args.word),
            "listen": lambda: _listen(args),
            "proofread": lambda: _proofread(args),
            "looks": lambda: _looks(args),
            "plan": lambda: _plan(args),
            "check": lambda: _check(args),
            "preview": lambda: _preview(args),
            "receipt": lambda: _receipt(args),
            "keep": lambda: _keep(args),
            "variant": lambda: _variant(args),
            "compare": lambda: _compare(args),
            "frames": lambda: _frames(args),
            "render": lambda: _render(args),
            "srt": lambda: _srt(args),
        }[args.command]()
    except Problem as problem:
        print("STOP: " + str(problem).replace("`lereels ", "`engine/lereels "))
        return 2
    except (ValueError, KeyError, TypeError, IndexError, EOFError, AttributeError) as error:
        print(f"STOP: Invalid project data. Check the recording, script, look and storyboard. {error}")
        return 2
    except BrokenPipeError:  # the reader of the output left early, such as `| head`
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0
    except OSError as error:
        if error.errno not in (errno.EROFS, errno.EACCES, errno.EPERM):
            print(f"STOP: {error}. Check the folder and available space.")
            return 2
        print(f"STOP: {error.filename or 'A file'}: {error.strerror}. The app that runs this command may not touch that place. Ask the person, then run it again with permission.")
        return 2


if __name__ == "__main__":
    import signal

    def interrupt(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupt)
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nCancelled. Check the project folder for unfinished work before sharing.")
        sys.exit(130)
