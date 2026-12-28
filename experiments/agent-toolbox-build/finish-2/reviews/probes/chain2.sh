B=G:/strehl-work/tb-review-finish2; . $B/env.sh; cd $B
until grep -q DONE chain1.log; do sleep 5; done
room; python -B truer.py > truer.log 2>&1; room; python -B eyes.py > eyes.log 2>&1; python -B maps.py > maps.log 2>&1; python -B race.py > race.log 2>&1; python -B mut.py > mut.log 2>&1; echo ALLDONE >> mut.log
