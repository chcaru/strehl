#!/usr/bin/env bash
# qf-depthwin2: a confined window's development numbers, with the reviewer's scripts (read only, from its scratch).
#   judge2.sh <L|D> <today dir> <arm dir> <window dir>
# Runs judge.sh's lines, then: line 2b (peaks2.py), line 6 with glints masked (line6glint.py), lines 6 and 11
# inside and outside the mask (inmask.py, on judge.sh's audit tiles), S1 (seam.py master) on the mask's edge where
# the window starts acting (mask-acts) and where it is whole (mask-core). Writes judge/<arm>-c.txt.
set -u
S=/c/strehl-scratch/impl/qf-depthwin2
R=/c/strehl-scratch/impl/qf-review-depthwin/scripts
cap=$1; T=$2/master.tiff; A=$3/master.tiff; name=$(basename "$3"); W=$4
bash "$S/scripts/judge.sh" "$cap" "$2" "$3"
out="$S/judge/$name-c.txt"
py() { python -I "$@"; }
{
echo "== $name against $(basename "$2") ($cap), window $W"
cat "$W/mask-stats.txt"
echo "-- 2b small glints (peaks2)"; py "$R/peaks2.py" "$T" "$A"
echo "-- 6 glints masked (line6glint, grow 6, over 1)"; py "$R/line6glint.py" "$T" "$A" 6 1.0
for m in acts core; do
  echo "-- 6, 11 inside / outside mask-$m (inmask)"; py "$R/inmask.py" "$S/judge/$name-audit-tiles.npz" "$W/mask-$m.npz"
  echo "-- S1 seam on mask-$m"; py "$R/seam.py" "$T" "$A" "$W/mask-$m.npz" master
  if [ "$cap" = D ]; then
    echo "-- S1 failing input: the full window (Don) cut by mask-$m, hard and feathered 8 px"
    py "$R/seam.py" "$T" "$S/work/Don/master.tiff" "$W/mask-$m.npz" feather 0 8
  fi
done
} > "$out" 2>&1
echo "judge2 $name exit $?"
