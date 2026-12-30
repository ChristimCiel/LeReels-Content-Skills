# Try one decision in motion

Use this only if the creator wants moving alternatives. When they already picked a direction or delegated, continue with their edit. A still from `looks` shows type and composition. It cannot demonstrate timing. Keep all media in their private project. Ask before making the two local drafts or sending any frame to an AI service.

## Keep the comparison fair

1. Choose a complete phrase from the checked take, usually 5–8 seconds. Keep the condition, reply or qualification that makes it true. If there is no natural excerpt, offer a single treatment or two stills. Say what can be learned and which file will play. Never show an internal test as a preview.
2. With permission, use an unused named script from the corrected version. Copy the speaker's exact lines and IDs for that phrase into it. Keep the full script untouched. Make its own short plan with the chosen look, pace and goal. Check that the start, cut, ending and any built-in text still belong to the excerpt. Present it as a direction study. A short edit may have a different ending from the full movie.
3. For an existing named short plan called `trya`, run `lereels variant FOLDER --from trya --name tryb` with an unused name. This copies the script, look and board exactly. Make one intentional, visible change in the copy. Keep the cue IDs, timings, crop, seeds, voice, soundtrack and sound cues fixed for a visual comparison. Replanning with another family can also change the audio. If comparing cuts instead, say which pause changes.

## One quiet type experiment

Only when it fits their preference, try a slight forward lean on a key word taken from their recording. Keep body captions upright. To compare a full headline, use the same short title in both boards and change only `title.lean` in the copied look file with `title.font` set to `sans` and `title.latin` set to `null` in both. This affects every title, so isolate it to a comparison with just one. Respect their own typeface. For an existing custom text layer on that word, use the bundled Noto Sans TC (`"font": "sans"`, `"latin": null`) in both versions. See the [layer guide](../../effects/references/layers.md). Compare `"lean": 0` with `"lean": 0.07` (about four degrees), or try `0.123` (about seven). These are skew factors, not degrees. Change just that layer in the **copy**. Keep the same word, position and onset. Check the real phone-size frame, mixed English and Chinese, names and the slanted edges. For missing characters try another approved font or ask. Never change the spelling to fit the design.

Test the movement separately if needed. Let the stressed word settle as it is said, then leave it legible. Use their own timing. If a graphic repeats a caption, keep the clearest one without losing any spoken words. For a request for no movement, stay with `--quiet` and skip this experiment.

## Review and choose

Use the real folder and unused version names in these commands. Run each step separately. Read [the review rules](../../../docs/review.md) first.

```sh
lereels compare FOLDER --from trya --name tryb
lereels check FOLDER --name trya --json
lereels check FOLDER --name tryb --json
lereels preview FOLDER --name trya
lereels preview FOLDER --name tryb
```

Stop on a block or error. Resolve review questions with the person using the corresponding preview and receipt. After permission for both local trials, on a passing check use the following. For an explicitly reviewed draft, also pass its own `--reviewed REVISION` to the check and render. Never approve a version yourself.

```sh
lereels render FOLDER --name trya --draft --strict
lereels render FOLDER --name tryb --draft --strict
```

Watch the actual `trya-draft.mp4` and `tryb-draft.mp4` at normal speed. Confirm that the spoken line and the timing match and the intended change is visible. If either fails, stop. Explain the issue and offer the current stills or a single edit. Never pair an old file with a new one. Give the local paths, duration and the exact moment to watch. Let the creator choose either, mix them, reject both or delegate.

Apply only the selected change to a fresh variant of the full edit. Recheck that phrase in context, the full board and receipt. Ask separately for approval of the complete version before the final render. A local comparison does not authorize publishing, sharing or saving preferences.
