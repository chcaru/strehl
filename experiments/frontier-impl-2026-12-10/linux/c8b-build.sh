#!/bin/bash
# Check only: cross-build branch impl/c8b's committed head for the Pi, from a git archive in WSL's /tmp.
# usage: c8b-build.sh <archive tar> <commit> <log>
set -u
export PATH="/root/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
repo="$1"; ref="$2"; log="$3"
dest=/tmp/strehl-lane-linux/c8b-src
rm -rf "$dest"; mkdir -p "$dest"

# the paths the workspace needs to resolve (experiments/software-round-2026-12-07/pi-deploy.md)
tar -x -C "$dest" -f "$repo"
echo "$ref" > "$log"
cd "$dest"
export CARGO_TARGET_DIR=/tmp/strehl-lane-linux/target-c8b
export CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_LINKER=aarch64-linux-gnu-gcc
export CARGO_BUILD_JOBS=8 CARGO_INCREMENTAL=0
cargo build --locked -p strehl-capture --no-default-features --release \
  --bin strehl-capture-headless --bin strehl-sony-ptp --target aarch64-unknown-linux-gnu >> "$log" 2>&1
echo "build exit $?" >> "$log"
export CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
for t in aarch64-unknown-linux-gnu x86_64-unknown-linux-gnu; do
  cargo clippy --locked -p strehl-capture --no-default-features --all-targets --no-deps --target $t -- -D warnings >> "$log" 2>&1
  echo "clippy $t exit $?" >> "$log"
done
