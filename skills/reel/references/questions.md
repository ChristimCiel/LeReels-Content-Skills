# Three rounds of questions

Use these cards only in Director. In Quick, make the creative choices yourself. Start in either route with the [one-sentence introduction](../../captions/references/editorial.md) in the creator's language. Leave room for their own words on every question.

- **In Claude**, use the question tool (`AskUserQuestion` or a similar one) to show a card with four questions at most. The tool adds "Other" by itself, so don't add it as an option.
- **In Codex, or without such a tool**, number the questions, letter the options A B C D, and end with: "Just answer 1A 2B 3C, or say it in your own words."

Use whatever they said in their first message ("make it go wild", "it's for our brand account") and don't ask it again. Use only preferences approved for this project.

They write in Chinese? Use the [Traditional Chinese wording](questions.zh-TW.md). In any other language, translate these.

## Round 1: as soon as the file arrives

| Question | Options | What you do with it |
|---|---|---|
| How strong should the effects be? | **Strong**: two or three effects in every scene, always something new<br>**Medium**: half effects, half talking<br>**Calm**: room to talk, effects only on the main points | `--energy high`, `normal`, `calm` |
| Which feeling do you like? | **Bold**: bold type, comic, sticker<br>**Clean**: clean, glass, poster, news flash<br>**Story**: cinema, notebook, retro, magazine<br>**Tech**: neon, pixel, interface | `--feel bold`, `clean`, `story`, `tech` |
| What should viewers do at the end? | **Comment**, **save**, **follow**, **send it to a friend**, **just remember the point** | `--goal comment`, `save`, `follow`, `share` (there are also `link` for a link in the bio and `remember` to end on the answer) |
| Anything you want in the picture? | **No, go ahead**<br>**Pictures or screenshots**<br>**A logo**<br>**My own music** | ask for the files and put them into the project folder |

The first time, the fourth question is this one instead:

> Setup downloads about 400 MB of tools and speech models. Editing runs locally. Your AI app can see files you share with it, including scripts and previews. May I download the tools?
> **Yes, download** / **Not now**

For a **sound recording**, ask about visuals instead of materials. If the fourth question was about setup, ask this separately after permission and before listening.

> There is no picture yet. What should people see?
> **Moving words are fine** / **My photo** / **I have pictures for you**

## Round 2: after listening, together with the style sheet

1. **Which style?** A, B, C, D, with one sentence each about how it looks. If they like none of them, draw four more with `--again 1`. Don't try to talk them into one.
2. **Which opening line?** Offer three approaches to the same point ([how](../../storyboard/SKILL.md)). Put the one you recommend first. It is the one already drawn on the sheet.
3. **Only if meaning is still unclear.** Re-listen first, then group unresolved items into one question with times and options. For example, “At 0:14, was the shop **Harbor**, **Harper** or something else?” If an ambiguity blocks the style sheet, ask it earlier and skip it here.

## Round 3: together with the storyboard

> Does this look right?
> **Yes, render it** / **Another style** / **Change one scene** / **More or fewer effects**

If the receipt lists lines they did not say, ask this on the same card. Quote three at most, the boldest first, and point to the receipt for the others:

> These lines are on the screen, but you didn't say them: "Stop blaming the beans", "Hotter is better?" Do you stand behind them?
> **Yes, keep them** / **Use my own words** / **Change some of them**

In the examples, replace `proof` with the active version. Omit `--from proof` for an unnamed plan.

- **Another style**. Copy first with `lereels variant FOLDER --from proof --name b` using an unused name. Run `lereels looks FOLDER --name b --again 1 --hook "the opening they chose"` on the copy. With permission, replan only that copy using `--name b --force`. Carry the chosen words and custom effects over.
- **Change one scene**: ask which one and how. Use `lereels variant FOLDER --from proof --name b` with an unused name. Edit only the copy, then show that scene with `lereels frames FOLDER 6 --name b` for scene six.
- **More or fewer effects**: make a variant as above and change `energy` in `b.json`. Recheck the copy. Include `--name b` in every subsequent check, preview and approved export.
- **Use my own words**: the receipt shows the closest thing they said. Shorten that without changing what it means, and check again.

After three rounds, decide the remaining style details. Still ask for any missing permissions, content decisions or approval to replace work or export.

## Only if they want to reuse the look

> Save this look for other versions of this recording?
> **Yes, keep it** / **No, draw a new one every time**

If yes, `lereels keep FOLDER --name proof` for the selected version. The next style sheet in this project shows it first, next to three new ones. Don't ask again when they made this video with the look they kept.
