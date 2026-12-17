#!/bin/sh
# Lane c4-pair: every pair the record reads (c4an.py pair <probe Z> <X> ...), then the planted arms, then the
# reports. Run from anywhere; outputs in C:/strehl-scratch/impl/c4-pair/an and the results folder.
S=/c/strehl-scratch/impl/wt/c4-pair/experiments/frontier-impl-2026-12-10/c4-pair/scripts
P="python -I $S/c4an.py pair"
set -x
# whole captures, restoration off
$P G3-off G1-off G2-off
$P G2-off G1-off G3-off
$P G1-off G2-off G3-off
# whole captures, G1's cutoffs and target given to all three (G1's own render is the product one: rigG1)
$P G3-fitG1 rigG1 G2-fitG1
$P G2-fitG1 rigG1 G3-fitG1
$P rigG1 G2-fitG1 G3-fitG1
# G1 given G2's fit, against G2 as made (the other way round), probe G3
$P rigG3 G1-fitG2
$P rigG2 G1-fitG2
# the known-bad arm: G1 thinned to step 16, as the product renders it, and base-only restoration off
$P rigG3 G1k2
$P rigG2 G1k2
$P G3base-off G1k2base-off
$P G2base-off G1k2base-off
# the optics nearly alone: two adjacent planes
for p in 10 16 22; do
  $P G3p$p G1p$p G2p$p
  $P G2p$p G1p$p G3p$p
  $P G1p$p G2p$p G3p$p
done
# planted arms from G1 (blur 0.2 and 0.3 px, added noise), through both probes
python -I $S/c4an.py plants rigG1
$P rigG3 rigG1-blur0.2 rigG1-blur0.3 rigG1-noise
$P rigG2 rigG1-blur0.2 rigG1-blur0.3 rigG1-noise
echo ALL-PAIRS-DONE
