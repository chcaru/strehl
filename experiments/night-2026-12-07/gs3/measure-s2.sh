#!/usr/bin/env bash
# Per-glint size of the render against the single frame at the glint's own focus on the butterfly
# (glints lane, premise test 2), for this lane's arms.
#   bash gs3/measure-s2.sh place            # witness crops on the base render + placement fit
#   bash gs3/measure-s2.sh arm <tag> ...    # e14-render-glints.py for each rendered arm
set -euo pipefail
E=C:/strehl-scratch/night/gs3/S2
O=C:/strehl-scratch/night/gs3/out
HERE=$(cd "$(dirname "$0")/.." && pwd)
cd "$HERE"
. gs3/quiet.sh
# the in-focus map the render chose (the sidecar whose strategy is in-focus)
WARP=$(grep -l "S4-infocus" C:/strehl-scratch/night/gs3/cache/stack-1796590004308-2293/*.warpmap.txt | head -1)
echo "warp map $WARP"
case "$1" in
place)
  for c in "wing 5600 2400" "upper 2000 1200" "abdomen 4500 4800" "right 8000 1800" "thorax 6600 4400" "left 1000 3000"; do
    set -- $c
    t python glints/witness.py "$E" "$O/s2-base/master.tiff" "$WARP" 1 "$1" "$2" "$3" 400 245 > /dev/null || echo "witness $1 failed"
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
