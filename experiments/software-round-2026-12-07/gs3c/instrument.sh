#!/usr/bin/env bash
# The glints lane's per-glint instrument (experiments/night-2026-12-07/gs3/instrument-s1.sh and
# instrument-s2.sh), rebuilt in the gs3c lane scratch (copied from gs3b/). Captures read only.
#   bash instrument.sh <repo experiments dir> S1|S2
set -euo pipefail
X=$1
WHO=$2
HERE=$X/night-2026-12-07
AN=$X/improvement-opportunities-2026-12-05/analysis
AI=$X/opportunities-impl-2026-12-05/analysis
SELF=$(cd "$(dirname "$0")" && pwd)
case "$WHO" in
S1) STACK=D:/StrehlCaptures/stack-1796268703331-23913 ;;
S2) STACK=D:/StrehlCaptures/stack-1796590004308-2293 ;;
*) echo "S1 or S2"; exit 2 ;;
esac
E=C:/strehl-scratch/sw/gs3c/$WHO
mkdir -p "$E"
cd "$HERE"
. "$SELF/quiet.sh"
[ -f "$E/index.json" ] || t python "$AN/stack-index.py" "$STACK" "$E/index.json"
IDX=$E/index.json
if [ "$WHO" = S2 ]; then
  # the 1/200 s rung (shutter 65736) as the highlight tier, as the glints lane
  python -c "
import json; rows = json.load(open('$E/index.json'))
keep = [r for r in rows if r['tier'] == 'base' or (r['tier'] == 'highlight' and r['shutter'] == 65736)]
print('index rows', len(rows), 'kept', len(keep), 'highlight', sum(r['tier'] == 'highlight' for r in keep))
json.dump(keep, open('$E/index-hl200.json', 'w'))"
  IDX=$E/index-hl200.json
fi
cache() { t python gs3/glint-cache-resume.py "$STACK" "$IDX" "$1" 1 "$2"; }
cache "$E/hl" highlight
cache "$E/base" base
[ -f "$E/glints-allsites.npz" ] || [ -f "$E/glints.npz" ] || t python "$AN/glint-track.py" "$E/hl" "$E/glints.npz"
[ -f "$E/glints-rg.npz" ] || t python "$AN/glint-remeasure.py" "$E/hl" "$E/glints.npz" "$E/glints-rg.npz"
[ -f "$E/glints-allsites.npz" ] || t python glints/merge-rg.py "$E"
[ -f "$E/e14-depth-wide.npz" ] || t python "$AI/e14-glint-depth.py" "$E/hl" "$E/glints.npz" "$E/base" "$E/e14-depth-wide.json" --s0max 25
[ -f "$E/same-metric.npz" ] || t python glints/e14-same-metric.py "$E"
echo "== $(date +%H:%M:%S) done $WHO"
