#!/bin/bash
# Lane qf-cutoff, third queue: the CPU fold of a whole four-shot stack ran under 10 GB available in three tries
# (g-base-cpu, g-off-cpu, p-base-cpu, stopped by the watchdog), so the CPU-fold identity is tried on the product
# stack's even planes (STREHL_FRAME_PARITY=even drops the odd planes before decode). Runs after queue2.sh ends.
cd /c/strehl-scratch/impl/qf-cutoff || exit 1
until grep -q queue2-done logs/queue2.out 2>/dev/null; do sleep 30; done
R="python -I C:/strehl-scratch/impl/wt/qf-cutoff/experiments/quality-fixes-2026-12-18/qf-cutoff/scripts/render.py"
BASE=C:/strehl-scratch/impl/qf-cutoff/bin/strehl-base.exe
LANE=C:/strehl-scratch/impl/qf-cutoff/bin/strehl-lane.exe
P=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
$R pe-base-cpu $BASE $P FOLD=cpu STREHL_FRAME_PARITY=even
$R pe-off-cpu $LANE $P FOLD=cpu STREHL_FRAME_PARITY=even
echo queue3-done
