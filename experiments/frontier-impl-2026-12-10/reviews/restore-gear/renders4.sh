#!/bin/sh
# Review of lane restore-gear, fourth pass (the flip, 785649051). Same renderer and isolation as before (a fresh
# STREHL_CACHE_DIR per render; the product's screened store only as a copy into it). Today's gate.
#   b7-on    switch unset (the new default), the product's screened fit in the cache: expect a13e6baf
#   b7-off   STREHL_RESTORE_STORED_WHEN_SHORT=off, the same store: expect the old build's 03505c09
# Refuses to start inside the rig lane's GPU window (02:30 to 04:30).
set -u
h=$(date +%H%M)
if [ "$h" -ge 0230 ] && [ "$h" -lt 0430 ]; then echo "rig window; not starting"; exit 75; fi
S=/c/strehl-scratch/impl/wt/review-gear/experiments/frontier-impl-2026-12-10/reviews/restore-gear
L=/c/strehl-scratch/impl/wt/review-gear/experiments/frontier-impl-2026-12-10/restore-gear/results/round5
EXE=C:/strehl-scratch/impl/wt/review-gear/target/release/strehl.exe
B7=C:/strehl-scratch/impl/rig/caps/stack-1796952883206-8919
P=STORE_IN=$L/store-product-screened.json
python "$S/render.py" rv4-b7-on "$EXE" "$B7" $P
python "$S/render.py" rv4-b7-off "$EXE" "$B7" STREHL_RESTORE_STORED_WHEN_SHORT=off $P
echo renders4 done
