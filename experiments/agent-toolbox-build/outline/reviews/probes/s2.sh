. G:/strehl-work/tb-review-outline/probes/env.sh; cd $O/probes
python -B -u mut-short.py; for a in "butterfly 11" "butterfly 12" "scarab 13"; do echo "== $a"; python -B -u plants.py $a 2>&1 | tail -12 | cut -c1-400; done; for n in green-scarab-a2; do :; done
cd C:/strehl-scratch/impl/wt/tb-review-outline; for f in finishes shelf studies; do echo "== $f"; python -B scripts/$f.py --check 2>&1 | tail -2; done; echo ALLDONE
