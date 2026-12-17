#!/usr/bin/env bash
# Candidate 18 (a copy of c17/bins17.sh; candidate 17 copied c16/bins.sh): the debug host programs the hold-close scenarios need beside the packaged
# Strehl.exe (the demo host, the standalone receiver, the hold fixture and the desktop-agent example), built from the
# worktree into this candidate's one target folder and copied to a bins folder laid out as the lane's.
#   bins17.sh <bins folder> <log>
set -u
bins="$1"; log="$2"
test -e /c/strehl-scratch/impl/locks/quiet.flag && { echo "quiet.flag present: not started" > "$log"; exit 3; }
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\integration\c18\target'
export CARGO_BUILD_JOBS=4 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
T=/c/strehl-scratch/impl/integration/c18/target
cd /c/strehl-scratch/impl/wt/integration || exit 2
git rev-parse HEAD > "$log"
cargo build --locked -p strehl-capture --examples --bin strehl-capture-headless --bin strehl-capture-receiver >> "$log" 2>&1
ec=$?
echo "build exit $ec" >> "$log"
[ "$ec" = 0 ] || exit "$ec"
mkdir -p "$bins/examples"
cp $T/debug/strehl-capture-headless.exe $T/debug/strehl-capture-receiver.exe "$bins/"
cp $T/debug/examples/hold-fixture.exe $T/debug/examples/hold-desktop-agent.exe "$bins/examples/"
(cd "$bins" && sha256sum strehl-capture-headless.exe strehl-capture-receiver.exe examples/*.exe) >> "$log"
echo "copied" >> "$log"
