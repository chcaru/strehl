#!/usr/bin/env bash
# Candidate 16: the product master with the packaged engine (GPU fold, default settings), the one witness stack.
# The engine crates are untouched since candidate 15 (no change in strehl-cli, -core, -raw, -gpu, -edit), so the other masters are
# argued from the diff. 35 GB of free memory first; render-gear15 takes the GPU lock and the queue.
set -u
S=/c/strehl-scratch/impl/integration
E=C:/strehl-scratch/impl/integration/c16/package/strehl-cli.exe
P=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
LOG=$S/c16/renders.log
while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 30; done
while true; do
  m=$(powershell -NoProfile -Command "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB)")
  [ "$m" -ge 35 ] && break
  sleep 20
done
echo "   free memory ${m} GB $(date)" >> $LOG
python -I C:/strehl-scratch/impl/wt/integration/experiments/frontier-impl-2026-12-10/integration/c16/render-gear16.py c16-prod $E $P >> $LOG 2>&1
echo "exit $? DONE $(date)" >> $LOG
