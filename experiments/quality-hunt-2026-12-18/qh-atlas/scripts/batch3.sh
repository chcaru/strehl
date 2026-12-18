#!/bin/bash
# Lane qh-atlas second pass, after batch2: the butterfly again (its first render stalled after the fold:
# no CPU, no log for 11 min), once with the same lean settings and, if it stalls again, once with
# STREHL_PYRAMID_WORKERS=2; then the rig's night11 close-up when its folder is complete.
cd /c/strehl-scratch/impl/qh-atlas
E=/c/strehl-scratch/impl/integration/c19/package/strehl-cli.exe
until grep -q batch2-done batch2.out; do sleep 30; done
python -I scripts/render2.py bfly2 D:/StrehlCaptures/stack-1796648455445-2293
B=bfly2
if [ ! -f r/bfly2/master.tiff ]; then
  python -I scripts/render2.py bfly3 D:/StrehlCaptures/stack-1796648455445-2293 STREHL_PYRAMID_WORKERS=2
  B=bfly3
fi
if [ -f r/$B/master.tiff ]; then
  $E develop r/$B/master.tiff --recipe owner/bfly-edits.json --hdr --color-space rec2020 --quality 100 --speed 2 \
    --out dev/bfly-c19-hdr.avif > dev/bfly-c19-hdr.log 2>&1
  echo "$(date +%H:%M:%S) bfly develop ($B) exit $?"
fi
echo batch3-done
