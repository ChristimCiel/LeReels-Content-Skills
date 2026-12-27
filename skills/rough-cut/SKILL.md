---
name: rough-cut
description: Rough cut only. Takes the pauses, filler words, retakes and detours out of a talking-head video, an interview, a lesson or a podcast recording, adds no effects, and hands back a video that flows. Use it for "remove silences and retakes", "cut out the ums", "tighten this up", "rough cut this", 「幫我粗剪」「剪掉空白和 NG」「把停頓拿掉」. For a finished short video with effects and sound, use reel.
---

# Rough cut

**Tool**: `${CLAUDE_PLUGIN_ROOT}/engine/lereels`. If the text above did not turn into a real path, use `engine/lereels` two folders above this file.

1. Ask one question: **How tight?** Tight (almost no pauses) / natural (room to breathe) / relaxed (only the obvious gaps). The first time, add "Can I download about 400 MB of tools?" When they agree, run `lereels setup` (for Mandarin `lereels setup --lang zh`).
2. `lereels listen FILE --out PRIVATE/FRESH.reel` with an unused private path outside the installation.
3. Read [how to edit the script](../reel/references/script.md) and the [caption rules](../captions/SKILL.md), then edit `script.txt`: delete repeats (`=`), fillers (`~`) and detours. Never cut a word that changes the meaning.
4. `lereels plan FOLDER --captions --pace normal`. Use `tight` for a tight cut and `calm` for a relaxed one.
5. Run `lereels check FOLDER`, fix each `FIX` and resolve open questions. Show the storyboard and receipt from `lereels preview FOLDER`. Check [caption placement on a phone](../../docs/review.md#review-the-frame).
6. Tell the person how long it was, how long it is now, and which parts you took out. Describe them in their own words, not only by number. When they agree, `lereels render FOLDER`.

The video has captions, because most people watch with the sound off. It comes out as a vertical video of 1080 × 1920. New plans preserve the full width of landscape video. Check both edges at phone size and ask before using `--framing crop` on a separate plan.
