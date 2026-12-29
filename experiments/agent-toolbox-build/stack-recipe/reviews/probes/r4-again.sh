. /g/strehl-work/tb-review-stackrecipe/env.sh; cd $S
until grep -q "^exit" r4-real.log 2>/dev/null; do sleep 3; done
python -B r4-probes2.py Q.test_1_the_second_name > r4-p5b.log 2>&1
TREE_OF="$(cygpath -w $S/mend4/scripts)" python -B r4-probes.py P.test_2_book > r4-p-mend2.log 2>&1; echo "exit $?" >> r4-p-mend2.log
