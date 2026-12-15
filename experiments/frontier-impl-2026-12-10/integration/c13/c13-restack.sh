#!/usr/bin/env bash
set -u
S=/c/strehl-scratch/impl/integration
P=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
ready() {
  while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 30; done
  while true; do m=$(powershell -NoProfile -Command "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB)"); [ "$m" -ge 35 ] && break; sleep 20; done
  echo "free memory ${m} GB $(date)"
}
run() { ready; python -I $S/restack13.py "$@"; }
run C:/strehl-scratch/impl/integration/c13/package/Strehl.exe $P C:/strehl-scratch/impl/integration/c13x/rs-c13
run C:/strehl-scratch/impl/integration/c13/package/Strehl.exe $P C:/strehl-scratch/impl/integration/c13x/rs-c13-always always
run C:/strehl-scratch/impl/integration/c10/package/Strehl.exe $P C:/strehl-scratch/impl/integration/c13x/rs-c10
echo DONE
