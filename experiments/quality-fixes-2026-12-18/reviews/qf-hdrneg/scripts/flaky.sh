#!/bin/bash
# usage: flaky.sh <base|head> <runs> <tag> [test args...]
S=/c/strehl-scratch/impl/qf-review-hdrneg
which=$1; runs=$2; tag=$3; shift 3
cd $S/out
log=$S/logs/flaky-$which-$tag.txt
: > $log
fail=0
for i in $(seq 1 $runs); do
  out=$($S/bin/$which-tests.exe "$@" 2>&1)
  e=$?
  if [ $e -ne 0 ]; then
    fail=$((fail+1))
    echo "run $i exit $e" >> $log
    echo "$out" | grep -a "FAILED\|panicked" | head -6 >> $log
  fi
done
echo "$which $tag: $fail of $runs runs failed (args: $*)" | tee -a $log
