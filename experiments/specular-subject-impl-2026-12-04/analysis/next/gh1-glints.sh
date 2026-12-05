#!/usr/bin/env bash
# Next work item 1: is GH1's placement rise the instrument (glints in the check's tiles)?
# One closing render keeps the in-focus map; then four later renders with the placement
# check: GH1 off / on, glints kept / excluded from the check's tiles.
set -e
A="$(dirname "$0")"
CLI=C:/strehl-scratch/next/bin/cli-g.exe
python "$A/run.py" g-keep scarab keep "$CLI"
for gh in refuse fallback; do
  for gl in keep exclude; do
    python "$A/run.py" "g-$gh-$gl" scarab later "$CLI" STREHL_HIGHLIGHT_SHIFT=$gh \
      STREHL_PLACEMENT_CHECK=on STREHL_PLACEMENT_CHECK_GLINTS=$gl
  done
done
