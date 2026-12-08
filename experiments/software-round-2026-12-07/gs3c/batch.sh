#!/usr/bin/env bash
# gs3c lane (copied from gs3b/): a list of renders (render.py), one per hold of render.lock (root rule of 19:20,
# 2026-12-07, C:\strehl-scratch\sw\locks\README.txt). The lock is created atomically
# (noclobber), held for one render and deleted right after; while another lane holds it, or
# holds host-quiet.lock, the batch polls every 45 s. Tags whose sha256.txt exists are skipped.
# Lines of the list: <tag> <capture> [KEY=VALUE ...] [--keep] [--dump]
#   bash batch.sh <list file>
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
LOCKS=C:/strehl-scratch/sw/locks
HELD=0
take() {
  while :; do
    if [ ! -f "$LOCKS/host-quiet.lock" ] && (set -o noclobber; echo "gs3c $(date '+%Y-%m-%d %H:%M:%S') $1" > "$LOCKS/render.lock") 2>/dev/null; then
      HELD=1; return 0
    fi
    echo "   waiting: render=$(cat "$LOCKS/render.lock" 2>/dev/null) quiet=$(cat "$LOCKS/host-quiet.lock" 2>/dev/null) $(date +%H:%M:%S)"
    sleep 45
  done
}
release() { if [ "$HELD" = 1 ]; then rm -f "$LOCKS/render.lock"; HELD=0; fi; }
trap release EXIT
while read -r line; do
  [ -z "$line" ] && continue
  case "$line" in \#*) continue ;; esac
  tag=${line%% *}
  if [ -f "C:/strehl-scratch/sw/gs3c/out/$tag/sha256.txt" ]; then echo "   skip $tag (done)"; continue; fi
  take "$tag"
  # shellcheck disable=SC2086
  python "$HERE/render.py" $line
  release
done < "$1"
echo "== batch done $(date +%H:%M:%S)"
