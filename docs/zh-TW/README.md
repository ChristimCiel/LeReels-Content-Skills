<h1 align="center">
  <img src="../../.claude-plugin/icon.png" width="82" alt="LeReels"><br>
  LeReels Content&nbsp;Skills
</h1>

<p align="center">
  <b>把一段口播剪成有字幕的直式短片。</b><br>
  用 Claude Code 或 Codex 剪輯。輸出前，確認每一幕的字幕和特效。
</p>

<p align="center">
  <a href="../../README.md">English</a> &nbsp;·&nbsp; <b>繁體中文</b> &nbsp;·&nbsp; <a href="#試剪範例">試剪</a> &nbsp;·&nbsp; <a href="#選擇技能">技能</a>
</p>

<p align="center">
  <a href="#本機安裝"><img src="images/button-quickstart.svg" height="48" alt="快速開始"></a>
</p>

<p align="center">
  <a href="reel.mp4?raw=true"><img src="images/button-demo.svg" height="36" alt="觀看有聲示範"></a>&nbsp;
  <a href="#範例集"><img src="images/button-examples.svg" height="36" alt="看範例"></a>&nbsp;
  <a href="#參與貢獻"><img src="images/button-contribute.svg" height="36" alt="參與貢獻"></a>
</p>

<p align="center">
  <img src="images/demo.gif" width="560" alt="左邊是手沖咖啡的原始口播，右邊是剪輯後的畫面。講者說到水溫時，溫度計升到 92 度。">
</p>

<p align="center">
  <a href="take.mp4?raw=true">原始口播 · 48 秒</a> &nbsp; → &nbsp; <a href="reel.mp4?raw=true"><b>有聲成片 · 36 秒</b></a><br>
  <sub>紅色代表刪剪處。示範採用插畫人物與合成語音。</sub>
</p>

<p align="center">
  <a href="../../CHANGELOG.md"><img src="../../docs/images/badge/version-0.5.0.svg" alt="Version 0.5.0"></a>
  <a href="../../LICENSE.md"><img src="../../docs/images/badge/license.svg" alt="FSL-1.1-ALv2"></a>
  <a href="../../CONTRIBUTING.md"><img src="../../docs/images/badge/contributing.svg" alt="從 Issue 開始貢獻"></a>
</p>

## 範例集

講到「92 度」時，溫度計跟著升起。同一句話可以換個畫風，也能回到錄音核對數字。點選下方圖卡看細節。

<p align="center">
  <a href="../../examples/coffee/board.json"><img src="images/card-effects.webp" width="31%" alt="查看英文範例的溫度計特效設定"></a>
  <a href="images/hundred.jpg"><img src="images/card-look.webp" width="31%" alt="比較同一段口播的 100 種開場設計"></a>
  <a href="images/receipt.jpg"><img src="images/card-receipt.webp" width="31%" alt="核對標題與原始口播"></a>
</p>

<p align="center">
  <a href="images/four-looks.jpg">四種畫風</a> &nbsp;·&nbsp; <a href="images/voice-only.jpg">純錄音範例分鏡</a> &nbsp;·&nbsp; <a href="../../examples/coffee/README.md">逐步拆解英文範例</a>
</p>

## 本機安裝

從綠色的 **Code** 選單下載 ZIP，解壓縮後，找到同時含有 `AGENTS.md`、`engine/` 和 `skills/` 的資料夾。請在這個資料夾開啟終端機，執行下方所有指令。Windows 請使用 WSL。

**先選語言** · 華語請直接執行 `engine/lereels setup --lang zh`，再執行 `engine/lereels doctor --lang zh`。想用附帶的華語素材試剪，請助理用 Quick 剪輯 `docs/zh-TW/take.mp4`，逐句核對字幕，再給你看分鏡。下方英文教學可跳過。

請先安裝 `uv`，或使用含 `venv` 和 `pip` 的 Python 3.11–3.14。若解壓縮後缺少執行權限，先執行 `chmod +x engine/test.sh engine/lereels`。首次執行時，引擎會下載必要套件和語音模型，預設存放在 `~/.lereels`。英文模型約 267 MB，華語模型約 241 MB，另需安裝相依套件。

```sh
engine/lereels setup --lang en
engine/lereels doctor --lang en
```

若電腦缺少 FFmpeg，或現有版本不支援 H.264 編碼，請在安裝指令末尾加上 `--ffmpeg`。再執行一次相同語言的檢查。確認 `READY` 後面有你的錄音語言，再開始剪輯。

