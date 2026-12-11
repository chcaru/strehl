# Frontier 2026-12-10, engine pair: 1 s against 3.2 s at equal capture time, rendered by the engine

Fork measurement for the root, 05:06-05:35: this file, [rig/enginepair.py](rig/enginepair.py),
[rig/results-engine-pair.json](rig/results-engine-pair.json). Author-run, not reviewed; no source changed, nothing committed, rig
not touched. Engine `strehl 0.1.0-alpha.6 (3fa3a84c3c2b)`, GPU fold, the desktop's settings (`rig/render.py`); 16 renders, all exit 0.

**Question.** exposure.md 4b: at equal capture time the 3.2 s stack holds 1.2 to 1.4 times what the 1 s stack holds, in a unit
blind to member placement and to the fold. Does the engine's picture show it? (B1 / B2 / B3 = 0.06-0.15 / 0.15-0.30 / 0.30-0.50.)
**Answer.** Yes, in every band, and by more than the light: 1.2 to 2.1 times in B1 and B2, 2.3 to 3.0 times in B3 (fold only,
signal-to-noise power); 2 to 4 times as shipped. Most of the excess is not photons: at 1 s the pixel-shift gate refuses 107 of
121 groups, 56 planes are folded as one demosaiced shot, and the render is worse than the same stack folded from first shots alone.

## 1. What was run

- Inputs: `dense-f8` (1 s, ISO 100, f/8, 56140..56860 step 6, 121 planes, four chunks, 872 s) and `dense-f8-long` (3.2 s, same
  span, step 13, 56 planes, two chunks, 890 s); folders in the JSON.
- **Change to the brief:** not rendered per chunk. A 256 px tile here spans about 330 lens units of depth and a 1 s chunk 180,
  so the per-chunk rule leaves no whole tile (DERIVED, not counted). `python enginepair.py merge <tag>` joins a tag's chunks
  into one stack folder outside `caps/` (hard links under new ordinal names; the journal's `capture_buffered` events and the
  receipts renamed to match). The engine read 121 and 56 four-shot groups and folded 61 + 60 and 28 + 28 planes.
- `python enginepair.py render <tag>` with `EP_ARM` unset (fold only: `STREHL_FRAME_PARITY=even|odd STREHL_OPTICAL_RESTORE=off`),
  `-member1` (`STREHL_PIXEL_SHIFT=member1`), `-measured` (`STREHL_PIXEL_SHIFT_ASSEMBLY=measured`), `-shipped` (restoration on);
  then `python enginepair.py measure <json>` per arm. Unit: green of the two half masters, Hann window, signal =
  cross-spectrum, noise = `auto - cross`, over the squared mean, pooled sum / sum, 95 % bootstrap over tiles; long over dense.
- **Tiles.** Set A, strict: the reductions' 256 px tiles, unclipped, through-focus peak 40 units inside the whole span and the
  curve under a quarter of its peak at both ends, in both stacks: 14 pass, **11** of them lit (over 100 DN at 1 s). Set B, wide:
  128 px tiles chosen on both stacks' cross power alike: **99** of 2820; neighbours are not independent (intervals too narrow).

## 2. Controls (run first; default arm unless said)

| Control | 1 s | 3.2 s | Reads |
| --- | --- | --- | --- |
| A half against itself, largest noise / signal | 1.4e-17 | 9.7e-18 | wiring holds |
| Even half of a tile against the odd half of another, cross / signal, five bands | -0.006..+0.003 | -0.004..+0.006 | zero |
| Ground; lit tiles without detail (80 each): cross power over set A's signal power, B1 to B3 | under 5e-6; 4e-5 | under 6e-8; 2e-5 | no signal |
| Lit tiles without detail against their own noise, B1 / B2 / B3 | 0.16 / 0.03 / 0.01 | 0.97 / 0.13 / 0.02 | not zero |
| Ring 0.44-0.50 (above the optics) on set A, signal / noise | +0.4 | 0.0 | no signal at 3.2 s |

Against its own noise a blank lit tile is not zero in B1: the fold averages every plane there, the noise is tiny, and what is
fixed on the sensor and common to both halves reads as signal (the ring's +0.4 at 1 s likewise: the single-shot planes'
demosaicing). **Unit check:** on blank lit tiles with every group folded alike (member-1 arm), noise long over dense is 0.75 /
0.72 / 0.74 (MEASURED); the open shutter times give 0.68 (DERIVED). Inverted: 1.34 / 1.39 / 1.36, as exposure.md 4b (1.2 to 1.4).

