. /g/strehl-work/tb-review-engine-recipe/env.sh; cd $S
until [ -s reach.log ] && [ -z "$(ps -ef | grep 'chain.sh' | grep -v grep)" ]; do sleep 4; done
unset STREHL_CAPTURES STREHL_FOURSHOT_CAPTURES
python -B arr.py > arr.log 2>&1
python -B finished.py G:/strehl-work/tb-review-engine-recipe/crops G:/strehl-work/tb-review-engine-recipe/arr > finished.log 2>&1
