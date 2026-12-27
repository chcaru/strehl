#!/bin/bash
# The Python sets on main, without a program. Prints one line a set.
cd /c/strehl-scratch/impl/wt/tb-review-arms || exit 2
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4
unset BENCH_PROGRAM BENCH_STORE BENCH_HISTORY BENCH_SHELF
OUT=/g/strehl-work/tb-review-arms/out/pysets
mkdir -p "$OUT"
echo "head $(git rev-parse --short HEAD) at $(date +%H:%M)"
for t in test-bench.py test-bench-finish.py test-bench-lost.py test-bench-measure.py test-bench-compose.py test-bench-p1.py test-bench-m1.py test-shelf.py test-studies.py test-bench-guards.py test-bench-gaps.py test-bench-remake.py test-bench-whole.py test-bench-judge.py test-bench-arms.py; do
  python -B scripts/$t > "$OUT/$t.txt" 2>&1
  code=$?
  echo "$t: exit $code: $(grep -E '^Ran |^OK|^FAILED' "$OUT/$t.txt" | tr '\n' ' ' | cut -c1-100)"
done
python -B scripts/test-help.py Pages > "$OUT/test-help-pages.txt" 2>&1
echo "test-help Pages: exit $?: $(grep -E '^Ran |^OK|^FAILED' "$OUT/test-help-pages.txt" | tr '\n' ' ' | cut -c1-100)"
python scripts/shelf.py --check 2>&1 | tail -1
python scripts/studies.py --check 2>&1 | tail -1
python scripts/finishes.py --check 2>&1 | tail -1
python -I experiments/agent-toolbox-4/final/check.py . > "$OUT/design-check.txt" 2>&1
echo "design check exit $?"
echo "first screen: $(python scripts/bench 2>/dev/null | wc -l)"
echo "done at $(date +%H:%M)"
