# board.json reference

This syntax illustration belongs to an imaginary shoot. Never copy the board, lines, values or wording into a project. Build on the plan from the actual recording.

1. [The whole video](#the-whole-video) 2. [A scene](#a-scene) 3. [Shots](#shots-shot) 4. [Cuts](#cuts-cut) 5. [Built-in effects](#built-in-effects) 6. [Effects of your own](#effects-of-your-own)

```json
{
  "energy": "high",
  "safe_area": true,
  "goal": "comment",
  "tail": 1.2,
  "scenes": [
    {"lines": "001-004", "role": "hook", "shot": "cutout", "cut": "cut", "effects": [
      {"use": "title", "text": "Blurry photos?\n*Check the light*", "style": "stack"},
      {"use": "burst", "at": "blurry"}
    ]},
    {"lines": "005-006", "role": "setup", "shot": "corner", "cut": "whip", "tone": "accent", "effects": [
      {"use": "list", "heading": "It takes\n*three things*", "items": ["Light@lighting", "Focus@focus", "Timing@timing"]}
    ]}
  ]
}
```

## The whole video

For a quiet full take use `lereels plan FOLDER --quiet` on the working version. Keep its captions rules and empty scenes. Preserve its original pace unless a different cut was requested. Original source sound remains. Skip the scene and effect instructions below for that plan.

| Field | What it holds |
|---|---|
| `energy` | `high`, `normal` or `calm`, from the brief for a styled edit |
| `goal` | `comment`, `save`, `follow`, `share`, `link` or `remember`. Decides the symbol and the usual words of the ending |
| `safe_area` | New plans set this to `true`. Earlier boards without the field keep their previous layout. To try the new layout, set it on a copy and review the result. |
| `tail` | how many seconds the picture stays after the last word. 1.2 if you leave it out |
| `pace` | `tight`, `normal`, `calm`, or `original` to keep every pause. Plans save the chosen pace. Existing boards without it use tight for high energy and normal otherwise. |
| `music` | a music file from the person, in the project folder. It gets quieter while they speak |
| `sound` | loudness of the effects: 1 is normal, 0.5 half, 0 none |
| `meter` | the progress bar: `none`, `top`, `bottom`, or `parts` for one piece per scene |
| `decor` | `false` takes away the small decorations in the corners |
| `confirmed` | names and numbers the person confirmed although they are not in the recording, such as `["City Photo Walk"]` |
| `free` | `true` turns the rules of rhythm into advice. Only if the person really wants to break the frame |

## A scene

| Field | What it holds |
|---|---|
| `lines` | numbers from the script, such as `"001-004"` or `"012+013"`. In order, without overlaps. Lines you leave out become a scene with nothing but the speaker |
| `role` | `hook`, `setup`, `point`, `proof`, `turn`, `rehook`, `payoff`, `closing` |
| `shot` | see below |
| `cut` | how this scene begins, see below |
| `effects` | four at most |
| `tone` | puts this scene on another color: `accent`, `accent2`, `accent3`, `ink`. It can't be seen in full-screen shots |
| `ground` | another background: `flat` `stripes` `letters` `split` `dots` `blobs` `checker` `rays` `confetti` `halftone` `speed` `mesh` `grid` `rings` `smoke` `bubbles` `pixels` `stars` `radar` `paper` `lined` `board` `kraft` `waves` `sun` `globe` `circles` `blurred` |
| `flip` | `true` or `false`, swaps left and right |
| `captions` | `false` for no captions in this scene, when large words already say it |
| `caption_y` | vertical position of the caption. Check the mouth, chin and space around the line after any adjustment |

## Shots (`shot`)

New landscape plans use `"framing": "fit"` at the top level. This keeps the complete recording inside each picture window, with zoom and tilt disabled there. Check small details, overlays and transitions on the preview. If the person prefers a closer crop, create a separate version and set `"framing": "crop"` on that board. Omitted framing keeps the original crop behavior.

| Name | What it looks like | Room for effects | Good for |
|---|---|---|---|
| `full` | the speaker fills the screen | above the head, behind the person | feelings, stories |
| `close` | closer | almost none | strong statements, turns |
| `wide` | a little farther away | above the head | a breather |
| `cutout` | cut out, on a background in the style of the video | above the head, behind the person | opening, payoff, ending |
| `card` | the speaker in a card | a strip above the card | explaining |
| `top` | the speaker above, free space below | the lower half, 940 × 560 | lists, drawings, comparisons |
| `bottom` | the speaker below | the upper half, 940 × 600 | pictures, screenshots |
| `corner` | the speaker is a small picture | nearly the whole screen, 940 × 760, and a `heading` next to the small picture | effects of your own, timelines |
| `side` | the speaker on one side | a tall strip, 380 × 980 | symbols, words one below the other |
| `none` | nobody | everything | moving words, sound recordings |

Some recordings can't be cut out cleanly (a drawn figure, a face mask, a dark room), and `check` tells you so. Then avoid `cutout`, and the effects that cut the person out: `behind`, `trail`, `outline`, `clones`.

On a 1080 × 1920 frame, keep important content inside x = 60–1020 and y = 150–1540. Align titles, labels and captions with consistent margins. Check both edges of the text while it moves. Transitions and custom layers can cross these guides. Instagram Reels, YouTube Shorts and TikTok vary by device and view. [Preview on a phone](../../../docs/review.md#review-the-frame) before sharing.

## Cuts (`cut`)

`cut` straight, `morph` the window glides over, `whip`, `push`, `zoom`, `flash`, `wipe`, `blocks` of color, `iris` a circle, `glitch`, `ink`, `dip` through black, `leak` of light, `mosaic`, `drop`, `page` turning.

A plain `cut` is right for most scenes. Save the others for `rehook`, `turn` and `payoff`.

## Built-in effects

`lereels effects NAME` shows every setting, an example, and the layers it is made of.

All of them take `at` (when: seconds, or words from this scene, also with a shift such as `"focus+0.2"`), `until`, `for` (how many seconds it stays), `dx` and `dy` to move them, and `grow` to scale them (1 is the usual size). In a `corner` shot, every effect takes a `heading`.

In a `text`, `\n` starts a new row and `*asterisks*` mark the emphasis. Keep effect labels brief and check their size in the frame. The [caption rules](../../captions/SKILL.md) govern the timed lines in the script.

**Words**

| Name | What it does | Main settings |
|---|---|---|
| `title` | the large opening line | `text`, `style`: `stack` `bars` `block` `lower` `tiles` `couplet` (Chinese only) `contrast` `cards` `draw`, and `sub` for a small line |
| `behind` | large words behind the person | `text`, one short word works best, `style` 0 to 3 |
| `slam` | one word crashes down | `text` |
| `swap` | crosses out what is wrong and writes what is right | `wrong`, `right` |
| `pile` | the words they say fall on top of each other | `words` |
| `echo` | the same word repeated down the screen | `text` |
| `typed` | somebody is typing: a search box, a note, a terminal | `text`, `kind`: `search` `note` `console` |
| `chat` | speech bubbles | `items`. One that begins with `>` is from the other person |
| `stamp` | a rubber stamp | `text`, `color` |
| `ribbon` | two crossing ribbons | `text` |
| `ticker` | a line of running text | `text`, `label` |
| `words` | what they say is the picture, for shots without a person | `lines` |
| `quote` | a quotation on a card | `text`, `by` |

**Information**

| Name | What it does | Main settings |
|---|---|---|
| `list` | a list that lights up point by point as they say it | `items`, `heading`, `style` 0 to 3 |
| `count` | a number that runs up | `value` such as `$500` or `30 seconds`, `label` |
| `versus` | two sides compared | `left`, `right`, `win`: `left` or `right`, `heads`, `say` |
| `steps` | a timeline | `items`: `{"when": "2017", "text": "first shop", "say": "2017"}` |
| `bars` | a bar chart | `items`: `{"text": "Taiwan", "value": 62, "show": "62%", "main": true}` |
| `tag` | a name tag | `text`, `note` |
| `icons` | symbols | `items`: `{"icon": "camera", "text": "camera", "say": "camera"}`. Find them with `lereels icons WORD` |
| `photo` | a picture from the person | `file`, `caption`, `mark` for a circle around something: `[x, y, width, height]` from 0 to 1 |

In lists, an item can be written as `"Focus lock@focus"`. After the `@` come the words at which it appears.

**The person** (only in shots that show the speaker)

| Name | What it does | Main settings |
|---|---|---|
| `trail` | colored shadows behind them | |
| `outline` | a glowing outline | `color` |
| `focus` | the background steps back | `kind`: `dark` `blur` `mono` `color` |
| `rays` | rays behind the head | |
| `freeze` | stops, like a photo being taken | `text` |
| `clones` | the picture splits into several | `count` |
| `note` | a handwritten remark with an arrow to them | `text` |
| `burst` | confetti | |

**Camera**: `punch` jumps closer (`to`), `push` moves in slowly, `shake` (`much`), `sway` as if held by hand.

**Frame**: `rehook` (`text`, `style` 0 to 4, `icon`), `closing` (`text`, `ask`), `recap` of the main points (`items`), `wave` a sound wave (`kind`: `bars` `ring` `wave`).

## Effects of your own

```json
{"made": "Lens opens", "why": "On the word focus the lens turns and locks", "layers": [...], "moves": [...], "sounds": [...], "hush": [...]}
```

How to find ideas: [effects](../../effects/SKILL.md). How to write layers: [the layer language](../../effects/references/layers.md).
