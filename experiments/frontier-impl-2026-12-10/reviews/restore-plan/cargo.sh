#!/bin/sh
# Review of lane restore-plan: one cargo command in the review worktree, the lane's target folder (disk is short).
# usage: cargo.sh <log name> <cargo args...>; refuses while the root's quiet flag exists (exit 75).
set -u
WT=/c/strehl-scratch/impl/wt/review-plan
LOG=/c/strehl-scratch/impl/review-plan/logs
mkdir -p "$LOG"
if [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; then echo "quiet.flag present; not starting"; exit 75; fi
export CARGO_BUILD_JOBS=8 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
export CARGO_TARGET_DIR=C:/strehl-scratch/impl/wt/restore-gear/target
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
