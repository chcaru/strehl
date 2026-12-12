#!/bin/sh
E=C:/strehl-scratch/impl/wt/gate-windows/target/release/strehl.exe
R=C:/strehl-scratch/impl/rig/caps
S=C:/strehl-scratch/impl/review-gate3
cd $S
r() { tag=$1; shift; cap=$1; shift; python render.py "$tag" "$E" "$cap" "$@"; }
for p in "B5 $R/stack-1796952361956-8919" "B6 $R/stack-1796952647213-8919" "g $R/day2/stack-1797014497191-1156"; do
  set -- $p
  r $1-A $2 STREHL_RESTORE_PLAN_LOG=1
  mkdir -p $S/dump
  r $1-B $2 STREHL_PIXEL_SHIFT_OFFSETS=windows-first STREHL_RESTORE_PLAN_LOG=1 STREHL_CA_PREVIEW_DUMP=$S/dump/$1-preview.rgb
done
echo queue-done
