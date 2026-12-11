#!/bin/sh
# Lane c3c2: the real-data runs behind the record (CPU only, read-only over the captures).
#   sh runs.sh <strehl.exe> <out folder>
# Captures: C:\strehl-scratch\frontier\caps (captures.json there): stillD-100-3.2, skirt-f8, dense-f8 (four folders).
set -u
S="$1"; O="$2"
mkdir -p "$O"
CAPS=/c/strehl-scratch/frontier/caps
STILLD=$CAPS/stack-1796906514061-8919
SKIRT=$CAPS/stack-1796898880610-8919
D1=$CAPS/stack-1796900092655-8919; D2=$CAPS/stack-1796900324430-8919
D3=$CAPS/stack-1796900554801-8919; D4=$CAPS/stack-1796900787786-8919
run() { name="$1"; shift; echo "== $name: $*" ; "$S" "$@" > "$O/$name.log" 2>&1; echo "exit $?" | tee -a "$O/$name.log"; }

# C3: the series (per group, member 1) and the members' offsets.
run stilld-series stillness series "$STILLD" --decodes 3 --json "$O/stilld-series.json"
# C3 acceptance: the same exposure against itself (settled furnace-off pairs, and furnace-on pairs).
for p in 6,7 7,8 8,9 14,15 17,18; do
  run "stilld-self-${p%,*}-${p#*,}" stillness probe "$STILLD" --pair "$p" --json "$O/stilld-self-${p%,*}-${p#*,}.json"
done
# C3 acceptance: a planted blur of 0.3 px (and 0.15, 0.5) in the long frames.
for b in 0.15 0.3 0.5; do
  run "stilld-plant-$b" stillness probe "$STILLD" --pair 8,9 --plant-blur "$b" --json "$O/stilld-plant-$b.json"
done
# C3 acceptance: a planted whole-photosite slip (member 3 replaced by member 2).
run stilld-slip stillness probe "$STILLD" --pair 8,9 --plant-slip 3=2 --json "$O/stilld-slip.json"
# Real long against short exposures of one scene (ISO 100 bracket, four-shot).
run skirt-4-025 stillness probe "$SKIRT" --long-shutter 4 --short-shutter 0.25 --json "$O/skirt-4-025.json"
run skirt-1-025 stillness probe "$SKIRT" --long-shutter 1 --short-shutter 0.25 --json "$O/skirt-1-025.json"
run skirt-4-1 stillness probe "$SKIRT" --long-shutter 4 --short-shutter 1 --json "$O/skirt-4-1.json"

# C2: the dense f/8 stack's coherent widths; the same at every second position (step 12); and unregistered.
run dense-f8 coherent-width "$D1" "$D2" "$D3" "$D4" --json "$O/dense-f8.json"
run dense-f8-every2 coherent-width "$D1" "$D2" "$D3" "$D4" --every 2 --json "$O/dense-f8-every2.json"
run dense-f8-noreg coherent-width "$D1" "$D2" "$D3" "$D4" --no-register --json "$O/dense-f8-noreg.json"
