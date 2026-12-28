#!/bin/bash
# build.sh <log name> <folder> <cargo args...>: one cargo run in the builders' queue
source /g/strehl-work/tb-review-history-on/env.sh
[ -n "$TGT" ] && export CARGO_TARGET_DIR=$R/$TGT
L=/c/strehl-scratch/impl/locks; log=$R/logs2/$1.txt; dir=$2; shift 2
name=tb-review-history-on
t=$L/buildqueue/$(date +%Y%m%d-%H%M%S)-$name.txt; echo "$name $(date)" > $t
slot=
trap 'rm -f "$t"; [ -n "$slot" ] && rm -f "$slot/owner.txt" && rmdir "$slot"' EXIT
n=0
while [ -z "$slot" ]; do
  if [ ! -e $L/quiet.flag ] && ls $L/buildqueue | sort | head -3 | grep -q "$(basename $t)"; then
    room=$(powershell -NoProfile -ExecutionPolicy Bypass -File C:/strehl-scratch/impl/root/mem.ps1 | sed -n 's/room_gb=\([0-9]*\).*/\1/p')
    if [ "${room:-0}" -ge 20 ]; then
      for s in build build2 build3; do
        [ $s = build3 ] && [ $n -lt 80 ] && continue
        if mkdir $L/$s.lock 2>/dev/null; then slot=$L/$s.lock; echo "$name $(date)" > $slot/owner.txt; break; fi
      done
    fi
  fi
  [ -z "$slot" ] && { n=$((n+1)); [ $n -gt 700 ] && { echo "waited long: gave up"; exit 97; }; sleep 15; }
done
echo "slot $slot after $n waits"
cd "$dir" && cargo "$@" > "$log" 2>&1; code=$?
echo "exit $code"; grep -cE "^ +(Compiling|Checking|Documenting)" "$log"; grep -E "^(error|test result)|FAILED|warning: unused" "$log" | head -20; exit $code
