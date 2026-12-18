#!/bin/bash
cd /c/strehl-scratch/impl/wt/qf-review-gate || exit 9
export CARGO_BUILD_JOBS=4 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only
export PATH="$LOCALAPPDATA/bin/NASM:$PATH"
L=/c/strehl-scratch/impl/qf-review-gate/logs/build-$1.txt
cargo build --locked --release -p strehl-cli > $L 2>&1; echo "build exit $?" >> $L
cargo test --locked --release -p strehl-cli --lib --no-run >> $L 2>&1; echo "test-build exit $?" >> $L
