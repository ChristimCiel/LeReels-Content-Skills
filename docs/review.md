# Review an edit

## One recording, two routes

Pick one English or Mandarin recording with audible speech. For a folder or multiple clips, choose the main take first. Keep other files untouched until their role is clear. A voice recording can use one portrait with `listen --photo`. A group of stills needs a voice-over. Automatic language selection can be uncertain, especially on mixed or noisy speech. Listen to the result and correct the script before planning.

**Quick** lets your assistant choose a first cut and show a small storyboard. Choose this when the goal is already clear. **Director** gives you a choice of looks, openings and scene details before that preview. Both routes require permission to download tools, use material, replace work and render the final video.

## Resume the right take

For a new take use a new project outside the kit. To resume with the original file, run `engine/lereels proofread FOLDER --json --source FILE` before editing a copy. Inspect the language, duration and a distinctive source phrase with its timestamp. A match checks the contents even when the file has been renamed. A same-name replacement stops before copying anything. The local recording fingerprint stays inside the project. Anyone given the project can read the working media, transcript and that fingerprint. Keep it private.

A normal read without `--source` leaves `source_verified` unset (JSON null). It makes no claim about the original. If an older project has no fingerprint, review its local working files with the creator or ask to start the selected take in an unused directory. Never assign a fingerprint after the fact. Check optional photos independently. Recording identity, style approval and permission to deliver are separate.

Use the timing in `delivery` to investigate pace and gaps. Word and character counts are estimates across this take. The three longest gaps between caption cues of at least a quarter second may include recognition boundaries. Only actual playback can establish an audible breath or emphasis.

## Compare one motion choice

Use the [local comparison guide](../skills/reel/references/motion.md) to review a single phrase. Both drafts need permission. Each version must have its own check and receipt. Preserve original audio, framing and edit timing when comparing type. When a preview fails or is blocked, stop. Earlier outputs on disk can belong to another revision. Check the version and revision before presenting the new pair. Drafts are decoded for frame, audio and duration checks. Check speech in the full export too.

## Review captions and timing

Use `listen --terms` for spelling hints only. A matching term does not confirm a new name or amount on screen. Check it against the recording. Only mark an exception as confirmed after the creator approves that wording.

Play the recording with [script.txt](../skills/reel/references/script.md) open. Check every phrase, especially names, amounts, units and negations. A `?` in the note column flags uncertain recognition. A `?` in the caption belongs to the spoken question.

Start a new cue at every punctuation break, even when editing manually. `Wait, are we there? Two more steps!` becomes `Wait` → `are we there?` → `Two more steps!`. Keep marks inside `it's`, `3.5`, `1,200` and `2:30`. Aim for 6 English words per cue, with a maximum of 7. Use at most 7 Chinese characters per cue. [Split sooner](../skills/captions/SKILL.md) when a viewer would have to rush.

| What you need | What to check |
|---|---|
| A subtitle file for the source | Keep the script uncut and in order. Run `engine/lereels srt FOLDER --pace original`. Load `captions.srt` alongside the source and check the first and last cues. |
| A video with captions only | Use `engine/lereels plan FOLDER --captions` on a fresh project. This keeps pauses by default. Run `check`, then `preview`. Inspect the stills and `receipt.jpg` before approving a render. This route exports the MP4, SRT and cover without an additional receipt. |
| Subtitles for a finished cut | Use the SRT beside that exact MP4. Reordering rows, deleting a passage or changing pace can move the cue times. |

## Review the frame

On the 1080 × 1920 canvas, measure from the top left. Keep essential text and graphics inside **x = 60–1020, y = 150–1540**. Leave 60 pixels on each side, 150 at the top and 380 at the bottom. Align related labels along one edge or center line. Check their entire width, including any background or outline.

New plans enable `"safe_area": true`. The engine fits captions and groups of overlay graphics inside the margins. The underlying footage can still reach the frame edges. Older boards without this field keep their previous layout. To try the new placement, create a variant, set the field at the top level of its board and review the affected scenes. Replanning also uses the new layout.

Watch the beginning, midpoint and end of moving text and transitions. The layout samples motion at selected times. Check for clipping between samples and during zooms. Use `frames` for a closer look. Move a caption with `caption_y` if it covers the mouth. Inspect the result after the change.

