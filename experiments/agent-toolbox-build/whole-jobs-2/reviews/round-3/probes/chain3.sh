. /g/strehl-work/tb-review-wholejobs3/env.sh; cd $G/probes; O=$G/out
until [ -f $O/chain.done ]; do sleep 5; done
echo $$ > $O/chain3.pid
M3=$G/main3
for t in lane:$W main:$M3; do n=${t%%:*}; d=${t#*:}
 for free in 9 11; do PLANT_FREE=$free PYTHONPATH='G:\strehl-work\tb-review-wholejobs3\probes\squeeze' python -B $d/scripts/test-bench-guards.py > $O/sq-$n-guards-$free.txt 2>&1; done
 PLANT_SLOW=10 PYTHONPATH='G:\strehl-work\tb-review-wholejobs3\probes\squeeze' python -B $d/scripts/test-bench-p1.py -v -k test_a_child_is_told > $O/sq-$n-p1-slow.txt 2>&1
done
export BENCH_PROGRAM='G:\strehl-work\help-run\bin\strehl-main-c36fa4aae.exe' BENCH_HISTORY='G:\strehl-work\help-run\bin\strehl-history-main-c36fa4aae.exe' BENCH_STORE='G:\strehl-work\tb-review-wholejobs3\store' BENCH_LOCKS='C:\strehl-scratch\impl\locks' BENCH_LANE=tb-review-wholejobs3
for t in lane:$W main:$M3; do n=${t%%:*}; d=${t#*:}
 for s in m1 p1; do PLANT_FREE=9 PYTHONPATH='G:\strehl-work\tb-review-wholejobs3\probes\squeeze' timeout 900 python -B $d/scripts/test-bench-$s.py > $O/sq-$n-$s-9.txt 2>&1; echo "exit $?" >> $O/sq-$n-$s-9.txt; done
done
(cd $W && python experiments/agent-toolbox-build/with-a-program.py) > $O/with.txt 2>&1
echo done > $O/chain3.done
