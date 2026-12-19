#!/bin/bash
# Candidate 20: the deploy's cross-build of the Pi's two programs (a copy of ../cross-build.sh with the target
# folder in this candidate's one target folder), only to compare their hashes with candidate 16's Pi payload.
# usage (in WSL): cross17.sh <source root> <target dir> <log file>
set -u
export PATH="/root/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
cd "$1"
export CARGO_TARGET_DIR="$2"
export CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_LINKER=aarch64-linux-gnu-gcc
export CARGO_BUILD_JOBS=8
export CARGO_INCREMENTAL=0
cargo build --locked -p strehl-capture --no-default-features --release \
  --bin strehl-capture-headless --bin strehl-sony-ptp --target aarch64-unknown-linux-gnu > "$3" 2>&1
status=$?
echo "exit $status" >> "$3"
sha256sum "$2/aarch64-unknown-linux-gnu/release/strehl-capture-headless" \
  "$2/aarch64-unknown-linux-gnu/release/strehl-sony-ptp" >> "$3"
exit $status
