#!/usr/bin/env bash
# The glints lane's per-glint instrument on the green scarab, rebuilt in this lane's scratch
# (commands as experiments/night-2026-12-07/glints.md, "Premise test 1"). Captures read only.
# Each step waits while another lane holds the host-quiet lock (it is heavy work); the caches resume
# where an interrupted run stopped (glint-cache-resume.py).
set -euo pipefail
STACK=D:/StrehlCaptures/stack-1796268703331-23913
E=C:/strehl-scratch/night/gs3/S1
HERE=$(cd "$(dirname "$0")/.." && pwd)
AN=$HERE/../improvement-opportunities-2026-12-05/analysis
AI=$HERE/../opportunities-impl-2026-12-05/analysis
mkdir -p "$E"
cd "$HERE"
. gs3/quiet.sh
cache() { t python gs3/glint-cache-resume.py "$STACK" "$E/index.json" "$1" 1 "$2"; }
[ -f "$E/index.json" ] || t python "$AN/stack-index.py" "$STACK" "$E/index.json"
cache "$E/hl" highlight
cache "$E/base" base
[ -f "$E/glints-allsites.npz" ] || [ -f "$E/glints.npz" ] || t python "$AN/glint-track.py" "$E/hl" "$E/glints.npz"
[ -f "$E/glints-rg.npz" ] || t python "$AN/glint-remeasure.py" "$E/hl" "$E/glints.npz" "$E/glints-rg.npz"
[ -f "$E/glints-allsites.npz" ] || t python glints/merge-rg.py "$E"
[ -f "$E/e14-depth-wide.npz" ] || t python "$AI/e14-glint-depth.py" "$E/hl" "$E/glints.npz" "$E/base" "$E/e14-depth-wide.json" --s0max 25
[ -f "$E/same-metric.npz" ] || t python glints/e14-same-metric.py "$E"
echo "== $(date +%H:%M:%S) done"
