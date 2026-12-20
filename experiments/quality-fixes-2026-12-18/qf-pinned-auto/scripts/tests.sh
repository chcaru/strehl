#!/usr/bin/env bash
# qf-pinned-auto: the touched crates' tests on the head (strehl-gpu uses the device: run under the lock through
# checks-locked.py).  tests.sh <out dir>
set -u
out="$1"; mkdir -p "$out"
while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 30; done
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export NASM='C:\Users\chris\AppData\Local\bin\NASM\nasm.exe'
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\wt\qf-pinned-auto\target'
export CARGO_BUILD_JOBS=4 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
for v in $(env | sed -n 's/^\(STREHL_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
cd /c/strehl-scratch/impl/wt/qf-pinned-auto || exit 2
git rev-parse HEAD > "$out/head.txt"; git status --short >> "$out/head.txt"
run() { name="$1"; shift; "$@" > "$out/$name.log" 2>&1; echo "$name exit $?" >> "$out/exits.txt"; }
run test-gpu cargo test --locked -p strehl-gpu
run test-cli cargo test --locked --no-fail-fast -p strehl-cli --lib --bins --tests
run test-ui cargo test --locked -p strehl-ui
run test-edit cargo test --locked -p strehl-edit
echo done >> "$out/exits.txt"
