# Frontier 2026-12-10: an exact assembly of a four-shot group, prototype (P4)

Root-run, 08:33 to 08:42 on 2026-12-10, from a script an interrupted agent had written and not run
(`rig/exactassembly.py`; the root read its plan and ran it unattended; the real-data path is not
debugged). CPU only, no engine. Results: `rig/results-exact-plant.json`, `rig/results-exact-assembly.json`,
`rig/results-exact-run.log`. Not independently reviewed. Companion measurements: where the shots land
(`rig/memberstack.py`, exposure.md section 5), the bound (`rig/memberbound.py`), and what the gather's
phase costs (`rig/gatherexcess.py`).

## What was run

Data: `stillD-100-3.2`, thirty four-shot groups of one still scene at one focus position (3.2 s, ISO 100,
f/8), 14 textured in-focus tiles and 36 flat or defocused tiles of matched level (the fusion lane's
`fusion/results/member-tiles.json`). Three assemblies of green and of red on each tile and group:

- (a) nominal: every sample at its nominal whole photosite;
- (b) first order, an emulation and not the engine's code: (a) corrected by each member's residual times
  the gradient of (a)'s picture, one pass;
- (c) exact: per frequency the four aliases solved from the four (red) or eight (green) period-two
  lattices at their true positions, regularised least squares, nothing admitted above 0.47 cycles/px;
  member positions refined on each textured tile by phase correlation.

Score, as fusion.md 3.9: for a pair of groups, the ring power of the difference of their assembled tiles
after one gain and one rigid shift per tile and pair, over what the same pair shows on the flat tiles
through the same assembly. 1.00 means two planes differ by sensor noise alone. Rings 0.05-0.15 /
0.15-0.20 / 0.20-0.25 / 0.25-0.30 / 0.30-0.35 cycles/px.

```
python -X faulthandler rig/exactassembly.py extract <capture folder>
python -X faulthandler rig/exactassembly.py plant rig/results-exact-plant.json
python -X faulthandler rig/exactassembly.py assemble --workers 6
python -X faulthandler rig/exactassembly.py score rig/results-exact-assembly.json
```

## Controls on a planted scene (MEASURED; they pass)

One nominal-assembled tile, low-passed to the optics' band, sampled at the measured member positions of
real groups, with model noise.

| | Green, registered | Red, registered | Error power over signal power without noise (green) |
| --- | --- | --- | --- |
| (a) nominal | 1.08 / 1.52 / 1.64 / 1.45 / 1.24 | 0.96 / 1.03 / 1.12 / 1.28 / 1.57 | 4.3e-2 / 1.5e-1 / 2.2e-1 / 3.3e-1 / 4.9e-1 |
| (b) first order, emulated | 1.20 / 1.65 / 1.67 / 1.38 / 1.18 | 1.03 / 1.05 / 1.02 / 0.98 / 0.97 | 3.2e-4 / 2.8e-3 / 6.5e-3 / 1.3e-2 / 3.1e-2 |
| (c) exact, true positions | 0.91 / 0.92 / 0.91 / 0.93 / 0.93 | 0.90 / 0.91 / 0.91 / 0.91 / 0.91 | 7e-8 / 4e-7 / 1e-6 / 1e-5 / 1.8e-4 |
| (c) exact, positions re-measured on the tile | 0.92 / 0.93 / 0.92 / 0.93 / 0.93 | 0.90 / 0.91 / 0.91 / 0.91 / 0.91 | |

- Positions re-measured on the tile are within 0.005 (y) and 0.008 (x) photosite rms of the planted ones
  (largest 0.020). The same group against itself reads 0. Flat tiles predict flat tiles within 1 to 2 %.
- The exact assembly's flat-tile noise over the nominal one's: 0.99 to 1.00 in green (predicted 1.00 to
  1.01), 1.05 to 1.07 in red (predicted the same). Delivered signal of (c) over (a): 1.01 to 1.07.
- It reads below 1.00 because the regulariser shrinks a little; no excess is left.
- A first-order correction leaves 0.03 % to 3 % of the signal power as error (rising with frequency),
  the exact solution a millionth to a five-thousandth.

So the estimator does what the model says on data that obey the model.

## The thirty real groups (MEASURED; not clean)

Green, registered, all 45 pairs inside each block of ten groups unless said.

| Pairs | (a) nominal | (b) first order, emulated | (c) exact |
| --- | --- | --- | --- |
| both groups' worst member between 0.25 and 0.5 photosite off (19 pairs) | 1.06 / 1.17 / 1.24 / 1.18 / 1.15 | 1.07 / 1.25 / 1.35 / 1.30 / 1.18 | **1.04 / 1.09 / 1.13 / 1.09 / 1.06** |
| both groups under 0.25 (15 pairs) | 1.07 / 1.20 / 1.29 / 1.21 / 1.12 | 20 / 28 / 24 / 12 / 4.6 | 20 / 29 / 24 / 12 / 4.7 |
| a group with a member past 0.5 (58 pairs) | 1.33 / 2.35 / 2.71 / 2.22 / 1.64 | 19 / 26 / 21 / 9.5 / 3.7 | 25 / 34 / 28 / 13 / 5.0 |
| groups 20 to 29 | 1.14 / 1.52 / 1.69 / 1.50 / 1.31 | 1.27 / 1.72 / 1.81 / 1.57 / 1.29 | 6.7 / 8.8 / 7.1 / 3.9 / 2.0 |
| groups 0 to 9 | 9.8 / 13 / 11 / 5.6 / 2.7 | 40 / 57 / 46 / 21 / 7.3 | 42 / 60 / 49 / 23 / 8.2 |

