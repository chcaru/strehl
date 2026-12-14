#!/bin/sh
# Lane restore-short, the peak-test job: STREHL_DEPTH_PEAK_FOCUS (off by default) on the lane's build strehl-pf.exe.
# Off: the four masters. On: the smoke stack (step 20, today's test) and the owner's weevil (step 7), with the
# engine's curve widths written (STREHL_DEPTH_PEAK_WIDTHS); night 5's A1 thinned (one arm copied at a time); the
# weevil thinned to steps 21 and 28. Masters kept where the short-against-long comparison needs them.
E=C:/strehl-scratch/impl/wt/restore-short/experiments/frontier-impl-2026-12-10
R="python -I $E/restore-short/scripts/render.py"
M=$E/rig-night/results/night5/groups-manifest.tsv
B=C:/strehl-scratch/impl/restore-short/bin
A=C:/strehl-scratch/impl/restore-short/arms
O=C:/strehl-scratch/impl/restore-short/out
S=C:/strehl-scratch/impl/restore-short/owner-store
OWN="STORE_IN=$S/optical-cutoffs.json CHOICES_IN=$S/optical-restore-choices.json"
SEED=STORE_IN=$E/restore-gear/results/round5/store-product-screened.json
PROD=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
E1=D:/StrehlCaptures/stack-1796817766087-6379
B7=C:/strehl-scratch/impl/rig/caps/stack-1796952883206-8919
W=D:/StrehlCaptures/stack-1795460665629-8651
X=$B/strehl-pf.exe
ON=STREHL_DEPTH_PEAK_FOCUS=on
$R pf-off-prod $X $PROD
$R pf-off-prod-w $X $PROD STREHL_PIXEL_SHIFT_OFFSETS=witness
$R pf-off-e1 $X $E1
$R pf-off-b7 $X $B7 $SEED
$R pf-off-b7-cpu $X $B7 $SEED STREHL_GPU_FOLD=off
$R pf-on-prod $X $PROD $ON STREHL_RESTORE_PLAN_LOG=1
$R pf-on-wAll $X $W $OWN $ON STREHL_RESTORE_PLAN_LOG=1 STREHL_DEPTH_PEAK_WIDTHS=$O/widths-weevil.f32
for spec in "1 a1-all" "2 a1-k2" "3 a1-k3" "4 a1-k4" "5 a1-k5"; do
  set -- $spec
  python -I $E/restore-short/scripts/arm.py $M A1 $A/$2 1 32 $1 || exit 1
  if [ $1 = 1 ]; then
    $R pf-on-$2 $X $A/$2 $OWN $ON STREHL_RESTORE_PLAN_LOG=1 STREHL_DEPTH_PEAK_WIDTHS=$O/widths-beetle.f32 KEEP_MASTER=1
  elif [ $1 = 3 ]; then
    $R pf-on-$2 $X $A/$2 $OWN $ON STREHL_RESTORE_PLAN_LOG=1 KEEP_MASTER=1
    $R pf-off-$2 $X $A/$2 $OWN STREHL_RESTORE_PLAN_LOG=1 KEEP_MASTER=1
  else
    $R pf-on-$2 $X $A/$2 $OWN $ON STREHL_RESTORE_PLAN_LOG=1
  fi
  cp $A/$2/manifest.json $O/pf-on-$2/manifest.json
  powershell -NoProfile -Command "Remove-Item -LiteralPath '$A/$2' -Recurse -Force"
done
for k in 3 4; do
  python -I $E/step-thin/scripts/make_arm.py $W $A/w-k$k 1 199 $k 0 none || exit 1
  $R pf-on-w-k$k $X $A/w-k$k $OWN $ON STREHL_RESTORE_PLAN_LOG=1
  cp $A/w-k$k/manifest.json $O/pf-on-w-k$k/manifest.json
  powershell -NoProfile -Command "Remove-Item -LiteralPath '$A/w-k$k' -Recurse -Force"
done
