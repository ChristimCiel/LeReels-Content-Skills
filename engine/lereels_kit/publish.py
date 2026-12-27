# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""An offline check by default. Only the person at the keyboard can approve a post."""

import argparse
import getpass
import hashlib
import re
import secrets
import shutil
import sys
import tempfile
import warnings
from pathlib import Path
from urllib.parse import urlsplit

from . import Problem, publish_media, publish_meta, publish_youtube

GUIDES = {
    "instagram": (
        "Instagram Reels",
        "Connect a professional account in Meta's Instagram API setup with Instagram business login.\n"
        "Generate an Instagram user token with instagram_business_basic and instagram_business_content_publish.\n"
        "Use a direct HTTPS link to the approved video. Choose whether to share in Feed and label AI use.",
    ),
    "threads": (
        "Threads",
        "Use a Threads profile authorized for your Meta app. Accept the tester invitation if needed.\n"
        "Get a Threads user token with threads_basic and threads_content_publish.\n"
        "Use a direct HTTPS link to the approved video. Review the post text and AI label.",
    ),
    "youtube": (
        "YouTube",
        "Enable YouTube Data API v3. Authorize the channel with youtube.readonly and youtube.upload.\n"
        "Use a Google OAuth access token. The video comes from this computer. Visibility starts at private.\n"
        "Choose the audience and disclose realistic altered or synthetic content.",
    ),
}


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        # Bad arguments can include a credential pasted in the wrong place.
        self.exit(2, "Check 'publish --help'. Never put a token or video URL on the command line.\n")


def _arguments(argv):
    parser = _Parser(prog="lereels publish", allow_abbrev=False,
                     description="Check an MP4 offline. Use one platform per run. See docs/publishing.md.")
    parser.add_argument("file", nargs="?", type=Path, help="Local MP4. Omit for setup instructions.")
    parser.add_argument("--platform", required=True, choices=list(GUIDES))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prepare", metavar="NEW.mp4", type=Path, help="Make a separate local copy for Meta.")
    mode.add_argument("--rehearse", action="store_true", help="Practice the prompts offline, with no login.")
    mode.add_argument("--check-account", action="store_true", help="Read the authorized profile only. Omit FILE.")
    mode.add_argument("--live", action="store_true", help="Identify an account, then ask before sending one video.")
    args = parser.parse_args(argv)
    if args.check_account and args.file:
        raise Problem("Use --check-account without a file.")
    if not args.file and (args.live or args.prepare or args.rehearse):
        raise Problem("Choose the approved local MP4.")
    return args


def _terminal():
    if not all(stream.isatty() for stream in (sys.stdin, sys.stdout, sys.stderr)):
        raise Problem("Use a private interactive terminal without recording, pipes or redirection.")


def _hidden(prompt):
    # The launcher suppresses warnings. Explicitly block getpass's visible-input fallback.
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            value = getpass.getpass(prompt).strip()
        except getpass.GetPassWarning:
            raise Problem("Hidden input unavailable. Use a private terminal.") from None
    if not value:
        raise Problem("No value entered.")
    return value


def _account(platform):
    label = GUIDES[platform][0]
    print(f"Entering the {label} access token sends it to that provider to identify your account.")
    print("Use only a user access token for this platform. Never paste passwords, app secrets or refresh tokens.")
    token = _hidden(f"{label} user access token (hidden, blank cancels) > ")
    if (not re.fullmatch(r"[A-Za-z0-9._~+/-]{10,8192}=*", token)
            or re.fullmatch(r"[a-fA-F0-9]{32}", token)
            or token.startswith(("AIza", "1//", "GOCSPX-", "ghp_", "github_pat_", "EAA", "sk-"))
            or (platform != "threads" and token.startswith("THAA"))
            or (platform != "instagram" and token.startswith("IGAA"))
            or (platform != "youtube" and token.startswith("ya29."))):
        raise Problem("Check the selected platform and use its user access token.")
    if platform == "youtube":
        account, name = publish_youtube.identity(token)
    else:
        account, name = publish_meta.identity(platform, token)
    print(f"Connected to {label} as {name!r} (ID {account}).")
    return token, account, name


def _choice(prompt, choices, default=None):
    while True:
        reply = input(prompt + " > ").strip().lower() or default
        if reply in choices:
            return reply
        print("Choose " + " / ".join(choices) + " or press Ctrl+C to cancel.")


def _yes(prompt):
    return _choice(prompt + " [yes/no]", ("yes", "no")) == "yes"


def _text(prompt):
    text = input(prompt + " > ").strip()
    if re.search(r"[\x00-\x1f\x7f-\x9f\ud800-\udfff\u202a-\u202e\u2066-\u2069]", text):
        raise Problem("Remove hidden control characters from the post.")
    if re.search(r"(?i)(?:\b(?:bearer\s+|access_token=|refresh_token=|client_secret=)|"
                 r"\b(?:ya29\.|igaa|thaa|eaa|aiza|ghp_|github_pat_|gocspx-|sk-)[a-z0-9_.-]{8,}|"
                 r"[?&](?:token|key|signature|sig|auth|x-amz-[\w-]+|x-goog-[\w-]+|policy|expires)=)", text):
        raise Problem("This looks like a private value or signed link. Keep it out of public text.")
    return text


