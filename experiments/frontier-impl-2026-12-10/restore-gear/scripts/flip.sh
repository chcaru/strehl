#!/bin/sh
# Lane restore-gear, the default flip (e2598b0d2): STREHL_RESTORE_STORED_WHEN_SHORT on unless `off`.
# Every render through render.py (fresh cache per render, a store only as a copy into it, GPU lock,
# below-normal priority, quiet flag and Wow.exe honoured). No timings. Masters deleted after hashing.
#
# 1. The standing masters with the switch unset (the new default), GPU and CPU fold: product 8a3fde3a,
#    butterfly 3b5c42fe, scarab 7b7dcaf4 expected.
# 2. The same three with `off` (GPU fold): the same hashes expected.
# 3. A short stack (B7, 1 usable tile, today's gate) with the product's screened fit in its store:
#    the pre-flip build unset and the new build `off` both today's 03505c09; the new build unset is
#    the candidate's a13e6baf (round 5, sP-b7-A); with a fresh cache (no seed) today's 03505c09.
set -u
S=/c/strehl-scratch/impl/wt/restore-gear/experiments/frontier-impl-2026-12-10/restore-gear/scripts
RES=/c/strehl-scratch/impl/wt/restore-gear/experiments/frontier-impl-2026-12-10/restore-gear/results
EXE=/c/strehl-scratch/impl/restore-gear/bin/strehl.exe
OLD=/c/strehl-scratch/impl/restore-gear/bin/strehl-before.exe
PROD=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
BF=D:/StrehlCaptures/stack-1796648455445-2293
SC=D:/StrehlCaptures/stack-1796268703331-23913
B7=C:/strehl-scratch/impl/rig/caps/stack-1796952883206-8919
PSTORE=$RES/round5/store-product-screened.json
OFF=STREHL_RESTORE_STORED_WHEN_SHORT=off
CPU=STREHL_GPU_FOLD=off
py() { python "$S/render.py" "$@"; }

py f-prod "$EXE" "$PROD"
py f-prod-cpu "$EXE" "$PROD" $CPU
py f-bf "$EXE" "$BF"
py f-bf-cpu "$EXE" "$BF" $CPU
py f-sc "$EXE" "$SC"
py f-sc-cpu "$EXE" "$SC" $CPU
py f-prod-off "$EXE" "$PROD" $OFF
py f-bf-off "$EXE" "$BF" $OFF
py f-sc-off "$EXE" "$SC" $OFF
py f-b7-before "$OLD" "$B7" STORE_IN=$PSTORE
py f-b7-off "$EXE" "$B7" $OFF STORE_IN=$PSTORE
py f-b7-on "$EXE" "$B7" STORE_IN=$PSTORE
py f-b7-fresh "$EXE" "$B7"
echo flip renders done
