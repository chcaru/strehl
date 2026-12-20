#!/usr/bin/env bash
# qf-pinned-auto: build exactly the test binaries tests.sh runs, without the lock; then run them under it.
set -u
S=/c/strehl-scratch/impl/qf-pinned-auto
while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 30; done
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export NASM='C:\Users\chris\AppData\Local\bin\NASM\nasm.exe'
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\wt\qf-pinned-auto\target'
export CARGO_BUILD_JOBS=4 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
for v in $(env | sed -n 's/^\(STREHL_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
cd /c/strehl-scratch/impl/wt/qf-pinned-auto || exit 2
L="$S/checks2/prebuild2.log"
: > "$L"
cargo test --locked --no-run -p strehl-gpu >> "$L" 2>&1; echo "gpu no-run exit $?" >> "$L"
cargo test --locked --no-run -p strehl-cli --lib --bins --tests >> "$L" 2>&1; echo "cli no-run exit $?" >> "$L"
cargo test --locked --no-run -p strehl-ui >> "$L" 2>&1; echo "ui no-run exit $?" >> "$L"
cargo test --locked --no-run -p strehl-edit >> "$L" 2>&1; echo "edit no-run exit $?" >> "$L"
cd "$S/scripts" && python -I checks-locked.py C:/strehl-scratch/impl/qf-pinned-auto/checks2/tests
