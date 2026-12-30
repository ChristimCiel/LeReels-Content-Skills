# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Turn the recording's sound into timed words, heard twice by two different models.

The first model gives the words and their times. The second one only gives an opinion: wherever it heard
something else, the line gets a note, so a wrong year or name is questioned before it reaches the screen.
Every language has a pair of models of its own.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
from difflib import SequenceMatcher
from numbers import Real
from pathlib import Path

import numpy as np

from . import Problem
from .languages import CHINESE, ENGLISH
from .media import home
from .text import _ENGLISH_NUMBER, caption_stop, is_han, joined, likeness, negations, numbers, ordinary, to_traditional, units

HOP = 0.01  # seconds between two loudness readings
_RELEASE = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/"
_FILES = ("model.int8.onnx", "tokens.txt")
MODELS = {
    "sensevoice": {
        "file": "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17",
        "sha256": "7d1efa2138a65b0b488df37f8b89e3d91a60676e416f515b952358d83dfd347e",
        "megabytes": 163,
        "sizes": (239_233_841, 315_894),
    },
    "parakeet": {
        "file": "sherpa-onnx-nemo-parakeet_tdt_ctc_110m-en-36000-int8",
        "sha256": "17f945007b52ccd8b7200ffc7c5652e9e8e961dfdf479cefcabd06cf5703630b",
        "megabytes": 104,
        "sizes": (131_652_171, 9_953),
    },
    "paraformer": {
        "file": "sherpa-onnx-paraformer-zh-small-2024-03-09",
        "sha256": "da92b3db5218c5be53aad53e57d1b6e63e7fc98a0e054fbdd6dbe18e9c6b1450",
        "megabytes": 78,
        "sizes": (81_828_675, 75_352),
    },
}
# For every language: the model that writes the words down, and the one that checks them.
PAIRS = {"en": ("parakeet", "sensevoice"), "zh": ("sensevoice", "paraformer")}
SPOKEN = {"en": "English", "zh": "Mandarin"}


def model_folder(name: str) -> Path:
    return home() / "models" / MODELS[name]["file"]


def _complete(folder: Path, name: str) -> bool:
    """Also catch truncated files left by older versions of setup."""
    for file, size in zip(_FILES, MODELS[name]["sizes"], strict=True):
        path = folder / file
        if not path.is_file() or path.stat().st_size != size:
            return False
    return True


def check_language(language: str) -> None:
    if language not in PAIRS:
        raise Problem(
            "UNSUPPORTED LANGUAGE. Choose English (`--lang en`) or Mandarin (`--lang zh`) only if it matches the recording. "
            "For other languages, ask for a transcript for manual review."
        )


def missing_models(language: str) -> list[str]:
    check_language(language)
    return [n for n in PAIRS[language] if not _complete(model_folder(n), n)]


def megabytes(names: list[str]) -> int:
    return sum(MODELS[n]["megabytes"] for n in names)


def need_models(language: str) -> None:
    missing = missing_models(language)
    if missing:
        raise Problem(f"The speech models for {SPOKEN[language]} are not on this computer yet ({megabytes(missing)} MB). Run `lereels setup --lang {language}` first.")


def _stage_model(name: str, packed: Path, staged: Path) -> None:
    with packed.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    if digest != MODELS[name]["sha256"]:
        raise Problem(f"{packed.name} arrived damaged or was changed. Please run setup again.")
    staged.mkdir()
    try:
        with tarfile.open(packed, "r:bz2") as bundle:
            for member in bundle:
                base = os.path.basename(member.name)
                if member.isfile() and base in _FILES and "test_wavs" not in member.name:
                    with bundle.extractfile(member) as source, (staged / base).open("wb") as target:
                        shutil.copyfileobj(source, target, 1 << 20)
    except (tarfile.TarError, EOFError):
        raise Problem(f"{packed.name} could not be unpacked. Please run setup again.") from None
    if not _complete(staged, name):
        raise Problem(f"{packed.name} is incomplete. Please run setup again.")


