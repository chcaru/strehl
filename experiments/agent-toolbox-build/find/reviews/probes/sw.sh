cd /c/strehl-scratch/impl/wt/tb-review-find2; export WAIT=5000; S=G:/strehl-work/tb-review-find2/scratch
echo "--- the switch as it comes"; LOG_ON=1 bash $S/go.sh scripts/test-help.py 2>&1 | grep -E "^(FAIL|ERROR|Ran|OK|FAILED|AssertionError)" | cut -c1-300
echo "--- BENCH_ASKED_LOG=off"; bash $S/go.sh scripts/test-help.py Asking 2>&1 | grep -E "^(FAIL|ERROR|Ran|OK|FAILED|AssertionError)" | cut -c1-300
