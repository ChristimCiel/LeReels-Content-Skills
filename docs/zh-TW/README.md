<h1 align="center">
  <img src="../../.claude-plugin/icon.png" width="82" alt="LeReels"><br>
  LeReels Content&nbsp;Skills
</h1>

<p align="center">
  <b>把一段口播剪成有字幕的直式短片。</b><br>
  用 Claude Code、Codex 或本機指令，剪輯華語與英語口播。<br>
  <sub>公開預覽版 · 無須連結社群帳號。</sub>
</p>

<p align="center">
  <a href="../../README.md">English</a> &nbsp;·&nbsp; <b>繁體中文</b> &nbsp;·&nbsp; <a href="#試剪範例">第一次預覽</a> &nbsp;·&nbsp; <a href="#字幕與構圖">字幕</a> &nbsp;·&nbsp; <a href="#選擇技能">技能</a>
</p>

<p align="center">
  <a href="#安裝外掛"><img src="images/button-quickstart.svg" height="48" alt="快速開始"></a>&nbsp;
  <a href="reel.mp4?raw=true"><img src="images/button-demo.svg" height="36" alt="觀看有聲示範"></a>&nbsp;
  <a href="#範例集"><img src="images/button-examples.svg" height="36" alt="看範例"></a>&nbsp;
  <a href="#參與貢獻"><img src="images/button-contribute.svg" height="36" alt="參與貢獻"></a>
</p>

## 安裝外掛

