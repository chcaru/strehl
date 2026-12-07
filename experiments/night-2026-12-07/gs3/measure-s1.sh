#!/usr/bin/env bash
# Per-glint size of the render against the single frame at the glint's own focus (glints lane,
# "The render against the single frame"), for this lane's arms on the green scarab.
#   bash gs3/measure-s1.sh place            # witness crops on the base render + placement fit
#   bash gs3/measure-s1.sh arm <tag> ...    # e14-render-glints.py for each rendered arm
set -euo pipefail
E=C:/strehl-scratch/night/gs3/S1
O=C:/strehl-scratch/night/gs3/out
HERE=$(cd "$(dirname "$0")/.." && pwd)
WARP=C:/strehl-scratch/night/gs3/cache/stack-1796268703331-23913/stack-1796268703331-23913-61270763f2a1c311.warpmap.txt
cd "$HERE"
. gs3/quiet.sh
case "$1" in
place)
  for c in "pronotum 7300 2900" "elytra 4600 2700" "margin 6200 3600" "apex 3000 3300" "head 8200 3100" "tarsus 8000 1700"; do
    set -- $c
    python glints/witness.py "$E" "$O/s1-base/master.tiff" "$WARP" 1 "$1" "$2" "$3" 400 80 > /dev/null || echo "witness $1 failed"
  done
  python glints/fit-placement.py "$E/placement.json" "$E"/witness-*.json
  ;;
arm)
  shift
  for tag in "$@"; do
    t python glints/e14-render-glints.py "$E" "$O/$tag/master.tiff" "$E/render-glints-$tag.json" "$WARP" 1 "$E/placement.json" > "$E/render-glints-$tag.log" 2>&1
    python -c "
import json; d=json.load(open('$E/render-glints-$tag.json'))
m=lambda v: v.get('median', v) if isinstance(v, dict) else v
print('$tag', {k: m(d[k]) for k in d if k.startswith('render_') or k.startswith('control_')})"
  done
  ;;
esac
