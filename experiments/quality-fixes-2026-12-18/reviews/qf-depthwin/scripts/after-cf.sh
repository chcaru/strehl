#!/bin/sh
# qf-review-depthwin: once Dcoarse and Dfine have rendered, measure them (gain and every harm line) and make their
# today's-white composites for the exports XDc0 / XDf0 (batch r5); then, once the exports exist, line 7.
cd /c/strehl-scratch/impl/qf-review-depthwin || exit 1
A=/c/strehl-scratch/impl/qf-depthwin/work
T=$A/Doff/master.tiff
until grep -q "Dfine r1 stack exit 0 " ledger.txt && grep -q "Dcoarse r1 stack exit 0 " ledger.txt; do sleep 30; done
[ -d comp/Dc0 ] || python -I scripts/composite.py make $T work/Dcoarse/master.tiff tables/glare-set-dfly.npz all comp/Dc0 0 0
[ -d comp/Df0 ] || python -I scripts/composite.py make $T work/Dfine/master.tiff tables/glare-set-dfly.npz all comp/Df0 0 0
sh scripts/cause2.sh $T Dcoarse > tables/cause-coarse.txt 2>&1 &
sh scripts/cause2.sh $T Dfine > tables/cause-fine.txt 2>&1 &
wait
for t in Dcoarse Dfine; do
  python -I scripts/peaks2.py $T work/$t/master.tiff > tables/peaks2-$t.txt 2>&1 &
  python -I scripts/line6glint.py $T work/$t/master.tiff > tables/line6-glint-$t.txt 2>&1 &
  wait
  python -I scripts/inmask.py tables/audit-$t-tiles.npz comp/CHF/mask.npz > tables/inmask-$t-CHF.txt 2>&1
done
echo "masters measured $(date +%H:%M:%S)"
R=/c/strehl-scratch/impl/restack/dragonfly/dragonfly-result-HDR-c20.avif
until grep -q "XDc0 c20 develop exit 0 " ledger.txt && grep -q "XDf0 c20 develop exit 0 " ledger.txt; do sleep 30; done
for t in XDc0 XDf0; do
  python -I scripts/pl.py expdiff $R work/$t/export.avif 2>&1 | head -2 > tables/line7-$t.txt
  python -I scripts/share.py decompose $R work/$t/export.avif $A/../win/D-q >> tables/line7-$t.txt 2>&1
done
echo "exports measured $(date +%H:%M:%S)"
