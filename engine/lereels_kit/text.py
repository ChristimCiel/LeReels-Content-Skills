# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Small text tools: splitting into units, numbers in words, names, sound-alike comparison, Traditional Chinese."""

from __future__ import annotations

import gzip
import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path

CJK = r"\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U0003134f"
_UNIT = re.compile(rf"[{CJK}]|[\u3100-\u312f]|[A-Za-z0-9À-ɏ]+(?:[.'’&+\-/:,%][A-Za-z0-9À-ɏ]+)*%?")
_DIGITS = {c: i for i, c in enumerate("零一二三四五六七八九")} | {"〇": 0, "两": 2, "兩": 2}
_SMALL = {"十": 10, "百": 100, "千": 1000}
_BIG = {"万": 10**4, "萬": 10**4, "亿": 10**8, "億": 10**8}
_HAN_NUMBER = re.compile(rf"[{''.join(_DIGITS)}{''.join(_SMALL)}{''.join(_BIG)}]+")
_DECIMAL = re.compile(rf"([{''.join(_DIGITS)}{''.join(_SMALL)}]+)[點点]([{''.join(_DIGITS)}]+)(?![十分半{''.join(_DIGITS)}])")
# Everyday words that contain a number character without stating a number.
_NOT_NUMBERS = re.compile(
    "一直|一起|一定|一樣|一样|一般|一些|一下|一點點|一点点|一切|一邊|一边|一旦|一致|一向|一律|一帶|一带|一再|一面|一路|一連|一连|萬一|万一|"
    "千萬別|千万别|千萬不|千万不|(?<![一二三四五六七八九])十分|百分百|統一|统一|唯一|第一時間|第一时间|三不五時|三不五时|四處|四处|五官|亂七八糟|乱七八糟|不一|"
    "一來|一来|一會|一会|一口氣|一口气|一模一樣|一模一样|一時|一时|一如|一方面|另一|某一|這一|这一|那一|每一|任一|同一|之一|進一步|进一步"
)
NEGATIONS = "不沒没無无非未別别"


def units(text: str) -> list[str]:
    """Characters for Chinese, whole words for everything else. Punctuation and spaces are left out."""
    return _UNIT.findall(text)


def is_han(unit: str) -> bool:
    return bool(re.match(f"[{CJK}]", unit))


def joined(parts: list[str]) -> str:
    """Units as text again: spaces around everything that is not Chinese."""
    return re.sub(" +", " ", "".join(p if is_han(p) else f" {p} " for p in parts)).strip()


