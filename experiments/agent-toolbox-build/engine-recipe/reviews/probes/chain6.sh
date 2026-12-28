. /g/strehl-work/tb-review-engine-recipe/env.sh; cd $S
bash q.sh card m1.log bash $S/mutrun.sh none given write
bash q.sh card m2.log bash $S/mutrun.sh old window filled
bash q.sh card m3.log bash $S/mutrun.sh stack idle
bash q.sh card m4.log bash $S/mutrun.sh acts preflight
bash q.sh card m5.log bash $S/ownrun.sh none processor
bash q.sh card m6.log bash $S/ownrun.sh none card
bash q.sh card m7.log bash $S/ownrun.sh given processor
unset STREHL_CAPTURES STREHL_FOURSHOT_CAPTURES
python -B last2.py > last2.log 2>&1
