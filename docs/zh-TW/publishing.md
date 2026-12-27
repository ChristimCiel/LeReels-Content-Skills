<p align="center">
  <img src="../../.claude-plugin/icon.png" width="64" alt="LeReels">
</p>

# 把成片發佈到社群平台

[回到 LeReels](README.md) · [English](../publishing.md) · **繁體中文**

**第一次發片，建議直接用平台 App。** 已有開發者權限的人，也可以使用下方的 API 流程。兩種方式都請先看完最終 MP4。剪輯完成後不會自動發文。

## 直接用 App 發佈

可以先請助理準備文案，例如「請根據已核對的手沖咖啡腳本，分別寫三篇貼文。保留水溫 92 度的重點，列出各平台的受眾設定，先不要發佈。」

| 平台 | 自己操作的步驟 | 送出前確認 |
|---|---|---|
| Instagram | 建立 Reel，選取 MP4 和封面。 | 帳號、裁切、說明文字、是否同步到動態消息及 AI 標示。 |
| YouTube | 在 [YouTube Studio](https://studio.youtube.com/) 選「建立」→「上傳影片」，選取 MP4。 | 頻道、標題、說明、兒童觀眾設定、變造內容與公開範圍。第一次建議選私人。 |
| Threads | 切到正確帳號，建立貼文並附上 MP4。 | 播放附件，核對文字、受眾、回覆權限和 AI 標示。 |

需要指定封面、預約發佈或其他進階設定，請使用平台原生功能。沒有開發者帳號，或無法安全地提供影片網址，也可以在這一步完成。全程不必交出 API 憑證。

## 先在本機檢查

[完成安裝](README.md#本機安裝)後，從專案根目錄執行。第一次啟動可能需要下載套件。下列檢查不會連到社群平台。內附影片只供練習。

```sh
engine/lereels publish examples/coffee/reel.mp4 --platform instagram
engine/lereels publish examples/coffee/reel.mp4 --platform threads --rehearse
engine/lereels publish examples/coffee/reel.mp4 --platform youtube --rehearse
```

省略影片路徑會顯示設定說明。加上 `--rehearse` 可演練文案與設定，不會要求授權或上傳。這項檢查以 LeReels 輸出的單一影像、單一音軌 MP4 為主，無法保證每種編碼細節和平台最終審核結果。

### 為 Instagram 或 Threads 準備副本

檢查若提示需要調整，將 `final.mp4` 換成自己的成片，另取尚未使用的檔名。輸出資料夾需要支援 hard link。

```sh
engine/lereels publish final.mp4 --platform instagram --prepare ready.mp4
engine/lereels publish ready.mp4 --platform threads
```

工具會保留原檔，直接複製影像串流，將影片標頭移至檔案前端，移除剪輯清單，並把聲音轉為 128 kbps 的立體聲 AAC。請重播副本，檢查聲畫同步。兩平台限制不同，要分別檢查。

使用 API 時，**請自行提供可直接讀取這份影片的 HTTPS 網址**。Meta 必須能免登入下載。工具不提供儲存空間。拿到連結的人可能看得到影片，請用自己可控、有效期足以涵蓋處理時間的短效連結，並用無痕視窗核對。分享頁面、本機路徑、需要登入或 Cookie 的網址都不適用。工具只檢查本機檔案和網址格式，無法比對遠端內容。無法確認時請改用 App。

## 每次只連一個帳號

**請自己在私人終端機操作。** 憑證、影片連結、授權碼都不要放進對話、指令參數、截圖、紀錄、專案或 Issue。工具只在隱藏輸入欄詢問該平台的使用者 access token，不需要密碼、app secret、refresh token 或 API key。輸入後會送到所選平台查詢身分，僅供這次操作使用。若不慎外洩，請到平台撤銷並重新授權。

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

1. 依序填寫貼文和設定。說明或貼文可用 `\n` 換行。私人連結不要寫在文案裡。Meta 影片連結只輸入隱藏欄位。
2. 在隱藏欄位輸入對應平台的 token，核對實際帳號、文字、檔案與受眾。Meta 需自行打開連結確認影片，再貼一次同一網址。確認有影片、人物肖像與音樂的使用權。
3. 全部正確才輸入畫面當次顯示的 **PUBLISH 加數字**。最後一題直接按 Enter 會取消。Ctrl+C 可停止程式，已送出的請求無法藉此撤回。
4. 到指定帳號確認貼文 ID 和實際結果。Meta 可能需要數分鐘處理，YouTube 接受檔案後也可能仍在處理。確認平台已讀取完畢，再移除暫時開放的影片連結。

### 遇到問題

| 狀況 | 處理方式 |
|---|---|
| 帳號不符、權限不足或 token 過期 | 先停下，重新選帳號並授權，再只做身分檢查。 |
| 影片遭拒 | 檢查檔案與連結有效期。無法提供安全連結時用 App。 |
| 逾時、平台限流、斷線或結果不明 | 先查看目標平台，避免重複發文。工具不自動重送或保留工作階段。其他平台成功的貼文不必重發。 |
| 沒有私人終端機 | 請使用官方 App，不要把機密資料交給助理代發。 |
