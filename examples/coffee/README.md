# Example: pour-over coffee

One 42-second take became a 30-second Reel in a comic style with strong effects. The presenter is drawn, and her voice is synthetic.

**[Download the finished video](reel.mp4?raw=true)** (2.7 MB, half size, with sound)

![The storyboard of the finished video: nine numbered scenes with a small picture, a time and a colored label each. A thermometer, a kitchen scale, a coffee filter from above and a smiling cup were drawn only for this video.](../../docs/images/storyboard.jpg)

| File | What's in it |
|---|---|
| `take.mp4` | the raw take, with its pauses, an "um" and a false start |
| `draft.txt` | the script as the engine first heard it, with its notes about the "um" and the false start |
| `script.txt` | the edited script |
| `board.json` | the storyboard: nine scenes and 23 effects, four of them invented for this video |
| `look.json` | the style: lettering, colors, camera, transitions and sounds |
| `reel.mp4` | the finished video |
| `voice-only/` | the storyboard, the style and the finished video of the version without a camera |

Use the [sample walkthrough](../../README.md#render-the-sample) to start a fresh edit. The files above document the original render. A new transcript can have different breaks and line IDs. Keep its own script and storyboard together.

## What to look for

**How the script was edited.** Compare `draft.txt` with `script.txt`. The "um" is gone, and so are lines 008 and 009, because she started over. The word "think" moved up from line 025 to line 024, so that "the hotter, the better" can be read in one go. The important words have stars around them.

**Where the effects come from.** Each invented effect turns one sentence into one picture:

| She says | It becomes |
|---|---|
| "First, dial your kettle to 92 degrees" | Mercury shoots up, and the whole picture shakes when it reaches 92 |
| "15 grams of coffee, to 225 grams of water" | A kitchen scale counts from 15 to 225 while a glass fills up |
| "Let it bloom for 30 seconds. Then pour slowly, in circles" | The coffee filter from above: the grounds bubble, then the water goes round and round |
| "Too hot, and it turns bitter. Just right, and it tastes sweet" | A cup turns red, steams and frowns. When the water is right, it smiles |

Search for `"made"` in `board.json` to see how they are built from layers. Times are written as the words she says (`"at": "92 degrees"`), so nobody has to count seconds.

**What she never said.** The [receipt](../../docs/images/receipt.jpg) lists 14 texts on the screen. Eight are her own words, from "3 steps" to "How hot is your water?" The other six were written by the AI, such as the opening, "Stop blaming the beans". Beside each stands the closest thing she did say, so she can decide whether she agrees.

**How it keeps people watching.** The `role` of each scene says what it is for. At about 8 and 17 seconds, a question wins the viewer back: "How much coffee?" and "Hotter is better?"

## The version without a camera

![Five frames of the voice-only version in warm retro colors: the title 'Bitter coffee? Tune it', an old radio tuned to 92 degrees, two mixing sliders, a record player pouring circles, and a meter whose needle rests on sweet.](../../docs/images/voice-only.jpg)

**[Download the finished video](voice-only/reel.mp4?raw=true)** (2 MB, half size, with sound)

To render it yourself, take the sound of the same take and the two files in `voice-only`. From the top folder of this repository:

```sh
ffmpeg -i examples/coffee/take.mp4 -vn -c:a copy voice.m4a
engine/lereels listen voice.m4a
cp examples/coffee/script.txt examples/coffee/voice-only/board.json examples/coffee/voice-only/look.json voice.reel/
engine/lereels render voice.reel
```

"Dial your kettle to 92" has a word in it that also belongs to a radio. That one word, dial, turned the whole video into an old hi-fi set.
