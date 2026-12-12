#!/bin/sh
# Lane restore-gear, round 3, part A: the renders R3's settling experiment needs (restoration.md R3 step 1): the
# product stack and E1, each as default with STREHL_OPTICAL_RESTORE_DUMP and with the restoration off; and round
# 2's B5 arms again (windows-first unrestored, the gear pins, the cutoff 15 % low) for the halo question.
set -u
S=/c/strehl-scratch/impl/wt/restore-gear/experiments/frontier-impl-2026-12-10/restore-gear/scripts
EXE=/c/strehl-scratch/impl/restore-gear/bin/strehl.exe
DU=C:/strehl-scratch/impl/restore-gear/dumps
PROD=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
E1=D:/StrehlCaptures/stack-1796817766087-6379
B5=C:/strehl-scratch/impl/rig/caps/stack-1796952361956-8919
WF=STREHL_PIXEL_SHIFT_OFFSETS=windows-first
MT=STREHL_RESTORE_MIN_TILES=1
BP=STREHL_RESTORE_BLEND_PIN=1.0795,1.0763,1.0635
py() { python "$S/render.py" "$@" KEEP_MASTER=1; }
py r3-prod-def "$EXE" "$PROD" STREHL_OPTICAL_RESTORE_DUMP=$DU/prod.json
py r3-prod-off "$EXE" "$PROD" STREHL_OPTICAL_RESTORE=off
py r3-e1-def "$EXE" "$E1" STREHL_OPTICAL_RESTORE_DUMP=$DU/e1.json
py r3-e1-off "$EXE" "$E1" STREHL_OPTICAL_RESTORE=off
py r3-b5-C "$EXE" "$B5" $WF
py r3-b5-D "$EXE" "$B5" $WF $MT STREHL_OPTICAL_RESTORE_CUTOFF=0.4185,0.4693,0.5400 $BP
py r3-b5-cl "$EXE" "$B5" $WF $MT STREHL_OPTICAL_RESTORE_CUTOFF=0.3557,0.3989,0.4590 $BP
echo round3 done
