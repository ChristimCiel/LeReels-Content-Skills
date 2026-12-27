# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Compare the sounds of candidate spellings. Only context can choose between them."""

from __future__ import annotations

import re

from .text import CJK, _converter, is_han


# Each group is symmetric. No word is the preferred spelling. Avoid approximations,
# alternate readings, and pairs that turn a word into a number or a negation.
_GROUPS = (
    "aisle isle", "aloud allowed", "bare bear", "beach beech", "beat beet", "billed build",
    "bite byte", "blew blue", "board bored", "border boarder", "brake break", "brakes breaks",
    "bread bred", "buy by bye", "cache cash", "cell sell", "ceiling sealing", "chord cord",
    "cite sight site", "coarse course", "complement compliment", "cue queue", "dear deer",
    "die dye", "fair fare", "find fined", "flour flower", "heal heel", "hear here",
    "hole whole", "its it's", "knew new", "knight night", "loan lone", "made maid",
    "mail male", "meat meet", "miner minor", "missed mist", "muscle mussel",
    "pair pare pear", "passed past", "pause paws", "peace piece", "peak peek pique",
    "plain plane", "pole poll", "pore pour", "principal principle", "profit prophet",
    "rain reign rein", "raise rays", "right rite write", "road rode rowed", "role roll",
    "sail sale", "sails sales", "scene seen", "sea see", "seam seem", "serial cereal", "sole soul",
    "son sun", "stationary stationery", "steal steel", "tail tale", "their there they're",
    "threw through", "waist waste", "wait weight", "weak week", "wear where",
    "weather whether", "whose who's", "your you're",
)
_ALTERNATIVES = {word: tuple(other for other in group.split() if other != word)
                 for group in _GROUPS for word in group.split()}
_ENGLISH_WORD = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)?")
_HAN = re.compile(f"[{CJK}]+")


def english_alternatives(word: str) -> tuple[str, ...]:
    """Return possible spellings for one token, with its case and apostrophe style."""
    if not isinstance(word, str) or not _ENGLISH_WORD.fullmatch(word):
        return ()
    key = word.lower().replace("’", "'")
    if word.isupper():
        form = str.upper
    elif word[0].isupper() and word[1:].islower():
        form = str.capitalize
    elif word.islower():
        form = str.lower
    else:
        return ()
    apostrophe = "’" if "’" in word else "'"
    return tuple(form(other).replace("'", apostrophe) for other in _ALTERNATIVES.get(key, ()))


def _syllables(phrase: str) -> list[str]:
    from pypinyin import Style, lazy_pinyin

    # Phrase readings in pypinyin use Simplified spelling. Keep context for
    # characters such as 行 in 銀行, without accepting every possible reading.
    plain = _converter("t2s").convert(phrase)
    return lazy_pinyin(plain, style=Style.NORMAL, errors="ignore")


def is_homophone(before: str, after: str, language: str) -> bool:
    """Check a changed span only. Names, claims and amounts need separate checks."""
    if not isinstance(before, str) or not isinstance(after, str) or before == after:
        return False
    if language == "en":
        return after.replace("’", "'") in english_alternatives(before)
    if language != "zh" or len(before) != len(after):
        return False
    # Preserve all surrounding non-Han text verbatim, including quantities.
    if any(a != b and not (is_han(a) and is_han(b)) for a, b in zip(before, after)):
        return False
    for run in _HAN.finditer(before):
        source, target = run[0], after[run.start():run.end()]
        if source != target:
            sounds = _syllables(source)
            if len(sounds) != len(source) or sounds != _syllables(target):
                return False
    return True
