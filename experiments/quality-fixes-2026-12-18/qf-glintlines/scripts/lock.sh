# source me: takes the builders' lock once there is room, sets the environment; $1 = what for
LOCKS=/c/strehl-scratch/impl/locks; L=; first() { powershell -NoProfile -ExecutionPolicy Bypass -File C:/strehl-scratch/impl/root/mem.ps1 | tr -d '\r' | grep -o 'room_gb=[0-9]*' | cut -d= -f2; }   # two slots, 20 GB of room first
room() { free=$(powershell -NoProfile -Command '[int]((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory/1MB)' | tr -d '\r'); [ "$free" -ge ${1:-18} ]; }
while [ -z "$L" ]; do free=$(first); if [ "${free:-0}" -ge 20 ] && [ ! -e $LOCKS/quiet.flag ]; then for s in build build2; do mkdir $LOCKS/$s.lock 2>/dev/null && L=$LOCKS/$s.lock && break; done; fi; [ -n "$L" ] || sleep 3; done
trap 'rm -rf $L' EXIT; echo "qf-glintlines $1 pid $$ $(date '+%F %T')" > $L/owner.txt; echo "lock taken $(date +%T), commit free $free GB"
S=G:/strehl-work/qf-glintlines; export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 LOCALAPPDATA=$S/local TEMP=$S/tmp TMP=$S/tmp CARGO_INCREMENTAL=0 CARGO_TARGET_DIR=$S/target STREHL_CAPTURES=$S/none STREHL_FOURSHOT_CAPTURES=$S/none PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
W=/c/strehl-scratch/impl/wt/qf-glintlines
