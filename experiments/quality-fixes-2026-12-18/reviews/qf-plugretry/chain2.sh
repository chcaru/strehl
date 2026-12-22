#!/usr/bin/env bash
# After the 20 repeats: mutants, then the F4 test with the review tests, then the full suites.
S=/c/strehl-scratch/impl/qf-review-plugretry
R=/c/strehl-scratch/impl/wt/qf-review-plugretry/experiments/quality-fixes-2026-12-18/reviews/qf-plugretry
until grep -q "^run 20:" $S/logs/repeat20/tally.txt 2>/dev/null || grep -q "quiet flag" $S/logs/repeat20/tally.txt 2>/dev/null; do sleep 5; done
sleep 2
grep -h "FAILED$" $S/logs/repeat20/run-*.txt | sort | uniq -c > $S/logs/repeat20/failures.txt
python -I $R/mutants.py 'C:\strehl-scratch\impl\qf-review-plugretry\lane' 'C:\strehl-scratch\impl\qf-review-plugretry\logs\mutants' > $S/logs/mutants.summary 2>&1
bash $S/install-review.sh lane > /dev/null
bash $S/run-tests.sh lane review-3 review_a_focus_move review_a_clean_stop --nocapture > $S/logs/review-3.summary 2>&1
bash $S/run-tests.sh lane full-lane --skip review_ > $S/logs/full-lane.summary 2>&1
bash $S/run-tests.sh base full-base --skip review_base > $S/logs/full-base.summary 2>&1
echo CHAIN2-DONE > $S/logs/chain2.done
