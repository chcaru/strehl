#!/usr/bin/env bash
# Candidate 15: the product master with the packaged engine (GPU fold, default settings), the one witness stack.
# The engine crates are untouched since candidate 14 (strehl-cli only develop_cmd.rs), so the other masters are
# argued from the diff. 35 GB of free memory first; render-gear15 takes the GPU lock and the queue.
set -u
S=/c/strehl-scratch/impl/integration
E=C:/strehl-scratch/impl/integration/c15/package/strehl-cli.exe
P=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
LOG=$S/c15/renders.log
while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 30; done
while true; do
  m=$(powershell -NoProfile -Command "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB)")
  [ "$m" -ge 35 ] && break
  sleep 20
done
echo "   free memory ${m} GB $(date)" >> $LOG
python -I $S/c15/render-gear15.py c15-prod $E $P >> $LOG 2>&1
echo "exit $? DONE $(date)" >> $LOG
