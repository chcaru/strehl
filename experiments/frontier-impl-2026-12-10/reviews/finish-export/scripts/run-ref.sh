#!/bin/sh
S=/c/strehl-scratch/impl/review-finish
P="C:/Users/chris/Pictures/Strehl"
while read n d; do
  export REVIEW_MASTER="$P/$d/master.tiff" REVIEW_RECIPE="C:/strehl-scratch/impl/review-finish/recipes/$n.json" REVIEW_OUT="C:/strehl-scratch/impl/review-finish/ref/$n" REVIEW_LONG=2546
  sh $S/test-review.sh $S/ref-$n.log review_finish::review_reference
  echo "$n rc=$?" >> $S/ref.rc
done < $S/recipes/map.txt
