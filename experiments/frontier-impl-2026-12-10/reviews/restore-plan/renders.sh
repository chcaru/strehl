#!/bin/sh
# Review of lane restore-plan: renders through this review's copy of the renderer (fresh private cache per render,
# seeded with a copy of the store's two screened seeds; GPU lock per render; below-normal priority; quiet flag and
# Wow.exe honoured; capture listing compared), the lane's memwait.py first (35 GB free).
#   bf / sc    stacks the lane did not use, fix on (default) against off, GPU fold
#   g          a small stack: fix on, CPU fold, against off on the GPU fold
#   e1         E1 with the fix, off, and under the witness gate (masters kept for the measures)
set -u
S=/c/strehl-scratch/impl/wt/review-plan/experiments/frontier-impl-2026-12-10/reviews/restore-plan
MW=/c/strehl-scratch/impl/wt/restore-gear/experiments/frontier-impl-2026-12-10/restore-gear/scripts/memwait.py
EXE=C:/strehl-scratch/impl/wt/restore-gear/target/release/strehl.exe
ST=STORE_IN=C:/strehl-scratch/impl/review-plan/seeds.json
OFF=STREHL_RESTORE_MEMBER_FALLBACK=off
BF=D:/StrehlCaptures/stack-1796648455445-2293
SC=D:/StrehlCaptures/stack-1796268703331-23913
G=C:/strehl-scratch/impl/rig/caps/day2/stack-1797014497191-1156
E1=D:/StrehlCaptures/stack-1796817766087-6379
r() { python "$MW" 35 "$1"; python "$S/render.py" "$@" $ST; }
r rv-e1-on "$EXE" "$E1" KEEP_MASTER=1
r rv-e1-off "$EXE" "$E1" $OFF KEEP_MASTER=1
r rv-e1-wit "$EXE" "$E1" STREHL_PIXEL_SHIFT_OFFSETS=witness KEEP_MASTER=1
r rv-g-cpu "$EXE" "$G" STREHL_GPU_FOLD=off
r rv-g-off "$EXE" "$G" $OFF
r rv-bf-on "$EXE" "$BF"
r rv-bf-off "$EXE" "$BF" $OFF
r rv-sc-on "$EXE" "$SC"
r rv-sc-off "$EXE" "$SC" $OFF
echo renders done
