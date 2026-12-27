# Review an edit

## One recording, two routes

Pick one English or Mandarin recording with audible speech. For a folder or multiple clips, choose the main take first. Keep other files untouched until their role is clear. A voice recording can use one portrait with `listen --photo`. A group of stills needs a voice-over. Automatic language selection can be uncertain, especially on mixed or noisy speech. Listen to the result and correct the script before planning.

**Quick** lets your assistant choose a first cut and show a small storyboard. Choose this when the goal is already clear. **Director** gives you a choice of looks, openings and scene details before that preview. Both routes require permission to download tools, use material, replace work and render the final video.

## Review a change in isolation

For landscape footage, new plans preserve the full image inside each picture window. Check words at both edges and any small inset. If a closer view would help, ask first and try `--framing crop` on a new plan. Existing storyboards keep their framing. Switching the board's `framing` between `fit` and `crop` requires a new review.

```sh
engine/lereels variant coffee.reel --name alternate
engine/lereels compare coffee.reel --name alternate
```

The new version starts with copies of the script, board and look, including the visual and sound seeds. It shares the recording and referenced media. Keep those files unchanged. Edit one effect in `alternate.json`. Run the comparison again, then inspect the affected scene.

```sh
engine/lereels check coffee.reel --name alternate
engine/lereels frames coffee.reel 1 --name alternate
engine/lereels preview coffee.reel --name alternate
```

The comparison follows script line IDs. It shows caption changes by line, including the previous and new text, as well as changed scene ranges, global settings and timing shifts. It cannot certify pixel or audio identity after encoding. To return to the original, omit `--name`. To copy or compare with a named source, add `--from alternate` and provide an unused target for a copy.

Use short names such as `intro2`. Avoid names such as `draft`, `reel`, `captions` and combinations like `intro` and `intro-look`. The latter share a filename. Older folders keep their filenames. Back up the entire folder, including `.work`, before changing an old edit. If names overlap, separate the versions in copies of the project before editing. The engine cannot restore a file that was previously overwritten.

## Save a look locally

After the person agrees, run `engine/lereels keep coffee.reel`. The next style sheet in that project offers it first. Use `--look mine` when planning or `engine/lereels keep coffee.reel --forget` to remove that preference. The current edit stays intact. For another project, explicitly select a copy of the desired look with `--look FILE`. A previous global `~/.lereels/look.json` remains untouched and is no longer applied automatically.

## Check before automating

The plain `check` command is interactive. An exit code of zero can include questions. For unattended work use `engine/lereels check coffee.reel --json`. Keep the report local. It can contain quotations and corrected captions.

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
