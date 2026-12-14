#!/bin/sh
# Lane restore-short, queue 2: the lane's build (strehl-rs.exe) against candidate 10's masters, switches unset and
# both on; then the failing cases with the plain line and the cure; masters kept where the comparison needs them.
# One capture's frames in scratch at a time.
E=C:/strehl-scratch/impl/wt/restore-short/experiments/frontier-impl-2026-12-10
R="python -I $E/restore-short/scripts/render.py"
B=C:/strehl-scratch/impl/restore-short/bin
A=C:/strehl-scratch/impl/restore-short/arms
S=C:/strehl-scratch/impl/restore-short/owner-store
OWN="STORE_IN=$S/optical-cutoffs.json CHOICES_IN=$S/optical-restore-choices.json"
SEED=STORE_IN=$E/restore-gear/results/round5/store-product-screened.json
ON="STREHL_RESTORE_SAY_WHY=on STREHL_RESTORE_SHORT_STAND_IN=on"
PROD=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
E1=D:/StrehlCaptures/stack-1796817766087-6379
B7=C:/strehl-scratch/impl/rig/caps/stack-1796952883206-8919
P=C:/strehl-scratch/impl/rig/caps/night5/stack-1797247677323-52011
W=D:/StrehlCaptures/stack-1795460665629-8651
MK=$E/step-thin/scripts/make_arm.py

# Off: the four masters of candidate 10 (dbbd6f27, 8a3fde3a, dcc1f031, 58876af3), B7 also on the CPU fold.
$R off-prod $B/strehl-rs.exe $PROD
$R off-prod-w $B/strehl-rs.exe $PROD STREHL_PIXEL_SHIFT_OFFSETS=witness
$R off-e1 $B/strehl-rs.exe $E1
$R off-b7 $B/strehl-rs.exe $B7 $SEED
$R off-b7-cpu $B/strehl-rs.exe $B7 $SEED STREHL_GPU_FOLD=off
# Both switches on: the same masters.
$R on-prod $B/strehl-rs.exe $PROD $ON
$R on-prod-w $B/strehl-rs.exe $PROD $ON STREHL_PIXEL_SHIFT_OFFSETS=witness
$R on-e1 $B/strehl-rs.exe $E1 $ON
$R on-b7 $B/strehl-rs.exe $B7 $SEED $ON
$R on-b7-cpu $B/strehl-rs.exe $B7 $SEED $ON STREHL_GPU_FOLD=off
# The depth case (P, read in place): off, then the plain line.
$R off-P $B/strehl-rs.exe $P $OWN
$R say-P $B/strehl-rs.exe $P $OWN STREHL_RESTORE_SAY_WHY=on
# The weevil: the 11-plane window and its 22-plane whole.
python -I $MK $W $A/wK2w 116 137 2 0 none
$R off-wK2w $B/strehl-rs.exe $A/wK2w $OWN KEEP_MASTER=1
$R say-wK2w $B/strehl-rs.exe $A/wK2w $OWN STREHL_RESTORE_SAY_WHY=on
$R cure-wK2w $B/strehl-rs.exe $A/wK2w $OWN $ON KEEP_MASTER=1
$R cure-wK2w-cpu $B/strehl-rs.exe $A/wK2w $OWN $ON STREHL_GPU_FOLD=off
$R nr-wK2w $B/strehl-rs.exe $A/wK2w $OWN STREHL_OPTICAL_RESTORE=off KEEP_MASTER=1
powershell -NoProfile -Command "Remove-Item -LiteralPath '$A/wK2w' -Recurse -Force"
python -I $MK $W $A/wWw 116 137 1 0 none
$R c10-wWw $B/strehl-c10.exe $A/wWw $OWN KEEP_MASTER=1
$R cure-wWw $B/strehl-rs.exe $A/wWw $OWN $ON
$R nr-wWw $B/strehl-rs.exe $A/wWw $OWN STREHL_OPTICAL_RESTORE=off KEEP_MASTER=1
powershell -NoProfile -Command "Remove-Item -LiteralPath '$A/wWw' -Recurse -Force"
# The whole weevil in place: as installed, and with the switches on (unchanged: it measures 98 tiles).
$R c10-wAll $B/strehl-c10.exe $W $OWN KEEP_MASTER=1
$R cure-wAll $B/strehl-rs.exe $W $OWN $ON
