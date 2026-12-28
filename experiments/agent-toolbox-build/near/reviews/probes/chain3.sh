. /g/strehl-work/tb-review-near/env.sh; cd $S/probes
until [ -s $S/out/over.log ]; do sleep 3; done; sleep 5
python -B rank2.py 0 > $S/out/rank2-0.log 2>&1; echo "exit $?" >> $S/out/rank2-0.log
