#!/usr/bin/env bash
# Candidate 15, rule 56 for the queue, its history and the extras file (candidate 13's chain with 14 and 13
# added): candidate 15's demonstration test writes a library with one history entry and two queued Starts
# (the edited one with crop, heal, look and a dot in activities.ground-spots); candidates 14, 13, 10 and 7 in
# turn list the queue, move a Start and save (queue-old.py); candidate 15's demo_check reads it back.
set -u
S=/c/strehl-scratch/impl/integration/c15
D=$S/queue-demo
cd /c/strehl-scratch/impl/wt/integration || exit 2
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export CARGO_BUILD_JOBS=8 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
mkdir -p "$D"
SPOT_TOOL_DEMO_DIR=$(cygpath -w "$D") cargo test --locked -p strehl-ui --bin strehl-ui demo_write_a_library_with_a_queued_start -- --ignored --nocapture
echo "demo_write exit $?"
for b in c14 c13 c10 c7; do
  python -I $S/queue-old.py C:/strehl-scratch/impl/integration/$b/package/Strehl.exe "$(cygpath -w "$D")" "$(cygpath -w "$S/queue-$b")"
  echo "queue-old $b exit $?"
done
SPOT_TOOL_DEMO_DIR=$(cygpath -w "$D") cargo test --locked -p strehl-ui --bin strehl-ui demo_check_the_queued_start -- --ignored --nocapture
echo "demo_check exit $?"
