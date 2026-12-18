#!/usr/bin/env bash
# Candidate 19, step 1: the test builds for the live cells (not the package). The desktop as the package builds it
# (`--release`, the strehl-ui bin) and the debug host programs (the demo host, the receiver, the hold fixture and the
# desktop-agent example; strehl-capture is unchanged since candidate 18), into c19/target, copied to c19/build and
# c19/bins (laid out as the lanes'). Waits while quiet.flag exists.
#   build19.sh <log>
set -u
log="$1"
while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 30; done
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export NASM='C:\Users\chris\AppData\Local\bin\NASM\nasm.exe'
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\integration\c19\target'
export CARGO_BUILD_JOBS="${JOBS:-4}" CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
for v in $(env | sed -n 's/^\(STREHL_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
T=/c/strehl-scratch/impl/integration/c19/target
B=/c/strehl-scratch/impl/integration/c19
cd /c/strehl-scratch/impl/wt/integration || exit 2
{ git rev-parse HEAD; git status --short -- crates Cargo.lock Cargo.toml; echo "jobs $CARGO_BUILD_JOBS"; } > "$log"
cargo build --locked -p strehl-capture --examples --bin strehl-capture-headless --bin strehl-capture-receiver >> "$log" 2>&1
ec=$?; echo "debug build exit $ec" >> "$log"; [ "$ec" = 0 ] || exit "$ec"
cargo build --locked --release -p strehl-ui --bin strehl-ui >> "$log" 2>&1
ec=$?; echo "release build exit $ec" >> "$log"; [ "$ec" = 0 ] || exit "$ec"
mkdir -p "$B/bins/examples" "$B/build"
cp $T/debug/strehl-capture-headless.exe $T/debug/strehl-capture-receiver.exe "$B/bins/"
cp $T/debug/examples/hold-fixture.exe $T/debug/examples/hold-desktop-agent.exe "$B/bins/examples/"
cp $T/release/strehl-ui.exe "$B/build/Strehl.exe"
(cd "$B" && sha256sum bins/*.exe bins/examples/*.exe build/Strehl.exe) >> "$log"
echo "copied" >> "$log"