### 搭配 AI 助理

先請助理讀取 [AGENTS.md](../../AGENTS.md)。**原始素材、專案與安裝資料夾請分開。** 外掛管理器可能把安裝來源整份複製到快取。用未改動的下載檔執行下列指令，依清單建立外掛副本。請使用尚未建立的資料夾。

```sh
umask 077
python3 -I engine/plugin_copy.py "$HOME/lereels-plugin"
```

Claude Code 可執行 `claude --plugin-dir "$HOME/lereels-plugin"`。若使用 Codex，接著執行下列指令，再開啟新對話。

```sh
codex plugin marketplace add "$HOME/lereels-plugin" &&
codex plugin add lereels@lereels-content-skills
```

提供助理可讀取的 MP4、MOV、M4A、MP3 或 WAV 檔案路徑。橫式影片做成直式初稿時，預設保留完整寬度。

> 先讀 AGENTS.md，用 reel 技能把 my-take.mp4 剪成直式短影音。保留自然的說話節奏。輸出前先給我看分鏡，標出所有我沒說過的文案。

選 **Quick**，助理會依口播先做一版分鏡和動畫。逐句核對辨識結果，也要看沒有問號的句子。選 **Director**，自己決定節奏、畫風與開場。兩種流程都會停下來讓你確認。請選一段英語或華語主錄音或影片，只有照片時先錄旁白。

**隱私** · 語音辨識和影片輸出都在本機進行。AI 應用程式可能會把逐字稿、預覽畫面或上傳的影音檔傳給服務供應商。處理敏感素材時，請直接使用本機指令，避免把這些檔案放進對話。

<p align="center">
  <a href="../../AGENTS.md"><img src="images/button-docs.svg" height="36" alt="讀文件"></a>
</p>

## 選擇技能

