. G:/strehl-work/tb-review-outline/probes/env.sh; cd $O/probes; Q=G:/strehl-work/qf-c27/masters
for w in 300be2a2eb35247acef07706 scarab 0d51e8906c6fe35784abf9c0; do python -u floor.py $w $Q/green-scarab/ring-floor-hits/master.tiff; done
python -u floor.py beetle $Q/black-jewel-beetle/ring-floor-hits/master.tiff; echo DONE
