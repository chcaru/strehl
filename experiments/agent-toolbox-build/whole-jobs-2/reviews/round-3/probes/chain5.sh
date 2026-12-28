. /g/strehl-work/tb-review-wholejobs3/env.sh; cd $G/probes; O=$G/out
M3=$G/main3
export BENCH_PROGRAM='G:\strehl-work\help-run\bin\strehl-main-c36fa4aae.exe' BENCH_HISTORY='G:\strehl-work\help-run\bin\strehl-history-main-c36fa4aae.exe' BENCH_STORE='G:\strehl-work\tb-review-wholejobs3\store' BENCH_LOCKS='C:\strehl-scratch\impl\locks' BENCH_LANE=tb-review-wholejobs3
O=$G/out; until [ -f $O/chain4.done ]; do sleep 5; done
echo $$ > $O/chain5.pid
export PLANT_FREE=9 PYTHONPATH='G:\strehl-work\tb-review-wholejobs3\probes\squeeze'
for s in m1 p1; do for t in main:$M3 lane:$W; do python slow9.py ${t#*:}/scripts/test-bench-$s.py > $O/slow-${t%%:*}-$s.txt 2>&1; done; done
echo done > $O/chain5.done
