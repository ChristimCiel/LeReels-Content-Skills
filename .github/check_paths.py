# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Keep generated projects, private files and binary additions out of routine changes."""

import hashlib
import re
import subprocess
import sys
from pathlib import PurePosixPath

ROOT = {"README.md", "AGENTS.md", "CLAUDE.md", "CHANGELOG.md", "CONTRIBUTING.md", "LICENSE.md", "THIRD_PARTY.md", "TRADEMARKS.md", ".gitignore"}
AREAS = {
    ".claude-plugin": {".json"},
    ".github": {".md", ".py", ".yml"},
    "docs": {".md", ".svg"},
    "skills": {".md"},
    "examples": {".md"},
    "engine": {".py", ".toml", ".sh", ".md"},
}
SPECIAL = {".github/CODEOWNERS", "engine/lereels", "engine/uv.lock", "engine/requirements.txt"}
# Reviewed name-table update. No other font, mode, size or byte change qualifies.
PIXEL = "engine/assets/fonts/pixel.ttf"
OLD_PIXEL_SHA256 = "d08b3ac931196b8b5efc8140e639eac131b6fd8e43488788ed9124a14ae27b03"
NEW_PIXEL_SHA256 = "58736c903fbea29f7253e74164b59e5f2079def6fcf38afe96344a4ba49ee45b"
PRIVATE_VALUE = re.compile(
    rb"(?:ya29\.|GOCSPX-|THAA|IGAA|AIza|ghp_|github_pat_)[a-zA-Z0-9._-]{20,}"
    rb"|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"
    rb"|(?i:(?:access_token|refresh_token|client_secret|authorization)[\"']?\s*[:=]\s*[\"']?(?:bearer\s+)?[a-z0-9_./+~-]{20,}"
    rb"|[?&](?:x-amz-signature|x-goog-signature|signature|sig|token)=[^\s&\"']{20,})"
)


def allowed(name):
    path = PurePosixPath(name)
    if not name or path.is_absolute() or any(
        p in {"..", ".work", ".git"} or p.endswith(".reel") or p.startswith(".env") for p in path.parts
    ) or not re.fullmatch(r"[a-zA-Z0-9._/-]+", name):
        return False
    return name in ROOT | SPECIAL or path.suffix in AREAS.get(path.parts[0], set())


def git(*args):
    return subprocess.check_output(["git", *args])


def matches_font(rev, size, digest):
    if not git("ls-tree", rev, "--", PIXEL).startswith(b"100644 blob "):
        return False
    blob = f"{rev}:{PIXEL}"
    return (int(git("cat-file", "-s", blob)) == size
            and hashlib.sha256(git("cat-file", "blob", blob)).hexdigest() == digest)


def reviewed_font(base, head):
    return matches_font(base, 1461436, OLD_PIXEL_SHA256) and matches_font(head, 1461524, NEW_PIXEL_SHA256)


def main(base, head):
    names = git("diff", "--no-renames", "--diff-filter=ACMT", "--name-only", "-z", base, head)
    for raw in names.split(b"\0"):
        if not raw:
            continue
        name = raw.decode("utf-8", "replace")
        if name == PIXEL and reviewed_font(base, head):
            continue
        if not allowed(name) or not git("ls-tree", head, "--", name).startswith((b"100644 ", b"100755 ")):
            raise SystemExit("Unexpected path or file type. Review changed files locally.")
        blob = f"{head}:{name}"
        if int(git("cat-file", "-s", blob)) > 1_000_000:
            raise SystemExit("Review binary or large changes separately.")
        data = git("cat-file", "blob", blob)
        if b"\0" in data:
            raise SystemExit("Review binary or large changes separately.")
        if PRIVATE_VALUE.search(data):
            raise SystemExit("Possible credential or signed link. Review your changes privately before sharing.")
    print("Checked changed paths, file types and common credential patterns.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--staged"]:
        main("HEAD", git("write-tree").decode().strip())
    else:
        main(*sys.argv[1:])
