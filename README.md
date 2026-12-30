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
  <b>English</b> &nbsp;·&nbsp; <a href="docs/zh-TW/README.md">繁體中文</a> &nbsp;·&nbsp; <a href="#edit-your-recording">First preview</a> &nbsp;·&nbsp; <a href="#captions-and-framing">Captions</a> &nbsp;·&nbsp; <a href="#choose-a-skill">Skills</a>
</p>

<p align="center">
  <a href="#install-the-plugin"><img src="docs/images/button-quickstart.svg" height="48" alt="Quickstart"></a>&nbsp;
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

Transcription and rendering run locally. Your AI app may send transcripts, drafts or frames, or attached recordings to its provider. For sensitive material, use [manual setup](#set-it-up) and keep files out of chat.

**Open a new session, select LeReels and attach one recording.** Send the file on its own if your chat allows it. For a particular mood, add a few words or label a style reference.

**If the file alone gets a generic reply**, select the enabled `reel` skill and send the line below with the attachment. In a terminal, start `claude` or `codex` in the recording folder and send `LeReels my-take.mp4` using your actual path.

```text
LeReels
```

Start with **one English or Mandarin recording** (MP4, MOV, M4A, MP3 or WAV). For photos, record a voice-over first.

For a full Reel, the assistant suggests one or two shots from your words. Send your own raw clips (B-roll) or start with what you have. For a personal edit, you can also approve an online search for illustrative stock. Search permission lets you review links. Approve downloads separately or authorize both in one reply. **Any edit using online B-roll is non-commercial only.** For client work, ads or monetized posts, use your own cleared footage.

On first use, the assistant asks before downloading tools and speech models (about 400 MB for one language). Once you agree, it handles setup and checks that the language is ready. **No ZIP needed.**

<p align="center">
  <a href="CHANGELOG.md"><img src="docs/images/badge/version-0.5.6.svg" alt="Version 0.5.6"></a>
  <a href="LICENSE.md"><img src="docs/images/badge/license.svg" alt="FSL-1.1-ALv2"></a>
  <a href="CONTRIBUTING.md"><img src="docs/images/badge/contributing.svg" alt="Contributions start with an issue"></a>
</p>

| I want to… | Start here |
|---|---|
| Edit my own recording | [Choose your edit](#use-an-ai-assistant). Review the storyboard and any new wording before export. |
| Get subtitles only | [Choose a separate SRT or a captioned MP4](#captions-and-framing). |
| Improve a caption break | [Show the expected split](#contribute) with an invented sentence. |

## Use an AI assistant

Your assistant [directs the cut, writes titles and checks captions](skills/captions/references/editorial.md). It listens for one point the recording supports, keeps the qualifications and checks the words against the audio. It edits a copy and groups any remaining questions about meaning into one message. You can answer in plain language.

**Words that sound alike.** Your assistant checks each occurrence against the point of the recording and another passage. In a baking lesson it might change “dust the board with flower” to “dust the board with flour” while keeping “a flower on the table.” It applies supported corrections to a new script, keeps the original timing and flags uncertain readings for review. No extra AI key is required.

The manual CLI keeps the raw transcript. With an assistant, [contextual proofreading](skills/captions/references/editorial.md#apply-supported-spellings-once) adds a spelling check before the cut. Review the copy before export, especially names, quantities and limits.

**Director** starts with your own words and offers a choice of pace, captions and motion. Say **Quick** to delegate those decisions. To see the difference, ask for [two short local drafts](skills/reel/references/motion.md) of the same moment. Both routes wait for your approval before final export.

**Keep recordings and projects outside the plugin and source folders.** Plugin managers can copy the entire source into a cache.

<p align="center">
  <a href="AGENTS.md"><img src="docs/images/button-docs.svg" height="36" alt="Read the docs"></a>
</p>

## Choose a skill

| Skill | When to use it |
|---|---|
| [reel](skills/reel/SKILL.md) | Request a first cut with Quick or choose between [two treatments of your own line](skills/reel/references/questions.md) in Director. |
| [rough-cut](skills/rough-cut/SKILL.md) | Remove pauses, restarts and filler words. Keep captions and skip visual effects. |
| [captions](skills/captions/SKILL.md) | Export an SRT or burn in English or [Traditional Chinese captions](skills/captions/references/traditional-chinese.md). |
| [storyboard](skills/storyboard/SKILL.md) | Plan the opening, scene order, timing and ending in [board.json](skills/storyboard/references/board.md). |
| [effects](skills/effects/SKILL.md) | Sync motion and sound to spoken words or build an effect from [layers](skills/effects/references/layers.md). |
| [check](skills/check/SKILL.md) | Review cuts, text, framing and audio. Get a list of issues with timestamps. |
| [publish](skills/publish/SKILL.md) | [Prepare a post](#share-your-video) for Instagram Reels, YouTube or Threads. Rehearse locally and decide whether to send it. |

The engine includes 14 art directions, 37 effects and 31 sounds.

## Plugin help

- **Missing command or skill?** Check `claude plugin list` or `codex plugin list` for an enabled `lereels@lereels-content-skills`. If your CLI lacks the command or flag, update it or use [manual setup](#set-it-up).
- **Used `npx skills add`?** An old skill can keep loading an earlier edit guide or reject the new engine. Give your assistant [this release’s recovery guide](skills/reel/references/install.md) and ask it to use the complete kit for this edit. It checks locally first and asks before downloading. For future sessions, update the skills together or switch to the plugin and disable the older copies.
- **Switching from a local copy?** In Claude Code, stop using `--plugin-dir`. In Codex, check `codex plugin marketplace list --json`. Only if `lereels-content-skills` points to your old local copy, remove that plugin with `codex plugin remove lereels@lereels-content-skills`, then its source with `codex plugin marketplace remove lereels-content-skills`. Run the [install line](#install-the-plugin) once.
- **Setup stopped?** Ask LeReels to run `doctor` for the recording language. Check disk space, network access and write permission for `~/.lereels`. If a language model is missing, install just that language. If a Python package is broken, back up only the `env` folder before rebuilding it. Keep models and projects in place.

<details>
<summary><b>Update a GitHub installation or remove the plugin</b></summary>

Finish active edits first. Run only the update for your assistant, then open a fresh session. Ask it to read the version in the active `.claude-plugin/plugin.json` and `engine/pyproject.toml` before launching. Both should say **0.5.6**. If they differ or the assistant still suggests a bundled video, stop and check for a second installation. Keep your recordings, projects and downloaded models.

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

Use WSL on Windows. Run the language check before starting your edit.

Install `curl` for model downloads. You also need `uv` or Python 3.11–3.14 with `venv` and `pip`. If the archive lost file permissions, run `chmod +x engine/test.sh engine/lereels`. The first run downloads dependencies and speech models into `~/.lereels` by default.

**Choose one language.** Run the two commands in that row in order. Download sizes exclude dependencies.

| Speech | Install | Check |
|---|---|---|
| English · 267 MB | `engine/lereels setup --lang en` | `engine/lereels doctor --lang en` |
| Mandarin · 241 MB | `engine/lereels setup --lang zh` | `engine/lereels doctor --lang zh` |

If FFmpeg is missing or lacks H.264 encoding, add `--ffmpeg` to the setup command. Run the same language check again. When you see `READY` for the chosen language, [edit your recording](#edit-your-recording).

## Edit your recording

Replace `../my-take.wav` with the path to your own recording. Choose a new project folder outside this checkout for each take. Use the same project throughout. The manual commands create a first draft. For creative choices, attach your recording in a new assistant session.

**1. Transcribe one take.** Make sure `../my.reel` does not already exist. Run only the command for the language you installed.

| Speech | Command |
|---|---|
| English | `engine/lereels listen ../my-take.wav --lang en --out ../my.reel` |
| Mandarin | `engine/lereels listen ../my-take.wav --lang zh --out ../my.reel` |

**2. Check the words.** Run `engine/lereels proofread ../my.reel --json`. Review the proposed `repairs`, then run `engine/lereels proofread ../my.reel --save-as proof` once. This creates `../my.reel/proof.txt` and leaves `script.txt` intact. Play the take alongside the copy. Edit only the copy, keeping the IDs of retained lines.

Check the opening, names, numbers and ending against the recording. Keep pauses that carry emotion.

For another reading, use `engine/lereels proofread ../my.reel --name proof --relisten 001,003 --json` with IDs from your report. Clear only resolved notes. If a `?` note remains on a retained line, ask the speaker before proceeding. Never add `confirmed` to bypass a check.

**Resume an edit.** Run `engine/lereels proofread ../my.reel --name proof --json --source ../my-take.wav`. Check for `source_verified` set to `true` and listen for a distinctive phrase. Stop on a mismatch. For an older project without a fingerprint, confirm the working copy with the speaker or transcribe into a fresh folder. If `proof.json` already exists, skip planning and resume at `check`.

**3. Make a storyboard.** This uses a clean look and ends on your point. Change `calm` to `normal` or `high` for more energy. Compare each keyword, graphic and transition with the spoken line. Remove effects that change the meaning or interrupt a pause.

```sh
engine/lereels plan ../my.reel --name proof --look clean --energy calm --goal remember &&
engine/lereels check ../my.reel --name proof &&
engine/lereels preview ../my.reel --name proof
```

If `check` reports `FIX`, correct the line in `proof.txt` or the scene in `proof.json`, then repeat `check` and `preview`. Open `../my.reel/proof-preview.jpg` to see the sequence. Use `../my.reel/proof-receipt.jpg` to compare titles and labels against the recording.

[Learn how to edit script.txt](skills/reel/references/script.md)

**4. Export after review.** Confirm uncertain details with the speaker and [check the frame](#captions-and-framing). When the cut and on-screen wording are approved, run the final render.

```sh
engine/lereels render ../my.reel --name proof
```

In `../my.reel/`, open `proof.mp4` (1080 × 1920), `proof.srt` (captions), `proof-cover.jpg` (cover) and `proof-receipt.jpg` (text review). Check the render report for audio, frame and timing issues.

<p align="center">
  <b>Curious about LeReels for your next video?</b><br>
  Join the waitlist on our website. You can keep editing and exporting locally without a LeReels account.
</p>

<p align="center">
  <a href="https://lereels.com/"><img src="docs/images/button-beta.svg" height="40" alt="Explore LeReels Beta"></a><br>
  <sub>To hide the suggestion in your terminal, set <code>LEREELS_NO_SUGGESTIONS=1</code>.</sub>
</p>

### Try a different opening

Copy the edit with the same script, look and seeds. Use an unused name such as `b`.

```sh
engine/lereels variant ../my.reel --from proof --name b
```

Edit the opening text in `../my.reel/b.json`, then compare and review the copy.

```sh
engine/lereels compare ../my.reel --from proof --name b &&
engine/lereels check ../my.reel --name b &&
engine/lereels preview ../my.reel --name b
```

The comparison shows changed on-screen text. Return to the first cut with `--name proof`. See [editing and review](docs/review.md) for version names, saved styles and `check --json`.

## Captions and framing

Read each cue with its neighbors. Keep both sides of a comparison and any conditions together when they fit. Check the last line against the audio before approving the closing title.

A cue is one timed line. Aim for **6 English words** per cue, with a maximum of **7**. Use **at most 7 Chinese characters**. Split sooner if the text looks crowded on a phone. Start a new cue at every punctuation break, even in manual edits. Keep `?` and `!` with the preceding words. Preserve marks inside `it's`, `3.5`, `1,200` and `2:30`.

> `Wait, are we there? Two more steps!` → `Wait` → `are we there?` → `Two more steps!`

| Goal | After transcribing and checking the script |
|---|---|
| SRT for the original | Use the uncut `script.txt`, with all rows in order. Run `engine/lereels srt ../my.reel --pace original`. Load `captions.srt` alongside the take. For corrections, use an uncut named copy and add its `--name` to the command. |
| Video with captions only | In a fresh project, keep every row in `proof.txt` in order. Run `engine/lereels plan ../my.reel --name proof --captions`. Pauses stay by default. Check and preview before rendering. Use `--name proof` throughout. The preview includes `proof-receipt.jpg`. |
| SRT for the edited video | Use `proof.srt` beside the corresponding `proof.mp4`. Its timing follows the cut. |

**Check on a phone.** On a 1080 × 1920 frame, keep important text and graphics inside **x = 60–1020, y = 150–1540**, measured from the top left. Align related labels along one edge or center line. New plans use this [safe area](docs/review.md#review-the-frame). For older boards, try `"safe_area": true` on a copy. Inspect moving text and transitions in the destination app. Instagram Reels, YouTube Shorts and TikTok controls vary, so these margins cannot guarantee visibility.

New plans keep the full width of landscape footage. Check text near both edges and in small insets. For a closer crop, try `--framing crop` on a separate plan.

## Share your video

**Instagram Reels · YouTube · Threads**

Share through the platform app without any API setup. Or ask for three drafts, review the audience and settings for each one, then rehearse with your approved export. This command needs no token and posts nothing.

```sh
engine/lereels publish ../my.reel/proof.mp4 --platform youtube --rehearse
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

Open an issue first. Please use only invented material. Keep recordings, transcripts, screenshots and logs on your device.

## Project details

**Version:** 0.5.6 · Source-available under [FSL-1.1-ALv2](LICENSE.md) · [Third-party notices](THIRD_PARTY.md) · [Trademarks](TRADEMARKS.md)
