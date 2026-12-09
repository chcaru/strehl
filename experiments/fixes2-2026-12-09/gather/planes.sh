#!/usr/bin/env bash
# (fix round 2: copied from the first round's gather/planes.sh; this lane's scratch and binary)
# Queue lines for one subject's single planes (the audit tiles' pairs) rendered alone through the
# subject's own default map at its full coverage, Catmull-Rom, restoration off: bt.py's references.
# usage: bash planes.sh <subject> <capture> >> <queue file>   (after out/<subject>-def exists)
set -e
here="$(cd "$(dirname "$0")" && pwd)"
subj=$1; cap=$2
S=/c/strehl-scratch/sw/fix2-gather
W=C:/strehl-scratch/sw/fix2-gather
name=$(basename "$cap")
planes=$(python -c "import json,sys; print(' '.join(map(str, json.load(open(sys.argv[1]))['planes'])))" \
  "$here/../../audit-2026-12-08/merge/results/$subj-tiles.json")
for k in $planes; do
  # mkmap.py picks the render's own map (frame count, reference, strategy) and says which
  used=$(python "$here/../../audit-2026-12-08/merge/mkmap.py" "$S/out/$subj-def/log.txt" "$S/cache/$name" \
    "$S/maps/$subj-p$k.warpmap.txt" "$k" | awk '/^from /{print $2}')
  echo "$subj-p$k $cap STREHL_WARPMAP=$W/maps/$subj-p$k.warpmap.txt STREHL_AUDIT_COVER_MAP=$W/cache/$name/$used STREHL_REUSE_CA_FROM=$W/out/$subj-def/log.txt STREHL_OPTICAL_RESTORE=off --cache=plane-cr --cli=$W/bin/strehl-g1.exe"
done
