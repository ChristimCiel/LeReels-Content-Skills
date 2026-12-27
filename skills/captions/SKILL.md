---
name: captions
description: Captions in English or Traditional Chinese. Transcribes a video or a sound recording, corrects names and numbers, breaks the text into short lines without commas or full stops, then burns them into the picture or writes an SRT file. Use it for "add captions", "subtitle this", "fix the line breaks", "make an SRT", 「幫我上字幕」「字幕校對」「字幕斷行」「轉成 SRT」, and for the caption rules whenever another skill edits a script. For effects and a storyboard as well, use reel.
---

# Captions people can read at a glance

## The rules

### 1. One short line at a time

People scan captions, they don't read them. A line of about 16 letters is taken in at a glance (spaces count half), and 8 to 14 feel best. If you leave a longer one, the engine splits it, but you will split it better.

In Traditional Chinese the limit is 8 characters. For a Mandarin recording, read the [rules for Traditional Chinese](references/traditional-chinese.md) as well.

### 2. No commas, no full stops

Where a comma or a full stop would be, start a new line instead. Question marks and exclamation marks stay, because they carry a tone. So do apostrophes and the marks inside a figure: `it's`, `3.5`, `1,200`.

| They say | Captions |
|---|---|
| Honestly, when coffee tastes bitter, the problem isn't the beans, it's the water. | Honestly<br>when coffee<br>tastes bitter<br>the problem<br>isn't the beans<br>it's the water |
| Second, fifteen grams of coffee, to two hundred and twenty-five grams of water. | Second<br>15 grams<br>of coffee<br>to 225 grams<br>of water |

### 3. Break where the thought breaks

- Don't end a line with a word that needs the next one: `the`, `a`, `to`, `of`, `and`, `my`, `is`, `don't`.
- Keep together what belongs together: a figure and what it counts (`92 degrees`), first and last names, a brand and its model.
- A line with a single short word is fine when the speaker pauses there. Otherwise, move it to its neighbor.
- Two lines that answer each other should look alike: `too hot / and it turns / bitter`, then `just right / and it tastes / sweet`.

| Weak | Better |
|---|---|
| most people blame the / beans | most people / blame the beans |
| set your water to 92 / degrees | set your water / to 92 degrees |

### 4. Write what is said

Fix misheard words, and take out "um" and doubled words. Don't turn speech into written English, don't swap in synonyms, and don't add anything. People hear and read at the same time, so they notice when the two don't match.

### 5. Figures

Write years, prices, percentages, measures and counts as figures: `2017`, `$500`, `35%`, `92 degrees`, `3 steps`. Write a small number as a word when it isn't the point: `one thing`, `the first time`. You may write a number differently, but it has to stay the same number.

### 6. Names

For people, brands, books, medicines and places, use the spelling the person gives you. If you aren't sure, ask. Never guess.

### 7. Key words

Mark them with asterisks: `*not the beans*`. About one in every three or four lines, and no more than one in a line. Mark figures, contrasts and conclusions, not "very" or "really".

## If they only want captions

**Tool**: `${CLAUDE_PLUGIN_ROOT}/engine/lereels`. If the text above did not turn into a real path, use `engine/lereels` two folders above this file.

1. Ask two questions on one card: **Burned into the picture, or only a caption file?** and **Cut the pauses, or keep the original timing?** The first time, add "Can I download about 400 MB of tools?" When they agree, run `lereels setup` (for Mandarin `lereels setup --lang zh`).
2. `lereels listen FILE --out PRIVATE/FRESH.reel` with an unused private path outside the installation. It can recognize English and Mandarin. If uncertain, ask the speaker which language they used before trying a manual choice.
3. Correct `script.txt` by the rules above. If they only want captions, don't delete sentences, only fix words and line breaks. A `?` note means that the two listenings heard different things, so ask about numbers and names. The format is explained in [how to edit the script](../reel/references/script.md).
4. Then it depends on what they want:
   - **Only a caption file**: `lereels srt FOLDER` uses that version's board when present. Without a board it keeps the original pace. For an untouched recording, use the uncut script and `--pace original`. For an edited MP4, deliver the SRT generated alongside that exact render. Never pair an edited timeline with the raw take.
   - **Burned into the picture**: `lereels looks FOLDER`, and let them choose a style. Then `lereels plan FOLDER --captions --look A` (this keeps the pauses; add `--pace normal` to cut them), `lereels check FOLDER` until there is no `FIX` left, `lereels preview FOLDER` to show them, then ask for approval before `lereels render FOLDER`. Preserve any previous export in a separate version. The result is a vertical video of 1080 × 1920. New plans preserve the full width of landscape video. Check both edges at phone size and ask before using `--framing crop` on a separate plan.
