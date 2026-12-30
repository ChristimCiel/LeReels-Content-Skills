# Changelog

## 0.5.6 · Public preview · 2026-12-31

- Ask for specific raw shots before storyboarding. Creators can stay with their take or opt into permitted online B-roll for a non-commercial edit.
- Cut to silent local MP4 or MOV footage while keeping the main voice and subtitles. Review clip sources, timing and usage restrictions with the edit. Changing the clip requires a fresh review.
- Preserve full frames by default, allow inspected close crops and normalize phone inserts. Deliver a matching .broll.txt source record. Give a local recovery step for mixed audio.

## 0.5.5 · Public preview · 2026-12-31

- Start with one take and no written brief. When the editing skill opens, it explains what to send. After permission, it uses the speaker's words, cue timing and preferences to recommend a cut and offer an alternative. The creator can mix choices or delegate.
- Check the original file on resume with `proofread --source FILE`. Show the pace and gaps in this recording. Keep previous projects readable and ask before reusing them.
- Use `plan --quiet` to preserve pauses and add still captions without extra sound cues or moving graphics. Compare an optional pair of local direction drafts using named variants. Review the full edit separately before export.
- Update the plugin and standalone skill recovery instructions together. Start a new conversation after updating.
- Check the decoded draft picture, timing, flashes and audio before replacing a previous draft. A blocked storyboard stops before publishing a new preview.

## 0.5.4 · Public preview · 2026-12-31

- Start from the creator's own recording. Remove bundled videos, project files and gallery previews from the source download. Existing installations should update and open a fresh session.
- Ask about the intended feel with options based on the transcript. Check the source, opening, motion cues and on-screen wording before export.
- Use placeholders in effect guidance so the assistant supplies details from the current edit.

## 0.5.3 · Public preview · 2026-12-28

- Give the editing assistant similar-sounding readings from the second Mandarin recognizer and English spelling candidates. Check unflagged speech against the whole recording.
- Use `proofread --context` to validate the assistant's proposed spellings against the current transcript and its supporting lines. Preview changes or apply them to a new script with `--save-as`. Keep the original recording, transcript and timing.
- Defer ambiguous replacements, protected terms, sensitive changes and unresolved readings. Review the corrected copy before export. The speech models are unchanged.
- Give audio-only edits a visual ending when a long conclusion needs to stay in timed captions.

## 0.5.2 · Public preview · 2026-12-28

- Keep Mandarin comparisons, paired descriptions and results together in the first transcript and edited captions. Give spoken English corrections room after a pause.
- End Quick edits with the speaker's question or conclusion, even when an invitation follows. Keep new wording on the review receipt.
- Start with one install command for Claude Code or Codex CLI. Guide first use, updates and recovery when the editing engine is missing.
- Check the video encoder and Python dependencies before editing. Explain how to start with a voice-over when given only photos.

## 0.5.1 · Public preview · 2026-12-28

- Add an optional link to the LeReels Beta website after a finished edit. Local editing and export need no LeReels account.
- Keep the suggestion out of videos, captions, publishing, drafts and redirected output. To hide it in the terminal, set `LEREELS_NO_SUGGESTIONS=1`.

## 0.5.0 · Public preview · 2026-12-27

- Check for curl before fetching models and keep FFmpeg setup instructions in the selected recording language.
- Walk through corrections on a copy of the coffee lesson. Build the audio-only example from its own transcript.
- Include rehearsal instructions for plugin copies without sample media. Replan effect changes on a separate version.
- Rename the modified pixel font to Tile Eleven. Its glyphs, spacing and attribution stay the same.
- Keep spelling hints separate from approval of new names and amounts on screen.
- Read the whole recording before cutting. Check the main point and its limits against the retained passages. Revisit uncertain words in context with the installed speech models.
- Use `proofread` to inspect a transcript or start a separate working script. Keep the original text and timing. Flag disputed figures, negatives and passages that only one recognizer heard.
- Break captions at punctuation and pauses. Use at most seven Chinese characters or seven English words per cue, aiming for six English words or fewer when space is tight.
- Keep captions, progress bars and grouped overlays in the safe area of new storyboards. Check the preview again when switching an older edit to the new layout.
- Fit the full width of landscape footage in new picture windows. Keep existing edits intact and offer an explicit crop option.
- Keep an English Quick opening from trailing into an unfinished phrase when space runs out.
- Check readiness for a specific language with `doctor --lang`. Flag repeated word endings when the second transcript differs.
- Review question marks and statements separately. Confirm split captions row by row. Compare caption edits by line and renew earlier reviews.
- End each publishing text field with `/end` on its own line before answering settings. This includes the title and description separately.
- Start with a spoken-word storyboard and editable effects. Compare the changed text, review corrections and export subtitles on the edited timeline.
- Install from a file list that excludes local projects. Keep new work private to the current user.
- Check the exact media bytes before sharing a link. Inspect local results after an interrupted submission and reconcile one destination at a time.
- Prepare and rehearse a post for Instagram Reels, YouTube or Threads. Editing still ends at a local video.
- Check one account separately. A live submission requires a private terminal and a fresh confirmation for that account.
- Prepare a separate MP4 for Instagram or Threads without changing the original. A direct HTTPS link is required for those two APIs.
- Follow the English or Traditional Chinese publishing guide for app-based sharing without API credentials.

## 0.4.0

- Check recording inputs before creating a project. Retry an interrupted setup without accepting partial speech models.
- Protect overlapping version names and save edited plans and verified renders in stages. Copy and compare edits with `variant` and `compare`.
- Fix photo lifetime, transparency and orientation, short opening lines and title duration.
- Review new text and corrected captions with `check --json` and gate exports with `render --strict`. Plain `check` remains interactive.
- Save styles per project. To reuse an older shared look, select its file explicitly with `--look FILE`.
- Choose Quick or Director in the reel skill. Explore the bilingual guides, illustrated examples and contribution forms.

## 0.3.1

- Six skills cover the full edit, rough cuts, captions, storyboards, effects and final review.
- The local engine reads English and Mandarin speech, renders vertical video and exports subtitles.
- The storyboard preview includes a receipt that matches on-screen text to the source recording.
- English and Traditional Chinese guides include a coffee example with editable project files.
