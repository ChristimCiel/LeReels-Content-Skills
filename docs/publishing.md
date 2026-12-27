<p align="center">
  <img src="../.claude-plugin/icon.png" width="64" alt="LeReels">
</p>

# Publish your finished video

[Editing guide](review.md) · **English** · [繁體中文](zh-TW/publishing.md)

**Start in the app if you just want to share a video.** The optional API route below is for creators with their own developer access. Both start with an MP4 you have watched and approved. Exporting does not post it.

## Share in the app

Ask your assistant to help with the copy. For example, “Write three separate posts from my approved coffee script. Keep the 92 degree tip, show me the audience settings and stop before sending.”

| Where | What to do yourself | Review before you send |
|---|---|---|
| Instagram | Start a Reel, select the MP4 and choose a cover. | Check profile, crop, caption, Feed placement and AI disclosure. |
| YouTube | Open [YouTube Studio](https://studio.youtube.com/), choose Create → Upload videos, then select the MP4. | Check channel, title, description, audience, altered content and visibility. Start private. |
| Threads | Start a post on the intended profile, attach the MP4 and add the text. | Play the attachment. Check audience, replies and AI label. |

Use the app for custom covers, scheduling where available or other settings outside this guide. Use the app if you lack developer access or cannot safely host a video for Meta. No API credentials are needed.

## Check the file locally

Run from the folder containing `engine/`. First launch may install dependencies. With permission, run `engine/lereels doctor --lang en` after setup (use `zh` for Mandarin). These checks do not contact a platform.

**Full download:** The sample below is for practice only. **Plugin copy:** There is no sample video. Replace `examples/coffee/reel.mp4` in the commands below with a quoted path to a local MP4 you can use. Keep the file outside the plugin. For setup guidance alone, omit the file and `--rehearse`.

Choose one line to practice. For Instagram, enter a caption and then `/end` on its own line. Wait for the Feed and AI disclosure questions and answer each separately. Look for “Rehearsal complete. Nothing sent or saved.” Remove `--rehearse` for a file check alone.

```sh
engine/lereels publish examples/coffee/reel.mp4 --platform instagram --rehearse
engine/lereels publish examples/coffee/reel.mp4 --platform threads --rehearse
engine/lereels publish examples/coffee/reel.mp4 --platform youtube --rehearse
```

Omit the file for setup help. Use `--rehearse` to review copy and settings offline without credentials, uploads or saved drafts. Add `--lang zh` for Traditional Chinese guidance during offline setup, checks and rehearsal. Account checks, live submission and recovery use English.

- Finish **each** text field with `/end` on a line by itself. A line containing only `/end` is reserved. Paste a multiline post directly or start with `/paste`. A one-line caption or description can use `\n` for line breaks. For YouTube, end the one-line title with a separate `/end`, then enter the description and another `/end`. To skip optional text, enter `/end` immediately. Answer settings only when prompted.
- For Threads, the local estimate counts emoji and some symbols by UTF-8 bytes. Shorten the post if this conservative estimate exceeds 500.
- A local pass covers common issues in MP4s with one video and one audio track. Platform acceptance is separate. **PREPARE COPY** means the file needs work before API use. A normal check or rehearsal can still exit 0. Add `--require-ready` to either to stop with exit 3 before any rehearsal questions if a copy is required.

### Prepare a copy for Instagram or Threads

When prompted, replace `final.mp4` with the approved export and choose a new output name. The folder must support hard links.

```sh
engine/lereels publish final.mp4 --platform instagram --prepare ready.mp4
engine/lereels publish ready.mp4 --platform threads --require-ready
```

This keeps the original, copies the video stream, moves the header forward, removes edit lists and encodes stereo AAC at 128 kbps. Play the copy again to check timing. Check it against each chosen platform. Instagram and Threads have different limits.

For **Instagram and Threads API posts only**, host the exact approved copy yourself. Use a short-lived direct HTTPS link on a public domain. It must serve the same bytes repeatedly without redirects, cookies or login. A sharing page or single-use link will fail. Anyone with the link may see the video. Keep the file immutable and available throughout processing. If that is unsafe, use the app.

## Connect one account

**Use a private interactive terminal without recording, pipes or redirection.** Only you may run `--check-account`, `--live` or `--resolve`. Never give an assistant a credential or media link. Keep tokens, authorization codes and private URLs out of chat, post text, command arguments, screenshots, logs, project files and issues.

**Which credential?** Enter the selected platform’s user access token only at the hidden prompt. It goes to that provider to identify your account and lasts in the tool for this run only. Never enter a password, app secret, refresh token or API key. Revoke any exposed token at the provider.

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

1. Enter the post text and settings. For Meta, enter the direct link once at the hidden prompt. Enter the platform token at its own hidden prompt.
2. Review the resolved account, file, text, audience and disclosures. Meta uses the account audience with no private draft. Confirm the rights to footage, appearances and audio. Only then type the displayed **PUBLISH plus six digits** exactly. Enter cancels at this prompt.
3. For Meta only, immediately after approval the CLI downloads the full video by HTTPS GET and checks its byte count and SHA-256 against the approved MP4 before sending the URL to Meta. A mismatch stops submission. Meta fetches the link separately, so a change after the check can still reach Meta. YouTube receives a temporary copy of the local MP4.
4. Check the actual post or upload in the app or Studio, including visibility and processing. Remove temporary access once Meta finishes fetching the video. Ctrl+C cannot recall a sent request.

## Recover after an interruption

**The tool never retries a submission automatically.** If two destinations succeeded and Threads timed out, leave those two alone. Check the exact file used for Threads.

```sh
engine/lereels publish ready.mp4 --status
```

This offline view shows local records across platforms. Check each prepared copy separately. The duplicate guard in `$LEREELS_HOME/publishing` (default `~/.lereels/publishing`) stores the platform, file and account fingerprints and result. It stores no raw IDs, names, paths, text, tokens or URLs. A different file, device or storage folder may have no matching record.

- `accepted` blocks a repeat for the same file, platform and account. Check visibility in the app.
- `unknown` also blocks a repeat. First inspect the same profile or Studio manually, including pending and private uploads. If unsure, wait.
- Once you have verified an `unknown` result, run the following yourself for the affected platform and file. `--resolve` contacts the provider to identify the same account. It updates only the local record and sends no post.

```sh
engine/lereels publish ready.mp4 --platform threads --resolve
```

Type `PRESENT` if you found it, or `VERIFIED ABSENT` only if you confirmed it is missing. The first records `accepted`. The second records `cleared` and allows a new attempt with fresh approval. Enter keeps the block.

### If anything goes wrong

| Symptom | Next step |
|---|---|
| Wrong account, expired token or missing permission | Stop. Reauthorize the intended profile and scopes, then repeat only the identity check. Check the YouTube API quota or Threads tester invitation if relevant. |
| Cannot read the video or file differs | Check the exact prepared copy, link expiry and direct access. Do not substitute another export. |
| Timeout, rate limit, connection loss or busy destination | Wait for any active session. Check local status and the affected account before resolving anything. |
| No private terminal | Use the platform app. |
