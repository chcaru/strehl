#!/bin/bash
# The host crate's tests on native Linux (WSL2, x86_64), the Pi's features, isolated.
# usage: native-test.sh <source root> <log file> [extra cargo args...]
set -u
export PATH="/root/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
src="$1"; log="$2"; shift 2
# Everything a test may write lives under this Linux-native folder (ext4, so flock
# behaves as on the Pi's /var/lib; /mnt/c is drvfs).
scratch=/tmp/strehl-lane-linux
mkdir -p "$scratch/home" "$scratch/tmp" "$scratch/xdg/config" "$scratch/xdg/data" "$scratch/xdg/cache" "$scratch/xdg/state" "$scratch/xdg/runtime"
chmod 700 "$scratch/xdg/runtime"
export HOME="$scratch/home"
export TMPDIR="$scratch/tmp"
export XDG_CONFIG_HOME="$scratch/xdg/config"
export XDG_DATA_HOME="$scratch/xdg/data"
export XDG_CACHE_HOME="$scratch/xdg/cache"
export XDG_STATE_HOME="$scratch/xdg/state"
export XDG_RUNTIME_DIR="$scratch/xdg/runtime"
export LOCALAPPDATA="$scratch/localappdata"
unset STREHL_HOLD_WATCHDOG_EVERY_MS STREHL_C5_RPC_LOG
export RUSTUP_HOME=/root/.rustup CARGO_HOME=/root/.cargo
cd "$src"
export CARGO_TARGET_DIR="${LANE_TARGET:-$src/target/wsl-native}"
export CARGO_BUILD_JOBS=8
export CARGO_INCREMENTAL=0
export CARGO_PROFILE_DEV_DEBUG=line-tables-only
export CARGO_PROFILE_TEST_DEBUG=line-tables-only
cargo test --locked -p strehl-capture "$@" > "$log" 2>&1
status=$?
echo "exit $status" >> "$log"
exit $status
