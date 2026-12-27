# Do the gaps set and the arms set see the breadth rule? Changed in the copy and put back.
cd /g/strehl-work/tb-review-arms/tree; P=scripts/bench/price.py; cp $P ../tmp/price.keep
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4; unset BENCH_PROGRAM BENCH_STORE BENCH_LOCKS BENCH_HOME BENCH_HISTORY
for n in 2 1 4 9; do sed "s/np.ones((2, 2), np.uint8)/np.ones(($n, $n), np.uint8)/" ../tmp/price.keep > $P
echo "opened by $n x $n: $(python -B scripts/test-bench-gaps.py 2>&1 | grep -E '^FAIL|^ERROR|^Ran|^OK' | tr '\n' ' ' | cut -c1-200)"; done; cp ../tmp/price.keep $P; diff -q $P /c/strehl-scratch/impl/wt/tb-review-arms/$P && echo restored
