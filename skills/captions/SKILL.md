---
name: captions
description: Captions in English or Traditional Chinese. Transcribes a video or a sound recording, corrects names and numbers, starts a new cue at each punctuation break, then burns captions into the picture or writes an SRT file. Use it for "add captions", "subtitle this", "fix the line breaks", "make an SRT", 「幫我上字幕」「字幕校對」「字幕斷行」「轉成 SRT」, and for the caption rules whenever another skill edits a script. For effects and a storyboard as well, use reel.
---

# Captions people can read at a glance

## The rules

### 1. One short line at a time

A cue is one line shown for a stretch of speech. Aim for 6 English words per cue, with a maximum of 7. Use at most 7 Chinese characters per cue. Break sooner if the words are long, the delivery is fast or the type looks small on a phone. For Mandarin, follow the [Traditional Chinese examples](references/traditional-chinese.md).

### 2. Start a new cue at every punctuation break

Apply this to both the transcript and manual edits, even after a single word with no audible pause. Use no commas or full stops between phrases. A colon, semicolon, dash between clauses or ellipsis also ends a cue. Omit these separators from the displayed text. Keep `?` and `!` at the end of the preceding cue.

Preserve punctuation inside a word or number. Keep contractions (`it's`), hyphenated words (`pour-over`), decimals (`3.5`), thousands (`1,200`) and times (`2:30`) intact.

| Speech or manual edit | Successive cues |
|---|---|
| Wait, is it bitter? Try again! | Wait<br>is it bitter?<br>Try again! |
| It's 3.5 grams, not 1,200 grams. | It's 3.5 grams<br>not 1,200 grams |
| One thing: use cooler water. | One thing<br>use cooler water |

### 3. Break where the thought breaks

- Don't end a line with a word that needs the next one: `the`, `a`, `to`, `of`, `and`, `my`, `is`, `don't`.
- Keep together what belongs together: a figure and what it counts (`92 degrees`), first and last names, a brand and its model.
- A short cue can stand alone at a pause or punctuation break. Only join words within the same phrase.
- Give parallel phrases the same rhythm, as in `too hot / and it turns bitter` and `just right / and it tastes sweet`.

| Weak | Better |
|---|---|
| most people blame the / beans | most people / blame the beans |
| set your water to 92 / degrees | set your water / to 92 degrees |

### 4. Write what is said

Fix misheard words. Remove fillers and repetitions only when the person wants a cut. Don't turn speech into written English, don't swap in synonyms, and don't add anything. People hear and read at the same time, so they notice when the two don't match.

### 5. Figures

Write years, prices, percentages, measures and counts as figures: `2017`, `$500`, `35%`, `92 degrees`, `3 steps`. Write a small number as a word when it isn't the point: `one thing`, `the first time`. You may write a number differently, but it has to stay the same number.

### 6. Names

For people, brands, books, medicines and places, use the spelling the person gives you. If you aren't sure, ask. Never guess.

### 7. Key words

Mark them with asterisks: `*not the beans*`. About one in every three or four lines, and no more than one in a line. Mark figures, contrasts and conclusions, not "very" or "really".

## If they only want captions

**Tool**: `${CLAUDE_PLUGIN_ROOT}/engine/lereels`. If the text above did not turn into a real path, use `engine/lereels` two folders above this file.

1. Confirm the output and timing. Do they need a separate SRT or captions burned into a video? Should pauses stay? If setup is needed, ask before downloading. Use `lereels setup --lang en` and `lereels doctor --lang en` for English. Substitute `zh` for Mandarin.
2. Run `lereels listen FILE --out PRIVATE/FRESH.reel` with an unused private path outside the installation. Use that path for `FOLDER` below. If recognition is uncertain, confirm the language with the speaker.
3. [Edit script.txt](../reel/references/script.md). Listen to every line. Resolve each `?` note with the speaker when needed, especially for names and numbers. To match the original recording, keep every passage in order. Deleting or moving rows edits the timeline even with `--pace original`.
4. Follow the route below. Ask before exporting or replacing earlier work.

**Separate SRT.** For the untouched recording, run `lereels srt FOLDER --pace original` with the uncut script. Open `captions.srt` alongside the source to check timing. No board, preview or video render is needed. With an existing board, `lereels srt FOLDER` follows that edit by default. For an exported MP4, use the matching SRT from the same render.

**Burned-in captions.** Run `lereels looks FOLDER` if the person wants to choose a style. Plan with `lereels plan FOLDER --captions`, adding `--look A` for style A or `--pace normal` to shorten pauses. The default keeps pauses. Resolve every `FIX` and review any questions from `lereels check FOLDER`. Show the storyboard and receipt from `lereels preview FOLDER`. Check [placement on a phone](../../docs/review.md#review-the-frame), including small text and both edges of landscape footage. Ask before trying `--framing crop` on a separate plan. After approval, `lereels render FOLDER` creates the vertical MP4, matching SRT and cover. For captions-only plans, the receipt stays with the preview as `receipt.jpg`.
