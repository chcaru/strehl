B=G:/strehl-work/tb-review-finish2; . $B/env.sh; cd $B
until grep -q ALLDONE mut.log; do sleep 5; done
room; python -B truer2.py > truer2.log 2>&1; room; python -B pieces.py > pieces.log 2>&1
cd C:/strehl-scratch/impl/wt/tb-review-finish2; python -B scripts/test-bench-remake.py > $B/set.log 2>&1; for t in finishes shelf studies; do python -B scripts/$t.py --check; done > $B/checks.log 2>&1; python -B scripts/test-help.py > $B/help.log 2>&1; python -B scripts/bench | wc -l >> $B/checks.log; echo ALLDONE >> $B/checks.log
