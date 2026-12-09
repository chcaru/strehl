#!/bin/bash
# Highlights lane: render a list of arms in turn through render.py (each holds render.lock for itself).
#   H_CLI=<strehl.exe> bash batch.sh <suffix> <tag:capture> ... [-- KEY=VALUE ...]
# Each tag renders as <tag>-<suffix> with --master; KEY=VALUE after -- go to every render.
here=$(dirname "$0")
suffix=$1; shift
arms=(); envs=()
while [ $# -gt 0 ]; do
  if [ "$1" = "--" ]; then shift; envs=("$@"); break; fi
  arms+=("$1"); shift
done
for a in "${arms[@]}"; do
  tag=${a%%:*}; cap=${a#*:}
  python "$here/render.py" "$tag-$suffix" "$cap" --master "${envs[@]}"
done
