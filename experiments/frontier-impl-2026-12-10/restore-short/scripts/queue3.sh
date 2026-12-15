#!/bin/sh
# Lane restore-short, queue 3: on the beetle, the plain line for a stack that plans no tile (every 4th plane), and
# the cure's control: a short stack whose own fit stands (every 3rd plane: 4 usable, own fit 0.404) must stay as
# candidate 10 writes it with both switches on (the cure applies only when the own fit cannot measure).
E=C:/strehl-scratch/impl/wt/restore-short/experiments/frontier-impl-2026-12-10
R="python -I $E/restore-short/scripts/render.py"
M=$E/rig-night/results/night5/groups-manifest.tsv
B=C:/strehl-scratch/impl/restore-short/bin
A=C:/strehl-scratch/impl/restore-short/arms
S=C:/strehl-scratch/impl/restore-short/owner-store
OWN="STORE_IN=$S/optical-cutoffs.json CHOICES_IN=$S/optical-restore-choices.json"
ON="STREHL_RESTORE_SAY_WHY=on STREHL_RESTORE_SHORT_STAND_IN=on"
python -I $E/restore-short/scripts/arm.py $M A1 $A/a1-k4 1 32 4 || exit 1
$R say-a1-k4 $B/strehl-rs.exe $A/a1-k4 $OWN $ON
powershell -NoProfile -Command "Remove-Item -LiteralPath '$A/a1-k4' -Recurse -Force"
python -I $E/restore-short/scripts/arm.py $M A1 $A/a1-k3 1 32 3 || exit 1
$R on-a1-k3 $B/strehl-rs.exe $A/a1-k3 $OWN $ON
powershell -NoProfile -Command "Remove-Item -LiteralPath '$A/a1-k3' -Recurse -Force"
