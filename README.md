<h1 align="center">
  <img src=".claude-plugin/icon.png" width="82" alt="LeReels"><br>
  LeReels Content&nbsp;Skills
</h1>

<p align="center">
  <b>Turn one take into a captioned Reel.</b><br>
  Edit English or Mandarin speech with Claude Code, Codex or the local commands.<br>
  <sub>Public preview · No social account required.</sub>
</p>

<p align="center">
  <b>English</b> &nbsp;·&nbsp; <a href="docs/zh-TW/README.md">繁體中文</a> &nbsp;·&nbsp; <a href="#render-the-sample">First preview</a> &nbsp;·&nbsp; <a href="#captions-and-framing">Captions</a> &nbsp;·&nbsp; <a href="#choose-a-skill">Skills</a>
</p>

<p align="center">
  <a href="#install-the-plugin"><img src="docs/images/button-quickstart.svg" height="48" alt="Quickstart"></a>&nbsp;
  <a href="examples/coffee/reel.mp4?raw=true"><img src="docs/images/button-demo.svg" height="36" alt="Watch the demo with sound"></a>&nbsp;
  <a href="#examples"><img src="docs/images/button-examples.svg" height="36" alt="View examples"></a>&nbsp;
  <a href="#contribute"><img src="docs/images/button-contribute.svg" height="36" alt="Contribute"></a>
</p>

## Install the plugin

