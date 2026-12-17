#!/usr/bin/env bash
# Candidate 18, part 2: c15/withlock.sh without its wait on quiet.flag. The root set quiet.flag at 14:42 on
# 2026-12-17 for this run alone ("candidate 18 part 2 smoothness timing"), so this run takes the GPU lock through
# the queue as before but does not wait for the flag it was given. Nothing else differs.
#   withlock18.sh <label> <command...>
set -u
label="$1"; shift
L=/c/strehl-scratch/impl/locks
mkdir -p "$L/queue"
t="$L/queue/$(date +%Y%m%d%H%M%S)-integrate.txt"
echo "integrate $label" > "$t"
held=0
cleanup() { rm -f "$t"; if [ "$held" = 1 ]; then rm -rf "$L/gpu.lock"; fi; }
trap cleanup EXIT
while true; do
  older=0; now=$(date +%s)
  for q in "$L"/queue/*.txt; do
    [ -e "$q" ] || continue; [ "$q" = "$t" ] && continue
    age=$(( now - $(stat -c %Y "$q") )); [ "$age" -gt 1200 ] && continue
    [[ "$(basename "$q")" < "$(basename "$t")" ]] && older=1
  done
  if [ "$older" = 0 ] && mkdir "$L/gpu.lock" 2>/dev/null; then
    held=1; echo "integrate $label $(date '+%Y-%m-%d %H:%M:%S')" > "$L/gpu.lock/owner.txt"; rm -f "$t"; break
  fi
  sleep 30
done
echo "lock taken $label $(date)"
"$@"
rc=$?
echo "lock released $label $(date) exit $rc"
exit $rc
