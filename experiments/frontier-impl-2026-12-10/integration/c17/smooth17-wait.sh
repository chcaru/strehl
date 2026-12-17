#!/usr/bin/env bash
# Candidate 17, check F: wait for the owner to be away (idle.ps1: idle_s >= 300, wow=0; no quiet.flag), then run
# smooth17.py for one cell into a fresh folder. A cell attempt with a discarded or skipped run is kept as evidence
# of the attempt only (not used for timings), and the wait starts again; a complete cell is not run again.
# Nothing starts from 02:20 (the rig session).
#   smooth17-wait.sh <first attempt number> [cell ...]
set -u
S=/c/strehl-scratch/impl/integration/c17
k="$1"; shift
cells="${*:-capture develop}"
for cell in $cells; do
  while true; do
    hm=$(date +%H%M)
    if [ "$hm" -ge 0220 ] && [ "$hm" -lt 0600 ]; then echo "stopped: the rig window ($(date))"; exit 3; fi
    line=$(powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\strehl-scratch\impl\root\idle.ps1' | tr -d '\r')
    s=$(echo "$line" | sed -n 's/.*idle_s=\([0-9,]*\).*/\1/p' | tr -d ,)
    w=$(echo "$line" | sed -n 's/.*wow=\([0-9]*\).*/\1/p')
    if [ ! -e /c/strehl-scratch/impl/locks/quiet.flag ] && [ -n "$s" ] && [ "$s" -ge 300 ] && [ "$w" = 0 ]; then
      echo "attempt $k ($cell) starts: $line"
      python -I C:/strehl-scratch/impl/wt/integration/experiments/frontier-impl-2026-12-10/integration/c17/smooth17.py \
        "C:/strehl-scratch/impl/integration/c17/smooth-$k" "$cell" > "$S/smooth-$k.log" 2>&1
      if grep -qE "discarded|not run" "$S/smooth-$k.log"; then
        echo "attempt $k ($cell) incomplete ($(date)); waiting again"
        k=$((k + 1))
      else
        echo "attempt $k ($cell) complete ($(date))"
        k=$((k + 1))
        break
      fi
    fi
    sleep 60
  done
done
echo "all cells complete"
