# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Everything that touches FFmpeg: find it, read a recording, make a working copy, write the finished video."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import Problem

FPS = 30
RATE = 48_000
SAMPLES_PER_FRAME = RATE // FPS


def home() -> Path:
    """Where the environment, the models and a person's own styles live."""
    return Path(os.environ.get("LEREELS_HOME") or Path.home() / ".lereels")


class FFmpegProblem(Problem):
    """Setup also installs speech models, so never suggest an implicit language."""

    def guidance(self, language: str | None = None) -> str:
        choices = (language,) if language in ("en", "zh") else ("en", "zh")
        commands = " or ".join(f"`engine/lereels setup --lang {code} --ffmpeg`" for code in choices)
        return f"{super().__str__()} For a private copy (25 to 70 MB), run {commands}."

    def __str__(self) -> str:
        return self.guidance()


@lru_cache(maxsize=1)
def ffmpeg() -> str:
    """The FFmpeg to use: an explicit one, the private copy if the person asked for it, or the one on this computer."""
    if os.environ.get("LEREELS_FFMPEG"):
        return os.environ["LEREELS_FFMPEG"]
    if (home() / "own-ffmpeg").exists():
        try:
            import imageio_ffmpeg

            return imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError:
            pass
    found = shutil.which("ffmpeg")
    if not found:
        raise FFmpegProblem("FFmpeg is not installed. Install it with `brew install ffmpeg` on macOS or `sudo apt install ffmpeg` on Ubuntu.")
    return found


def run(*args: object, feed: bytes | None = None) -> subprocess.CompletedProcess:
    """Run FFmpeg quietly and turn a failure into a readable Problem."""
    done = subprocess.run([ffmpeg(), "-hide_banner", "-nostdin", *map(str, args)], input=feed, capture_output=True)
    if done.returncode:
        tail = done.stderr.decode("utf-8", "replace").strip().splitlines()[-3:]
        raise Problem("FFmpeg could not finish: " + " / ".join(tail))
    return done


@dataclass
class Info:
    seconds: float
    width: int
    height: int
    has_sound: bool
    transfer: str  # "sdr", "hlg" or "pq"


def probe(path: str | Path) -> Info:
    """Length, upright size, sound and dynamic range of a recording."""
    path = Path(path)
    if not path.is_file():
        raise Problem(f"There is no file at {path}")
    text = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path)], capture_output=True).stderr.decode("utf-8", "replace")
    video = re.search(r"Stream #.*Video: .*", text)
    clock = re.search(r"Duration: (\d+):(\d+):([\d.]+)", text)
    seconds = int(clock[1]) * 3600 + int(clock[2]) * 60 + float(clock[3]) if clock else 0.0
    if not video or "attached pic" in video.group(0) or re.search(r"Video: (png|mjpeg|bmp|webp)", video.group(0)) and seconds < 0.1:
        if "Audio:" not in text:
            raise Problem(f"{path.name} has neither video nor sound in it")
        return Info(seconds, 0, 0, True, "sdr")
    line = video.group(0)
    transfer = "hlg" if "arib-std-b67" in line else "pq" if "smpte2084" in line else "sdr"
    # Phones store portrait video sideways with a rotation flag. Decoding one frame gives the size people actually see.
    head = run("-i", path, "-map", "0:v:0", "-frames:v", 1, "-f", "image2pipe", "-c:v", "ppm", "-").stdout[:32]
    size = re.match(rb"P6\s+(\d+)\s+(\d+)", head)
    if not size:
        raise Problem(f"{path.name} could not be decoded")
    return Info(seconds, int(size[1]), int(size[2]), "Audio:" in text, transfer)


def read_sound(path: str | Path, rate: int = RATE) -> np.ndarray:
    """The recording's sound as one channel of float32. A microphone on one side only is used as it is."""
    raw = run("-i", path, "-map", "0:a:0", "-ac", 2, "-ar", rate, "-f", "f32le", "-").stdout
    pair = np.frombuffer(raw, np.float32).reshape(-1, 2)
    if not len(pair):
        raise Problem("The recording has no sound, so there is nothing to transcribe")
    left, right = np.sqrt(np.mean(np.square(pair, dtype=np.float64), axis=0)) + 1e-9
    if left > 10 * right:
        return pair[:, 0].copy()
    if right > 10 * left:
        return pair[:, 1].copy()
    return pair.mean(axis=1)


def _tone_map(transfer: str, folder: Path) -> Path:
    """A colour table that turns phone HDR (HLG or PQ, BT.2020) into ordinary BT.709 video."""
    n = 33
    grid = np.linspace(0.0, 1.0, n)
    b, g, r = np.meshgrid(grid, grid, grid, indexing="ij")
    signal = np.stack([r, g, b], axis=-1).reshape(-1, 3)
    if transfer == "hlg":
        a, c1, c2 = 0.17883277, 0.28466892, 0.55991073
        scene = np.where(signal <= 0.5, signal**2 / 3, (np.exp((signal - c2) / a) + c1) / 12)
        luma = scene @ [0.2627, 0.6780, 0.0593]
        nits = 1000 * scene * np.maximum(luma, 1e-6)[:, None] ** 0.2
    else:
        m1, m2, c1, c2, c3 = 0.1593017578125, 78.84375, 0.8359375, 18.8515625, 18.6875
        root = signal ** (1 / m2)
        nits = 10000 * (np.maximum(root - c1, 0) / (c2 - c3 * root)) ** (1 / m1)
    light = nits / 203  # 203 nits is what HDR video calls paper white
    luma = np.maximum(light @ [0.2627, 0.6780, 0.0593], 1e-6)
    knee = 0.55
    mapped = np.where(luma < knee, luma, knee + (1 - knee) * (1 - np.exp(-(luma - knee) / (1 - knee))))
    light = light * (mapped / luma)[:, None]
    light = light @ np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]]).T
    out = np.clip(light, 0, 1) ** (1 / 2.2)
    table = folder / "tone.cube"
    table.write_text(f"LUT_3D_SIZE {n}\n" + "\n".join("{:.6f} {:.6f} {:.6f}".format(*tuple(v)) for v in out) + "\n")
    return table


