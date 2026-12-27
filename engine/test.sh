#!/bin/sh
# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
# Runs every test in the engine's own environment. No model and no video file is needed.
here="$(cd "$(dirname "$0")" && pwd)"
export UV_PROJECT_ENVIRONMENT="${LEREELS_HOME:-$HOME/.lereels}/env"
cd "$here" && PYTHONPATH="$here" exec uv run --quiet --frozen python -W ignore -m unittest discover -s tests "$@"
