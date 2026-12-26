cd /g/strehl-work/qf-glintlines
until grep -q '"fin-beetle"' log/ledger.txt; do sleep 5; done
for a in "beetle today" "beetle ring-8"; do python -B places.py $a; python -B pick.py $a; done
python -B judge.py
python -B job.py run shots-dragonfly 18 -- python -B shots.py dragonfly 1820,5552,54 3155,4707,108 2836,2718,106 3274,3108,96 2794,3190,101
python -B job.py run shots-scarab 18 -- python -B shots.py scarab 4869,4976,91
for a in "dragonfly today" "dragonfly ring-8" "scarab today" "scarab ring-8" "scarab pits-ring-8" "beetle today" "beetle ring-8"; do python -B job.py run "s-${a// /-}" 18 -- python -B s-shots.py $a; done
