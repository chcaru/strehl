#!/bin/sh
# Lane restore-short, round 2 (the review's wording round): STREHL_RESTORE_SAY_WHY on by default. The four masters
# with the switch unset (on) and `off`; the skipped cases' event lines with both, to set against candidate 10's.
E=C:/strehl-scratch/impl/wt/restore-short/experiments/frontier-impl-2026-12-10
R="python -I $E/restore-short/scripts/render.py"
B=C:/strehl-scratch/impl/restore-short/bin
A=C:/strehl-scratch/impl/restore-short/arms
S=C:/strehl-scratch/impl/restore-short/owner-store
OWN="STORE_IN=$S/optical-cutoffs.json CHOICES_IN=$S/optical-restore-choices.json"
SEED=STORE_IN=$E/restore-gear/results/round5/store-product-screened.json
PROD=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
E1=D:/StrehlCaptures/stack-1796817766087-6379
B7=C:/strehl-scratch/impl/rig/caps/stack-1796952883206-8919
P=C:/strehl-scratch/impl/rig/caps/night5/stack-1797247677323-52011
W=D:/StrehlCaptures/stack-1795460665629-8651
EXE=$B/strehl-rs2.exe
for sw in unset off; do
  if [ $sw = off ]; then X=STREHL_RESTORE_SAY_WHY=off; else X=; fi
  $R r2-$sw-prod $EXE $PROD $X
  $R r2-$sw-prod-w $EXE $PROD $X STREHL_PIXEL_SHIFT_OFFSETS=witness
  $R r2-$sw-e1 $EXE $E1 $X
  $R r2-$sw-b7 $EXE $B7 $SEED $X
  $R r2-$sw-P $EXE $P $OWN $X
done
$R r2-off-b7-cpu $EXE $B7 $SEED STREHL_RESTORE_SAY_WHY=off STREHL_GPU_FOLD=off
python -I $E/step-thin/scripts/make_arm.py $W $A/wK2w 116 137 2 0 none
$R r2-unset-wK2w $EXE $A/wK2w $OWN
$R r2-off-wK2w $EXE $A/wK2w $OWN STREHL_RESTORE_SAY_WHY=off
powershell -NoProfile -Command "Remove-Item -LiteralPath '$A/wK2w' -Recurse -Force"
