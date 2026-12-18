#!/bin/bash
# Lane qf-gate, control 6: qf_device_matches_cpu_on_captures (device against CPU, every group, both forms) on
# night 11's set C (8 s and 1 s) and the butterfly. Under a queue ticket and gpu.lock, with the owner away
# (idle_s >= 300, wow=0) and no quiet flag; inputs read only; a private cache.
set -u
LOCKS=/c/strehl-scratch/impl/locks
OUT=/c/strehl-scratch/impl/qf-gate/devcap
mkdir -p "$OUT"
TICKET="$LOCKS/queue/$(date -u +%Y%m%dT%H%M%SZ)-qf-gate.txt"
echo "qf-gate device against CPU on three captures (decode-bound, minutes)" > "$TICKET"
release() { rm -f "$LOCKS/gpu.lock/owner.txt"; rmdir "$LOCKS/gpu.lock" 2>/dev/null; rm -f "$TICKET"; }
held=0
while true; do
  oldest=$(ls "$LOCKS/queue" | sort | head -1)
  probe=$(powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\strehl-scratch\impl\root\idle.ps1')
  idle=$(echo "$probe" | sed -E 's/.*idle_s=([0-9,]+).*/\1/' | tr -d ,)
  wow=$(echo "$probe" | sed -E 's/.*wow=([0-9]+).*/\1/')
  if [ ! -e "$LOCKS/quiet.flag" ] && [ "$LOCKS/queue/$oldest" = "$TICKET" ] && [ "${idle:-0}" -ge 300 ] && [ "$wow" = 0 ] \
     && mkdir "$LOCKS/gpu.lock" 2>/dev/null; then
    echo "qf-gate device-against-CPU captures $(date)" > "$LOCKS/gpu.lock/owner.txt"; held=1; break
  fi
  sleep 30
done
trap release EXIT
echo "lock taken $(date)"
for v in $(env | grep -o '^STREHL_[A-Z_]*'); do unset "$v"; done
export STREHL_CACHE_DIR='C:\strehl-scratch\impl\qf-gate\cache-devcap' RAYON_NUM_THREADS=8
export QF_DIRS='C:\strehl-scratch\impl\rig\caps\night11\C\stack-1797596038605-115392;C:\strehl-scratch\impl\rig\caps\night11\C\stack-1797596621248-115392;D:\StrehlCaptures\stack-1796648455445-2293'
/c/strehl-scratch/impl/qf-gate/bin/strehl-cli-tests-release.exe qf_device_matches_cpu_on_captures --ignored --nocapture > "$OUT/devcap.txt" 2>&1
echo "devcap exit $?" | tee -a "$OUT/devcap.txt"
echo "released $(date)"
