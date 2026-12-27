# Contributing to LeReels Content Skills

A useful first contribution can be a single sentence. If a caption breaks between a number and its unit, show the expected line break with an invented phrase. The team can turn that into a repeatable test.

## Start with an issue

| What you noticed | Where to start | What helps |
|---|---|---|
| A step fails | [Report a problem](https://github.com/ChristimCiel/LeReels-Content-Skills/issues/new?template=01-problem.yml) | Name the step, system, version and expected result. |
| A workflow is awkward | [Suggest a change](https://github.com/ChristimCiel/LeReels-Content-Skills/issues/new?template=02-idea.yml) | Show one small improvement and how to check it. |
| Words need a better translation | [Request a language](https://github.com/ChristimCiel/LeReels-Content-Skills/issues/new?template=03-language.yml) | Identify the locale, task and preferred wording. |

Use the [coffee example](examples/coffee/README.md) or an invented sentence. For setup issues, report whether `engine/lereels doctor` showed `READY` or name the missing requirement. Local edits stay on your machine until you choose to share them.

Leave out recordings, transcripts, prompts, screenshots, logs, personal details, file paths and credentials. Check the title, too. If you cannot describe something safely, stop. For a security concern, use GitHub's private vulnerability reporting only if the repository offers it.

## What happens next

A maintainer can ask for a smaller example, invite a focused change or close the issue with a reason. Wait for an invitation before sending a patch. Documentation corrections, translations and small test cases are good places to start. Please keep unrelated refactors, new dependencies, generated media and workflow changes separate.

If invited, work on a branch and reference the issue in your pull request. Explain the change, how you tested it and how to undo it. Submit only material you can share under the [project license](LICENSE.md). The maintainer reviews the diff and checks, may request revisions and decides whether to merge. A new commit needs another look.

## Test publishing privately

Use the bundled MP4 and the offline checks in the [publishing guide](docs/publishing.md). Mock every network request in tests. Report the platform and the step that failed using invented text. Omit account names, post IDs, signed links, authorization screens and tokens.

## Check a local change

Read [the editing workflow](AGENTS.md). Stage only the intended changes. From the repository root, verify that snapshot after [setup](README.md#set-it-up). The test runner uses Git, Python 3, `uv`, tar and FFmpeg.

```sh
sh engine/verify.sh
```

The command checks whitespace, paths and common credential patterns, then runs the full tests and reference pictures from an isolated copy. With dependencies already cached, set `UV_OFFLINE=1` for offline use. Include the verified tree ID in the review. Repeat after any change. An unavailable remote check is still pending. Inspect the entire staged diff yourself, including links. If a credential was shared, revoke it at its provider.

Compare any changed pictures by eye. Keep the original reference images until the change has been reviewed. When updating a command, update the corresponding skill, English instructions and [Traditional Chinese instructions](docs/zh-TW/README.md).

Keep original copyright notices and review the [asset credits](THIRD_PARTY.md) and [name and logo guidance](TRADEMARKS.md) before distributing a modified copy.
