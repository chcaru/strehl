. /g/strehl-work/tb-review-wholejobs3/env.sh; cd $G/probes; O=$G/out
M3=$G/main3
export BENCH_PROGRAM='G:\strehl-work\help-run\bin\strehl-main-c36fa4aae.exe' BENCH_HISTORY='G:\strehl-work\help-run\bin\strehl-history-main-c36fa4aae.exe' BENCH_STORE='G:\strehl-work\tb-review-wholejobs3\store' BENCH_LOCKS='C:\strehl-scratch\impl\locks' BENCH_LANE=tb-review-wholejobs3
cd $G/probes; O=$G/out
until [ -f $O/chain3.done ]; do sleep 5; done
echo $$ > $O/chain4.pid
python -B $W/scripts/test-history-file.py > $O/set-history-file-with.txt 2>&1
for g in 2.5 1.5; do python limited.py $g $W/scripts/test-bench-m1.py > $O/lim-lane-m1-$g.txt 2>&1; done
python limited.py 1.5 $W/scripts/test-bench-p1.py > $O/lim-lane-p1-1.5.txt 2>&1
python limited.py 1.5 $M3/scripts/test-bench-m1.py > $O/lim-main-m1-1.5.txt 2>&1
python limited.py 1.5 $M3/scripts/test-bench-p1.py > $O/lim-main-p1-1.5.txt 2>&1
python limited.py .3 $W/scripts/test-bench-guards.py > $O/lim-lane-guards.txt 2>&1
echo done > $O/chain4.done
