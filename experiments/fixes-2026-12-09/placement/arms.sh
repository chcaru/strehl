#!/bin/bash
# arms.sh <subj> <capture> <map> <calog> <field file> <tag-suffix> <mode>... : fold-only renders, CPU fold, f1 binary
subj=$1; cap=$2; map=$3; calog=$4; field=$5; sfx=$6; shift 6
for m in "$@"; do
  python render.py $subj-noR-$sfx-$m $cap --cli=C:/strehl-scratch/sw/placement/bin/strehl-placement-f1.exe \
    STREHL_OPTICAL_RESTORE=off STREHL_GPU_FOLD=off STREHL_WARPMAP=$map STREHL_REUSE_CA_FROM=$calog \
    STREHL_PLACEMENT_FIELD=$m STREHL_PLACEMENT_FIELD_FILE=$field 2>&1 | tail -1
done
