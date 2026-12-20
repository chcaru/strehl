#!/usr/bin/env bash
# qf-review-pinned-auto: release build of the CLI and the desktop (features unified as the package builds
# them), into the review worktree's target folder. Waits while quiet.flag exists.
#   build.sh <log>
set -u
log="$1"
while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 30; done
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export NASM='C:\Users\chris\AppData\Local\bin\NASM\nasm.exe'
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\wt\qf-review-pinned-auto\target'
export CARGO_BUILD_JOBS=4 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
for v in $(env | sed -n 's/^\(STREHL_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
cd /c/strehl-scratch/impl/wt/qf-review-pinned-auto || exit 2
{ date; git rev-parse HEAD; git status --short -- crates Cargo.lock Cargo.toml; } > "$log"
cargo build --locked --release -p strehl-cli --bin strehl -p strehl-ui --bin strehl-ui >> "$log" 2>&1
ec=$?; echo "release build exit $ec" >> "$log"; date >> "$log"
exit "$ec"
