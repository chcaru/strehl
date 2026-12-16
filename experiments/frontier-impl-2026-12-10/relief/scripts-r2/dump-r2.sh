#!/bin/bash
# Round 2's renditions (relief-dump), then the brighter-half variant at 1.00 for the comparison.
P=/c/strehl-scratch/impl/relief/photos
B=/c/strehl-scratch/impl/relief/r2/bin
for t in harl scarab moth weevil; do
  out=/c/strehl-scratch/impl/relief/r2/m/$t
  mkdir -p $out
  what=sdr,web,fit
  if [ $t = scarab ] || [ $t = weevil ]; then what=sdr,hdr,web,fit; fi
  $B/relief-dump.exe "$P/$t/master.tiff" "$P/$t/result.strehl-edits.json" "$out" $what 0 1 1.25 > $out/log.txt 2>&1
  echo "$t exit $?"
  out=/c/strehl-scratch/impl/relief/r2/m-half/$t
  mkdir -p $out
  RELIEF_EVIDENCE_HOLD_FROM=0.5 $B/relief-dump.exe "$P/$t/master.tiff" "$P/$t/result.strehl-edits.json" "$out" sdr 1 > $out/log.txt 2>&1
  echo "$t half exit $?"
done