**Choose one assistant.** Run its line once in your terminal (WSL on Windows). Already installed? [Check or update your plugin](#plugin-help).

**Claude Code** · 2.1.292+ · install tested on 2.1.358

```sh
claude plugin install lereels --marketplace ChristimCiel/LeReels-Content-Skills
```

**Codex CLI** · requires `codex plugin` · install tested on 0.172.0-alpha.2

```sh
codex plugin marketplace add ChristimCiel/LeReels-Content-Skills && codex plugin add lereels@lereels-content-skills
```

**Start a new session** with `claude` or `codex` in the folder with your recording. Replace the filename and language in this message.

```text
Use LeReels to edit my English recording my-take.mp4 into a captioned Reel. Pick the opening and keep my wording. Show me the storyboard and any new text before export.
```

Start with **one English or Mandarin recording** (MP4, MOV, M4A, MP3 or WAV). For photos, record a voice-over first.

On first use, the assistant asks before downloading tools and speech models (about 400 MB for one language). Once you agree, it handles setup and checks that the language is ready. **No ZIP needed.**

Transcription and rendering run locally. Your AI app may send transcripts, preview frames or attached recordings to its provider. For sensitive material or the coffee exercise, use [manual setup](#set-it-up) and keep files out of chat.

<p align="center">
  <img src="docs/images/demo.gif" width="560" alt="The original coffee lesson on the left and the edited video on the right. A thermometer rises to 92 degrees as the presenter gives the brewing temperature.">
</p>

<p align="center">
  <a href="examples/coffee/take.mp4?raw=true">Take · 42 s</a> &nbsp; → &nbsp; <a href="examples/coffee/reel.mp4?raw=true"><b>Reel · 30 s with audio</b></a><br>
  <sub>Red marks show the cuts. The demo uses an illustrated presenter and synthetic speech.</sub>
</p>

<p align="center">
  <a href="CHANGELOG.md"><img src="docs/images/badge/version-0.5.3.svg" alt="Version 0.5.3"></a>
  <a href="LICENSE.md"><img src="docs/images/badge/license.svg" alt="FSL-1.1-ALv2"></a>
  <a href="CONTRIBUTING.md"><img src="docs/images/badge/contributing.svg" alt="Contributions start with an issue"></a>
</p>

| I want to… | Start here |
|---|---|
| See a first cut without sharing a recording | [Set up one language](#set-it-up), then [try the coffee lesson](#render-the-sample). |
| Edit my own recording | [Ask for Quick or Director](#use-an-ai-assistant). Review the storyboard and any new wording before export. |
| Get subtitles only | [Choose a separate SRT or a captioned MP4](#captions-and-framing). |
| Improve a caption break | [Show the expected split](#contribute) with an invented sentence. |

## Examples

When the speaker says “92 degrees,” a thermometer rises. Keep that idea, change the look, or trace the number back to the recording. Select a card to explore the details.

<p align="center">
  <a href="examples/coffee/board.json"><img src="docs/images/card-effects.webp" width="31%" alt="Inspect the thermometer effect in the example storyboard"></a>
  <a href="docs/images/hundred.jpg"><img src="docs/images/card-look.webp" width="31%" alt="Explore 100 opening designs from the same take"></a>
  <a href="docs/images/receipt.jpg"><img src="docs/images/card-receipt.webp" width="31%" alt="Check the titles against the original words"></a>
</p>

<p align="center">
  <a href="docs/images/four-looks.jpg">Four looks</a> &nbsp;·&nbsp; <a href="docs/images/voice-only.jpg">Audio-only storyboard</a> &nbsp;·&nbsp; <a href="examples/coffee/README.md">Inside the edit</a>
</p>

## Use an AI assistant

Your assistant [directs the cut, writes titles and checks captions](skills/captions/references/editorial.md). It listens for one point the recording supports, keeps the qualifications and checks the words against the audio. It edits a copy and groups any remaining questions about meaning into one message. You can answer in plain language.

**Words that sound alike.** Your assistant checks each occurrence against the point of the recording and another passage. In a baking lesson it might change “dust the board with flower” to “dust the board with flour” while keeping “a flower on the table.” It applies supported corrections to a new script, keeps the original timing and flags uncertain readings for review. No extra AI key is required.

The manual CLI keeps the raw transcript. With an assistant, [contextual proofreading](skills/captions/references/editorial.md#apply-supported-spellings-once) adds a spelling check before the cut. Review the copy before export, especially names, quantities and limits.

Choose **Quick** to see a first cut. Choose **Director** to pick the pace, style and one of three openings for the same point. Both pause for your review before export. For subtitles alone, the assistant keeps every passage in order. The first portrait draft keeps the full width of a landscape recording.

**Keep recordings and projects outside the plugin and source folders.** Plugin managers can copy the entire source into a cache.

<p align="center">
  <a href="AGENTS.md"><img src="docs/images/button-docs.svg" height="36" alt="Read the docs"></a>
</p>

## Choose a skill

| Skill | When to use it |
|---|---|
| [reel](skills/reel/SKILL.md) | Request a first cut with Quick or make [three rounds of choices](skills/reel/references/questions.md) in Director. |
| [rough-cut](skills/rough-cut/SKILL.md) | Remove pauses, restarts and filler words. Keep captions and skip visual effects. |
| [captions](skills/captions/SKILL.md) | Export an SRT or burn in English or [Traditional Chinese captions](skills/captions/references/traditional-chinese.md). |
| [storyboard](skills/storyboard/SKILL.md) | Plan the opening, scene order, timing and ending in [board.json](skills/storyboard/references/board.md). |
| [effects](skills/effects/SKILL.md) | Sync motion and sound to spoken words or build an effect from [layers](skills/effects/references/layers.md). |
| [check](skills/check/SKILL.md) | Review cuts, text, framing and audio. Get a list of issues with timestamps. |
| [publish](skills/publish/SKILL.md) | [Prepare a post](#share-your-video) for Instagram Reels, YouTube or Threads. Rehearse locally and decide whether to send it. |

The engine includes 14 art directions, 37 effects and 31 sounds. Compare [four treatments of the same line](docs/images/four-looks.jpg) or watch the [voice-only edit](examples/coffee/voice-only/reel.mp4?raw=true).

## Plugin help

- **Missing command or skill?** Check `claude plugin list` or `codex plugin list` for an enabled `lereels@lereels-content-skills`. If your CLI lacks the command or flag, update it or use [manual setup](#set-it-up).
- **Already ran `npx skills add`?** It can copy the skills without the engine. Give your assistant the [recovery guide](skills/reel/references/install.md). It checks for a matching local copy first and asks before downloading the kit outside your project. You can skip the plugin install.
- **Switching from a local copy?** In Claude Code, stop using `--plugin-dir`. In Codex, check `codex plugin marketplace list --json`. Only if `lereels-content-skills` points to your old local copy, remove that plugin with `codex plugin remove lereels@lereels-content-skills`, then its source with `codex plugin marketplace remove lereels-content-skills`. Run the [install line](#install-the-plugin) once.
- **Setup stopped?** Ask LeReels to run `doctor` for the recording language. Check disk space, network access and write permission for `~/.lereels`. If a language model is missing, install just that language. If a Python package is broken, back up only the `env` folder before rebuilding it. Keep models and projects in place.

<details>
<summary><b>Update a GitHub installation or remove the plugin</b></summary>

Run only the update for your assistant, then open a fresh session.

**Claude Code**

```sh
claude plugin marketplace update lereels-content-skills && claude plugin update lereels@lereels-content-skills
```

**Codex CLI**

```sh
codex plugin marketplace upgrade lereels-content-skills && codex plugin add lereels@lereels-content-skills
```

To uninstall, use `claude plugin uninstall lereels@lereels-content-skills` or `codex plugin remove lereels@lereels-content-skills`. After all jobs stop, back up your projects, including hidden `.work` folders. To remove local tools, move the dedicated `~/.lereels` directory (or your `LEREELS_HOME`) and any downloaded source copy to the trash. Deleting local publishing records also removes duplicate protection.

Use a separate OS account on shared computers. Check old plugin caches and hidden `.lereels-*` folders beside projects for leftover files.

</details>

## Set it up

**Manual setup for the source ZIP.** [Download ZIP](https://github.com/ChristimCiel/LeReels-Content-Skills/archive/refs/heads/main.zip) and unzip it. Open a terminal in the folder with `AGENTS.md`, `engine/` and `skills/`. **All `engine/lereels` commands on this page run from this folder.** If you use the plugin, your assistant runs them for you.

The local workflow was tested on Linux. On macOS or WSL, try the sample through export before editing personal footage. Use WSL on Windows.

Install `curl` for model downloads. You also need `uv` or Python 3.11–3.14 with `venv` and `pip`. If the archive lost file permissions, run `chmod +x engine/test.sh engine/lereels`. The first run downloads dependencies and speech models into `~/.lereels` by default.

**Choose one language.** Run the two commands in that row in order. Download sizes exclude dependencies.

| Speech | Install | Check |
|---|---|---|
| English · 267 MB | `engine/lereels setup --lang en` | `engine/lereels doctor --lang en` |
| Mandarin · 241 MB | `engine/lereels setup --lang zh` | `engine/lereels doctor --lang zh` |

If FFmpeg is missing or lacks H.264 encoding, add `--ffmpeg` to the setup command. Run the same language check again. When you see `READY` for the chosen language, [try the sample](#render-the-sample).

## Render the sample

You can try the bundled lesson without an AI assistant. The [prepared edit](examples/coffee/README.md) shows one possible result. Your own cuts, line numbers and style can differ. Keep the script and board from the same transcription. For personal footage, replace `coffee.reel` throughout with a private project path outside this folder.

**1. Transcribe one take.** Make sure `coffee.reel` does not already exist. Run only the command for the language you installed.

| Speech | Command |
|---|---|
| English | `engine/lereels listen examples/coffee/take.mp4 --lang en --out coffee.reel` |
| Mandarin | `engine/lereels listen docs/zh-TW/take.mp4 --lang zh --out coffee.reel` |

**2. Check the words.** Run `engine/lereels proofread coffee.reel --json`. Review the proposed `repairs`, then run `engine/lereels proofread coffee.reel --save-as proof` once. This creates `coffee.reel/proof.txt` and leaves `script.txt` intact. Play the take alongside the copy. Edit only the copy, keeping the IDs of retained lines.

- **English cut** · Trim just “Um” around 5.2 s. Remove the false start “First, dial your kettle” at 9.7 s. Keep the complete instruction starting at 12.0 s.
- **Mandarin cut** · Even unflagged lines can be wrong. Check 「手沖咖啡」 at 0.7 s, 「調到92度」 at 16.6 s, 「悶蒸」 at 24.7 s and 「注水」 at 26.2 s. For this sample edit, you can cut the introduction and restart from 7.1 s up to the complete first step at 15.0 s. Don't guess the name at 7.1 s. Listen to the question at 44.1 s and keep the question mark with 「都用幾度的水？」.

For another reading, use `engine/lereels proofread coffee.reel --name proof --relisten 001,003 --json` with IDs from your report. Clear only resolved notes. If a `?` note remains on a retained line, ask the speaker before proceeding. Never add `confirmed` to bypass a check.

**Resume** with `engine/lereels proofread coffee.reel --name proof --json`. Review the edited lines or ask your assistant to continue from this copy. If `proof.json` already exists, skip planning and resume at `check`.

**3. Make a storyboard.** Run these commands once the transcript is ready.

```sh
engine/lereels plan coffee.reel --name proof --energy calm --goal remember &&
engine/lereels check coffee.reel --name proof &&
engine/lereels preview coffee.reel --name proof
```

If `check` reports `FIX`, correct the line in `proof.txt` or the scene in `proof.json`, then repeat `check` and `preview`. Open `coffee.reel/proof-preview.jpg` to see the sequence. Use `coffee.reel/proof-receipt.jpg` to compare titles and labels against the recording. In the prepared English example, “92 degrees” comes from the speaker. “Stop blaming the beans” is an editorial suggestion.

![Nine scenes in the coffee storyboard with timing, captions and effects.](docs/images/storyboard.jpg)

[View the sample receipt](docs/images/receipt.jpg) · [Learn how to edit script.txt](skills/reel/references/script.md)

**4. Export after review.** Confirm uncertain details with the speaker and [check the frame](#captions-and-framing). When the cut and on-screen wording are approved, run the final render.

```sh
engine/lereels render coffee.reel --name proof
```

In `coffee.reel/`, open `proof.mp4` (1080 × 1920), `proof.srt` (captions), `proof-cover.jpg` (cover) and `proof-receipt.jpg` (text review). Check the render report for audio, frame and timing issues.

<p align="center">
  <b>Curious about LeReels for your next video?</b><br>
  See examples and join the waitlist on our website. You can keep editing and exporting locally without a LeReels account.
</p>

<p align="center">
  <a href="https://lereels.com/"><img src="docs/images/button-beta.svg" height="40" alt="Explore LeReels Beta"></a><br>
  <sub>To hide the suggestion in your terminal, set <code>LEREELS_NO_SUGGESTIONS=1</code>.</sub>
</p>

### Try a different opening

Copy the edit with the same script, look and seeds. Use an unused name such as `b`.

```sh
engine/lereels variant coffee.reel --from proof --name b
```

Edit the opening text in `coffee.reel/b.json`, then compare and review the copy.

```sh
engine/lereels compare coffee.reel --from proof --name b &&
engine/lereels check coffee.reel --name b &&
engine/lereels preview coffee.reel --name b
```

The comparison shows changed on-screen text. Return to the first cut with `--name proof`. See [editing and review](docs/review.md) for version names, saved styles and `check --json`.

## Captions and framing

Read each cue with its neighbors. Keep a comparison or result together when it fits. In the Mandarin lesson, 「很多人以為」 leads into 「水越燙越香」. Check the last question against the audio before approving the closing title.

A cue is one timed line. Aim for **6 English words** per cue, with a maximum of **7**. Use **at most 7 Chinese characters**. Split sooner if the text looks crowded on a phone. Start a new cue at every punctuation break, even in manual edits. Keep `?` and `!` with the preceding words. Preserve marks inside `it's`, `3.5`, `1,200` and `2:30`.

> `Wait, is it bitter? Try again!` → `Wait` → `is it bitter?` → `Try again!`

| Goal | After transcribing and checking the script |
|---|---|
| SRT for the original | Use the uncut `script.txt`, with all rows in order. Run `engine/lereels srt coffee.reel --pace original`. Load `captions.srt` alongside the take. For corrections, use an uncut named copy and add its `--name` to the command. |
| Video with captions only | In a fresh project, keep every row in `proof.txt` in order. Run `engine/lereels plan coffee.reel --name proof --captions`. Pauses stay by default. Check and preview before rendering. Use `--name proof` throughout. The preview includes `proof-receipt.jpg`. |
| SRT for the edited video | Use `proof.srt` beside the corresponding `proof.mp4`. Its timing follows the cut. |

**Check on a phone.** On a 1080 × 1920 frame, keep important text and graphics inside **x = 60–1020, y = 150–1540**, measured from the top left. Align related labels along one edge or center line. New plans use this [safe area](docs/review.md#review-the-frame). For older boards, try `"safe_area": true` on a copy. Inspect moving text and transitions in the destination app. Instagram Reels, YouTube Shorts and TikTok controls vary, so these margins cannot guarantee visibility.

New plans keep the full width of landscape footage. Check text near both edges and in small insets. For a closer crop, try `--framing crop` on a separate plan.

## Share your video

**Instagram Reels · YouTube · Threads**

Share through the platform app without any API setup. Or ask for three drafts, review the audience and settings for each one, then rehearse with the sample. This command needs no token and posts nothing.

```sh
engine/lereels publish examples/coffee/reel.mp4 --platform youtube --rehearse
```

Finish each text field with `/end` on a separate line. For YouTube, enter a one-line title, then `/end`. Enter the description next or type `/end` again to skip it.

With the optional API workflow, YouTube accepts your local file. Instagram and Threads need a direct HTTPS video link that Meta can read. Keep credentials in your private terminal. Confirm each post separately. After approval, the tool downloads and checks the linked MP4 before Meta fetches it independently. If interrupted, check local records with `--status` and verify the account before retrying.

<p align="center">
  <a href="docs/publishing.md"><img src="docs/images/button-publish.svg" height="42" alt="Publishing guide"></a><br>
  <a href="docs/zh-TW/publishing.md">繁體中文</a>
</p>

## Contribute

For a caption issue, include the language, an invented sentence and the desired cues. For example, `First, weigh 25 grams.` should give `First` → `weigh 25 grams`. If invited to contribute a patch, add a test for that split and update both language guides.

<p align="center">
  <a href="CONTRIBUTING.md"><img src="docs/images/button-contribute.svg" height="40" alt="Read the contribution guide"></a>
</p>

<p align="center">
  <a href="https://github.com/ChristimCiel/LeReels-Content-Skills/issues/new?template=01-problem.yml">Report a bug</a> &nbsp;·&nbsp; <a href="https://github.com/ChristimCiel/LeReels-Content-Skills/issues/new?template=02-idea.yml">Suggest a change</a> &nbsp;·&nbsp; <a href="https://github.com/ChristimCiel/LeReels-Content-Skills/issues/new?template=03-language.yml">Request a language</a>
</p>

Open an issue first. Please use only the bundled example or invented material. Keep recordings, transcripts, screenshots and logs on your device.

## Project details

**Version:** 0.5.3 · Source-available under [FSL-1.1-ALv2](LICENSE.md) · [Third-party notices](THIRD_PARTY.md) · [Trademarks](TRADEMARKS.md)
