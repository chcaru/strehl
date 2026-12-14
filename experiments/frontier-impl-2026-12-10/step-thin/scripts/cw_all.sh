#!/bin/sh
# C2's estimator on each owner stack (read only), the listing checked before and after.
cd /c/strehl-scratch/impl/step-thin || exit 1
for pair in 650:stack-1796516720085-650 23913:stack-1796268703331-23913 8651:stack-1795460665629-8651; do
  tag=${pair%%:*}; s=${pair#*:}
  python -I scripts/listing.py save D:/StrehlCaptures/$s logs/list-$tag-before.txt
  STREHL_CACHE_DIR=C:/strehl-scratch/impl/step-thin/cw/cache-$tag ./bin/strehl-cli.exe coherent-width D:/StrehlCaptures/$s --json cw/$tag.json > cw/$tag.log 2>&1
  echo "exit $?" >> cw/$tag.log
  python -I scripts/listing.py save D:/StrehlCaptures/$s logs/list-$tag-after-cw.txt
  python -I scripts/listing.py same logs/list-$tag-before.txt logs/list-$tag-after-cw.txt >> cw/$tag.log
done
