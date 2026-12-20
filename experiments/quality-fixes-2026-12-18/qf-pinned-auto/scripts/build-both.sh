#!/usr/bin/env bash
# qf-pinned-auto, after the restart of 2026-12-19: two release builds in the worktree's target folder.
#   1. the head (the default commit): copied to exe-head\
#   2. the record commit's code (auto not the default): highlight-fusion.rs of 2751b26d4 put in the tree,
#      built, copied to exe-pre\, then the head's file restored and its mtime refreshed.
set -u
S=/c/strehl-scratch/impl/qf-pinned-auto
W=/c/strehl-scratch/impl/wt/qf-pinned-auto
F=crates/strehl-cli/src/highlight-fusion.rs
cd "$W" || exit 2
bash "$S/scripts/build.sh" "$S/build-head.log"; e1=$?
echo "head build exit $e1"
[ "$e1" = 0 ] || exit 1
mkdir -p "$S/exe-head" && cp target/release/strehl.exe "$S/exe-head/strehl.exe"
git show 2751b26d4:"$F" > "$F"
bash "$S/scripts/build.sh" "$S/build-pre.log"; e2=$?
echo "pre build exit $e2"
[ "$e2" = 0 ] && mkdir -p "$S/exe-pre" && cp target/release/strehl.exe "$S/exe-pre/strehl.exe"
git checkout HEAD -- "$F"
touch "$F"
git status --short
exit "$e2"
