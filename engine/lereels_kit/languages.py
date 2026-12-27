# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Everything LeReels has to know about a language: where a caption may break, what a question looks like, which words
have a symbol, and what stands on the sheets a person chooses from. English is the default. A new language is one more
table at the end of this file."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Language:
    code: str
    # The script file and its notes.
    head: str
    unsaid: str  # one listening heard words that the other one did not
    missed: str  # the other listening heard more
    again: str  # the same words come again later
    pause: str
    joiner: str  # between the parts of a list
    # Captions: words that should not end a line, and words that should not begin one.
    bad_end: frozenset[str]
    bad_start: frozenset[str]
    # Reading the script for the first storyboard.
    turns: re.Pattern  # a thought that turns around, at the start of a caption
    asking: re.Pattern  # anything like a question
    question: re.Pattern  # a real question, good enough for the first screen
    lead_in: re.Pattern  # words that can go from the start of an opening line
    trail: re.Pattern  # and from the end of a question
    greeting: re.Pattern  # the speaker says a name, which is never the key word
    year: re.Pattern
    dull: frozenset[str]
    glue: frozenset[str]  # words that may come and go without changing what a text says
    icons: dict[str, str]
    units: tuple[str, ...]  # what is counted; the longest one that fits is taken
    signs: dict[str, str]  # units with a sign of their own
    rehooks: tuple[str, ...]  # lines that win the attention back when nobody wrote a better one
    # What the ending asks for.
    asks: dict[str, str]
    # The sheets for the person.
    roles: dict[str, str]
    energies: dict[str, str]
    feels: dict[str, str]
    looks: dict[str, tuple[str, str]]  # label, and one line about it
    effects: dict[str, str]
    title: str
    span: str  # from one second to another
    only: str  # a scene without effects
    legend: str
    receipt: dict[str, str]  # the list of what stands on the screen, and where it was said
    own: str  # the look somebody kept from an earlier video

    def join(self, texts: list[str]) -> str:
        """Captions as one text."""
        return ("" if self.code == "zh" else " ").join(texts)


def _words(text: str) -> frozenset[str]:
    return frozenset(text.split())


# Words that say nothing about the subject, in both languages, because names and figures mix them.
_DULL_EN = "a an the and or but so if of to in on at by for from with about into over than then as is are was were be been am do does did have has had will would can could should may might must it its this that these those there here he she they we you i me my your our their his her them us what which who when where why how not no yes just only also very really almost always never often most more many much some any all every each one two three first second third people person thing things way time times seconds minutes because actually maybe probably usually going get got make made want need know think say said like use used let right too even still well good better best new old big little lot lots don't doesn't didn't isn't aren't wasn't can't won't it's that's i'm you're we're they're i've you've let's there's"

