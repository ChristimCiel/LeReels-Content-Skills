---
name: check
description: Checks a talking-head Reel before or after it is rendered. Does the opening hold people, do the captions match what is said, are the lines short enough, are years, amounts and names right, does an effect cover the face or another effect, did a cut take off a word, is it loud enough. Use it for "check my Reel before I post", "are the captions right", "why does nobody watch to the end", 「幫我檢查這支」「發布前看一下」「字幕有沒有錯」「為什麼沒人看完」.
---

# Final check

If a needed guide or `../../engine/lereels` is missing, follow [installation recovery](../reel/references/install.md). If that file is missing too, ask before fetching https://github.com/ChristimCiel/LeReels-Content-Skills/blob/main/skills/reel/references/install.md
Ask before any download, including dependencies on first launch. Skip setup for text-only work.

**Tool**: `${CLAUDE_PLUGIN_ROOT}/engine/lereels`. If the text above did not turn into a real path, use `engine/lereels` two folders above this file.

Apply the [source check](../../AGENTS.md#source-of-every-edit). Compare the actual opening, middle and ending with the selected take and agreed creative direction. Flag unrelated material and report anything you cannot inspect. For review alone, inspect the selected version without changing scripts or plans. Follow the [skeptical proofreader checks](../captions/references/editorial.md). Include `--name proof` on every versioned command for a cut named `proof` and use its matching files. The examples below show an unnamed edit.

## A video made with this plugin

Run `lereels proofread FOLDER --json` on the selected script. For a story, check the main evidence and essential qualifications with `--anchors`. Check the recording for changes to attribution, certainty and meaning. For quiet or captions-only edits, skip narrative and effect requirements.

1. `lereels check FOLDER`: do the captions, figures and names match the recording? Are the hook, the rehooks and the ending there? Does an effect cover the face, the captions or another effect? Is there a stretch where nothing new happens?
2. `lereels receipt FOLDER`: which words on the screen did the person never say? Show them `receipt.jpg`, and let them read that part before they post.
3. For an existing export, inspect it without rewriting it. For a new export or replacement get explicit approval and follow the [strict revision check](../reel/SKILL.md#8-export-only-the-approved-revision). The engine performs technical checks. It reports black pictures, frozen pictures, fast flashing, loudness, long pauses, captions that are too short to read, and words lost at a cut.
4. Open `reel-cover.jpg`. Then take one picture for every second of `reel.mp4`, put them on one sheet, and look at the whole video yourself.

## Automated checks

Run `lereels check FOLDER --json` on the selected version. Only a complete schema 1 report with status `pass` and exit code 0 may proceed. Stop for `needs_review`, `blocked`, `error` or an unknown result. Show the receipt and confirm proposed wording with the speaker. Do not copy the revision into a command automatically. With explicit approval for that exact version and export, require `lereels check FOLDER --json --reviewed REVISION` to return pass (0) with the same revision and `reviewed: true` before using `lereels render FOLDER --strict --reviewed REVISION` as described in [editing and review](../../docs/review.md). Keep reports local.

## A video made with something else

Transcribe it with `lereels listen FILE --out PRIVATE/FRESH.reel` with an unused private path outside the installation, and compare it with the captions on the screen, sentence by sentence. The engine can't read text in a picture, so take pictures and look: one every half second for the first three seconds, then one every two seconds.

## What to look for

Follow the chosen style. For quiet edits, preserve intentional holds, plain captions and original sound. Evaluate the payoff in their own words. Skip expectations for camera changes, extra sounds and new hooks.

| When | Ask yourself |
|---|---|
| Second 0 | Is there a word and a movement in the very first picture? Or somebody getting ready to speak? |
| The first 3 seconds | With the sound off, do I know what this is about and why I should stay? |
| Every 10 to 17 seconds | Is there a new question or a turn that wins people back? |
| Any moment | Does the picture go without anything new for more than 3 to 5 seconds? |
| The last 3 seconds | Is the question from the opening answered? Is any requested action clear? Allow an ending without one. |

Check [timed captions](../captions/SKILL.md) against the voice. Each punctuation break starts a new cue, including manual edits. Aim for 6 English words per cue, with a maximum of 7. Use at most 7 Chinese characters per cue. Check the separate SRT against the same edit. A player may wrap or reposition it.

Inspect [safe placement](../../docs/review.md#review-the-frame) on a phone, including transitions and the widest point of each animation. Flag clipped text, uneven alignment and overlaps with platform controls by timestamp.

## How to report

First say whether the edit is ready for the creator's review, then list the problems. For each one, say at which second it is, what is wrong and how to fix it. Sort them into three groups:

- **Must fix**: a missing qualification, a misleading cut, a wrong figure, name or year, captions that say something else than the voice, an effect on the face, a word cut off, more than three flashes in one second (they can trigger seizures)
- **Should fix**: odd line breaks, lines that are too long, a slow opening, no rehook in the middle, effects that have nothing to do with the topic
- **Please confirm**: facts that only the speaker can know

Say plainly what you could inspect. Distinguish actual playback, measured timings and technical reports. Only the creator can confirm permissions for supplied music.
