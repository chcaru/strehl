#!/bin/bash
# Round 1's renditions (relief-measure-r2.exe, the lane's final round-1 build).
P=/c/strehl-scratch/impl/relief/photos
for t in harl scarab moth weevil; do
  out=/c/strehl-scratch/impl/relief/r2/m1/$t
  mkdir -p $out
  /c/strehl-scratch/impl/relief/bin/relief-measure-r2.exe "$P/$t/master.tiff" "$P/$t/result.strehl-edits.json" "$out" 0 1 > $out/log.txt 2>&1
  echo "$t exit $?"
done
