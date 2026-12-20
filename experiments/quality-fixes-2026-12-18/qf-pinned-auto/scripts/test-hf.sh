#!/usr/bin/env bash
# qf-pinned-auto: the highlight-fusion unit tests of strehl-cli's library.  test-hf.sh <log>
set -u
log="$1"
while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 30; done
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export NASM='C:\Users\chris\AppData\Local\bin\NASM\nasm.exe'
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\wt\qf-pinned-auto\target'
export CARGO_BUILD_JOBS=4 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
for v in $(env | sed -n 's/^\(STREHL_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
cd /c/strehl-scratch/impl/wt/qf-pinned-auto || exit 2
{ date; git rev-parse HEAD; git status --short -- crates; } > "$log"
cargo test --locked -p strehl-cli --lib highlight_fusion >> "$log" 2>&1
ec=$?; echo "test exit $ec" >> "$log"; date >> "$log"
exit "$ec"
