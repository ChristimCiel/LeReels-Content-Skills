# Three rounds of questions

Use Director unless the creator explicitly delegates. Ask only for gaps. In Quick, make the creative choices yourself. Start in either route with the [one-sentence introduction](../../captions/references/editorial.md) in the creator's language. Leave room for their own words on every question.

- **In Claude**, use the question tool (`AskUserQuestion` or a similar one) to show a card with four questions at most. The tool adds "Other" by itself, so don't add it as an option.
- **In Codex, or without such a tool**, number the questions, letter the options A B C D, and end with: "Just answer 1A 2B 3C, or say it in your own words."

Use whatever they said in their first message ("make it go wild", "it's for our brand account") and don't ask it again. Use only preferences approved for this project.

They write in Chinese? Use the [Traditional Chinese wording](questions.zh-TW.md). In any other language, translate these.

## Round 1: when the recording is selected

If the direction is open, ask one short question and wait. Adapt this to their audience and language. Pick two or three options that fit the request. Let them combine directions or name a reference and what they love or want to avoid.

> How should this feel to your viewers? A · Intimate, with natural pauses and quiet type. B · Clear and practical, with a diagram building as you speak. C · Playful, with brisk cuts and punchlines landing on your words. D · You choose after listening. Your own direction is welcome.

Use the rows below to translate their answer into settings. Ask only about missing choices that change the edit. Bundle permissions and the audio visual choice where possible. If a tool limits options, group related answers or use plain text. Never preselect consent.

| Question | Options | What you do with it |
|---|---|---|
| How strong should the effects be? | **Strong**: two or three effects in every scene, always something new<br>**Medium**: half effects, half talking<br>**Calm**: room to talk, effects only on the main points | `--energy high`, `normal`, `calm` |
| Which feeling do you like? | **Bold**: bold type, comic, sticker<br>**Clean**: clean, glass, poster, news flash<br>**Story**: cinema, notebook, retro, magazine<br>**Tech**: neon, pixel, interface | `--feel bold`, `clean`, `story`, `tech` |
| What should viewers do at the end? | **Comment**, **save**, **follow**, **send it to a friend**, **just remember the point** | `--goal comment`, `save`, `follow`, `share` (there are also `link` for a link in the bio and `remember` to end on the answer) |
| Anything you want in the picture? | **No, go ahead**<br>**Pictures or screenshots**<br>**A logo**<br>**My own music** | ask for the files and put them into the project folder |

If setup is needed, reserve a slot for permission:

> Setup downloads about 400 MB of tools and speech models. Editing runs locally. Your AI app can see files you share with it, including scripts and previews. May I download the tools?
> **Yes, download** / **Not now**

For a **sound recording**, replace the materials question with this choice. If they delegate, use moving type. Confirm any portrait before listening.

> There is no picture yet. What should people see?
> **Animate key phrases in my voice** / **Use my portrait** / **Cut to my pictures at key words** / **Design a diagram from what I say**

## Round 2: after listening, together with the style sheet

Give the point in their words and recommend one treatment. Explain which spoken detail will move, when it happens and why. Include this with the choices, so they can correct the interpretation before you build.

1. **Which style?** A, B, C, D, with one sentence each about how it looks. If they like none of them, draw four more with `--again 1`. Don't try to talk them into one.
2. **Which opening line?** Offer three approaches to the same point ([how](../../storyboard/SKILL.md)). Put the one you recommend first. It is the one already drawn on the sheet.
3. **Only if meaning is still unclear.** Re-listen first, then group unresolved items into one question with times and options. For example, “At 0:14, was the shop **Harbor**, **Harper** or something else?” If an ambiguity blocks the style sheet, ask it earlier and skip it here.

## Round 3: together with the storyboard

> Does this look right?
> **Yes, render it** / **Another style** / **Change one scene** / **More or fewer effects**

If the receipt lists lines they did not say, ask this on the same card. Quote three at most, the boldest first, and point to the receipt for the others:

> Do you stand behind this new wording? (Quote their actual receipt here.)
> **Yes, keep them** / **Use my own words** / **Change some of them**

For each change, run `lereels variant FOLDER --from proof --name b` with an unused name and edit only the copy. Replace `proof` with the active version. Omit `--from proof` in both variant and compare for an unnamed source.

- **Another style**. Run `lereels looks FOLDER --name b --again 1 --hook "the opening they chose"`. With permission, replan the copy using the selected `--look` and `--name b --force`.
- **Change one scene**. Ask which one and how. Show the edit with `lereels frames FOLDER 6 --name b` for scene six.
- **More or fewer effects**. Changing `energy` alone leaves existing effects in place. Ask before replacing the copied storyboard. For more effects with a recall goal and normal pace, run `lereels plan FOLDER --name b --energy high --goal remember --pace normal --force`. For fewer, try `--energy calm`. Use the actual goal, pace, framing and opening. After replanning, restore chosen wording and custom effects.
- **Use my own words**. Shorten the closest spoken line on the receipt without changing its meaning.

Run `lereels compare FOLDER --from proof --name b` and verify the requested change. Check and preview with `--name b`, then show the storyboard and receipt again. Export that version only after approval.

After three rounds, decide the remaining style details. Still ask for any missing permissions, content decisions or approval to replace work or export.

## Only if they want to reuse the look

> Save this look for other versions of this recording?
> **Yes, keep it** / **No, draw a new one every time**

If yes, `lereels keep FOLDER --name proof` for the selected version. The next style sheet in this project shows it first, next to three new ones. Don't ask again when they made this video with the look they kept.
