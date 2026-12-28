. /g/strehl-work/tb-review-engine-recipe/env.sh; cd $S
until [ -s last.log ] && [ -z "$(ls $L/queue | grep tb-review-engine-recipe)" ] && ! ps -ef | grep -q "[c]hain2b.sh"; do sleep 4; done
bash q.sh card mutrun.log bash $S/mutrun.sh
