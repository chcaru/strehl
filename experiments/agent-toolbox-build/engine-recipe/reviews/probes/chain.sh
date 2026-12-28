. /g/strehl-work/tb-review-engine-recipe/env.sh; cd $S
until grep -q "scarab-3 no-restoration processor" win-mine.log 2>/dev/null && [ -z "$(ls $L/queue | grep tb-review-engine-recipe)" ]; do sleep 4; done
bash q.sh card tests-int.log cargo test --locked --jobs 4 --no-fail-fast -p strehl-cli --test '*' -- --test-threads 2
touch int.done
( unset STREHL_CAPTURES STREHL_FOURSHOT_CAPTURES
bash off2.sh
python -B on.py > on.log 2>&1
python -B whole.py > whole.log 2>&1
python -B reach.py > reach.log 2>&1 )
