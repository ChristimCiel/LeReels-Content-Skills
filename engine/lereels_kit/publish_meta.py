# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Send one approved video URL to Instagram Login or Threads. No local URL fetches or write retries."""

import json
import re
import time
from contextlib import closing
from http.client import HTTPException, HTTPSConnection
from urllib.parse import urlencode, urlsplit

_ENDPOINTS = {
    "instagram": ("graph.instagram.com", "/v27.0"),
    "threads": ("graph.threads.com", "/v1.0"),
}
_MAX_RESPONSE = 65536


class MetaError(Exception):
    """Only show local instructions. Graph errors can echo the token, caption or signed URL."""


def _endpoint(platform):
    if platform not in _ENDPOINTS:
        raise MetaError("Choose instagram or threads.")
    return _ENDPOINTS[platform]


def validate_url(url: str) -> str:
    """Check URL syntax only. Never resolve a supplied hostname or follow a redirect."""
    invalid = "Use an HTTPS video link on a public domain, without login, spaces or a fragment."
    if not isinstance(url, str) or not re.fullmatch(r"[!-~]+", url) or any(c in url for c in "#\\"):
        raise MetaError(invalid)
    try:
        parts = urlsplit(url)
        host = parts.hostname or ""
        port = parts.port
    except ValueError:
        raise MetaError(invalid) from None
    if parts.scheme != "https" or parts.username is not None or port not in (443, None) or parts.netloc.endswith(":"):
        raise MetaError(invalid)
    labels = host.split(".")
    # Require a DNS name. Reject literals (including numeric IPv4 variants) and local suffixes.
    if (len(labels) < 2 or len(host) > 253 or not labels[-1].isalpha()
            or labels[-1] in {"localhost", "local", "localdomain", "lan", "home", "internal", "arpa", "onion"}
            or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in labels)):
        raise MetaError(invalid)
    return url


def _threads_length(caption):
    """Conservative estimate for emoji, including joiners, variants, flags and modifiers."""
    return sum(len(c.encode("utf-8")) if (
        0x1F000 <= ord(c) <= 0x1FAFF or 0x2190 <= ord(c) <= 0x2BFF or 0xE0020 <= ord(c) <= 0xE007F
        or c in "\u200d\ufe0f\u20e3©®‼⁉™ℹ〰〽㊗㊙"
    ) else 1 for c in caption)


def validate_caption(platform: str, caption: str) -> str:
    _endpoint(platform)
    limit = 2200 if platform == "instagram" else 500
    if not isinstance(caption, str) or len(caption) > limit:
        raise MetaError(f"Shorten the caption to at most {limit} characters.")
    if re.search(r"[\x00-\x09\x0b-\x1f\x7f-\x9f\ud800-\udfff\u202a-\u202e\u2066-\u2069]", caption):
        raise MetaError("Remove control characters from the post text.")
    if platform == "threads" and (length := _threads_length(caption)) > limit:
        raise MetaError(f"Shorten the Threads post. Estimated {length}/{limit} including UTF-8 bytes for emoji.")
    if platform == "instagram" and (len(re.findall(r"(?<!\w)#\w", caption)) > 30 or len(re.findall(r"(?<!\w)@\w", caption)) > 20):
        raise MetaError("Use at most 30 hashtags and 20 mentions on Instagram.")
    return caption


