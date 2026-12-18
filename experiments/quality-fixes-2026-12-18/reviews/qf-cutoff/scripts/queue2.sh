#!/bin/sh
# Review qf-cutoff, renders: the CPU fold identity on a single-shot through-focus stack (day 12, round 1, f/8),
# where the four-shot CPU fold does not fit in memory. The restoration is forced on (single-shot stacks do not run
# it by default), and the store is seeded with the lane's read-only copy of the owner's store, so the cutoff
# choice (today's stand-in reader) runs and the stack is restored on a stored fit. Same inputs for both binaries.
cd "$(dirname "$0")" || exit 2
B=C:/strehl-scratch/impl/qf-review-cutoff/bin
SS=C:/strehl-scratch/impl/rig/caps/day12/aperture/r1-f800-stack-1797628965076-115392
STORE=C:/strehl-scratch/impl/qf-cutoff/store/owner-store-20261212.json
if python -I render.py ss-base-cpu $B/strehl-base.exe $SS FOLD=cpu STORE_IN=$STORE STREHL_OPTICAL_RESTORE=on; then
  python -I render.py ss-lane-cpu $B/strehl-lane.exe $SS FOLD=cpu STORE_IN=$STORE STREHL_OPTICAL_RESTORE=on
  echo "ss-lane-cpu exit $?"
else
  echo "ss-base-cpu failed or stopped: lane arm not run"
fi
