B=G:/strehl-work/tb-review-finish2; . $B/env.sh; cd $B; W=G:/strehl-work/qf-pitcard/whole; F=G:/strehl-work/finals-2026-12-26
room && python go.py black-jewel-beetle-b-deep $W/beetle-unset/master.tiff $B/out/own/b.tif > own.log 2>&1; grep SAME own.log
room && python cmp.py $F/sternocera-b-deep.tiff out/own/b.tif; python cmp.py $F/sternocera-b-deep.jpg out/own/b.jpg
room && python go.py black-jewel-beetle-b-deep $W/beetle-cure/master.tiff $B/out/ask/b.tif > ask.log 2>&1; grep -A14 "^ASKS\|^SHEETS\|ENDED" ask.log
room && python go.py black-jewel-beetle-b-deep $W/beetle-cure/master.tiff $B/out/new/b.tif G:/strehl-work/tb-finish2/words.json > new.log 2>&1; tail -30 new.log
room && python cmp.py $F/sternocera-b-deep.tiff out/new/b.tif; room && python cmp.py $F-second-read/sternocera-b-deep.tiff out/new/b.tif; room && python cmp.py $F-second-read/sternocera-b-deep.tiff $F/sternocera-b-deep.tiff -n
room && python go.py green-scarab-a2 $W/scarab-unset/master.tiff $B/out/scarab/a.tif > scarab.log 2>&1; grep SAME scarab.log; room && python cmp.py $F/green-scarab-a2.tif out/scarab/a.tif; python cmp.py $F/green-scarab-a2.jpg out/scarab/a.jpg; echo DONE
