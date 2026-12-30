# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Names, editable files and generated outputs belonging to one version of a recording."""

from __future__ import annotations

import errno
import fcntl
import json
import os
import re
import shutil
import tempfile
import unicodedata
from contextlib import contextmanager
from pathlib import Path
from typing import Self

from . import Problem

_RESERVED = {"script", "board", "look", "reel", "draft", "captions", "con", "aux", "prn", "nul"}
# x-look.json, x-draft.mp4 and x-captions.srt each have two possible owners.
_SHARED = ("-look", "-draft", "-captions")


def referenced_assets(value):
    """Local source media used by effects, layers and the soundtrack."""
    if isinstance(value, dict):
        for key, child in value.items():
            if isinstance(child, str) and (key in ("image", "music", "broll") or (key == "file" and value.get("use") == "photo")):
                yield child
            else:
                yield from referenced_assets(child)
    elif isinstance(value, list):
        for child in value:
            yield from referenced_assets(child)


def _key(text: str) -> str:
    """Compare names portably, even when the current disk distinguishes case or accents in different forms."""
    return unicodedata.normalize("NFKC", text).casefold()


def _outputs(name: str | None) -> set[str]:
    prefix = f"{name}-" if name else ""
    sheets = {prefix + end for end in ("looks.jpg", "preview.jpg", "receipt.jpg", "frames.jpg", "captions.srt", "draft.mp4")}
    sheets.add(prefix + "draft.broll.txt")
    return sheets | {(name or "reel") + end for end in (".mp4", ".srt", "-cover.jpg", "-receipt.jpg", ".broll.txt")}


def _regular(path: Path) -> None:
    if path.is_symlink() or (path.exists() and (not path.is_file() or path.stat().st_nlink != 1)):
        raise Problem(f"{path} must be a regular file, with no links. Choose a different name.")


def _check_spelling(folder: Path, names: set[str]) -> None:
    expected = {_key(n): n for n in names}
    for path in folder.iterdir():
        name = expected.get(_key(path.name))
        if name and path.name != name:
            # macOS can return a decomposed spelling of the very file we asked for.
            if unicodedata.normalize("NFC", path.name) != name or not (folder / name).exists() or not path.samefile(folder / name):
                raise Problem(f"{name} conflicts with {path.name}. Use the original spelling or choose another name.")


def _role(path: Path) -> str:
    """Distinguish a legacy board from a look without trusting its filename."""
    _regular(path)
    try:
        data = json.loads(path.read_text("utf-8"))
    except ValueError:
        data = None
    if isinstance(data, dict):
        if isinstance(data.get("scenes"), list):
            return "board"
        if "scenes" not in data and isinstance(data.get("direction"), str):
            return "look"
    raise Problem(f"Cannot identify the owner of {path.name}. Check its contents or choose another --name.")


def _state(paths) -> list:
    state = []
    for path in paths:
        try:
            s = path.lstat()
            state.append((s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns))
        except FileNotFoundError:
            state.append(None)
    return state


def _link(source: Path, dest: Path) -> bool:
    """Some removable drives do not implement hard links."""
    try:
        os.link(source, dest)
        return True
    except OSError as error:
        if error.errno in (errno.ENOTSUP, errno.EPERM, errno.ENOSYS):
            return False
        raise


def _publish(staged: Path, paths: tuple[Path, ...], before: list) -> None:
    """Publish only complete files. Keep the originals until all replacements have succeeded."""
    for path in paths:
        source = staged / path.name
        _regular(source)
        if not source.is_file() or source.stat().st_size == 0:
            raise Problem(f"Missing or empty output: {source.name}. No files were replaced.")
    undo = {}
    try:
        for i, path in enumerate(paths):
            source = staged / path.name
            if before[i] is not None:
                if _state((path,))[0] != before[i]:
                    raise Problem(f"{path.name} changed while saving. Check the latest files before continuing.")
                backup = staged.parent / str(i)
                if not _link(path, backup):
                    shutil.copy2(path, backup)
                undo[path] = backup
            elif _link(source, path):
                # A concurrent creator must never be replaced, even on an unlocked destination.
                undo[path] = None
                source.unlink()
                continue
            else:
                path.touch(exist_ok=False)
                undo[path] = None
            os.replace(source, path)
    except BaseException:
        for path, backup in reversed(undo.items()):
            if backup is not None:
                os.rename(backup, path)
            else:
                path.unlink(missing_ok=True)
        raise


