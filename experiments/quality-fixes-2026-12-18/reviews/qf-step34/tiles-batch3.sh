#!/bin/sh
# Review of qf-step34: banding plants through the coherent-gain measure (two at a time).
cd "$(dirname "$0")"
R=C:/strehl-scratch/impl/qf-step34/runs
O=C:/strehl-scratch/impl/qf-review-step34/tiles
run() { python -I peakrun.py python -I tilegain.py "$@" 2>&1 | grep -v Warning | sed "s|^|$(basename "$1"): |"; }
M=$R/s17-giv/master.tiff
run $O/c-band02-d34.npz $M plant:band:0.2:d34 & run $O/c-band03-d34.npz $M plant:band:0.3:d34 & wait
run $O/c-band015-d34.npz $M plant:band:0.15:d34 & run $O/c-band03-d17.npz $M plant:band:0.3:d17 & wait
echo tiles-batch3 done
