#!/usr/bin/env bash
# qf-review-pinned: the elytral specular stripes' region from every RAW frame (qfr-rawdump, read only),
# 12-05 capture and the 12-06 ladder capture. Region in active-area photosites, 4 decode threads,
# chunks of 100 frames. Waits for the quiet flag to go.
#   rawdump.sh <tag> <capture dir> <x0> <y0> <w> <h>
set -u
tag="$1"; cap="$2"; x0="$3"; y0="$4"; w="$5"; h="$6"
while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 30; done
R=/c/strehl-scratch/impl/qf-review-pinned/raw/$tag
mkdir -p "$R/u16"
exe=/c/strehl-scratch/impl/qf-review-pinned/scripts/qfr-rawdump.exe
export RAYON_NUM_THREADS=4
: > "$R/dump.jsonl"; : > "$R/exits.txt"
ls "$cap"/frame-*.ARW.straw > "$R/frames.txt"
split -l 100 "$R/frames.txt" "$R/chunk-"
for c in "$R"/chunk-*; do
  mapfile -t files < <(tr -d '\r' < "$c")
  wf=()
  for f in "${files[@]}"; do wf+=("$(cygpath -w "$f")"); done
  "$exe" "$x0" "$y0" "$w" "$h" "$(cygpath -w "$R/u16")" "${wf[@]}" >> "$R/dump.jsonl" 2>> "$R/dump.err"
  echo "$c exit $?" >> "$R/exits.txt"
  rm -f "$c"
done
echo done >> "$R/exits.txt"
