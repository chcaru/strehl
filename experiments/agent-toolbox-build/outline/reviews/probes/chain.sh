. G:/strehl-work/tb-review-outline/probes/env.sh; cd $O/probes
python piece.py | grep pockets; python -u plants.py butterfly 11; python -u plants.py butterfly 12; python -u plants.py scarab 13; python cov.py; python -u mut.py
cd $W; for t in test-bench-outline.py "test-help.py Pages" test-bench-guards.py; do echo == $t; python -B scripts/$t 2>&1 | tail -3; done
for t in finishes shelf studies; do python -B scripts/$t.py --check; done; python -B scripts/bench | wc -l; echo DONE
