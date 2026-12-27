# LeReels Content Skills

[English](../../README.md) · [![版本 0.3.1](https://img.shields.io/badge/version-0.3.1-6d4aff)](../../CHANGELOG.md)

把單人口播影片或錄音剪成直式短影音。六個技能引導 AI 助理安排剪輯流程，本機引擎負責語音辨識、剪接、字幕、特效與輸出。也可以直接在終端機[試剪範例](#試剪範例)。

<p align="center">
  <img src="images/demo.gif" width="560" alt="左邊是手沖咖啡的原始口播，右邊是剪輯後的畫面。講者說到水溫時，溫度計升到 92 度。">
</p>

[原始口播 · 48 秒](take.mp4?raw=true) · [有聲成片 · 36 秒](reel.mp4?raw=true)

## 本機安裝

解壓縮下載的檔案，找到同時含有 `AGENTS.md`、`engine/` 和 `skills/` 的資料夾。請在這個資料夾開啟終端機，執行下方所有指令。Windows 請使用 WSL。

請先安裝 `uv`，或使用含 `venv` 和 `pip` 的 Python 3.11–3.14。若解壓縮後缺少執行權限，先執行 `chmod +x engine/lereels engine/test.sh`。首次執行時，引擎會下載必要套件和語音模型，預設存放在 `~/.lereels`。

```sh
engine/lereels setup --lang en
engine/lereels doctor
```

下方的指令範例使用英文素材。要處理國語錄音，請執行 `engine/lereels setup --lang zh`。若電腦缺少 FFmpeg，或現有版本不支援 H.264 編碼，請在安裝指令末尾加上 `--ffmpeg`。再執行一次 `engine/lereels doctor`，確認結果顯示 `READY`，且已安裝所需語言的模型。

### 搭配 AI 助理

在這個資料夾請助理先讀取 [AGENTS.md](../../AGENTS.md)。用 Claude Code 時，執行 `claude --plugin-dir .` 就能在這次對話載入本機外掛。用 Codex 時，執行以下指令一次，再開啟新對話。

```sh
codex plugin marketplace add .
codex plugin add lereels@lereels-content-skills
```

提供助理可讀取的 MP4、MOV、M4A、MP3 或 WAV 檔案路徑。橫式影片會以講者臉部為中心裁成直式。

> 先讀 AGENTS.md，用 reel 技能把 my-take.mp4 剪成直式短影音。保留自然的說話節奏。輸出前先給我看分鏡，標出所有我沒說過的文案。

先決定節奏、語氣與影片目標，再挑開場白和畫面風格。核對人名、數字與新增文案後，再同意輸出。

**隱私** · 語音辨識和影片輸出都在本機進行。AI 應用程式可能會把逐字稿、預覽畫面或上傳的影音檔傳給服務供應商。處理敏感素材時，請直接使用本機指令，避免把這些檔案放進對話。

## 選擇技能

| 技能 | 適用情境 |
|---|---|
| [reel](../../skills/reel/SKILL.md) | 透過[三輪選擇](../../skills/reel/references/questions.zh-TW.md)，從原始錄音或影片一路剪到成片。 |
| [rough-cut](../../skills/rough-cut/SKILL.md) | 剪掉停頓、重講和贅詞，保留字幕，不加視覺特效。 |
| [captions](../../skills/captions/SKILL.md) | 匯出 SRT，或將英文、[繁體中文字幕](../../skills/captions/references/traditional-chinese.md)直接嵌入畫面。 |
| [storyboard](../../skills/storyboard/SKILL.md) | 在 [board.json](../../skills/storyboard/references/board.md) 規劃開場、場景順序、時間與結尾。 |
| [effects](../../skills/effects/SKILL.md) | 讓動畫、音效跟著口播出現，或用[圖層](../../skills/effects/references/layers.md)設計特效。 |
| [check](../../skills/check/SKILL.md) | 檢查剪接、文字、構圖與音訊，依時間點列出問題。 |

引擎內建 14 個風格方向、37 種特效與 31 種音效。可比較[同一句話的四種畫面](images/four-looks.jpg)，或觀看[純錄音剪成的英文短片](../../examples/coffee/voice-only/reel.mp4?raw=true)。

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

同一份素材要剪多個版本時，用 `--out` 為每個版本指定不同的專案資料夾，後續指令也要改用對應路徑。咖啡範例的剪輯檔只適用於該段錄音。

## 專案資訊

**版本**：0.3.1 · 原始碼可供檢視（source-available），授權條款見 [FSL-1.1-ALv2](../../LICENSE.md) · [第三方聲明](../../THIRD_PARTY.md) · [商標](../../TRADEMARKS.md)
