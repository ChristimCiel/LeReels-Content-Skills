#!/bin/sh
# Copyright 2026 LeReels. SPDX-License-Identifier: LicenseRef-FSL-1.1-ALv2
# Check the actual staged snapshot locally, or two named revisions in CI.
set -eu
umask 077
cd "$(dirname "$0")/.."
case "$#" in
  0) base=HEAD; tree=$(git write-tree) ;;
  2) base=$(git rev-parse --verify "$1^{tree}"); tree=$(git rev-parse --verify "$2^{tree}") ;;
  *) echo "Use sh engine/verify.sh [BASE HEAD]" >&2; exit 2 ;;
esac
git diff --check "$base" "$tree"
python3 .github/check_paths.py "$base" "$tree"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
trap 'exit 1' HUP INT TERM
mkdir "$work/source"
git archive --format=tar --output="$work/code.tar" "$tree"
tar -xf "$work/code.tar" -C "$work/source"
cd "$work/source"
export LEREELS_HOME="$work/home" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
engine/test.sh
engine/lereels selftest
printf 'Verified tree %s\n' "$tree"
