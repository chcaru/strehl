. /g/strehl-work/tb-review-stackrecipe/env.sh; cd $S
until grep -q '^exit' r4-p-mend2.log 2>/dev/null; do sleep 3; done
cp -r lane4 cut4; python -B r4-takeout.py "$(cygpath -w $S/cut4)" > r4-takeout.log 2>&1; echo "exit $?" >> r4-takeout.log
