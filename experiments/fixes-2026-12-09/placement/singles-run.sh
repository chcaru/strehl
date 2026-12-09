#!/bin/bash
# python render loop: single planes of a subject through its own map (lab binary, cover scale of the full map)
# usage: singles-run.sh <subj> <capture> <fullmap> <calog> <k>...
subj=$1; cap=$2; full=$3; calog=$4; shift 4
for k in "$@"; do
  python render.py $subj-p$k $cap --cli=C:/strehl-scratch/sw/placement/bin/strehl-placement-lab.exe \
    STREHL_OPTICAL_RESTORE=off STREHL_WARPMAP=C:/strehl-scratch/sw/placement/maps/$subj/p$k.warpmap.txt \
    STREHL_AUDIT_COVER_MAP=$full STREHL_REUSE_CA_FROM=$calog 2>&1 | tail -1
done
