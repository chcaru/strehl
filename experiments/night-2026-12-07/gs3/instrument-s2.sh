#!/usr/bin/env bash
# The glints lane's per-glint instrument on the butterfly (glints.md, "Premise test 2"): the 1/200 s
# rung (shutter 65736) as the highlight tier. Captures read only; each step waits while another lane
# holds the host-quiet lock; caches resume where an interrupted run stopped.
set -euo pipefail
STACK=D:/StrehlCaptures/stack-1796590004308-2293
E=C:/strehl-scratch/night/gs3/S2
HERE=$(cd "$(dirname "$0")/.." && pwd)
AN=$HERE/../improvement-opportunities-2026-12-05/analysis
AI=$HERE/../opportunities-impl-2026-12-05/analysis
LOCK=C:/strehl-scratch/night/locks/host-quiet.lock
mkdir -p "$E"
cd "$HERE"
quiet() { while [ -f "$LOCK" ] && ! grep -q '^gs3' "$LOCK" 2>/dev/null; do echo "   waiting: $(cat "$LOCK" 2>/dev/null) $(date +%H:%M:%S)"; sleep 20; done; }
t() { quiet; echo "== $(date +%H:%M:%S) $*"; "$@"; }
cache() { # <out> <tier>
  if [ -f "$1/meta.json" ] && [ -f "$1/cube.npy" ]; then t python gs3/glint-cache-resume.py "$STACK" "$E/index-hl200.json" "$1" 1 "$2";
  else t python "$AN/glint-cache.py" "$STACK" "$E/index-hl200.json" "$1" 1 "$2"; fi
}
[ -f "$E/index.json" ] || t python "$AN/stack-index.py" "$STACK" "$E/index.json"
python -c "
import json; rows = json.load(open('$E/index.json'))
keep = [r for r in rows if r['tier'] == 'base' or (r['tier'] == 'highlight' and r['shutter'] == 65736)]
print('index rows', len(rows), 'kept', len(keep), 'highlight', sum(r['tier'] == 'highlight' for r in keep))
json.dump(keep, open('$E/index-hl200.json', 'w'))"
cache "$E/hl" highlight
cache "$E/base" base
t python "$AN/glint-track.py" "$E/hl" "$E/glints.npz"
t python "$AN/glint-remeasure.py" "$E/hl" "$E/glints.npz" "$E/glints-rg.npz"
t python glints/merge-rg.py "$E"
t python "$AI/e14-glint-depth.py" "$E/hl" "$E/glints.npz" "$E/base" "$E/e14-depth-wide.json" --s0max 25
t python glints/e14-same-metric.py "$E"
echo "== $(date +%H:%M:%S) done"
