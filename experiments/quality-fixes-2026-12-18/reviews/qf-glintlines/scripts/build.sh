#!/bin/bash
# build.sh LOG -- cargo args ; waits for commit room, then the builders' lock
L=C:/strehl-scratch/impl/locks/build.lock; LOG=$1; shift 2; G=G:/strehl-work/qf-review-glintlines
free() { python -c "import ctypes
class M(ctypes.Structure): _fields_=[('l',ctypes.c_ulong),('m',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in 'abcdefg']
m=M(); m.l=ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); print(m.d>>30)"; }
while :; do
  while [ "$(free)" -lt 18 ]; do sleep 20; done
  mkdir "$L" 2>/dev/null || { sleep 2; continue; }
  [ "$(free)" -ge 18 ] && break; rmdir "$L"; sleep 20
done
echo "qf-review-glintlines pid $$ $(date '+%F %T')" > "$L/owner.txt"
trap 'rm -f "$L/owner.txt"; rmdir "$L"' EXIT
export LOCALAPPDATA=$G/local TEMP=$G/temp TMP=$G/temp CARGO_INCREMENTAL=0 CARGO_TARGET_DIR=$G/target PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH" STREHL_CAPTURES=$G/no-such STREHL_FOURSHOT_CAPTURES=$G/no-such
cd ${SRC:-C:/strehl-scratch/impl/wt/qf-review-glintlines}
cargo "$@" > "$LOG" 2>&1; echo "EXIT $?" >> "$LOG"
