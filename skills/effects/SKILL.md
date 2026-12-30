---
name: effects
description: Invents effects that belong to one talking-head video only. Looks for metaphors in the things, actions and numbers the speaker mentions, builds them in the layer language as animation that moves on the spoken word, adds sounds and camera moves, then looks at the result, criticizes it and makes it again until it is good. Use it for "make the effects crazier", "this looks too ordinary", "more creative", "animate …", "don't look like everyone else", 「特效不夠」「想要更有創意」「這個太普通」「不要跟別人一樣」, and whenever the reel skill designs effects.
---

# Invent effects that only this video can have

If a needed guide or `../../engine/lereels` is missing, follow [installation recovery](../reel/references/install.md). If that file is missing too, ask before fetching https://github.com/ChristimCiel/LeReels-Content-Skills/blob/main/skills/reel/references/install.md
Ask before any download, including dependencies on first launch. Skip setup for text-only work.

Follow the creator's direction. For a quiet cut without added effects, use [the quiet route](../reel/SKILL.md#4-storyboard) and skip all effect requirements. If only one scene needs work, isolate that scene in a variant. Preserve the approved motion elsewhere.

Use the [selected source](../../AGENTS.md#source-of-every-edit) and the agreed tone. In each scene, identify the exact word and the visual change it motivates. Use the 37 built-in effects and custom layers as tools. Keep the creator’s voice in front. For an intimate passage, let a phrase settle on the breath. For a comparison, hold one side steady while the other changes on the second term.

What makes people stop, watch twice and save a video is **a picture that only this video could have**. Someone talks about an antique pocket watch, and one swings down from the top of the screen. They say "and turn it into something you can wear", the chain falls off, a strap snaps on, and it is a wristwatch. No template has that, because nobody has said those words before.

You can draw any shape, and let it do anything at the moment any word is spoken. Don't reach for something ready-made too early. **Push your imagination as far as it goes, and then build it.**

## Steps

### 1. Dig for material

Use the selected script and board throughout, for example `proof.txt` and `proof.json`. Read the script again and collect details that help explain the point without changing the claim. Look for

- **Things**: everything they mention that you could see or touch
- **Actions**: take apart, put together, fall, rise, crash, cover, hide, wait, win
- **Numbers**: years, amounts, temperatures, how many times
- **Conflicts**: who against whom, before and after, what people think and what is true
- **Feelings**: tense, funny, a pity, relief

### 2. Find the three to five moments that deserve an effect

The opening, every turn, the payoff, the ending, and any sentence that is hard to picture when you only hear it.

### 3. Think of six pictures for each moment, and throw the first two away

The first two are what everybody would think of: a money bag for money, a clock for time. Keep going. When you are stuck, look through another lens:

| Lens | Ask yourself | Example |
|---|---|---|
| **Change of shape** | Can one thing become another in the second they say it? | a pocket watch becomes a wristwatch, a bill folds itself into a paper plane |
| **Take it apart** | What is inside? Let it float out, layer by layer | case, dial and movement of a watch, hanging in the air |
| **The word is the thing** | Can the word do what it means? | every expense takes a bite out of "salary", "rising" grows until it breaks through the edge |
| **Compare** | What would you have to put next to it to be surprised? | two runners at the same finish line, one still catching their breath |
| **Time** | How can you see time? | calendar pages torn off one by one, a shadow that walks around the person |
| **Force** | Does it have weight? What happens when it lands? | a gavel comes down and the whole picture shakes, a barbell flattens "tomorrow" |
| **They are in the room** | Can the thing touch the speaker? | messages that circle their head, behind it and in front of it |
| **Another screen** | What would this look like on a phone? | an incoming call, a route, a shopping cart, messages piling up |
| **The opposite** | What if nothing moved at all? | all sound stops, and one word is left |

### 4. Choose with four questions

1. **Would it work in somebody else's video?** Then you aren't done.
2. With the sound off, is it clear **within a second**?
3. Which **word** does it move with? If you can't say, don't build it.
4. Would you describe it to a friend? "A gavel comes down and the whole picture shakes"

### 5. Choose a signature

Choose one visual idea from this take. Where the story allows, introduce it, transform it at the turn and resolve it at the payoff. A short clip can do this in one gesture.

### 6. Build it

Read the [layer language](references/layers.md) and look at the [examples](references/examples.md). Study the drawing technique only. Derive new objects, text, timing and sound from this take:

```
lereels effects count        # prints the layers of that effect: copy, change, give it your own name
lereels icons watch          # finds a symbol among more than a thousand
lereels sounds               # which sounds there are
```

Write it into the `effects` of its scene in the selected board.

```json
{"made": "Gavel comes down", "why": "They took it to court: a gavel hits and the whole picture shakes", "layers": [...], "moves": [...], "sounds": [...]}
```

`made` is the name shown on the storyboard. `why` says in one sentence why it is this picture. If you can't write that sentence, go back to step 3.

### 7. Look, complain, make it again

```
lereels frames FOLDER SCENE --name proof
```

Use the actual one-based scene number from this board for SCENE. Substitute the actual version name or omit `--name proof` for an unnamed board. Open the ten stills and be a difficult viewer:

- Which one could be the cover? If none, the composition is flat. Make the main thing bigger, change the angle.
- Does the movement have weight? Or does it slide in like a presentation?
- Is it dead when it stands still?
- Are the sizes different enough? The main thing should fill more than half of its space.
- Do edges, line widths and corners look as if the same person drew them all?
- Does it cover the face or the captions? Do important details stay in the [safe area](references/layers.md#where) as they move?

**Review and refine.** Check the cue before and after the main change. If the meaning is clear, the timing precise and the text legible, keep the approved work. Otherwise change the responsible layer and check the same beat again.

## What makes it look professional

- **Back up before you strike.** Lift for 0.15 seconds before something slams down. Shrink a little before something grows.
- **Overshoot, then settle.** Use `back` or `spring`, not a constant speed.
- **Stagger.** A group never arrives all at once: 0.05 to 0.1 seconds between them.
- **Aim at a word, not at a sentence.** `"at": "court"`, and the key frame of the hit is `["court", …]`.
- **Sound and movement in the same frame.** Place chosen accents in `sounds` and leave space around quiet lines.
- **In front and behind.** `z: "back"` is behind the person, `"front"` is in front. Something that passes from one to the other makes space at once.
- **Alive while it rests.** Add `loop: "float"`, or let a needle, a flame or a number keep going.
- **Name colors, don't mix them.** `accent`, `card` and `black` change with the style of the video, and combinations that can't be read are avoided for you. Write a color code only if the color itself means something: hot is red, ice is blue, grass is green.
- **Leave time to look.** Hold for half a second or more before it leaves.
- **Quiet makes loud.** Before the biggest effect, take the captions away with `hush` and leave half a second empty.

## Minimums for styled edits for styled edits

- Invent at least one effect for calm edits or clips up to 20 seconds. Longer edits with strong or medium energy need at least two.
- Use up to four effects in a scene. Give the main action room to read before adding a second or third. The others support it (a push, a shake, confetti).
- For a decorative label, try one short phrase and fit it to the picture. The [cue limits](../captions/SKILL.md) apply to timed captions. Use only spoken or confirmed figures and names. Review new wording on the receipt with the speaker.
- Never draw somebody else's cartoon character, a brand's logo or the likeness of a real person, unless the person gave you the picture.
- Never make up something that did not happen: no fake screenshots of conversations, no fake news, no fake reviews. If a picture is only an illustration, that has to be obvious.
- No more than three flashes in one second. The engine refuses that, because it can trigger seizures.
- An effect is there to be understood and remembered. If the video is clearer without it, take it out.
