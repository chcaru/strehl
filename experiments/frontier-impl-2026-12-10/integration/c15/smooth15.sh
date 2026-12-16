#!/usr/bin/env bash
# Candidate 15, check 8: scripts/check-smoothness.py, candidate 14's package (B) against candidate 15's with no
# Relief file (N0), the lane's Develop cell: offscreen 1680x1050, --route develop, the default script, a scratch
# copy of the harlequin's run (the helper copies the run; the catalog given is a scratch copy of the owner's).
# Order B B N0 N0 B N0: the first pair is the A/A. ARMS and N0START give a further block (N0 B B N0 from 6). The root's idle line before each run; the run is skipped if
# idle_s < 1800 or wow is not 0. Each run holds the GPU lock (withlock.sh).
set -u
S=/c/strehl-scratch/impl/integration/c15
O=C:/strehl-scratch/impl/integration/c15/smooth
RUN='C:\Users\chris\Pictures\Strehl\strehl-1795373067952-16708-0'
CAT=C:/strehl-scratch/impl/integration/c15/smooth-catalog.json
mkdir -p $S/smooth
cp /c/Users/chris/AppData/Local/Strehl/projects.json $S/smooth-catalog.json
declare -A EXE=([B]=C:/strehl-scratch/impl/integration/c14/package/Strehl.exe [N0]=C:/strehl-scratch/impl/integration/c15/package/Strehl.exe)
n=${N0START:-0}
for arm in ${ARMS:-B B N0 N0 B N0}; do
  line=$(powershell -NoProfile -ExecutionPolicy Bypass -File C:/strehl-scratch/impl/root/idle.ps1 | tr -d '\r')
  echo "$n $arm $line"
  idle=$(echo "$line" | sed -n 's/.*idle_s=\([0-9,]*\).*/\1/p' | tr -d ,)
  wow=$(echo "$line" | sed -n 's/.*wow=\([0-9]*\).*/\1/p')
  if [ "${idle:-0}" -lt 1800 ] || [ "$wow" != "0" ]; then echo "$n $arm not run: machine not quiet"; break; fi
  d=$O/$(printf %02d $n)-$arm
  bash $S/withlock.sh smooth-$n python -I C:/strehl-scratch/impl/wt/integration/scripts/check-smoothness.py run \
    --exe "${EXE[$arm]}" --run "$RUN" --catalog $CAT --route develop --size 1680x1050 --out "$d" > $S/smooth/run-$n-$arm.log 2>&1
  echo "$n $arm exit $?"
  n=$((n + 1))
done
echo DONE
