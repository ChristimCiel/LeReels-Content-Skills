# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""One approved MP4, one YouTube upload. Never persist the token or session URI."""

import json
import os
import re
import stat
from contextlib import closing
from http.client import HTTPException, HTTPSConnection
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

HOST = "youtube.googleapis.com"
UPLOAD = "/upload/youtube/v3/videos"
VISIBILITY = ("private", "unlisted", "public")
UNKNOWN = "YouTube upload outcome unknown. Check YouTube Studio before trying again to avoid a duplicate."


class YouTubeError(Exception):
    """Safe to show in a terminal, with no server text, tokens or local paths."""


def validate(title: str, description: str, visibility: str, made_for_kids: bool, synthetic: bool) -> None:
    if not isinstance(title, str) or not title.strip() or len(title) > 100:
        raise YouTubeError("Enter a YouTube title of 1 to 100 characters.")
    if not isinstance(description, str) or len(description) > 5000:
        raise YouTubeError("Use at most 5,000 characters for the YouTube description.")
    invalid = r"[<>\x00-\x09\x0b-\x1f\x7f-\x9f\ud800-\udfff\u2028-\u202e\u2066-\u2069]"
    if "\n" in title or re.search(invalid, title + description):
        raise YouTubeError("Keep the title on one line. Remove angle brackets and control characters from the text.")
    if visibility not in VISIBILITY:
        raise YouTubeError("Choose private, unlisted or public for YouTube.")
    if not isinstance(made_for_kids, bool) or not isinstance(synthetic, bool):
        raise YouTubeError("Answer both questions about children and realistic altered or synthetic media.")


def _request(token, method, target, *, host=HOST, body=None, headers=None):
    if not isinstance(token, str) or len(token) > 8192 or not re.fullmatch(r"[A-Za-z0-9._~+/-]+=*", token):
        raise YouTubeError("Enter only a temporary Google OAuth access token.")
    try:
        with closing(HTTPSConnection(host, timeout=90)) as connection:
            connection.set_debuglevel(0)
            connection.request(method, target, body=body, headers={"Authorization": f"Bearer {token}", **(headers or {})})
            response = connection.getresponse()
            if response.status not in ((200, 201) if method == "PUT" else (200,)):
                if method == "PUT":
                    raise YouTubeError(UNKNOWN)
                if response.status == 401:
                    raise YouTubeError("Google rejected the access token. Authorize the channel again.")
                if response.status == 403:
                    raise YouTubeError("Check YouTube Data API access, upload and read permissions, and your quota.")
                raise YouTubeError("YouTube declined the request. No video bytes were sent.")
            if method == "POST":
                return response.getheader("Location")
            data = response.read(65537)
            if len(data) > 65536:
                raise ValueError
            result = json.loads(data)
            if not isinstance(result, dict) or "error" in result:
                raise ValueError
            return result
    except KeyboardInterrupt:
        if method != "PUT":
            raise
        raise YouTubeError(UNKNOWN) from None
    except (OSError, HTTPException, ValueError, RecursionError):
        raise YouTubeError(UNKNOWN if method == "PUT" else "Cannot confirm the YouTube request. No video bytes were sent.") from None


def identity(token: str) -> tuple[str, str]:
    target = "/youtube/v3/channels?mine=true&part=id,snippet&maxResults=2&fields=nextPageToken,items(id,snippet(title))"
    result = _request(token, "GET", target)
    items = result.get("items")
    if not isinstance(items, list) or len(items) != 1 or result.get("nextPageToken"):
        raise YouTubeError("Authorize exactly one YouTube channel and try again.")
    try:
        channel, name = items[0]["id"], items[0]["snippet"]["title"]
        if re.fullmatch(r"[A-Za-z0-9_-]{1,128}", channel) and isinstance(name, str) and name.isprintable() and name.strip():
            return channel, name
    except (KeyError, TypeError):
        pass
    raise YouTubeError("Cannot verify the YouTube channel name and ID. Check the selected account.")


def _session(location):
    # Never forward credentials or the recording to arbitrary server-supplied URLs.
    if isinstance(location, str) and re.fullmatch(r"[!-~]+", location):
        try:
            uri = urlsplit(location)
            if (uri.scheme == "https" and uri.netloc in (HOST, "www.googleapis.com")
                    and uri.path == UPLOAD and not uri.fragment and parse_qs(uri.query).get("upload_id")):
                return uri.netloc, f"{UPLOAD}?{uri.query}"
        except ValueError:
            pass
    raise YouTubeError("Cannot verify the YouTube upload destination. No video bytes were sent.")


def publish(token: str, path: Path, title: str, description: str, visibility: str, made_for_kids: bool, synthetic: bool) -> str:
    """Start a resumable session and stream the approved snapshot once, without retrying."""
    validate(title, description, visibility, made_for_kids, synthetic)
    metadata = json.dumps({
        "snippet": {"title": title, "description": description},
        "status": {"privacyStatus": visibility, "selfDeclaredMadeForKids": made_for_kids, "containsSyntheticMedia": synthetic},
    }).encode("utf-8")
    try:
        with path.open("rb") as file:
            info = os.fstat(file.fileno())
            if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= 256 * 1024**3:
                raise YouTubeError("Choose a nonempty video up to 256 GiB.")
            length = str(info.st_size)
            location = _request(
                token, "POST", UPLOAD + "?uploadType=resumable&part=id,snippet,status&notifySubscribers=false",
                body=metadata,
                headers={"Content-Type": "application/json; charset=UTF-8", "Content-Length": str(len(metadata)),
                         "X-Upload-Content-Length": length, "X-Upload-Content-Type": "video/mp4"},
            )
            host, target = _session(location)
            result = _request(token, "PUT", target, host=host, body=file,
                              headers={"Content-Type": "video/mp4", "Content-Length": length})
    except OSError:
        raise YouTubeError("Cannot read the approved video. Check YouTube Studio before trying again.") from None

    video_id = result.get("id")
    if not isinstance(video_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", video_id):
        raise YouTubeError(UNKNOWN)
    status = result.get("status")
    actual = status.get("privacyStatus") if isinstance(status, dict) else None
    if actual not in VISIBILITY:
        actual = "unknown"
    if isinstance(status, dict) and status.get("uploadStatus") in ("failed", "rejected", "deleted"):
        raise YouTubeError(f"YouTube could not process video {video_id}. Check YouTube Studio before another upload.")
    change = f" (requested {visibility})" if actual != visibility else ""
    print(f"YouTube reports visibility as {actual}{change}. Check processing and visibility in YouTube Studio.")
    return video_id
