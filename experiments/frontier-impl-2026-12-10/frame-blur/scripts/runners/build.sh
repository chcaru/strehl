#!/bin/sh
# lane frame-blur: release build of the CLI and the archive tool in the lane's worktree
cd /c/strehl-scratch/impl/wt/frame-blur || exit 2
if [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; then echo "quiet.flag present; not building"; exit 75; fi
export PATH="$PATH:/c/Users/chris/AppData/Local/bin/NASM"
export CARGO_BUILD_JOBS=8 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
git log -1 --format=%H > /c/strehl-scratch/impl/frame-blur/build-head.txt
git status --short >> /c/strehl-scratch/impl/frame-blur/build-head.txt
cargo build --release --locked -p strehl-cli -p strehl-raw-codec --bin strehl --bin strehl-raw-archive > /c/strehl-scratch/impl/frame-blur/build.log 2>&1
rc=$?
echo "exit $rc" >> /c/strehl-scratch/impl/frame-blur/build.log
echo "exit $rc"
