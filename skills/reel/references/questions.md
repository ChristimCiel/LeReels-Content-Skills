# Three rounds of questions

Every question is multiple choice, and every question leaves room for their own words.

- **In Claude**, use the question tool (`AskUserQuestion` or a similar one) to show a card with four questions at most. The tool adds "Other" by itself, so don't add it as an option.
- **In Codex, or without such a tool**, number the questions, letter the options A B C D, and end with: "Just answer 1A 2B 3C, or say it in your own words."

Use whatever they said in their first message ("make it go wild", "it's for our brand account") and don't ask it again. The same goes for `~/.lereels/taste.md`.

They write in Chinese? Use the [Traditional Chinese wording](questions.zh-TW.md). In any other language, translate these.

## Round 1: as soon as the file arrives

| Question | Options | What you do with it |
|---|---|---|
| How strong should the effects be? | **Strong**: two or three effects in every scene, always something new<br>**Medium**: half effects, half talking<br>**Calm**: room to talk, effects only on the main points | `--energy high`, `normal`, `calm` |
| Which feeling do you like? | **Bold**: bold type, comic, sticker<br>**Clean**: clean, glass, poster, news flash<br>**Story**: cinema, notebook, retro, magazine<br>**Tech**: neon, pixel, interface | `--feel bold`, `clean`, `story`, `tech` |
| What should viewers do at the end? | **Comment**, **save**, **follow**, **send it to a friend** | `--goal comment`, `save`, `follow`, `share` (there are also `link` for a link in the bio and `remember` for nothing at all) |
| Anything you want in the picture? | **No, go ahead**<br>**Pictures or screenshots**<br>**A logo**<br>**My own music** | ask for the files and put them into the project folder |

The first time, the fourth question is this one instead:

> Setup downloads about 400 MB of tools and speech models. Editing runs locally. Your AI app can see files you share with it, including scripts and previews. May I download the tools?
> **Yes, download** / **Not now**

If they gave you a **sound recording**, the fourth question is:

> There is no picture yet. What should people see?
> **Moving words are fine** / **My photo** / **I have pictures for you**

## Round 2: after listening, together with the style sheet

1. **Which style?** A, B, C, D, with one sentence each about how it looks. If they like none of them, draw four more with `--again 1`. Don't try to talk them into one.
2. **Which opening line?** Write three, each built in a different way ([how](../../storyboard/SKILL.md)). Put the one you recommend first. It is the one already drawn on the sheet.
3. **Only if something was unclear:** names, numbers and years that the two listenings heard differently. Offer both versions as options, for example "Is the shop called **Harbor** or **Harper**?"

## Round 3: together with the storyboard

> Does this look right?
> **Yes, render it** / **Another style** / **Change one scene** / **More or fewer effects**

If the receipt lists lines they did not say, ask this on the same card. Quote three at most, the boldest first, and point to the receipt for the others:

> These lines are on the screen, but you didn't say them: "Stop blaming the beans", "Hotter is better?" Do you stand behind them?
> **Yes, keep them** / **Use my own words** / **Change some of them**

- **Another style**: `lereels looks FOLDER --again 1 --hook "the opening they chose"`. When they have chosen, write a new skeleton with `lereels plan … --force`, and carry your words and your own effects over.
- **Change one scene**: ask which one and how, and show only that scene afterwards (`lereels frames FOLDER 6`).
- **More or fewer effects**: change `energy` in `board.json`, then add or remove effects until `check` passes.
- **Use my own words**: the receipt shows the closest thing they said. Shorten that without changing what it means, and check again.

After three rounds, stop asking. Decide the rest yourself, and mention it in a sentence or two when you deliver.

## When you hand it over: one last question

> Should your next video start from this look?
> **Yes, keep it** / **No, draw a new one every time**

If yes, `lereels keep FOLDER`. The next style sheet then shows it first, next to three new ones. Don't ask again when they made this video with the look they kept.
