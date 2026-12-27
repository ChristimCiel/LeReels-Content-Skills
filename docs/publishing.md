<p align="center">
  <img src="../.claude-plugin/icon.png" width="64" alt="LeReels">
</p>

# Publish your finished video

[Back to LeReels](../README.md) · **English** · [繁體中文](zh-TW/publishing.md)

**Start in the app if you just want to share a video.** The optional API route below is for creators with their own developer access. Both start with an MP4 you have watched and approved. Exporting does not post it.

## Share in the app

Ask your assistant to help with the copy. For example, “Write three separate posts from my approved coffee script. Keep the 92 degree tip, show me the audience settings and stop before sending.”

| Where | What to do yourself | Review before you send |
|---|---|---|
| Instagram | Start a Reel, select the MP4 and choose a cover. | Check profile, crop, caption, Feed placement and AI disclosure. |
| YouTube | Open [YouTube Studio](https://studio.youtube.com/), choose Create → Upload videos, then select the MP4. | Check channel, title, description, audience, altered content and visibility. Start private. |
| Threads | Start a post on the intended profile, attach the MP4 and add the text. | Play the attachment. Check audience, replies and AI label. |

Use the app for custom covers, scheduling where available or other settings outside this guide. If you have no developer access or cannot share a video link safely, stop here. No API credentials are needed.

## Check the file locally

After [installation](../README.md#set-it-up), run from the repository root. First launch may install dependencies. These checks make no platform requests. Use the included example for practice only.

```sh
engine/lereels publish examples/coffee/reel.mp4 --platform instagram
engine/lereels publish examples/coffee/reel.mp4 --platform threads --rehearse
engine/lereels publish examples/coffee/reel.mp4 --platform youtube --rehearse
```

Omit the file to see setup instructions. Use `--rehearse` to practice the questions without credentials or uploads. The tool shows a summary, including account-independent settings. It never schedules a post. The check targets finished LeReels MP4s with one video and one audio track. It cannot certify every encoding detail or whether the platform will accept a file.

### Prepare a copy for Instagram or Threads

When prompted, replace `final.mp4` with the approved export and choose a new output name. The folder must support hard links.

```sh
engine/lereels publish final.mp4 --platform instagram --prepare ready.mp4
engine/lereels publish ready.mp4 --platform threads
```

This keeps the original, copies the video stream, moves the header forward, removes edit lists and encodes stereo AAC at 128 kbps. Play the copy again to check timing. Check it against each chosen platform. Instagram and Threads have different limits.

For the API route, **you must supply a direct HTTPS link** to that exact file, accessible without login. The tool provides no storage. Anyone with the link may be able to read the video. Use a short-lived URL you control that stays valid throughout processing. Verify it in a private window. A sharing page, local file path or a link that needs cookies will not work. The tool checks the local file and link syntax only. Meta retrieves the remote content, which can differ from your local file. If you cannot verify it, use the app.

## Connect one account

**Use your own private terminal.** Do not put credentials, video links or authorization codes into chat, command arguments, screenshots, logs, project files or issues. The tool asks for a user access token with hidden input. It never asks for a password, app secret, refresh token or API key. It sends the token to the selected provider to identify your account and keeps it only for that run. Use the correct token for each platform. Revoke exposed credentials at the provider.

### Instagram Reels

1. Use a professional account and [Instagram API with Instagram Login](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login/get-started). In your Meta app, select Instagram → API setup with Instagram business login.
2. Connect the intended account. Grant `instagram_business_basic` and `instagram_business_content_publish`. Choose **Generate token** by that account. Use the Instagram user token.
3. Check the returned username and ID. Review [Reel requirements](https://developers.facebook.com/documentation/instagram-platform/instagram-graph-api/reference/ig-user/media), the caption, whether to share in Feed and the AI disclosure. Posting a Reel without Feed placement still publishes it.

### YouTube

1. Enable YouTube Data API v3 in your project. Set up [Google OAuth](https://developers.google.com/youtube/data/guides/authentication) and authorize the intended channel. Request only `https://www.googleapis.com/auth/youtube.readonly` to identify the channel and `https://www.googleapis.com/auth/youtube.upload` for upload.
2. For a test with your own web client, [Google OAuth Playground](https://developers.google.com/oauthplayground/) documents its exact redirect URI in Settings. Register that URI, choose your own OAuth credentials on Google's page, use Google's default endpoints and online access. Select both scopes, authorize the account and exchange the code. Use only the **access token** at the local prompt. If you do not have a client, Studio is simpler.
3. Confirm the channel, title, description, visibility, made-for-kids answer and realistic altered or synthetic media disclosure. Press Enter for **private** visibility. Subscriber notifications are off. [YouTube receives the local MP4](https://developers.google.com/youtube/data/reference/rest/v3/videos/insert). Keep enough disk space for a temporary copy. Check actual visibility, processing and Shorts classification in Studio.

### Threads

1. Create a Meta app with the [Threads use case](https://developers.facebook.com/documentation/threads/get-started). If testing with app roles, add the profile as a Threads tester and accept the invitation from the intended profile.
2. Use the [Threads authorization window and token exchange](https://developers.facebook.com/documentation/threads/get-started/get-access-tokens-and-permissions) for `threads_basic` and `threads_content_publish`. Use the **Threads user access token**. An Instagram token is a different credential.
3. Confirm the profile and [video post settings](https://developers.facebook.com/documentation/threads/posts). Review the text and AI disclosure. The account's audience applies. Use the app if you need other controls.

### Check the account without publishing

Run just one line. The selected provider receives your token for a read-only identity check. The result does not verify publishing permissions. Nothing is posted.

```sh
engine/lereels publish --platform instagram --check-account
engine/lereels publish --platform youtube --check-account
engine/lereels publish --platform threads --check-account
```

## Submit one approved post

These commands start a **live** session. Run only the line for the intended destination, with your own file, in your private terminal. Your assistant must not run this step. Do not use the bundled example.

```sh
engine/lereels publish ready.mp4 --platform instagram --live
engine/lereels publish final.mp4 --platform youtube --live
engine/lereels publish ready.mp4 --platform threads --live
```

1. Enter the post text and settings. Use `\n` for a line break in a description or caption. Keep private links out of the copy. For Meta, supply the direct link at the hidden prompt only.
2. Enter the correct platform token at the hidden prompt. Review the resolved account, exact text, file and audience. For Meta, verify and re-enter the same link. Confirm you have rights to the video, appearances and soundtrack.
3. Only type the displayed **PUBLISH plus digits** if everything matches. Enter cancels at that final prompt. Ctrl+C stops the process but cannot undo a request already sent.
4. Check the post ID and actual result on that profile. Meta processing can take several minutes. An accepted YouTube upload may still be processing. Revoke temporary media access after the platform has finished retrieving it.

### If anything goes wrong

| Symptom | Next step |
|---|---|
| Wrong account, missing permission or expired token | Stop. Choose the correct account, authorize the scopes again and repeat only the identity check. |
| Rejected media | Recheck the file and link expiry. Use the native app if you cannot safely provide a working link. |
| Timeout, rate limit, connection loss or unclear outcome | Check that destination first. The tool does not retry writes or save sessions. Never repeat a successful destination when another fails. |
| No private terminal | Use the native app. Never send secrets to an assistant to complete the post. |
