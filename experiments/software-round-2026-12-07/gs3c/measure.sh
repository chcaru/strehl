#!/usr/bin/env bash
# Per-glint size of the render against the single frame at the glint's own focus (the glints lane's
# instrument, as night-2026-12-07/gs3/measure-s1.sh and measure-s2.sh), for the gs3c arms (copied from gs3b/).
#   bash measure.sh <repo experiments dir> S1|S2 place            # witness crops on the off render + placement fit
#   bash measure.sh <repo experiments dir> S1|S2 arm <tag> ...    # e14-render-glints.py per rendered arm
# Needs instrument.sh's output in C:/strehl-scratch/sw/gs3c/<S1|S2> and the arms' masters (render.py --keep).
set -euo pipefail
X=$1
WHO=$2
shift 2
E=C:/strehl-scratch/sw/gs3c/$WHO
O=C:/strehl-scratch/sw/gs3c/out
SELF=$(cd "$(dirname "$0")" && pwd)
cd "$X/night-2026-12-07"
. "$SELF/quiet.sh"
case "$WHO" in
S1)
  WARP=C:/strehl-scratch/sw/gs3c/cache/stack-1796268703331-23913/stack-1796268703331-23913-61270763f2a1c311.warpmap.txt
  BASE=$O/s1-off/master.tiff; SEARCH=80
  CROPS=("pronotum 7300 2900" "elytra 4600 2700" "margin 6200 3600" "apex 3000 3300" "head 8200 3100" "tarsus 8000 1700") ;;
S2)
  # the in-focus map the render chose (the sidecar whose strategy is in-focus)
  WARP=$(grep -l "S4-infocus" C:/strehl-scratch/sw/gs3c/cache/stack-1796590004308-2293/*.warpmap.txt | head -1)
  BASE=$O/s2-off/master.tiff; SEARCH=245
  CROPS=("wing 5600 2400" "upper 2000 1200" "abdomen 4500 4800" "right 8000 1800" "thorax 6600 4400" "left 1000 3000") ;;
*) echo "S1 or S2"; exit 2 ;;
esac
echo "warp map $WARP"
case "$1" in
place)
  for c in "${CROPS[@]}"; do
    set -- $c
    t python glints/witness.py "$E" "$BASE" "$WARP" 1 "$1" "$2" "$3" 400 "$SEARCH" > /dev/null || echo "witness $1 failed"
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
