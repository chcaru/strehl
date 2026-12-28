export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1
O=G:/strehl-work/tb-review-outline; mkdir -p $O/{local,tmp,store}
export BENCH_STORE=$O/store TEMP=$O/tmp TMP=$O/tmp STREHL_TEST_TMP=$O/tmp LOCALAPPDATA=$O/local BENCH_AUTHOR=tb-review-outline
unset BENCH_PROGRAM BENCH_LOCKS
W=C:/strehl-scratch/impl/wt/tb-review-outline
