. /g/strehl-work/tb-review-engine-recipe/env.sh; cd $S; unset STREHL_CAPTURES STREHL_FOURSHOT_CAPTURES
until tail -1 rel2.log | grep -q "^exit"; do sleep 4; done; grep -q "^exit 0" rel2.log || exit 1
bash mine.sh python -B win2.py off > win2-off.log 2>&1
bash mine.sh python -B win2.py on > win2-on.log 2>&1
bash mine.sh python -B last3.py > last3.log 2>&1
bash mine.sh python -B twice.py > twice.log 2>&1
bash mine.sh python -B whole2.py > whole2.log 2>&1
