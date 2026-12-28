. /g/strehl-work/tb-review-engine-recipe/env.sh; cd $S; unset STREHL_CAPTURES STREHL_FOURSHOT_CAPTURES
until tail -1 pair-head.log 2>/dev/null | grep -q "^exit"; do sleep 4; done; grep -q "^exit 0" pair-head.log || exit 1
bash mine.sh python -B drawn3.py > drawn3.log 2>&1
bash mine.sh python -B win3.py > win3.log 2>&1
