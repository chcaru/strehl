#!/usr/bin/env bash
# Item 4 (GR1) and the GH2 ring measurement: later renders on the in-focus map.
# Scarab: restoration off, guard (default), carry; highlight fusion off (for GH2's ring).
# Wing: keep its map, then guard and carry.
set -e
A="$(dirname "$0")"
CLI=C:/strehl-scratch/next/bin/cli-r.exe
python "$A/run.py" r-off scarab later "$CLI" STREHL_OPTICAL_RESTORE=off
python "$A/run.py" r-guard scarab later "$CLI"
python "$A/run.py" r-carry scarab later "$CLI" STREHL_RESTORE_GLINTS=carry
python "$A/run.py" r-hf-off scarab later "$CLI" STREHL_HIGHLIGHT_FUSION=off
python "$A/run.py" w-keep wing keep "$CLI"
python "$A/run.py" w-off wing later "$CLI" STREHL_OPTICAL_RESTORE=off
python "$A/run.py" w-carry wing later "$CLI" STREHL_RESTORE_GLINTS=carry
