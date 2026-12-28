#!/bin/bash
# q.sh <build|card> <log> <command...>: one run through a queue
. /g/strehl-work/tb-review-engine-recipe/env.sh
K=$1; LOG=$S/$2; shift 2
if [ $K = build ]; then Q=$L/buildqueue; SLOTS="build build2 build3"; NEED=20; else Q=$L/queue; SLOTS="gpu gpu2"; NEED=14; fi
T=$Q/$(date +%Y%m%d-%H%M%S)-$ME.txt; echo "$ME $(date)" > "$T"; SLOT=
trap '[ -n "$SLOT" ] && rm -f "$SLOT/owner.txt" && rmdir "$SLOT"; rm -f "$T"' EXIT
while :; do
  if [ ! -e $L/quiet.flag ] && ls $Q | sort | head -3 | grep -q "$(basename "$T")"; then
    m=$(powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\strehl-scratch\impl\root\mem.ps1' | tr -d '\r')
    room=$(echo "$m" | sed -n 's/.*room_gb=\([0-9]*\).*/\1/p'); av=$(echo "$m" | sed -n 's/.*available_gb=\([0-9]*\).*/\1/p')
    if [ "${room:-0}" -ge $NEED ] && [ "${av:-0}" -ge 14 ]; then
      for s in $SLOTS; do if mkdir $L/$s.lock 2>/dev/null; then SLOT=$L/$s.lock; echo "$ME $(date)" > $SLOT/owner.txt; break; fi; done
      [ -n "$SLOT" ] && break
    fi
  fi
  sleep 8
done
cd $W
echo "start: $*" > "$LOG"
"$@" >> "$LOG" 2>&1; rc=$?
echo "exit $rc" >> "$LOG"; exit $rc
