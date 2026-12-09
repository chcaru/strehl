#!/usr/bin/env bash
# Run each line of a queue file through render.py (one render per hold of render.lock).
# A line: <tag> <capture> [KEY=VALUE ...] [--flag=VALUE ...]; # lines skipped; a tag whose
# sha256.txt says exit 0 is skipped (resume).  usage: bash batch.sh <queue file>
here="$(cd "$(dirname "$0")" && pwd)"
out=/c/strehl-scratch/sw/edges/out
while read -r tag cap rest; do
  [ -z "$tag" ] && continue
  case "$tag" in \#*) continue;; esac
  if [ -f "$out/$tag/sha256.txt" ] && grep -q '^exit 0' "$out/$tag/sha256.txt"; then echo "skip $tag"; continue; fi
  # shellcheck disable=SC2086
  python "$here/render.py" "$tag" "$cap" $rest
done < <(tr -d '\r' < "$1")
echo "queue done: $1"
