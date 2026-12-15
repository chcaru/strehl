#!/bin/sh
# Review of lane restore-short: one cargo command in the review worktree, its own target folder; log and exit code.
# usage: cargo.sh <log name> <cargo args...>; refuses while the root's quiet flag exists (exit 75).
set -u
WT=/c/strehl-scratch/impl/wt/review-short
LOG=/c/strehl-scratch/impl/review-short/logs
mkdir -p "$LOG"
if [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; then echo "quiet.flag present; not starting"; exit 75; fi
export CARGO_BUILD_JOBS=8 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
export CARGO_PROFILE_RELEASE_DEBUG=line-tables-only
export PATH="$PATH:/c/Users/chris/AppData/Local/bin/NASM"
cd "$WT" || exit 2
name=$1
shift
cargo "$@" > "$LOG/$name.log" 2>&1
rc=$?
echo "exit $rc" >> "$LOG/$name.log"
echo "exit $rc"
grep "Compiling strehl-cli\|Checking strehl-cli\|Finished\|test result\|^error\|FAILED\|panicked" "$LOG/$name.log" | head -30
exit $rc
