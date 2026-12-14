#!/bin/sh
# Lane restore-gear, round 7, part B2: the joint fit without a channel whose roll-off it cannot see
# (STREHL_RESTORE_JOINT_CHANNELS=visible), against the shipped fit, on the still beetle stack n1 and on B1 (the scarab
# stack whose fit moves most). Every render through render.py (fresh private cache, today's gate, the desktop's
# defaults, GPU lock per render, below-normal priority, quiet flag and Wow.exe honoured), masters kept. No timings.
# The shipped arm with the switch unset proves off byte-identical against the earlier masters (n1-A f1d03264 at
# 883a319ed; B1 90d97929).
set -u
S=/c/strehl-scratch/impl/wt/restore-gear/experiments/frontier-impl-2026-12-10/restore-gear/scripts
EXE=/c/strehl-scratch/impl/restore-gear/bin/strehl.exe
N1=C:/strehl-scratch/impl/rig/caps/night3/stack-1797077710177-12054
B1=C:/strehl-scratch/impl/rig/caps/stack-1796946742382-8919
V=STREHL_RESTORE_JOINT_CHANNELS=visible
py() { python "$S/render.py" "$@" KEEP_MASTER=1; }
py r7-n1-rgb "$EXE" "$N1"
py r7-n1-vis "$EXE" "$N1" $V
py r7-b1-rgb "$EXE" "$B1"
py r7-b1-vis "$EXE" "$B1" $V
py r7-b1-off "$EXE" "$B1" STREHL_OPTICAL_RESTORE=off
echo "round7 renders done"
