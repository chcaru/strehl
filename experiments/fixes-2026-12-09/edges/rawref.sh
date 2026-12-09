# usage: bash rawref.sh <subject tag> <reference json name> <warpmap> arm...
set -u
S=/c/strehl-scratch/sw/edges
REF=/c/strehl-wt/edges/experiments/audit-2026-12-08/capture/results/$2
tag=$1; map=$3; shift 3
mkdir -p $S/rr
[ -f $S/rr/$tag.npy ] || python $S/rev/decoder_matrix.py $S/out/$tag-def/log.txt $S/rr/$tag.npy
for a in "$@"; do
  o=$S/rr/$tag-$a.json
  [ -f $o ] || python $S/rev/fold_rawref.py $S/out/$tag-$a/master.tiff $map $S/out/$tag-$a/log.txt $REF $o --matrix $S/rr/$tag.npy > $S/rr/$tag-$a.txt 2>&1
  echo "$tag-$a exit $?"
done
