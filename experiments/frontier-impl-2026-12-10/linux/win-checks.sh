#!/bin/bash
# Windows checks of strehl-capture, both feature sets; exit codes captured before any filter.
# usage: win-checks.sh <tag>
cd /c/strehl-scratch/impl/wt/linux || exit 1
export CARGO_BUILD_JOBS=8 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
out=/c/strehl-scratch/impl/linux/win-$1
mkdir -p "$out"
run() { name=$1; shift; "$@" > "$out/$name.log" 2>&1; echo "$name exit $?" | tee -a "$out/summary.txt"; }
: > "$out/summary.txt"
run test-default cargo test --locked -p strehl-capture
run test-nd cargo test --locked -p strehl-capture --no-default-features
run clippy-default cargo clippy --locked -p strehl-capture --all-targets --no-deps -- -D warnings
run clippy-nd cargo clippy --locked -p strehl-capture --no-default-features --all-targets --no-deps -- -D warnings
run fmt cargo fmt -p strehl-capture -- --check
