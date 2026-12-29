# After the mends: one job after another.
cd G:/strehl-work/tb-review-find2/scratch; export WAIT=9000 W=G:/strehl-work/tb-review-find2
for c in 0078cde12 2e8d773e9; do bash go.sh e_paths.py $W/trees/$c > e-$c.txt 2>&1; done
bash go.sh room.py > room.txt 2>&1
bash heads.sh > heads.txt 2>&1
cd $W/scratch; bash go.sh six_after.py > six-after.txt 2>&1; echo done > after-done.txt
