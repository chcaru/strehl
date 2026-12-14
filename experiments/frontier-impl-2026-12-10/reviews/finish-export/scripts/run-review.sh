#!/bin/sh
# run-review.sh: today's and the new copies for the review's measurements and
# the owner's A/B, with the lane's head build.
S=/c/strehl-scratch/impl/review-finish
P="C:/Users/chris/Pictures/Strehl"
R="C:/strehl-scratch/impl/review-finish/recipes"
J="C:/strehl-scratch/impl/review-finish/jobs"
: > "$S/review.rc"
while read n d; do
  case $n in scarab|wing|weevil) ;; *) continue ;; esac
  for arm in today new; do
    out="$S/exp/$arm/$n"
    rm -rf "$out"; mkdir -p "$S/exp/$arm"
    if [ $arm = today ]; then
      env -u STREHL_RESIZE_ORDER "$S/bin-head/d5-export.exe" "$P/$d/master.tiff" "$R/$n.json" "$J/review.json" "$out" > "$out.log" 2>&1
    else
      STREHL_RESIZE_ORDER=linear-first "$S/bin-head/d5-export.exe" "$P/$d/master.tiff" "$R/$n.json" "$J/review.json" "$out" > "$out.log" 2>&1
    fi
    echo "$arm $n rc=$?" >> "$S/review.rc"
  done
done < "$S/recipes/map.txt"
