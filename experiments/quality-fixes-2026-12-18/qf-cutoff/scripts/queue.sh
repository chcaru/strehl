#!/bin/bash
# Lane qf-cutoff: every render of the record, one at a time through render.py (which waits for the owner to be
# away, the queue, the lock and 33 GB). Arms of the close-up share the first render's alignment map (MAP_FROM).
cd /c/strehl-scratch/impl/qf-cutoff || exit 1
R="python -I C:/strehl-scratch/impl/wt/qf-cutoff/experiments/quality-fixes-2026-12-18/qf-cutoff/scripts/render.py"
BASE=C:/strehl-scratch/impl/qf-cutoff/bin/strehl-base.exe
LANE=C:/strehl-scratch/impl/qf-cutoff/bin/strehl-lane.exe
C=C:/strehl-scratch/impl/rig/caps/night11/product/stack-1797591159745-115392
S=D:/StrehlCaptures/stack-1796516720085-650
OWN=C:/strehl-scratch/impl/qf-cutoff/store/owner-store-20261212.json
ON=STREHL_RESTORE_STEADY_CUTOFF=on
$R c-off-full $LANE $C
for p in even odd; do $R c-off-$p $LANE $C MAP_FROM=c-off-full STREHL_FRAME_PARITY=$p; done
$R c-on-full $LANE $C MAP_FROM=c-off-full $ON
for p in even odd; do $R c-on-$p $LANE $C MAP_FROM=c-off-full STREHL_FRAME_PARITY=$p $ON; done
$R c-nr-full $LANE $C MAP_FROM=c-off-full STREHL_OPTICAL_RESTORE=off
for p in even odd; do $R c-nr-$p $LANE $C MAP_FROM=c-off-full STREHL_FRAME_PARITY=$p STREHL_OPTICAL_RESTORE=off; done
$R g-base-gpu $BASE $S
$R g-off-gpu $LANE $S
$R g-on-gpu $LANE $S $ON
$R g-base-cpu $BASE $S FOLD=cpu
$R g-off-cpu $LANE $S FOLD=cpu
$R g-own-off $LANE $S STORE_IN=$OWN
$R g-own-on $LANE $S STORE_IN=$OWN $ON
$R c-own-on-full $LANE $C MAP_FROM=c-off-full STORE_IN=$OWN $ON
echo queue-done