ENGLISH = Language(
    code="en",
    head="""\
# This script is the edit. A line that stays is in the video, a deleted line is cut, and a moved line takes its picture and sound along.
# Each line: number | second | caption | note. Change only the caption. The number has to stay.
# A caption has at most 16 letters or so, without commas or full stops: start a new line instead. Longer ones are split for you.
# Split a line: write its number on two lines in a row. Join two lines: write 012+013. Words between *asterisks* stand out.
# Notes: ? means the two listenings heard different things, = means it is said again later, ~ marks a filler. Delete a note once it is settled.
""",
    unsaid="? “{said}” may not have been said",
    missed="? “{alt}” may be missing before “{said}”",
    again="= said again in {id}",
    pause="#   (a pause of {gap:.1f} s, which is shortened for you)",
    joiner=", ",
    bad_end=_words(
        "a an the to of in on at by for from with and or but so if as is are was were be been am do does did have has had will would can could should may might must not no my your his its our their this that these those i he she we they it's i'm you're we're they're i've you've we've don't doesn't didn't isn't aren't can't won't very really just more most than because when while where which who what how why about into over under every each some any only even too let's there's that's"
    )
    | {f"{a} {b}" for a in ("and", "but", "so", "or", "if", "when", "because", "that", "while", "then", "as", "what", "how", "why") for b in ("it", "you", "her")},
    bad_start=_words("degrees degree percent grams gram seconds second minutes minute hours hour days day weeks week months month years year dollars dollar euros pounds inches feet miles times people cups ounces liters o'clock"),
    turns=re.compile(r"(?:but|however|so|yet|instead|except|until|actually|in fact|turns out|it turns out|the problem|the truth|the trick|the key|the secret|that's why|here's (?:the|why|what)|it doesn't|it isn't|wrong|finally)\b", re.I),
    asking=re.compile(r"\?|\b(?:why|how come|what if|guess what)\b|^(?:do|did|are|is|can|could|would|have|has|should|who|what|when|where|which|how)\b", re.I),
    question=re.compile(r"\?|^(?:why|how|what|where|when|who)\s+(?:do|does|did|is|are|was|were|can|could|should|would|will|have|has)\b|^(?:do|did|are|have|can|should|would)\s+(?:you|we)\b|^is\s+(?:it|your)\b", re.I),
    lead_in=re.compile(r"^(?:(?:so|and|but|then|well|now|actually|okay|ok)\b[ ]*)+", re.I),
    trail=re.compile(r"(?!)"),
    greeting=re.compile(r"(?:[Hh]i|[Hh]ey|[Hh]ello)\b|.*\b(?:I'm|I am|[Mm]y name is) [A-Z]"),
    year=re.compile(r"\b((?:1[5-9]|20)\d\d)\b"),
    dull=_words(_DULL_EN),
    glue=_words("a an the of to and or so but is are was were be been am it it's its that that's this these those in on at for with from by as your you you're my me our we we're us their they they're his her he she i i'm i've do does did has have had will would can could then just there there's here here's oh well okay ok"),
    icons={
        "money": "currency-circle-dollar", "dollar": "currency-circle-dollar", "price": "tag", "cheap": "tag", "sale": "tag", "expensive": "diamond", "luxury": "diamond", "time": "clock", "hour": "clock", "minute": "timer", "watch": "watch",
        "phone": "device-mobile", "laptop": "laptop", "computer": "laptop", "coffee": "coffee", "cup": "coffee", "bean": "coffee-bean", "tea": "coffee", "book": "book-open", "page": "book-open-text", "home": "house", "house": "house", "car": "car",
        "flight": "airplane-tilt", "plane": "airplane-tilt", "food": "fork-knife", "dinner": "fork-knife", "lunch": "fork-knife", "water": "drop", "fire": "fire", "heart": "heart", "love": "heart", "team": "users", "friend": "users", "boss": "briefcase",
        "company": "buildings", "factory": "factory", "job": "briefcase", "work": "briefcase", "school": "graduation-cap", "teacher": "chalkboard-teacher", "doctor": "first-aid-kit", "medicine": "pill", "gym": "barbell", "workout": "barbell", "muscle": "barbell",
        "run": "person-simple-run", "sleep": "moon", "night": "moon", "sun": "sun", "rain": "cloud-rain", "camera": "camera", "video": "video-camera", "music": "music-note", "song": "music-note", "gift": "gift", "key": "key", "lock": "lock-key", "court": "gavel",
        "judge": "gavel", "contract": "file-text", "email": "envelope", "letter": "envelope", "call": "phone", "website": "globe", "internet": "wifi-high", "package": "package", "brand": "seal-check", "logo": "seal", "design": "pen-nib", "repair": "wrench",
        "machine": "gear-six", "question": "question", "idea": "lightbulb", "answer": "lightbulb", "mistake": "x-circle", "danger": "warning", "growth": "trend-up", "profit": "trend-up", "loss": "trend-down", "world": "globe-hemisphere-west", "dog": "dog",
        "cat": "cat", "baby": "baby", "kid": "baby", "shirt": "t-shirt", "shoe": "sneaker", "bag": "handbag", "flower": "flower", "boat": "boat", "horse": "horse", "crown": "crown", "winner": "trophy", "star": "star", "eye": "eye", "hand": "hand",
        "brain": "brain", "kitchen": "cooking-pot", "wine": "wine", "bread": "bread", "egg": "egg", "temperature": "thermometer-hot", "heat": "thermometer-hot", "city": "buildings", "map": "map-pin", "calendar": "calendar", "chart": "chart-bar",
    },
    units=tuple("degrees degree percent grams gram kilograms kilos kilo kg pounds lbs ounces ounce oz liters litres milliliters ml inches inch feet miles mile kilometers km meters seconds second minutes minute hours hour days day weeks week months month years year dollars bucks euros cents people users customers followers subscribers views likes orders cups pages steps points calories reps sets shots bottles boxes episodes lessons countries cities % °".split()),
    signs={"degrees": "°", "degree": "°", "percent": "%"},
    rehooks=("Here is\nthe key", "Now wait", "So what\nhappened?", "And then?", "Guess\nwhat happened", "Don't scroll\nyet"),
    asks={"comment": "Tell me below", "save": "Save this", "follow": "Follow for more", "share": "Send it on", "link": "Link in bio", "remember": ""},
    roles={"hook": "Hook", "setup": "Setup", "point": "Point", "proof": "Proof", "turn": "Turn", "rehook": "Rehook", "payoff": "Payoff", "closing": "Ending"},
    energies={"high": "strong", "normal": "medium", "calm": "calm"},
    feels={"bold": "bold", "clean": "clean", "story": "story", "tech": "tech"},
    looks={
        "bold": ("Bold", "Huge black type, blocks of color and hard cuts"),
        "sticker": ("Sticker", "You as a cut-out sticker, tilted labels, bouncy moves"),
        "comic": ("Comic", "Thick outlines, dots, speed lines and bursts"),
        "neon": ("Neon", "Glowing lines on a dark ground, like a city at night"),
        "cinema": ("Cinema", "Wide screen, film grain and a slow camera"),
        "clean": ("Clean", "White space, one accent color and smooth moves"),
        "glass": ("Glass", "Frosted cards that float over the picture"),
        "pixel": ("Pixel", "Pixel letters and speech boxes, like an old game"),
        "hud": ("Interface", "Scan frames, coordinates and live readings"),
        "note": ("Notebook", "Handwriting, paper, tape and pencil circles"),
        "retro": ("Retro", "Old shop signs, seventies stripes and sunbeams"),
        "news": ("News flash", "Headline bars, a ticker and boxed key points"),
        "poster": ("Poster", "Off-center type, giant figures and two colors"),
        "editorial": ("Magazine", "Serif type, fine lines and paper, quiet and careful"),
    },
    effects={
        "title": "big title", "behind": "words behind you", "slam": "slam", "swap": "word swap", "pile": "word pile", "echo": "echo", "typed": "typing", "chat": "chat", "stamp": "stamp", "ribbon": "ribbon", "ticker": "ticker", "words": "moving words", "quote": "quote",
        "list": "list", "count": "counter", "versus": "versus", "steps": "timeline", "bars": "bar chart", "tag": "name tag", "icons": "icons", "photo": "photo",
        "trail": "color trail", "outline": "outline", "focus": "focus", "rays": "rays", "freeze": "freeze", "clones": "clones", "note": "handwritten note", "burst": "burst",
        "punch": "punch-in", "push": "slow push", "shake": "shake", "sway": "handheld", "rehook": "rehook", "closing": "ending", "recap": "recap", "wave": "sound wave",
    },
    title="Storyboard   {scenes} scenes   {seconds:.0f} s   {look} style   {energy} effects",
    span="{a}–{b} s",
    only="only talking",
    legend="The colors show what each scene is for. The short lines are sounds. ★ marks effects that were made for this video only.",
    receipt={
        "title": "RECEIPT",
        "about": "Every title, label and number on the screen, and where you said it",
        "said": "YOU SAID",
        "confirmed": "YOU CONFIRMED",
        "new": "NOT YOUR WORDS",
        "read": "Please read these before you post",
        "close": "closest",
        "quote": "“{}”",
        "captions": "Captions",
        "as said": "as you said them",
        "changed": "{n} corrected",
        "more": "and {n} more",
        "none": "nothing",
        "foot": "The small number is the scene. The time is where to find it in your recording.",
    },
    own="Yours",
)  # fmt: skip

