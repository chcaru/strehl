# source me: takes the builders' lock once there is room, sets the environment; $1 = what for
L=/c/strehl-scratch/impl/locks/build.lock
room() { free=$(powershell -NoProfile -Command '[int]((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory/1MB)' | tr -d '\r'); [ "$free" -ge ${1:-18} ]; }
while :; do room 19 && [ ! -e /c/strehl-scratch/impl/locks/quiet.flag ] && mkdir $L 2>/dev/null && break; sleep 2; done
trap 'rm -rf $L' EXIT; echo "qf-glintlines $1 pid $$ $(date '+%F %T')" > $L/owner.txt; echo "lock taken $(date +%T), commit free $free GB"
S=G:/strehl-work/qf-glintlines; export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 LOCALAPPDATA=$S/local TEMP=$S/tmp TMP=$S/tmp CARGO_INCREMENTAL=0 CARGO_TARGET_DIR=$S/target STREHL_CAPTURES=$S/none STREHL_FOURSHOT_CAPTURES=$S/none PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
W=/c/strehl-scratch/impl/wt/qf-glintlines
