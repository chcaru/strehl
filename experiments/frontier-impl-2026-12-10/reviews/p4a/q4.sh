#!/bin/sh
# Review of lane p4a, question 4: a rebuilt and an assembled stillD plane under ONE lateral-colour correction
# (the whole stack's, reused), against the same pair each fitting its own (the round's instrument).
cd /c/strehl-scratch/impl/p4a-review || exit 1
E=bin-base/strehl.exe
C=/c/strehl-scratch/frontier/caps/stack-1796906514061-8919
python render.py sD-full $E $C STREHL_OPTICAL_RESTORE=off
L=C:/strehl-scratch/impl/p4a-review/out/sD-full/log.txt
export P4AR_KEEP=1
python render.py sD-g0-reuse $E $C STREHL_FRAME_PARITY=0-0 STREHL_OPTICAL_RESTORE=off STREHL_REUSE_CA_FROM=$L
python render.py sD-g2-reuse $E $C STREHL_FRAME_PARITY=2-2 STREHL_OPTICAL_RESTORE=off STREHL_REUSE_CA_FROM=$L
python render.py sD-g0meas-reuse $E $C STREHL_FRAME_PARITY=0-0 STREHL_OPTICAL_RESTORE=off STREHL_REUSE_CA_FROM=$L STREHL_PIXEL_SHIFT_ASSEMBLY=measured
python render.py sD-g0-own $E $C STREHL_FRAME_PARITY=0-0 STREHL_OPTICAL_RESTORE=off
python render.py sD-g2-own $E $C STREHL_FRAME_PARITY=2-2 STREHL_OPTICAL_RESTORE=off
echo q4 renders done
