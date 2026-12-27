---
name: reel
description: Edits a video or a sound recording of someone talking into a finished short vertical video (Reels, Shorts, TikTok) with a hook, captions, effects, sound and an ending. Asks a few multiple-choice questions, cuts pauses and retakes, writes short captions, plans a storyboard, invents effects that belong to this video only, then renders and checks the result. Use it whenever someone hands over a take, an interview, a lesson or a podcast recording and wants it edited, as in "edit this into a Reel", "make a Short out of this", "edit my talking-head video", "turn this recording into a video", "add effects and sound", 「幫我剪片」「剪成 Reels」「做成短影音」「加特效和音效」, even if they never mention LeReels. For only captions, a rough cut, a storyboard, effects or a final check, use captions, rough-cut, storyboard, effects or check from the same plugin.
---

# Edit a spoken recording into a vertical video

Plan the edit with the speaker. Use the local engine for cuts, captions, effects, previews and export. Verify text against the recording and ask about uncertain details before rendering.

**Tool**: `${CLAUDE_PLUGIN_ROOT}/engine/lereels`. If the text above did not turn into a real path, use `engine/lereels` two folders above this file. It is called `lereels` below.

## Three principles

1. **Offer a choice.** Every question comes with options and with room for an answer of their own. In Director, ask up to three rounds with four questions at most in each. Keep necessary permissions and content checks in both routes. Never ask what you already know. If they say "you decide", decide, and tell them in one sentence what you chose. **Ask in the language they write in.** Tested wording: [English](references/questions.md), [Traditional Chinese](references/questions.zh-TW.md). **Let them see what they choose from.** If your app can't show a picture, as in a terminal, open it for them before you ask: `open FILE` on a Mac, `xdg-open FILE` on Linux. Do the same with the finished video.
2. **Use their words.** The engine draws a new look for every recording, and you grow the effects out of what this person says. Don't repeat what you did last time. Only a look they asked you to keep may come back.
3. **Check the source.** Compare every figure, name and claim with the speaker’s words. Review all new text on the receipt. A match with the recording does not verify the underlying claim.

## Choose the route

Identify one main recording with audible English or Mandarin speech. If there are multiple takes, ask which to use. For stills alone, offer to wait for a voice-over. Never silently discard files. When the language is uncertain, ask the speaker before selecting it manually. If downloads are declined, use only installed tools and models. When the main language is unclear, stop and ask. For unsupported speech, offer to wait for an English or Mandarin voice-over.

- **Quick** for a suggested edit. When the person delegates the choices, use the stated goal or propose a calm edit with one clear takeaway. Complete the permission and script checks. Skip the style questionnaire, suggest one opening and run `lereels plan FOLDER --energy calm --goal remember` with that opening. Finish the custom effects and show the small storyboard and receipt before offering changes, cancellation or export.
- **Director** for control over pace, style, opening and individual scenes. Follow the three rounds below.

Neither route authorizes downloads, sharing, replacement or the final render. Ask separately when permission is missing. For an edit request after preview, make a variant first. When cancelled, stop and leave the project intact.

## Steps

### 1. Confirm the recording and setup

In Quick, skip the style cards and ask only for missing information and permissions. In Director, show the first card from the [three rounds of questions](references/questions.md): energy, feeling, goal, material. You don't need to look at the video yet.

The first time (`~/.lereels/env` does not exist yet), you need permission to download. In Quick, ask directly. In Director, replace the material question on the first card. Explain that the Python packages and speech models use about 400 MB of downloads and 700 MB of disk space in `~/.lereels`. When they agree, run `lereels setup` for English or `lereels setup --lang zh` for Mandarin (add `--ffmpeg` if the computer has no FFmpeg), then check the recording language with `lereels doctor --lang en` or `lereels doctor --lang zh`. Only proceed when that language is ready.

For landscape video, keep the full frame in the first plan. Inspect both edges and any small text at phone size. Ask before switching to a closer crop. Use a separate variant and review it again.

Once the recording is selected and processing is authorized, start the next step while they answer. The script will be ready when they are.

### 2. Listen, then edit the script

```
lereels listen FILE --out PRIVATE/FRESH.reel
```

Choose an unused path outside the installation and repository for `PRIVATE/FRESH.reel`. Use that path wherever you see `FOLDER`. Run the command in the background if the recording is longer than ten minutes. The project includes `script.txt`, and that script is the edit: delete a line and it is cut, move a line and the order changes.

Read [how to edit the script](references/script.md) and the [caption rules](../captions/SKILL.md) before you touch it. The engine can detect English or Mandarin. If the language is different or the transcript looks unreliable, check with the speaker before editing. If it says that the speech models for one of them are missing, ask before you download those as well. For a voice-over with a speaker portrait, add `--photo PICTURE.jpg`. This crops the photo to 9:16. For a landscape photo with important edge details, inspect the photo effect with `lereels effects photo`, then use it in a scene and check both edges with the creator.

