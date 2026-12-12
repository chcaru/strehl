#!/bin/sh
# Lane gate-windows: counts and master comparisons for every stack, as shipped (gpu) and isolated (iso: restoration
# and the lateral-colour refinement off in both arms). Run from the lane folder.
O=C:/strehl-scratch/impl/gate-windows/out
for t in prod b5 b7 bfly ladder; do
  for arm in gpu iso; do
    a=$O/$t-wit-$arm; b=$O/$t-win-$arm
    [ -f $a/master.tiff ] && [ -f $b/master.tiff ] || { echo "skip $t $arm"; continue; }
    python scripts/counts.py $t-$arm $a/result.four-shot-groups.json $b/result.four-shot-groups.json results/counts-$t-$arm.json > results/counts-$t-$arm.txt
    python scripts/masters-gw.py $a/master.tiff $b/master.tiff $O/$t-wit-gpu/result.depth.json results/counts-$t-$arm.json results/masters-$t-$arm.json > results/masters-$t-$arm.txt
    echo "done $t $arm"
  done
done
