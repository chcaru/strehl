#!/bin/sh
# Lane restore-gear, R3, second batch. On main E1 is not restored at all (windows-first plans the restoration from
# member 1; all 200 planned tiles are near clipping: "0 usable in-focus tiles ... writing the unrestored image"), in
# both arms. So the close-focus comparison runs E1 under the witness gate (STREHL_PIXEL_SHIFT_OFFSETS=witness, the gate
# round 3 rendered E1 with), the same for every arm: today's target, the aperture family safe and crisp, the
# restoration off, and the placebo: the aperture family designed on a wrong aperture (cutoffs given 15 % under E1's own
# 0.382 / 0.428 / 0.492, round 3). As r8.sh: render.py, memwait.py, masters kept, no CPU fold.
set -u
S=/c/strehl-scratch/impl/wt/restore-gear/experiments/frontier-impl-2026-12-10/restore-gear/scripts
EXE=/c/strehl-scratch/impl/restore-gear/bin/strehl.exe
E1=D:/StrehlCaptures/stack-1796817766087-6379
W=STREHL_PIXEL_SHIFT_OFFSETS=witness
AP=STREHL_RESTORE_TARGET=aperture
keep() { python "$S/memwait.py" 35 "$1"; python "$S/render.py" "$@" KEEP_MASTER=1; }
keep r8-e1w-today "$EXE" "$E1" $W
keep r8-e1w-ap "$EXE" "$E1" $W $AP
keep r8-e1w-ap-crisp "$EXE" "$E1" $W $AP STREHL_DETAIL=crisp
keep r8-e1w-off "$EXE" "$E1" $W STREHL_OPTICAL_RESTORE=off
keep r8-e1w-ap-wrong "$EXE" "$E1" $W $AP STREHL_OPTICAL_RESTORE_CUTOFF=0.325,0.364,0.418
echo "r8b renders done"