def _settings(platform):
    print("Post text may be public. Never paste tokens or private links in text fields.")
    if platform == "youtube":
        title = _text("Title")
        description = _text(r"Description (optional, use \n for line breaks)").replace("\\n", "\n")
        visibility = _choice("Visibility [private / unlisted / public, Enter for private]", publish_youtube.VISIBILITY, "private")
        kids = _yes("Is the video made for kids?")
        synthetic = _yes("Does it contain realistic altered or synthetic content requiring disclosure?")
        publish_youtube.validate(title, description, visibility, kids, synthetic)
        return dict(title=title, description=description, visibility=visibility, made_for_kids=kids, synthetic=synthetic)
    caption = _text(r"Post text (optional, use \n for line breaks)").replace("\\n", "\n")
    publish_meta.validate_caption(platform, caption)
    feed = platform == "instagram" and _yes("Also share the Reel in Feed?")
    ai = _yes("Include an AI disclosure?")
    return dict(caption=caption, share_to_feed=feed, made_with_ai=ai)


def _review(platform, source, summary, settings):
    print(f"\n{GUIDES[platform][0]} | {str(source)!r}\n{summary}")
    if platform == "youtube":
        print(f"Title: {settings['title']!r}\nDescription: {settings['description']!r}")
        print(f"Visibility: {settings['visibility']} | Made for kids: {settings['made_for_kids']} | "
              f"Altered or synthetic: {settings['synthetic']} | Subscriber notifications: off")
    else:
        print(f"Post: {settings['caption']!r}\nAI disclosure: {settings['made_with_ai']}")
        if platform == "instagram":
            print(f"Also share to Feed: {settings['share_to_feed']}")
        print("A live post uses the account audience settings. No private draft.")


def _digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def _send(platform, source, directory):
    # Bind approval to a private snapshot for direct uploads. Meta reads the user's URL instead.
    reviewed = source
    if platform == "youtube":
        reviewed = directory / "approved.mp4"
        shutil.copyfile(source, reviewed)
    signature = _digest(reviewed)
    summary = publish_media.inspect(reviewed, platform, strict=True)
    data = _settings(platform)
    url = None
    if platform != "youtube":
        print("Meta downloads your video from the link. Verify it serves exactly this MP4 without login.")
        print("Use your own stable, time-limited link. Anyone with the link may be able to read it.")
        url = publish_meta.validate_url(_hidden("Direct HTTPS video link (hidden) > "))
    token, account, name = _account(platform)
    if (url and token in url) or any(token in v or (url and url in v) for v in data.values() if isinstance(v, str)):
        raise Problem("Remove private values from the post.")
    _review(platform, source, summary, data)
    print(f"Account: {name!r} (ID {account}). Local file SHA-256: {signature}")
    if url:
        print(f"Media host: {urlsplit(url).hostname}. This tool cannot verify the remote bytes.")
        print("Open the approved link yourself. Verify the video and keep the link valid during publishing.")
        if _hidden("Paste that verified link again (hidden) > ") != url:
            raise Problem("The two video links differ. No submission made.")
    if not _yes("Have you reviewed the finished video and cleared all rights, including music and appearances?"):
        return False
    # A fresh challenge also prevents an accidental multi-line paste from approving a post.
    phrase = f"PUBLISH {secrets.randbelow(1_000_000):06d}"
    if input(f"Send this video now to {GUIDES[platform][0]}? Type {phrase} or Enter to cancel > ") != phrase:
        return False
    if _digest(source) != signature or (reviewed != source and _digest(reviewed) != signature):
        raise Problem("The file changed. Review it again before submitting.")
    print("Submitting once. If interrupted, check the account before trying again.", flush=True)
    if platform == "youtube":
        result = publish_youtube.publish(token, reviewed, **data)
        print(f"Upload accepted. Video ID {result}. Check YouTube Studio before sharing.")
    else:
        print("Waiting for the video to process. This can take several minutes.", flush=True)
        result = publish_meta.publish(platform, token, account, url, **data)
        print(f"Publish request accepted. Post ID {result}. Verify the post in {GUIDES[platform][0]}.")
    return True


def main(argv):
    try:
        args = _arguments(argv)
        platform = args.platform
        label, guide = GUIDES[platform]
        if args.check_account or args.live:
            _terminal()
        if args.check_account:
            _account(platform)
            print("Identity checked only. Posting rights and video acceptance remain untested.")
            return 0
        if not args.file:
            print(f"{label} setup\n{guide}\nSee docs/publishing.md. No platform contacted.")
            return 0
        source = args.file.expanduser().absolute()
        if source.suffix.lower() != ".mp4" or not source.is_file() or source.is_symlink() or not source.stat().st_size:
            raise Problem("Use one nonempty local MP4 file, not a link.")
        if args.prepare:
            print(publish_media.prepare(source, args.prepare.expanduser().absolute(), platform))
            print(f"Local copy only: {str(args.prepare)!r}. Watch it and check the audio before sharing.")
            return 0
        if not args.live:
            summary = publish_media.inspect(source, platform)
            print(f"Offline only. No account lookup or upload.\n{label}\n{summary}\n{guide}")
            if args.rehearse:
                _review(platform, source, summary, _settings(platform))
                print("Rehearsal complete. Nothing sent or saved.")
            return 0
        with tempfile.TemporaryDirectory(prefix="lereels-publish-") as directory:
            if _send(platform, source, Path(directory)):
                return 0
        print("Cancelled. No post submitted.")
        return 1
    except (Problem, publish_meta.MetaError, publish_youtube.YouTubeError) as error:
        print(f"STOP: {error}")
        return 2
    except (KeyboardInterrupt, EOFError):
        print("\nStopped. If submission began, check the platform before retrying.")
        return 1
    except Exception:
        # Never disclose provider payloads, private URLs or exception arguments.
        print("STOP: Unable to complete this step. Check local files and platform status before trying again.")
        return 2
