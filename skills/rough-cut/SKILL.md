---
name: rough-cut
description: Use only for an explicit rough cut or removal of pauses and retakes. Route a bare filename, “LeReels” with a take, or a request for a first Reel draft to the reel skill. Takes the pauses, filler words, retakes and detours out of a talking-head video, an interview, a lesson or a podcast recording, adds no effects, and hands back a video that flows. Use it for "remove silences and retakes", "cut out the ums", "tighten this up", "rough cut this", 「幫我粗剪」「剪掉空白和 NG」「把停頓拿掉」. For a finished short video with effects and sound, use reel.
---

# Rough cut

If the creator only invoked LeReels with a file or asked to try a Reel, start with [reel](../reel/SKILL.md). Reserve this route for an explicit dialogue trim.

If a needed guide or `../../engine/lereels` is missing, follow [installation recovery](../reel/references/install.md). If that file is missing too, ask before fetching https://github.com/ChristimCiel/LeReels-Content-Skills/blob/main/skills/reel/references/install.md
Ask before any download, including dependencies on first launch. Skip setup for text-only work.

Check the [selected recording](../../AGENTS.md#source-of-every-edit) before editing. Follow that source check on resume, including `proofread FOLDER --json --source FILE` with the selected original.

**Tool**: `${CLAUDE_PLUGIN_ROOT}/engine/lereels`. If the text above did not turn into a real path, use `engine/lereels` two folders above this file.

1. Acknowledge the rough cut and captions in one sentence. Use the pace they requested, or natural when delegated. Only if open, ask **How tight?** Tight (almost no pauses) / natural (room to breathe) / relaxed (only obvious gaps) / keep every pause. Follow [setup and permission checks](../reel/SKILL.md#1-confirm-the-recording-and-setup) before processing.
2. `lereels listen FILE --out PRIVATE/FRESH.reel` with an unused private path outside the installation.
3. Follow the [editorial workflow](../captions/references/editorial.md), [script guide](../reel/references/script.md) and [caption rules](../captions/SKILL.md). Run `lereels proofread FOLDER --json`, check the whole take and use `--context` for supported homophone corrections on a named copy before cutting. Inspect repairs and deferred items. Keep the agreed scope. Remove only unwanted repeats, pauses and fillers. Retain each speaker's objections and conditions and recheck the evidence after cutting. Use the actual copy name in place of `proof` below.
4. `lereels plan FOLDER --name proof --captions --pace normal`. Use `tight` for a tight cut, `calm` for a relaxed one and `original` for all pauses.
5. Run `lereels check FOLDER --name proof --json`, fix each `FIX` and resolve open questions. Show the storyboard and receipt from `lereels preview FOLDER --name proof`. Check [caption placement on a phone](../../docs/review.md#review-the-frame).
6. Tell the person how long it was, how long it is now, and which parts you took out. Describe them in their own words, not only by number. Follow the [revision approval steps](../reel/SKILL.md#8-export-only-the-approved-revision). After explicit approval, require `lereels check FOLDER --name proof --json --reviewed REVISION` to pass on that exact revision. Then use `lereels render FOLDER --name proof --strict --reviewed REVISION`.

The video has captions, because most people watch with the sound off. It comes out as a vertical video of 1080 × 1920. New plans preserve the full width of landscape video. Check both edges at phone size and ask before using `--framing crop` on a separate plan.
