#!/bin/bash
# Review of lane session-hold: the host crate's hold tests on native Linux (WSL2 Debian, x86_64),
# the Pi's feature set, isolated (the linux lane's native-test.sh with its own folders).
# Nothing is installed: it uses the Rust toolchain already in WSL.
# usage (as root in WSL): linux-test.sh <source root> <log file> [extra cargo test args...]
set -u
export PATH="/root/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
src="$1"; log="$2"; shift 2
scratch=/tmp/review-hold2-linux
mkdir -p "$scratch/home" "$scratch/tmp" "$scratch/xdg/config" "$scratch/xdg/data" "$scratch/xdg/cache" \
  "$scratch/xdg/state" "$scratch/xdg/runtime"
chmod 700 "$scratch/xdg/runtime"
export HOME="$scratch/home" TMPDIR="$scratch/tmp"
export XDG_CONFIG_HOME="$scratch/xdg/config" XDG_DATA_HOME="$scratch/xdg/data" XDG_CACHE_HOME="$scratch/xdg/cache"
export XDG_STATE_HOME="$scratch/xdg/state" XDG_RUNTIME_DIR="$scratch/xdg/runtime"
export LOCALAPPDATA="$scratch/localappdata"
unset STREHL_HOLD_WATCHDOG_EVERY_MS STREHL_C5_RPC_LOG
export RUSTUP_HOME=/root/.rustup CARGO_HOME=/root/.cargo
cd "$src"
export CARGO_TARGET_DIR="$scratch/target"
export CARGO_BUILD_JOBS=8 CARGO_INCREMENTAL=0
export CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
# The journal hashes the running test binary; an unoptimised sha2 makes the warm-up tests late on
# Linux (linux lane, section 4, cause 2). Optimise that one package, as its control did.
cargo test --locked -p strehl-capture --no-default-features \
  --config 'profile.dev.package.sha2.opt-level=3' "$@" > "$log" 2>&1
status=$?
echo "exit $status" >> "$log"
exit $status
