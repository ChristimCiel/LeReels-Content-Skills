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
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np

from . import Problem
from .languages import ENGLISH
from .media import home
from .text import _ENGLISH_NUMBER, is_han, joined, likeness, mostly_english, numbers, to_traditional, units

HOP = 0.01  # seconds between two loudness readings
_RELEASE = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/"
MODELS = {
    "sensevoice": {
        "file": "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17",
        "sha256": "7d1efa2138a65b0b488df37f8b89e3d91a60676e416f515b952358d83dfd347e",
        "megabytes": 163,
    },
    "parakeet": {
        "file": "sherpa-onnx-nemo-parakeet_tdt_ctc_110m-en-36000-int8",
        "sha256": "17f945007b52ccd8b7200ffc7c5652e9e8e961dfdf479cefcabd06cf5703630b",
        "megabytes": 104,
    },
    "paraformer": {
        "file": "sherpa-onnx-paraformer-zh-small-2024-03-09",
        "sha256": "da92b3db5218c5be53aad53e57d1b6e63e7fc98a0e054fbdd6dbe18e9c6b1450",
        "megabytes": 78,
    },
}
# For every language: the model that writes the words down, and the one that checks them.
PAIRS = {"en": ("parakeet", "sensevoice"), "zh": ("sensevoice", "paraformer")}
SPOKEN = {"en": "English", "zh": "Mandarin"}


def model_folder(name: str) -> Path:
    return home() / "models" / MODELS[name]["file"]


def missing_models(language: str) -> list[str]:
    return [n for n in PAIRS[language] if not all((model_folder(n) / f).is_file() for f in ("model.int8.onnx", "tokens.txt"))]


def megabytes(names: list[str]) -> int:
    return sum(MODELS[n]["megabytes"] for n in names)


def need_models(language: str) -> None:
    missing = missing_models(language)
    if missing:
        raise Problem(f"The speech models for {SPOKEN[language]} are not on this computer yet ({megabytes(missing)} MB). Run `lereels setup --lang {language}` first.")


def download_models(language: str, say=print) -> None:
    """Fetch the two speech models of a language, check them against their known fingerprints and unpack them."""
    for name in missing_models(language):
        model, folder = MODELS[name], model_folder(name)
        folder.parent.mkdir(parents=True, exist_ok=True)
        packed = folder.parent / (model["file"] + ".tar.bz2")
        say(f"Downloading {model['file']} ({model['megabytes']} MB)")
        curl = shutil.which("curl")
        if not curl:
            raise Problem("`curl` is needed to download the speech models")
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
        digest = hashlib.sha256()
        with packed.open("rb") as file:
            for block in iter(lambda: file.read(1 << 20), b""):
                digest.update(block)
        if digest.hexdigest() != model["sha256"]:
            packed.unlink()
            raise Problem(f"{packed.name} arrived damaged or was changed. It has been deleted; please run setup again.")
        folder.mkdir(exist_ok=True)
        with tarfile.open(packed, "r:bz2") as bundle:
            for member in bundle:
                base = os.path.basename(member.name)
                if member.isfile() and base in ("model.int8.onnx", "tokens.txt") and "test_wavs" not in member.name:
                    with bundle.extractfile(member) as source, (folder / base).open("wb") as target:
                        shutil.copyfileobj(source, target, 1 << 20)
        packed.unlink()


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


_MARK = re.compile(r"[，。？！、；：,.?!;:…]")


def _to_units(tokens: list[str], times: list[float], offset: float) -> list[dict]:
    """Join the model's word pieces into characters and whole words, each with the moment it starts."""
    out: list[dict] = []
    gap = False
    for piece, at in zip(tokens, times):
        fresh, piece = gap or piece.startswith((" ", "▁")), piece.strip(" ▁")
        gap = not piece  # a piece of nothing but space: the next one starts a new word
        if gap:
            continue
        if _MARK.fullmatch(piece):
            follows_digit = out and out[-1]["s"][-1:].isdigit() and piece in ".:,"
            if follows_digit:
                out[-1]["open"] = piece  # 4.5 arrives as three pieces; wait for what comes next
            if out:
                out[-1]["p"] = piece
            continue
        joins = out and not is_han(piece[0]) and not is_han(out[-1]["s"][-1]) and not fresh
        if joins and (not out[-1]["p"] or (out[-1].get("open") and piece[0].isdigit())):
            last = out[-1]
            last["s"] += (last.pop("open", "") if last["p"] else "") + piece
            last["p"] = ""
            continue
        for k, part in enumerate(piece if all(is_han(c) for c in piece) else [piece]):
            out.append({"s": part, "a": round(offset + at + 0.12 * k, 3), "p": ""})
    for unit in out:
        unit.pop("open", None)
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
            out.append((value[0], i, j))
        else:
            j = i + 1
            out.append((parts[i].lower(), i, j))
        i = j
    return out


