#!/bin/sh
# Lane restore-short, the planner lane's question: is the loss of tiles at coarser steps only missing travel past the
# surfaces? Night 5's A1 thinned over its whole span, and the owner's weevil thinned over its whole stack, each on
# candidate 10 with a fresh copy of the owner's store; the depth maps and the arm's manifest are kept, the frames
# deleted before the next arm is copied.
E=C:/strehl-scratch/impl/wt/restore-short/experiments/frontier-impl-2026-12-10
R="python -I $E/restore-short/scripts/render.py"
M=$E/rig-night/results/night5/groups-manifest.tsv
B=C:/strehl-scratch/impl/restore-short/bin
A=C:/strehl-scratch/impl/restore-short/arms
O=C:/strehl-scratch/impl/restore-short/out
S=C:/strehl-scratch/impl/restore-short/owner-store
OWN="STORE_IN=$S/optical-cutoffs.json CHOICES_IN=$S/optical-restore-choices.json"
W=D:/StrehlCaptures/stack-1795460665629-8651
for spec in "t-a1-all 1" "t-a1-k2 2" "t-a1-k3 3" "t-a1-k4 4"; do
  set -- $spec
  python -I $E/restore-short/scripts/arm.py $M A1 $A/$1 1 32 $2 || exit 1
  $R $1 $B/strehl-c10.exe $A/$1 $OWN STREHL_RESTORE_PLAN_LOG=1
  cp $A/$1/manifest.json $O/$1/manifest.json
  powershell -NoProfile -Command "Remove-Item -LiteralPath '$A/$1' -Recurse -Force"
done
for k in 2 3 4; do
  python -I $E/step-thin/scripts/make_arm.py $W $A/t-w-k$k 1 199 $k 0 none || exit 1
  $R t-w-k$k $B/strehl-c10.exe $A/t-w-k$k $OWN STREHL_RESTORE_PLAN_LOG=1
  cp $A/t-w-k$k/manifest.json $O/t-w-k$k/manifest.json
  powershell -NoProfile -Command "Remove-Item -LiteralPath '$A/t-w-k$k' -Recurse -Force"
done
