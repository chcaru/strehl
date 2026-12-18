#!/bin/bash
# Lane qh-atlas second pass: today's defaults on the five owner stacks, one at a time, each followed by
# today's develop with the owner's recipe at the owner's HDR preset (AVIF, Rec.2020, PQ, quality 100, speed 2).
cd /c/strehl-scratch/impl/qh-atlas
E=/c/strehl-scratch/impl/integration/c19/package/strehl-cli.exe
for t in "ggs stack-1796516720085-650" "gs stack-1796268703331-23913" "gw stack-1795460665629-8651" \
         "bfly stack-1796648455445-2293" "hq stack-1795371396674-6430"; do
  set -- $t
  python -I scripts/render2.py $1 D:/StrehlCaptures/$2
  if [ -f r/$1/master.tiff ]; then
    rm -f dev/$1-c19-hdr.avif
    start=$(date +%s)
    $E develop r/$1/master.tiff --recipe owner/$1-edits.json --hdr --color-space rec2020 --quality 100 --speed 2 \
      --out dev/$1-c19-hdr.avif > dev/$1-c19-hdr.log 2>&1
    echo "$(date +%H:%M:%S) $1 develop exit $? $(( $(date +%s) - start )) s"
  fi
done
echo batch1-done
