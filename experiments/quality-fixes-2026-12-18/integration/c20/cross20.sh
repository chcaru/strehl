#!/usr/bin/env bash
# Candidate 20, step 1: the survey and Stop cells (cross20.py), candidate 20's test build (N) and a scratch copy of
# candidate 19's desktop (B, c20\c19copy, the same SHA-256 as c19\package\Strehl.exe). Waits while quiet.flag exists.
#   cross20.sh <cell ...>   cells: demo-pass demo-stop standin-pass standin-stop
set -u
C=/c/strehl-scratch/impl/integration/c20
W='C:\strehl-scratch\impl\integration\c20'
N="$W\\build\\Strehl.exe"
B="$W\\c19copy\\Strehl.exe"
for v in $(env | sed -n 's/^\(STREHL_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
mkdir -p "$C/cross-results"
for cell in "$@"; do
  host=${cell%%-*}; mode=${cell#*-}
  for arm in N B; do
    while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 30; done
    exe=$N; [ $arm = B ] && exe=$B
    name="$cell-$arm"
    echo "== $name $(date '+%T')" >> "$C/cross-results/cross.log"
    QF_MINUTES=14 python -I "$C/cross20.py" "$exe" "$host" "$mode" "$name" "$W\\cross-results\\$name.json" \
      >> "$C/cross-results/cross.log" 2>&1
    echo "   exit $? $(date '+%T')" >> "$C/cross-results/cross.log"
  done
done
echo "ALLDONE $(date '+%T')" >> "$C/cross-results/cross.log"
