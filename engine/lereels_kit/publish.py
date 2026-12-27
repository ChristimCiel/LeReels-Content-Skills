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

from . import Problem, publish_history, publish_media, publish_meta, publish_source, publish_youtube

APPS = {
    "instagram": "Instagram → Create Reel → select MP4 → review cover, caption, Feed and AI disclosure.",
    "threads": "Threads → New thread → attach MP4 → review text, audience, replies and AI disclosure.",
    "youtube": "YouTube Studio → Create → Upload videos → review audience and disclosure. Start private.",
}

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
    parser.add_argument("--platform", choices=list(GUIDES), help="Required except for the local status overview.")
    parser.add_argument("--lang", choices=["en", "zh"], default="en", help="Offline setup and rehearsal prompts.")
    parser.add_argument("--require-ready", action="store_true", help="Return 3 before rehearsal if a Meta copy is needed.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prepare", metavar="NEW.mp4", type=Path, help="Make a separate local copy for Meta.")
    mode.add_argument("--rehearse", action="store_true", help="Practice the prompts offline, with no login.")
    mode.add_argument("--check-account", action="store_true", help="Read the authorized profile only. Omit FILE.")
    mode.add_argument("--status", action="store_true", help="Show local send records for this exact MP4. No network.")
    mode.add_argument("--resolve", action="store_true", help="Check account identity and reconcile an unknown result. No post.")
    mode.add_argument("--live", action="store_true", help="Identify an account, then ask before sending one video.")
    args = parser.parse_args(argv)
    if args.require_ready and (not args.file or args.live or args.check_account or args.resolve or args.status or args.prepare):
        raise Problem("Use --require-ready with a local file check or rehearsal only.")
    if args.lang == "zh" and (args.live or args.check_account or args.resolve or args.status or args.prepare):
        raise Problem("--lang zh 僅供離線設定說明、檔案檢查及演練使用。")
    if args.check_account and args.file:
        raise Problem("Use --check-account without a file.")
    if not args.platform and not args.status:
        parser.error("Choose a platform")
    if not args.file and (args.live or args.prepare or args.rehearse or args.status or args.resolve):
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
        if reply in ("cancel", "取消"):
            raise KeyboardInterrupt
        reply = {"是": "yes", "否": "no", "私人": "private", "公開": "public", "不公開": "unlisted"}.get(reply, reply)
        if reply in choices:
            return reply
        raise Problem("Choose " + " / ".join(choices) + ". Nothing submitted.")


def _yes(prompt):
    return _choice(prompt + " [yes/no]", ("yes", "no")) == "yes"


def _text(prompt, *, zh=False, title=False):
    # A pasted line like "yes" is indistinguishable from a setting until
    # the creator explicitly ends the text field, even for one-line input.
    lines = []
    try:
        line = input(prompt + " > ")
        paste = not title and line.strip() == "/paste"
        if paste:
            line = input()
        while line != "/end":
            if title and lines:
                raise Problem("影片標題限一行，下一行請輸入 /end。" if zh
                              else "Keep the title on one line, followed by /end on the next line.")
            lines.append(line)
            if len(lines) > 5001:
                raise Problem("文字行數過多。" if zh else "Too many lines.")
            line = input()
    except EOFError:
        raise Problem("未讀到 /end。請重新執行，並在每欄文字後另起一行輸入 /end。" if zh
                      else "Missing /end. Start again and finish each text field with /end on its own line.") from None
    text = "\n".join(lines)
    if not paste and len(lines) == 1:
        text = text.strip()
        if not title:
            text = text.replace("\\n", "\n")
    if title and (not text or "\n" in text):
        raise Problem("請輸入一行影片標題。" if zh else "Enter a one-line title.")
    if re.search(r"[\x00-\x09\x0b-\x1f\x7f-\x9f\ud800-\udfff\u202a-\u202e\u2066-\u2069]", text):
        raise Problem("Remove hidden control characters from the post.")
    if re.search(r"(?i)(?:\b(?:bearer\s+|access_token=|refresh_token=|client_secret=)|"
                 r"\b(?:ya29\.|igaa|thaa|eaa|aiza|ghp_|github_pat_|gocspx-|sk-)[a-z0-9_.-]{8,}|"
                 r"[?&](?:token|key|signature|sig|auth|x-amz-[\w-]+|x-goog-[\w-]+|policy|expires)=)", text):
        raise Problem("This looks like a private value or signed link. Keep it out of public text.")
    return text


