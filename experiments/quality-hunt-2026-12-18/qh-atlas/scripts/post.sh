#!/bin/bash
# Lane qh-atlas second pass: every measure on one fresh render <tag> (r/<tag>/master.tiff, dev/<tag>-c19-hdr.avif),
# with the owner's old master <oldrun> beside it where given. Writes tab/<tag>-*.txt and web/<tag>-web.png.
cd /c/strehl-scratch/impl/qh-atlas
t=$1; old=$2
M=r/$t/master.tiff; H=dev/$t-c19-hdr.avif
python -I scripts/web.py $H web/$t-web.png > tab/$t-web.txt 2>&1
python -I scripts/holes.py $H web/$t-web.png > tab/$t-holes.txt 2>&1
python -I scripts/ground.py $H web/$t-web.png > tab/$t-ground.txt 2>&1
python -I scripts/profile.py $H > tab/$t-profile.txt 2>&1
python -I scripts/profile.py web/$t-web.png >> tab/$t-profile.txt 2>&1
python -I scripts/period2.py $M $H > tab/$t-period2.txt 2>&1
[ -n "$old" ] && python -I scripts/period2.py C:/Users/chris/Pictures/Strehl/$old/master.tiff >> tab/$t-period2.txt 2>&1
python -I scripts/magenta.py $M 1.0 > tab/$t-magenta.txt 2>&1
[ -n "$old" ] && python -I scripts/magenta.py C:/Users/chris/Pictures/Strehl/$old/master.tiff 1.0 >> tab/$t-magenta.txt 2>&1
python -I scripts/atlas.py tiles new-$t $H $M > tab/$t-tiles.log 2>&1
python -I scripts/rank.py new-$t 6 > tab/$t-rank.txt 2>&1
echo post $t done
