# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Check one recording before starting work. Publish the project only when it is complete."""

from __future__ import annotations

import errno
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import cv2

from . import Problem, media

_VOICE_OVER = "Record a voice-over first, then choose one photo and use `lereels listen AUDIO --photo PICTURE`."


def primary(files: str | Path | list[str]) -> Path:
    """A folder or a list of clips needs a decision from the person who supplied it."""
    if isinstance(files, (str, Path)):
        files = [files]
    if len(files) > 1:
        paths = (Path(file).expanduser() for file in files)
        if all(path.is_file() and cv2.haveImageReader(str(path)) for path in paths):
            raise Problem(f"Photos alone have no speech. {_VOICE_OVER}")
    if len(files) != 1 or Path(files[0]).expanduser().is_dir():
        raise Problem(
            "Choose one primary recording. Pass one local video or audio file to `lereels listen FILE`. "
            "Use separate projects for other recordings."
        )
    path = Path(files[0]).expanduser().absolute()
    if not path.is_file() or not path.stat().st_size:
        raise Problem("The recording is missing or empty. Choose a readable local video or audio file.")
    return path


_OCCUPIED = "That destination is in use. Choose a new project folder with `--out DIR` to preserve the existing files."


def _available(folder: Path) -> None:
    if folder.is_symlink() or (folder.exists() and (not folder.is_dir() or any(folder.iterdir()))):
        raise Problem(_OCCUPIED)


def inspect(recording: Path, folder: Path, photo: str | None) -> media.Info:
    _available(folder)
    if cv2.haveImageReader(str(recording)):
        raise Problem(_VOICE_OVER)
    info = media.probe(recording)
    if not info.has_sound:
        raise Problem("The video has no audio track. Choose a recording with audible speech.")
    if photo is not None:
        if info.width:
            raise Problem("Use `--photo` only with an audio recording. For a video, omit `--photo`.")
        image = Path(photo).expanduser()
        if not image.is_file() or cv2.imread(str(image)) is None:
            raise Problem("The speaker photo cannot be read. Use a JPG or PNG with `--photo`.")
    return info


@contextmanager
def staging(folder: Path) -> Iterator[Path]:
    """Keep FFmpeg, partial ASR results and temporary files away from existing projects."""
    try:
        folder.parent.mkdir(parents=True, exist_ok=True)
    except (NotADirectoryError, FileExistsError):
        raise Problem(_OCCUPIED) from None
    with tempfile.TemporaryDirectory(prefix=".lereels-", dir=folder.parent) as tmp:
        staged = Path(tmp) / "project"
        yield staged
        staged.chmod(0o700)
        # Another process might have finished here while we were listening. A same-filesystem
        # directory rename also refuses to replace a non-empty directory after the check.
        _available(folder)
        try:
            staged.rename(folder)
        except OSError as error:
            if error.errno in (errno.ENOTEMPTY, errno.EEXIST, errno.ENOTDIR):
                raise Problem(_OCCUPIED) from None
            raise
