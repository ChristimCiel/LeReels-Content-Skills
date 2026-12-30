---
name: captions
description: Captions in English or Traditional Chinese. Transcribes a video or a sound recording, corrects names and numbers, starts a new cue at each punctuation break, then burns captions into the picture or writes an SRT file. Use it for "add captions", "subtitle this", "fix the line breaks", "make an SRT", 「幫我上字幕」「字幕校對」「字幕斷行」「轉成 SRT」, and for the caption rules whenever another skill edits a script. For effects and a storyboard as well, use reel.
---

# Captions people can read at a glance

If a needed guide or `../../engine/lereels` is missing, follow [installation recovery](../reel/references/install.md). If that file is missing too, ask before fetching https://github.com/ChristimCiel/LeReels-Content-Skills/blob/main/skills/reel/references/install.md
Ask before any download, including dependencies on first launch. Skip setup for text-only work.

Check the [selected recording](../../AGENTS.md#source-of-every-edit) before editing. Follow that source check on resume, including `proofread FOLDER --json --source FILE` with the selected original.

Use the [editorial workflow](references/editorial.md) once per edit. When handling captions alone, introduce just the proofreading task in the creator's language. Let the full recording guide terminology and break points while retaining every speaker's actual words.

## The rules

### 1. One short line at a time

A cue is one line shown for a stretch of speech. Aim for 6 English words per cue, with a maximum of 7. Use at most 7 Chinese characters per cue. Break sooner if the words are long, the delivery is fast or the type looks small on a phone. For Mandarin, follow the [Traditional Chinese examples](references/traditional-chinese.md).

### 2. Start a new cue at every punctuation break

Apply this to both the transcript and manual edits, even after a single word with no audible pause. Use no commas or full stops between phrases. A colon, semicolon, dash between clauses or ellipsis also ends a cue. Omit these separators from the displayed text. Keep `?` and `!` at the end of the preceding cue.

Preserve punctuation inside a word or number. Keep contractions (`it's`), hyphenated words (`close-up`), decimals (`3.5`), thousands (`1,200`) and times (`2:30`) intact.

| Speech or manual edit | Successive cues |
|---|---|
| Wait, is it ready? Try again! | Wait<br>is it ready?<br>Try again! |
| It's 3.5 grams, not 1,200 grams. | It's 3.5 grams<br>not 1,200 grams |
| One thing: soften the light. | One thing<br>soften the light |

### 3. Break where the thought breaks

- Don't end a line with a word that needs the next one: `the`, `a`, `to`, `of`, `and`, `my`, `is`, `don't`.
- Keep together what belongs together: a figure and what it counts (`12 minutes`), first and last names, a brand and its model.
- A short cue can stand alone at a pause or punctuation break. Only join words within the same phrase.
- Give parallel phrases the same rhythm, as in `too slow / and it blurs` and `too fast / and it freezes`.

| Weak | Better |
|---|---|
| most people blame the / lens | most people / blame the lens |
| set your timer for 12 / minutes | set your timer / for 12 minutes |

Before planning, read each cue with the one before and after it. Check the last word as the old cue disappears and the first word as the new one arrives. Move the break if it splits a comparison, a condition from its verb or a negative from its target. A correction after a breath can be a short cue of its own, as in `the better / that’s wrong`. Preserve the source order, pauses and any deliberate breaks. Check the same transitions in the rendered captions and SRT.

### 4. Write what is said

Fix misheard words. Use the speaker's full point and the action in each sentence to choose between sound-alikes. In a baking video, `flower` might mean `flour` when dusting a board and still be correct when decorating a cake. Check every occurrence separately. Never replace a word throughout the script by default.

Remove fillers and repetitions only when the person wants a cut. Don't turn speech into written English, don't swap in synonyms, and don't add anything. People hear and read at the same time, so they notice when the two don't match.

### 5. Figures

Write years, prices, percentages, measures and counts as figures: `2017`, `$500`, `35%`, `12 minutes`, `3 steps`. Write a small number as a word when it isn't the point: `one thing`, `the first time`. You may write a number differently, but it has to stay the same number.

### 6. Names

For people, brands, books, medicines and places, use the spelling the person gives you for that referent. Check each occurrence in context. Inspect local recognition alternatives and play the audio where possible before grouping unresolved spellings into one short question. Never guess.

### 7. Key words

Mark them with asterisks: `*not the lens*`. About one in every three or four lines, and no more than one in a line. Mark figures, contrasts and conclusions, not "very" or "really".

## If they only want captions

**Tool**: `${CLAUDE_PLUGIN_ROOT}/engine/lereels`. If the text above did not turn into a real path, use `engine/lereels` two folders above this file.

1. Use the requested format and keep pauses unless asked to cut. Clarify only if the choice between a separate SRT and burned-in captions is missing. If setup is needed, ask before downloading. Use `lereels setup --lang en` and `lereels doctor --lang en` for English. Substitute `zh` for Mandarin.
2. Run `lereels listen FILE --out PRIVATE/FRESH.reel` with an unused private path outside the installation. Use that path for `FOLDER` below. Include `--terms` with any spellings the creator has already supplied. If recognition is uncertain, confirm the language with the speaker. For an existing project skip transcription and inspect the selected version.
3. Run `lereels proofread FOLDER --json`, then follow the [editorial workflow](references/editorial.md) to create and [edit a named copy](../reel/references/script.md) yourself. Check every line, including unflagged speech. Use `--context` for supported homophones before editing, review repairs and deferred items, and inspect doubtful passages locally and disclose playback limits. Keep all source passages in order for the original. Deleting or moving rows changes the timeline even with `--pace original`. Skip hooks, story cuts, titles and calls to action.
4. Use the active name in place of `proof` below. Ask before exporting or replacing earlier work.

**Separate SRT.** For the untouched recording, run `lereels srt FOLDER --name proof --pace original` with the uncut script. Open `proof-captions.srt` alongside the source to check timing. No board, preview or video render is needed. For an existing cut, `lereels srt FOLDER --name proof` follows the selected board. Omit `--name proof` for the default board. For an exported MP4, use the matching SRT from the same render.

**Burned-in captions.** Run `lereels looks FOLDER --name proof` if the person wants to choose a style. Use `lereels plan FOLDER --name proof --quiet` for still captions with no added effects or sounds. Otherwise plan with `lereels plan FOLDER --name proof --captions`, adding `--look A` for style A or `--pace normal` to shorten pauses. The default keeps pauses. Resolve every `FIX` and review any questions from `lereels check FOLDER --name proof --json`. Show the storyboard and receipt from `lereels preview FOLDER --name proof`. Check [placement on a phone](../../docs/review.md#review-the-frame), including small text and both edges of landscape footage. Ask before trying `--framing crop` on a separate plan. Follow the [revision approval steps](../reel/SKILL.md#8-export-only-the-approved-revision) for video. After the approved version passes `lereels check FOLDER --name proof --json --reviewed REVISION`, `lereels render FOLDER --name proof --strict --reviewed REVISION` creates the vertical MP4, matching SRT and cover. For captions-only plans, the receipt stays with the preview as `proof-receipt.jpg`.