def require_curl() -> str:
    curl = shutil.which("curl")
    if not curl:
        raise Problem(
            "Downloading speech models requires `curl`. Install it with `brew install curl` on macOS "
            "or `sudo apt install curl` on Ubuntu or Debian, then retry setup."
        )
    return curl


def download_models(language: str, say=print) -> None:
    """Check both extracted files before publishing either. A failed setup is safe to retry."""
    missing = missing_models(language)
    if not missing:
        return
    curl = require_curl()
    for name in missing:
        model, folder = MODELS[name], model_folder(name)
        if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
            raise Problem(f"Cannot safely install {name} here. Choose a separate LEREELS_HOME and run setup again.")
        folder.parent.mkdir(parents=True, exist_ok=True)
        say(f"Downloading {model['file']} ({model['megabytes']} MB)")
        with tempfile.TemporaryDirectory(prefix=".download-", dir=folder.parent) as tmp:
            packed, staged = Path(tmp) / (model["file"] + ".tar.bz2"), Path(tmp) / "ready"
            done = subprocess.run(
                [curl, "--fail", "--location", "--silent", "--show-error", "--retry", "3", "--output", str(packed), _RELEASE + packed.name],
                capture_output=True,
                text=True,
            )
            if done.returncode:
                raise Problem(
                    f"The speech model could not be downloaded from github.com: {done.stderr.strip()[-200:]}. "
                    "Check whether this environment can download the speech models from github.com and retry setup."
                )
            _stage_model(name, packed, staged)
            if folder.exists():
                # Repair an old partial installation without removing unrelated files.
                for file in _FILES:
                    (staged / file).replace(folder / file)
            else:
                staged.rename(folder)


# ---------------------------------------------------------------- loudness over time


