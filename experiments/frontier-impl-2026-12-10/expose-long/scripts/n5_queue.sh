# Lane expose-long, night 5: the renders, one at a time through n5_render.py (GPU lock, 35 GB free, fresh cache with
# a copy of the owner's restoration store per render).
#   sh n5_queue.sh <exe> <store copy>
set -u
EXE=$1
STORE=$2
R=/c/strehl-scratch/impl/wt/expose-long/experiments/frontier-impl-2026-12-10/expose-long/scripts/n5_render.py
ARMS=C:/strehl-scratch/impl/expose-long/arms
P=C:/strehl-scratch/impl/rig/caps/night5/stack-1797247677323-52011
run() { tag=$1; cap=$2; shift 2; python "$R" "$tag" "$EXE" "$cap" STORE_IN=$STORE "$@"; echo "$tag rc=$?"; }
for a in A1 B1 A2 B2 A3 B3 C1 C2 D1 D3; do run $a $ARMS/$a; done
run P $P
run D1-off $ARMS/D1 STREHL_HIGHLIGHT_FUSION=off
run D3-off $ARMS/D3 STREHL_HIGHLIGHT_FUSION=off
run C1-off $ARMS/C1 STREHL_HIGHLIGHT_FUSION=off
run A1-nr $ARMS/A1 STREHL_OPTICAL_RESTORE=off
run B1-nr $ARMS/B1 STREHL_OPTICAL_RESTORE=off