| 技能 | 適用情境 |
|---|---|
| [reel](../../skills/reel/SKILL.md) | 透過[三輪選擇](../../skills/reel/references/questions.zh-TW.md)，從原始錄音或影片一路剪到成片。 |
| [rough-cut](../../skills/rough-cut/SKILL.md) | 剪掉停頓、重講和贅詞，保留字幕，不加視覺特效。 |
| [captions](../../skills/captions/SKILL.md) | 匯出 SRT，或將英文、[繁體中文字幕](../../skills/captions/references/traditional-chinese.md)直接嵌入畫面。 |
| [storyboard](../../skills/storyboard/SKILL.md) | 在 [board.json](../../skills/storyboard/references/board.md) 規劃開場、場景順序、時間與結尾。 |
| [effects](../../skills/effects/SKILL.md) | 讓動畫、音效跟著口播出現，或用[圖層](../../skills/effects/references/layers.md)設計特效。 |
| [check](../../skills/check/SKILL.md) | 檢查剪接、文字、構圖與音訊，依時間點列出問題。 |
| [publish](../../skills/publish/SKILL.md) | [準備發佈](#發佈成片)到 Instagram Reels、YouTube 或 Threads。先演練，再由你決定是否送出。 |

引擎內建 14 個風格方向、37 種特效與 31 種音效。可比較[同一句話的四種畫面](images/four-looks.jpg)，或觀看[純錄音剪成的英文短片](../../examples/coffee/voice-only/reel.mp4?raw=true)。

<details>
<summary><b>安裝問題與移除方式</b></summary>

安裝中斷時，先檢查硬碟空間與連線，再執行同一條指令。已安裝的模型與環境可離線使用。若要移除，請在助理中停用外掛，再將下載的資料夾與專用的 `~/.lereels` 移到垃圾桶。若設定過 `LEREELS_HOME`，請改查該位置。先備份每個專案，包含隱藏的 `.work` 資料夾。

在共用電腦請使用獨立的系統帳號。移除 Codex 安裝快取可執行 `codex plugin remove lereels@lereels-content-skills`。確認沒有工作執行後，再檢查外掛副本、舊版快取與專案旁的隱藏 `.lereels-*` 暫存。刪除本機發佈紀錄會一併移除防重送保護。

</details>

## 試剪範例

請使用尚未建立的 `coffee.reel` 資料夾。以下指令會先辨識英文口播，再用[範例剪輯檔](../../examples/coffee/README.md)取代初稿。任一步驟失敗，後續指令就會停止。

```sh
engine/lereels listen examples/coffee/take.mp4 --lang en --out coffee.reel &&
cp examples/coffee/script.txt examples/coffee/board.json examples/coffee/look.json coffee.reel/ &&
engine/lereels check coffee.reel &&
engine/lereels preview coffee.reel
```

打開 `coffee.reel/preview.jpg` 檢查分鏡順序，再用 `coffee.reel/receipt.jpg` 逐一核對畫面上的標題和標籤。英文範例裡，講者確實說了「92 degrees」，開場白「Stop blaming the beans」則是剪輯時新增的文案。

![中文示範片的分鏡圖，標示各場景的時間、字幕與特效。](images/storyboard.jpg)

[查看中文版文案核對表](images/receipt.jpg) · [了解如何編輯 script.txt](../../skills/reel/references/script.md)

先修正標為 `FIX` 的問題，向講者確認存疑的細節。看過預覽、確認無誤後，再輸出成片。

```sh
engine/lereels render coffee.reel
```

到 `coffee.reel/` 查看 `reel.mp4`（1080 × 1920 成片）、`reel.srt`（字幕）、`reel-cover.jpg`（封面）和 `reel-receipt.jpg`（文案核對表）。記得檢查輸出報告中列出的音訊、畫面與時間軸問題。

新建分鏡會保留橫式影片的完整寬度。預覽時請檢查畫面邊緣及小視窗內的文字。需要拉近主體時，可以另建版本，在規劃分鏡時加上 `--framing crop`。

### 試做另一個開場

複製腳本、分鏡、畫風和隨機種子。修改 `coffee.reel/b.json` 的第一個標題，再比較受影響的場景。

```sh
engine/lereels variant coffee.reel --name b
```

改完標題後執行這兩條指令。

```sh
engine/lereels compare coffee.reel --name b
engine/lereels preview coffee.reel --name b
```

比較結果會列出改過的畫面文字。省略 `--name b` 就能切回原版。詳見[版本、風格與覆核指令](../../docs/review.md)，含 `check --json`。

## 發佈成片

**Instagram Reels · YouTube · Threads**

已剪好影片，可以直接用平台 App 上傳，不必設定 API。也可以請助理先寫三份文案，逐站確認受眾、版本和貼文設定。下方演練使用範例影片，不需要 token，也不會發文。

```sh
engine/lereels publish examples/coffee/reel.mp4 --platform youtube --rehearse
```

每個文字欄位都要另起一行輸入 `/end`。YouTube 標題限一行，下一行輸入 `/end`，接著填寫說明。說明可直接輸入 `/end` 略過。

選用 API 時，YouTube 可直接上傳本機影片，Instagram 和 Threads 需要 Meta 可讀取的 HTTPS 影片直連。離線演練可加 `--lang zh`。授權資料只在自己的私人終端機輸入。逐站確認後，工具會先下載 Meta 影片比對內容，再交給平台另行讀取。中斷後用 `--status` 查本機紀錄，先核對帳號再決定是否重試。

<p align="center">
  <a href="publishing.md"><img src="images/button-publish.svg" height="42" alt="發佈指南"></a><br>
  <a href="../publishing.md">English guide</a>
</p>

## 參與貢獻

從一個小地方開始。看到字幕斷句不自然，可以寫一句虛構的例句，標示理想斷點。例如讓「25 公克」留在同一行。

<p align="center">
  <a href="../../CONTRIBUTING.md"><img src="images/button-contribute.svg" height="40" alt="閱讀貢獻指南"></a>
</p>

<p align="center">
  <a href="https://github.com/ChristimCiel/LeReels-Content-Skills/issues/new?template=01-problem.yml">回報問題</a> &nbsp;·&nbsp; <a href="https://github.com/ChristimCiel/LeReels-Content-Skills/issues/new?template=02-idea.yml">提出改善建議</a> &nbsp;·&nbsp; <a href="https://github.com/ChristimCiel/LeReels-Content-Skills/issues/new?template=03-language.yml">新增語言需求</a>
</p>

請先開 Issue，僅使用專案範例或虛構素材。原始影音、逐字稿、截圖與完整紀錄請留在本機。

## 專案資訊

**版本**：0.5.0 · 原始碼可供檢視（source-available），授權條款見 [FSL-1.1-ALv2](../../LICENSE.md) · [第三方聲明](../../THIRD_PARTY.md) · [商標](../../TRADEMARKS.md)
