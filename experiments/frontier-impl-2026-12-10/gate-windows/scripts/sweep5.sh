#!/bin/sh
# Fifth review, step 2: masters at the merge with candidate 3 (ead6b5f95). Masters deleted after hashing.
set -u
S=/c/strehl-scratch/impl/wt/gate-windows/experiments/frontier-impl-2026-12-10/gate-windows/scripts
EXE=/c/strehl-scratch/impl/gate-windows/bin/strehl-m.exe
SEED=C:/strehl-scratch/impl/wt/gate-windows/experiments/frontier-impl-2026-12-10/restore-gear/results/round5/store-product-screened.json
RES=/c/strehl-scratch/impl/gate-windows/bin/sweep5.txt
export GW_DROP_MASTER=1
WF=STREHL_PIXEL_SHIFT_OFFSETS=windows-first
CPU=STREHL_GPU_FOLD=off
r() { python "$S/render.py" "$@" >> "$RES" 2>&1; }
prod=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
b5=C:/strehl-scratch/impl/rig/caps/stack-1796952361956-8919
b6=C:/strehl-scratch/impl/rig/caps/stack-1796952647213-8919
b7=C:/strehl-scratch/impl/rig/caps/stack-1796952883206-8919
bfly=D:/StrehlCaptures/stack-1796648455445-2293
ld=D:/StrehlCaptures/stack-1796555766941-2293
g=C:/strehl-scratch/impl/rig/caps/day2/stack-1797014497191-1156
sc=D:/StrehlCaptures/stack-1796268703331-23913
# off (the default), against the candidate
for s in prod bfly sc; do eval c=\$$s; r m-$s-off "$EXE" "$c"; r m-$s-off-cpu "$EXE" "$c" $CPU; done
r m-b7s-off "$EXE" "$b7" STORE_IN=$SEED; r m-b7s-off-cpu "$EXE" "$b7" $CPU STORE_IN=$SEED
# windows-first, empty store: GPU cold, warm; CPU cold, warm
for s in g b7 b5 b6 prod bfly ld sc; do eval c=\$$s
  r m-$s-wf-gcold "$EXE" "$c" $WF CACHE=m-$s-g; r m-$s-wf-gwarm "$EXE" "$c" $WF CACHE=m-$s-g
  r m-$s-wf-ccold "$EXE" "$c" $WF $CPU CACHE=m-$s-c; r m-$s-wf-cwarm "$EXE" "$c" $WF $CPU CACHE=m-$s-c
done
# windows-first, seeded store: the short stacks
for s in b5 b6 b7; do eval c=\$$s
  r m-${s}s-wf-gcold "$EXE" "$c" $WF CACHE=m-${s}s-g STORE_IN=$SEED; r m-${s}s-wf-gwarm "$EXE" "$c" $WF CACHE=m-${s}s-g
  r m-${s}s-wf-ccold "$EXE" "$c" $WF $CPU CACHE=m-${s}s-c STORE_IN=$SEED; r m-${s}s-wf-cwarm "$EXE" "$c" $WF $CPU CACHE=m-${s}s-c
done
# off, B5 and B6 with the seeded store (context)
r m-b5s-off "$EXE" "$b5" STORE_IN=$SEED; r m-b6s-off "$EXE" "$b6" STORE_IN=$SEED
echo "sweep done" >> "$RES"
