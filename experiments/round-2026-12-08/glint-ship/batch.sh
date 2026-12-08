#!/usr/bin/env bash
# glint-ship lane (after ../rims/batch.sh): a list of renders (render.py), one per hold of
# render.lock (C:\strehl-scratch\sw\locks\README.txt). The lock is created atomically (noclobber),
# held for one render and deleted right after; while another lane holds it, or holds
# host-quiet.lock, the batch polls every 30 s. Tags whose sha256.txt exists are skipped.
# Lines of the list: <tag> <capture> [KEY=VALUE ...] [--keep|--master-only] [--dump] [--cli=...]
#   bash batch.sh <list file>
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
LOCKS=C:/strehl-scratch/sw/locks
HELD=0
take() {
  while :; do
    if [ ! -f "$LOCKS/host-quiet.lock" ] && (set -o noclobber; echo "glint-ship $(date '+%Y-%m-%d %H:%M:%S') $1" > "$LOCKS/render.lock") 2>/dev/null; then
      HELD=1; return 0
    fi
    echo "   waiting: render=$(cat "$LOCKS/render.lock" 2>/dev/null) quiet=$(cat "$LOCKS/host-quiet.lock" 2>/dev/null) $(date +%H:%M:%S)"
    sleep 30
  done
}
release() { if [ "$HELD" = 1 ]; then rm -f "$LOCKS/render.lock"; HELD=0; fi; }
trap release EXIT
while read -r line; do
  [ -z "$line" ] && continue
  case "$line" in \#*) continue ;; esac
  tag=${line%% *}
  if [ -f "C:/strehl-scratch/sw/glint-ship/out/$tag/sha256.txt" ]; then echo "   skip $tag (done)"; continue; fi
  take "$tag"
  # shellcheck disable=SC2086
  python "$HERE/render.py" $line
  release
done < "$1"
echo "== batch done $(date +%H:%M:%S)"
