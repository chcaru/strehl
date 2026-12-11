#!/bin/bash
# Build (not run) the host crate's tests for the Pi: aarch64, the Pi's features.
# usage: cross-test-build.sh <source root> <log file> [extra cargo args]
set -u
export PATH="/root/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
src="$1"; log="$2"; shift 2
cd "$src"
export CARGO_TARGET_DIR="${LANE_TARGET:-/tmp/strehl-lane-linux/target-aarch64}"
export CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_LINKER=aarch64-linux-gnu-gcc
export CARGO_BUILD_JOBS=8
export CARGO_INCREMENTAL=0
export CARGO_PROFILE_DEV_DEBUG=line-tables-only
export CARGO_PROFILE_TEST_DEBUG=line-tables-only
cargo test --locked -p strehl-capture --no-default-features --lib --no-run --target aarch64-unknown-linux-gnu "$@" > "$log" 2>&1 && cargo build --locked -p strehl-capture --no-default-features --example hold-fixture --target aarch64-unknown-linux-gnu "$@" >> "$log" 2>&1
status=$?
echo "exit $status" >> "$log"
exit $status
