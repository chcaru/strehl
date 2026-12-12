#!/bin/sh
# Lane restore-gear, Part 1: why the stored fit did not save B5, B6 (windows-first, member-1 plan) and the 3.2 s
# pair stacks. Today's renders of B5 and B6 fill a scratch store; the windows-first and 3.2 s renders then read
# that store (STORE_IN), so a fit of the same gear is on hand. The green scarab (f/5.6, restored on a seed) shows
# what moves its target when the cutoff is held by the store.
set -u
S=/c/strehl-scratch/impl/wt/restore-gear/experiments/frontier-impl-2026-12-10/restore-gear/scripts
EXE=/c/strehl-scratch/impl/restore-gear/bin/base/strehl.exe
OUT=/c/strehl-scratch/impl/restore-gear/out
R=C:/strehl-scratch/impl/rig/caps
B5=$R/stack-1796952361956-8919
B6=$R/stack-1796952647213-8919
B7=$R/stack-1796952883206-8919
B2=$R/stack-1796947486220-8919
SC=D:/StrehlCaptures/stack-1796268703331-23913
WF=STREHL_PIXEL_SHIFT_OFFSETS=windows-first
LOG=STREHL_RESTORE_PLAN_LOG=1
py() { python "$S/render.py" "$@"; }
py p1-b5-A "$EXE" "$B5" $LOG
py p1-b6-A "$EXE" "$B6" $LOG STORE_IN=$OUT/p1-b5-A/store-after.json
ST=$OUT/p1-b6-A/store-after.json
py p1-b5-C "$EXE" "$B5" $LOG $WF STORE_IN=$ST
py p1-b6-C "$EXE" "$B6" $LOG $WF STORE_IN=$ST
py p1-b7-A "$EXE" "$B7" $LOG STORE_IN=$ST
py p1-b7-C "$EXE" "$B7" $LOG $WF STORE_IN=$ST
py p1-b2-A "$EXE" "$B2" $LOG STORE_IN=$ST
py p1-sc-A "$EXE" "$SC" $LOG
py p1-sc-C "$EXE" "$SC" $LOG $WF
echo part1 done
