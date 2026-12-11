#!/bin/bash
# Camera-safe's Linux checks, in WSL Debian as root (the linux lane's route; nothing touches the Pi):
#   1. the deploy's cross-build of the host (aarch64), target folder target/wsl-cross in the worktree;
#   2. clippy -D warnings for the host crate on aarch64 and x86_64 Linux, the Pi's features;
#   3. systemd-analyze verify on copies of the two watchdog units in a temporary root under /tmp, the
#      cross-built host standing at the unit's ExecStart path; a broken copy as the control. Removed after.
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

root=$(mktemp -d /tmp/camera-safe-units.XXXXXX)
mkdir -p "$root/etc/systemd/system" "$root/opt/strehl-capture"
cp "$src/tools/sony-control/systemd/strehl-hold-watchdog.service" "$src/tools/sony-control/systemd/strehl-hold-watchdog.timer" \
  "$root/etc/systemd/system/"
cp "$src/target/wsl-cross/aarch64-unknown-linux-gnu/release/strehl-capture-headless" "$root/opt/strehl-capture/"
chmod 755 "$root/opt/strehl-capture/strehl-capture-headless"
{
  for unit in strehl-hold-watchdog.service strehl-hold-watchdog.timer; do
    systemd-analyze verify --man=no --root="$root" "$root/etc/systemd/system/$unit"
    echo "verify $unit: exit $?"
  done
  systemd-analyze verify --man=no --root="$root" "$root/etc/systemd/system/strehl-hold-watchdog.service" \
    "$root/etc/systemd/system/strehl-hold-watchdog.timer"
  echo "verify the pair: exit $?"
  sed -e 's#/opt/strehl-capture/strehl-capture-headless#/opt/strehl-capture/no-such-program#' \
    "$root/etc/systemd/system/strehl-hold-watchdog.service" > "$root/etc/systemd/system/control-broken.service"
  echo 'ProtectSystm=strict' >> "$root/etc/systemd/system/control-broken.service"
  systemd-analyze verify --man=no --root="$root" "$root/etc/systemd/system/control-broken.service"
  echo "verify control-broken.service: exit $?"
} > "$logs/units.log" 2>&1
rm -rf "$root"
echo "temporary root removed: $([ -e "$root" ] && echo no || echo yes)" >> "$logs/units.log"
