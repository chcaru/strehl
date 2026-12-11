#!/bin/bash
# The deploy's cross-build (experiments/capture-implementation-2026-11-20/build-pi.sh route), into the worktree.
# usage: cross-build.sh <source root> <log file>
set -u
export PATH="/root/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
cd "$1"
export CARGO_TARGET_DIR="$1/target/wsl-cross"
export CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_LINKER=aarch64-linux-gnu-gcc
export CARGO_BUILD_JOBS=8
export CARGO_INCREMENTAL=0
cargo build --locked -p strehl-capture --no-default-features --release \
  --bin strehl-capture-headless --bin strehl-sony-ptp --target aarch64-unknown-linux-gnu > "$2" 2>&1
status=$?
echo "exit $status" >> "$2"
exit $status
