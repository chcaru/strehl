# bash run.sh script.py [args]: one Python job, guard first, the review worktree
[ -e /c/strehl-scratch/impl/locks/quiet.flag ] && { echo QUIET; exit 9; }
cd /c/strehl-scratch/impl/wt/tb-review-judge
R=G:/strehl-work/tb-review-judge
export BENCH_LOCKS='C:\strehl-scratch\impl\locks' BENCH_PROGRAM=G:/strehl-work/help-run/bin/strehl-main-016109183.exe
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1 BENCH_STORE=$R/store BENCH_HOME=$R/store BENCH_LANE=tb-review-judge LOCALAPPDATA=$R/local APPDATA=$R/local TEMP=$R/tmp TMP=$R/tmp
python -u G:/strehl-work/tb-review-judge/g.py "$@"
