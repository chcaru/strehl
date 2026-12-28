. /g/strehl-work/tb-review-near/env.sh; cd $S/probes
until grep -q "^exit" $S/out/through1.log; do sleep 3; done
python -B through2.py > $S/out/through2.log 2>&1; echo "exit $?" >> $S/out/through2.log
python -B $W/experiments/agent-toolbox-build/find/ask.py --misses questions.txt > $S/out/ask.log 2>&1
python -B away.py deck > $S/out/away.log 2>&1; echo "exit $?" >> $S/out/away.log
python -B $W/scripts/bench > $S/out/first.txt 2>&1; for p in fold lost through judge; do python -B $W/scripts/bench $p > $S/out/page-$p.txt 2>&1; done
python -B removals.py > $S/out/removals.log 2>&1