## 3. Long over dense, fold only, the engine's default four-shot handling (MEASURED)

| Band (cycles/px) | S/N power, set A | S/N power, set B | Delivered signal amplitude A / B | Noise at matched signal A / B |
| --- | --- | --- | --- | --- |
| B1 0.06-0.15 | 2.06 [1.87, 2.35] | 1.45 [1.16, 1.88] | 1.02 / 1.01 | 0.48 / 0.69 |
| B2 0.15-0.30 | 1.44 [1.28, 1.68] | 1.20 [1.07, 1.34] | 1.06 / 1.07 | 0.70 / 0.83 |
| B3 0.30-0.50 | 2.29 [1.84, 2.88] | 2.99 [2.62, 3.39] | 1.11 / 1.12 | 0.44 / 0.33 |
| 0.15-0.23 | 1.40 [1.22, 1.70] | 1.14 [1.00, 1.30] | 1.05 / 1.06 | 0.71 / 0.88 |
| 0.23-0.30 | 1.53 [1.35, 1.77] | 1.35 [1.22, 1.51] | 1.09 / 1.11 | 0.65 / 0.74 |
| Ring 0.44-0.50, noise power only | 0.44 [0.34, 0.53] | 0.31 [0.25, 0.37] | no signal | |

Per capture second: x 0.980. By tone: in the JSON. The long stack delivers more signal, not less, although its halves are at
step 26: the 1 s stack's single-shot planes are softer. Noise at matched signal is one over the S/N ratio.

## 4. The gate (MEASURED, the default arm's logs)

| | 1 s, 121 groups | 3.2 s, 56 groups |
| --- | --- | --- |
| Passed (assembled by the gate); refused | 14; 107 | 32; 24 |
| "offsets unmeasurable (too little scene structure)" | 65 | 0 |
| "do not cover the four CFA parities", no slip named (offsets read as zeros) | 17 | 0 |
| The same, "a shot slipped by a whole photosite" | 14 | 11 |
| "witness pairs misregistered" (median, photosite); "witness tiles disagree locally" | 3 (0.26); 8 | 12 (0.22); 1 |
| Rebuilt from measured positions; variance against an assembled plane | 51; median 1.51 (0.70-2.01) | 24; median 1.04 (0.87-1.30) |
| Not rebuilt ("no member could be placed"), folded as member 1 | 56 | 0 |
| Per chunk: refused / planes; unmeasurable; not rebuilt | 31/31, 27/31, 25/31, 24/28; 14, 21, 14, 16; 22, 12, 10, 12 | 14/28, 10/28; none; none |

The 1 s stack fails on measuring the offsets, not on movement: 82 of its 107 refusals (ARGUED for the 17). Of its 39 measured
groups 25 were refused for movement, against 24 of 56 at 3.2 s; the 39 are the groups with most structure, so not a clean rate.

**Correction (2026-12-11).** "Refused for movement" overstates it. The witness behind the
"misregistered" and "local" tests reads a pair's shift 1.283 +- 0.005 times too high on the 1 s
stack (1.320 on the 2 s product stack), by a factor that depends on the detail (`2 pi f / sin(2 pi
f)`); three of the 1 s stack's "misregistered" groups pass when it is divided out
([p4a.md](../frontier-impl-2026-12-10/p4a.md), "Rework after review", section 6; MEASURED; the
mechanism VERIFIED in [reviews/p4a.md](../frontier-impl-2026-12-10/reviews/p4a.md), second review,
finding 4). The engine's windows measurement built for P4 places all 121 groups of the 1 s stack
([p4b.md](../frontier-impl-2026-12-10/p4b.md), "Bar 6").

## 5. What the four shots are worth in each stack (MEASURED, set A; B1 / B2 / B3)

