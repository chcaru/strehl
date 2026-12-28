. /g/strehl-work/tb-review-near/env.sh; cd $S/probes
python -B bytes.py > $S/out/bytes.log 2>&1; echo "exit $?" >> $S/out/bytes.log
python -B radius.py > $S/out/radius.log 2>&1; echo "exit $?" >> $S/out/radius.log
