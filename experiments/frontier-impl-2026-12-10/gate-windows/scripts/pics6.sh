#!/bin/sh
# Owner's pictures: B5 and B6, A = off value seeded, C = the shipped combination seeded, D = windows-first empty store
# (the matched mask's base), B = round 3 (d44f5b314, windows-first). Masters kept for the crops.
set -u
S=/c/strehl-scratch/impl/wt/gate-windows/experiments/frontier-impl-2026-12-10/gate-windows/scripts
EXE=/c/strehl-scratch/impl/gate-windows/bin/strehl-h.exe
SEED=C:/strehl-scratch/impl/wt/gate-windows/experiments/frontier-impl-2026-12-10/restore-gear/results/round5/store-product-screened.json
RES=/c/strehl-scratch/impl/gate-windows/bin/pics.txt
b5=C:/strehl-scratch/impl/rig/caps/stack-1796952361956-8919
b6=C:/strehl-scratch/impl/rig/caps/stack-1796952647213-8919
r() { python "$S/render.py" "$@" >> "$RES" 2>&1; }
for s in b5 b6; do eval c=\$$s
  r p-$s-A "$EXE" "$c" STREHL_PIXEL_SHIFT_OFFSETS=witness STORE_IN=$SEED
  r p-$s-C "$EXE" "$c" STORE_IN=$SEED
  r p-$s-D "$EXE" "$c"
done
echo "tip renders done" >> "$RES"
