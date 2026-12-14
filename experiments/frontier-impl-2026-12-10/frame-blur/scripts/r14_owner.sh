#!/bin/sh
# Lane frame-blur, round 14: replay the owner's four-shot captures on D: through the installed checker (candidate 10)
# with the smear report on, each into a fresh private cache (r5_replay.py), read only. usage: r14_owner.sh <name>...
cd /c/strehl-scratch/impl/wt/frame-blur/experiments/frontier-impl-2026-12-10/frame-blur || exit 2
EXE=C:/strehl-scratch/impl/integration/c10/package/strehl-cli.exe
O=C:/strehl-scratch/impl/frame-blur/r14
for n in "$@"; do
  python scripts/r5_replay.py $EXE $O on "o-${n#stack-}=D:/StrehlCaptures/$n" 2>&1 | cut -c1-200
done
date
