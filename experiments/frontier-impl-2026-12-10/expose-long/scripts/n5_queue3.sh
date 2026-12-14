# Lane expose-long, night 5, third queue: the renders left when the first queue was stopped (it waited on free
# memory while other lanes' work held it under the 35 GB floor). The floor stands for every render.
#   sh n5_queue3.sh <exe> <store copy>
set -u
EXE=$1
STORE=$2
R=/c/strehl-scratch/impl/wt/expose-long/experiments/frontier-impl-2026-12-10/expose-long/scripts/n5_render.py
ARMS=C:/strehl-scratch/impl/expose-long/arms
P=C:/strehl-scratch/impl/rig/caps/night5/stack-1797247677323-52011
run() { tag=$1; cap=$2; shift 2; python "$R" "$tag" "$EXE" "$cap" STORE_IN=$STORE "$@"; echo "$tag rc=$?"; }
run P $P
run D1-off $ARMS/D1 STREHL_HIGHLIGHT_FUSION=off
run D3-off $ARMS/D3 STREHL_HIGHLIGHT_FUSION=off
run C1-off $ARMS/C1 STREHL_HIGHLIGHT_FUSION=off
run A1-nr $ARMS/A1 STREHL_OPTICAL_RESTORE=off
run B1-nr $ARMS/B1 STREHL_OPTICAL_RESTORE=off
echo "queue3 exit"
