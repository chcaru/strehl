#!/bin/sh
# Lane restore-short, question 2: where the line is on night 5's beetle (A1: 1 s, step 9, 32 planes over the whole
# span, restored on its own fit). Each arm is copied from the capture (arm.py), rendered on candidate 10 with a fresh
# copy of the owner's store, then deleted before the next arm is copied. Arms: lo hi k (night 5's base planes 1..32).
E=C:/strehl-scratch/impl/wt/restore-short/experiments/frontier-impl-2026-12-10
M=$E/rig-night/results/night5/groups-manifest.tsv
A=C:/strehl-scratch/impl/restore-short/arms
for spec in "a1-all 1 32 1" "a1-k2 1 32 2" "a1-k3 1 32 3" "a1-k4 1 32 4" "a1-mid16 9 24 1" "a1-mid20 7 26 1"; do
  set -- $spec
  tag=$1
  python -I $E/restore-short/scripts/arm.py $M A1 $A/$tag $2 $3 $4 || exit 1
  sh $E/restore-short/scripts/queue1.sh $A/$tag $tag:strehl-c10.exe
  powershell -NoProfile -Command "Remove-Item -LiteralPath '$A/$tag' -Recurse -Force"
done
