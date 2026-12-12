#!/bin/sh
# Lane frame-blur: the base renders under the default (no switch), masters kept for the picture comparison.
# The beetle's four reproduce the reviewer's n1-A to n4-A; the day 2 pair is the held and the furnace stack.
set -u
S=/c/strehl-scratch/impl/wt/frame-blur/experiments/frontier-impl-2026-12-10/frame-blur/scripts
EXE=C:/strehl-scratch/impl/frame-blur/bin/strehl.exe
C=C:/strehl-scratch/impl/rig/caps
K=KEEP_MASTER=1
python "$S/render.py" base-n1 "$EXE" "$C/night3/stack-1797077710177-12054" $K
python "$S/render.py" base-n2 "$EXE" "$C/night3/stack-1797078314399-12054" $K
python "$S/render.py" base-n3 "$EXE" "$C/night3/stack-1797078967033-12054" $K
python "$S/render.py" base-n4 "$EXE" "$C/night3/stack-1797079348439-12054" $K
python "$S/render.py" base-held "$EXE" "$C/day2/stack-1797021511920-643" $K
python "$S/render.py" base-furn "$EXE" "$C/day2/stack-1797021674712-643" $K
echo renders-base done
