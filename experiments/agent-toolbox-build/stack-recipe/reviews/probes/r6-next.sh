. /g/strehl-work/tb-review-stackrecipe/env.sh; cd $S
until grep -q "^exit" r6-program.log; do sleep 5; done
export STREHL_TEST_MADE='G:\strehl-work\tb-review-stackrecipe\made5'
mkdir -p made5; python -B r5-draw.py > r6-draw.log 2>&1
python -B r6-spell.py > r6-spell.log 2>&1; echo "exit $?" >> r6-spell.log
for t in 1_the_55 2_the_nine 3_cache 4_places 5_last_moment 6_more; do python -B r6-probes.py test_$t > r6-p$t.log 2>&1; echo "exit $?" >> r6-p$t.log; done
