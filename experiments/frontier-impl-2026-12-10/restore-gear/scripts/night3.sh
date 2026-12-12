#!/bin/sh
# Lane restore-gear, second subject (the harlequin beetle, rig night 3): the four f/8 stacks at focus 62 739, each
# under today's gate (A) and windows-first (C), with the product's defaults (the short-stack rule on), a copy of the
# owner's store as it stood at 06:2x on 2026-12-12 (read only, copied into each render's fresh cache by render.py),
# the gear probe (each usable tile's spectra; no pixel changes) and the cutoff check (no pixel changes), masters kept.
# Every render through render.py: fresh private cache, GPU lock per render, below-normal priority, quiet flag and
# Wow.exe honoured, capture listing compared before and after. No timings.
#   arm 2 (after the first look): the same with the restoration off (STREHL_OPTICAL_RESTORE=off), masters kept.
set -u
S=/c/strehl-scratch/impl/wt/restore-gear/experiments/frontier-impl-2026-12-10/restore-gear/scripts
EXE=/c/strehl-scratch/impl/restore-gear/bin/strehl.exe
PR=C:/strehl-scratch/impl/restore-gear/probes
mkdir -p /c/strehl-scratch/impl/restore-gear/probes
N=C:/strehl-scratch/impl/rig/caps/night3
N1=$N/stack-1797077710177-12054
N2=$N/stack-1797078314399-12054
N3=$N/stack-1797078967033-12054
N4=$N/stack-1797079348439-12054
OWN=C:/strehl-scratch/impl/restore-gear/owner-store-copy.json
WF=STREHL_PIXEL_SHIFT_OFFSETS=windows-first
CHK=STREHL_RESTORE_CUTOFF_CHECK=on
LOG=STREHL_RESTORE_PLAN_LOG=1
py() { python "$S/render.py" "$@"; }
arm=${1:-1}
if [ "$arm" = 1 ]; then
  for i in 1 2 3 4; do
    eval cap=\$N$i
    py n$i-A "$EXE" "$cap" STORE_IN=$OWN STREHL_RESTORE_GEAR_PROBE=$PR/n$i-A.json $CHK $LOG KEEP_MASTER=1
    py n$i-C "$EXE" "$cap" $WF STORE_IN=$OWN STREHL_RESTORE_GEAR_PROBE=$PR/n$i-C.json $CHK $LOG KEEP_MASTER=1
  done
fi
if [ "$arm" = 2 ]; then
  for i in 1 2 3 4; do
    eval cap=\$N$i
    py n$i-Aoff "$EXE" "$cap" STREHL_OPTICAL_RESTORE=off KEEP_MASTER=1
    py n$i-Coff "$EXE" "$cap" $WF STREHL_OPTICAL_RESTORE=off KEEP_MASTER=1
  done
fi
echo "night3 arm $arm done"
