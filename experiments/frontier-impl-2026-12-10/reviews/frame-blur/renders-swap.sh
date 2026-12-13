#!/bin/sh
# Review of lane frame-blur: the swap arms (a retake stood for by whole groups of a second capture), rendered under the
# default with no switch, masters kept for the picture measure. n1 is the reference; all2 and all4 check the builder.
set -u
S=/c/strehl-scratch/impl/wt/review-blur/experiments/frontier-impl-2026-12-10/reviews/frame-blur
EXE=C:/strehl-scratch/impl/review-blur/bin/strehl.exe
C=C:/strehl-scratch/impl/rig/caps/night3
IN=C:/strehl-scratch/impl/review-blur/in
N2=$C/stack-1797078314399-12054
N4=$C/stack-1797079348439-12054
[ -f C:/strehl-scratch/impl/review-blur/out/base-n1/master.tiff ] || python "$S/rb_render.py" base-n1 "$EXE" "$C/stack-1797077710177-12054" KEEP_MASTER=1
for arm in ${ARMS:-all2 all4 best worst r1 r2}; do
  python "$S/build_swap.py" "$N2" "$N4" "$S/results/swap-$arm.json" "$IN/swap-$arm" || continue
  python "$S/rb_render.py" "swap-$arm" "$EXE" "$IN/swap-$arm" KEEP_MASTER=1
done
echo renders-swap done