**選一個助理**，在終端機貼上對應的一行指令，執行一次即可。Windows 請使用 WSL。已安裝可直接[檢查或更新外掛](#外掛支援)。

**Claude Code** · 需 2.1.292 以上 · 已用 2.1.358 測試安裝

```sh
claude plugin install lereels --marketplace ChristimCiel/LeReels-Content-Skills
```

**Codex CLI** · 需支援 `codex plugin` · 已用 0.172.0-alpha.2 測試安裝

```sh
codex plugin marketplace add ChristimCiel/LeReels-Content-Skills && codex plugin add lereels@lereels-content-skills
```

在素材所在的資料夾執行 `claude` 或 `codex`，**開啟新對話**。把下方訊息的檔名和語言換成你的，再貼給助理。

```text
用 LeReels 把這段華語口播 my-take.mp4 剪成有字幕的直式短片。開場由你決定，保留我的說法。輸出前先給我看分鏡，標出我沒說過的文案。
```

請準備**一段華語或英語口播**，可用 MP4、MOV、M4A、MP3 或 WAV。只有照片時，先錄一段旁白。

首次使用時，助理會先徵求同意，再自動下載本機工具與語音模型（單一語言合計約 400 MB），並確認該語言的模型可用。**無須另下載 ZIP。**

語音辨識和影片輸出都在本機進行。AI 應用程式可能會把逐字稿、預覽畫面或上傳的影音檔傳給服務供應商。處理敏感素材或試剪咖啡教學時，可選擇[手動安裝](#本機安裝)，全程使用本機指令。

<p align="center">
  <img src="images/demo.gif" width="560" alt="左邊是手沖咖啡的原始口播，右邊是剪輯後的畫面。講者說到水溫時，溫度計升到 92 度。">
</p>

<p align="center">
  <a href="take.mp4?raw=true">原始口播 · 48 秒</a> &nbsp; → &nbsp; <a href="reel.mp4?raw=true"><b>有聲成片 · 36 秒</b></a><br>
  <sub>紅色代表刪剪處。示範採用插畫人物與合成語音。</sub>
</p>

<p align="center">
  <a href="../../CHANGELOG.md"><img src="../../docs/images/badge/version-0.5.3.svg" alt="Version 0.5.3"></a>
  <a href="../../LICENSE.md"><img src="../../docs/images/badge/license.svg" alt="FSL-1.1-ALv2"></a>
  <a href="../../CONTRIBUTING.md"><img src="../../docs/images/badge/contributing.svg" alt="從 Issue 開始貢獻"></a>
</p>

| 想做什麼 | 從哪裡開始 |
|---|---|
| 先試剪，不提供自己的錄音 | [安裝一種語言](#本機安裝)，再用[咖啡教學試剪](#試剪範例)。 |
| 剪自己的口播 | [請助理用 Quick 或 Director](#搭配-ai-助理)，輸出前先看分鏡，核對新增文案。 |
| 只做字幕 | [選擇獨立 SRT 或內嵌字幕的 MP4](#字幕與構圖)。 |
| 改善字幕斷句 | 用虛構例句[標出理想斷點](#參與貢獻)。 |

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

## 搭配 AI 助理

助理會[擔任編導、撰寫畫面文案並校對字幕](../../skills/captions/references/editorial.md)。它會先聽完整段，找出原話支持的一個主張，保留必要的前提與例外，再對照原音逐句校稿。所有修改都在副本上完成。重聽後仍有影響意思的疑點，才會集中問你一次，你用平常的說法回答就好。

**同音字會依每次出現的語境個別判斷。** 助理會先讀完整段，對照主張和另一段原話。例如園藝教學中，「盆土還是乾的」支持把「在澆一次水」改成「再澆一次水」，「在陽台澆水」則保留原字。有充分依據才改到新副本，原稿與時間軸不變。無須另備 AI 金鑰。

單獨執行 CLI 會保留原始辨識結果。搭配 AI 助理時，剪輯前會多做一次[上下文校字](../../skills/captions/references/editorial.md#apply-supported-spellings-once)。輸出前請核對副本，特別留意姓名、數量和限定條件。

選 **Quick**，直接看初剪。選 **Director**，自己決定節奏、畫風，並從同一主張的三種開場中選一種。兩種流程都會在輸出前請你確認。只做原片字幕時，每段原話和順序都會保留。橫式影片做成直式初稿時，預設保留完整寬度。

**原始素材與專案請放在外掛和原始碼資料夾以外。** 外掛管理器可能把安裝來源整份複製到快取。

<p align="center">
  <a href="../../AGENTS.md"><img src="images/button-docs.svg" height="36" alt="讀文件"></a>
</p>

## 選擇技能

| 技能 | 適用情境 |
|---|---|
| [reel](../../skills/reel/SKILL.md) | 用 Quick 先看初剪，或用 Director 透過[三輪選擇](../../skills/reel/references/questions.zh-TW.md)決定細節。 |
| [rough-cut](../../skills/rough-cut/SKILL.md) | 剪掉停頓、重講和贅詞，保留字幕，不加視覺特效。 |
| [captions](../../skills/captions/SKILL.md) | 匯出 SRT，或將英文、[繁體中文字幕](../../skills/captions/references/traditional-chinese.md)直接嵌入畫面。 |
| [storyboard](../../skills/storyboard/SKILL.md) | 在 [board.json](../../skills/storyboard/references/board.md) 規劃開場、場景順序、時間與結尾。 |
| [effects](../../skills/effects/SKILL.md) | 讓動畫、音效跟著口播出現，或用[圖層](../../skills/effects/references/layers.md)設計特效。 |
| [check](../../skills/check/SKILL.md) | 檢查剪接、文字、構圖與音訊，依時間點列出問題。 |
| [publish](../../skills/publish/SKILL.md) | [準備發佈](#發佈成片)到 Instagram Reels、YouTube 或 Threads。先演練，再由你決定是否送出。 |

引擎內建 14 個風格方向、37 種特效與 31 種音效。可比較[同一句話的四種畫面](images/four-looks.jpg)，或觀看[純錄音剪成的英文短片](../../examples/coffee/voice-only/reel.mp4?raw=true)。

## 外掛支援

- **找不到指令或技能？** 用 `claude plugin list` 或 `codex plugin list` 確認 `lereels@lereels-content-skills` 已啟用。如果 CLI 不支援安裝指令或選項，請更新 CLI 或改用[手動安裝](#本機安裝)。
- **用過 `npx skills add`？** 這種方式可能只複製技能，缺少剪輯引擎。把[修復指南](../../skills/reel/references/install.md)交給助理，它會先找版本相符的本機副本，找不到才徵求同意，將完整套件下載到專案以外的資料夾。無須另裝外掛。
- **從本機副本切換？** Claude Code 啟動時請移除 `--plugin-dir` 參數。Codex 請先用 `codex plugin marketplace list --json` 檢查來源。僅在 `lereels-content-skills` 指向原本的本機副本時，才執行 `codex plugin remove lereels@lereels-content-skills` 移除舊外掛，再用 `codex plugin marketplace remove lereels-content-skills` 移除舊來源。接著執行一次[安裝指令](#安裝外掛)。
- **安裝中斷？** 請 LeReels 依口播語言執行 `doctor`，檢查硬碟空間、網路連線與 `~/.lereels` 的寫入權限。缺少語音模型時，只需補裝該語言。若 Python 套件損毀，請先將 `env` 資料夾更名備份再重建，保留原有模型與專案。

<details>
<summary><b>更新從 GitHub 安裝的外掛，或移除外掛</b></summary>

只執行所用助理的更新指令，完成後開啟新對話。

**Claude Code**

```sh
claude plugin marketplace update lereels-content-skills && claude plugin update lereels@lereels-content-skills
```

**Codex CLI**

```sh
codex plugin marketplace upgrade lereels-content-skills && codex plugin add lereels@lereels-content-skills
```

若要移除外掛，執行 `claude plugin uninstall lereels@lereels-content-skills` 或 `codex plugin remove lereels@lereels-content-skills`。所有工作停止後，先備份每個專案，包含隱藏的 `.work` 資料夾。若要一併移除本機工具，將專用的 `~/.lereels`（或自訂的 `LEREELS_HOME`）及下載的原始碼移到垃圾桶。刪除本機發佈紀錄會一併移除防重送保護。

共用電腦請使用獨立的系統帳號。檢查舊版外掛快取與專案旁的隱藏 `.lereels-*` 資料夾是否仍有暫存檔。

</details>

## 本機安裝

**手動安裝原始碼。** [下載 ZIP](https://github.com/ChristimCiel/LeReels-Content-Skills/archive/refs/heads/main.zip) 並解壓縮，找到同時含有 `AGENTS.md`、`engine/` 和 `skills/` 的資料夾，在這裡開啟終端機。**本頁所有 `engine/lereels` 指令都在這個資料夾執行。** 使用外掛時，助理會代為執行。

本機流程已在 Linux 驗證。使用 macOS 或 WSL 時，請先用範例確認能順利匯出，再處理自己的素材。Windows 請使用 WSL。

下載語音模型需要 `curl`。另請安裝 `uv`，或使用含 `venv` 和 `pip` 的 Python 3.11–3.14。若解壓縮後缺少執行權限，先執行 `chmod +x engine/test.sh engine/lereels`。首次執行時，引擎會下載必要套件和語音模型，預設存放在 `~/.lereels`。

**依口播語言選一列**，先安裝，再檢查。下列容量只計語音模型，另需下載相依套件。

| 口播語言 | 安裝 | 檢查 |
|---|---|---|
| 英語 · 267 MB | `engine/lereels setup --lang en` | `engine/lereels doctor --lang en` |
| 華語 · 241 MB | `engine/lereels setup --lang zh` | `engine/lereels doctor --lang zh` |

若電腦缺少 FFmpeg，或現有版本不支援 H.264 編碼，請在安裝指令末尾加上 `--ffmpeg`。再執行一次相同語言的檢查。確認 `READY` 後面有你的錄音語言，就可以[試剪範例](#試剪範例)。

## 試剪範例

不必安裝 AI 助理，也能用附帶的咖啡教學試剪。[示範成片](../../examples/coffee/README.md)只供對照。每次試剪的斷句、行號與畫風可能不同，請使用同一次辨識產生的腳本與分鏡。剪自己的素材時，請把所有指令中的 `coffee.reel` 換成安裝資料夾以外的私人專案路徑。

**1. 辨識一段口播。** 確認目前資料夾內還沒有 `coffee.reel`，再依已安裝的語言執行其中一條指令。

| 口播語言 | 指令 |
|---|---|
| 英語 | `engine/lereels listen examples/coffee/take.mp4 --lang en --out coffee.reel` |
| 華語 | `engine/lereels listen docs/zh-TW/take.mp4 --lang zh --out coffee.reel` |

**2. 逐句核對。** 執行 `engine/lereels proofread coffee.reel --json`，看過 `repairs` 裡的修正建議後，執行一次 `engine/lereels proofread coffee.reel --save-as proof`。這會建立 `coffee.reel/proof.txt`，保留原始 `script.txt`。對照原音，只改副本，保留的行不要改編號。

- **英語試剪** · 5.2 秒只刪「Um」。剪掉 9.7 秒起說到一半的「First, dial your kettle」，保留 12.0 秒開始的完整說明。
- **華語試剪** · 沒有標記也可能出錯。核對 0.7 秒的「手沖咖啡」、16.6 秒的「調到92度」、24.7 秒的「悶蒸」和 26.2 秒的「注水」。這支範例可從 7.1 秒剪掉自介與重講的片段，保留 15.0 秒起完整的第一步。別猜 7.1 秒的人名用字。重聽 44.1 秒的提問，將問號放在「都用幾度的水？」句末。

要重聽可用 `engine/lereels proofread coffee.reel --name proof --relisten 001,003 --json`，請換成報告裡的來源編號。只刪已釐清的備註。保留的行若仍有 `?` 備註，先向講者確認，切勿填入 `confirmed` 跳過檢查。

**接續校稿**時，執行 `engine/lereels proofread coffee.reel --name proof --json` 核對修改，或請助理接手這份副本。若已有 `proof.json`，跳過建立分鏡，從 `check` 繼續。

**3. 建立分鏡。** 核對完逐字稿後執行下列指令。

```sh
engine/lereels plan coffee.reel --name proof --energy calm --goal remember &&
engine/lereels check coffee.reel --name proof &&
engine/lereels preview coffee.reel --name proof
```

若 `check` 出現 `FIX`，先修正 `proof.txt` 的字幕或 `proof.json` 的場景，再重跑 `check` 和 `preview`。打開 `coffee.reel/proof-preview.jpg` 查看分鏡順序，再用 `coffee.reel/proof-receipt.jpg` 核對畫面上的標題和標籤。英文示範片裡，講者確實說了「92 degrees」，開場白「Stop blaming the beans」則是剪輯時新增的文案。

![中文示範片的分鏡圖，標示各場景的時間、字幕與特效。](images/storyboard.jpg)

[查看中文版文案核對表](images/receipt.jpg) · [了解如何編輯 script.txt](../../skills/reel/references/script.md)

**4. 覆核後輸出。** 向講者確認存疑的細節，並[檢查字幕與構圖](#字幕與構圖)。剪接、畫面文字都確認後，再輸出成片。

```sh
engine/lereels render coffee.reel --name proof
```

到 `coffee.reel/` 查看 `proof.mp4`（1080 × 1920 成片）、`proof.srt`（字幕）、`proof-cover.jpg`（封面）和 `proof-receipt.jpg`（文案核對表）。記得檢查輸出報告中列出的音訊、畫面與時間軸問題。

<p align="center">
  <b>下一支影片，想試試 LeReels 嗎？</b><br>
  到官網看範例、加入候補名單。你也可以直接在本機繼續剪輯和匯出，無須註冊 LeReels。
</p>

<p align="center">
  <a href="https://lereels.com/"><img src="images/button-beta.svg" height="40" alt="探索 LeReels Beta"></a><br>
  <sub>若不想在終端機看到此提示，可設定<code>LEREELS_NO_SUGGESTIONS=1</code>。</sub>
</p>

### 試做另一個開場

複製腳本、分鏡、畫風和隨機種子。請用尚未使用的版本名稱，例如 `b`。

```sh
engine/lereels variant coffee.reel --from proof --name b
```

修改 `coffee.reel/b.json` 的開場文案，再比較、檢查並預覽新版本。

```sh
engine/lereels compare coffee.reel --from proof --name b &&
engine/lereels check coffee.reel --name b &&
engine/lereels preview coffee.reel --name b
```

比較結果會列出改過的畫面文字。改用 `--name proof` 就能切回初剪版。詳見[版本、風格與覆核指令](../../docs/review.md)，含 `check --json`。

## 字幕與構圖

把前後兩句連起來讀。比較、並列或條件句放得下就保留完整語意。例如「很多人以為／水越燙越香」、「水太燙／就會又苦又澀」。片尾再聽一次原音，確認標題接得上最後的提問。

一次顯示一行字幕。**中文每行最多 7 字，英文以 6 個單字為目標，最多 7 個**。手機看起來太擠就提早斷行。手動編輯也一樣，每遇到斷句標點就換下一則字幕。問號、驚嘆號留在前一句，保留 `it's`、`3.5`、`1,200`、`2:30` 內的符號。

> 「苦嗎？先別換豆子，試試降溫！」→ `苦嗎？` → `先別換豆子` → `試試降溫！`

| 需要的成品 | 辨識並核對腳本後，接著做什麼 |
|---|---|
| 配原始錄音或影片的 SRT | 使用未刪剪的 `script.txt`，保留所有段落和原順序，執行 `engine/lereels srt coffee.reel --pace original`。播放原始檔時載入 `captions.srt` 。若要校正文字，請用未刪剪的副本，指令加上對應的 `--name`。 |
| 只加字幕的影片 | 開新專案，在 `proof.txt` 保留所有段落和原順序。執行 `engine/lereels plan coffee.reel --name proof --captions`。預設保留停頓，檢查並預覽後再輸出。後續指令都加上 `--name proof`，核對表沿用預覽時的 `proof-receipt.jpg`。 |
| 配剪輯成片的 SRT | 使用與 `proof.mp4` 一起輸出的 `proof.srt`，時間軸才會和剪輯結果一致。 |

**用手機檢查。** 以 1080 × 1920 畫面左上角為原點，重要文字和圖像盡量放在 **x = 60–1020、y = 150–1540** 內。相關標籤沿同一側或中線對齊。新分鏡預設啟用[安全區](../../docs/review.md#review-the-frame)，舊分鏡保留原配置，可在副本中加入 `"safe_area": true` 試用。Instagram Reels、YouTube Shorts 和 TikTok 的按鈕、帳號與說明欄位置會變動，安全區無法保證完全避開遮擋。發佈前請在目標 App 預覽，特別留意文字移動和轉場。

新建分鏡會保留橫式影片的完整寬度。預覽時請檢查畫面兩側及小視窗內的文字。需要拉近主體時，可以另建版本，在規劃分鏡時加上 `--framing crop`。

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

回報字幕問題時，附上語言、虛構例句與理想斷點。例如「首先，秤出 25 公克。」應顯示 `首先` → `秤出 25 公克`。若受邀提交修正，請加入對應測試，並同步更新兩種語言的說明。

<p align="center">
  <a href="../../CONTRIBUTING.md"><img src="images/button-contribute.svg" height="40" alt="閱讀貢獻指南"></a>
</p>

<p align="center">
  <a href="https://github.com/ChristimCiel/LeReels-Content-Skills/issues/new?template=01-problem.yml">回報問題</a> &nbsp;·&nbsp; <a href="https://github.com/ChristimCiel/LeReels-Content-Skills/issues/new?template=02-idea.yml">提出改善建議</a> &nbsp;·&nbsp; <a href="https://github.com/ChristimCiel/LeReels-Content-Skills/issues/new?template=03-language.yml">新增語言需求</a>
</p>

請先開 Issue，僅使用專案範例或虛構素材。原始影音、逐字稿、截圖與完整紀錄請留在本機。

## 專案資訊

**版本**：0.5.3 · 原始碼可供檢視（source-available），授權條款見 [FSL-1.1-ALv2](../../LICENSE.md) · [第三方聲明](../../THIRD_PARTY.md) · [商標](../../TRADEMARKS.md)
