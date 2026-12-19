#!/bin/sh
# Runs each line of a queue file through render.py, one at a time; a refused or failed render is logged, not retried.
cd "$(dirname "$0")"
while read -r tag exe cap rest; do
  [ -z "$tag" ] && continue
  python -I render.py "$tag" "$exe" "$cap" $rest
  echo "$tag exit $?"
done < "$1"
