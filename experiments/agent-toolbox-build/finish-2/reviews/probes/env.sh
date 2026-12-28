export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf-8
export BENCH_STORE=G:/strehl-work/tb-review-finish2/store TEMP=G:/strehl-work/tb-review-finish2/tmp TMP=G:/strehl-work/tb-review-finish2/tmp STREHL_TEST_TMP=G:/strehl-work/tb-review-finish2/tests
export LOCALAPPDATA=G:/strehl-work/tb-review-finish2/local BENCH_AUTHOR=reviewer; unset BENCH_PROGRAM BENCH_LOCKS BENCH_HISTORY
room(){ for i in $(seq 60); do r=$(powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\strehl-scratch\impl\root\mem.ps1' | sed -n 's/.*room_gb=\([0-9]*\).*available_gb=\([0-9]*\).*/\1 \2/p'); set -- $r; [ "$1" -ge 12 ] && [ "$2" -ge 12 ] && return 0; sleep 20; done; echo NO ROOM; return 1; }
