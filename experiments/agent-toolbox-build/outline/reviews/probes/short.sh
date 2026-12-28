. G:/strehl-work/tb-review-outline/probes/env.sh; cd $O/probes; mkdir -p ../out
for a in "scarab master" "beetle master" "scarab finished"; do python -u run1.py $a 2.5 2>&1 | tail -2; done; echo RUNS
