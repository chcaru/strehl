#!/bin/bash
# Traced desktop runs (check-smoothness.py, offscreen) under the GPU lock, taken through the queue and held for the
# whole list. usage: smooth_arms.sh <out dir> <list file>; each list line: <name> <exe> <fixture> <size> [script|-]
# [STREHL_X=Y ...]. Before each run: idle >= 10 min and no Wow.exe, else it stops. Releases the lock at the end.
OUT=$1; LIST=$2
LOCKS=/c/strehl-scratch/impl/locks
T=$LOCKS/queue/$(date +%Y%m%d%H%M%S)-accept.txt
echo "accept smoothness" > $T
while true; do
  older=$(find $LOCKS/queue -name '*.txt' -mmin -20 | sort | awk -v me="$T" '$0 < me' | head -1)
  if [ -z "$older" ] && mkdir $LOCKS/gpu.lock 2>/dev/null; then break; fi
  sleep 10
done
rm -f $T
echo "accept smoothness $(date '+%F %T')" > $LOCKS/gpu.lock/owner.txt
trap 'rm -rf $LOCKS/gpu.lock' EXIT
cd /c/strehl-scratch/impl/wt/accept
mkdir -p "$OUT"
while read -r name exe fixture size script envs; do
  [ -z "$name" ] && continue
  python -c "
import ctypes,psutil,sys
class L(ctypes.Structure): _fields_=[('cbSize',ctypes.c_uint),('dwTime',ctypes.c_uint)]
l=L(); l.cbSize=ctypes.sizeof(l); ctypes.windll.user32.GetLastInputInfo(ctypes.byref(l))
idle=(ctypes.windll.kernel32.GetTickCount()-l.dwTime)/1000
wow=any((p.info['name'] or '').lower()=='wow.exe' for p in psutil.process_iter(['name']))
sys.exit(1 if idle<600 or wow else 0)" || { echo "STOP before $name: PC in use"; exit 3; }
  args=()
  [ "$script" != "-" ] && args+=(--script "$script")
  for e in $envs; do args+=(--env "$e"); done
  python -I scripts/check-smoothness.py run --exe "$exe" --out "$OUT/$name" --capture-fixture "$fixture" --size "$size" "${args[@]}" > "$OUT/$name.out" 2>&1
  echo "$name exit $?"
done < "$LIST"
