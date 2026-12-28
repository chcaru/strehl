. /g/strehl-work/tb-review-engine-recipe/env.sh; cd $S
until grep -q "^exit" mutrun.log 2>/dev/null && [ -z "$(ls $L/queue | grep tb-review-engine-recipe)" ]; do sleep 4; done
unset STREHL_CAPTURES STREHL_FOURSHOT_CAPTURES
python -B last2.py > last2.log 2>&1
