#!/bin/bash
cd /c/strehl-scratch/impl/wt/qf-review-gate || exit 9
export CARGO_BUILD_JOBS=4 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only
export PATH="$LOCALAPPDATA/bin/NASM:$PATH"
cargo test --locked --release -p strehl-cli --lib --no-run > /c/strehl-scratch/impl/qf-review-gate/logs/build-tests-$1.txt 2>&1
echo "exit $?" >> /c/strehl-scratch/impl/qf-review-gate/logs/build-tests-$1.txt
