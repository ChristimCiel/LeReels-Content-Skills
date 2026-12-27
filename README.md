<h1 align="center">
  <img src=".claude-plugin/icon.png" width="82" alt="LeReels"><br>
  LeReels Content&nbsp;Skills
</h1>

<p align="center">
  <b>Turn one take into a captioned Reel.</b><br>
  Use Claude Code or Codex to preview cuts, captions and effects before export.
</p>

<p align="center">
  <b>English</b> &nbsp;·&nbsp; <a href="docs/zh-TW/README.md">繁體中文</a> &nbsp;·&nbsp; <a href="#render-the-sample">Sample</a> &nbsp;·&nbsp; <a href="#choose-a-skill">Skills</a>
</p>

<p align="center">
  <a href="#set-it-up"><img src="docs/images/button-quickstart.svg" height="48" alt="Quickstart"></a>
</p>

<p align="center">
  <a href="examples/coffee/reel.mp4?raw=true"><img src="docs/images/button-demo.svg" height="36" alt="Watch the demo with sound"></a>&nbsp;
  <a href="#examples"><img src="docs/images/button-examples.svg" height="36" alt="View examples"></a>&nbsp;
  <a href="#contribute"><img src="docs/images/button-contribute.svg" height="36" alt="Contribute"></a>
</p>

<p align="center">
  <img src="docs/images/demo.gif" width="560" alt="The original coffee lesson on the left and the edited video on the right. A thermometer rises to 92 degrees as the presenter gives the brewing temperature.">
</p>

<p align="center">
  <a href="examples/coffee/take.mp4?raw=true">Take · 42 s</a> &nbsp; → &nbsp; <a href="examples/coffee/reel.mp4?raw=true"><b>Reel · 30 s with audio</b></a><br>
  <sub>Red marks show the cuts. The demo uses an illustrated presenter and synthetic speech.</sub>
</p>

<p align="center">
  <a href="CHANGELOG.md"><img src="docs/images/badge/version-0.5.0.svg" alt="Version 0.5.0"></a>
  <a href="LICENSE.md"><img src="docs/images/badge/license.svg" alt="FSL-1.1-ALv2"></a>
  <a href="CONTRIBUTING.md"><img src="docs/images/badge/contributing.svg" alt="Contributions start with an issue"></a>
</p>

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

## Set it up

Download the code as a ZIP from the green **Code** menu. Unzip the copy and open a terminal in the folder containing `AGENTS.md`, `engine/` and `skills/`. Run all commands below from that folder. On Windows, use a WSL terminal.

**Choose your language** · For Mandarin, run `engine/lereels setup --lang zh` and `engine/lereels doctor --lang zh`. Ask the assistant to try Quick with `docs/zh-TW/take.mp4`, verify the transcript line by line and show a storyboard. You can skip the English example below.

You need `uv` or Python 3.11–3.14 with `venv` and `pip`. If the archive lost file permissions, run `chmod +x engine/test.sh engine/lereels`. The first run downloads dependencies and speech models into `~/.lereels` by default. Allow about 267 MB for English or 241 MB for Mandarin, plus dependencies.

```sh
engine/lereels setup --lang en
engine/lereels doctor --lang en
```

If FFmpeg is missing or lacks H.264 encoding, add `--ffmpeg` to the setup command. Run the same language check again. Wait for `READY` with the language of your recording.

### Use an AI assistant

Ask your assistant to read [AGENTS.md](AGENTS.md). **Keep recordings and projects outside the installation folders.** Plugin managers may cache the entire source. From an unmodified download, stage only the listed plugin files into an unused folder.

```sh
umask 077
python3 -I engine/plugin_copy.py "$HOME/lereels-plugin"
```

For Claude Code, run `claude --plugin-dir "$HOME/lereels-plugin"`. For Codex, continue in the same terminal, then start a new session.

```sh
codex plugin marketplace add "$HOME/lereels-plugin" &&
codex plugin add lereels@lereels-content-skills
```

Give the assistant the path to an MP4, MOV, M4A, MP3 or WAV file it can read. The first portrait draft keeps the full width of a landscape recording.

> Read AGENTS.md and use the reel skill to edit my-take.mp4. Keep the delivery natural. Show me the storyboard and flag any wording I didn’t say before you render.

Choose **Quick** for a storyboard and editable effects based on the speech. Check every line, even without a warning. Choose **Director** to pick the pace, style and opening yourself. Both pause for review. Choose one main recording in English or Mandarin. For photos alone, record a voice-over first.

**Privacy** · Transcription and rendering run locally. Your AI app may send transcripts, preview frames or attached recordings to its provider. For sensitive material, use the local commands and keep those files out of chat.

<p align="center">
  <a href="AGENTS.md"><img src="docs/images/button-docs.svg" height="36" alt="Read the docs"></a>
</p>

## Choose a skill

