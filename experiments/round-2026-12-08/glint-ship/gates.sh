#!/usr/bin/env bash
# glint-ship lane: gs3b's gates for one arm against its capture's off render (after
# experiments/software-round-2026-12-07/gs3c/gates.sh; both rendered by render.py --keep --dump into
# C:/strehl-scratch/sw/glint-ship/out).
#   bash gates.sh <off tag> <arm tag>
# pasted.py (10x and 4x), identity.py, srgb-identity.py, fine-display.py at the off render's tone
# white (the old gate, for reference), region-stats.py (linear; GS5 detail), negatives.py.
set -u
R=$(cd "$(dirname "$0")/../../software-round-2026-12-07" && pwd)
O=C:/strehl-scratch/sw/glint-ship/out
OFF=$1; ARM=$2
echo "== gates $ARM over $OFF"
echo "-- pasted 10x"; python "$R/review/pasted.py" "$O/$OFF/master.tiff" "$O/$ARM/master.tiff" 10 0.02 3
echo "-- pasted 4x"; python "$R/review/pasted.py" "$O/$OFF/master.tiff" "$O/$ARM/master.tiff" 4 0.02 3
echo "-- identity"; python "$R/gs3b/identity.py" "$O/$OFF/master.tiff" "$O/$ARM/master.tiff" "$O/$ARM/glint"
echo "-- srgb identity"; python "$R/gs3b/srgb-identity.py" "$O/$OFF/result.tiff" "$O/$ARM/result.tiff" "$O/$ARM/glint"
echo "-- fine display"; python "$R/gs3b/fine-display.py" "$O/$OFF/master.tiff" "$O/$ARM/master.tiff" "$O/$ARM/glint" "$O/$OFF/log.txt"
echo "-- region stats (linear)"; python "$R/review/region-stats.py" "$O/$OFF/master.tiff" "$O/$ARM/master.tiff" "$O/$ARM/glint"
echo "-- negatives"; python "$R/gs3b/negatives.py" "$O/$OFF/master.tiff" "$O/$ARM/master.tiff"
grep -h "tone  *:" "$O/$OFF/log.txt" "$O/$ARM/log.txt"
grep -h "glint layer" "$O/$ARM/log.txt"