def loudness(sound: np.ndarray, rate: int) -> np.ndarray:
    """Loudness in dB every 10 ms, over 20 ms windows."""
    hop, block = int(rate * HOP), 6000
    power = np.zeros(len(sound) // hop + 2)
    for a in range(0, len(power), block):  # one minute at a time, because interviews can be long
        part = np.square(np.asarray(sound[a * hop : (a + block) * hop], np.float64))
        if len(part):
            sums = np.add.reduceat(part, np.arange(0, len(part), hop))
            power[a : a + len(sums)] = sums
    starts = np.arange(0, max(1, len(sound) - hop), hop)
    ends = np.minimum(starts + 2 * hop, len(sound))
    return 10 * np.log10((power[: len(starts)] + power[1 : len(starts) + 1]) / np.maximum(ends - starts, 1) + 1e-10)


def quiet_level(level: np.ndarray) -> float:
    """The loudness below which this recording counts as silent. It adapts to the room."""
    floor, voice = np.percentile(level, [6, 92])
    return float(max(floor + 6, floor + 0.38 * (voice - floor)))


def quiet_runs(level: np.ndarray, limit: float, shortest: float = 0.08) -> list[tuple[float, float]]:
    """Every stretch of silence as (start, end) in seconds."""
    quiet = np.concatenate([[False], level < limit, [False]])
    edges = np.flatnonzero(quiet[1:] != quiet[:-1])
    return [(a * HOP, b * HOP) for a, b in zip(edges[::2], edges[1::2]) if (b - a) * HOP >= shortest]


def _chunks(level: np.ndarray, limit: float) -> list[tuple[float, float]]:
    """Pieces of 6 to 18 seconds, always parted in the middle of a silence, without the empty stretches."""
    end = len(level) * HOP
    runs = quiet_runs(level, limit)
    pieces, start = [], 0.0
    while end - start > 18:
        fits = [r for r in runs if start + 6 < (r[0] + r[1]) / 2 < start + 18]
        if fits:
            a, b = max(fits, key=lambda r: min(r[1] - r[0], 1.0) + 0.02 * r[0])
            cut = (a + b) / 2
        else:
            lo, hi = int((start + 12) / HOP), int((start + 18) / HOP)
            cut = (lo + int(np.argmin(level[lo:hi]))) * HOP
        pieces.append((start, cut))
        start = cut
    pieces.append((start, end))
    return [(a, b) for a, b in pieces if np.sum(level[int(a / HOP) : int(b / HOP)] > limit) * HOP > 0.25]


# ---------------------------------------------------------------- recognition


def _recognizer(name: str, language: str, threads: int):
    try:
        import sherpa_onnx
    except ImportError as error:
        raise Problem(f"The speech library is not installed: {error}") from None
    folder = model_folder(name)
    model, tokens = str(folder / "model.int8.onnx"), str(folder / "tokens.txt")
    if name == "sensevoice":
        return sherpa_onnx.OfflineRecognizer.from_sense_voice(model=model, tokens=tokens, num_threads=threads, use_itn=True, language=language)
    if name == "parakeet":
        return sherpa_onnx.OfflineRecognizer.from_nemo_ctc(model=model, tokens=tokens, num_threads=threads)
    return sherpa_onnx.OfflineRecognizer.from_paraformer(paraformer=model, tokens=tokens, num_threads=threads)


def _decode(recognizer, sound: np.ndarray, rate: int):
    stream = recognizer.create_stream()
    stream.accept_waveform(rate, sound)
    recognizer.decode_stream(stream)
    return stream.result


def _to_units(tokens: list[str], times: list[float], offset: float) -> list[dict]:
    """Recover word times across model pieces, including punctuation attached to a word."""
    # Look on both sides of a mark even if the recognizer split a decimal or contraction.
    pieces, starts = [], []
    for token, at in zip(tokens, times):
        piece = token.replace("▁", " ") or " "
        pieces.append(piece)
        lead = len(piece) - len(piece.lstrip())
        starts.extend(at + (0.12 * (j - lead) if is_han(c) else 0) for j, c in enumerate(piece))
    text = "".join(pieces)
    out: list[dict] = []
    fresh = True
    for i, c in enumerate(text):
        if c.isspace():
            fresh = True
        elif caption_stop(text, i):
            if out and (not out[-1]["p"] or c in "?!？！"):
                out[-1]["p"] += c
            fresh = True
        elif not fresh and not is_han(c) and not is_han(out[-1]["s"][-1]):
            out[-1]["s"] += c
        else:
            out.append({"s": c, "a": round(offset + starts[i], 3), "p": ""})
            fresh = False
    return out


def _tokens(parts: list[str]) -> list[tuple[str, int, int]]:
    """Units with their numbers joined and written as digits, so that 兩百二十五 and 225 are the same thing."""
    out, i = [], 0
    while i < len(parts):
        j = i
        while j < len(parts) and (parts[j].isdigit() or parts[j] in "零〇一二两兩三四五六七八九十百千万萬亿億"):
            j += 1
        value = numbers("".join(parts[i:j])) if j > i else []
        if len(value) == 1:
            # Keep a spoken sign attached to the figure, including its span.
            if out and out[-1][0] in ("負", "负", "正"):
                sign, start, _ = out.pop()
                out.append((("+" if sign == "正" else "-") + value[0], start, j))
            else:
                out.append((value[0], i, j))
        else:
            j = i + 1
            out.append((parts[i].lower().replace("−", "-"), i, j))
        i = j
    return out


def _second_opinion(heard: list[dict], other: str) -> list[dict]:
    """Where the second model heard something else: the units it is about and what it heard instead."""
    # Use the same tokenizer on both sides. units() strips signs and currency.
    mine, theirs = _tokens([u["s"] for u in heard]), _tokens([u["s"] for u in _to_units([other], [0.0], 0.0)])
    notes = []
    for kind, i0, i1, j0, j1 in SequenceMatcher(None, [t[0] for t in mine], [t[0] for t in theirs], autojunk=False).get_opcodes():
        if kind == "equal" or not mine:
            continue
        first = mine[min(i0, len(mine) - 1)][1]
        last = mine[i1 - 1][2] if i1 > i0 else first + 1
        said, alt = "".join(t[0] for t in mine[i0:i1]), "".join(t[0] for t in theirs[j0:j1])
        number = [t[0] for t in mine[i0:i1] if re.search(r"\d", t[0])] != [t[0] for t in theirs[j0:j1] if re.search(r"\d", t[0])]
        alike = len(said) == len(alt) and said and all(likeness(x, y) >= 0.95 for x, y in zip(said, alt))
        # A different spelling of the same sound used to disappear here.
        # Attach it to the timed word, without creating a blocking question
        # or letting the second listener replace the primary transcript.
        if alike and not number and negations(said) == negations(alt) and all(is_han(c) for c in said + alt):
            reading = to_traditional(alt)
            if reading != to_traditional(said):
                heard[first]["sound_alike"] = {"text": reading, "length": last - first}
        tiny = len(said) <= 1 and len(alt) <= 1 and (not said or not alt or likeness(said, alt) < 0.5)
        if not number and negations(said) == negations(alt) and (alike or re.fullmatch("[a-z]", alt) or tiny):
            continue
        notes.append({"from": first, "to": last, "alt": to_traditional(alt), "number": number, "added": i1 == i0})
    return notes


_SMALL_WORDS = frozenset("a an the and or so um uh er mm hmm m u ah eh oh well of to in is are it that this i you we they".split())
_SPOKEN = re.compile(rf"[+−-]?[$€£]?(?:\d[\d,]*(?:\.\d+)?(?:[ ](?:hundred|thousand|million|billion)\b)?|{_ENGLISH_NUMBER.pattern})(?:%|[ ]percent\b|[ ]dollars?\b)?|[A-Za-zÀ-ɏ0-9]+(?:['’&\-./][A-Za-zÀ-ɏ0-9]+)*", re.I)


def _english_tokens(parts: list[str]) -> list[tuple[str, int, int, str]]:
    """Words and stated figures: what to compare, the units it covers, and how it is written."""
    text, places = "", []
    for k, part in enumerate(parts):
        places += [k] * (len(part) + 1)
        text += part + " "
    out = []
    for m in _SPOKEN.finditer(text):
        found, written = numbers(m[0]), m[0]
        if len(found) == 1:
            prefix = re.match(r"[+−-]?[$€£]?", written)[0].replace("−", "-")
            if re.search(r"dollar", written, re.I) and not prefix.endswith("$"):
                prefix += "$"
            key = written = prefix + found[0] + ("%" if re.search(r"%|percent", written, re.I) else "")
        else:
            key = "1" if m[0].lower() == "one" else _spelling(_single(m[0].lower()))
        out.append((key, places[m.start()], places[m.end() - 1] + 1, written))
    return out


def _single(word: str) -> str:
    """A word whose ending was heard twice, as recognition sometimes does: `bitteritter` was `bitter`."""
    return re.sub(r"(?<=.)(.{3,}?)\1$", r"\1", word)


def _spelling(word: str) -> str:
    """One form for British and American spellings, with and without an apostrophe."""
    word = re.sub("['’]", "", word.lower())
    return re.sub(r"(?<=[a-z])ys(?=e|ing|ed)", "yz", re.sub(r"is(?=(?:e|es|ed|ing|ation)$)", "iz", re.sub(r"(?<=[a-z]{2})our", "or", word))).replace("ll", "l")


def _second_opinion_english(heard: list[dict], other: str) -> list[dict]:
    """The same for English, word by word. Spellings of one word, and little words that change nothing, are no news."""
    mine, theirs = _english_tokens([u["s"] for u in heard]), _english_tokens(other.split())
    notes = []

    # Apostrophe folding must not make "can't" and "cant" indistinguishable.
    def keys(tokens):
        return [(key, negations(written)) for key, _, _, written in tokens]

    for kind, i0, i1, j0, j1 in SequenceMatcher(None, keys(mine), keys(theirs), autojunk=False).get_opcodes():
        # Matching normalised tokens can hide a repeated suffix in the actual
        # caption. Flag only what would reach the screen, never rewrite a name.
        if kind == "equal" or i1 - i0 == j1 - j0 == 1:
            for (_, start, end, written), (_, _, _, alt) in zip(mine[i0:i1], theirs[j0:j1]):
                word, shorter = written.casefold(), alt.casefold()
                suffix = word[len(shorter):]
                if (len(shorter) >= 3 and shorter.isalpha() and len(suffix) >= 2
                        and word.startswith(shorter) and shorter.endswith(suffix)):
                    notes.append({"from": start, "to": end, "alt": alt, "number": False, "added": False})
        if kind == "equal" or not mine:
            continue
        said, alt = [t[0] for t in mine[i0:i1]], [t[0] for t in theirs[j0:j1]]
        number = [w for w in said if re.search(r"\d", w)] != [w for w in alt if re.search(r"\d", w)]
        cut_off = len(said) == len(alt) == 1 and said[0].startswith(alt[0])  # it lost the end of the word
        same_sign = negations(" ".join(t[3] for t in mine[i0:i1])) == negations(" ".join(t[3] for t in theirs[j0:j1]))
        if not number and same_sign and ("".join(said) == "".join(alt) or not {*said, *alt} - _SMALL_WORDS or cut_off):
            continue
        first = mine[min(i0, len(mine) - 1)][1]
        last = mine[i1 - 1][2] if i1 > i0 else first + 1
        notes.append({"from": first, "to": last, "alt": " ".join(_single(t[3]) for t in theirs[j0:j1]), "number": number, "added": i1 == i0})
    return notes


def _figures(words: list[dict]) -> list[dict]:
    """Stated numbers as figures, the way captions show them: 92 degrees, 50%, $500, 2 million. Small ones stay words
    unless something is measured with them."""
    text, places = "", []
    for k, word in enumerate(words):
        places += [k] * (len(word["s"]) + 1)
        text += word["s"] + (" " if not word["p"] else "|")  # a number never runs over a comma or a full stop
    out, done = [], 0
    for m in _ENGLISH_NUMBER.finditer(text):
        a, b = places[m.start()], places[m.end() - 1] + 1
        spoken_, after = re.split("[ -]+", m[0].lower()), words[b]["s"].lower() if b < len(words) and not words[b - 1]["p"] else ""
        big = spoken_[-1] if spoken_[-1] in ("million", "billion") else ""
        if spoken_[0] in ("hundred", "thousand", "million", "billion") or a < done:  # a hundred, thousands of
            continue
        value = numbers(" ".join(spoken_[:-1] if big else spoken_) + " ")
        if len(value) != 1:
            continue
        amount = float(value[0])
        if amount < 10 and "." not in value[0] and not big and after not in (*ENGLISH.units, "point"):
            continue
        shown = value[0]
        if amount >= 1000 and "." not in shown and (amount % 1000 == 0 or not 1500 <= amount < 2100):
            shown = f"{int(amount):,}"
        end = b
        if after in ("percent", "dollars", "dollar") and not big:
            shown, end = (shown + "%" if after == "percent" else "$" + shown), b + 1
        out += words[done:a]
        out.append({**words[a], "s": shown, "p": "" if big else words[end - 1]["p"]})
        if big:
            out.append({**words[b - 1], "s": big})
        done = end
    return out + words[done:]


_MEASURE = "年月日天週周歲岁點点分秒個个位名家次倍元塊块折樓楼集萬万億亿公坪斤人季題题步"


def _stated_numbers(words: list[dict]) -> list[tuple[int, int]]:
    """Runs of words that state a number, such as 2017 or 四 in 四年."""
    found, i = [], 0
    while i < len(words):
        j = i
        while j < len(words) and (re.search(r"\d", words[j]["s"]) or words[j]["s"] in "零〇一二两兩三四五六七八九十百千"):
            j += 1
        if j > i and (
            re.search(r"\d", words[i]["s"])
            or j < len(words)
            and words[j]["s"] in _MEASURE
            and numbers("".join(w["s"] for w in words[i : j + 1]))
        ):
            found.append((i, j))
        i = max(j, i + 1)
    return found


def _listen_again(words: list[dict], sound: np.ndarray, rate: int, recognizers: list) -> list[dict]:
    """Hear every stated number again in shorter and longer cut-outs. A reading that changes is not to be trusted."""
    notes = []
    for i, j in _stated_numbers(words):
        mine = numbers(joined([w["s"] for w in words[i:j]]))
        heard: dict[str, int] = {}
        for before, after in ((0, 1), (3, 3), (7, 5)):
            a, b = max(0, i - before), min(len(words), j + after)
            start = max(0.0, words[a]["a"] - 0.12)
            end = words[b]["a"] - 0.02 if b < len(words) else len(sound) / rate
            around = numbers(joined([w["s"] for w in words[a:b]]))
            piece = np.concatenate(
                [sound[int(start * rate) : int(min(end, start + 7) * rate)], np.zeros(int(0.2 * rate), np.float32)]
            )
            for recognizer in recognizers:
                other = numbers(_decode(recognizer, piece, rate).text)
                if len(other) == len(around):
                    for x, y in zip(around, other):
                        if x in mine and x != y:
                            heard[y] = heard.get(y, 0) + 1
        for reading in sorted(heard, key=heard.get, reverse=True)[:2]:
            notes.append({"from": i, "to": j, "alt": reading, "number": True, "added": False})
    return notes


def _threads() -> int:
    return max(1, min(4, os.cpu_count() or 1))


_OTHER = {"Japanese": re.compile("[\u3040-\u30ff]"), "Korean": re.compile("[\uac00-\ud7af]")}
_OTHER_TAGS = {"ja": "Japanese", "ko": "Korean", "yue": "Cantonese", "fr": "French"}
_NO_SPEECH = (
    "NO SPEECH. Check the first audio track for speech, especially under music. "
    "Keep the original. Try a short, voice-forward excerpt in a new project with the known language "
    "(--lang zh or --lang en), or provide the matching voice track or timed captions for review."
)
_UNCERTAIN = (
    "LANGUAGE UNCERTAIN. Ask the speaker to confirm English (`--lang en`) or Mandarin (`--lang zh`) before retrying. "
    "For other languages, ask for a transcript for manual review."
)


def _speech_chunks(sound: np.ndarray, rate: int) -> list[tuple[float, float]]:
    """Silence, faint hiss and isolated clicks should never reach a language decision."""
    level = loudness(sound, rate)
    if not np.isfinite(level).all() or np.count_nonzero(level > -60) * HOP < 0.3:
        raise Problem(_NO_SPEECH)
    chunks = _chunks(level, quiet_level(level))
    if not chunks:
        raise Problem(_NO_SPEECH)
    return chunks


def _tag(result, key: str) -> str:
    """SenseVoice tags may be wrapped in <|...|>."""
    return (getattr(result, key, "") or "").strip(" <>|").lower()


def _speech(result) -> bool:
    return _tag(result, "event") in ("", "speech") and _tag(result, "lang") != "nospeech"


def relisten(sound: np.ndarray, rate: int, language: str, windows: list[tuple[float, float]]) -> list[list[dict]]:
    """Local, independent readings for each requested span, short context first.

    Both models read both contexts. Report actual sample boundaries, including
    the context, so a word heard outside the target cannot be mistaken for it.
    """
    if not isinstance(language, str) or language not in PAIRS:
        raise Problem("Choose English (en) or Mandarin (zh) to listen again.")
    if not isinstance(rate, (int, np.integer)) or not 8_000 <= rate <= 384_000:
        raise Problem("Expected a valid audio sample rate in Hz.")
    rate = int(rate)
    if not isinstance(sound, np.ndarray) or sound.ndim != 1 or not len(sound) or sound.dtype.kind != "f":
        raise Problem("Expected a non-empty mono recording of floating-point samples.")
    if not isinstance(windows, (list, tuple)) or len(windows) > 12:
        raise Problem("Choose up to 12 passages to listen to at once.")
    if not windows:
        return []

    spans = []
    for window in windows:
        if not isinstance(window, (list, tuple)) or len(window) != 2 or not all(isinstance(t, Real) and not isinstance(t, bool) for t in window):
            raise Problem("Each passage needs two times in seconds.")
        start, end = window
        if not 0 <= start < end <= len(sound) / rate:
            raise Problem("Choose a passage inside the recording, up to 20 seconds long.")
        first, last = round(float(start) * rate), round(float(end) * rate)
        if not 0 < last - first <= 20 * rate:
            raise Problem("Choose a passage inside the recording, up to 20 seconds long.")
        bounds = [(max(0, first - round(pad * rate)), min(len(sound), last + round(pad * rate))) for pad in (0.25, 1.5)]
        left, right = bounds[-1]
        if not np.all(np.abs(sound[left:right]) <= np.finfo(np.float32).max):
            raise Problem("Audio samples in this passage must be finite.")
        spans.append(bounds)

    need_models(language)
    models = [(name, _recognizer(name, language, _threads())) for name in PAIRS[language]]
    readings = []
    for bounds in spans:
        row = []
        for left, right in bounds:
            piece = np.ascontiguousarray(sound[left:right], dtype=np.float32)
            for name, model in models:
                result = _decode(model, piece, rate)
                text = result.text.strip() if _speech(result) else ""
                if language == "zh" and text:
                    text = to_traditional(text)
                row.append({"model": name, "start": left / rate, "end": right / rate, "text": text})
        readings.append(row)
    return readings


def _language_tokens(text: str, language: str) -> list[str]:
    """Ignore numbers, names alone and punctuation as evidence for a spoken language."""
    if language == "zh":
        return [ch for ch in to_traditional(text) if is_han(ch)]
    return [word for word in units(text.lower().replace("’", "'")) if word[0].isascii() and word[0].isalpha()]


def _plausible(tokens: list[str], language: str) -> bool:
    """Look for everyday grammar as well as a few distinct words. Latin letters alone prove little."""
    if len(tokens) < 6 or len(set(tokens)) < 4:
        return False
    if language == "zh":
        return bool(set(tokens) & CHINESE.glue)
    return len(set(tokens) & ENGLISH.dull) >= 2 and sum(map(ordinary, tokens)) >= 0.7 * len(tokens)


def language_of(sound: np.ndarray, rate: int) -> str:
    """Require positive evidence from the language tag, words and an independent recognizer."""
    chunks = _speech_chunks(sound, rate)
    if "sensevoice" in missing_models("en"):
        raise Problem("Language detection needs SenseVoice. Ask before running `lereels setup --lang en` or `lereels setup --lang zh`.")
    recognizer = _recognizer("sensevoice", "auto", _threads())
    samples, tags = [], set()
    for i in sorted({0, len(chunks) // 2, len(chunks) - 1}):
        a, b = chunks[i]
        piece = sound[int(a * rate) : int(b * rate)]
        result = _decode(recognizer, piece, rate)
        if not _speech(result):
            continue
        tag, text = _tag(result, "lang"), result.text.strip()
        other = next((name for name, script in _OTHER.items() if len(script.findall(text)) >= 3), None)
        if tag not in PAIRS and tag not in ("", "unk", "unknown", "auto") and re.fullmatch("[a-z]{2,3}", tag):
            other = _OTHER_TAGS.get(tag, tag)
        if other:
            raise Problem(
                f"UNSUPPORTED LANGUAGE. This sounds like {other}. Only English and Mandarin are supported. "
                "Choose a supported recording or request a transcript for manual review."
            )
        if text:
            tags.add(tag)
            samples.append((piece, text))
    if not samples:
        raise Problem(_NO_SPEECH)
    if len(tags) != 1 or not tags.issubset(PAIRS):
        raise Problem(_UNCERTAIN)
    language = tags.pop()
    heard = " ".join(text for _, text in samples)
    tokens = _language_tokens(heard, language)
    if not _plausible(tokens, language) or len(tokens) < 0.65 * len(units(heard)):
        raise Problem(_UNCERTAIN)

    # A model limited to five languages may produce English-sounding words for other speech.
    # Require two models to hear the same words in order before selecting a language.
    need_models(language)
    name = next(name for name in PAIRS[language] if name != "sensevoice")
    check = _recognizer(name, language, _threads())
    other = " ".join(_decode(check, piece, rate).text for piece, _ in samples)
    theirs = _language_tokens(other, language)
    matched = sum(block.size for block in SequenceMatcher(None, tokens, theirs, autojunk=False).get_matching_blocks())
    if matched < max(4, 0.5 * max(len(tokens), len(theirs))):
        raise Problem(_UNCERTAIN)
    return language


def transcribe(sound: np.ndarray, rate: int, language: str = "en", twice: bool = True) -> tuple[list[dict], list[dict]]:
    """Every word with its start time and, when listening twice, the places where the two models disagree."""
    need_models(language)
    chunks = _speech_chunks(sound, rate)
    english = language == "en"
    first = _recognizer(PAIRS[language][0], language, _threads())
    second = _recognizer(PAIRS[language][1], language, _threads()) if twice else None
    words, notes = [], []
    for a, b in chunks:
        piece = sound[int(a * rate) : int(b * rate)]
        result = _decode(first, piece, rate)
        if not _speech(result):
            continue
        found = _to_units(result.tokens, result.timestamps, a)
        if english:
            found = _figures(found)
        if not found:
            continue
        if second and (english or sum(is_han(u["s"]) for u in found) >= 0.5 * len(found)):
            compare = _second_opinion_english if english else _second_opinion
            opinion = _decode(second, piece, rate)
            if not _speech(opinion) or not opinion.text.strip():
                # The checker has no transcript. Keep the primary timing and
                # mark the entire span for review instead of dropping speech.
                notes.append({"from": len(words), "to": len(words) + len(found), "alt": "", "number": False, "added": False, "uncertain": True})
            else:
                for note in compare(found, opinion.text):
                    one = found[note["from"]]
                    if english and not note["alt"] and note["to"] - note["from"] == 1 and re.fullmatch("[^AaIi0-9]", one["s"]):
                        one["s"] = "um"  # a sound that only one of them took for a letter
                        continue
                    notes.append({**note, "from": note["from"] + len(words), "to": note["to"] + len(words)})
        words += found
    if not words:
        raise Problem(_NO_SPEECH)
    if second:
        known = {(n["from"], n["alt"]) for n in notes}
        again = _listen_again(words, sound, rate, [first, second])
        notes += [n for n in again if (n["from"], n["alt"]) not in known]
    if english:
        for unit in words:
            unit["t"] = unit["s"]
        return words, notes
    plain = "".join(u["s"] for u in words)
    converted = to_traditional(plain)
    at = 0
    for unit in words:
        size = len(unit["s"])
        unit["t"] = converted[at : at + size] if len(converted) == len(plain) else to_traditional(unit["s"])
        at += size
    return words, notes