| Skill | When to use it |
|---|---|
| [reel](skills/reel/SKILL.md) | Go from a recording to a finished short using [three rounds of choices](skills/reel/references/questions.md). |
| [rough-cut](skills/rough-cut/SKILL.md) | Remove pauses, restarts and filler words. Keep captions and skip visual effects. |
| [captions](skills/captions/SKILL.md) | Export an SRT or burn in English or [Traditional Chinese captions](skills/captions/references/traditional-chinese.md). |
| [storyboard](skills/storyboard/SKILL.md) | Plan the opening, scene order, timing and ending in [board.json](skills/storyboard/references/board.md). |
| [effects](skills/effects/SKILL.md) | Sync motion and sound to spoken words or build an effect from [layers](skills/effects/references/layers.md). |
| [check](skills/check/SKILL.md) | Review cuts, text, framing and audio. Get a list of issues with timestamps. |
| [publish](skills/publish/SKILL.md) | [Prepare a post](#share-your-video) for Instagram Reels, YouTube or Threads. Rehearse locally and decide whether to send it. |

The engine includes 14 art directions, 37 effects and 31 sounds. Compare [four treatments of the same line](docs/images/four-looks.jpg) or watch the [voice-only edit](examples/coffee/voice-only/reel.mp4?raw=true).

<details>
<summary><b>Troubleshooting and removal</b></summary>

If setup stops, check free space and connectivity, then rerun the same command. An installed model and working environment can be reused offline. To remove the local tools, disable the plugin in your assistant and move the downloaded folder and the dedicated `~/.lereels` directory to the trash. If you set `LEREELS_HOME`, check that location instead. Back up your projects first, including each hidden `.work` folder.

Use a separate OS account on shared computers. To remove the Codex installation cache, run `codex plugin remove lereels@lereels-content-skills`. Once all jobs stop, check the plugin copy, previous caches and hidden `.lereels-*` folders beside projects. Deleting local publishing records also removes duplicate protection.

</details>

## Render the sample

Start with a fresh `coffee.reel` folder. This example transcribes the English take, then copies the [prepared edit](examples/coffee/README.md) over the draft. The commands are chained so a failed step stops the sequence.

```sh
engine/lereels listen examples/coffee/take.mp4 --lang en --out coffee.reel &&
cp examples/coffee/script.txt examples/coffee/board.json examples/coffee/look.json coffee.reel/ &&
engine/lereels check coffee.reel &&
engine/lereels preview coffee.reel
```

Open `coffee.reel/preview.jpg` to check the scene order and `coffee.reel/receipt.jpg` to compare each title and label with the recording. The speaker says “92 degrees.” The opening line “Stop blaming the beans” is an editorial suggestion.

![Nine scenes in the coffee storyboard with timing, captions and effects.](docs/images/storyboard.jpg)

[View the sample receipt](docs/images/receipt.jpg) · [Learn how to edit script.txt](skills/reel/references/script.md)

Resolve any `FIX` messages and confirm uncertain details with the speaker. When the preview is ready, run the final render.

```sh
engine/lereels render coffee.reel
```

In `coffee.reel/`, open `reel.mp4` (1080 × 1920), `reel.srt` (captions), `reel-cover.jpg` (cover) and `reel-receipt.jpg` (text review). Check the render report for audio, frame and timing issues.

New plans keep the full width of landscape footage. Check text near the edges and in small insets. For a closer crop, try `--framing crop` on a separate plan.

### Try a different opening

Copy the edit with the same script, look and seeds. Change the first title in `coffee.reel/b.json`, then compare the affected scenes.

```sh
engine/lereels variant coffee.reel --name b
```

After editing the title, run both commands.

```sh
engine/lereels compare coffee.reel --name b
engine/lereels preview coffee.reel --name b
```

The comparison shows changed on-screen text. Use the original again by omitting `--name b`. See [editing and review](docs/review.md) for version names, saved styles and `check --json`.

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

Start small. Spot an awkward caption break? Share an invented sentence and mark where the line should end. For example, keep **25 grams** on one line.

<p align="center">
  <a href="CONTRIBUTING.md"><img src="docs/images/button-contribute.svg" height="40" alt="Read the contribution guide"></a>
</p>

<p align="center">
  <a href="https://github.com/ChristimCiel/LeReels-Content-Skills/issues/new?template=01-problem.yml">Report a bug</a> &nbsp;·&nbsp; <a href="https://github.com/ChristimCiel/LeReels-Content-Skills/issues/new?template=02-idea.yml">Suggest a change</a> &nbsp;·&nbsp; <a href="https://github.com/ChristimCiel/LeReels-Content-Skills/issues/new?template=03-language.yml">Request a language</a>
</p>

Open an issue first. Please use only the bundled example or invented material. Keep recordings, transcripts, screenshots and logs on your device.

## Project details

**Version:** 0.5.0 · Source-available under [FSL-1.1-ALv2](LICENSE.md) · [Third-party notices](THIRD_PARTY.md) · [Trademarks](TRADEMARKS.md)
