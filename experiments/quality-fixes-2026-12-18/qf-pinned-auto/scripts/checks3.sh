#!/usr/bin/env bash
# qf-pinned-auto, the threshold ruling of 2026-12-20: checks on the final tree (threshold 1 + the default), run
# under the root's quiet flag on the root's word (no flag wait here). strehl-gpu is not touched by this change and
# does not depend on strehl-cli; its tests ran on the lane's gpu change before (checks2).  checks3.sh <out dir>
set -u
out="$1"; mkdir -p "$out"; : > "$out/exits.txt"
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export NASM='C:\Users\chris\AppData\Local\bin\NASM\nasm.exe'
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\wt\qf-pinned-auto\target'
export CARGO_BUILD_JOBS=4 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
for v in $(env | sed -n 's/^\(STREHL_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
cd /c/strehl-scratch/impl/wt/qf-pinned-auto || exit 2
git rev-parse HEAD > "$out/head.txt"; git status --short >> "$out/head.txt"
run() { name="$1"; shift; "$@" > "$out/$name.log" 2>&1; echo "$name exit $?" >> "$out/exits.txt"; }
run test-cli cargo test --locked --no-fail-fast -p strehl-cli --lib --bins --tests
run test-ui cargo test --locked -p strehl-ui
run test-edit cargo test --locked -p strehl-edit
run clippy-cli cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings
run clippy-ui cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings
run fmt-cli cargo fmt -p strehl-cli -- --check
run fmt-ui cargo fmt -p strehl-ui -- --check
run check-defaults python -I scripts/check-defaults.py
echo done >> "$out/exits.txt"
