#!/usr/bin/env bash
# qf-depthwin2: the reviewer's lines on masters (development or judged), with the reviewer's scripts.
#   judge.sh L <today dir> <arm dir> [today unclamped dir] [arm unclamped dir]
#   judge.sh D <today dir> <arm dir>
#   judge.sh G <today dir> <arm dir>        (any other capture: the whole-frame lines only)
# Writes judge/<arm name>.txt. Every script reads its inputs only.
set -u
S=/c/strehl-scratch/impl/qf-depthwin2
cd "$S/scripts"
cap=$1; T=$2/master.tiff; A=$3/master.tiff; name=$(basename "$3")
mkdir -p "$S/judge"
out="$S/judge/$name.txt"
py() { python -I "$@"; }
{
echo "== $name against $(basename "$2") ($cap)"
if [ "$cap" = L ]; then
  if [ $# -ge 5 ]; then
    echo "-- 1a clamp-held share (today, then the arm)"; py pl.py clamp "$T" "$4/master.tiff" today; py pl.py clamp "$A" "$5/master.tiff" arm
  fi
  echo "-- 1b edge level against plane 93 (level17, registered per box)"; py level17.py "$T" "$A" /c/strehl-scratch/impl/qf-depthwin/work/P93/master.tiff
  echo "-- 3a magenta at the patch (lines.py)"; py lines.py "$T" "$A"
fi
if [ "$cap" = D ]; then
  echo "-- 4 cluster"; py scatter.py box 5776 2752 16 16 "$T" "$A"; py scatter.py box 5712 2688 128 128 "$T" "$A"; py scatter.py scan "$A" 12
  echo "-- 10 glare set"; py pl.py gain "$S/review/glare-set-dfly.npz" "$T" "$A"
fi
echo "-- 2 fused glints"; py pl.py peaks "$T" "$A"
echo "-- 3b strict magenta"; py pl.py classes-strict "$T" "$A"
echo "-- 5 deep blue near glints"; py pl.py classes "$T" "$A"
echo "-- 1c speckle map"; py wfspeckle.py map "$S/judge/$name-speck.npz" "$A"; test -f "$S/judge/$(basename "$2")-speck.npz" || py wfspeckle.py map "$S/judge/$(basename "$2")-speck.npz" "$T"; py speckdiff.py "$S/judge/$(basename "$2")-speck.npz" "$S/judge/$name-speck.npz"
echo "-- 6, 8, 11 audit"; py audit.py "$T" "$A" "$S/judge/$name-audit" | grep -v "^  ("; py smoothtiles.py "$S/judge/$name-audit-tiles.npz" 8
} > "$out" 2>&1
echo "judge $name exit $?"