def _settings(platform, zh=False):
    if zh:
        print("勿填入憑證或私人連結。每欄文字結束後，請另起一行輸入 /end。按 Ctrl+C 取消。")
        print(r"貼文或說明可直接貼上多行，也可先輸入 /paste。單行輸入可用 \n 換行。")
    else:
        print("Post text may be public. Never paste tokens or private links in text fields.")
        print("Finish each text field with /end on its own line. Ctrl+C cancels.")
        print(r"Paste multiple lines directly or type /paste first. On one line, use \n for line breaks.")
    if platform == "youtube":
        title = _text("影片標題（限一行，下一行輸入 /end）" if zh else "Title (one line, then /end)", zh=zh, title=True)
        description = _text("影片說明（輸入 /end 結束或略過）" if zh else "Description (/end to finish or skip)", zh=zh)
        visibility = _choice("觀看權限 [私人 / 不公開 / 公開，Enter 預設私人]" if zh else
                             "Visibility [private / unlisted / public, Enter for private]", publish_youtube.VISIBILITY, "private")
        kids = _yes("這是為兒童打造的影片嗎？" if zh else "Is the video made for kids?")
        synthetic = _yes("是否有需要揭露的擬真變造或合成內容？" if zh else
                         "Does it contain realistic altered or synthetic content requiring disclosure?")
        publish_youtube.validate(title, description, visibility, kids, synthetic)
        return dict(title=title, description=description, visibility=visibility, made_for_kids=kids, synthetic=synthetic)
    caption = _text("貼文（輸入 /end 結束或略過）" if zh else "Post text (/end to finish or skip)", zh=zh)
    publish_meta.validate_caption(platform, caption)
    feed = platform == "instagram" and _yes("也要分享到動態消息嗎？" if zh else "Also share the Reel in Feed?")
    ai = _yes("要加上 AI 揭露標籤嗎？" if zh else "Include an AI disclosure?")
    return dict(caption=caption, share_to_feed=feed, made_with_ai=ai)


def _review(platform, source, summary, settings, zh=False):
    print(f"\n{GUIDES[platform][0]} | {str(source)!r}\n{summary}")
    if zh:
        yes = {True: "是", False: "否"}
        if platform == "youtube":
            visibility = {"private": "私人", "unlisted": "不公開", "public": "公開"}
            print(f"標題　{settings['title']}\n說明\n{settings['description']}")
            print(f"觀看權限　{visibility[settings['visibility']]}　兒童向　{yes[settings['made_for_kids']]}　"
                  f"合成內容揭露　{yes[settings['synthetic']]}　頻道通知　關閉")
        else:
            print(f"貼文\n{settings['caption']}\nAI 揭露　{yes[settings['made_with_ai']]}")
            if platform == "instagram":
                print(f"分享到動態消息　{yes[settings['share_to_feed']]}")
            print("正式送出時適用帳號的受眾設定，無私人草稿。")
        return
    if platform == "youtube":
        print(f"Title: {settings['title']!r}\nDescription:\n{settings['description']}")
        print(f"Visibility: {settings['visibility']} | Made for kids: {settings['made_for_kids']} | "
              f"Altered or synthetic: {settings['synthetic']} | Subscriber notifications: off")
    else:
        print(f"Post:\n{settings['caption']}\nAI disclosure: {settings['made_with_ai']}")
        if platform == "instagram":
            print(f"Also share to Feed: {settings['share_to_feed']}")
        print("A live post uses the account audience settings. No private draft.")


def _digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def _records(source, platform, resolve):
    signature = _digest(source)
    if not resolve:
        print("Local records for this exact MP4 only. No account lookup. Check the actual result in the app.")
        for key in ([platform] if platform else GUIDES):
            rows = publish_history.status(signature, key)
            print(GUIDES[key][0], ", ".join(f"{tag}: {state}" for tag, state in rows) or "no local record")
        print("Check each prepared copy separately. For unknown results, verify the account before --resolve.")
        return 0
    _, account, _ = _account(platform)
    with publish_history.record(signature, platform, account, resolving=True) as update:
        print("Check that account in the app, including pending uploads. Leave uncertain results blocked.")
        answer = input("Type PRESENT if found, VERIFIED ABSENT only if definitely missing, or Enter to stop > ")
        if answer not in ("PRESENT", "VERIFIED ABSENT"):
            return 1
        update(answer == "PRESENT")
        print("Local record updated. No post sent. Any new attempt requires a separate approval.")
        return 0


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
    tag = publish_history.label(platform, account)
    print(f"Account: {name!r} (ID {account}). Local file SHA-256: {signature}")
    print(f"Approval saves a local duplicate guard: platform, file and account fingerprints ({tag}), and result.")
    if any(key == tag and state != "cleared" for key, state in publish_history.status(signature, platform)):
        raise Problem("Send blocked for this file and account. Check --status and the app before resolving unknown results.")
    if url:
        print(f"Approval downloads the entire video from {urlsplit(url).hostname} for comparison before sending the link to Meta.")
        print("Use an immutable file. Meta retrieves it separately and may see different bytes if it changes.")
    if not _yes("Have you reviewed the finished video and cleared all rights, including music and appearances?"):
        return False
    # A fresh challenge also prevents an accidental multi-line paste from approving a post.
    phrase = f"PUBLISH {secrets.randbelow(1_000_000):06d}"
    if input(f"Send this video now to {GUIDES[platform][0]}? Type {phrase} or Enter to cancel > ") != phrase:
        return False
    if _digest(source) != signature or (reviewed != source and _digest(reviewed) != signature):
        raise Problem("The file changed. Review it again before submitting.")
    if url:
        publish_source.verify(url, source.stat().st_size, signature)
        if _digest(source) != signature:
            raise Problem("The file changed during verification. No submission made.")
    print("Submitting once. If interrupted, check --status and the account before trying again.", flush=True)
    with publish_history.record(signature, platform, account):
        _submit(platform, token, reviewed, account, url, data)
    return True


