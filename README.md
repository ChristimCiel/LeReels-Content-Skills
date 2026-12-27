# LeReels Content Skills

[繁體中文](docs/zh-TW/README.md) · [![Version 0.3.1](https://img.shields.io/badge/version-0.3.1-6d4aff)](CHANGELOG.md)

Edit a talking-head video or voice recording into a vertical short. Six skills guide an AI assistant through the edit. The local engine handles transcription, cuts, captions, effects and rendering. You can also [render the sample](#render-the-sample) from the terminal.

<p align="center">
  <img src="docs/images/demo.gif" width="560" alt="The original coffee lesson on the left and the edited video on the right. A thermometer rises to 92 degrees as the presenter gives the brewing temperature.">
</p>

[Original take · 42 seconds](examples/coffee/take.mp4?raw=true) · [Finished video with sound · 30 seconds](examples/coffee/reel.mp4?raw=true)

## Set it up

Unzip the downloaded copy and open a terminal in the folder containing `AGENTS.md`, `engine/` and `skills/`. Run all commands below from that folder. On Windows, use a WSL terminal.

You need `uv` or Python 3.11–3.14 with `venv` and `pip`. If the archive lost file permissions, run `chmod +x engine/lereels engine/test.sh`. The first run downloads dependencies and speech models into `~/.lereels` by default.

```sh
engine/lereels setup --lang en
engine/lereels doctor
```

The sample uses English. For Mandarin, run `engine/lereels setup --lang zh`. If FFmpeg is missing or lacks H.264 encoding, add `--ffmpeg` to the setup command. Run `engine/lereels doctor` again and check for `READY` and the model for your language.

### Use an AI assistant

Open this folder and ask your assistant to read [AGENTS.md](AGENTS.md). In Claude Code, load the local plugin for one session with `claude --plugin-dir .`. For Codex, run these commands once, then start a new session.

```sh
codex plugin marketplace add .
codex plugin add lereels@lereels-content-skills
```

Give the assistant the path to an MP4, MOV, M4A, MP3 or WAV file it can read. A landscape video will be cropped to portrait around the speaker’s face.

> Read AGENTS.md and use the reel skill to edit my-take.mp4. Keep the delivery natural. Show me the storyboard and flag any wording I didn’t say before you render.

Choose the pace, tone and goal, then pick an opening line and a visual style. Check the names, numbers and suggested text before approving the edit.

**Privacy** · Transcription and rendering run locally. Your AI app may send transcripts, preview frames or attached recordings to its provider. For sensitive material, use the local commands and keep those files out of chat.

## Choose a skill

| Skill | When to use it |
|---|---|
| [reel](skills/reel/SKILL.md) | Go from a recording to a finished short using [three rounds of choices](skills/reel/references/questions.md). |
| [rough-cut](skills/rough-cut/SKILL.md) | Remove pauses, restarts and filler words. Keep captions and skip visual effects. |
| [captions](skills/captions/SKILL.md) | Export an SRT or burn in English or [Traditional Chinese captions](skills/captions/references/traditional-chinese.md). |
| [storyboard](skills/storyboard/SKILL.md) | Plan the opening, scene order, timing and ending in [board.json](skills/storyboard/references/board.md). |
| [effects](skills/effects/SKILL.md) | Sync motion and sound to spoken words or build an effect from [layers](skills/effects/references/layers.md). |
| [check](skills/check/SKILL.md) | Review cuts, text, framing and audio. Get a list of issues with timestamps. |

The engine includes 14 art directions, 37 effects and 31 sounds. Compare [four treatments of the same line](docs/images/four-looks.jpg) or watch the [voice-only edit](examples/coffee/voice-only/reel.mp4?raw=true).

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

For another version, use a separate project folder with `--out` and use that path in every subsequent command. Keep the sample files specific to the coffee recording.

## Project details

**Version:** 0.3.1 · Source-available under [FSL-1.1-ALv2](LICENSE.md) · [Third-party notices](THIRD_PARTY.md) · [Trademarks](TRADEMARKS.md)
