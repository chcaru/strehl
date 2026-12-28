. /g/strehl-work/tb-review-near/env.sh; cd $S/probes
python -B away.py count $S/out/away-answers.json > $S/out/away-count.log 2>&1
python -B rank.py > $S/out/rank.log 2>&1; echo "exit $?" >> $S/out/rank.log
python -B through2.py > $S/out/through2.log 2>&1; echo "exit $?" >> $S/out/through2.log
python -B harm.py > $S/out/harm.log 2>&1; echo "exit $?" >> $S/out/harm.log
python -B over.py dragonfly > $S/out/over.log 2>&1
