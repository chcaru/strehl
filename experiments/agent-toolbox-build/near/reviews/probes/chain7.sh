. /g/strehl-work/tb-review-near/env.sh
cd /g/strehl-work/tb-review-near
python -B probes/removals-2.py > out/removals-2.log 2>&1
( unset BENCH_PROGRAM BENCH_HISTORY; python -B main/scripts/test-help.py > out/merged-help.log 2>&1; python -B main/scripts/test-bench-near.py > out/merged-near.log 2>&1 )
pwsh -NoProfile -File /c/strehl-scratch/impl/root/mem.ps1 > out/program.log
python -B $W/experiments/agent-toolbox-build/with-a-program.py >> out/program.log 2>&1
echo "exit $?" >> out/program.log
