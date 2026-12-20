#!/usr/bin/env bash
# Review of qf-clidevelop: clippy and fmt --check for strehl-cli and strehl-edit, on the lane's head (the
# review worktree) and on its base, main of 2026-12-20 (a `git archive` of Cargo.toml, Cargo.lock, rust-toolchain.toml,
# crates and third-party in the reviewer's scratch). Same target folder, --jobs 6, --locked, no -q.
# Each exit code is captured before any filtering.
#   bash lints.sh <head tree> <base tree> <log dir>
set -u
HEAD_TREE=$1; BASE_TREE=$2; LOGS=$3
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\wt\qf-clidevelop\target'
mkdir -p "$LOGS"
for side in head base; do
  if [ "$side" = head ]; then T=$HEAD_TREE; else T=$BASE_TREE; fi
  for crate in strehl-cli strehl-edit; do
    (cd "$T" && cargo clippy --locked --jobs 6 -p "$crate" --all-targets --no-deps -- -D warnings \
      > "$LOGS/clippy-$crate-$side.log" 2>&1); echo "clippy $crate $side exit=$?" >> "$LOGS/exits.txt"
    (cd "$T" && cargo fmt -p "$crate" -- --check > "$LOGS/fmt-$crate-$side.log" 2>&1)
    echo "fmt $crate $side exit=$?" >> "$LOGS/exits.txt"
  done
done
