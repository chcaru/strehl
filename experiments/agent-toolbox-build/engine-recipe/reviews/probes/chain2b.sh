. /g/strehl-work/tb-review-engine-recipe/env.sh; cd $S
until [ -s finished.log ] && [ -z "$(ls $L/queue | grep tb-review-engine-recipe)" ] && ! ps -ef | grep -q "[c]hain2.sh"; do sleep 4; done
unset STREHL_CAPTURES STREHL_FOURSHOT_CAPTURES
python -B last.py > last.log 2>&1