Preview the final MP4 on a phone with the destination app's controls visible. Instagram Reels, YouTube Shorts and TikTok can place buttons, usernames and descriptions differently. No fixed margin guarantees visibility. Check a separate SRT in the intended player too, since the player controls its type size, wrapping and position.

## Review a change in isolation

For landscape footage, new plans preserve the full image inside each picture window. Check words at both edges and any small inset. If a closer view would help, ask first and try `--framing crop` on a new plan. Existing storyboards keep their framing. Switching the board's `framing` between `fit` and `crop` requires a new review.

These examples start from the tutorial's named edit. For an unnamed original, omit `--from proof` in both commands.

```sh
engine/lereels variant ../my.reel --from proof --name alternate
engine/lereels compare ../my.reel --from proof --name alternate
```

The new version starts with copies of the script, board and look, including the visual and sound seeds. It shares the recording and referenced media. Keep those files unchanged. Edit one effect in `alternate.json`. Run the comparison again, then inspect the affected scene.

```sh
engine/lereels check ../my.reel --name alternate
engine/lereels frames ../my.reel 1 --name alternate
engine/lereels preview ../my.reel --name alternate
```

The comparison follows script line IDs. It shows caption changes by line, including the previous and new text, as well as changed scene ranges, global settings and timing shifts. It cannot certify pixel or audio identity after encoding. To return to the original, omit `--name`. To copy or compare with a named source, add `--from alternate` and provide an unused target for a copy.

Use short names such as `intro2`. Avoid names such as `draft`, `reel`, `captions` and combinations like `intro` and `intro-look`. The latter share a filename. Older folders keep their filenames. Back up the entire folder, including `.work`, before changing an old edit. If names overlap, separate the versions in copies of the project before editing. The engine cannot restore a file that was previously overwritten.

## Save a look locally

After the person agrees, run `engine/lereels keep ../my.reel` (add `--name proof` for the tutorial edit). The next style sheet in that project offers it first. Use `--look mine` when planning or `engine/lereels keep ../my.reel --forget` to remove that preference. The current edit stays intact. For another project, explicitly select a copy of the desired look with `--look FILE`. A previous global `~/.lereels/look.json` remains untouched and is no longer applied automatically.

Check contrast again on the new footage. Pause on light and dark backgrounds, especially where a label crosses hair or a solid object. If a number blends into the picture, change the text or backing color on a copy, then preview again. A passing layout check cannot tell you that every word is visible.

## Check before automating

The plain `check` command is interactive. An exit code of zero can include questions. For unattended work use `engine/lereels check ../my.reel --name proof --json`. Omit `--name proof` for the unnamed original. Keep the report local. It can contain quotations and corrected captions.

| Status | Exit | Next step |
|---|---|---|
| `pass` | 0 | The content checks passed. Still obtain permission to export. |
| `blocked` | 1 | Fix the issue. Approval cannot override a blocking check. |
| `error` | 2 | Correct missing or invalid input and retry. |
| `needs_review` | 3 | Show the preview, questions and receipt to the speaker. |

Check the exit code, schema number `1`, exact status, revision and complete report. Stop on unknown, missing or malformed data. Read `receipt` for text, scene, source quote, source time in seconds when available, and whether a phrase was said, confirmed or new. A match with the recording does not establish factual accuracy.

Play every corrected line, including changes without an ASR warning. Inspect bottom shots for caption overlap and short animations for clipped text. Use the SRT saved beside the approved MP4. A separate `engine/lereels srt FOLDER` follows the current board when present. Use `--board FILE` for a specific edit, or `--pace` alone for a separate cut. Conflicting options stop the export.

If the speaker approves this exact edit, record their decision locally with the revision. Supply that revision to `check --json --reviewed REVISION` and `render --strict --reviewed REVISION`. Never feed a revision back automatically. The revision is a content fingerprint, not proof of consent. It includes the version name, editable content, working media, referenced pictures and soundtrack, receipt and caption corrections. Earlier review keys must be renewed after this update. If any of these change, review again. Use `render --strict` even for a clean unattended check so unresolved input stops before encoding.

A normal interactive render keeps the original workflow. Each successful render replaces the outputs of the selected version. Make a separate variant first if an earlier export must remain available.
