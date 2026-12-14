#!/bin/sh
# Lane restore-plan: renders through lane restore-gear's render.py (fresh private cache deleted after, GPU lock per
# render, below-normal priority, quiet flag and Wow.exe honoured, capture listing compared), memwait.py first (35 GB
# free; prints free memory and CPU load), one render at a time. B7 reads a copy of the store's two screened seeds.
#   batch 1: E1 with the fix (default) and with its off value; the product, n1 and B7 with the fix (GPU), B7 with its
#            off value (GPU), B7 with the fix on the CPU fold. Masters kept only for E1.
#   batch 2: the kept ladder captures and a dense stack, for the member-1 tile counts.
#   batch 3: batch 1's checks again on the refined fix (741fca247).
set -u
RG=/c/strehl-scratch/impl/wt/restore-gear/experiments/frontier-impl-2026-12-10/restore-gear/scripts
EXE=/c/strehl-scratch/impl/restore-plan/bin/strehl.exe
PROD=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
E1=D:/StrehlCaptures/stack-1796817766087-6379
N1=C:/strehl-scratch/impl/rig/caps/night3/stack-1797077710177-12054
B7=C:/strehl-scratch/impl/rig/caps/stack-1796952883206-8919
LD=D:/StrehlCaptures/stack-1796555766941-2293
DN1=C:/strehl-scratch/impl/rig/caps/day2/stack-1797018102476-643
HELD=C:/strehl-scratch/impl/rig/caps/day2/stack-1797021511920-643
SEEDS=C:/strehl-scratch/impl/restore-gear/seeds.json
OFF=STREHL_RESTORE_MEMBER_FALLBACK=off
mw() { python "$RG/memwait.py" 35 "$1"; }
py() { mw "$1"; python "$RG/render.py" "$@"; }
keep() { mw "$1"; python "$RG/render.py" "$@" KEEP_MASTER=1; }
batch=${1:-1}
if [ "$batch" = 1 ]; then
  keep rp-e1 "$EXE" "$E1"
  keep rp-e1-off "$EXE" "$E1" $OFF
  py rp-prod "$EXE" "$PROD"
  py rp-n1 "$EXE" "$N1"
  py rp-b7 "$EXE" "$B7" STORE_IN=$SEEDS
  py rp-b7-off "$EXE" "$B7" $OFF STORE_IN=$SEEDS
  py rp-b7-cpu "$EXE" "$B7" STREHL_GPU_FOLD=off STORE_IN=$SEEDS
fi
if [ "$batch" = 3 ]; then
  # the refined fix (741fca247): the same checks again
  keep rp2-e1 "$EXE" "$E1"
  py rp2-prod "$EXE" "$PROD"
  py rp2-n1 "$EXE" "$N1"
  py rp2-b7 "$EXE" "$B7" STORE_IN=$SEEDS
  py rp2-b7-cpu "$EXE" "$B7" STREHL_GPU_FOLD=off STORE_IN=$SEEDS
fi
if [ "$batch" = 2 ]; then
  py rp-ld "$EXE" "$LD"
  py rp-dn1 "$EXE" "$DN1"
  py rp-held "$EXE" "$HELD"
fi
echo "restore-plan batch $batch done"
