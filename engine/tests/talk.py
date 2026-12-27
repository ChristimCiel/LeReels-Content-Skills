# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""A made-up recording with everything that goes wrong in real ones: a false start, a filler, long pauses."""

import numpy as np

from lereels_kit import script
from lereels_kit.cut import Voice
from lereels_kit.listen import HOP
from lereels_kit.text import units

# What is said, and the pause after it in seconds.
TALK = [
    ("手沖咖啡喝起來苦，", 0.25),
    ("通常不是豆子的問題。", 1.6),
    ("呃，", 0.4),
    ("我是阿禾，", 0.2),
    ("今天教你三個步驟。", 1.2),
    ("第一步先把水，", 1.0),
    ("第一步，先把水溫調到92度。", 0.8),
    ("第二步，用15克咖啡粉。", 0.9),
    ("第三步，悶蒸30秒再注水。", 1.8),
    ("水太燙，就會又苦又澀。", 0.7),
    ("水溫剛好，才會有甜味。", 1.1),
    ("2019年我開始學手沖，", 0.4),
    ("2023年開了自己的店。", 0.9),
    ("所以先顧水溫，再挑豆子。", 0.8),
]
EACH = 0.19  # seconds per character

SCRIPT = """\
{first} | | 手沖咖啡喝起來苦
{blame} | | 通常*不是豆子*的問題
{me} | | 我是阿禾 今天教你三個步驟
{one} | | 第一步 先把水溫調到 92 度
{two} | | 第二步 用 15 克咖啡粉
{three} | | 第三步 悶蒸 30 秒再注水
{hot} | | 水太燙 就會*又苦又澀*
{fine} | | 水溫剛好 才會有甜味
{start} | | 2019 年我開始學手沖
{shop} | | 2023 年開了自己的店
{end} | | 所以先顧水溫 再挑豆子
"""


def take() -> tuple[dict, np.ndarray]:
    """The words with their times, and the loudness curve that goes with them."""
    words, loud, at = [], [], 0.6
    for text, pause in TALK:
        found, spot = units(text), 0
        for unit in found:
            spot = text.index(unit, spot) + len(unit)
            mark = text[spot] if spot < len(text) and text[spot] in "，。？！" else ""
            words.append({"s": unit, "t": unit, "a": round(at, 3), "p": mark})
            long = EACH * max(1.0, len(unit) * 0.7)
            loud.append((at, at + long))
            at += long
        at += pause
    level = np.full(int((at + 0.5) / HOP), -68.0)
    level += np.random.default_rng(5).random(len(level)) * 3
    for a, b in loud:
        span = np.s_[int(a / HOP) : int(b / HOP)]
        level[span] = -20 - 9 * np.cos(np.linspace(0, 2 * np.pi, len(level[span])))  # each syllable swells and fades
    voice = Voice(level, words)
    for i, word in enumerate(words):
        word["b"] = round(voice.end(i), 3)
    lines, _ = script.draft(words, [], [])
    made = {
        "kit": "sample",
        "recording": "sample",
        "seconds": len(level) * HOP,
        "size": [540, 960],
        "language": "zh",
        "terms": [],
        "words": words,
        "notes": [],
        "lines": lines,
        "faces": [[0.32, 0.24, 0.36, 0.24]] * int(len(level) * HOP + 2),
    }
    return made, level


def names(made: dict) -> dict[str, str]:
    """The numbers of the lines that say certain things, whatever the draft called them."""
    text = {x["id"]: "".join(w["t"] for w in made["words"][x["from"] : x["to"]]) for x in made["lines"]}

    def cover(start: str, end: str) -> str:
        whole, order = "".join(text.values()), list(text)
        a = whole.index(start)
        b = whole.index(end, a) + len(end)
        at, ids = 0, []
        for i in order:
            if at < b and at + len(text[i]) > a:
                ids.append(i)
            at += len(text[i])
        return "+".join(ids)

    return {
        "first": cover("手沖咖啡喝", "來苦"),
        "blame": cover("通常不是", "的問題"),
        "me": cover("我是阿禾", "三個步驟"),
        "one": cover("第一步先把水溫", "92度"),
        "two": cover("第二步", "咖啡粉"),
        "three": cover("第三步", "再注水"),
        "hot": cover("水太燙", "又澀"),
        "fine": cover("水溫剛好", "甜味"),
        "start": cover("2019", "手沖"),
        "shop": cover("2023", "的店"),
        "end": cover("所以", "豆子"),
    }
