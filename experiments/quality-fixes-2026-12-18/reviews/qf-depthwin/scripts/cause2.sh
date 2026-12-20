#!/bin/sh
# qf-review-depthwin, cause tests 2 and 3: where the gain and the harms sit (coarse-only and fine-only windows;
# fused cells opened). Usage: sh cause2.sh <today master> <arm tag> [<arm tag> ...]   (arm tags under work/ or the
# author's work/). Each arm against today: glare gain (dragonfly only), cluster block, classes (lane and strict),
# the audit summary (detail, noise, voids, ground) and the fusion audit's glint lines.
cd /c/strehl-scratch/impl/qf-review-depthwin || exit 1
T=$1
shift
for tag in "$@"; do
  if [ -f "work/$tag/master.tiff" ]; then M="work/$tag/master.tiff"; elif [ -f "comp/$tag/master.tiff" ]; then M="comp/$tag/master.tiff"; else M="/c/strehl-scratch/impl/qf-depthwin/work/$tag/master.tiff"; fi
  echo "==== $tag ($M)"
  case "$T" in
    *Doff*)
      python -I scripts/pl.py gain tables/glare-set-dfly.npz "$T" "$M" | tail -1
      python -I scripts/scatter.py box 5776 2752 16 16 "$M"
      python -I scripts/scatter.py box 5712 2688 128 128 "$M" ;;
  esac
  python -I scripts/pl.py classes "$T" "$M" | grep -E "^(magenta|deep blue)"
  python -I scripts/pl.py classes-strict "$T" "$M" | grep -E "^(magenta|deep blue)"
  python -I scripts/audit.py "$T" "$M" "tables/audit-$tag" > "tables/audit-$tag.out" 2>&1
  cat "tables/audit-$tag-summary.txt"
  python -I scripts/fusion/audit.py "$T" "$M" "tables/faudit-$tag" > "tables/faudit-$tag.txt" 2>&1
  grep -E "change:|peak B/A|integrated B/A|area>1" "tables/faudit-$tag.txt"
done
