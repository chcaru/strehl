#!/bin/sh
# test-review.sh <log> <test-filter> [extra env assignments are taken from the caller]
cd /c/strehl-scratch/impl/wt/review-finish || exit 9
if [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; then echo "quiet.flag present"; exit 8; fi
export NASM="C:/Users/chris/AppData/Local/bin/NASM/nasm.exe"
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\wt\finish-export\target'
export CARGO_BUILD_JOBS=8 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
cargo test --release --locked -p strehl-edit --lib "$2" -- --ignored --nocapture --test-threads=1 > "$1" 2>&1
rc=$?
echo "rc=$rc" >> "$1"
exit $rc