class Version:
    """Keep the original flat filenames. Refuse an overlap with an existing version in either creation order."""

    def __init__(self, folder: str | Path, name: str | None = None):
        if name is not None:
            key = _key(name)
            if not re.fullmatch(r"[\w-]+", name) or len(name.encode()) > 240 or key in _RESERVED or re.fullmatch(r"(?:com|lpt)[1-9]", key):
                raise Problem(f"Invalid or reserved --name {name!r}. Choose a short name using letters, numbers, underscores or hyphens.")
        self.folder, self.name = Path(folder), name
        self.work = self.folder / ".work"
        self.take_file = self.work / "take.json"
        self.script = self.folder / (f"{name}.txt" if name else "script.txt")
        self.board = self.folder / (f"{name}.json" if name else "board.json")
        self.look = self.file("look.json")
        self.offers = self.work / self.file("looks.json").name
        self.inputs = (self.script, self.look, self.board, self.take_file)
        self.snapshot = None
        self.active_board = None

    def file(self, ending: str) -> Path:
        """look.json, or b-look.json for the video called b."""
        return self.folder / (f"{self.name}-{ending}" if self.name else ending)

    @contextmanager
    def lock(self):
        """Serialise writers on the shared recording. A process exit releases the lock."""
        if self.work.is_symlink() or self.take_file.is_symlink():
            raise Problem("Use a local project with its own .work folder and take.json.")
        with self.take_file.open("rb") as take:
            fcntl.flock(take, fcntl.LOCK_EX)
            yield

    def check_name(self, *, unused: bool = False) -> None:
        files = {self.board, self.look, self.script}
        outputs = _outputs(self.name)
        _check_spelling(self.folder, {p.name for p in files} | outputs)
        _check_spelling(self.work, {self.offers.name})
        for path in (*files, self.offers):
            _regular(path)
        if unused:
            for path in (*files, self.offers, *(self.folder / p for p in outputs)):
                if path.exists() or path.is_symlink():
                    raise Problem(f"{path} already exists. Choose an unused --name for the new version.")
        if not self.name:
            return

        name = _key(self.name)
        others = {name + suffix for suffix in _SHARED}
        others.update(name.removesuffix(suffix) for suffix in _SHARED if name.endswith(suffix))
        others.difference_update(_RESERVED)
        # A legacy edit can have a board but no look, or vice versa. A shared JSON file's
        # contents disambiguate its owner even if the other half of the edit is missing.
        existing = set()
        for path in self.folder.iterdir():
            existing.add(_key(path.name))
            if path.suffix.lower() != ".json":
                continue
            stem = _key(path.stem)
            if stem not in others and stem.removesuffix("-look") not in others:
                continue
            if stem.endswith("-look") and _role(path) == "look":
                stem = stem.removesuffix("-look")
            if stem in others:
                raise Problem(f"--name {self.name} conflicts with {path.name}. Choose a name that will not reuse another version's files.")
        # A previous export may survive the removal of its board. Without proof of
        # ownership even a bare x-draft.mp4 or x-captions.srt must be left alone.
        own = _outputs(name) if self.board.exists() else set()
        if self.script.is_file():
            # The standalone srt command can run before a board has been created.
            own.add(f"{name}-captions.srt")
        for other in others:
            conflicts = (existing & _outputs(other)) - own
            if conflicts:
                raise Problem(f"--name {self.name} conflicts with {min(conflicts)}. Choose another name.")

    def observe(self) -> None:
        self.check_name()
        self.snapshot = _state(self.inputs)

    def unchanged(self) -> None:
        if self.snapshot is not None and _state(self.inputs) != self.snapshot:
            raise Problem("The project changed. Check the latest files before continuing.")

    @contextmanager
    def _stage(self, paths: tuple[Path, ...]):
        try:
            with tempfile.TemporaryDirectory(prefix=".lereels-", dir=paths[0].parent) as tmp:
                staged = Path(tmp) / "new"
                staged.mkdir()
                yield staged
        except OSError as error:
            raise Problem(f"Could not save {paths[0].name}: {error}. Check permissions and free space.") from error

    def save_plan(self, board: str, look: dict, force: bool) -> None:
        paths = (self.look, self.board)
        with self.lock(), self._stage(paths) as staged:
            before = _state(paths)
            self.check_name()
            self.unchanged()
            if self.board.exists() and not force:
                raise Problem(f"{self.board} already exists. Edit it, or add --force to start the storyboard again.")
            if not self.board.exists():
                # A custom --out can leave a video behind without an edit of that name.
                for ending in (".mp4", ".srt", "-cover.jpg", "-receipt.jpg", ".broll.txt"):
                    prior = self.folder / ((self.name or "reel") + ending)
                    if prior.exists() or prior.is_symlink():
                        raise Problem(f"{prior.name} already exists without its storyboard. Choose another --name.")
            for path, role in ((self.board, "board"), (self.look, "look")):
                if path.exists() and _role(path) != role:
                    raise Problem(f"{path.name} belongs to a different edit. Choose another --name.")
            (staged / self.look.name).write_text(json.dumps(look, ensure_ascii=False, indent=1) + "\n", "utf-8")
            (staged / self.board.name).write_text(board, "utf-8")
            _publish(staged, paths, before)
            self.snapshot = _state(self.inputs)

    def script_copy(self, name: str, text: str) -> Self:
        """Create a script before planning. Never leave a partial edit or replace an existing version."""
        target = type(self)(self.folder, name)
        paths = (target.script,)
        with self.lock(), self._stage(paths) as staged:
            self.check_name()
            self.unchanged()
            if self.board.exists() or self.look.exists():
                raise Problem("This edit already has a plan. Use variant to keep its storyboard and look together.")
            target.check_name(unused=True)
            path = staged / target.script.name
            path.write_bytes(text.encode("utf-8"))
            path.chmod(0o600)
            _publish(staged, paths, [None])
        return target

    def variant(self, name: str) -> Self:
        """Copy the edit and both rendering seeds verbatim. Share only the recording and referenced assets."""
        target = type(self)(self.folder, name)
        paths = (target.script, target.look, target.board)
        with self.lock(), self._stage(paths) as staged:
            self.check_name()
            self.unchanged()
            target.check_name(unused=True)
            for source, dest in zip((self.script, self.look, self.board), paths, strict=True):
                if not source.is_file():
                    raise Problem(f"Cannot copy the version without {source.name}. Finish the original edit first.")
                if source != self.script and _role(source) != ("board" if source == self.board else "look"):
                    raise Problem(f"Check {source.name} before copying this version.")
                (staged / dest.name).write_bytes(source.read_bytes())
            _publish(staged, paths, [None] * len(paths))
        return target

    def output(self, path: str | Path, *sidecars: Path, expected: Path | None = None) -> Path:
        """Preflight all destinations together, including files derived from a custom --out."""
        root = self.folder.resolve()
        own = _outputs(self.name)
        reserved = {_key(n) for n in _outputs(None)}
        assets = set(referenced_assets(self.active_board))
        for p in self.folder.iterdir():
            if p.suffix.lower() in (".txt", ".json"):
                reserved.update(_outputs(_key(p.stem)))
            if p.suffix.lower() == ".json" and not p.is_symlink() and p.is_file():
                try:
                    board = json.loads(p.read_bytes())
                except ValueError:
                    continue
                if isinstance(board, dict) and "scenes" in board:
                    assets.update(referenced_assets(board))
        protected = {_key(str((root / Path(asset).expanduser()).resolve())) for asset in assets}
        seen = set()
        for out in (Path(path), *sidecars):
            _regular(out)
            parent, key = out.parent.resolve(), _key(out.name)
            if _key(str(parent / out.name)) in protected:
                raise Problem(f"{out.name} is source media for a storyboard. Choose another --out.")
            if key in seen or parent != Path(path).parent.resolve() or parent.is_relative_to(root / ".work"):
                raise Problem(f"Unsafe output {out}. Choose a separate filename outside .work.")
            seen.add(key)
            if parent.is_dir():
                _check_spelling(parent, {out.name})
            if parent == root and out.name in own:
                if expected and Path(path).name != expected.name:
                    raise Problem(f"{out.name} is reserved for a different output. Use {expected.name} or a new filename.")
                continue
            if out.exists() or (parent == root and (key in reserved or out.suffix.lower() in (".txt", ".json"))):
                raise Problem(f"{out} is in use. Choose another --out.")
        return Path(path)

    @contextmanager
    def render_target(self, out: Path, *sidecars: Path, offers: list | None = None):
        """Publish a verified render or preview with its companion files. Reject stale work."""
        outputs = (self.output(out, *sidecars), *sidecars)
        out.parent.mkdir(parents=True, exist_ok=True)
        paths = outputs
        if offers is not None:
            if out.name == self.offers.name or out.parent.resolve().stat().st_dev != self.work.stat().st_dev:
                raise Problem("Save the style sheet on the same drive as the project using an image filename.")
            paths = (*outputs, self.offers)
        before = _state(paths)
        edit = self.snapshot or _state(self.inputs)
        self.unchanged()
        with self._stage(paths) as staged:
            yield staged / out.name
            if offers is not None:
                (staged / self.offers.name).write_text(json.dumps(offers, ensure_ascii=False), "utf-8")
            with self.lock():
                self.check_name()
                self.output(*outputs)
                if _state(paths) != before or _state(self.inputs) != edit:
                    raise Problem("The project or its outputs changed during rendering. Check the latest edit and render again.")
                _publish(staged, paths, before)
