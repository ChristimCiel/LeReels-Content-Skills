# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Per-device duplicate guard. Store no token, URL, text, file path, name or raw account ID."""

import fcntl
import hashlib
import os
import stat
from contextlib import contextmanager

from . import Problem, media

_BUSY = "This destination is busy. Check the other session. Do not retry."
_UNSAFE = "Cannot safely access the local send record. Check folder permissions and platform status."


def _folder():
    root = media.home() / "publishing"
    if root.is_symlink() or (root.exists() and (not root.is_dir() or root.stat().st_mode & 0o077
                                               or root.stat().st_uid != os.getuid())):
        raise Problem(_UNSAFE)
    return root


def label(platform, account):
    return hashlib.sha256(f"{platform}/{account}".encode()).hexdigest()[:20]


def _state(file):
    file.seek(0)
    value = file.read(16)
    if value not in (b"accepted", b"unknown", b"cleared"):
        return "unknown"  # Interrupted before durable write. Require reconciliation.
    return value.decode()


def _write(file, value):
    file.seek(0)
    file.write(value.encode())
    file.truncate()
    file.flush()
    os.fsync(file.fileno())


@contextmanager
def _private(fd, mode):
    with os.fdopen(fd, mode, buffering=0) as file:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_mode & 0o077 or info.st_uid != os.getuid():
            raise Problem(_UNSAFE)
        yield file


def status(signature, platform):
    rows = []
    root = _folder()
    if not root.exists():
        return []
    with os.scandir(root) as directory:
        matches = [root / item.name for item in directory if item.name.startswith(f"{signature}.{platform}.")]
    for path in sorted(matches):
        tag = path.suffix[1:]
        if not path.is_file() or path.is_symlink() or len(tag) != 20 or not set(tag) <= set("0123456789abcdef"):
            raise Problem(_UNSAFE)
        with _private(os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW), "rb") as file:
            rows.append((tag, _state(file)))
    return rows


@contextmanager
def record(signature, platform, account, *, resolving=False):
    """Hold the same inode from approval through the final receipt. No automatic retries."""
    root = _folder()
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = root / f"{signature}.{platform}.{label(platform, account)}"
    flags = os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK
    fresh = False
    try:
        if resolving:
            fd = os.open(path, flags)
        else:
            fd = os.open(path, flags | os.O_CREAT | os.O_EXCL, 0o600)
            fresh = True
    except FileExistsError:
        fd = os.open(path, flags)
    except FileNotFoundError:
        raise Problem("No record for this exact file and account. Check the app.") from None
    with _private(fd, "r+b") as file:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Problem(_BUSY) from None
        before = _state(file)
        if resolving:
            if before != "unknown":
                raise Problem("Only an unknown result can be reconciled.")
            yield lambda present: _write(file, "accepted" if present else "cleared")
            return
        if not fresh and before != "cleared":
            raise Problem(f"Already {before} for this file and account. Check the app and --status. No repeat sent.")
        _write(file, "unknown")
        folder_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(folder_fd)
        finally:
            os.close(folder_fd)
        yield None
        _write(file, "accepted")
