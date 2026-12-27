# Contributing to LeReels Content Skills

## Report an issue

Use the [coffee example](examples/coffee/README.md) or an invented sentence to show one problem at a time. Include the version, operating system, step, expected result and actual result. For setup issues, report whether `engine/lereels doctor` showed `READY` or name the missing requirement.

Keep recordings, transcripts, screenshots, full logs, personal details, file paths and credentials out of reports. Do not include material you lack permission to share. If a safe example is impossible, leave the details out.

## Suggest a change

Describe the task, the smallest change that would help and how to verify it. For a caption issue, show the expected line breaks using an invented phrase. For an effect, describe its trigger and what the viewer should see. Include the language when relevant.

Use Issues for suggestions. Code pull requests are currently closed by project policy.

## Check a local change

Read [the editing workflow](AGENTS.md). From the repository root, run the following checks after [setup](README.md#set-it-up).

```sh
engine/test.sh
engine/lereels selftest
```

Compare any changed pictures by eye. Keep the original reference images until the change has been reviewed. When updating a command, update the corresponding skill, English instructions and [Traditional Chinese instructions](docs/zh-TW/README.md).

Keep original copyright notices and review the [license](LICENSE.md), [asset credits](THIRD_PARTY.md) and [name and logo guidance](TRADEMARKS.md) before distributing a modified copy.
