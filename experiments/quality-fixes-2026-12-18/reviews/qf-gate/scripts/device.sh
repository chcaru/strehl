#!/bin/bash
# Reviewer qf-review-gate, attack 4: device against CPU, every number, both forms, on more captures and on
# scaled members near and past the gain-blind fit's limit. Queue ticket, gpu.lock, owner away, no quiet flag.
set -u
LOCKS=/c/strehl-scratch/impl/locks
OUT=/c/strehl-scratch/impl/qf-review-gate/out
T=$1
mkdir -p "$OUT"
TICKET="$LOCKS/queue/$(date -u +%Y%m%dT%H%M%SZ)-qf-review-gate.txt"
echo "qf-review-gate device against CPU (decode-bound, minutes)" > "$TICKET"
held=0
release() { if [ $held = 1 ]; then rm -f "$LOCKS/gpu.lock/owner.txt"; rmdir "$LOCKS/gpu.lock"; fi; rm -f "$TICKET"; }
trap release EXIT
while true; do
  oldest=$(ls "$LOCKS/queue" | sort | head -1)
  probe=$(powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\strehl-scratch\impl\root\idle.ps1')
  idle=$(echo "$probe" | sed -E 's/.*idle_s=([0-9,]+).*/\1/' | tr -d ,)
  wow=$(echo "$probe" | sed -E 's/.*wow=([0-9]+).*/\1/')
  if [ ! -e "$LOCKS/quiet.flag" ] && [ "$LOCKS/queue/$oldest" = "$TICKET" ] && [ "${idle:-0}" -ge 300 ] && [ "$wow" = 0 ] \
     && mkdir "$LOCKS/gpu.lock" 2>/dev/null; then
    echo "qf-review-gate device-against-CPU $(date)" > "$LOCKS/gpu.lock/owner.txt"; held=1; break
  fi
  sleep 30
done
echo "lock taken $(date)" | tee -a "$OUT/device-exits.txt"
for v in $(env | grep -o '^STREHL_[A-Z_]*'); do unset "$v"; done
export STREHL_CACHE_DIR='C:\strehl-scratch\impl\qf-review-gate\cache-dev' RAYON_NUM_THREADS=8
export QF_DIRS='C:\strehl-scratch\impl\rig\caps\night11\product\stack-1797591159745-115392;C:\strehl-scratch\impl\rig\caps\night11\F\stack-1797597825205-115392;C:\strehl-scratch\impl\rig\caps\night11\F\stack-1797597860427-115392;C:\strehl-scratch\impl\rig\caps\night11\F\stack-1797597895153-115392;C:\strehl-scratch\impl\rig\caps\night11\F\stack-1797597928963-115392;C:\strehl-scratch\impl\rig\caps\night11\F\stack-1797597961553-115392;C:\strehl-scratch\impl\rig\caps\night11\F\stack-1797597993778-115392;C:\strehl-scratch\impl\rig\caps\night11\F\stack-1797598027199-115392;C:\strehl-scratch\impl\rig\caps\night11\F\stack-1797598058769-115392;C:\strehl-scratch\impl\rig\caps\night11\E-R4\stack-1797598138023-115392;C:\strehl-scratch\impl\rig\caps\night11\E-R4\stack-1797598191793-115392;C:\strehl-scratch\impl\rig\caps\night11\E-R4\stack-1797598221585-115392;C:\strehl-scratch\impl\rig\caps\night11\E-R4\stack-1797598250688-115392;C:\strehl-scratch\impl\rig\caps\night11\E-R4\stack-1797598304227-115392;C:\strehl-scratch\impl\rig\caps\night11\E-R4\stack-1797598333474-115392;C:\strehl-scratch\impl\rig\caps\night11\E-R4\stack-1797598362912-115392;C:\strehl-scratch\impl\rig\caps\night11\E-R4\stack-1797598418202-115392;C:\strehl-scratch\impl\rig\caps\night11\E-R4\stack-1797598447871-115392;C:\strehl-scratch\impl\rig\caps\night11\E-R4\stack-1797598483732-115392;C:\strehl-scratch\impl\rig\caps\night11\E-R4\stack-1797598539138-115392;C:\strehl-scratch\impl\rig\caps\night11\E-R4\stack-1797598568907-115392;C:\strehl-scratch\impl\rig\caps\night11\C2\stack-1797596728526-115392;C:\strehl-scratch\impl\rig\caps\night11\C2\stack-1797596779884-115392;C:\strehl-scratch\impl\rig\caps\night11\C2\stack-1797596831223-115392;C:\strehl-scratch\impl\rig\caps\night11\C2\stack-1797596882586-115392;C:\strehl-scratch\impl\rig\caps\night11\C2\stack-1797596933851-115392;C:\strehl-scratch\impl\rig\caps\night11\C2\stack-1797596984987-115392;C:\strehl-scratch\impl\rig\caps\night11\G-R5-furnace\stack-1797598659047-115392;C:\strehl-scratch\impl\rig\caps\night11\G-R5-furnace\stack-1797598713886-115392;C:\strehl-scratch\impl\rig\caps\night11\G-R5-furnace\stack-1797598769218-115392;C:\strehl-scratch\impl\rig\caps\night11\G-R5-furnace\stack-1797598823234-115392;C:\strehl-scratch\impl\rig\caps\night11\G-R5-furnace\stack-1797598876501-115392;C:\strehl-scratch\impl\rig\caps\night11\G-R5-furnace\stack-1797598930355-115392'
"$T" qf_device_matches_cpu_on_captures --ignored --nocapture > "$OUT/device-captures.txt" 2>&1
echo "device-captures exit $?" | tee -a "$OUT/device-exits.txt"
C='C:\strehl-scratch\impl\rig\caps\night11\C\stack-1797596038605-115392'
g() { local a=$1; printf '%s\\frame-%06d.ARW.straw,%s\\frame-%06d.ARW.straw,%s\\frame-%06d.ARW.straw,%s\\frame-%06d.ARW.straw' "$C" $a "$C" $((a+1)) "$C" $((a+2)) "$C" $((a+3)); }
QR_GROUPS="$(g 5);$(g 29);$(g 49);$(g 33);$(g 37);$(g 53)" QR_GAINS="1,0.98,0.95,0.92,0.9,0.85,1.05,1.1" \
  "$T" qr_device_scaled --ignored --nocapture > "$OUT/device-scaled.txt" 2>&1
echo "device-scaled exit $?" | tee -a "$OUT/device-exits.txt"
echo "released $(date)" | tee -a "$OUT/device-exits.txt"
