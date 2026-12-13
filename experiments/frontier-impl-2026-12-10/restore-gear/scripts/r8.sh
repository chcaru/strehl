#!/bin/sh
# Lane restore-gear, R3 (the aperture-family target, STREHL_RESTORE_TARGET=aperture, default off): renders.
# Every render through render.py (fresh private cache deleted after, GPU lock per render, below-normal priority, quiet
# flag and Wow.exe honoured, capture listing compared); memwait.py first (35 GB free; prints free memory and CPU load).
# No CPU-fold render of a full stack. No timings beyond the rough wall times and fold traces asked for.
#   1. Off against main: main = the candidate 7 package's engine (desktop-fcd97557e3ccd700, main e460c0ab6's code);
#      product GPU fold; B7 (15 planes, short, with the two screened seeds) CPU fold.
#   2. On: the product stack, E1 (closest focus) and the still beetle stack n1, Detail safe (the default) and crisp;
#      today's renders of each and its unrestored render for the ring; today's crisp on the product.
set -u
S=/c/strehl-scratch/impl/wt/restore-gear/experiments/frontier-impl-2026-12-10/restore-gear/scripts
EXE=/c/strehl-scratch/impl/restore-gear/bin/strehl.exe
MAIN=/c/strehl-scratch/impl/integration/c7/package/strehl-cli.exe
PROD=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
E1=D:/StrehlCaptures/stack-1796817766087-6379
N1=C:/strehl-scratch/impl/rig/caps/night3/stack-1797077710177-12054
B7=C:/strehl-scratch/impl/rig/caps/stack-1796952883206-8919
SEEDS=C:/strehl-scratch/impl/restore-gear/seeds.json
AP=STREHL_RESTORE_TARGET=aperture
CR=STREHL_DETAIL=crisp
TR=STREHL_FOLD_TRACE=1
mw() { python "$S/memwait.py" 35 "$1"; }
py() { mw "$1"; python "$S/render.py" "$@"; }
keep() { mw "$1"; python "$S/render.py" "$@" KEEP_MASTER=1; }
# 1. off against main
py r8-main-prod "$MAIN" "$PROD" $TR
keep r8-prod-today "$EXE" "$PROD" $TR
py r8-main-b7-cpu "$MAIN" "$B7" STREHL_GPU_FOLD=off STORE_IN=$SEEDS
py r8-b7-cpu "$EXE" "$B7" STREHL_GPU_FOLD=off STORE_IN=$SEEDS
# 2. on
keep r8-prod-ap "$EXE" "$PROD" $AP $TR
keep r8-prod-ap-crisp "$EXE" "$PROD" $AP $CR
py r8-prod-today-crisp "$EXE" "$PROD" $CR
keep r8-prod-off "$EXE" "$PROD" STREHL_OPTICAL_RESTORE=off
keep r8-e1-today "$EXE" "$E1"
keep r8-e1-ap "$EXE" "$E1" $AP
keep r8-e1-ap-crisp "$EXE" "$E1" $AP $CR
keep r8-e1-off "$EXE" "$E1" STREHL_OPTICAL_RESTORE=off
keep r8-n1-today "$EXE" "$N1"
keep r8-n1-ap "$EXE" "$N1" $AP
keep r8-n1-ap-crisp "$EXE" "$N1" $AP $CR
keep r8-n1-off "$EXE" "$N1" STREHL_OPTICAL_RESTORE=off
echo "r8 renders done"
