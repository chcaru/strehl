#!/bin/bash
# Lane qh-atlas second pass: the ladder capture of the green-gold scarab (same plan, framing and range as the
# published capture, plus a shorter highlight rung), at today's defaults, developed with the published recipe.
cd /c/strehl-scratch/impl/qh-atlas
E=/c/strehl-scratch/impl/integration/c19/package/strehl-cli.exe
until grep -q batch3-done batch3.out; do sleep 30; done
python -I scripts/render2.py ggs-ladder D:/StrehlCaptures/stack-1796555766941-2293
if [ -f r/ggs-ladder/master.tiff ]; then
  $E develop r/ggs-ladder/master.tiff --recipe owner/ggs-edits.json --hdr --color-space rec2020 --quality 100 \
    --speed 2 --out dev/ggs-ladder-c19-hdr.avif > dev/ggs-ladder-c19-hdr.log 2>&1
  echo "$(date +%H:%M:%S) ggs-ladder develop exit $?"
fi
echo batch5-done
