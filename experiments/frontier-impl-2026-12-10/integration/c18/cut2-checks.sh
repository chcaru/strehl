#!/usr/bin/env bash
# Candidate 18, second cut: the quick checks on the packages (scratch only; the review's stand-in host and driver,
# closeup-cal-review/drive.py and fakehost.py as the lane updated them in round 3; candidate 18 shots18.py).
#   cut2-checks.sh <out folder>
set -u
O="$1"; mkdir -p "$O"
X=C:/strehl-scratch/impl/wt/integration/experiments/frontier-impl-2026-12-10
D=$X/closeup-cal-review/drive.py
P17=C:/strehl-scratch/impl/integration/c17/package/Strehl.exe
C1=C:/strehl-scratch/impl/integration/c18/package/Strehl.exe
C2=C:/strehl-scratch/impl/integration/c18/package2/Strehl.exe
R8=C:/strehl-scratch/impl/integration/c18/registry8/receiver.runs.json
export DRIVE_WAIT=10
echo "== fixtures, switches off: c17 against the second cut"
python -I $X/integration/c18/shots18.py --base $P17 --lane $C2 --out $O/shots-off --sizes 1680x1800,1440x1800,1060x1800 \
  --lane-env STREHL_SWEEP_EXTEND=off --lane-env STREHL_PLAN_BYTES=off; echo "exit $?"
python -I $X/integration/c18/shots18.py --base $P17 --lane $C2 --out $O/shots-off-offer --offer \
  --fixtures plan+step-offer,plan+step-offer-used,plan+step-offer-marked --sizes 1680x1700 \
  --lane-env STREHL_SWEEP_EXTEND=off --lane-env STREHL_PLAN_BYTES=off; echo "exit $?"
echo "== stand-in strip, night 9's tile only"
python -I $D $P17 $O/si c17-tile strip on $O/c17-tile.json $O/c17-tile.png; echo "exit $?"
python -I $D $C2 $O/si cut2-tile-off strip off $O/cut2-tile-off.json $O/cut2-tile-off.png; echo "exit $?"
python -I $D $C1 $O/si cut1-tile strip on $O/cut1-tile.json $O/cut1-tile.png; echo "exit $?"
python -I $D $C2 $O/si cut2-tile strip on $O/cut2-tile.json $O/cut2-tile.png; echo "exit $?"
echo "== stand-in strip, registry8"
DRIVE_REGISTRY=$R8 python -I $D $C1 $O/si cut1-r8 strip on $O/cut1-r8.json $O/cut1-r8.png; echo "exit $?"
DRIVE_REGISTRY=$R8 python -I $D $C2 $O/si cut2-r8 strip on $O/cut2-r8.json $O/cut2-r8.png; echo "exit $?"
echo "== receiver refused (FAKE_RECEIVER_DOWN=1), night 9's tile registered"
FAKE_RECEIVER_DOWN=1 python -I $D $C2 $O/si cut2-down strip on $O/cut2-down.json $O/cut2-down.png; echo "exit $?"
FAKE_RECEIVER_DOWN=1 python -I $D $C1 $O/si cut1-down strip on $O/cut1-down.json $O/cut1-down.png; echo "exit $?"
echo ALLDONE
