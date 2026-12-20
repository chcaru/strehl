#!/usr/bin/env bash
# qf-depthwin2: two-fold composites from a windowed master and today's, with the preview's mask; then the lines.
#   twofold-run.sh <windowed arm> <mask window dir name> <kind> [feather]
set -u
W=/c/strehl-scratch/impl/qf-depthwin2
S=$W/scripts
n=TF-$1-$3-f${4:-2}
python -I $S/twofold.py $W/work/Doff $W/work/$1 $W/win/$2/mask.npz $W/comp/$n $3 ${4:-2}
python -I /c/strehl-scratch/impl/qf-review-depthwin/scripts/pl.py gain $W/review/glare-set-dfly.npz \
  $W/work/Doff/master.tiff $W/comp/$n/master.tiff 2>&1 | tail -1
bash $S/judge2.sh D $W/work/Doff $W/comp/$n $W/comp/$n 2>&1
