#!/usr/bin/env bash
# Candidate 16: the debug host programs the hold scenarios need beside the packaged Strehl.exe
# (the demo host, the standalone receiver, the hold fixture and the desktop-agent example), built
# from a tree and copied to a bins folder laid out as the lane's bins-r4.
#   bins.sh <tree> <bins folder> <log>
set -u
tree="$1"; bins="$2"; log="$3"
test -e /c/strehl-scratch/impl/locks/quiet.flag && { echo "quiet.flag present: not started" > "$log"; exit 3; }
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export CARGO_BUILD_JOBS=8 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
cd "$tree" || exit 2
git rev-parse HEAD > "$log"
cargo build --locked -p strehl-capture --examples --bin strehl-capture-headless --bin strehl-capture-receiver >> "$log" 2>&1
ec=$?
echo "build exit $ec" >> "$log"
[ "$ec" = 0 ] || exit "$ec"
mkdir -p "$bins/examples"
cp target/debug/strehl-capture-headless.exe target/debug/strehl-capture-receiver.exe "$bins/"
cp target/debug/examples/hold-fixture.exe target/debug/examples/hold-desktop-agent.exe "$bins/examples/"
(cd "$bins" && sha256sum strehl-capture-headless.exe strehl-capture-receiver.exe examples/*.exe) >> "$log"
echo "copied" >> "$log"
