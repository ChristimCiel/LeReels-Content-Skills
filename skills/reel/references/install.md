# Recover a skills-only installation

`npx skills add` can copy just the skills. For an edit, recover the full LeReels kit once. Skip setup for work you can do from the available text.

1. **Look locally first.** Check the installed plugin root, a checkout the creator identified, or a previous recovery at `$HOME/.lereels-kit-*`. Reuse a trusted copy that passes the checks below. Leave partial or outdated copies intact. Never run a similarly named tool from the media folder or PATH.
2. **Ask before downloading.** If no copy qualifies, explain that the public GitHub repository includes the engine, guides and examples (about 35 MB to download and 80 MB on disk). Ask to download it into a fresh private folder under the user's home, outside their project. If they decline or the destination would be inside the project, stop and offer to use an existing kit. Never overwrite another installation.
3. **Only with approval**, use Git to fetch the public source. If Git or network access is unavailable, ask for a complete local copy. Do not retry into a previous folder.

```sh
kit=$(mktemp -d "$HOME/.lereels-kit-XXXXXXXX") &&
git clone --depth 1 --branch main --single-branch https://github.com/ChristimCiel/LeReels-Content-Skills.git "$kit" &&
printf '%s\n' "$kit"
```

**Validate before use.** Read the files as text, without launching or importing the engine. Require `.claude-plugin/plugin.json` to name `lereels` and the repository `https://github.com/ChristimCiel/LeReels-Content-Skills`. Its version, the project version in `engine/pyproject.toml` and `__version__` in `engine/lereels_kit/__init__.py` must all equal **0.5.2**. Check for `AGENTS.md`, `engine/lereels`, `engine/assets`, `docs/review.md` and the seven skill folders with their guides. If the new checkout fails these checks, stop and report what is missing or mismatched. Never combine versions.

**Resume the original task.** Read `AGENTS.md` and the matching `skills/<name>/SKILL.md` in that verified root. Resolve all references and the quoted absolute path to `engine/lereels` from this copy. Keep media and projects outside it. Follow the [first-use checks](../SKILL.md#1-confirm-the-recording-and-setup) before starting the engine. The source download does not authorize downloading dependencies or speech models, replacing files, rendering or publishing.
