#!/bin/sh
# Lane restore-gear, round 4, item 5. Build 0f7cb037a (strehl.exe bbadcc80...). Renders through render.py (fresh
# cache per render, GPU lock, below-normal priority, quiet flag and Wow.exe honoured), measures by measure4.py, and
# masters deleted once measured, except those the pictures need.
#  1. Switch 2 alone (STREHL_RESTORE_BLEND=one) on stacks that pass the tile limit today: each with the restoration
#     off, today's default, and switch 2. Today's default renders are also the off byte-identity checks.
#  2. B5 and B6: today, today off, switch 2, round 5 (windows-first, off: byte-identity), switches 1+2 with the check.
#  3. B7, B2 and g under windows-first: round 5 (off), switches 1+2 with the check.
# Switches 1+2 read a scratch store holding only the product stack's own fit, written by its today render here.
set -u
S=/c/strehl-scratch/impl/wt/restore-gear/experiments/frontier-impl-2026-12-10/restore-gear/scripts
R4=/c/strehl-scratch/impl/wt/restore-gear/experiments/frontier-impl-2026-12-10/restore-gear/results/round4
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
S2=STREHL_RESTORE_BLEND=one
S12="STREHL_RESTORE_STORED_WHEN_SHORT=on STREHL_RESTORE_BLEND=one STREHL_RESTORE_CUTOFF_CHECK=on"
OFF=STREHL_OPTICAL_RESTORE=off
py() { python "$S/render.py" "$@" KEEP_MASTER=1; }
drop() { for t in "$@"; do rm -f "$OUT/$t/master.tiff"; done; }
mkdir -p "$R4"
python "$S/render.py" r4-prod-A-cpu "$EXE" "$PROD" STREHL_GPU_FOLD=off
one() {
  name=$1; cap=$2
  py r4-$name-off "$EXE" "$cap" $OFF
  py r4-$name-A "$EXE" "$cap"
  py r4-$name-A2 "$EXE" "$cap" $S2
  python "$S/measure4.py" single "$R4/single-$name.json" $name r4-$name-off r4-$name-A r4-$name-A2 > "$R4/single-$name.txt" 2>&1
}
one prod "$PROD"; drop r4-prod-off r4-prod-A r4-prod-A2
one bf "$BF"; drop r4-bf-off r4-bf-A r4-bf-A2
one sc "$SC"; drop r4-sc-off r4-sc-A r4-sc-A2
one ld "$LD"; drop r4-ld-off r4-ld-A r4-ld-A2
one b1 "$B1"; drop r4-b1-off r4-b1-A r4-b1-A2
one g "$G"; drop r4-g-off r4-g-A r4-g-A2
ST=$OUT/r4-prod-A/store-after.json
for s in b5 b6; do
  eval cap=\$$(echo $s | tr a-z A-Z)
  py r2-$s-A "$EXE" "$cap"
  py r4-$s-off "$EXE" "$cap" $OFF
  py r4-$s-A2 "$EXE" "$cap" $S2
  py r2-$s-C "$EXE" "$cap" $WF
  py r4-$s-C12 "$EXE" "$cap" $WF $S12 STORE_IN=$ST
  python "$S/measure4.py" single "$R4/single-$s.json" $s r4-$s-off r2-$s-A r4-$s-A2 > "$R4/single-$s.txt" 2>&1
  python "$S/measure4.py" single "$R4/single-$s-wf.json" $s r2-$s-C r2-$s-A r4-$s-C12 > "$R4/single-$s-wf.txt" 2>&1
done
python "$S/measure4.py" pair "$R4/pair-b5b6.json" r2-b5-C+r2-b6-C r2-b5-A+r2-b6-A r4-b5-A2+r4-b6-A2 r4-b5-C12+r4-b6-C12 > "$R4/pair-b5b6.txt" 2>&1
drop r4-b5-off r4-b6-off r4-b5-A2 r4-b6-A2 r2-b6-A r2-b6-C r4-b6-C12
for s in b7 b2 g; do
  eval cap=\$$(echo $s | tr a-z A-Z)
  py r2-$s-C "$EXE" "$cap" $WF
  py r4-$s-C12 "$EXE" "$cap" $WF $S12 STORE_IN=$ST
  base=r2-$s-C
  python "$S/measure4.py" single "$R4/single-$s-wf.json" $s r2-$s-C r2-$s-C r4-$s-C12 > "$R4/single-$s-wf.txt" 2>&1
done
echo round4 done
