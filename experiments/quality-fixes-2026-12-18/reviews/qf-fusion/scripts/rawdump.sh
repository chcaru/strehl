#!/usr/bin/env bash
# qf-review-fusion: the dragonfly cluster's region from the RAWs (qfr-rawdump, read only), after the quiet flag.
# Region: active-area photosites (5718, 2702), 96 x 96. Four decode threads, in chunks of 100 frames.
set -u
while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 30; done
R=/c/strehl-scratch/impl/qf-review-fusion/raw
exe=/c/strehl-scratch/impl/qf-review-fusion/scripts/qfr-rawdump.exe
export RAYON_NUM_THREADS=4
: > "$R/dfly.jsonl"
split -l 100 "$R/dfly-frames.txt" "$R/chunk-"
for c in "$R"/chunk-*; do
  mapfile -t files < <(tr -d '\r' < "$c")
  "$exe" 5718 2702 96 96 'C:\strehl-scratch\impl\qf-review-fusion\raw\u16' "${files[@]}" >> "$R/dfly.jsonl" 2>> "$R/dfly.err"
  echo "$c exit $?" >> "$R/dfly.exits"
  rm -f "$c"
done
echo done >> "$R/dfly.exits"
