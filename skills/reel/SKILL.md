---
name: reel
description: Edits a video or a sound recording of someone talking into a finished short vertical video (Reels, Shorts, TikTok) with a hook, captions, effects, sound and an ending. Asks a few multiple-choice questions, cuts pauses and retakes, writes short captions, plans a storyboard, invents effects that belong to this video only, then renders and checks the result. Use it whenever someone hands over a take, an interview, a lesson or a podcast recording and wants it edited, as in "edit this into a Reel", "make a Short out of this", "edit my talking-head video", "turn this recording into a video", "add effects and sound", 「幫我剪片」「剪成 Reels」「做成短影音」「加特效和音效」, even if they never mention LeReels. For only captions, a rough cut, a storyboard, effects or a final check, use captions, rough-cut, storyboard, effects or check from the same plugin.
---

# Edit a spoken recording into a vertical video

Plan the edit with the speaker. Use the local engine for cuts, captions, effects, previews and export. Verify text against the recording and ask about uncertain details before rendering.

**Tool**: `${CLAUDE_PLUGIN_ROOT}/engine/lereels`. If the text above did not turn into a real path, use `engine/lereels` two folders above this file. It is called `lereels` below.

## Three principles

1. **Offer a choice.** Every question comes with options and with room for an answer of their own. Ask three rounds in total, with four questions at most in each, and one last question when you hand the video over. Never ask what you already know. If they say "you decide", decide, and tell them in one sentence what you chose. **Ask in the language they write in.** Tested wording: [English](references/questions.md), [Traditional Chinese](references/questions.zh-TW.md). **Let them see what they choose from.** If your app can't show a picture, as in a terminal, open it for them before you ask: `open FILE` on a Mac, `xdg-open FILE` on Linux. Do the same with the finished video.
2. **Use their words.** The engine draws a new look for every recording, and you grow the effects out of what this person says. Don't repeat what you did last time. Only a look they asked you to keep may come back.
3. **Check the source.** Compare every figure, name and claim with the speaker’s words. Review all new text on the receipt. A match with the recording does not verify the underlying claim.

## Steps

### 1. The file arrives: ask the first round

Show the first card from the [three rounds of questions](references/questions.md): energy, feeling, goal, material. You don't need to look at the video yet.

The first time (`~/.lereels/env` does not exist yet), you need permission to download. Put that question on the same card, in place of the one about material: about 400 MB to download, about 700 MB on disk, Python packages and speech models, all of it in `~/.lereels`, nothing else on the system changes. When they agree, run `lereels setup` for English or `lereels setup --lang zh` for Mandarin (add `--ffmpeg` if the computer has no FFmpeg), then `lereels doctor` until it says `READY`.

If everything is installed, start the next step in the background while they answer. The script will be ready when they are.

### 2. Listen, then edit the script

```
lereels listen FILE
```

Run it in the background if the recording is longer than ten minutes. You get a folder `NAME.reel` with a file `script.txt`, and that script is the edit: delete a line and it is cut, move a line and the order changes.

Read [how to edit the script](references/script.md) and the [caption rules](../captions/SKILL.md) before you touch it. The engine can detect English or Mandarin. If the language is different or the transcript looks unreliable, check with the speaker before editing. If it says that the speech models for one of them are missing, ask before you download those as well. For a sound recording that should show a photo of the speaker, add `--photo PICTURE.jpg`.

### 3. Second round: choose from their own picture

Write three opening lines first ([how](../storyboard/SKILL.md)), then put the one you recommend on the style sheet. `|` starts a new row:

```
lereels looks FOLDER --feel bold --hook "Stop blaming|the beans"
```

This draws four styles on their own picture, in `looks.jpg`. If they kept a look from an earlier video, it comes first and is called "Yours". Show the sheet, and ask on one card: which style, which opening line, and any name or number you could not hear clearly.

### 4. Storyboard

```
lereels plan FOLDER --look A --hook "the opening they chose" --energy high --goal comment
```

This writes a complete `board.json`: the job of every scene, its shot, its cut and its effects. It could be rendered as it is, but it is only a skeleton. Read [storyboard](../storyboard/SKILL.md), and replace the words and pictures of every scene with your own ideas.

### 5. Invent effects

Read [effects](../effects/SKILL.md) and follow its steps. Strong and medium energy need at least two effects you invented yourself, calm needs one. This step decides whether the video looks like everybody else's, so don't skip it.

### 6. Check until it passes

```
lereels check FOLDER
```

- `FIX`: do what it says, then check again. Don't change the engine, and don't write `"confirmed": true` just to get past it. That line means that the person really did confirm it.
- `ASK THE PERSON`: ask them.
- `TIP`: use your own judgment.

Read all messages even when the command succeeds. Ask about any unconfirmed figures in counters, bar labels or phrases such as "twice".

### 7. Look at it yourself, then show it with the receipt

```
lereels preview FOLDER
lereels frames FOLDER 6
```

`preview.jpg` is the storyboard of the whole video. Look at it first: would you understand it with the sound off? Does anything cover the face? Then look at ten stills in a row of every scene with an effect of your own (`frames`). If it isn't good enough, make it again.

`receipt.jpg` comes with it. Read the lines under "Not your words" as if you were this person. Would they say that in front of people who know them? Where their own words are just as sharp, use those. The shorter this list is, the more the video sounds like them.

Show both pictures only when you are happy with them, together with the third card: render, another style, change one scene, more or fewer effects. If the receipt lists lines they did not say, ask on the same card whether they stand behind them.

### 8. Render

```
lereels render FOLDER
```

Allow enough time for rendering. Use a background job for longer recordings. The engine then watches and listens to the result: fix whatever says `FAILED` and render again, and look or listen yourself where it says `LOOK`.

### 9. Hand it over, and remember what they like

Deliver `reel.mp4`, `reel.srt`, `reel-cover.jpg` and `reel-receipt.jpg`. Say in one sentence what the signature effect of this video is, and list any fact they have not confirmed yet. They post it themselves.

Then ask whether their next video should start from this look. People come back to a face and a look they recognize, so a new one every time is not always what they want. If yes:

```
lereels keep FOLDER
```

If they say something that will be true next time as well ("no question marks in titles", "I always want calm"), ask whether you should remember it. If yes, add a line to `~/.lereels/taste.md`. Read that file before every video, and don't ask what it already answers. If this computer is reset after every chat, ask them to keep the line in their project instructions or in the AI's memory.

## Several videos from one recording

Listen once. Read the whole `script.txt`, pick the passages that make sense alone, and let the person choose from a list with a title and a reason for each.

Use a separate copy of the input project for each output. Start from the original recording and transcript, without earlier outputs. Check for existing destinations before writing. Give every video a short name, such as `b`. Copy its lines from `script.txt` into `b.txt` in the same folder, and add `--name b` to every command:

```
lereels looks FOLDER --name b
lereels plan FOLDER --name b --look A --energy high --goal save
lereels check FOLDER --name b
lereels render FOLDER --name b
```

Check the named outputs (`b.json`, `b-look.json`, `b-preview.jpg`, `b.mp4`) in that project copy. Each one needs its own opening, one point, one ending and a style of its own.

## Optional soundtrack

Use a track the person supplies and has permission to use. Put the file in the project folder and set `"music": "file.mp3"` in `board.json` using its actual file name. If no track was provided, leave this field out.
