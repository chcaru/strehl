#!/bin/bash
# f3arms.sh <subj> <capture> <calog> <arm>... : fold-only renders with the in-tree estimator (f3 binary),
# the stack's own solve (switch on: its own cache key; the map must equal the base's), CA reused.
# arms: on (GPU fold) | on-cpu | off | zero | reversed | reversed-cpu
subj=$1; cap=$2; calog=$3; shift 3
for a in "$@"; do
  case $a in
    on) e="STREHL_PLACEMENT_FIELD=on";; on-cpu) e="STREHL_PLACEMENT_FIELD=on STREHL_GPU_FOLD=off";;
    off) e="";; zero) e="STREHL_PLACEMENT_FIELD=zero";; reversed) e="STREHL_PLACEMENT_FIELD=reversed";;
    reversed-cpu) e="STREHL_PLACEMENT_FIELD=reversed STREHL_GPU_FOLD=off";;
  esac
  python render.py $subj-f3-$a $cap --cli=C:/strehl-scratch/sw/placement/bin/strehl-placement-f3.exe \
    STREHL_OPTICAL_RESTORE=off STREHL_REUSE_CA_FROM=$calog $e 2>&1 | tail -1
done
