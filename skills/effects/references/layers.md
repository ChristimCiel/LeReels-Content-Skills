# The layer language

Every effect is written in this language, the built-in ones too. An effect is a stack of layers, and each layer is a JSON object that draws one thing.

1. [The frame of an effect](#the-frame-of-an-effect) 2. [What a layer draws](#what-a-layer-draws) 3. [Where](#where) 4. [When](#when) 5. [Values that move](#values-that-move) 6. [Arriving, leaving, resting](#arriving-leaving-resting) 7. [Colors and surfaces](#colors-and-surfaces) 8. [Text](#text) 9. [Repeating](#repeating) 10. [Camera moves](#camera-moves-moves) 11. [Sounds](#sounds-sounds) 12. [Common questions](#common-questions)

## The frame of an effect

```json
{
  "made": "Gavel comes down",
  "why": "They took it to court: a gavel hits and the whole picture shakes",
  "layers": [ ... ],
  "moves":  [{"move": "shake", "at": "court", "for": 0.4, "much": 26}],
  "sounds": [["thud", "court", 1.0]],
  "hush":   [["court", "court+0.8"]]
}
```

`hush` is a stretch without captions. Later layers cover earlier ones.

## What a layer draws

Each layer has exactly one of these:

| Key | Value | What it is |
|---|---|---|
| `text` | `"up *three times*"` | words. `*asterisks*` mark the emphasis, `\n` starts a new row |
| `icon` | `"gavel"` | a symbol, found with `lereels icons WORD`. `size`, and `solid: false` for an outline |
| `path` | `"M0 0 L100 0 …"` | an SVG path, for any shape. With `size` it is centered and scaled to that size |
| `rect` | `[width, height]` | a rectangle, `radius` for round corners |
| `circle` | `radius` or `[across, down]` | a circle or an ellipse |
| `line` | `[[x, y], [x, y], …]` | a line through points, `smooth: true` for a curve |
| `poly` | `radius` | a regular polygon, `sides` |
| `star` | `outer radius` | stars, gears, bursts. `points`, and `inner` for the inner radius |
| `image` | `"file.png"` | a picture the person gave you. `size: [width, height]`, `fit`, `focus` |
| `panel` | `[width, height]` | a card in the style of this video: sticker, glass, paper |
| `person` | `true` | the speaker, cut out. `fill` makes a silhouette, `stroke` an outline. `x` and `y` are how far from the usual place, written as `"face_x + 100"` |
| `footage` | `[width, height]` | the recording, anywhere. `tint` colors it |
| `voice` | `"bars"` `"wave"` `"ring"` | a sound wave that follows the voice. `size: [width, height]`, `count` |
| `shader` | SkSL code | every pixel by yourself, see the end of this page |
| `group` | `[layer, …]` | several layers that move, turn and scale as one. Five levels at most |

## Where

The screen is 1080 wide and 1920 high, and 0, 0 is the upper left corner. `x` and `y` are the **center** of a layer. Without them it is in the middle of the screen. Inside a `group`, 0, 0 is the center of the group.

| Field | Meaning |
|---|---|
| `x` `y` | position |
| `scale` `sx` `sy` | size, only across, only down. Negative values flip it |
| `rotate` | degrees, clockwise |
| `skew` | slant |
| `tilt` | `[backwards, sideways]`, like cardboard turning in space. `[60, 0]` lies on a table |
| `anchor` | the point that sits on `x` `y`, and that it turns around: `left` `right` `top` `bottom`, or two of them, `"bottom left"` |
| `z` | `back` behind the person, `front` (default), `over` above other effects, `top` even above the captions |
| `clip` | shows only a part: `{"circle": 200}`, `{"rect": [400, 300]}`, `{"path": "…"}`. It may move |
| `opacity` `blur` | from 0 to 1, and how blurred |

`face_x`, `face_y` and `face_h` are the center and the height of the face, and you can use them in formulas: `"y": "face_y - face_h"` is just above the head.

**Safe area.** On the 1080 × 1920 canvas, keep essential text and graphics inside x = 60–1020 and y = 150–1540. Allow space for the full width of a label, including its outline and any overshoot. Align related labels to a common edge or center. Check entrances, holds and exits with `lereels frames FOLDER 1` for scene 1. Instagram Reels, YouTube Shorts and TikTok controls vary by device and view. Preview on the target phone before sharing.

## When

| Field | Meaning |
|---|---|
| `at` | when it appears: seconds, or words from this scene: `"at": "gavel"`, `"gavel+0.2"`, `"gavel-0.3"` |
| `for` | how many seconds it stays. Without it, until the scene ends |
| `until` | until when, in seconds or spoken words |

Seconds count from the start of the scene. Inside a layer (key frames, and `t` in formulas) they count from the moment **that layer appears**. Spoken words can't be miscounted, so prefer them.

## Values that move

Position, size, angle, opacity, line width: any number can also be

**a formula**

```json
"y": "900 + 20*sin(t*3)"
"rotate": "16*exp(-t*0.5)*cos(t*3.4)"
```

You can use `t` (seconds since it appeared), `T` (seconds since the scene began), `p` (its progress from 0 to 1), `length` (how long it lives), `a` (how loud the voice is, 0 to 1), `i` and `n` (which one, and how many, when repeating), `W` `H` `face_x` `face_y` `face_h` `seed` `pi`, and the functions `sin cos tan sqrt exp abs min max floor ceil round hypot atan2 clamp lerp step smooth rand noise wave pingpong`, as well as `out inout expo back spring bounce snap`.

**or key frames**: `[[time, value, how], …]`

```json
"y": [[0, -300], [0.5, 900, "back"], ["and turn", 900], ["and turn+0.6", 1500, "in"]]
```

A time is a number of seconds or spoken words. A value may be a formula. The third entry is **how it arrives there**:

`linear` constant, `in` faster and faster, `out` slower and slower, `inout` (default), `expo` rushes into place, `snap` even faster, `back` overshoots and returns, `spring` swings into place, `bounce` bounces on the floor, `hold` waits and then jumps, `steps` in steps

## Arriving, leaving, resting

```json
"in": "pop"
"in": {"name": "rise", "by": "char", "gap": 0.04, "for": 0.4}
"out": "fade"
"loop": "float"
```

- **`in` and `out`**: `fade` `pop` `slam` `rise` `drop` `left` `right` `spin` `swing` `flip` `blur` `stretch` `widen` `stamp` `scatter` `wipe` `unmask` `type` `glitch` `draw` (a line being drawn) `none`, and `look` (the way things arrive in this video).
- **`by`**: `all` at once, `char` letter by letter, `word` word by word, `line` row by row. `gap` is the time between them in seconds.
- **`loop`**: `float` `wiggle` `pulse` `spin` `swing` `shake` `voice` (grows with the voice) `blink` `drift`.

Words, symbols, pictures and cards arrive with `look` by default. Shapes are simply there.

## Colors and surfaces

**Names of colors** change with the style of the video, and they can always be read:

| Name | What it is |
|---|---|
| `accent` `accent2` `accent3` | the three main colors |
| `onaccent` `onaccent2` | for words on top of them |
| `ground` `ink` | the background, and words on it |
| `card` `type` `muted` `mark` | a card, words on it, quieter words, emphasis on it |
| `lit` `spark` | words on the recording itself: white, and a bright color |
| `line` `white` `black` `shade` | a thin line, white, black, a shadow |

Add `/0.5` for half transparent: `"accent/0.5"`. You may also write `#RRGGBB`, but that color stays the same in every style.

| Field | Meaning |
|---|---|
| `fill` | the color inside. `"none"` for no fill |
| `stroke` `width` | color and width of the line. With a fill as well, it becomes an outline |
| gradient | `{"colors": ["accent", "accent2"], "angle": 90}`, and `kind` is `linear`, `radial` or `sweep` |
| a color that changes | `[[0, "card"], ["we won", "accent"]]` |
| `trim` | `[from, to]` draws only a part of a line, from 0 to 1. It may move |
| `dash` | `[line, gap]` |
| `glow` | light around it, a number for its reach, or `["accent", 24]` |
| `shadow` | `"soft"` `"hard"` `"lift"` `"glow"`, or `{"y": 12, "blur": 20, "alpha": 0.4}` |
| `rough` | trembles as if drawn by hand, 1 to 3 |
| `blend` | `add` `screen` `multiply` `overlay` `softlight` `difference` `darken` `lighten` `color` `exclusion`, and `erase`: inside a `group`, it cuts a hole into what was drawn before |
| `hard` | `true` for sharp corners |

## Text

| Field | Meaning |
|---|---|
| `size` | height of the letters. On a screen 1080 wide, 60 is small, 150 is large, 300 and more is huge |
| `font` | `title` (default) `caption` `note`, or one of `sans` `serif` `round` `marker` `hand` `pixel` |
| `fit` | the widest it may be. Longer text shrinks. Use it for every word in Latin letters, because some styles have very wide type |
| `strong` | for the words between asterisks: `{"fill": "accent", "scale": 1.3, "box": "accent2"}` |
| `box` | a surface behind the words: `{"fill": "accent", "pad": [30, 14], "panel": true, "by": "line", "skew": 8}` |
| `align` `lead` `track` | alignment, space between rows, space between letters |
| `upright` | `true` sets Chinese in columns, from right to left |
| `lean` `bold` | slant, extra weight |
| `count` `form` | a number that runs: `{"text": "#°", "count": [[0, 60], [0.8, 92, "expo"]], "form": "{:.0f}"}` |

## Repeating

`"repeat": 12, "stagger": 0.05` draws twelve of them, each 0.05 seconds later than the one before. Use `i` in a formula to make every one different:

```json
{"rect": [10, 36], "x": "172*sin(i/12*6.2832)", "y": "-172*cos(i/12*6.2832)", "rotate": "i*30", "repeat": 12}
```

These are the twelve marks of a clock. `rand(i)` gives each of them its own fixed random number, which is good for splinters, rain and crowds.

## Camera moves (`moves`)

`{"move": name, "at": time, "for": seconds}`

| Name | Settings |
|---|---|
| `punch` | jumps closer, `to` 1.1 to 1.4 |
| `push` | moves in slowly, `from`, `to` |
| `shake` | shakes the whole picture, `much`: 10 is little, 30 is a lot |
| `sway` | as if held by hand, `much` |
| `tilt` | tips the picture, `to` in degrees |
| `freeze` | stops the picture |
| `focus` | takes the background back, `kind`: `dark` `blur` `mono` `color`, `fill` |

## Sounds (`sounds`)

`[name, time, loudness]`, with a loudness from 0 to 1.

- **Heavy**: `boom` `thump` `thud` `drop` `stamp` `stop` (sudden silence)
- **Moving**: `whoosh` `swish` `riser` (tension grows) `air`
- **Small**: `pop` `bubble` `click` `tick` `ticks` (a clock) `key` `snap` `shutter`
- **Signals**: `ding` `shine` `success` `wrong` `beep` `blip`
- **Materials**: `paper` `pen` `rip` `glitch` `zap` `heart` `party`

Their character follows the style, and sounds that come too close together are thinned out. For a landing use `thud` with `boom`, for a payoff `riser` and then `shine`, for a surprise `stop`.

## Common questions

- **The size should change, or be different for each one.** The sizes in `rect`, `circle`, `star` and `size` have to be numbers. Put the moving part into `scale`, `sx` or `sy`: `"circle": 20, "scale": "0.5 + rand(i)"`.
- **The effect is good, but in the wrong place.** Don't recalculate every layer. Add `"dx"`, `"dy"` (move) or `"grow"` (scale) to the effect itself: `{"made": "…", "layers": […], "grow": 0.8, "dy": -90}`.
- **Shrink before growing**: `"scale": [[0, 1], [0.12, 0.85, "out"], [0.35, 1.25, "back"]]`
- **Two things should move together.** Put them into one `group`, and move the group.
- **Something should circle the person.** Write it twice, once with `z: "back"` and once with `z: "front"`, and swap them with `opacity`: `"opacity": "step(0, sin(t*2))"` and `"opacity": "step(0, -sin(t*2))"`.
- **A line that draws itself**: `"stroke": "ink", "in": {"name": "draw", "for": 0.6}`
- **A hand that keeps turning**: `{"line": [[0, 20], [0, -120]], "rotate": "t*90"}`. One end of the line is near 0, 0, so it turns around that point.
- **`“…” is not said in this scene`**: those words are not in the captions of this scene. Look for a typo, or for the words in the next scene.

## Pixels of your own (`shader`)

```json
{"shader": "half4 main(float2 p2) { float2 u = p2 / size; float w = sin(u.y * 30 + t * 4) * 0.5 + 0.5; return half4(mix(c1.rgb, c2.rgb, w), 1); }", "colors": ["accent", "accent2"], "size": [1080, 760], "y": 1300}
```

You can use `size`, `t`, `p`, `a` (the voice) and `c1` `c2` `c3` (the three `colors`). `detail` from 0.1 to 1 is how fine it is. Smaller is faster.
