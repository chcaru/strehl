#!/bin/sh
E=C:/strehl-scratch/impl/wt/gate-windows/target/release/strehl.exe
R=C:/strehl-scratch/impl/rig/caps
B5=$R/stack-1796952361956-8919
B6=$R/stack-1796952647213-8919
BF=D:/StrehlCaptures/stack-1796648455445-2293
LD=D:/StrehlCaptures/stack-1796555766941-2293
cd C:/strehl-scratch/impl/review-gate
r() { tag=$1; shift; cap=$1; shift; python render.py "$tag" "$E" "$cap" "$@"; }
WF=STREHL_PIXEL_SHIFT_OFFSETS=windows-first
ISO="STREHL_OPTICAL_RESTORE=off STREHL_REFINE_CA=off"
r B5-A-iso $B5 $ISO
r B5-B-iso $B5 $WF $ISO
r B6-A-iso $B6 $ISO
r B6-B-iso $B6 $WF $ISO
r B5-A-e2e $B5
r B5-B-e2e $B5 $WF STREHL_RESTORE_REPLAN=on
r B6-A-e2e $B6
r B6-B-e2e $B6 $WF STREHL_RESTORE_REPLAN=on
r B5-A-s70 $B5 STREHL_OPTICAL_RESTORE_SIGMA=0.70
for f in 23 16 12; do
  r B5-f$f-A $B5 $ISO STREHL_FRAME_PARITY=$f-$f
  r B5-f$f-B $B5 $WF $ISO STREHL_FRAME_PARITY=$f-$f
done
r BF-A-e2e $BF
r BF-B-e2e $BF $WF STREHL_RESTORE_REPLAN=on
r LD-A-e2e $LD
r LD-B-e2e $LD $WF STREHL_RESTORE_REPLAN=on
echo queue-done
