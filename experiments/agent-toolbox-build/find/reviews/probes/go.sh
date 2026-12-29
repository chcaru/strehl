#!/bin/bash
# The one way every Python of this review starts. Waits for room (8 GB under a flag, 8 without for light work),
# then runs ONE guarded job with folders of its own.  Usage: bash go.sh <python script> [args...]
W=G:/strehl-work/tb-review-find2
LOCK=$W/scratch/one-job
export LOCALAPPDATA=$W/local APPDATA=$W/local TEMP=$W/tmp TMP=$W/tmp
export BENCH_STORE=${MY_STORE-$W/store} BENCH_LOCKS=C:/strehl-scratch/impl/locks
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 PYTHONIOENCODING=utf-8
export BENCH_ASKED_LOG=${BENCH_ASKED_LOG-off}
[ -n "$MY_STORE_UNSET" ] && unset BENCH_STORE
[ -n "$LOG_ON" ] && unset BENCH_ASKED_LOG
NEED=${NEED:-8}
t=0
while :; do
  room=$(/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'C:\strehl-scratch\impl\root\mem.ps1' | sed -n 's/.*room_gb=\([0-9]*\).*/\1/p')
  flag=no; [ -e /c/strehl-scratch/impl/locks/quiet.flag ] && flag=yes
  ok=yes
  [ "${room:-0}" -ge "$NEED" ] || ok=no
  [ -n "$PROG" ] && [ $flag = yes ] && ok=no
  if [ $ok = yes ] && mkdir "$LOCK" 2>/dev/null; then break; fi
  [ $t -ge ${WAIT:-540} ] && { echo "go.sh: did not start: room=$room flag=$flag"; exit 75; }
  sleep 10; t=$((t+10))
done
trap 'rmdir "$LOCK"' EXIT
python -B $W/scratch/g.py --gb ${GB:-2.5} "$@"
