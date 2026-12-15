#!/usr/bin/env bash
# Candidate 13: masters with the packaged engine (GPU fold), then the off-value renders against candidate 10:
# STREHL_RESTORE_SAY_WHY=off on B7 with a fresh cache (not restored: the report lines), both builds.
# One render at a time; 35 GB of free memory before each; render-gear takes the GPU lock per render.
set -u
S=/c/strehl-scratch/impl/integration
E=C:/strehl-scratch/impl/integration/c13/package/strehl-cli.exe
E10=C:/strehl-scratch/impl/integration/c10/package/strehl-cli.exe
P=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
E1=D:/StrehlCaptures/stack-1796817766087-6379
A1=C:/strehl-scratch/impl/rig/caps/night5/stack-1797245186087-52011
SON=C:/strehl-scratch/impl/rig/caps/night5/stack-1797247975739-52011
B7=C:/strehl-scratch/impl/rig/caps/stack-1796952883206-8919
LOG=$S/c13/renders.log
sed "s|SCR = pathlib.Path('C:/strehl-scratch/impl/integration/c2')|SCR = pathlib.Path('C:/strehl-scratch/impl/integration/c13chk')|" $S/render-gear.py > $S/render-gear13.py
ready() {
  while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 30; done
  while true; do
    m=$(powershell -NoProfile -Command "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB)")
    [ "$m" -ge 35 ] && break
    sleep 20
  done
  echo "   free memory ${m} GB $(date)" >> $LOG
}
py() { ready; python -I $S/render-gear13.py "$@" >> $LOG 2>&1; }
py c13-prod $E $P
py c13-prod-witness $E $P STREHL_PIXEL_SHIFT_OFFSETS=witness
py c13-e1 $E $E1
py c13-a1 $E $A1
py c13-son $E $SON
py c13-b7 $E $B7
py c13-b7-saywhy-off $E $B7 STREHL_RESTORE_SAY_WHY=off
py c10-b7 $E10 $B7
echo "DONE $(date)" >> $LOG
