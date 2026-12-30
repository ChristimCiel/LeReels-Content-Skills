# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
"""Stage only the files needed by a local plugin, even when installing from a ZIP."""

import os
import shutil
import sys
from pathlib import Path

# Keep this list explicit. A glob could pick up private recordings, notes or credentials.
FILES = """
.claude-plugin/icon.png
.claude-plugin/marketplace.json
.claude-plugin/plugin.json
AGENTS.md
CLAUDE.md
LICENSE.md
THIRD_PARTY.md
TRADEMARKS.md
docs/publishing.md
docs/review.md
docs/zh-TW/publishing.md
engine/assets/face_finder-LICENSE.txt
engine/assets/face_finder.onnx
engine/assets/fonts/OFL.txt
engine/assets/fonts/hand.ttf
engine/assets/fonts/latin-Anton.ttf
engine/assets/fonts/latin-Arcade.ttf
engine/assets/fonts/latin-ArchivoBlack.ttf
engine/assets/fonts/latin-Bangers.ttf
engine/assets/fonts/latin-BebasNeue.ttf
engine/assets/fonts/latin-Bungee.ttf
engine/assets/fonts/latin-Candy.ttf
engine/assets/fonts/latin-CaveatBrush.ttf
engine/assets/fonts/latin-Cockpit.ttf
engine/assets/fonts/latin-DMSerifDisplay.ttf
engine/assets/fonts/latin-Diner.ttf
engine/assets/fonts/latin-Fredoka.ttf
engine/assets/fonts/latin-JetBrainsMono.ttf
engine/assets/fonts/latin-PatrickHand.ttf
engine/assets/fonts/latin-Placard.ttf
engine/assets/fonts/latin-Salon.ttf
engine/assets/fonts/latin-SpaceGrotesk.ttf
engine/assets/fonts/latin-Syne.ttf
engine/assets/fonts/latin-Unbounded.ttf
engine/assets/fonts/marker.ttf
engine/assets/fonts/pixel.ttf
engine/assets/fonts/round-900.ttf
engine/assets/fonts/sans-500.ttf
engine/assets/fonts/sans-900-1.ttf
engine/assets/fonts/sans-900-2.ttf
engine/assets/fonts/sans-900-3.ttf
engine/assets/fonts/serif-900.ttf
engine/assets/icons-LICENSE.txt
engine/assets/icons.json
engine/assets/person_finder-LICENSE.txt
engine/assets/person_finder.tflite
engine/assets/sounds.npz
engine/assets/words-LICENSE.txt
engine/assets/words.txt.gz
engine/lereels
engine/lereels_kit/__init__.py
engine/lereels_kit/board.py
engine/lereels_kit/captions.py
engine/lereels_kit/cli.py
engine/lereels_kit/context.py
engine/lereels_kit/color.py
engine/lereels_kit/cut.py
engine/lereels_kit/decor.py
engine/lereels_kit/effects.py
engine/lereels_kit/faces.py
engine/lereels_kit/grounds.py
engine/lereels_kit/languages.py
engine/lereels_kit/layers.py
engine/lereels_kit/layout.py
engine/lereels_kit/listen.py
engine/lereels_kit/looks.py
engine/lereels_kit/media.py
engine/lereels_kit/paint.py
engine/lereels_kit/person.py
engine/lereels_kit/phonetics.py
engine/lereels_kit/plan.py
engine/lereels_kit/preflight.py
engine/lereels_kit/project.py
engine/lereels_kit/proofread.py
engine/lereels_kit/publish.py
engine/lereels_kit/publish_history.py
engine/lereels_kit/publish_media.py
engine/lereels_kit/publish_meta.py
engine/lereels_kit/publish_source.py
engine/lereels_kit/publish_youtube.py
engine/lereels_kit/receipt.py
engine/lereels_kit/render.py
engine/lereels_kit/review.py
engine/lereels_kit/sample.py
engine/lereels_kit/script.py
engine/lereels_kit/sounds.py
engine/lereels_kit/stage.py
engine/lereels_kit/text.py
engine/lereels_kit/verify.py
engine/lereels_kit/versions.py
engine/pyproject.toml
engine/requirements.txt
engine/uv.lock
skills/captions/SKILL.md
skills/captions/references/editorial.md
skills/captions/references/traditional-chinese.md
skills/check/SKILL.md
skills/effects/SKILL.md
skills/effects/references/examples.md
skills/effects/references/layers.md
skills/publish/SKILL.md
skills/reel/SKILL.md
skills/reel/references/install.md
skills/reel/references/motion.md
skills/reel/references/questions.md
skills/reel/references/questions.zh-TW.md
skills/reel/references/script.md
skills/rough-cut/SKILL.md
skills/storyboard/SKILL.md
skills/storyboard/references/board.md
engine/lereels_kit/selftest.png
""".strip().splitlines()


def stage(root, target):
    root, target = root.resolve(), target.expanduser().absolute()
    if root in target.resolve().parents:
        raise ValueError("Choose a destination outside the repository.")
    target.mkdir(mode=0o700)
    try:
        for name in FILES:
            source = root / name
            if source.resolve() != source or not source.is_file():
                raise ValueError("Missing or linked plugin file. Start from a clean download.")
            dest = target / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with source.open("rb") as src, dest.open("xb") as dst:
                shutil.copyfileobj(src, dst)
            dest.chmod(0o700 if name == "engine/lereels" else 0o600)
    except BaseException:
        shutil.rmtree(target)
        raise


if __name__ == "__main__":
    os.umask(0o077)
    if len(sys.argv) != 2:
        sys.exit("Use python3 -I engine/plugin_copy.py NEW_FOLDER")
    try:
        stage(Path(__file__).resolve().parents[1], Path(sys.argv[1]))
    except (OSError, ValueError):
        sys.exit("Use a complete, unmodified download and an unused folder outside it. Check permissions and disk space.")
    print("Private plugin copy ready. Keep recordings and projects outside this folder.")
