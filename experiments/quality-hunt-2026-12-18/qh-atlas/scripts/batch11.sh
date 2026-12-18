#!/bin/bash
# Lane qh-atlas: the night11 stack finished with 8 decode threads and 2048 MB read-ahead. One arm to split the
# two (3 decode threads, 2048 MB read-ahead), then the butterfly with the setting that finished.
cd /c/strehl-scratch/impl/qh-atlas
E=/c/strehl-scratch/impl/integration/c19/package/strehl-cli.exe
S=/c/strehl-scratch/impl/rig/caps/night11/product/stack-1797591159745-115392
python -I scripts/render2.py n11-ra2048 $S STREHL_READ_AHEAD_MB=2048
python -I scripts/render2.py bfly7-decode8 D:/StrehlCaptures/stack-1796648455445-2293 STREHL_DECODE_THREADS=8 STREHL_READ_AHEAD_MB=2048
if [ -f r/bfly7-decode8/master.tiff ]; then
  $E develop r/bfly7-decode8/master.tiff --recipe owner/bfly-edits.json --hdr --color-space rec2020 --quality 100 --speed 2 --out dev/bfly-c19-hdr.avif > dev/bfly-c19-hdr.log 2>&1
  echo "$(date +%H:%M:%S) bfly develop exit $?"
fi
echo batch11-done
