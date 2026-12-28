. /g/strehl-work/tb-review-near/env.sh
cd /g/strehl-work/tb-review-near
( unset BENCH_PROGRAM BENCH_HISTORY; python -B main/scripts/bench | wc -l > out/merged.log 2>&1; python -B $W/scripts/bench | wc -l >> out/merged.log
for t in test-help test-bench-near test-bench-guards test-bench-whole; do echo $t; python -B main/scripts/$t.py 2>&1 | tail -4; done >> out/merged.log 2>&1 )
python -B probes/removals-2.py > out/removals-2.log 2>&1
pwsh -NoProfile -File /c/strehl-scratch/impl/root/mem.ps1 > out/program.log
python -B $W/experiments/agent-toolbox-build/with-a-program.py >> out/program.log 2>&1
echo "exit $?" >> out/program.log
