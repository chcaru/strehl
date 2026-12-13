#!/bin/sh
# lane frame-blur: one cargo command in the worktree, log and exit code kept. usage: cargo.sh <log name> <args...>
set -u
cd /c/strehl-scratch/impl/wt/frame-blur || exit 2
if [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; then echo "quiet.flag present; not starting"; exit 75; fi
export PATH="$PATH:/c/Users/chris/AppData/Local/bin/NASM"
export CARGO_BUILD_JOBS=8 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
mkdir -p /c/strehl-scratch/impl/frame-blur/logs
name=$1
shift
cargo "$@" > /c/strehl-scratch/impl/frame-blur/logs/$name.log 2>&1
rc=$?
echo "exit $rc" >> /c/strehl-scratch/impl/frame-blur/logs/$name.log
echo "exit $rc"
grep -c "Compiling\|Checking" /c/strehl-scratch/impl/frame-blur/logs/$name.log
grep "Compiling strehl-cli\|Compiling strehl-ui\|Checking strehl\|test result\|^error\|^warning: unused\|FAILED\|panicked" /c/strehl-scratch/impl/frame-blur/logs/$name.log | head -30
exit $rc
