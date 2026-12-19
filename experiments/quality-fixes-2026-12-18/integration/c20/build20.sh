#!/usr/bin/env bash
# Candidate 20, step 1: test builds (not the package). The CLI and desktop as the package builds them
# (`--release`, `-p strehl-cli --bin strehl -p strehl-ui --bin strehl-ui`, so the CLI carries the desktop's
# features) and the debug host programs (demo host, receiver, examples) for the cross cells, into c20/target,
# copied to c20/build and c20/bins. Waits while quiet.flag exists.
#   build20.sh <log>
set -u
log="$1"
while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 30; done
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export NASM='C:\Users\chris\AppData\Local\bin\NASM\nasm.exe'
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\integration\c20\target'
export CARGO_BUILD_JOBS=8 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
for v in $(env | sed -n 's/^\(STREHL_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
T=/c/strehl-scratch/impl/integration/c20/target
B=/c/strehl-scratch/impl/integration/c20
cd /c/strehl-scratch/impl/wt/integration || exit 2
{ git rev-parse HEAD; git status --short -- crates Cargo.lock Cargo.toml; echo "jobs $CARGO_BUILD_JOBS"; } > "$log"
cargo build --locked --release -p strehl-cli --bin strehl -p strehl-ui --bin strehl-ui >> "$log" 2>&1
ec=$?; echo "release build exit $ec" >> "$log"; [ "$ec" = 0 ] || exit "$ec"
mkdir -p "$B/build"
cp $T/release/strehl-ui.exe "$B/build/Strehl.exe"
cp $T/release/strehl.exe "$B/build/strehl-cli.exe"
cargo build --locked -p strehl-capture --examples --bin strehl-capture-headless --bin strehl-capture-receiver >> "$log" 2>&1
ec=$?; echo "debug build exit $ec" >> "$log"; [ "$ec" = 0 ] || exit "$ec"
mkdir -p "$B/bins/examples"
cp $T/debug/strehl-capture-headless.exe $T/debug/strehl-capture-receiver.exe "$B/bins/"
cp $T/debug/examples/hold-fixture.exe $T/debug/examples/hold-desktop-agent.exe "$B/bins/examples/"
(cd "$B" && sha256sum bins/*.exe bins/examples/*.exe build/*.exe) >> "$log"
echo "copied" >> "$log"
