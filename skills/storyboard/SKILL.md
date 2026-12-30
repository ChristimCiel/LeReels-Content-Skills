---
name: storyboard
description: The storyboard and rhythm of a talking-head short video. Writes the opening hook, a rehook every ten to twenty seconds, turns, the payoff and the ending, decides the shot, the effects and the density of sound for every scene, and hands over one picture that shows them all. Use it for "storyboard this", "write me a hook", "how should this video start", "why do people swipe away halfway", 「幫我想分鏡」「開頭怎麼下」「hook 怎麼寫」, and for the framework whenever another skill writes board.json.
---

# Storyboard: from the first second to the last

If a needed guide or `../../engine/lereels` is missing, follow [installation recovery](../reel/references/install.md). If that file is missing too, ask before fetching https://github.com/ChristimCiel/LeReels-Content-Skills/blob/main/skills/reel/references/install.md
Ask before any download, including dependencies on first launch. Skip setup for text-only work.

Follow the [source rule](../../AGENTS.md#source-of-every-edit) before opening any media. Guide text illustrates structure only. Derive every title, word trigger and graphic from this project.

## Placing clips

For a full edit, settle [B-roll](../reel/references/questions.md) first. Use one approved silent cutaway per selected scene. Copy the clip into the project with a fresh simple filename. Prefer a steady vertical MP4 or MOV. Inspect the approved clip at entry, midpoint, action peak and exit. Match the actual person, property, product or event, including the model and surroundings. Ask if identity is ambiguous. Set the scene's `broll` to that filename, `broll_in` to the start in seconds (default zero) and `broll_source` to `creator` for rights-confirmed originals. For stock sourced online, even when supplied as a local file, apply the non-commercial rule and set `broll_source` to a public HTTPS asset page without credentials, query or fragment and `broll_terms` to the license, attribution and usage limits. Keep these fields on variants. Keep private details and credentials out of all source fields. For illustrative stock, make the distinction visible to the viewer and keep the label on the receipt.

Match scene lines to the spoken cue. Default to `broll_fit` set to `contain` for the whole picture. Use `cover` for a centered crop only after checking key details at phone size. If the insert is too short, shift the in-point earlier, use a shorter range of lines or return to the main picture. Check phone footage against the original timing, especially with a variable frame rate. Use a clean cut and readable captions, clear competing effects and check edges, embedded words and transitions. Split at a line boundary to return to the speaker. Clip audio is ignored. Never place URLs in the filename field.

## Follow the brief

For a quiet edit use `lereels plan FOLDER --name proof --quiet` with the actual working name. Keep the original phrasing and agreed pauses. Skip invented hooks, scene quotas, extra sounds, title treatments, rehooks, effects and calls to action. Review caption timing, framing and the full meaning. The story and rhythm guidance below applies to styled edits.

## Write one sentence first

Reuse the [editorial workflow](../captions/references/editorial.md) from the cut. For a recording, keep the main point and supporting source IDs in view. Test each scene against that point, including what might disprove or qualify it. Preserve necessary context. For a topic alone, label the proposed angle as a draft and never invent a source ID.

## The frame

| Job (`role`) | When | What it has to do |
|---|---|---|
| **Hook** `hook` | 0 to 3.5 s | Words, movement and sound in the very first picture. A question or a contrast that needs an answer |
| **Setup** `setup` | the next 3 to 5 s | What does this have to do with me? Make a promise |
| **Point** `point` | the middle | One idea in a scene, one main thing in a picture |
| **Proof** `proof` | after a point | A figure, a comparison, a list or a screenshot that makes it believable |
| **Turn** `turn` | "but", "then", "it turns out" | Another shot, another color, another sound, so people feel the change before they understand it |
| **Rehook** `rehook` | about every 13 s with strong energy, 17 s with medium, 24 s with calm | A second and a third opening: a new question, something left open, a reversal |
| **Payoff** `payoff` | the last quarter | The answer to the opening, with the biggest effect of the whole video |
| **Ending** `closing` | the last 3 s | One takeaway, plus an action only if requested |

`lereels plan` arranges a whole video on this frame. Review proposed screen text against the source. Keep spoken captions verbatim.

## The opening

For a title, try two short rows and put asterisks around the one that carries the point. Check the lettering at phone size. These rows appear together, while [spoken captions](../captions/SKILL.md) appear one cue at a time. Use the requested opening. If direction is missing, use the [source-based choice](../reel/references/questions.md) or select one supported opening when delegated. Only use a hook the recording can support.

| Way | Example | Good for |
|---|---|---|
| Contrast | The watch is real / *So why the lawsuit?* | conclusions that go against common sense |
| Overturn | Late again? / *Check the timetable* | when everybody blames the wrong thing |
| Cost | Skip this step / *and lose the rest* | when there is a clear loss |
| Ask them | Would you / *sign this?* | choices and opinions |
| Result first | A tiny shop won / *in court* | stories |
| Half the story | He asked one thing / *Nobody spoke* | a dramatic moment |

- Don't repeat the caption that is on the screen at the same time. The caption is what is being said, and the opening is why to keep listening.
- Don't write "You won't believe", "Shocking" or "99% get this wrong". The engine also refuses figures nobody said.
- Stay close to their own words. A line they did not say is listed on the receipt, and they have to stand behind it.
- Move a line forward only if its speaker, context and qualifications stay clear.

## The rehook: before they want to leave

A rehook doesn't repeat the opening. It **opens the next door**. Look at what comes in the next ten seconds, and turn it into a question:

| What comes next | Rehook |
|---|---|
| what the judge decided | And the judge? |
| the third step | Most people / *skip this one* |
| the real reason | We haven't got / *to the reason* |
| a question to the viewer | What would / *you do?* |

Make every one look different. `rehook` has five kinds of `style`: 0 everything stops, 1 the world turns one color, 2 a card covers the screen, 3 a strip tears through, 4 large words with a symbol.

## The ending

- Let the large words answer the opening. If it asked "So why the lawsuit?", this is where the answer goes.
- For `remember`, stop on the answer. If the creator wants an action, choose one concrete request such as "Save it for your next trip" and put new wording on the receipt.
- If the last line leads back into the first one, the video loops nicely.

## Rhythm for styled edits

| | Strong `high` | Medium `normal` | Calm `calm` |
|---|---|---|---|
| Effects | 2 or 3 in every scene | 2 or 3 in every 2 or 3 scenes | only on the main points |
| Longest time without anything new | about 3 s | about 4.5 s | about 8 s |
| Effects you invented | at least 2 | at least 2 | at least 1 |

- **Take turns between full and quiet.** Three crowded scenes in a row have no main point. Leave half a second of quiet before a big effect.
- **Change the shot.** Never the same one for three scenes in a row.
- **Change the color.** A `"tone"` for a turn or the payoff tells people that something new begins.
- **Effects follow the words.** Write `"at": "the word they say"` for every effect, so that it comes at that moment, not earlier and not later.
- Twice in one video is enough for the same effect. `check` reminds you.

## Sound

The built-in effects and cuts bring their own sounds. Their character follows the style, their loudness follows the voice, and sounds that come too close together are thinned out, so you don't have to care about any of that. Think about this instead:

- **Keep the loud ones for the big moments.** `boom`, `thud` and `stamp` only have weight if they come three to five times in a video.
- **Silence is a sound too.** Half a second of nothing before the payoff is stronger than one more effect.
- An effect of your own needs its own `sounds`. See [effects](../effects/SKILL.md).

## Writing board.json

The format, the shots, the cuts and the 37 built-in effects are in the [board.json reference](references/board.md).

## If they only want a storyboard

**Tool**: `${CLAUDE_PLUGIN_ROOT}/engine/lereels`. If the text above did not turn into a real path, use `engine/lereels` two folders above this file.

**They have a recording**: follow steps 1 to 7 of [reel](../reel/SKILL.md) and hand over the selected preview and receipt (for example `proof-preview.jpg` and `proof-receipt.jpg`). Nothing has to be rendered. Explain in plain words why every scene is the way it is.

**They only have a script or a topic**: you don't need the tool. Use the stated goal and tone. Honor any supplied opening. When creative direction is open, offer two approaches in one question. When delegated, choose one. Then hand over a table covering second, job, what they say, picture, effects, sounds. Add a short note for the shoot: say the opening line first, pause for a second between passages, and pronounce names clearly. That makes the edit much faster.

## Ask yourself six questions when you are done

1. With the sound off, does the selected preview tell me what this video is about?
2. Would the opening make me stop?
3. What would be missing without this scene? If nothing, take it out.
4. Is there a scene that only writes the caption a second time?
5. Would this storyboard still work with another speaker and another topic? Then it isn't good enough yet.
6. Did the person say or confirm every figure, name and year? Would they stand behind every line the receipt lists as not their own?
