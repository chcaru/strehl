#!/bin/bash
# Lane qh-atlas second pass, after batch1: switch-flip arms on the green-gold scarab (E5, magenta at highlight
# rims), the dragonfly re-stacked at today's defaults (E2), then the rig's night11 close-up when it is complete.
cd /c/strehl-scratch/impl/qh-atlas
E=/c/strehl-scratch/impl/integration/c19/package/strehl-cli.exe
until grep -q batch1-done batch1.out; do sleep 30; done
python -I scripts/render2.py ggs-knee-off D:/StrehlCaptures/stack-1796516720085-650 STREHL_HIGHLIGHT_KNEE=off CACHE_FROM=ggs
python -I scripts/render2.py ggs-hlf-off D:/StrehlCaptures/stack-1796516720085-650 STREHL_HIGHLIGHT_FUSION=off CACHE_FROM=ggs
python -I scripts/render2.py dfly D:/StrehlCaptures/stack-1795713444768-14989
if [ -f r/dfly/master.tiff ]; then
  cp "/c/Users/chris/Pictures/Strehl/strehl-1795715293316-42828-0/result.strehl-edits.json" owner/dfly-edits.json
  $E develop r/dfly/master.tiff --recipe owner/dfly-edits.json --hdr --color-space rec2020 --quality 100 --speed 2 \
    --out dev/dfly-c19-hdr.avif > dev/dfly-c19-hdr.log 2>&1
  echo "$(date +%H:%M:%S) dfly develop exit $?"
fi
echo batch2-done