def working_size(info: Info) -> tuple[int, int]:
    """Large enough for a 1080x1920 video with some room to zoom, small enough to stay quick."""
    limit = 2304 if info.height >= info.width else 1440
    scale = min(1.0, limit / info.height)
    return int(round(info.width * scale / 2)) * 2, int(round(info.height * scale / 2)) * 2


def working_copy(path: str | Path, out: str | Path, info: Info) -> None:
    """A steady 30 fps, upright, ordinary-colour copy that every later step reads."""
    width, height = working_size(info)
    with tempfile.TemporaryDirectory() as tmp:
        steps = [f"fps={FPS}"]
        if info.transfer != "sdr":
            table = _tone_map(info.transfer, Path(tmp))
            steps += [
                f"scale={width}:{height}:in_color_matrix=bt2020:in_range=tv:out_range=pc:flags=bicubic,format=gbrp10le",
                f"lut3d=file='{table.as_posix()}':interp=tetrahedral",
                "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
            ]
        else:
            steps += [f"scale={width}:{height}:flags=bicubic:out_color_matrix=bt709:out_range=tv", "format=yuv420p"]
        run(
            "-y",
            "-i",
            path,
            "-map",
            "0:v:0",
            "-an",
            "-vf",
            ",".join(steps),
            "-c:v",
            "libx264",
            "-preset",
            "superfast",
            "-crf",
            16,
            "-g",
            15,
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            out,
        )


def write_wav(path: str | Path, sound: np.ndarray, rate: int = RATE) -> None:
    """One or two channels of float32 as a WAV file that keeps every loudness."""
    channels = 1 if sound.ndim == 1 else sound.shape[1]
    run("-y", "-f", "f32le", "-ar", rate, "-ac", channels, "-i", "-", "-c:a", "pcm_f32le", path, feed=sound.astype(np.float32).tobytes())


def filtered(sound: np.ndarray, steps: str, rate: int = RATE) -> np.ndarray:
    """One channel of sound after some FFmpeg filters, at its old length."""
    raw = run("-f", "f32le", "-ar", rate, "-ac", 1, "-i", "-", "-af", steps, "-f", "f32le", "-ac", 1, "-ar", rate, "-", feed=sound.astype(np.float32).tobytes()).stdout
    out = np.frombuffer(raw, np.float32)
    return np.pad(out, (0, max(0, len(sound) - len(out))))[: len(sound)].copy()


def finish(gain_db: float) -> str:
    """The last step for the voice: louder or softer, with a ceiling that keeps it from distorting."""
    return f"volume={gain_db:.2f}dB,alimiter=limit=0.72:attack=2:release=60:level=disabled"


def measure_loudness(path: str | Path, through: str = "anull") -> tuple[float, float]:
    """Integrated loudness (LUFS) and true peak (dBTP) of a file's sound, after a filter if one is given."""
    text = run("-i", path, "-map", "0:a:0", "-af", f"{through},ebur128=peak=true:framelog=quiet", "-f", "null", "-").stderr.decode(
        "utf-8", "replace"
    )
    summary = text[text.rfind("Summary:") :]
    loud = re.search(r"I:\s+(-?[\d.]+|-inf) LUFS", summary)
    peak = re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summary)
    return (float(loud[1]) if loud else float("-inf")), (float(peak[1]) if peak else float("-inf"))


class Writer:
    """Takes finished frames (RGB) and writes a silent video."""

    def __init__(self, out: str | Path, size: tuple[int, int], quick: bool = False, threads: int = 0):
        width, height = size
        args = [ffmpeg(), "-hide_banner", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", str(FPS), "-i", "-"]
        args += ["-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "ultrafast" if quick else "veryfast", "-crf", "24" if quick else "18", "-maxrate", "10M", "-bufsize", "20M", "-g", "60"]
        args += ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-threads", str(threads), str(out)]
        self._log = tempfile.TemporaryFile()
        self._pipe = subprocess.Popen(args, stdin=subprocess.PIPE, stderr=self._log)

    def add(self, frame: np.ndarray) -> None:
        try:
            self._pipe.stdin.write(frame.data if frame.flags["C_CONTIGUOUS"] else frame.tobytes())
        except BrokenPipeError:
            self.close()

    def close(self) -> None:
        try:
            self._pipe.stdin.close()
        except BrokenPipeError:
            pass
        if self._pipe.wait():
            self._log.seek(0)
            raise Problem("FFmpeg could not write the video: " + self._log.read().decode("utf-8", "replace").strip()[-300:])

    def __enter__(self) -> Writer:
        return self

    def __exit__(self, kind, *_rest) -> None:
        if kind:
            self._pipe.kill()
            self._pipe.wait()
        else:
            self.close()


def join(parts: list[Path], sound: Path, gain_db: float, out: Path, note: str) -> None:
    """Silent parts and the finished sound as one video."""
    names = out.with_suffix(".parts.txt")
    names.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in parts), "utf-8")
    try:
        run("-y", "-f", "concat", "-safe", 0, "-i", names, "-i", sound, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", f"{finish(gain_db)},aresample={RATE}", "-c:a", "aac", "-b:a", "192k", "-ac", 2,
            "-metadata", f"comment={note}", "-movflags", "+faststart", out)  # fmt: skip
    finally:
        names.unlink(missing_ok=True)