| | 1 s | 3.2 s | Long over dense, set A; set B |
| --- | --- | --- | --- |
| S/N power, default | 472 / 127 / 6.8 | 974 / 182 / 15.6 | 2.06 / 1.44 / 2.29; 1.45 / 1.20 / 2.99 |
| S/N power, every group from measured positions (the same 56 cannot be placed) | 477 / 133 / 6.6 | 998 / 188 / 12.7 | 2.09 / 1.41 / 1.93; 1.40 / 1.00 / 2.32 |
| S/N power, every group as its first shot | 777 / 172 / 7.5 | 422 / 67 / 2.9 | 0.54 / 0.39 / 0.39; 0.59 / 0.40 / 0.31 |
| S/N power, as shipped | 233 / 46 / 5.9 | 771 / 168 / 15.3 | 3.32 / 3.65 / 2.59; 1.95 / 2.74 / 2.74 |
| Default over first shot: S/N on detail | 0.61 / 0.74 / 0.91 | 2.31 / 2.69 / 5.30 | |
| Default over first shot: noise on blank lit tiles | 1.06 / 1.19 / 1.46 | 0.28 / 0.43 / 0.83 | |
| As shipped over fold only: S/N | 0.49 / 0.37 / 0.86 | 0.79 / 0.93 / 0.98 | |

- At 3.2 s the engine turns four shots into S/N (2.3 to 5.3 times one shot). At 1 s it does not: 0.6 to 0.9 of one shot on
  detail, and more noise than one shot on blank tiles.
- Blank lit tiles, noise long over dense, default arm: 0.20 / 0.26 / 0.42; the light alone gives 0.68. The gate's mix under equal
  weights (14 assembled, 51 rebuilt at 1.5, 56 single shots at 4 times an assembled plane's variance, against 32 and 24 at 1.04)
  gives 0.26 (DERIVED). The engine's own note (`demoted-noise.rs`, Q26, `STREHL_DEMOTED_NOISE` default off) says single-shot planes
  among assembled ones win the selection on plain ground; here they are 46 % of the planes (ARGUED as the rest; not tested).
- The first-shot arm inverts on detail (0.4): its `auto - cross` is mostly demosaicing that differs from plane to plane, which
  falls with the number of planes, not with the light. On blank tiles the same arm follows the light (section 2).
- As shipped the gap widens: the restoration costs the 1 s stack half to two thirds of its S/N in B1 and B2, the 3.2 s stack little.
  It adapts to each half's noise, so part is the halves restored differently (ARGUED); the ring reads signal in this arm (11.9).

## 6. How it can be fooled, and what was not done

- `auto - cross` holds election differences, half-to-half misplacement (0.012 and 0.020 px at the median) and the mix of plane
  kinds, not only sensor noise; not separated on detail. In B1 the S/N is 400 to 1000, so its noise is surely not photons.
- The halves are at step 12 and 26 (0.59 of the finest band's width at 3.2 s); the full stacks differ less. The stacks were shot
  70 minutes apart (focus drift 1.3 to 3.2 planes, lamp unsteady during the 1 s stack); tiles are compared by position.
- Set A is 11 tiles on one strip of the head; set B admits tiles partly out of the span; they disagree in B1 (2.06 against 1.45).
  One subject, aperture and night: the gate's failure at 1 s (about 460 DN on the selected tiles) is UNVERIFIED elsewhere.
- Not done: per-chunk renders (joined instead; a join's cost not tested); depth from the engine's `result.depth.tif` (not written
  by these renders; the reductions' curves were used); an arm in which the 1 s groups pass the gate (no switch); independent
  review. Cleaned up: 16 render folders, two caches, joined folders and logs deleted; `caps/` unchanged (counts and bytes).

## 7. What it means

- **C1 (exposure by capture time).** Holds in the rendered picture, fold only and as shipped, in every band: the engine as it is
  rewards the longer shutter more than the light does. In B2, the band of the real fine detail, the size (1.2 to 1.4) is the
  fold-free one. That many short planes beat few long ones above 0.2 cycles/px (fusion.md 3.7) is not what the engine does
  today: at 1 s it loses the groups before the fold sees them. With the gate repaired: UNVERIFIED.
- **P4 (member placement before the exposure rule changes).** At 3.2 s placement is good enough for the engine to use the four
  shots: 32 of 56 pass, the other 24 are rebuilt at 1.04 times an assembled plane's variance. At 1 s the limit comes before
  placement: offsets unmeasurable on 65 groups, read as zeros on 17 more. P4 should measure separately the level at which offsets
  become measurable (between 1 s and 2 s here; the 2 s product stack had 1 such group in 52) and placement above that level.
- **Candidates this exposes (not built, not tested):** offsets for a dim group taken from its neighbours or the stack's fit
  instead of demoting it; `STREHL_DEMOTED_NOISE=model` where many groups are demoted; the restoration's cost on a noisy stack.
