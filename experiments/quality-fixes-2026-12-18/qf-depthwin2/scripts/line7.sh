#!/usr/bin/env bash
# qf-depthwin2: line 7 for an export against today's c20 HDR export: 7 (moved), 7b (mid-tone mean, tiles over 4),
# 7a/7c split (share.py decompose is the reviewer's; here pl.py expdiff), and 7c with its exception (levelwit.py).
#   line7.sh <export dir name> <arm master dir>
set -u
W=/c/strehl-scratch/impl/qf-depthwin2
TX=C:/strehl-scratch/impl/restack/dragonfly/dragonfly-result-HDR-c20.avif
until grep -q "$1 c20 develop exit" $W/ledger.txt; do sleep 15; done
echo "== $1"
python -I /c/strehl-scratch/impl/qf-review-depthwin/scripts/pl.py expdiff $TX $W/work/$1/export.avif 2>&1 | head -2 | cut -c1-400
python -I $W/scripts/levelwit.py $TX $W/work/$1/export.avif $W/work/Doff $2 2>&1 | head -1
