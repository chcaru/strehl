#!/bin/bash
# Part A, default pixels: before and after, GPU fold and CPU fold, on each stack; compare each pair, keep the
# comparison and the logs, delete the big TIFFs. usage: batch.sh <tag>=<capture> ...
HERE=/c/strehl-scratch/impl/wt/accept/experiments/frontier-impl-2026-12-10/accept
S=/c/strehl-scratch/impl/accept
R=$S/render
BEFORE=$S/bin/before/strehl.exe
AFTER=${AFTER:-$S/bin/after/strehl.exe}
mkdir -p $S/results
for spec in "$@"; do
  tag=${spec%%=*}; cap=${spec#*=}
  for fold in gpu cpu; do
    extra=""
    [ $fold = cpu ] && extra="STREHL_GPU_FOLD=off"
    for side in before after; do
      exe=$BEFORE; [ $side = after ] && exe=$AFTER
      python -I $HERE/render.py $tag-$fold-$side $exe "$cap" $extra
      echo "render $tag-$fold-$side exit $?" >> $S/results/batch.log
    done
    python -I $HERE/compare.py $R/$tag-$fold-before $R/$tag-$fold-after > $S/results/$tag-$fold.json 2> $S/results/$tag-$fold.err
    echo "compare $tag-$fold exit $?" >> $S/results/batch.log
    python -I $HERE/logdiff.py $R/$tag-$fold-before/log.txt $R/$tag-$fold-after/log.txt > $S/results/$tag-$fold-logdiff.txt
  done
  # Within each build, the GPU fold against the CPU fold.
  for side in before after; do
    python -I $HERE/compare.py $R/$tag-gpu-$side $R/$tag-cpu-$side > $S/results/$tag-$side-gpu-vs-cpu.json 2>&1
    echo "compare $tag-$side gpu-vs-cpu exit $?" >> $S/results/batch.log
  done
  for fold in gpu cpu; do for side in before after; do
    for f in "$R/$tag-$fold-$side"/*.tiff; do
      [ -f "$f" ] && sha256sum "$f" >> $S/results/sha256.txt
    done
    rm -f "$R/$tag-$fold-$side"/master.tiff "$R/$tag-$fold-$side"/result.tiff
  done; done
done
echo "batch done $(date -Is)" >> $S/results/batch.log
