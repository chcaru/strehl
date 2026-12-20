#!/usr/bin/env bash
# Wait for an arm's render, then its glare (dragonfly), white and the judge (judge2.sh).
# armread.sh <D|L> <arm> <window name>
set -u
W=/c/strehl-scratch/impl/qf-depthwin2
S=$W/scripts
until grep -q "$2 s7 stack exit" $W/ledger.txt; do sleep 30; done
grep "$2 s7 stack exit" $W/ledger.txt | cut -c1-120
grep "diffuse top as today" $W/work/$2/stack.log | grep -o 'diffuse top as today Some([0-9.]*)'
if [ "$1" = D ]; then
  python -I /c/strehl-scratch/impl/qf-review-depthwin/scripts/pl.py gain $W/review/glare-set-dfly.npz \
    $W/work/Doff/master.tiff $W/work/$2/master.tiff 2>&1 | tail -1
  bash $S/judge2.sh D $W/work/Doff $W/work/$2 $W/win/$3 2>&1
else
  bash $S/judge2.sh L $W/work/Loff $W/work/$2 $W/win/$3 2>&1
fi
