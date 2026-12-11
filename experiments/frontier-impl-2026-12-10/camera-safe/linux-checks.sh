#!/bin/bash
# Camera-safe's Linux checks, in WSL Debian as root (the linux lane's route; nothing touches the Pi):
#   1. the deploy's cross-build of the host (aarch64), target folder target/wsl-cross in the worktree;
#   2. clippy -D warnings for the host crate on aarch64 and x86_64 Linux, the Pi's features;
#   3. systemd-analyze verify of the two watchdog units: units-verify.sh (a first try with --root hid the
#      system's own targets, so every unit failed on sysinit.target; not used).
# usage: linux-checks.sh <worktree as /mnt/c/...> <log folder as /mnt/c/...>
set -u
export PATH="/root/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
src="$1"; logs="$2"
cd "$src" || exit 99
export CARGO_BUILD_JOBS=8 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only
export CARGO_PROFILE_TEST_DEBUG=line-tables-only
export CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_LINKER=aarch64-linux-gnu-gcc

CARGO_TARGET_DIR="$src/target/wsl-cross" cargo build --locked -p strehl-capture --no-default-features --release \
  --bin strehl-capture-headless --bin strehl-sony-ptp --target aarch64-unknown-linux-gnu > "$logs/cross-build.log" 2>&1
echo "exit $?" >> "$logs/cross-build.log"
sha256sum "$src/target/wsl-cross/aarch64-unknown-linux-gnu/release/strehl-capture-headless" \
  "$src/target/wsl-cross/aarch64-unknown-linux-gnu/release/strehl-sony-ptp" >> "$logs/cross-build.log"

for triple in aarch64-unknown-linux-gnu x86_64-unknown-linux-gnu; do
  CARGO_TARGET_DIR="$src/target/wsl-clippy" cargo clippy --locked -p strehl-capture --no-default-features \
    --all-targets --no-deps --target "$triple" -- -D warnings > "$logs/clippy-$triple.log" 2>&1
  echo "exit $?" >> "$logs/clippy-$triple.log"
done

bash "$src/experiments/frontier-impl-2026-12-10/camera-safe/units-verify.sh" "$src" "$logs/units.log"
