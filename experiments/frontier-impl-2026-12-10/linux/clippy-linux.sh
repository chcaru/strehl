#!/bin/bash
# clippy for the host crate on the Linux targets, the Pi's features.
# usage: clippy-linux.sh <source root> <log file> <target triple>
set -u
export PATH="/root/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
src="$1"; log="$2"; triple="$3"
cd "$src"
export CARGO_TARGET_DIR="$src/target/wsl-clippy"
export CARGO_BUILD_JOBS=8
export CARGO_INCREMENTAL=0
export CARGO_PROFILE_DEV_DEBUG=line-tables-only
export CARGO_PROFILE_TEST_DEBUG=line-tables-only
cargo clippy --locked -p strehl-capture --no-default-features --all-targets --no-deps --target "$triple" -- -D warnings > "$log" 2>&1
status=$?
echo "exit $status" >> "$log"
exit $status