### 3. Director only: choose from their own picture

Write three opening lines first ([how](../storyboard/SKILL.md)), then put the one you recommend on the style sheet. `|` starts a new row:

```
lereels looks FOLDER --feel bold --hook "Stop blaming|the beans"
```

This draws four styles on their own picture, in `looks.jpg`. If they kept a look in this project, it comes first and is called "Yours". Show the sheet, and ask on one card: which style, which opening line, and any name or number you could not hear clearly.

If they reject the first sheet before a plan exists, stay in this round. Keep the script and rerun `looks` with `--again 1` and their new opening. If an edit already exists, create a variant before changing it. Keep the original and ask before replacing the variant’s plan.

### 4. Storyboard

In Quick, use the calm plan above with the suggested opening. In Director, use the choices from the second card. For example, with style A, high energy and a comment goal, run

```
lereels plan FOLDER --look A --hook "the opening they chose" --energy high --goal comment
```

The draft in `board.json` includes scene roles and editable effects based on the recording. Read [storyboard](../storyboard/SKILL.md). Refine the draft yourself. Keep the creator out of JSON. For a very short take, combine story functions in one scene and protect the opening and ending. Ask about missing content before adding words.

### 5. Invent effects

Read [effects](../effects/SKILL.md) and follow its steps. Create at least one custom effect for a calm edit or a clip up to 20 seconds. Use at least two for longer edits with strong or medium energy. This step decides whether the video looks like everybody else's, so don't skip it.

### 6. Check until it passes

```
lereels check FOLDER
```

- `FIX`: do what it says, then check again. Don't change the engine, and don't write `"confirmed": true` just to get past it. That line means that the person really did confirm it.
- `ASK THE PERSON`: ask them.
- `TIP`: inspect the indicated frames. For bottom shots, move captions out of the mouth area with `caption_y`. For short animated text check the final frame, then lengthen the shot or switch to static lettering if it cuts off.

Read all messages even when the command succeeds. For a batch or automated export, follow the [review protocol](../../docs/review.md). Stop on missing data, questions, a changed revision or failed checks. Never supply a revision on the speaker’s behalf without explicit approval. Ask about any unconfirmed figures in counters, bar labels or phrases such as "twice".

### 7. Look at it yourself, then show it with the receipt

```
lereels preview FOLDER
lereels frames FOLDER 6
```

`preview.jpg` is the storyboard of the whole video. Look at it first: would you understand it with the sound off? Does anything cover the face? Inspect ten stills of each scene with a custom effect using `frames`. Replace `6` with the scene number. Check the [safe area](../../docs/review.md#review-the-frame) on a phone, especially while titles move or shots change. If it isn't good enough, make it again.

`receipt.jpg` comes with it. Read the lines under "Not your words" as if you were this person. Would they say that in front of people who know them? Where their own words are just as sharp, use those. The shorter this list is, the more the video sounds like them.

Show both pictures only when you are happy with them, together with the third card: render, another style, change one scene, more or fewer effects. If the receipt lists lines they did not say, ask on the same card whether they stand behind them.

### 8. Render

```
lereels render FOLDER
```

Allow enough time for rendering. Use a background job for longer recordings. The engine then watches and listens to the result: fix whatever says `FAILED` and render again, and look or listen yourself where it says `LOOK`.

### 9. Hand it over, and remember what they like

Deliver `reel.mp4`, the matching `reel.srt`, `reel-cover.jpg` and `reel-receipt.jpg` for the default version. Use the corresponding filenames for a variant. Check the cover for incomplete text and offer a better frame if needed. Say in one sentence what the signature effect of this video is, and list any fact they have not confirmed yet. Stop here. If they separately ask to share it, follow [publish](../publish/SKILL.md).

Then ask whether to save this look for other edits of this recording. People come back to a face and a look they recognize, so a new one every time is not always what they want. If yes:

```
lereels keep FOLDER
```

To clear the preference use `lereels keep FOLDER --forget`. Keep notes within the current project only, with permission. Never carry preferences to another speaker automatically.

## Several videos from one recording

For a single change, copy the existing edit, including its style and sound seeds. Use an unused name. A style sheet letter can refer to a different style on another sheet.

```
lereels variant FOLDER --name b
```

Edit only the requested line or effect in the copy (`b.txt` or `b.json`). Keep the source files and shared media unchanged. Compare by source line IDs, explain any timing shifts and show a new preview.

```
lereels compare FOLDER --name b
lereels check FOLDER --name b
lereels preview FOLDER --name b
```

Use `--name b` for every subsequent command on this copy, including the approved render. Omit it to return to the original. For independent excerpts, start a separate project with the chosen lines from the source, then plan and review each one.

## Optional soundtrack

Use a track the person supplies and has permission to use. Put the file in the project folder and set `"music": "file.mp3"` in `board.json` using its actual file name. If no track was provided, leave this field out.
