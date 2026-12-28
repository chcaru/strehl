. G:/strehl-work/tb-review-outline/probes/env.sh; cd $O/probes; until grep -q "^DONE" chain.log; do sleep 3; done
for a in "butterfly 11" "butterfly 12" "scarab 13"; do python -u plants.py $a 2>&1 | grep -v "^  File\|^    "; done; rm -f ../out/planted.tif; echo DONE
