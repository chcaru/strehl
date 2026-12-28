. /g/strehl-work/tb-review-wholejobs3/env.sh; cd $G/probes; O=$G/out; mkdir -p $O; echo $$ > $O/chain.pid
python -u removals.py > $O/removals.txt 2>&1
for k in 1 2 3; do python loaded.py $O/loaded-$k.txt > $O/load-$k.txt 2>&1; done
python -B $W/scripts/test-bench-whole.py > $O/calm.txt 2>&1
for s in guards env given compose p1 m1 arms finish gaps judge lost masters measure outline remake replay rule; do [ -f $W/scripts/test-bench-$s.py ] && python -B $W/scripts/test-bench-$s.py > $O/set-$s.txt 2>&1; done
for s in help shelf studies bench history history-file; do [ -f $W/scripts/test-$s.py ] && python -B $W/scripts/test-$s.py > $O/set-$s.txt 2>&1; done
echo done > $O/chain.done
