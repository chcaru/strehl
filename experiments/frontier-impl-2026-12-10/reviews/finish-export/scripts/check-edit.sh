#!/bin/sh
cd /c/strehl-scratch/impl/wt/review-finish || exit 9
if [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; then echo "quiet.flag present"; exit 8; fi
export NASM="C:/Users/chris/AppData/Local/bin/NASM/nasm.exe"
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\wt\finish-export\target'
export CARGO_BUILD_JOBS=8 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
L=/c/strehl-scratch/impl/review-finish/check-edit.log
: > $L
touch crates/strehl-edit/src/export-pipeline.rs
cargo test --locked -p strehl-edit >> $L 2>&1; echo "TEST rc=$?" >> $L
cargo clippy --locked -p strehl-edit --all-targets --no-deps -- -D warnings >> $L 2>&1; echo "CLIPPY rc=$?" >> $L
cargo fmt -p strehl-edit -- --check >> $L 2>&1; echo "FMT rc=$?" >> $L