def _request(platform, token, path, form=None):
    """The host is fixed. Keep tokens out of URLs and signed media links out of request lines."""
    host, version = _endpoint(platform)
    if not isinstance(token, str) or len(token) > 8192 or not re.fullmatch(r"[A-Za-z0-9._~+/-]+=*", token):
        raise MetaError("Enter only a user access token for this platform.")
    headers = {"Authorization": f"Bearer {token}"}
    try:
        body = None
        if form is not None:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
            body = urlencode(form).encode("ascii")
        with closing(HTTPSConnection(host, timeout=20)) as connection:
            connection.set_debuglevel(0)
            connection.request("POST" if form is not None else "GET", version + path, body=body, headers=headers)
            response = connection.getresponse()
            raw = response.read(_MAX_RESPONSE + 1)
            status = response.status
    except (OSError, HTTPException, ValueError):
        raise MetaError("Connection failed. Check your network and the target account.") from None
    if status == 429:
        raise MetaError("Platform rate limit reached. Wait before any new attempt.")
    if status in (401, 403):
        raise MetaError("Check the user token, permissions and app access for this account.")
    if status != 200 or len(raw) > _MAX_RESPONSE:
        raise MetaError("Request rejected or unexpected response. Check the user token, permissions, video URL and format.")
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        raise MetaError("Unreadable response from the platform.") from None
    if not isinstance(data, dict) or "error" in data:
        raise MetaError("Unexpected response. Check the account and publishing permissions.")
    return data


def _id(value):
    if not isinstance(value, (str, int)) or not re.fullmatch(r"[1-9][0-9]{0,31}", str(value)):
        raise MetaError("Missing or invalid platform ID.")
    return str(value)


def identity(platform: str, token: str) -> tuple[str, str]:
    """Use Instagram's professional user_id, not its app-scoped id."""
    field = "user_id" if platform == "instagram" else "id"
    data = _request(platform, token, f"/me?fields={field},username")
    if "data" in data:
        rows = data["data"]
        if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
            raise MetaError("Could not identify exactly one account.")
        data = rows[0]
    name = data.get("username")
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9._]{1,64}", name):
        raise MetaError("Could not verify the account name.")
    return _id(data.get(field)), name


def _wait(platform, token, container):
    field = "status_code" if platform == "instagram" else "status"
    deadline = time.monotonic() + 300
    for attempt in range(5):
        delay = 30 if attempt == 0 else 60
        if time.monotonic() + delay >= deadline:
            break
        time.sleep(delay)
        if time.monotonic() >= deadline:
            break
        status = _request(platform, token, f"/{container}?fields={field}").get(field)
        if status == "FINISHED":
            if time.monotonic() >= deadline:
                break
            return
        if status == "PUBLISHED":
            raise MetaError("Already published. Check the account and do not post again.")
        if status in ("ERROR", "EXPIRED"):
            raise MetaError("Video processing failed or expired. Check the direct link, expiry and media format.")
        if status != "IN_PROGRESS":
            raise MetaError("Unknown video status. Check the account before taking further action.")
    raise MetaError("Video still processing. Stopped before sending the publish request.")


def publish(platform: str, token: str, account_id: str, video_url: str, caption: str, *,
            share_to_feed: bool = False, made_with_ai: bool = False) -> str:
    """Only call after showing the identified account, source, settings and text for approval."""
    account = _id(account_id)
    validate_url(video_url)
    validate_caption(platform, caption)
    if isinstance(token, str) and len(token) >= 12 and (token in caption or token in video_url):
        raise MetaError("Remove the access token from the video link or post text.")
    if not isinstance(share_to_feed, bool) or not isinstance(made_with_ai, bool):
        raise MetaError("Choose yes or no for the post settings.")
    if platform == "instagram":
        edge = "media"
        form = {"media_type": "REELS", "caption": caption, "share_to_feed": str(share_to_feed).lower()}
        if made_with_ai:
            form["is_ai_generated"] = "true"
    else:
        if share_to_feed:
            raise MetaError("Share to feed is only available on Instagram.")
        edge = "threads"
        form = {"media_type": "VIDEO", "text": caption}
        if made_with_ai:
            form["is_made_with_ai"] = "true"
    form["video_url"] = video_url
    path = f"/{account}/{edge}"
    container = _id(_request(platform, token, path, form).get("id"))
    _wait(platform, token, container)
    try:
        return _id(_request(platform, token, path + "_publish", {"creation_id": container}).get("id"))
    except (MetaError, KeyboardInterrupt):
        raise MetaError("Publish result unknown. Check the account before retrying to avoid a duplicate post.") from None
