#!/bin/sh
# Review of lane restore-gear, second pass (lane head 3c64f6734 merged). Same renderer and isolation as the first
# pass (fresh STREHL_CACHE_DIR per render; a store only through STORE_IN, a copy into that fresh cache).
#   prod-A    off case: today's default on the product stack (expect 8a3fde3a); its store-after.json is the store
#             the lane's switch 1+2 arms read (the product's own fit 0.464)
#   b5-C12    on case: windows-first, switches 1, 2, 3, that store (expect the lane's r4-b5-C12, 0be77f7a)
#   b6-C12s   the same on B6 with the store today's B5 and B6 renders leave (lane Part 1: B5 0.572, B6 0.480):
#             a stack never takes its own fit, so B6 takes B5's contaminated 0.572
#   b5-C12s   the same on B5: takes B6's 0.480
#   b5-C, b5-A, b7-C, b7-C12  bases and arms for the worst-place search (masters kept)
#   sc-Cchk   the green scarab under windows-first with switch 3 only: check A when the own fit is at its ceiling
set -u
S=/c/strehl-scratch/impl/wt/review-gear/experiments/frontier-impl-2026-12-10/reviews/restore-gear
EXE=C:/strehl-scratch/impl/wt/review-gear/target/release/strehl.exe
OUT=C:/strehl-scratch/impl/review-gear/out
R=C:/strehl-scratch/impl/rig/caps
PROD=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
SC=D:/StrehlCaptures/stack-1796268703331-23913
B5=$R/stack-1796952361956-8919
B6=$R/stack-1796952647213-8919
P1=C:/strehl-scratch/impl/wt/review-gear/experiments/frontier-impl-2026-12-10/restore-gear/results/part1/store-after-b5-b6.json
WF=STREHL_PIXEL_SHIFT_OFFSETS=windows-first
S12="STREHL_RESTORE_STORED_WHEN_SHORT=on STREHL_RESTORE_BLEND=one STREHL_RESTORE_CUTOFF_CHECK=on"
python "$S/render.py" rv2-prod-A "$EXE" "$PROD"
python "$S/render.py" rv2-b5-C12 "$EXE" "$B5" $WF $S12 STORE_IN=$OUT/rv2-prod-A/store-after.json KEEP_MASTER=1
python "$S/render.py" rv2-b5-C "$EXE" "$B5" $WF KEEP_MASTER=1
python "$S/render.py" rv2-b5-A "$EXE" "$B5" KEEP_MASTER=1
python "$S/render.py" rv2-b7-C "$EXE" "$R/stack-1796952883206-8919" $WF KEEP_MASTER=1
python "$S/render.py" rv2-b7-C12 "$EXE" "$R/stack-1796952883206-8919" $WF $S12 STORE_IN=$OUT/rv2-prod-A/store-after.json KEEP_MASTER=1
python "$S/render.py" rv2-b6-C12s "$EXE" "$B6" $WF $S12 STORE_IN=$P1 KEEP_MASTER=1
python "$S/render.py" rv2-b5-C12s "$EXE" "$B5" $WF $S12 STORE_IN=$P1
python "$S/render.py" rv2-sc-Cchk "$EXE" "$SC" $WF STREHL_RESTORE_CUTOFF_CHECK=on
echo renders2 done
