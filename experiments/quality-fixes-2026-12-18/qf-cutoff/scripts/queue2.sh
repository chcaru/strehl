#!/bin/bash
# Lane qf-cutoff, second queue: the scarab's CPU fold ran under 10 GB available and was stopped by the watchdog
# (g-base-cpu), so the CPU-fold identity uses the kept product stack (52 four-shot planes at f/8, its own fit passes
# the screen: the switch must leave it unchanged too). Runs after queue.sh ends.
cd /c/strehl-scratch/impl/qf-cutoff || exit 1
until grep -q queue-done logs/queue.out 2>/dev/null; do sleep 30; done
R="python -I C:/strehl-scratch/impl/wt/qf-cutoff/experiments/quality-fixes-2026-12-18/qf-cutoff/scripts/render.py"
BASE=C:/strehl-scratch/impl/qf-cutoff/bin/strehl-base.exe
LANE=C:/strehl-scratch/impl/qf-cutoff/bin/strehl-lane.exe
P=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
ON=STREHL_RESTORE_STEADY_CUTOFF=on
$R p-base-cpu $BASE $P FOLD=cpu
$R p-off-cpu $LANE $P FOLD=cpu
$R p-base-gpu $BASE $P
$R p-off-gpu $LANE $P
$R p-on-gpu $LANE $P $ON
echo queue2-done