def _submit(platform, token, reviewed, account, url, data):
    if platform == "youtube":
        result = publish_youtube.publish(token, reviewed, **data)
        print(f"Upload accepted. Video ID {result}. Check YouTube Studio before sharing.")
    else:
        print("Waiting for the video to process. This can take several minutes.", flush=True)
        result = publish_meta.publish(platform, token, account, url, **data)
        print(f"Publish request accepted. Post ID {result}. Verify the post in {GUIDES[platform][0]}.")


def main(argv):
    try:
        args = _arguments(argv)
        platform = args.platform
        if args.check_account or args.live or args.resolve:
            _terminal()
        if platform:
            label, guide = GUIDES[platform]
            app = "No token needed in the app. " + APPS[platform] + " Stop before sharing."
            if args.lang == "zh":
                app = "用平台 App 不需要 token。" + {
                    "instagram": "建立 Reel → 選成片和封面 → 核對裁切、文案、動態消息與 AI 標示。",
                    "threads": "建立串文 → 附加影片 → 核對文字、受眾、回覆及 AI 標示。",
                    "youtube": "YouTube Studio → 建立 → 上傳影片 → 核對頻道、觀眾和揭露。先選私人。",
                }[platform] + "請停在送出前。"
        if args.check_account:
            _account(platform)
            print("Identity checked only. Posting rights and video acceptance remain untested.")
            return 0
        if not args.file:
            if args.lang == "zh":
                print(f"{label} 離線設定說明\n{app}\n需要 API 時再看 docs/zh-TW/publishing.md。未連線。")
                return 0
            print(f"{label} setup\n{app}\nOptional API route only:\n{guide}\nSee docs/publishing.md. No platform contacted.")
            return 0
        source = args.file.expanduser().absolute()
        if source.suffix.lower() != ".mp4" or not source.is_file() or source.is_symlink() or not source.stat().st_size:
            raise Problem("Use one nonempty local MP4 file, not a link.")
        if args.status or args.resolve:
            return _records(source, platform, args.resolve)
        if args.prepare:
            print(publish_media.prepare(source, args.prepare.expanduser().absolute(), platform))
            print(f"Local copy only: {str(args.prepare)!r}. Watch it and check the audio before sharing.")
            return 0
        if not args.live:
            summary = publish_media.inspect(source, platform)
            state = "PREPARE COPY before API use" if "--prepare" in summary else "PASS local file checks"
            notice = "離線檢查，未查詢帳號或上傳。" if args.lang == "zh" else "Offline only. No account lookup or upload."
            print(f"{notice}\n{label} | {state}\n{summary}\n{app}")
            if "--prepare" in summary:
                print("需要先建立 API 用的副本。請加上 --prepare NEW.mp4。" if args.lang == "zh"
                      else "API file is not ready. Rehearsal can still preview text and settings.")
                if args.require_ready:
                    return 3
            print("選用 API 請見 docs/zh-TW/publishing.md。" if args.lang == "zh"
                  else "Optional API setup: engine/lereels publish --platform " + platform)
            if args.rehearse:
                try:
                    data = _settings(platform, args.lang == "zh")
                except (KeyboardInterrupt, EOFError):
                    print("\n已取消演練。未登入、未傳送、未儲存貼文。" if args.lang == "zh"
                          else "\nRehearsal cancelled. Nothing sent or saved.")
                    return 1
                _review(platform, source, summary, data, args.lang == "zh")
                print("演練結束。未登入、未傳送、未儲存貼文。" if args.lang == "zh" else "Rehearsal complete. Nothing sent or saved.")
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
