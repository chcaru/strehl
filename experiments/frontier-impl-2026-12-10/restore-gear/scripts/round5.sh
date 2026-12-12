#!/bin/sh
# Lane restore-gear, round 5: the candidate (STREHL_RESTORE_STORED_WHEN_SHORT=on) and its evidence. Every render
# through render.py (fresh cache per render, a store or a choices record only as a copy into it, GPU lock,
# below-normal priority, quiet flag and Wow.exe honoured). Masters kept where measured, deleted after.
set -u
S=/c/strehl-scratch/impl/wt/restore-gear/experiments/frontier-impl-2026-12-10/restore-gear/scripts
EXE=/c/strehl-scratch/impl/restore-gear/bin/strehl.exe
OUT=/c/strehl-scratch/impl/restore-gear/out
R=C:/strehl-scratch/impl/rig/caps
PROD=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
BF=D:/StrehlCaptures/stack-1796648455445-2293
SC=D:/StrehlCaptures/stack-1796268703331-23913
LD=D:/StrehlCaptures/stack-1796555766941-2293
G=$R/day2/stack-1797014497191-1156
B1=$R/stack-1796946742382-8919
B5=$R/stack-1796952361956-8919
B6=$R/stack-1796952647213-8919
B7=$R/stack-1796952883206-8919
B2=$R/stack-1796947486220-8919
WF=STREHL_PIXEL_SHIFT_OFFSETS=windows-first
ON=STREHL_RESTORE_STORED_WHEN_SHORT=on
CHK=STREHL_RESTORE_CUTOFF_CHECK=on
OFF=STREHL_OPTICAL_RESTORE=off
LOG=STREHL_RESTORE_PLAN_LOG=1
py() { python "$S/render.py" "$@"; }
keep() { python "$S/render.py" "$@" KEEP_MASTER=1; }
drop() { for t in "$@"; do rm -f "$OUT/$t/master.tiff"; done; }

# 1. Off: the 13 masters, the switches unset. B5 and B6 today chain a store as today's build writes it.
py o-prod "$EXE" "$PROD"
py o-prod-cpu "$EXE" "$PROD" STREHL_GPU_FOLD=off
py o-bf "$EXE" "$BF"
py o-sc "$EXE" "$SC"
py o-ld "$EXE" "$LD"
py o-g "$EXE" "$G"
py o-b1 "$EXE" "$B1"
py o-b5 "$EXE" "$B5"
py o-b6 "$EXE" "$B6" STORE_IN=$OUT/o-b5/store-after.json
keep o-b5-C "$EXE" "$B5" $WF
keep o-b6-C "$EXE" "$B6" $WF
keep o-b7-C "$EXE" "$B7" $WF
py o-g-C "$EXE" "$G" $WF
TODAYSTORE=$OUT/o-b6/store-after.json

# 2. On, on stacks that pass the tile limit: today's bytes. The product and g write screened records; B5 and B6
#    today (8 tiles) are screened out and write nothing.
py n-prod "$EXE" "$PROD" $ON $CHK
py n-bf "$EXE" "$BF" $ON $CHK
py n-sc "$EXE" "$SC" $ON $CHK
py n-ld "$EXE" "$LD" $ON $CHK
py n-g "$EXE" "$G" $ON $CHK
py n-g-C "$EXE" "$G" $WF $ON $CHK
py n-b5 "$EXE" "$B5" $ON $CHK STORE_IN=$OUT/n-prod/store-after.json
py n-b6 "$EXE" "$B6" $ON $CHK STORE_IN=$OUT/n-prod/store-after.json
SP=$OUT/n-prod/store-after.json
SG=$OUT/n-g/store-after.json

# 3. The short stacks under both gates, on each plausible screened store (the product's, g's).
keep r-b7-A "$EXE" "$B7"
keep r-b2-A "$EXE" "$B2"
keep o-b2-C "$EXE" "$B2" $WF
keep r-b5-Aoff "$EXE" "$B5" $OFF
keep r-b5-A "$EXE" "$B5"
for st in P G; do
  eval store=\$S$st
  keep s$st-b5-C "$EXE" "$B5" $WF $ON $CHK $LOG STORE_IN=$store
  keep s$st-b6-C "$EXE" "$B6" $WF $ON $CHK $LOG STORE_IN=$store
  keep s$st-b7-C "$EXE" "$B7" $WF $ON $CHK $LOG STORE_IN=$store
  keep s$st-b2-C "$EXE" "$B2" $WF $ON $CHK $LOG STORE_IN=$store
  keep s$st-b7-A "$EXE" "$B7" $ON $CHK $LOG STORE_IN=$store
  keep s$st-b2-A "$EXE" "$B2" $ON $CHK $LOG STORE_IN=$store
done

# 4. The record: B6 under windows-first on the product's store records 0.464; then on today's own store (B5's
#    0.572 and B6's 0.480, unscreened) and on g's, with that record: the same bytes. Without it: afresh.
py p-b6-first "$EXE" "$B6" $WF $ON $CHK STORE_IN=$SP
CH=$OUT/p-b6-first/choices-after.json
py p-b6-today-rec "$EXE" "$B6" $WF $ON $CHK STORE_IN=$TODAYSTORE CHOICES_IN=$CH
py p-b6-g-rec "$EXE" "$B6" $WF $ON $CHK STORE_IN=$SG CHOICES_IN=$CH
py p-b6-today-fresh "$EXE" "$B6" $WF $ON $CHK STORE_IN=$TODAYSTORE
py p-b6-g-fresh "$EXE" "$B6" $WF $ON $CHK STORE_IN=$SG

# 5. The floor arm, once on the green scarab and a deep stack, with their unrestored renders.
keep f-sc-off "$EXE" "$SC" $OFF
keep f-sc-A "$EXE" "$SC"
keep f-sc-floor "$EXE" "$SC" STREHL_RESTORE_BLEND=floor
python "$S/measure4.py" single "$S/../results/round5/floor-sc.json" sc f-sc-off f-sc-A f-sc-floor > "$S/../results/round5/floor-sc.txt" 2>&1
drop f-sc-off f-sc-A f-sc-floor
keep f-prod-off "$EXE" "$PROD" $OFF
keep f-prod-A "$EXE" "$PROD"
keep f-prod-floor "$EXE" "$PROD" STREHL_RESTORE_BLEND=floor
python "$S/measure4.py" single "$S/../results/round5/floor-prod.json" prod f-prod-off f-prod-A f-prod-floor > "$S/../results/round5/floor-prod.txt" 2>&1
drop f-prod-off f-prod-A f-prod-floor
echo round5 renders done
