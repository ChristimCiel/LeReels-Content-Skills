# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Offline MP4 preflight for finished LeReels exports. No URLs or external tracks."""

import os
import re
import subprocess
import tempfile
from pathlib import Path

from . import Problem, media

# Seconds, decimal bytes and average video kb/s. This checks common incompatibilities,
# not GOP structure, instantaneous peaks, or the bytes a remote server will serve.
_META = {"instagram": (900, 300_000_000, 25_000), "threads": (300, 1_000_000_000, 100_000)}
_INVALID = "Cannot read the MP4. Choose a completed local export with video and sound."


def _layout(path, size):
    """Walk only the movie and track headers. Never scan compressed packets for tag names."""
    with path.open("rb") as file:
        remaining = 4096

        def boxes(pos, end):
            nonlocal remaining
            while pos < end:
                remaining -= 1
                if remaining < 0:
                    raise Problem(_INVALID)
                file.seek(pos)
                head = file.read(8)
                length, tag = int.from_bytes(head[:4]), head[4:]
                start = pos + 8
                if length == 1:
                    length = int.from_bytes(file.read(8))
                    start += 8
                stop = pos + length if length else end
                if len(head) != 8 or not start <= stop <= end:
                    raise Problem(_INVALID)
                yield tag, start, stop
                pos = stop

        top = list(boxes(0, size))
        kinds = [t for t, _, _ in top]
        if b"ftyp" not in kinds or kinds.count(b"moov") != 1 or b"mdat" not in kinds:
            raise Problem(_INVALID)
        _, movie, end = top[kinds.index(b"moov")]
        edits = False
        seconds = 0.0
        for tag, a, b in boxes(movie, end):
            if tag == b"trak":
                for child, _, _ in boxes(a, b):
                    if child in (b"edts", b"elst"):
                        edits = True
            if tag == b"mvhd":  # Version 1 has 64-bit creation, modification and duration fields.
                file.seek(a)
                header = file.read(min(32, b - a))
                if not header or header[0] not in (0, 1):
                    raise Problem(_INVALID)
                width = 8 if header[0] else 4
                pos = 4 + 2 * width
                scale = int.from_bytes(header[pos:pos + 4])
                if not scale or len(header) < pos + 4 + width:
                    raise Problem(_INVALID)
                seconds = int.from_bytes(header[pos + 4:pos + 4 + width]) / scale
        if seconds <= 0:
            raise Problem(_INVALID)
        return seconds, kinds.index(b"moov") < kinds.index(b"mdat"), edits


def _ffmpeg(path, *args, timeout=30):
    # Force the local file demuxer. Never echo FFmpeg diagnostics, which may contain paths or metadata.
    command = [media.ffmpeg(), "-hide_banner", "-nostdin", "-n", "-xerror", "-threads", "1",
               "-protocol_whitelist", "file", "-f", "mov", "-i", str(path.absolute()), *args]
    try:
        result = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        raise Problem("FFmpeg could not finish. Check the local file and available disk space.") from None
    if result.returncode:
        raise Problem(_INVALID)
    return result.stderr.decode("utf-8", "replace").partition("\nStream mapping:")[0]


