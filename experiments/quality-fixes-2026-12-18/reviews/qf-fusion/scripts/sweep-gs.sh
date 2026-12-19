#!/usr/bin/env bash
# qf-review-fusion: measures of the green scarab's knee sweep against candidate 20 (S0), whole frame.
set -u
S=/c/strehl-scratch/impl/qf-review-fusion
W=$S/work
S0='C:\strehl-scratch\impl\restack\green-scarab\master.tiff'
out=$S/audit/gs-sweep.txt
: > $out
for t in Sk16 Sk8 Sk4 Sk2 Sk1 Sfusoff; do
  m="$W/$t/master.tiff"
  echo "=== $t" >> $out
  python -I $S/scripts/wfspeckle.py map $S/maps-speckle/$t.npz "$m" >> $out 2>&1
  python -I $S/scripts/cmpmaps.py $S/maps-speckle/S0.npz $S/maps-speckle/$t.npz >> $out 2>&1
  python -I $S/scripts/violet.py "$S0" "$m" >> $out 2>&1
  python -I $S/scripts/audit.py "$S0" "$m" $S/audit/gs-$t >> $out 2>&1
done
echo done >> $out
