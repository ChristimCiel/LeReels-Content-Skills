# How to edit the script

Follow the [editorial workflow](../../captions/references/editorial.md) before the first cut. Work on the named script, such as `proof.txt`, and keep the original script unchanged. Resolve the edits yourself.

## The format

```
number | second | caption | note
012 | 24.6 | pour it slowly | ? pour / poor
```

- **Number**: where this line is in the recording. Never change it, and never make up a new one.
- **Second**: only for people. It may be empty.
- **Caption**: the spoken words. Aim for 6 English words per cue, with a maximum of 7. Use at most 7 Chinese characters per cue. Break earlier if the words look crowded.
- **Note**: a remark from the engine. Delete it once it is settled.

| What you want | How to write it |
|---|---|
| Cut a line | delete the whole line |
| Cut a part of a line | delete those words from the caption (the sound is only cut from three words in a row, except for fillers) |
| Fix a typo | change the caption |
| Split a caption in two | write its number on two lines in a row |
| Join adjacent rows within one phrase | write `012+013` as the number. Preserve every punctuation break. |
| Change the order | move the whole line |
| Move a word to the line before or after | just move it, the engine recognizes it |
| Emphasize | put asterisks around it: `*not the price*` |

### One row can produce several cues

Start a new cue at every punctuation break, even in a manual edit. If you type `012 | 24.6 | Wait, is it ready? Try again!`, the viewer sees `Wait`, then `is it ready?`, then `Try again!`. The punctuation between phrases drops out. Keep `?` and `!` with the preceding words, and preserve punctuation inside `it's`, `3.5` and `1,200`. To place the breaks yourself, use consecutive rows with the same source number.

```
012 | 24.6 | Wait
012 |      | is it ready?
012 |      | Try again!
```

For captions timed to the original recording, keep every passage in order. Fix recognition and cue breaks only. For a cut, follow the editing sequence below.

### After a spelling correction

Read each changed line with its neighbors. If the old break splits a word or phrase, move the break on the working copy. For a phrase that spans several neighboring IDs, repeat the same joined IDs on consecutive rows. For example, after correcting `break` to `brake`, move the break in `ease off the brake / pedal slowly` so that `brake pedal` stays together.

```
002+003 | | ease off
002+003 | | the brake pedal slowly
```

Only regroup an uninterrupted phrase with resolved readings. Keep every word in order and preserve punctuation breaks, pauses and notes. Run `proofread` again on the copy, check the changed source IDs and compare the resulting captions with the audio. If timing or meaning changes, restore the original breaks and review the passage.

## The engine's notes

- `? this / that`: the recognition windows returned different words. Review the surrounding lines and replay locally if possible. Include unresolved names, figures and other material differences in one short question. Remove only resolved notes.
- `? “…” may be missing before “…”`: the first listening may have skipped a word, often a brand or a name.
- `? “…” may not have been said`: only one of them heard it.
- `= said again in 014`: the same words come again later. Usually only the last take stays, because that is the one the speaker was happy with. If the first one has more life, keep that one instead.
- `~ um`: a filler. Remove it only when the person wants a cut.

## For an edited video

For a quiet full take, keep every line, pause and correction in order. Preserve the spoken opening and ending. Apply proofreading and cue breaks only, then skip the story-cut and emphasis advice below. If a separate cut is requested, honor the chosen scope.

1. **Read it all once** and trace the main point to the source IDs supporting and qualifying it. If the recording leaves the answer uncertain, preserve that uncertainty.
2. **Trim within the agreed scope.** Keep deliberate repetition, objections and corrections. Check the speaker and meaning on both sides of every cut.
3. **Find the opening.** The first line has to make people want the answer. Only move a line forward if the listener can still tell who said it, when and under what conditions. Greetings ("Hi everyone, today I want to share") can almost always go.
4. **Fix words and line breaks**, following the [caption rules](../../captions/SKILL.md).
5. **Mark the key words.** About one in every three or four lines, and no more than one in a line. Mark what makes people stop: figures, contrasts, conclusions. Not "very" or "really".
6. **Leave an ending.** Let the last line answer the opening, including any uncertainty. Use at most one call to action when requested. Recheck the edited script with `--anchors` as described in the editorial workflow.

Editing may make somebody clearer, but it may not change what they mean. Take away a "not", an "unless" or a "sometimes", and the sentence says something else. Leave those words in.

## What the engine refuses

Captions have to be what was really said, so these are stopped: a different figure, a "not" added or removed, a sentence nobody said, a rewrite in other words, a `?` that is still open, and Simplified characters in a Traditional Chinese caption.

If the person tells you about an exception (say they misspoke and want the right year), write exactly `confirmed` in the note column. That note applies only to the row they approved, including any automatic line wraps. If two rows share a source number, review each separately. In an automated workflow, the note still requires review of the current revision.
