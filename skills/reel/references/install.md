# Recover a skills-only installation

`npx skills add` may copy only the writing and editing guides. Skip setup for text-only work. Ask for the selected recording before recovering tools for a new edit. For a video, use one complete kit for both the instructions and the engine.

1. **Look locally first.** Check the installed plugin, a checkout the creator identified or a previous recovery at `$HOME/.lereels-kit-*`. Reuse a trusted matching kit immediately after the checks below. Keep old copies, private projects and models intact. Never run a similarly named tool from the media folder or PATH.
2. **Ask before downloading.** If no copy qualifies, ask to fetch the public source, engine and assets in a fresh private folder under the user's home, outside their project. If they decline, Git is unavailable or the network fails, ask for a complete local copy.
3. **Only with approval**, use the matching release tag if published. If Git reports that the tag is absent, try `main` once and apply the same version check. Stop on errors. Never retry into an existing installation.

```sh
repo=https://github.com/ChristimCiel/LeReels-Content-Skills.git
ref=v0.5.6-preview.1
git ls-remote --exit-code --refs "$repo" "refs/tags/$ref" >/dev/null || {
  [ "$?" -eq 2 ] || exit 1
  ref=main
}
kit=$(mktemp -d "$HOME/.lereels-kit-XXXXXXXX") &&
git clone --depth 1 --branch "$ref" --single-branch "$repo" "$kit" &&
printf '%s\n' "$kit"
```

**Validate before use.** Read files as text, without launching or importing the engine. Require `.claude-plugin/plugin.json` to name `lereels` and the repository `https://github.com/ChristimCiel/LeReels-Content-Skills`. Its version, the project version in `engine/pyproject.toml` and `__version__` in `engine/lereels_kit/__init__.py` must all equal **0.5.6**. Check for `AGENTS.md`, `engine/lereels`, `engine/assets`, `docs/review.md` and all seven skill folders with their guides. Reject any incomplete or mismatched copy. If `main` has moved on, offer a matching local kit or ask to update all skills together and start a fresh session. Never combine versions.

**Resume the original task.** Read `AGENTS.md` and the matching `skills/<name>/SKILL.md` in that verified root. Resolve all references and the quoted absolute path to `engine/lereels` from this copy. Keep media and projects outside it. Follow the [first-use checks](../SKILL.md#1-confirm-the-recording-and-setup) before starting the engine. Source download permission covers only this kit. Ask separately before downloading dependencies or speech models, replacing files, rendering or publishing.
