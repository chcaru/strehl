#!/usr/bin/env bash
# qf-review-pinned: per capture with highlight groups, the shortest rung's sampled frames (corpus.py) read over the
# whole active area by qfr-rawdump (no region written): per colour, photosites at the container pin and at 0.98
# of white. Read only. Waits for the quiet flag.
#   corpus-pins.sh <corpus tsv> <out jsonl>
set -u
while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 30; done
exe=/c/strehl-scratch/impl/qf-review-pinned/scripts/qfr-rawdump.exe
export RAYON_NUM_THREADS=4
: > "$2"
tail -n +2 "$1" | while IFS=$'\t' read -r cap frames base hl shortest n sample; do
  [ "$frames" = "0" ] && continue
  files=()
  IFS=',' read -ra idx <<< "$sample"
  for i in "${idx[@]}"; do files+=("$(printf '%s\\frame-%06d.ARW.straw' "$cap" "$i")"); done
  echo "{\"capture\":\"${cap//\\/\\\\}\",\"shortest\":\"$shortest\"}" >> "$2"
  "$exe" 0 0 9500 6330 - "${files[@]}" >> "$2" 2>> "$2.err"
  echo "exit $? $cap" >> "$2.exits"
done
echo done >> "$2.exits"
