#!/bin/sh
# Review of lane restore-gear, beetle pass: the four beetle stacks under the default (today's gate), each with a
# fresh private cache (no store copied in), masters kept for the fold check, plus n2 with the restoration off.
# Refuses to start inside the rig lane's GPU window (02:30 to 04:30).
set -u
h=$(date +%H%M)
if [ "$h" -ge 0230 ] && [ "$h" -lt 0430 ]; then echo "rig window; not starting"; exit 75; fi
S=/c/strehl-scratch/impl/wt/review-gear/experiments/frontier-impl-2026-12-10/reviews/restore-gear
EXE=C:/strehl-scratch/impl/wt/review-gear/target/release/strehl.exe
C=C:/strehl-scratch/impl/rig/caps/night3
K=KEEP_MASTER=1
python "$S/render.py" rv5-n1 "$EXE" "$C/stack-1797077710177-12054" $K
python "$S/render.py" rv5-n2 "$EXE" "$C/stack-1797078314399-12054" $K
python "$S/render.py" rv5-n3 "$EXE" "$C/stack-1797078967033-12054" $K
python "$S/render.py" rv5-n4 "$EXE" "$C/stack-1797079348439-12054" $K
echo renders5 done
