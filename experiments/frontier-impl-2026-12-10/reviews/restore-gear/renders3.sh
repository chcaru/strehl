#!/bin/sh
# Review of lane restore-gear, third pass (lane head 94b4c85d4 merged). Same renderer and isolation as before
# (a fresh STREHL_CACHE_DIR per render; a store only as a copy into it). SW = the candidate switch.
#   prod-off / prod-on   the store each leaves (switch off: today's fields; on: the screen added); masters 8a3fde3a
#   b6-C, b6-CP          off (expect bb75ee66) and on with the product's screened store (expect the lane's 08dde7c0)
#   b5-C, b5-CP, b5-CG   B5 windows-first: off, on with store P (0.464), on with store G (0.452)
#   b5-Ceq               the passing path at the candidate's lift: switch off, the tile limit at 1 (experiment
#                        knob), the cutoff given as from_green(0.464), the blend pinned at 1. Equal bytes to b5-CP
#                        mean the short path adds nothing to the design.
#   b6-A, b6-Anr         a stack that passes today (own 8-tile fit 0.480, rise x4.10), restored and not, for the rim
#                        at a lift like the candidate's
#   b5-chk               the planted 15 % low cutoff (0.399, given) with the switch and the check on
set -u
S=/c/strehl-scratch/impl/wt/review-gear/experiments/frontier-impl-2026-12-10/reviews/restore-gear
L=/c/strehl-scratch/impl/wt/review-gear/experiments/frontier-impl-2026-12-10/restore-gear/results/round5
EXE=C:/strehl-scratch/impl/wt/review-gear/target/release/strehl.exe
R=C:/strehl-scratch/impl/rig/caps
PROD=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
B5=$R/stack-1796952361956-8919
B6=$R/stack-1796952647213-8919
WF=STREHL_PIXEL_SHIFT_OFFSETS=windows-first
SW=STREHL_RESTORE_STORED_WHEN_SHORT=on
P=STORE_IN=$L/store-product-screened.json
G=STORE_IN=$L/store-g-screened.json
K=KEEP_MASTER=1
r() { python "$S/render.py" "$@"; }
r rv3-prod-off "$EXE" "$PROD"
r rv3-prod-on "$EXE" "$PROD" $SW
r rv3-b6-C "$EXE" "$B6" $WF $K
r rv3-b6-CP "$EXE" "$B6" $WF $SW $P $K
r rv3-b5-C "$EXE" "$B5" $WF $K
r rv3-b5-CP "$EXE" "$B5" $WF $SW $P $K
r rv3-b5-CG "$EXE" "$B5" $WF $SW $G $K
r rv3-b5-Ceq "$EXE" "$B5" $WF STREHL_RESTORE_MIN_TILES=1 STREHL_OPTICAL_RESTORE_CUTOFF=0.41373333333333334,0.464,0.5338494623655914 STREHL_RESTORE_BLEND_PIN=1,1,1
r rv3-b6-A "$EXE" "$B6" $K
r rv3-b6-Anr "$EXE" "$B6" STREHL_OPTICAL_RESTORE=off $K
r rv3-b5-chk "$EXE" "$B5" $WF $SW $P STREHL_RESTORE_CUTOFF_CHECK=on STREHL_OPTICAL_RESTORE_CUTOFF=0.3557,0.3989,0.4590
echo renders3 done