Red on the 19 pairs: (a) 1.00 / 1.04 / 1.08 / 1.16 / 1.27, (b) 1.04 / 1.07 / 1.04 / 1.04 / 1.02, (c) 0.99 /
1.01 / 1.00 / 1.01 / 1.00. Flat-tile noise of (c) over (a) on the real groups: 1.01 to 1.02 in green and
1.05 to 1.07 in red, as the estimator predicts (1.00 to 1.01, 1.04 to 1.07).

How to read it:

- **Where both arms behave (the 19 pairs), the exact assembly leaves two real planes differing by 1.04 to
  1.13 times sensor noise in green and 1.00 in red**, against 1.06 to 1.24 for the nominal assembly and
  1.07 to 1.35 for the emulated first order. That is the result the plant predicts, on a third of the
  pairs.
- **On the other pairs arms (b) and (c) read tens of times the noise where the nominal arm reads 1.1 to
  2.7.** Two arms that differ from (a) only in using the member positions fail together, on groups near
  nominal as well as on groups far from it. That points at the positions those two arms were given for
  some groups (the per-tile refinement), not at the estimators; it was not run down. Until it is, the
  real-data result is the 19 pairs and no more.
- Groups 0 to 9 read 3 to 13 times in the nominal arm as well: they follow a focus move of 33,000 units
  and are still settling (exposure.md 2d), which no assembly explains.
- A nominal assembly of the RAWs, with no resampling of any member, shows two planes of this series
  differing by 1.06 to 1.29 times the noise. The engine's gate-assembled planes of the same series differ
  by 1.2 to 2.3 times (fusion.md 3.9). So the engine's planes carry an error a plain assembly of the same
  RAWs does not.

**Correction (2026-12-11): the failure was the score, not the estimator or its positions.** The score
registers a pair's tiles with one rigid shift but accepts it only up to 1.0 px in y and in x, and
scores the unregistered difference otherwise (40 to 660 times the noise). Arms (b) and (c) build each
plane in member 1's frame, the nominal arm in effect at the members' mean, and the stand drifts
between groups: eight of the 135 pairs needed 1.02 to 1.42 px in the exact arm, and because a class
reading is a sum over pairs those eight made whole classes read 19 to 60. With the limit lifted the
exact arm reads 1.04 / 1.14 / 1.21 / 1.16 / 1.08 in green over all 135 pairs, against 1.18 / 1.71 /
1.92 / 1.66 / 1.37 for the nominal arm. The per-tile positions agree with an unbinned model fit
within 0.005 photosite. ([p4-proto.md](../frontier-impl-2026-12-10/p4-proto.md), "Answer in short";
reproduced to the digit and VERIFIED in
[reviews/p4-proto.md](../frontier-impl-2026-12-10/reviews/p4-proto.md).) The same limit refused 15
tiles of groups 0 to 9 in the nominal arm, so the bullet above on groups 0 to 9 "reading 3 to 13 times"
is not to be cited (same review, finding 8). What is left on a few pairs is real differences of
sharpness between planes (g00, g12, g21). For the engine's kernel the Wiener regulariser of P4's
specification (`s2 = 1` in this prior's units) softens a perfect group; 0.01 to 0.03 does not (same
review, question 3).

## What the gather's phase would give (DERIVED, `rig/gatherexcess.py`)

A 4-tap cubic pulled at a fractional phase has a transfer that depends on the phase. Two planes whose
samples were pulled at unrelated sub-pixel phases differ, in share of the signal power over 0.15-0.20 /
0.20-0.25 / 0.25-0.30 / 0.30-0.35 cycles/px, by 0.05 % / 0.27 % / 1.1 % / 3.5 % (Catmull-Rom, phases
independent and uniform in x and y; control: a 32-tap windowed sinc reads 0.0000). fusion.md 3.9 measured
0.04 % / 0.12 % / 0.5 % / 1.6 % on gate-assembled engine planes: the same steep rise with frequency and
about half the size. The engine assembles a group at the gather, pulling each member at its own measured
position. ARGUED from the two figures and from the nominal arm above: the error a gate-assembled plane
carries is mostly the cubic's phase-dependent transfer at that pull, which is the plan's item P3 met
inside the group, and not the placement of the members as such. Not tested in the engine; the test is
P3's kernel through `fusion/member.py`.

## How it can be fooled

One series, one focus position, 14 tiles. The prototype's real-data path was run once, unattended, and
two of its three arms fail on most pairs for a reason not found. The first-order arm is an emulation.
The plant obeys the model by construction: rigid member displacements, no blur that differs between
members, no shear from the electronic shutter. The gather figure assumes independent phases, which a
repeat series at one position need not have between planes (members inside a group do).

## What it means for P4

The model, the bound and the estimator hold on planted data. On real data the estimator gave the
predicted result on the pairs where its inputs were sane and has an unexplained failure elsewhere, which
is the first thing to run down before any engine work (P4, acceptance). (Run down on 2026-12-10: the
score's 1 px registration limit; see the correction under "The thirty real groups".) The measurement
also moves the
suspicion for the engine's remaining per-plane error from member placement to the cubic pull at the
assembly (P3).
