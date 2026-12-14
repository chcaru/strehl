#!/bin/sh
S=/c/strehl-scratch/impl/review-finish
M="C:/Users/chris/Pictures/Strehl/strehl-1796501579584-8236-0/master.tiff"
: > $S/d2.rc
for r in $S/d2/*.json; do
  n=$(basename $r .json)
  env -u STREHL_RESIZE_ORDER $S/bin-head/d5-export.exe "$M" "C:/strehl-scratch/impl/review-finish/d2/$n.json" "C:/strehl-scratch/impl/review-finish/jobs/d2.json" "C:/strehl-scratch/impl/review-finish/d2out/$n" > $S/d2out-$n.log 2>&1
  echo "$n rc=$?" >> $S/d2.rc
done
