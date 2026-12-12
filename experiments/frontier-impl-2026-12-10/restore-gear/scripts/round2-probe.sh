#!/bin/sh
# Lane restore-gear, round 2: off byte-identity checks, then probe renders (STREHL_RESTORE_GEAR_PROBE) of every stack
# the round measures. The probe writes each usable tile's spectra; it changes no pixel, so each probe render's
# master must equal the same arm without it.
set -u
S=/c/strehl-scratch/impl/wt/restore-gear/experiments/frontier-impl-2026-12-10/restore-gear/scripts
EXE=/c/strehl-scratch/impl/restore-gear/bin/v1/strehl.exe
PR=C:/strehl-scratch/impl/restore-gear/probes
mkdir -p /c/strehl-scratch/impl/restore-gear/probes
R=C:/strehl-scratch/impl/rig/caps
D2=$R/day2
PROD=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
BF=D:/StrehlCaptures/stack-1796648455445-2293
LD=D:/StrehlCaptures/stack-1796555766941-2293
SC=D:/StrehlCaptures/stack-1796268703331-23913
WF=STREHL_PIXEL_SHIFT_OFFSETS=windows-first
py() { python "$S/render.py" "$@"; }
# Off: the brief's masters, no lane switch set.
py r2-off-prod "$EXE" "$PROD"
py r2-off-prod-cpu "$EXE" "$PROD" STREHL_GPU_FOLD=off
py r2-off-bf "$EXE" "$BF"
py r2-off-sc "$EXE" "$SC"
py r2-off-b5-C "$EXE" "$R/stack-1796952361956-8919" $WF
# Probes. Name, capture; today (A) for all; windows-first (C) where item 2 or the family asks.
probe() { name=$1; cap=$2; shift 2; py "r2-$name" "$EXE" "$cap" STREHL_RESTORE_GEAR_PROBE=$PR/$name.json "$@"; }
probe prod-A "$PROD"
probe bf-A "$BF"
probe ld-A "$LD"
probe sc-A "$SC"
probe sc-C "$SC" $WF
probe b5-A "$R/stack-1796952361956-8919" KEEP_MASTER=1
probe b5-C "$R/stack-1796952361956-8919" $WF KEEP_MASTER=1
probe b6-A "$R/stack-1796952647213-8919" KEEP_MASTER=1
probe b6-C "$R/stack-1796952647213-8919" $WF KEEP_MASTER=1
probe b1-A "$R/stack-1796946742382-8919"
probe b1-C "$R/stack-1796946742382-8919" $WF
probe b2-A "$R/stack-1796947486220-8919"
probe b2-C "$R/stack-1796947486220-8919" $WF
probe b3-A "$R/stack-1796950545381-8919"
probe b3-C "$R/stack-1796950545381-8919" $WF
probe b4-A "$R/stack-1796951535639-8919"
probe b4-C "$R/stack-1796951535639-8919" $WF
probe b7-A "$R/stack-1796952883206-8919"
probe b7-C "$R/stack-1796952883206-8919" $WF
probe g-A "$D2/stack-1797014497191-1156"
probe g-C "$D2/stack-1797014497191-1156" $WF
probe prod-C "$PROD" $WF
probe held-A "$D2/stack-1797021511920-643"
probe furn-A "$D2/stack-1797021674712-643"
probe dn1-A "$D2/stack-1797018102476-643"
probe dn2-A "$D2/stack-1797018380337-643"
probe dn3-A "$D2/stack-1797018658269-643"
probe dn4-A "$D2/stack-1797018940501-643"
probe bf-C "$BF" $WF
probe ld-C "$LD" $WF
echo round2-probe done
