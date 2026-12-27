<p align="center">
  <img src="../../.claude-plugin/icon.png" width="64" alt="LeReels">
</p>

# 把成片發佈到社群平台

[剪輯檢查指南（英文）](../review.md) · [English](../publishing.md) · **繁體中文**

**第一次發片，建議直接用平台 App。** 已有開發者權限的人，也可以使用下方的 API 流程。兩種方式都請先看完最終 MP4。剪輯完成後不會自動發文。

## 直接用 App 發佈

可以先請助理準備文案，例如「請根據已核對的手沖咖啡腳本，分別寫三篇貼文。保留水溫 92 度的重點，列出各平台的受眾設定，先不要發佈。」

| 平台 | 自己操作的步驟 | 送出前確認 |
|---|---|---|
| Instagram | 建立 Reel，選取 MP4 和封面。 | 帳號、裁切、說明文字、是否同步到動態消息及 AI 標示。 |
| YouTube | 在 [YouTube Studio](https://studio.youtube.com/) 選「建立」→「上傳影片」，選取 MP4。 | 頻道、標題、說明、兒童觀眾設定、變造內容與公開範圍。第一次建議選私人。 |
| Threads | 切到正確帳號，建立貼文並附上 MP4。 | 播放附件，核對文字、受眾、回覆權限和 AI 標示。 |

需要指定封面、預約發佈或其他進階設定，請使用平台原生功能。沒有開發者帳號，或無法安全地提供 Meta 所需的影片網址，也可以在這一步完成。全程不必交出 API 憑證。

## 先在本機檢查

請在含有 `engine/` 的資料夾執行。第一次啟動可能需要下載套件。取得同意並完成安裝後，執行 `engine/lereels doctor --lang zh`，英語請改用 `en`。下列檢查不會連到社群平台。

**完整下載版**附的影片只供練習。**外掛副本**不含示範影片，請把下方指令中的 `examples/coffee/reel.mp4` 換成有權使用的本機 MP4 路徑，加上引號。影片放在外掛資料夾以外。只想看設定說明時，省略檔案路徑與 `--rehearse`。

一次選一行演練。以 Instagram 為例，輸入文案後，另起一行輸入 `/end`。等提示出現，再分別回答是否分享到動態消息、是否加上 AI 揭露標籤。看到「演練結束。未登入、未傳送、未儲存貼文。」就完成了。只查檔案時，移除 `--rehearse`。

```sh
engine/lereels publish examples/coffee/reel.mp4 --platform instagram --rehearse --lang zh
engine/lereels publish examples/coffee/reel.mp4 --platform threads --rehearse --lang zh
engine/lereels publish examples/coffee/reel.mp4 --platform youtube --rehearse --lang zh
```

省略影片路徑可查看設定說明。加上 `--rehearse` 可離線演練文案與設定，不需要憑證，不會上傳或儲存草稿。離線設定、預檢及演練可加 `--lang zh` 顯示繁體中文提示。帳號確認、正式發佈與中斷復原使用英文。

- **每個文字欄位**都要另起一行輸入 `/end` 才算完成。這行是保留指令。多行貼文可直接貼上，也可先輸入 `/paste`。單行貼文或說明可用 `\n` 換行。YouTube 標題限一行，下一行輸入 `/end`，接著填寫說明，再另起一行輸入 `/end`。選填欄位可直接輸入 `/end` 略過。看到設定提示後再作答。
- 工具會用 UTF-8 位元組數保守估算 Threads 貼文中的 emoji 和部分符號。估算值超過 500 時，請縮短貼文。
- 本機預檢針對單一影像、單一音軌的 MP4，無法保證平台收件。出現 **PREPARE COPY** 就要先製作副本才能用 API 發佈。一般預檢或演練即使需要副本，仍可能回傳 0。兩者都可加上 `--require-ready`，需要副本時會在演練提問前停止並回傳 3。

### 為 Instagram 或 Threads 準備副本

檢查若提示需要調整，將 `final.mp4` 換成自己的成片，另取尚未使用的檔名。輸出資料夾需要支援 hard link。

```sh
engine/lereels publish final.mp4 --platform instagram --prepare ready.mp4
engine/lereels publish ready.mp4 --platform threads --require-ready
```

工具會保留原檔，直接複製影像串流，將影片標頭移至檔案前端，移除剪輯清單，並把聲音轉為 128 kbps 的立體聲 AAC。請重播副本，檢查聲畫同步。兩平台限制不同，要分別檢查。

**只有透過 Instagram 或 Threads API 發佈時**，才需要自行存放已核准的影片副本。請用公開網域的短效 HTTPS 直連網址，確保無須重新導向、Cookie 或登入，即可多次下載完全相同的檔案。分享頁面或一次性連結都不適用。任何取得網址的人都可能看見影片。處理期間請保持連結有效，並鎖定檔案版本。無法安全提供時，請用 App。

## 每次只連一個帳號

**請在私人互動式終端機操作，關閉錄製功能，不使用管線或重新導向。** `--check-account`、`--live` 和 `--resolve` 都只限本人執行。請勿把憑證或影片連結交給助理。Token、授權碼與私人網址都不要放進對話、貼文、指令參數、截圖、紀錄、專案或 Issue。

**該用哪種憑證？** 請只在隱藏欄位輸入對應平台的使用者 access token。工具會將它送到該平台確認身分，僅供這次操作使用。請勿輸入密碼、app secret、refresh token 或 API key。若有外洩，立即到平台撤銷。

### Instagram Reels

1. 使用專業帳號，設定 [Instagram API with Instagram Login](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login/get-started)。在 Meta 應用程式後台選 Instagram → API setup with Instagram business login。
2. 連結要使用的帳號，授予 `instagram_business_basic` 和 `instagram_business_content_publish`。按該帳號旁的 **Generate token**，取得 Instagram 使用者 token。
3. 核對回傳的帳號名稱和 ID，查看 [Reel 格式要求](https://developers.facebook.com/documentation/instagram-platform/instagram-graph-api/reference/ig-user/media)，確認說明、Feed 及 AI 標示。不勾選 Feed 仍會發佈 Reel。

### YouTube

1. 在自己的專案啟用 YouTube Data API v3，設定 [Google OAuth](https://developers.google.com/youtube/data/guides/authentication)，選定頻道。只申請辨識頻道的 `https://www.googleapis.com/auth/youtube.readonly` 和上傳影片的 `https://www.googleapis.com/auth/youtube.upload`。
2. 若用自己的 Web OAuth 用戶端測試，從 [Google OAuth Playground](https://developers.google.com/oauthplayground/) 設定頁取得完整 redirect URI 並登記。僅在 Google 頁面選擇自己的 OAuth 憑證，保留 Google 預設端點和 Online 存取，選取上述兩項權限。完成授權和授權碼交換，本機僅輸入 **access token**。沒有 OAuth 用戶端可直接用 Studio。
3. 核對頻道、標題、影片說明、公開範圍、是否以兒童為觀眾，以及是否需標示逼真的變造或合成內容。公開範圍直接按 Enter 預設為 **private**，不通知訂閱者。[YouTube 收到的是本機 MP4](https://developers.google.com/youtube/data/reference/rest/v3/videos/insert)。請預留一份影片的暫存空間。上傳後到 Studio 確認處理結果、實際公開範圍和 Shorts 分類。

### Threads

1. 在 Meta 建立含 [Threads 使用案例](https://developers.facebook.com/documentation/threads/get-started)的應用程式。使用測試角色時，加入 Threads tester，再由目標帳號接受邀請。
2. 透過 [Threads 授權視窗與 token 交換流程](https://developers.facebook.com/documentation/threads/get-started/get-access-tokens-and-permissions)取得 `threads_basic` 和 `threads_content_publish` 權限。請用 **Threads 使用者 token**，Instagram 的 token 無法替代。
3. 核對個人檔案與[影片貼文設定](https://developers.facebook.com/documentation/threads/posts)。確認貼文文字和 AI 標示，發文適用該帳號的受眾設定。若需其他控制，請用 App。

### 只確認帳號

只執行所需平台的那一行。平台會收到 token 以查詢帳號。這一步不會發文，也無法證明帳號已有發佈權限。

```sh
engine/lereels publish --platform instagram --check-account
engine/lereels publish --platform youtube --check-account
engine/lereels publish --platform threads --check-account
```

## 送出一篇已確認的貼文

以下指令會進入**正式發佈**流程。請自己在私人終端機執行所選平台的那一行，使用自己的成片。請勿讓助理代為執行，也不要拿內附範例發佈。

```sh
engine/lereels publish ready.mp4 --platform instagram --live
engine/lereels publish final.mp4 --platform youtube --live
engine/lereels publish ready.mp4 --platform threads --live
```

1. 輸入文案與設定。使用 Meta 時，在隱藏欄位輸入一次影片直連網址。平台 token 另有專用隱藏欄位。
2. 核對實際帳號、檔案、貼文、受眾和揭露設定。Meta 依帳號的受眾設定發佈，不會存成私人草稿。確認影片、肖像與音樂等權利無虞後，才照畫面輸入當次的 **PUBLISH 加六位數字**。這一步直接按 Enter 即取消。
3. 只有 Meta 流程會在上述確認後，立即透過 HTTPS GET 下載完整影片，比對位元組數及 SHA-256。與本機核准檔一致才會把網址送給 Meta。Meta 會另外下載，若比對後換檔，平台仍可能收到不同內容。YouTube 收到的是本機 MP4 的暫存副本。
4. 到 App 或 Studio 核對貼文、公開範圍和處理進度。等 Meta 讀取完畢，再移除暫時開放的連結。Ctrl+C 無法撤回已送出的請求。

## 中斷後怎麼處理

**工具不會自動重送。** 假設 Instagram 和 YouTube 都已成功，只有 Threads 逾時，保留前兩者，先查當時用於 Threads 的檔案。

```sh
engine/lereels publish ready.mp4 --status
```

這項離線查詢會列出各平台的本機紀錄，原檔與不同副本要分開查。防重送紀錄位於 `$LEREELS_HOME/publishing`，預設是 `~/.lereels/publishing`。只保存平台、檔案指紋、帳號指紋及結果，不保存原始 ID、名稱、路徑、文案、token 或網址。換檔案、裝置或儲存目錄後，可能查不到相符紀錄。

- `accepted` 會阻止同一平台、帳號和檔案重送。請到 App 確認實際公開範圍。
- `unknown` 也會阻止重送。請先親自到同一帳號或 Studio 查看，包含處理中和私人影片。仍無法確定就先等。
- 查明 `unknown` 的實際結果後，請本人針對該平台和檔案執行下列指令。`--resolve` 會連到平台確認是同一帳號，只更新本機紀錄，不會發文。

```sh
engine/lereels publish ready.mp4 --platform threads --resolve
```

找到貼文或上傳紀錄就輸入 `PRESENT`，標記為 `accepted`。只有確定不存在時，才輸入 `VERIFIED ABSENT`，標記為 `cleared`。再次送出仍須重新核准。直接按 Enter 會維持封鎖。

### 遇到問題

| 狀況 | 處理方式 |
|---|---|
| 帳號不符、token 過期或權限不足 | 先停下，重新選帳號並授權，再只做身分檢查。視情況檢查 YouTube API 配額或 Threads 測試邀請。 |
| 影片讀取失敗或內容不符 | 核對指定副本、連結有效期和直接下載權限。請勿換成其他版本。 |
| 逾時、平台限流、斷線或另有操作進行中 | 等目前操作結束，先查本機狀態和該平台帳號，再判斷是否需要更新紀錄。 |
| 沒有私人終端機 | 請用平台 App。 |
