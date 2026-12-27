# How to edit the script

## The format

```
number | second | caption | note
012 | 24.6 | pour it slowly | ? pour / poor
```

- **Number**: where this line is in the recording. Never change it, and never make up a new one.
- **Second**: only for people. It may be empty.
- **Caption**: what appears on the screen. One short line, without commas or full stops: about 16 letters, or 8 Chinese characters.
- **Note**: a remark from the engine. Delete it once it is settled.

| What you want | How to write it |
|---|---|
| Cut a line | delete the whole line |
| Cut a part of a line | delete those words from the caption (the sound is only cut from three words in a row, except for fillers) |
| Fix a typo | change the caption |
| Split a caption in two | write its number on two lines in a row |
| Join two lines | write `012+013` as the number |
| Change the order | move the whole line |
| Move a word to the line before or after | just move it, the engine recognizes it |
| Emphasize | put asterisks around it: `*not the beans*` |

## The engine's notes

- `? this / that`: the two listenings heard different words. Decide from the context. If it is a year, an amount or a person's name, ask. Deleting the note means that you have decided.
- `? “…” may be missing before “…”`: the first listening may have skipped a word, often a brand or a name.
- `? “…” may not have been said`: only one of them heard it.
- `= said again in 014`: the same words come again later. Usually only the last take stays, because that is the one the speaker was happy with. If the first one has more life, keep that one instead.
- `~ um`: a filler. Delete it.

## In this order

1. **Read it all once**, and say in one sentence what this video is about. If you can't, ask the person first.
2. **Delete repeats and detours.** After every cut, make sure that what comes before still leads into what comes after.
3. **Find the opening.** The first line has to make people want the answer. If the strongest line is in the middle, move it to the front and make sure the rest still follows. Greetings ("Hi everyone, today I want to share") can almost always go.
4. **Fix words and line breaks**, following the [caption rules](../../captions/SKILL.md).
5. **Mark the key words.** About one in every three or four lines, and no more than one in a line. Mark what makes people stop: figures, contrasts, conclusions. Not "very" or "really".
6. **Leave an ending.** The last line gives the viewer one thing to do or one question. Don't let it drag.

Editing may make somebody clearer, but it may not change what they mean. Take away a "not", an "unless" or a "sometimes", and the sentence says something else. Leave those words in.

## What the engine refuses

Captions have to be what was really said, so these are stopped: a different figure, a "not" added or removed, a sentence nobody said, a rewrite in other words, a `?` that is still open, and Simplified characters in a Traditional Chinese caption.

If the person tells you about an exception (say they misspoke and want the right year), write exactly `confirmed` in the note column. That note applies only to the row they approved, including any automatic line wraps. If two rows share a source number, review each separately. In an automated workflow, the note still requires review of the current revision.