def _second_opinion(heard: list[dict], other: str) -> list[dict]:
    """Where the second model heard something else: the units it is about and what it heard instead."""
    mine, theirs = _tokens([u["s"] for u in heard]), _tokens(units(other))
    notes = []
    for kind, i0, i1, j0, j1 in SequenceMatcher(None, [t[0] for t in mine], [t[0] for t in theirs], autojunk=False).get_opcodes():
        if kind == "equal" or not mine:
            continue
        first = mine[min(i0, len(mine) - 1)][1]
        last = mine[i1 - 1][2] if i1 > i0 else first + 1
        said, alt = "".join(t[0] for t in mine[i0:i1]), "".join(t[0] for t in theirs[j0:j1])
        number = [c for c in said if c.isdigit()] != [c for c in alt if c.isdigit()]
        alike = len(said) == len(alt) and said and all(likeness(x, y) >= 0.95 for x, y in zip(said, alt))
        tiny = len(said) <= 1 and len(alt) <= 1 and (not said or not alt or likeness(said, alt) < 0.5)
        if not number and (alike or re.fullmatch("[a-z]", alt)) or tiny and not (said.isdigit() and alt.isdigit()):
            continue
        notes.append({"from": first, "to": last, "alt": to_traditional(alt), "number": number, "added": i1 == i0})
    return notes


_SMALL_WORDS = frozenset("a an the and or so um uh er mm hmm m u ah eh oh well of to in is are it that this i you we they".split())
_SPOKEN = re.compile(rf"[$€£]?(?:\d[\d,]*(?:\.\d+)?(?:[ ](?:hundred|thousand|million|billion)\b)?|{_ENGLISH_NUMBER.pattern})(?:%|[ ]percent\b|[ ]dollars?\b)?|[A-Za-zÀ-ɏ0-9]+(?:['’&\-./][A-Za-zÀ-ɏ0-9]+)*", re.I)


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
            kind = "%" if re.search(r"%|percent", m[0], re.I) else "$" if re.search(r"\$|dollar", m[0], re.I) else ""
            key = written = f"$ {found[0]}".replace(" ", "") if kind == "$" else found[0] + kind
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
    for kind, i0, i1, j0, j1 in SequenceMatcher(None, [t[0] for t in mine], [t[0] for t in theirs], autojunk=False).get_opcodes():
        if kind == "equal" or not mine:
            continue
        said, alt = [t[0] for t in mine[i0:i1]], [t[0] for t in theirs[j0:j1]]
        number = [w for w in said if w[-1:].isdigit() or w[:1] in "$0123456789"] != [w for w in alt if w[-1:].isdigit() or w[:1] in "$0123456789"]
        cut_off = len(said) == len(alt) == 1 and said[0].startswith(alt[0])  # it lost the end of the word
        if not number and ("".join(said) == "".join(alt) or not {*said, *alt} - _SMALL_WORDS or cut_off):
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


def language_of(sound: np.ndarray, rate: int) -> str:
    """en or zh, judged from the first words of the recording."""
    if "sensevoice" in missing_models("en"):
        need_models("en")
    level, heard = loudness(sound, rate), ""
    recognizer = _recognizer("sensevoice", "auto", _threads())
    for a, b in _chunks(level, quiet_level(level))[:5]:
        heard += " " + _decode(recognizer, sound[int(a * rate) : int(b * rate)], rate).text
        if len(units(heard)) >= 12:
            break
    for name, script in _OTHER.items():
        if len(script.findall(heard)) > 5:
            raise Problem(f"This recording seems to be in {name}. LeReels understands English and Mandarin so far.")
    if not units(heard):
        raise Problem("No speech was found in this recording")
    return "en" if mostly_english(heard) else "zh"


def transcribe(sound: np.ndarray, rate: int, language: str = "en", twice: bool = True) -> tuple[list[dict], list[dict]]:
    """Every word with its start time and, when listening twice, the places where the two models disagree."""
    need_models(language)
    level = loudness(sound, rate)
    limit, english = quiet_level(level), language == "en"
    first = _recognizer(PAIRS[language][0], language, _threads())
    second = _recognizer(PAIRS[language][1], language, _threads()) if twice else None
    words, notes = [], []
    for a, b in _chunks(level, limit):
        piece = sound[int(a * rate) : int(b * rate)]
        result = _decode(first, piece, rate)
        found = _to_units(result.tokens, result.timestamps, a)
        if english:
            found = _figures(found)
        if not found:
            continue
        if second and (english or sum(is_han(u["s"]) for u in found) >= 0.5 * len(found)):
            compare = _second_opinion_english if english else _second_opinion
            for note in compare(found, _decode(second, piece, rate).text):
                one = found[note["from"]]
                if english and not note["alt"] and note["to"] - note["from"] == 1 and re.fullmatch("[^AaIi0-9]", one["s"]):
                    one["s"] = "um"  # a sound that only one of them took for a letter
                    continue
                notes.append({**note, "from": note["from"] + len(words), "to": note["to"] + len(words)})
        words += found
    if not words:
        raise Problem("No speech was found in this recording")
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