def _inspect(path, platform, strict):
    if platform not in (*_META, "youtube"):
        raise Problem("Choose instagram, threads or youtube.")
    if path.suffix.lower() != ".mp4" or path.is_symlink() or not path.is_file() or any(ord(c) < 32 for c in str(path)):
        raise Problem(_INVALID)
    size = path.stat().st_size
    seconds, fast, edits = _layout(path, size)
    # The bundled FFmpeg may not include ffprobe. Decode one frame and read its input stream summary.
    info = _ffmpeg(path, "-map", "0:v:0", "-frames:v", "1", "-an", "-abort_on", "empty_output", "-f", "null", "-")
    videos = re.findall(r"^  Stream #0:\d+[^\n]*?: Video: (.*)$", info, re.M)
    audio = re.findall(r"^  Stream #0:\d+[^\n]*?: Audio: (.*)$", info, re.M)
    if len(videos) != 1 or len(audio) != 1 or "attached pic" in videos[0]:
        raise Problem(_INVALID)
    video, sound = videos[0], audio[0]
    shape = re.search(r", (\d+)x(\d+)\b", video)
    if not shape:
        raise Problem(_INVALID)
    width, height = map(int, shape.groups())
    summary = f"{width}x{height}, {seconds:.2f} s, {size / 1_000_000:.2f} MB"
    if platform == "youtube":
        if seconds > 12 * 3600 or size > 256 * 1024**3:
            raise Problem("Choose a shorter file, at most 12 hours and 256 GiB.")
        return summary, seconds

    duration, limit, bitrate = _META[platform]
    if (platform == "instagram" and seconds < 3) or seconds > duration:
        raise Problem("Use 3 to 900 seconds for Instagram or over 0 to 300 seconds for Threads.")
    if size > limit:
        raise Problem(f"Reduce the MP4 size to at most {limit // 1_000_000} MB.")
    if not (0 < width <= 1920 and height > 0 and 0.01 <= width / height <= 10):
        raise Problem("Re-export at up to 1920 pixels wide. Use 9:16 for a vertical video.")
    fps = re.search(r"([0-9]+(?:\.[0-9]+)?) fps\b", video)
    rate = re.search(r"(\d+) kb/s", video)
    if not fps or not 23 <= float(fps[1]) <= 60 or not rate or int(rate[1]) > bitrate:
        raise Problem(f"Re-export at 23 to 60 fps with video up to {bitrate // 1000} Mbps.")
    if not video.startswith("h264 ") or "yuv420p" not in video or "progressive" not in video:
        raise Problem("Use a LeReels H.264 progressive 4:2:0 export.")
    sound_rate = re.search(r"(\d+) kb/s", sound)
    fixes = []
    if not fast:
        fixes.append("move movie header to front")
    if edits:
        fixes.append("remove edit lists")
    # AAC encoders report a measured average which can vary around the requested 128 kb/s.
    if not (sound.startswith("aac ") and re.search(r"48000 Hz, (mono|stereo),", sound)
            and sound_rate and int(sound_rate[1]) <= 135):
        fixes.append("convert sound to 128 kbps AAC")
    if fixes:
        advice = "Use --prepare NEW.mp4 before posting to " + " and ".join(fixes) + "."
        if strict:
            raise Problem(advice)
        summary += "\n" + advice
    return summary, seconds


def inspect(path: Path, platform: str, *, strict=False) -> str:
    """Summarize a local export. Enforce the additional Meta constraints before a live post."""
    try:
        return _inspect(path, platform, strict)[0]
    except (OSError, ValueError):
        raise Problem(_INVALID) from None


def prepare(path: Path, dest: Path, platform: str) -> str:
    """Stage a separate Meta-ready copy, validate it, then expose it without replacing anything."""
    if platform not in _META:
        raise Problem("--prepare applies only to instagram or threads.")
    if dest.suffix.lower() != ".mp4" or dest.is_symlink() or dest.exists():
        raise Problem("Choose an unused .mp4 output name. Existing files are never replaced.")
    try:
        _, seconds = _inspect(path, platform, False)
        with tempfile.TemporaryDirectory(prefix=".lereels-publish-", dir=dest.parent) as tmp:
            output = Path(tmp) / "copy.mp4"
            _ffmpeg(path, "-map", "0:v:0", "-map", "0:a:0", "-map_metadata", "-1", "-map_metadata:s", "-1",
                    "-map_chapters", "-1", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-ar", "48000",
                    "-ac", "2", "-use_editlist", "0", "-movflags", "+faststart+negative_cts_offsets",
                    "-f", "mp4", str(output.absolute()), timeout=600)
            summary, after = _inspect(output, platform, True)
            if abs(after - seconds) > 0.15:
                raise Problem("Prepared duration changed unexpectedly. Review the original MP4.")
            output.chmod(0o600)
            os.link(output, dest)  # Atomic no-clobber, even if a second process won the same name.
            return summary
    except (OSError, ValueError):
        raise Problem("Cannot save the copy. Use an unused .mp4 name in a writable local folder supporting hard links.") from None
