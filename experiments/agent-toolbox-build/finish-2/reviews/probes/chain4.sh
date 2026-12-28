B=G:/strehl-work/tb-review-finish2; . $B/env.sh; cd $B
until grep -q ALLDONE checks.log 2>/dev/null; do sleep 5; done
python -B eyes-far.py > eyes-far.log 2>&1; python -B mut-b.py > mut-b.log 2>&1; echo ALLDONE >> mut-b.log
