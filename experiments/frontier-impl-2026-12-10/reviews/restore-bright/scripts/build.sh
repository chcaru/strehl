#!/bin/sh
# Reviewer of restore-bright: release build of the CLI in the review worktree. Log and exit code kept.
set -u
WT=/c/strehl-scratch/impl/wt/review-restore
LOG=/c/strehl-scratch/impl/review-restore/logs
mkdir -p "$LOG"
export CARGO_BUILD_JOBS=8 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
export PATH="$PATH:/c/Users/chris/AppData/Local/bin/NASM"
cd "$WT" || exit 2
name=${1:-build}
shift || true
git -C "$WT" rev-parse HEAD > "$LOG/$name.head"
git -C "$WT" status --short >> "$LOG/$name.head"
cargo "$@" > "$LOG/$name.log" 2>&1
rc=$?
echo "exit $rc" >> "$LOG/$name.log"
echo "exit $rc"
grep -c "Compiling" "$LOG/$name.log"
tail -5 "$LOG/$name.log"
