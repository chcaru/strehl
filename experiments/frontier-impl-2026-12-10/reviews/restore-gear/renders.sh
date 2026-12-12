#!/bin/sh
# Review of lane restore-gear: the B5 arms (1 s, 32 planes). Each render: a fresh STREHL_CACHE_DIR (warp map, journal
# and cutoff store are the render's own; the product's shared store is never read or written), the GPU lock per
# render, below-normal priority, the quiet flag honoured, a Wow.exe check, the capture listing compared.
#   A    today (expect 5b975253, lane pair)            Anr  today, restoration off (expect 22ce54cb)
#   C    windows-first, not restored (expect ddec7534) D    lane's gear pins, joint-fit cutoff 0.469 (expect 864e2332)
#   cl   lane's cutoff 15 % low (expect 7fa14d21)
#   G    the recommendation as stated: green's own-fit gear value 0.437 (F1 without B5), blend transfer 1
#   Gb   green's own-fit gear value with the lane's blend pin (separates the cutoff from the blend)
set -u
S=/c/strehl-scratch/impl/wt/review-gear/experiments/frontier-impl-2026-12-10/reviews/restore-gear
EXE=C:/strehl-scratch/impl/wt/review-gear/target/release/strehl.exe
CAP=C:/strehl-scratch/impl/rig/caps/stack-1796952361956-8919
WF=STREHL_PIXEL_SHIFT_OFFSETS=windows-first
MT=STREHL_RESTORE_MIN_TILES=1
CU=STREHL_OPTICAL_RESTORE_CUTOFF
BP=STREHL_RESTORE_BLEND_PIN
py() { python "$S/render.py" "$@" KEEP_MASTER=1; }
py rv-b5-A "$EXE" "$CAP"
py rv-b5-Anr "$EXE" "$CAP" STREHL_OPTICAL_RESTORE=off
py rv-b5-C "$EXE" "$CAP" $WF
py rv-b5-D "$EXE" "$CAP" $WF $MT $CU=0.4185,0.4693,0.5400 $BP=1.0795,1.0763,1.0635 STREHL_RESTORE_PLAN_LOG=1
py rv-b5-cl "$EXE" "$CAP" $WF $MT $CU=0.3557,0.3989,0.4590 $BP=1.0795,1.0763,1.0635
py rv-b5-G "$EXE" "$CAP" $WF $MT $CU=0.3897,0.4370,0.5028 $BP=1,1,1
py rv-b5-Gb "$EXE" "$CAP" $WF $MT $CU=0.3897,0.4370,0.5028 $BP=1.0795,1.0763,1.0635
echo renders done
