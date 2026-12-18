#!/bin/bash
# Lane qh-atlas second pass, after batch3: a knee-moved arm on the green-gold scarab (E5), then the rig's
# night11 close-up product stack when its folder holds a finished capture (result.json present).
cd /c/strehl-scratch/impl/qh-atlas
E=/c/strehl-scratch/impl/integration/c19/package/strehl-cli.exe
until grep -q batch3-done batch3.out; do sleep 30; done
python -I scripts/render2.py ggs-knee-040 D:/StrehlCaptures/stack-1796516720085-650 STREHL_HIGHLIGHT_KNEE=0.40 CACHE_FROM=ggs
echo "$(date +%H:%M:%S) waiting for night11 product"
P=/c/strehl-scratch/impl/rig/caps/night11/product
until [ -n "$(ls -d $P/stack-* 2>/dev/null)" ] && [ -f "$(ls -d $P/stack-* | head -1)/result.json" ]; do sleep 60; done
S=$(ls -d $P/stack-* | head -1)
echo "$(date +%H:%M:%S) night11 product: $S"
python -I scripts/render2.py n11 "$S"
if [ -f r/n11/master.tiff ]; then
  $E develop r/n11/master.tiff --hdr --color-space rec2020 --quality 100 --speed 2 --out dev/n11-c19-hdr.avif \
    > dev/n11-c19-hdr.log 2>&1
  echo "$(date +%H:%M:%S) n11 develop exit $?"
fi
echo batch4-done