CHINESE = Language(
    code="zh",
    head="""\
# 剪接稿：留著的行會出現在成片裡，刪掉的行會被剪掉，搬動的行會連畫面和聲音一起搬動。
# 格式：編號 | 秒數 | 字幕 | 備註。只改「字幕」，編號不要動。
# 每行最多 8 個字，不用逗號和句號：該停的地方就換一行。太長的行會自動拆開。
# 拆成兩句：同一個編號寫成連續兩行。併成一句：編號寫成 012+013。*星號* 之間的字會加重。
# 備註 ? 是兩次聽寫不一樣，= 是後面又講了一次，~ 是贅字。處理完就把備註刪掉。
""",
    unsaid="? 「{said}」可能沒有講",
    missed="? 「{said}」前面可能漏了「{alt}」",
    again="= {id} 又講了一次",
    pause="#   （停頓 {gap:.1f} 秒，會自動縮短）",
    joiner="、",
    bad_end=_words(
        "的 和 跟 與 把 被 在 是 就 都 會 讓 用 從 對 為 及 或 但 而 這 那 也 還 很 更 最 再 將 向 由 因為 所以 如果 但是 而是 可是 然後 以及 以 我 你 他 她 們 我們 你們 他們 一個 一 不 沒 有 要 想 可以 能 去 來 到 給 比 只 新 舊 某 每 這個 那個 一家 一支 一種 一些 其實 就是 還是 或是 原本只"
    ),
    bad_start=_words("的 了 嗎 呢 吧 啊 喔 哦 啦 著 過 們 得 地 裡 裡面 上 上面 下 中 之 才 等 個 名 次 年 月 日 元 倍 起來 下來 出來 而已 來說 的話"),
    turns=re.compile("但是|可是|不過|結果|沒想到|其實|問題是|然而|後來|直到|卻|偏偏|重點是|關鍵|最後|所以|因此|真正"),
    asking=re.compile("嗎|呢|為什麼|怎麼|什麼|哪|是不是|會不會|？"),
    question=re.compile("為什麼|是不是|算不算|能不能|該不該|會不會|有沒有|怎麼|到底"),
    lead_in=re.compile("^(那麼|那|所以|但是|可是|然後|其實|結果)+"),
    trail=re.compile("(呢|啊|喔|啦)(?=？$)"),
    greeting=re.compile(r"(大家好|哈囉|嗨|你好|各位好)?[ ]?(我是|我叫|這裡是)"),
    year=re.compile(r"((?:1[5-9]|20)\d\d)\s*年"),
    dull=_words(
        "的 了 是 在 就 都 會 讓 用 從 對 我 你 他 她 它 們 我們 你們 他們 這 那 這個 那個 一個 也 很 更 最 再 還 要 有 沒有 可以 因為 所以 如果 但是 可是 而是 然後 以及 而且 其實 就是 自己 時候 什麼 怎麼 為什麼 上面 裡面 下面 之後 之前 現在 今天 大家 直接 完全 非常 真的 已經 可能 應該 不是 一家 一支 一種 能夠 原本 只能 只能夠 其中 並且 那麼 既然 以為 看到 放在 變成 專門 主張 過程 當中 底下 整個 明確 標示 清楚 使用 終於 正式 也就 維持 歡迎 接下來 首先 然而 其他 還是 或是 只要 只有 一樣 一直 一定 有點 感覺 覺得 知道 告訴 發現 看看 比較 部分 東西 事情 方式 情況 那這 而且也 很多 很少 許多 多少 越來越 所有 每天 每次 有些 有人 通常 平常 平時 一般 常常 有時 幾乎 差不多 大概 得到 看得到 聽到 想到 遇到 找到 做到 拿到 進去 出來 起來 下來 過來 過去 出去 回來 回去 全部 全都 一下 一些 這樣 那樣 這種 那種 這些 那些 這裡 那裡 哪裡 這邊 那邊 這麼 有沒有 是不是 會不會 能不能 要不要 好像 似乎 只是 不會 不能 不要 不用 不過 不管 不只 不但 無論 雖然 由於 於是 因此 為了 關於 對於 根據 經過 透過 隨著 除了 之外 左右 以上 以下 以前 以後 後來 當時 目前 最後 最近 開始 需要 想要 認為 例如 比如 像是 等等 不再 不同 自家 各種 某個 某些 另外 另一個 同時 同樣 甚至 尤其 特別 剛好 剛剛 馬上 立刻 突然 居然 竟然 根本 到底 究竟 反而 反正 當然 畢竟 "
        + _DULL_EN
    ),
    glue=frozenset("的了是在就都也還很把被跟和與而那這個呢嗎吧啊喔啦得地著過會要到你我他她它們您"),
    icons={
        "錢": "currency-circle-dollar", "元": "currency-circle-dollar", "價格": "tag", "便宜": "tag", "貴": "diamond", "時間": "clock", "分鐘": "timer", "小時": "clock", "手錶": "watch", "錶": "watch", "手機": "device-mobile", "電腦": "laptop",
        "咖啡": "coffee", "書": "book-open", "家": "house", "房": "house", "車": "car", "飛機": "airplane-tilt", "吃": "fork-knife", "水": "drop", "火": "fire", "心": "heart", "愛": "heart", "人": "users", "老闆": "briefcase", "公司": "buildings", "工廠": "factory",
        "工作": "briefcase", "學": "graduation-cap", "老師": "chalkboard-teacher", "醫": "first-aid-kit", "病": "pill", "運動": "barbell", "跑": "person-simple-run", "睡": "moon", "太陽": "sun", "雨": "cloud-rain", "相機": "camera", "影片": "video-camera", "音樂": "music-note",
        "禮物": "gift", "鑰匙": "key", "鎖": "lock-key", "法院": "gavel", "官司": "gavel", "告": "gavel", "合約": "file-text", "簽": "signature", "信": "envelope", "電話": "phone", "網站": "globe", "網路": "wifi-high", "包裝": "package", "說明書": "book-open-text",
        "品牌": "seal-check", "標誌": "seal", "設計": "pen-nib", "修": "wrench", "零件": "gear-six", "機": "gear-six", "問題": "question", "答案": "lightbulb", "想法": "lightbulb", "錯": "x-circle", "對": "check-circle", "危險": "warning", "成長": "trend-up", "賺": "trend-up", "賠": "trend-down",
        "世界": "globe-hemisphere-west", "台灣": "map-pin", "日本": "map-pin", "美國": "map-pin", "狗": "dog", "貓": "cat", "孩子": "baby", "女": "gender-female", "男": "gender-male", "衣服": "t-shirt", "鞋": "sneaker", "口袋": "pants", "包": "handbag", "口紅": "paint-brush", "香水": "flower",
        "船": "boat", "馬": "horse", "皇": "crown", "冠軍": "trophy", "第一": "trophy", "星": "star", "眼": "eye", "手": "hand", "腦": "brain", "廚": "cooking-pot", "酒": "wine", "麵包": "bread", "雞蛋": "egg", "蛋": "egg", "溫度": "thermometer-hot", "杯": "coffee", "豆": "coffee-bean",
    },
    units=tuple("平方公尺 平方公里 毫升 公升 公克 公斤 公噸 公分 公厘 公尺 公里 毫米 分鐘 秒鐘 小時 個月 個人 個字 星期 萬元 億元 萬人 萬次 千元 百萬 千萬 % ％ 度 克 斤 兩 噸 尺 寸 坪 秒 分 天 日 週 周 月 年 歲 元 塊 萬 億 千 百 倍 成 次 回 個 人 位 名 步 種 款 杯 瓶 包 盒 片 顆 粒 滴 支 枝 把 本 頁 篇 集 話 章 課 件 家 間 張 條 場 台 輛 隻 棟 層 樓 站 圈 格 字 句 行 題 項 點 級 段 輪 局 關 組 套 雙 對 則 幕 折 趴".split()),
    signs={},
    rehooks=("結果呢？", "重點來了", "等等\n先別滑", "後來呢？", "關鍵\n在這裡", "你猜\n怎麼了"),
    asks={"comment": "留言告訴我", "save": "先存起來", "follow": "追蹤看下一支", "share": "傳給需要的人", "link": "連結在主頁", "remember": ""},
    roles={"hook": "開場", "setup": "鋪陳", "point": "重點", "proof": "證明", "turn": "轉折", "rehook": "再鉤", "payoff": "揭曉", "closing": "收尾"},
    energies={"high": "強烈", "normal": "適中", "calm": "沉穩"},
    feels={"bold": "大膽", "clean": "乾淨", "story": "故事", "tech": "科技"},
    looks={
        "bold": ("大字報", "超大黑體、色塊、硬切，資訊一眼看完"),
        "sticker": ("貼紙", "人物去背貼紙、傾斜標籤、彈跳動作，活潑好親近"),
        "comic": ("漫畫", "粗黑線、網點、速度線、爆炸框，情緒直接"),
        "neon": ("霓虹", "暗底、發光線條、夜晚感"),
        "cinema": ("電影", "寬銀幕、顆粒、慢推鏡頭，讓故事自己說話"),
        "clean": ("俐落", "留白、一個重點色、滑順動作，專業不吵"),
        "glass": ("玻璃", "毛玻璃卡片浮在畫面上，輕盈有層次"),
        "pixel": ("像素", "點陣字、對話框、過關感，像在玩遊戲"),
        "hud": ("科技介面", "掃描框、座標、資料讀數，像在分析一件事"),
        "note": ("手帳", "手寫字、紙片、膠帶、鉛筆圈，像朋友在解釋"),
        "retro": ("復古", "老招牌字、七〇年代色帶、太陽光芒"),
        "news": ("快報", "標題條、跑馬燈、重點框，把事情講清楚"),
        "poster": ("海報", "不對稱排版、巨大數字、兩個顏色，像一張好海報"),
        "editorial": ("雜誌", "明體、細線、紙的質感，安靜而講究"),
    },
    effects={
        "title": "開場大字", "behind": "字在人後", "slam": "重擊", "swap": "劃掉換字", "pile": "字堆", "echo": "回音字", "typed": "打字", "chat": "對話", "stamp": "蓋章", "ribbon": "彩帶", "ticker": "跑馬燈", "words": "大字動態", "quote": "引言",
        "list": "清單", "count": "數字滾動", "versus": "對比", "steps": "時間軸", "bars": "長條圖", "tag": "名牌", "icons": "圖示", "photo": "圖片",
        "trail": "彩色殘影", "outline": "去背描邊", "focus": "聚焦", "rays": "放射光", "freeze": "定格", "clones": "分身", "note": "手寫註記", "burst": "噴發",
        "punch": "推近", "push": "慢推", "shake": "震動", "sway": "手持", "rehook": "再鉤", "closing": "收尾", "recap": "回顧", "wave": "聲波",
    },
    title="分鏡　{scenes} 幕　{seconds:.0f} 秒　風格 {look}　特效{energy}",
    span="{a}–{b} 秒",
    only="只有說話",
    legend="色塊是每一幕的作用，下方短線是音效。★ 是這支影片專屬的特效。",
    receipt={
        "title": "收據",
        "about": "畫面上的每個標題、標籤和數字，以及你在哪裡說的",
        "said": "你說過的",
        "confirmed": "你確認過的",
        "new": "不是你說的",
        "read": "發布前請讀一遍",
        "close": "最接近",
        "quote": "「{}」",
        "captions": "字幕",
        "as said": "照你說的",
        "changed": "改正了 {n} 句聽錯的",
        "more": "還有 {n} 句",
        "none": "沒有",
        "foot": "小數字是第幾幕，時間是它在你錄影裡的位置。",
    },
    own="你的風格",
)  # fmt: skip

LANGUAGES = {one.code: one for one in (ENGLISH, CHINESE)}


# What people call an energy or a feeling, in any language, and the name the engine knows it by.
ENERGIES = {name: key for one in LANGUAGES.values() for key, name in one.energies.items()}
FEELS = {name: key for one in LANGUAGES.values() for key, name in one.feels.items()}


def of(code: str | None) -> Language:
    return LANGUAGES.get(code or "en", ENGLISH)


def spoken_in(text: str) -> Language:
    """The language of a text."""
    from .text import mostly_english

    return ENGLISH if mostly_english(text) else CHINESE