def _read_number(run: str) -> str:
    if not any(c in _SMALL or c in _BIG for c in run):
        return "".join(str(_DIGITS[c]) for c in run)  # said digit by digit, such as a year
    total = part = digit = 0
    last_unit = 1
    for c in run:
        if c in _DIGITS:
            digit = _DIGITS[c]
            if digit == 0:
                last_unit = 10
        elif c in _SMALL:
            part += (digit or (1 if c == "十" and not part else digit)) * _SMALL[c]
            last_unit, digit = _SMALL[c], 0
        else:
            total = (total + part + digit) * _BIG[c] if total < _BIG[c] else total + (part + digit) * _BIG[c]
            last_unit, part, digit = _BIG[c], 0, 0
    if digit:  # 三百五 means 350, 三百零五 means 305
        part += digit * (last_unit // 10 if last_unit > 10 else 1)
    return str(total + part)


_ENGLISH = {
    w: i
    for i, w in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
        "seventeen eighteen nineteen".split()
    )
} | {w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
_ENGLISH_BIG = {"hundred": 100, "thousand": 1000, "million": 10**6, "billion": 10**9}
_ENGLISH_WORD = "|".join([*_ENGLISH, *_ENGLISH_BIG])
_ENGLISH_NUMBER = re.compile(
    rf"\b(?:{_ENGLISH_WORD})(?:[ -]+(?:and[ ]+)?(?:{_ENGLISH_WORD}))*(?:[ ]+point(?:[ ]+(?:{'|'.join([*_ENGLISH][:10])}))+)?\b", re.I
)
_DIGITS_BIG = re.compile(r"(\d[\d,]*(?:\.\d+)?)[ -]+(hundred|thousand|million|billion)\b", re.I)
_DIGITS_SHORT = re.compile(r"(\d[\d,]*(?:\.\d+)?)(k|K|M|bn)(?![A-Za-z0-9])")  # 10k followers, $1M
_FACTORS = {"k": 1000, "m": 10**6, "bn": 10**9}


def _read_english(run: str) -> str:
    whole, _, part = re.sub(r"\bpoint\b", ".", run.lower()).partition(".")
    if part.strip():
        return f"{_read_english(whole)}.{''.join(str(_ENGLISH[w]) for w in part.split())}"
    words = [w for w in re.split(r"[ -]+", whole.strip()) if w and w != "and"]
    pairs: list[int] = []  # nineteen eighty-four is two pairs, two twenty-five a figure and a pair
    if not any(w in _ENGLISH_BIG for w in words):
        for word in words:
            value = _ENGLISH[word]
            if pairs and 0 < value < 10 and pairs[-1] >= 20 and pairs[-1] % 10 == 0:
                pairs[-1] += value
            else:
                pairs.append(value)
        if len(pairs) == 2 and 0 < pairs[0] and pairs[1] >= 10:
            return f"{pairs[0]}{pairs[1]:02d}"
        if len(pairs) > 1:  # said figure by figure
            return "".join(map(str, pairs))
    total = part_ = 0
    for word in words:
        if word in _ENGLISH:
            part_ += _ENGLISH[word]
        elif word == "hundred":
            part_ = max(part_, 1) * 100
        else:
            total, part_ = total + max(part_, 1) * _ENGLISH_BIG[word], 0
    return str(total + part_)


def numbers(text: str) -> list[str]:
    """Every number stated in the text, as digits, whichever way it was written: 二零二零年 and 2020 年 agree."""
    text = _DIGITS_BIG.sub(lambda m: f"{float(m[1].replace(',', '')) * _ENGLISH_BIG[m[2].lower()]:.0f}", text)
    text = _DIGITS_SHORT.sub(lambda m: f"{float(m[1].replace(',', '')) * _FACTORS[m[2].lower()]:.0f}", text)
    text = _ENGLISH_NUMBER.sub(lambda m: m[0] if m[0].lower() == "one" else f" {_read_english(m[0])} ", text)
    text = _NOT_NUMBERS.sub("＿", text).replace("百分之", " ")
    text = _DECIMAL.sub(lambda m: f" {_read_number(m[1])}.{''.join(str(_DIGITS[c]) for c in m[2])} ", text)
    text = _HAN_NUMBER.sub(lambda m: f" {_read_number(m.group(0))} ", text)
    found = []
    for raw in re.findall(r"\d[\d,]*(?:\.\d+)?", text):
        value = raw.replace(",", "").rstrip(".")
        found.append(value.lstrip("0") or "0" if len(value) < 4 else value)
    return found


_ORDINALS = "first second third fourth fifth sixth seventh eighth ninth tenth".split()


_PLACE = re.compile(
    rf"第\s*(?:\d+|[{''.join(_DIGITS)}{''.join(_SMALL)}]+)|(?:#|\bno\.\s*|\b(?:step|part|number|chapter|day|week|episode|level|version|page|lesson|rule|tip|reason|round|top|phase|stage|mistake|point|season)[ \n]+)(?:\d+|{_ENGLISH_WORD})\b|\b\d+(?:st|nd|rd|th)\b",
    re.I,
)


def places(text: str) -> set[str]:
    """The places in a row that a text names: `first`, `step 2`, `第三步`. Whoever says `first` may see a 1, but not 1 cup."""
    return {str(k) for k, word in enumerate(_ORDINALS, 1) if re.search(rf"\b{word}\b", text, re.I)} | set(numbers(" ".join(re.sub(r"(?<=\d)(?:st|nd|rd|th)$", "", m[0].replace("第", " ").replace("#", " ")) for m in _PLACE.finditer(text))))


def amounts(text: str) -> list[str]:
    """The figures in a text that say how much or how many."""
    return [*numbers(_PLACE.sub(" ", text)), *multiples(text)]


# Words that multiply. `Half` may be written as 50 %.
_MULTIPLES = {"twice": "2", "double": "2", "doubled": "2", "doubles": "2", "triple": "3", "tripled": "3", "triples": "3", "thrice": "3", "dozen": "12", "dozens": "12", "half": "0.5", "halved": "0.5"}
_MULTIPLE = re.compile(rf"\b(?:{'|'.join(_MULTIPLES)})\b(?![ -]*(?:tap|click|check|shot|way))", re.I)


def multiples(text: str) -> list[str]:
    """The figures that hide in words such as `twice` and `half`."""
    return [_MULTIPLES[m[0].lower()] for m in _MULTIPLE.finditer(text)]


# What units are called when they are written and when they are spoken.
MEASURES = {
    word: name
    for name, words in {
        "degree": "° degree degrees deg 度", "celsius": "celsius centigrade", "fahrenheit": "fahrenheit", "percent": "% ％ percent 趴", "gram": "g gram grams 克", "kilogram": "kg kilo kilos kilogram kilograms",
        "pound": "lb lbs pound pounds £ quid", "ounce": "oz ounce ounces", "liter": "l liter liters litre litres", "milliliter": "ml milliliter milliliters millilitre millilitres", "kilometer": "km kilometer kilometers kilometre kilometres",
        "meter": "m meter meters metre metres", "centimeter": "cm centimeter centimeters centimetre centimetres", "millimeter": "mm millimeter millimeters", "mile": "mi mile miles", "foot": "ft foot feet", "inch": "inch inches",
        "second": "s sec secs second seconds 秒", "minute": "min mins minute minutes", "hour": "h hr hrs hour hours", "day": "day days", "week": "wk week weeks", "month": "month months", "year": "yr yrs year years 年",
        "dollar": "$ us$ nt$ hk$ dollar dollars buck bucks usd 元 塊", "euro": "€ euro euros eur", "yen": "¥ yen", "times": "x times 倍", "thousand": "thousand 千", "million": "million", "billion": "bn billion",
    }.items()
    for word in words.split()
}  # fmt: skip


@dataclass(frozen=True)
class Called:
    """Everything a word may be called, and whether it is a figure."""

    names: frozenset[str]
    figure: bool


@lru_cache(maxsize=8192)
def called(word: str) -> Called:
    """The names under which a word is the same word: `10k` and 10000, `first` and 1, `steps` and `step`, ° and `degrees`."""
    low = word.lower().replace("’", "'")
    names_, figures = {low}, numbers(word)
    place = re.fullmatch(r"(\d+)(?:st|nd|rd|th)", low)
    names_.update(figures if len(figures) == 1 else [])
    if place:
        names_.add(place[1])
    if low in _ORDINALS:
        names_.add(str(_ORDINALS.index(low) + 1))
    names_.update(multiples(low))
    if low in MEASURES:
        names_.add(MEASURES[low])
    if low.endswith("n't"):
        names_.add("not")
    if low[:1].isalpha() and not is_han(low):
        names_.add(_stem(low))
    return Called(frozenset(names_), len(figures) == 1 and not place)


def _stem(word: str) -> str:
    """An English word without its ending, so that `step` meets `steps` and `blame` meets `blaming`."""
    word = re.sub(r"'s$", "", word)
    for end, new in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", ""), ("e", "")):
        if word.endswith(end) and len(word) - len(end) >= 3 and not word.endswith("ss"):
            word = word[: -len(end)] + new
            return word[:-1] if len(word) > 3 and word[-1] == word[-2] and word[-1] not in "aeiouls" else word
    return word


_ENGLISH_NOT = re.compile(r"\b(?:not|no|never|none|nobody|nothing|nowhere|neither|nor|without|cannot)\b|n['’]t\b", re.I)


def negations(text: str) -> int:
    """How often a text says no. `Not only` and `no matter` turn nothing around."""
    english = len(_ENGLISH_NOT.findall(re.sub(r"\bnot only\b|\bno matter\b|\bnothing but\b", " ", text, flags=re.I)))
    text = re.sub(
        "不過|不过|不只|不但|不僅|不仅|不管|不論|不论|差不多|無論|无论|無所不|无所不|是不是|會不會|会不会|能不能|好不好|要不要|有沒有|有没有|"
        "特別|特别|分別|分别|級別|级别|類別|类别|個別|个别|識別|识别|區別|区别|別人|别人|非常|未來|未来|無線|无线|並非|并非",
        "",
        text,
    )
    return english + sum(text.count(c) for c in NEGATIONS)


def names(text: str, english: bool = False) -> list[str]:
    """Names in lower case. In a Chinese text every Latin word counts as one. In an English text it is a word that stands
    in no dictionary, or one with a capital letter in the middle of a phrase."""
    if not english:
        return [u.lower() for u in units(text) if re.search("[A-Za-zÀ-ɏ]", u) and not re.fullmatch(_FIGURE_WITH_UNIT, u.lower())]
    found = []
    for phrase in re.split(r"[\n.!?:/|=+<>→]+|\bvs\b", text.replace("*", " ")):
        words = [u for u in units(phrase) if re.search("[A-Za-zÀ-ɏ]", u) and not re.fullmatch(_FIGURE_WITH_UNIT, u.lower())]
        headline = len(words) > 2 and sum(w[0].isupper() for w in words) > 0.7 * len(words)  # Every Word Has A Capital Letter
        for k, word in enumerate(words):
            if not ordinary(word) or (k and word[0].isupper() and not word.removesuffix("s").isupper() and not headline and word.split("'")[0].split("’")[0] != "I"):
                found.append(re.sub(r"['’]s$", "", word.lower()))
    return found


_FIGURE_WITH_UNIT = r"[$€£]?\d[\d.,]*(?:st|nd|rd|th|k|m|bn|x|s|g|kg|mg|l|ml|km|cm|mm|h|hr|hrs|min|mins|sec|secs|p|fps|ft|oz|lb|lbs|%)"
# Everyday words the dictionary is too old or too proud for, and brands that stand in it as ordinary words.
_NEW_WORDS = frozenset(
    """adhd ai api app apps asap atm b2b b2c bio bios bro bros btw ceo cfo chatbot chatbots clickbait cto crypto deadlift deadlifts diy dm dms doesn didn emojis faq faqs fintech fomo glute glutes gps hadn hasn hr hyaluronic
    influencer influencers isn kpi led livestream livestreams lol macchiato mindset mindsets moka mvp omg onboarding pc pdf pilates pov pr preorder preorders qa qr rehook reno repost reposts retinol roi saas
    selfies seo shouldn sis skincare sneakerhead sneakerheads spf startups tldr tv ui unboxing unfollow unfollowed url usb ux vip vlog vlogger vloggers vlogging vlogs vs wasn wellness weren whiteboarding wifi workflow workflows
    wouldn couldn ain yolo""".split()
)
_BEFORE = "anti auto co counter de dis eco extra hyper mega micro mid mini mis multi non out over post pre pro re semi sub super un under up".split()
_BRANDS = frozenset("amazon amazons google googled googles googling oscar oscars tesla teslas".split())


@lru_cache(maxsize=1)
def _dictionary() -> frozenset[str]:
    file = Path(__file__).resolve().parent.parent / "assets" / "words.txt.gz"
    return (frozenset(gzip.decompress(file.read_bytes()).decode().split()) | _NEW_WORDS) - _BRANDS


def ordinary(word: str) -> bool:
    """Whether an English word stands in the dictionary, also with an ending or as two words with a hyphen."""
    parts = [re.split("['’]", p)[0] for p in re.split(r"[-/&+.:,%]", word.lower())]
    known = lambda p: p in MEASURES or p in _dictionary() or re.fullmatch("q[1-4]", p)  # noqa: E731
    return all(len(p) < 2 or p.isdigit() or known(p) or any(p.startswith(b) and len(p) > len(b) + 2 and known(p[len(b) :]) for b in _BEFORE) for p in parts)


def han_names(text: str) -> list[str]:
    """Chinese words that look like the name of somebody, a place or a company. The splitter guesses, so somebody has to look."""
    if not re.search(f"[{CJK}]{{2}}", text):
        return []
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        import jieba
        import jieba.posseg

    jieba.setLogLevel(60)
    plain, found, at = _converter("t2s").convert(text), [], 0
    if len(plain) != len(text):
        return []
    for word in jieba.posseg.cut(plain):
        if word.flag[:2] in ("nr", "ns", "nt") and len(word.word) > 1:
            found.append(text[at : at + len(word.word)])
        at += len(word.word)
    return found


def mostly_english(text: str) -> bool:
    parts = units(text)
    return sum(is_han(u) for u in parts) < 0.3 * max(1, len(parts))


@lru_cache(maxsize=8192)
def _sound(char: str) -> tuple[str, str]:
    from pypinyin import Style, pinyin

    start = pinyin(char, style=Style.INITIALS, strict=False)[0][0]
    end = pinyin(char, style=Style.FINALS, strict=False)[0][0]
    return _NEAR_START.get(start, start), _NEAR_END.get(end, end)


# Pairs that Mandarin speakers in Taiwan, and speech recognition, often swap.
_NEAR_START = {"zh": "z", "ch": "c", "sh": "s", "l": "n", "h": "f"}
_NEAR_END = {"ing": "in", "eng": "en", "ang": "an", "iang": "ian", "uang": "uan"}


def likeness(a: str, b: str) -> float:
    """How alike two units sound: 1 is the same sound, 0 has nothing in common."""
    if a.lower() == b.lower():
        return 1.0
    if is_han(a) and is_han(b):
        (a0, a1), (b0, b1) = _sound(a), _sound(b)
        return 0.95 if (a0, a1) == (b0, b1) else 0.55 if a1 == b1 else 0.35 if a0 == b0 and a0 else 0.0
    if is_han(a) or is_han(b):
        return 0.0
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def align(old: list[str], new: list[str]) -> list[tuple[int | None, int | None]]:
    """Pair two unit lists so that same or sound-alike units meet. A None marks an added or a removed unit."""
    n, m = len(old), len(new)
    gap = 0.75
    cost = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        cost[i][0] = i * gap
    for j in range(1, m + 1):
        cost[0][j] = j * gap
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            swap = cost[i - 1][j - 1] + 1.2 * (1 - likeness(old[i - 1], new[j - 1]))
            cost[i][j] = min(swap, cost[i - 1][j] + gap, cost[i][j - 1] + gap)
    pairs: list[tuple[int | None, int | None]] = []
    i, j = n, m
    while i or j:
        if i and j and abs(cost[i][j] - cost[i - 1][j - 1] - 1.2 * (1 - likeness(old[i - 1], new[j - 1]))) < 1e-9:
            i, j = i - 1, j - 1
            pairs.append((i, j))
        elif i and abs(cost[i][j] - cost[i - 1][j] - gap) < 1e-9:
            i -= 1
            pairs.append((i, None))
        else:
            j -= 1
            pairs.append((None, j))
    return pairs[::-1]


@lru_cache(maxsize=2)
def _converter(kind: str):
    from opencc import OpenCC

    return OpenCC(kind)


def to_traditional(text: str) -> str:
    """Traditional characters as Taiwan writes them. The words stay the ones that were said."""
    text = _converter("s2tw").convert(text)
    return _ONLY.sub("只", text)


# 只 (only) and 隻 (a counter) look the same in Simplified. Without a number in front it is "only".
_ONLY = re.compile(r"(?<![一二兩三四五六七八九十百千萬零幾數這那每哪半多\d船])隻")


def simplified_left(text: str) -> str:
    """Characters that only exist in Simplified Chinese, in the order they appear."""
    changed = [a for a, b in zip(text, _converter("s2t").convert(text)) if a != b]
    return "".join(c for c in dict.fromkeys(changed) if c not in _SHARED)


# Written the same in Taiwan, although a converter would offer another form.
_SHARED = "台吃群床才只里后面云谷准制松干几于系表布向回合占升卷姜范丑余游冬采舍征党杰庵岩峰眾秘注托挂涌溪灶皂綉線鉤韮麵齣卜斗札叶吊同周咸板沈淀胡郁致術佣折朱術么了沖岳弦升尸仆仇"


def caption_stop(text: str, i: int) -> bool:
    """A written pause, excluding punctuation that belongs to a word, figure or unit."""
    c = text[i]
    if c in "\r\n\u200d" or "\ufe00" <= c <= "\ufe0f":
        return True
    if unicodedata.category(c)[0] not in "PS":
        return False
    left, right = text[i - 1] if i else "", text[i + 1 : i + 2]
    if c in ".:/-" and left.isdigit() and right.isdigit():
        return False
    if c == "," and left.isdigit() and re.match(r"\d{3}(?!\d)", text[i + 1 : i + 5]):
        return False
    if c in "'’‑-" and left.isalnum() and right.isalnum() and not (is_han(left) or is_han(right)):
        return False
    if (c in "$€£¥+-−" and right.isdigit()) or (c in "%％°" and left.isdigit()):
        return False
    if c in "#@" and right.isalnum() and not left.isalnum():
        return False
    if c in "+#" and (left in ("C", "c") or (c == "+" and text[max(i - 2, 0) : i].lower() == "c+")):
        return False
    return True


def tidy(text: str) -> str:
    """Caption punctuation: question and exclamation marks stay, commas and full stops become a breath or nothing."""
    text = re.sub(r"[，、；：;]+|(?<!\d),+|,+(?!\d)", " ", text)
    text = re.sub(r"\.+(?!\d)|(?<![\d ])\.(?=\d)|[。…]+", " ", text)
    text = text.replace("?", "？").replace("!", "！") if re.search(f"[{CJK}]", text) else text
    return re.sub(r"\s+", " ", text).strip()
