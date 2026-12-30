# One decision from this recording

[繁體中文](questions.zh-TW.md)

Use the person's language. Make this a conversation. Choose only the branch you need. Never paste examples, labels or placeholders into a user's edit.

## Start with the smallest missing piece

- **New session, no file.** When the skill is invoked with no brief, welcome them and give one concrete next step. “Send one English or Mandarin voice recording or video. I can suggest two ways to edit a line from it, or you can give me a direction.” Skip the welcome if they already supplied the brief or recording.
- **File alone.** Acknowledge the selected filename. “Would you like me to read this take locally and suggest two ways to cut it, make subtitles only, or do something else?” Wait for the intended task and processing permission. Confirm the main take for multiple files. Use the existing setup consent in [reel](../SKILL.md) if needed. If processing is unavailable, state the blocker and ask for the missing input.
- **A clear request.** Start authorized source work first. Use directions already given in the conversation or saved with permission in this project. The latest request wins. Keep any specified words, visual identity, silences, audience and exclusions. Never browse other creators' folders for taste.
- **Quick.** When asked to decide, choose and explain one concrete edit from this take. Skip creative questions. Delegation covers only creative gaps.

## B-roll for a full edit

After authorized transcription, before planning, settle any open footage choice once in both Director and Quick. Skip captions-only and rough cuts. In Director combine this with the style turn. Use names for footage choices and reserve letters for style. Tie one or two practical shots to a real quote or action. Name a moment to keep on the original speaker. Replace the examples with this recording's details.

> You say “room for a desk” as you reach the window. I'd keep the walk to the window and cut to the view on “desk”. Do you have a wide shot from the door or a close-up of the desk? You can send your own raw clips or say “use what’s here”.

For a listing, promotion, client, sponsored or monetized edit, offer only cleared originals and existing material. Otherwise, when browsing is available, add this option in the same turn:

> I can also look for illustrative stock online with your permission. Using any online B-roll makes the entire cut **non-commercial only** under LeReels policy. That rules out ads, sponsorships and monetization. Would you like a search only, or do you also approve downloading permitted clips under that restriction?

If they have no footage, offer a short shot list or use the existing material. If they delegate the footage decision, answer only the style part or decline, stay local. Keep going after permission to edit. If waiting for promised clips, ask whether to proceed with what is available. For supplied files confirm the main take, the approved clips and usage rights. Inspect only those files. Preserve signature actions and explain where to return to the speaker.

Ask before searching. Search-only permission covers candidate pages only. Show the sources. Require explicit permission to download and acceptance of the non-commercial condition for the entire edit before fetching any clip. Both actions may be approved in one clear reply. Use generic visual terms. Keep quotes, addresses, files and private details out of queries. Use authorized stock sources, inspect each asset's editing, credit and distribution terms and skip unclear rights, music, social media rips and login walls. Ask which candidates to include. Label illustrations and never imply they show the actual place, person or event. If access or permission is missing, use cleared local clips or the current material.

Carry source, credit and use limits through review, handoff and sharing. Count only clips in the current cut. A change to commercial use or withdrawal pauses use of affected clips. Offer a variant that omits or replaces online footage with cleared originals. Recheck sources and obtain fresh approval before export.

## One creative question when direction is open

After source and context checks, pick a distinctive, unambiguous line. Quote it briefly with its real time. Name one observable trait of the delivery. If you have cue durations alone, describe the spacing as measured and say that you have timing only. Keep the treatment tentative. Use the actual `source` cue start and end. Inspect `delivery.pauses` with its `after` and `seconds`. A gap between transcript rows can reflect recognition timing. Respect the creator's requests on phrasing, fillers and natural pauses. Claim a breath, laughter, stress or tone only after hearing it.

Use the speaker's own phrasing, timing and personal taste to recommend one direction. Offer two genuinely different treatments of this moment. Tie motion, a pause and caption emphasis to what the speaker means. For voice alone, describe a specific composition using their words or approved images. Include a restrained choice where appropriate. Ask once in plain language. Fill every slot from this take before speaking.

Phrase the first recommendation as a guess they can correct. Personal taste can include how much of their natural delivery to keep, how they like their footage cut, what should move and how the type should look. A fast delivery can call for a quiet edit. For an interview, honor the commissioning creator's taste while keeping each speaker's words intact. If they haven't shared any taste yet, ask which treatment feels like them and what they would avoid in this cut. Make it easy to point to a word, a beat or an approved reference. A creator can simply answer with a letter.

Treat both options as suggestions about this cut. Keep identities, relationships, feelings and events exactly as supported. Avoid guessing gender from a voice. A creator's silence is not consent. If they gave a constraint, demonstrate how each option honors it. Word the question in their language. Include a way to say what feels wrong, even if they have no editing vocabulary.

> At [time] you say “[short phrase]”. [Timing observation and what you recommend.] Should I A [hold or reveal something on a specific word] or B [show the same point through a different visual action]? You can mix them, give your own direction, or leave it to me.

If they specified one dimension, hold it constant across both options. Avoid asking for a second style decision. Wait for the answer. Preserve choices they combine. If the person delegates now, switch to Quick. After they choose the treatment, use the agreed footage or local fallback and move to the board. Ask separately for missing approvals and unresolved meaning. Offer [a still comparison](../SKILL.md#3-director-only-decide-the-missing-detail) on request.

## Translate the answer privately

| Setting | Creative range | Engine |
|---|---|---|
| Energy | **Strong** for frequent accents, **Medium** for alternating focus, **Calm** for isolated emphasis | `--energy high`, `normal`, `calm` |
| Look | **Bold**: bold type, comic, sticker<br>**Clean**: clean, glass, poster, news flash<br>**Story**: cinema, notebook, retro, magazine<br>**Tech**: neon, pixel, interface  |  `--feel bold`, `clean`, `story`, `tech` |
| Ending | **Comment**, **save**, **follow**, **send it to a friend**, **just remember the point**  |  `--goal comment`, `save`, `follow`, `share` (there are also `link` for a link in the bio and `remember` to end on the answer) |

For a styled plan use `--goal remember` unless they ask for an action. Preserve meaningful pauses with `--pace original`. For speech with simple captions and no added effects choose `--quiet`. Existing room sound remains. Omit `--hook`, `--energy` and `--goal` on this route. Use only material authorized for this project. A first setup needs explicit permission for tools and models. Say where they will go and what the assistant can see. Keep processing local and ask separately before sharing.

## Review and small changes

Show their storyboard and receipt together. State how the chosen treatment serves the quoted line. Ask for approval to export this exact cut, including new lines and corrections, or for the one detail to adjust. A request to change a scene pauses export.

Use a [variant](../SKILL.md#several-videos-from-one-recording) with a new name. Locate the real scene by quote or timestamp. For a smaller accent, change that layer's size. For fewer sounds reduce that hit. Keep approved timing, framing and copy. A global replan can erase hand edits and needs separate permission. Changing energy alone leaves the existing effects in place. Compare, inspect the changed scene and adjacent cut, then review the new revision. Ask before saving a look within this project.

Follow the [approval workflow](../SKILL.md#8-export-only-the-approved-revision) with `lereels check FOLDER --name proof --json`. Once the speaker explicitly approves the exact version and export, require `lereels check FOLDER --name proof --json --reviewed REVISION` to return a complete schema 1 `pass` (0) with the same revision and `reviewed` true. Only then run `lereels render FOLDER --name proof --strict --reviewed REVISION`. Missing data, questions or changes pause export. Replacement and publishing require separate approval.
