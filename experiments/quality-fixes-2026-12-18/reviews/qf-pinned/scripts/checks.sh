#!/usr/bin/env bash
# qf-review-pinned: tests, clippy and fmt of the crates f4f7e3830 touches (gpu, cli, ui), on the worktree as it
# stands (the lane's code, no prototype). Lean environment (every STREHL_* unset). Waits while quiet.flag exists.
#   checks.sh <out dir>
set -u
out="$1"; mkdir -p "$out"
while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 30; done
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export NASM='C:\Users\chris\AppData\Local\bin\NASM\nasm.exe'
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\wt\qf-review-pinned\target'
export CARGO_BUILD_JOBS=4 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
for v in $(env | sed -n 's/^\(STREHL_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
cd /c/strehl-scratch/impl/wt/qf-review-pinned || exit 2
{ git rev-parse HEAD; git status --short; } > "$out/head.txt"
run() { name="$1"; shift; "$@" > "$out/$name.log" 2>&1; echo "$name exit $?" >> "$out/exits.txt"; }
run test-gpu cargo test --locked -p strehl-gpu
run test-cli cargo test --locked --no-fail-fast -p strehl-cli --lib
run test-ui cargo test --locked -p strehl-ui
run clippy-gpu cargo clippy --locked -p strehl-gpu --all-targets --no-deps -- -D warnings
run clippy-cli cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings
run clippy-ui cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings
run fmt-gpu cargo fmt -p strehl-gpu -- --check
run fmt-cli cargo fmt -p strehl-cli -- --check
run fmt-ui cargo fmt -p strehl-ui -- --check
echo done >> "$out/exits.txt"
