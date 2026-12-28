B=G:/strehl-work/tb-review-finish2; P=$B/probes; . $P/env.sh; cd $B; W=G:/strehl-work/qf-pitcard/whole; F=G:/strehl-work/finals-2026-12-26; N=G:/strehl-work/tb-finish2
room; python -B $P/go.py black-jewel-beetle-b-deep $W/beetle-cure/master.tiff $B/out/new/ask.tif > $P/s-ask.log 2>&1
room; python -B $P/go.py black-jewel-beetle-b-deep $W/beetle-cure/master.tiff $B/out/new/b.tif $N/words.json > $P/s-new.log 2>&1
for a in "$N/final/sternocera-b-deep-newer-merge.tif out/new/b.tif" "$N/final/sternocera-b-deep-newer-merge.jpg out/new/b.jpg" "$F/sternocera-b-deep.tiff out/new/b.tif" "$N/out/remade/beetle.tif out/new/b.tif"; do room; echo "== $a"; python -B $P/cmp.py $a; done
room; python -B $P/go.py black-jewel-beetle-b-deep $W/beetle-unset/master.tiff $B/out/own/b.tif > $P/s-own.log 2>&1; grep SAME $P/s-own.log; room; python -B $P/cmp.py $F/sternocera-b-deep.tiff out/own/b.tif; python -B $P/cmp.py $F/sternocera-b-deep.jpg out/own/b.jpg
room; python -B $P/go.py green-scarab-a2 $W/scarab-unset/master.tiff $B/out/scarab/a.tif > $P/s-scarab.log 2>&1; grep SAME $P/s-scarab.log; echo DONE
