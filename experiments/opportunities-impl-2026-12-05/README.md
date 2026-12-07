# Improvement survey 2, implementation round (2026-12-05)

The implementation of [the second improvement survey](../../docs/proposals/2026-12-improvement-opportunities-2.md),
in the order of its section 15.1, most promising first. This file is the round's record: what
was built, what was measured, with the commands, and what was decided. Commits are on
`origin/main`.

## Inputs

| Name | Capture | What |
| --- | --- | --- |
| green-and-gold f/5.6 | `D:/StrehlCaptures/stack-1796516720085-650` | The owner's stack of 2026-12-05: 135 four-shot planes, step 6, lens 22621-23422, 0.4 s, ISO 100, highlight groups at 1/15 s every second plane, 994 s |
| green-and-gold f/7.1 | `D:/StrehlCaptures/stack-1796525577952-1937` | The same plan through the product path ([rig/stack.py](rig/stack.py)) at f/7.1, 0.6 s, highlights 1/10 s, marks 7 units lower (22614-23415), 1110 s |
| green-and-gold f/8 | `D:/StrehlCaptures/stack-1796523890415-1937` | The same at f/8, 0.8 s, highlights 1/8 s, marks 10 units lower (22611-23412), 1187 s |
| green scarab | `D:/StrehlCaptures/stack-1796268703331-23913` | The 2026-12-04 subject of the specular plan, 182 planes |

The two stopped-down captures were taken by this round with the lamp on, at the exposure that
matches f/5.6 (one stop less light, twice the shutter for f/8; two thirds of a stop and 0.6 s for
f/7.1), and the mark offsets the survey measured for best focus (section 3.4: 10 to 14 units at
f/8). The rig was put back after each (`stack.py restore`: marks, f/5.6, 0.4 s, highlight 1/15 s,
lamp off). [rig/series.jsonl](rig/series.jsonl) holds each run's start and end state.

## Instruments

- `STREHL_HALVES_DUMP=<dir>` (engine, committed 9cd81f5f7): the two finished half-stacks the
  engine already builds for restoration, written as float planes before restoration and colour.
- [analysis/halves.py](analysis/halves.py): per 128 px tile and per ring of spatial frequency,
  noise = power of (even - odd)/2 and signal = Re(E conj O) (cross power, which independent noise
  does not enter), as ratios to a reference arm with a bootstrap error over tiles. Tiles are
  classed once on the reference: subject (mean over 3 % of the 99.5th percentile), dim (0.3-3 %:
  shadowed legs, setae against the ground), ground (under 0.3 %). Control: an arm against itself
  reads 1.000 everywhere (each run prints it). What fools it: the halves fold N/2 frames, and a
  change that moves detail between the halves reads as lower cross power.
- [analysis/render.py](analysis/render.py): one CLI render under named switches with every
  caller `STREHL_*` cleared, `STREHL_PIXEL_SHIFT=remosaic`, a private cache per capture,
  `RAYON_NUM_THREADS=32`, `STREHL_PYRAMID_WORKERS=32`;
  `strehl stack <capture> --merge pyramid --srgb --out result.tiff --linear-master master.tiff`.
  Its wall times were not taken as performance figures.
- [analysis/fmt-mine.py](analysis/fmt-mine.py): rustfmt's verdict on the changed lines only,
  for files that were not rustfmt-clean before this round.

Result files are in [results/](results/) (rings in cycles per plane pixel: 0-.02, .02-.05, .05-.1,
.1-.2, .2-.3, .3-.4, .4-.5).

## E2: the ensemble gate's coherence thresholds scale with depth (default on, 9cd81f5f7)

A component common to all N frames reads about 1 + N s^2/sigma^2 in either coherence test, so at
fixed thresholds a deep stack kept selecting on structure far weaker than its noise.
MEASURED on the green-and-gold f/5.6: the 135-frame pass averaged 19.6 / 0 / 0 / 0 % of bands 0-3
where its 17-frame preview averaged 69 / 59 / 29 %. With each coherence threshold t taken to
1 + (t - 1) max(1, N / 17), the pass averages 64.6 / 54.8 / 12.5 / 0.3 %.

MEASURED, half-stacks, `STREHL_ENSEMBLE_N_REF=17` against unset (the old build):

| Subject | Class | Noise ratio by ring | Signal ratio |
| --- | --- | --- | --- |
| green-and-gold | ground (495 tiles) | 0.637, 0.546, 0.551, 0.692, 0.907, 0.981, 0.984 | 1.000 |
| green-and-gold | subject, dim | 1.000 | 1.000 |
| green scarab | ground | 0.601, 0.353, 0.372, 0.542, 0.872, 0.991, 0.998 | ~1.000 |
| green scarab | dim | 0.963-0.999 | ~1.000 |
| green scarab | subject | 1.000 | 1.000 |

In the full linear master one pixel of 60.2 M moved by more than 1 % of the 99.9th percentile (a
glint at 3.5x it); restoration chose the same target (0.58 px). The SDR result keys the ground to
black, so the gain shows in the linear master, Develop and HDR output. Cost: two multiply-adds per
level and test (ARGUED; no timing taken). `STREHL_ENSEMBLE_N_REF=off` VERIFIED pixel-identical to
the previous build on result.tiff and on the half-stacks; the default build VERIFIED identical
to the env-set arm.

## E1: the noise unit's 1 DN^2 floor (an option, not the default, f23d1078b)

`STREHL_NOISE_UNIT_MIN` now sets the floor on every consumer: the CPU fold's evidence pool and
ensemble z, the device fold (`fold.wgsl` reads it as `g.y`), session fusion and the tile dump.
`on` is 1e-6. VERIFIED: GPU and CPU fold masters with `on` bit-identical; the default build's
half-stacks identical to the previous build; device parity tests pass; session fusion matches
the ordinary merge with `on` as well.

MEASURED, green-and-gold f/5.6, `on` against the default, E2 on in both, GPU fold:

| Class | Noise ratio by ring | Signal ratio by ring |
| --- | --- | --- |
| ground | 0.565, 0.506, 0.670, 0.872, 0.975, 0.993, 0.989 | 0.999-1.011 |
| dim | 0.989-1.003 | 1.000-1.002 |
| subject | 0.943, 0.991, 0.987, 0.996, 1.0, 0.999, 0.999 | **0.993 +- 0.004**, then 1.001-1.003 |

The pixels that moved more than 1 % of the 99.9th percentile (91,526 of 60.2 M) are almost all in
the bright specular stripe: their median change is 0, 1st and 99th percentiles -7 % and +3.8 %,
and the stripe's high-frequency power is +2 %.

Why not the default: the synthetic test that pins pooled evidence
(`pooled_evidence_and_a_weighted_base_remove_the_glow_around_bright_detail`) measures, off -> on,
glow beside bright bars 0.94 -> 0.52 DN but the bars' level error 8.6 -> 16.3 DN of 1000: narrow
bright detail on dark ground comes out dimmer, which is the subject's lowest-ring 0.993 above.
ARGUED cause: with the true unit, a coarse band's own energy (focus-blind; a defocused frame's
blur can raise it) weighs more against the finer bands' focus evidence in the pool. A version that
keeps the pool's balance and corrects only the floor comparison is the next thing to try; the
pool's ratio would need retuning against the same test.

## E3: each band's measured noise in model units, in every render (734175c38)

At the finish, per level, the median of `zsum / N` (each coefficient's mean band energy across
the frames, in the injected model's noise units) over the coefficients all three ensemble tests
leave at their null, on a regular subsample of about 1 M. The run log's ensemble lines carry it
as "measured noise X of the model". The tests that pick those coefficients are scale-free
ratios, so the pick does not set the scale. Plant (unit test): told twice the variance, a pure
noise fold reads half. CPU and device folds report the same (one computation in
`finish_plan`); the subsample reads the same as the full median to three decimals.

MEASURED, green-and-gold f/5.6 (preview pass, then main pass):

| Floor | Band 0 | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- | --- |
| default (1 DN^2) | 0.265, 0.268 | 0.024 | 0.005 | 0.001 | 0.001 | 0.000 |
| `STREHL_NOISE_UNIT_MIN=on` | 0.266, 0.269 | 0.425, 0.428 | 0.430, 0.424 | 0.509, 0.527 | 1.03, 0.86 | 1.18, 1.20 |

Band 0 reproduces the review's 0.27 (read from a dump) independently. With the default floor the
clamp inflates the unit 40x to over 1000x on the averaged dark ground of bands 1 to 5. In true
units the model overstates an assembled plane's noise about 4x at band 0 and 2x at bands 1 to 3;
bands 4 and 5 average under 2 % of their coefficients, and some of those may hold structure.
Scaling the floor by this figure (E3's apply half, effort M) is not done; with E4's green twin it
is the route to a gate at the measured noise.

## E10: the selection weight's lower bound exp(-60) (default, 241d486ff)

`exp(-80)` times a coefficient over the 65,536 numerator scale was subnormal for every
coefficient under 43 DN, so a device that flushes subnormals changed 3.5 % of samples by up to
6,213 DN. The lower bound is now -60 (`WEIGHT_LN_MIN`; the shader's `clamp80` matches); the
upper stays at 80, because lowering it would weigh the two sharpest frames of a strong edge
alike (the review's "+-60 loses no selectivity" holds for the floor, not the cap). At the
default exponents the new bound binds only where a frame's excess is under 3.5 % (p 8) or
0.14 % (p 5.6) of its floor.

MEASURED, green-and-gold f/5.6, CPU fold before and after ([results/e10.json](results/e10.json)):
half-stack noise and cross power 1.000 in every class and ring; 99.4 % of master samples differ
at the 1e-6 level, 48 ppm by more than 1 DN of 16,383, 4 ppm by more than 4 DN, 6 samples by more
than 16 DN (the largest a near-black pixel, 0.0069 -> 0.0059 of white). The review's prediction
"all under 1 DN" is refuted for those 48 ppm. GPU and CPU masters after are bit-identical.
The test `an_insignificant_coefficient_collapses_to_a_plain_mean` moved to exponent 7 and
z = 0.015 / 0.03: at exponent 8 and z = 0.01 / 0.02 the shipping weights now sit at the bound,
equal, so its potency check could not hold.

## E5: electing on the neighbours only (option, not the default)

`STREHL_ENERGY_LOO=on` removes each coefficient's own square (the 5 x 5 binomial's 14 % centre
tap) from the energy its weight is elected on, rescaled by `1/(1-c)` so white noise keeps its
expectation (unit test; the degrees of freedom move from 13.37 to 13.43). CPU fold only.

MEASURED, green-and-gold f/5.6, CPU fold, half-stacks against the default
([results/e5.json](results/e5.json)), rings coarse to fine:

| class | noise power | cross power |
| --- | --- | --- |
| subject | 0.90, 0.85, 0.72, 0.66, 0.57, 0.57, 0.62 | 0.95, 0.92, 0.88, 0.85, 0.78, 0.71, 0.67 |
| dim | 0.99, 0.63, 0.52, 0.37, 0.34, 0.34, 0.43 | 0.95, 0.92, 0.89, 0.82, 0.73, 0.63, 0.53 |
| ground | 0.80, 0.78, 0.71, 0.74, 0.92, 1.15, 1.44 | 0.97, 0.94, 0.90, 0.87, 0.81, 0.73, 0.67 |

A frame's noise in one half cannot raise the other half's content, so the lost cross power is
lost shared detail, not removed self-bias (ARGUED from the instrument's construction). The
centre tap carries the election's localisation: without it the weights follow the neighbourhood
and fine detail is averaged with defocused frames. Refused as a default. The survey's stronger arm
(elect on one green of each four-shot pair, apply to the other) keeps the centre's signal with
independent noise; it needs a second luma through the fold and is not built.

## E3, the apply half: scaling band 0's model by the measured unit (refused)

`STREHL_BAND_NOISE_SCALE=a,b,...` multiplies band k's noise model (every use of `beta_k`: the
floor, the pooled evidence and the ensemble z) by the k-th factor. CPU fold only. MEASURED,
green-and-gold f/5.6, half-stacks against the CPU default ([results/e3a.json](results/e3a.json)),
rings coarse to fine:

| arm | subject noise | subject cross power | ground noise |
| --- | --- | --- | --- |
| band 0 x 0.265 | 1.00-1.13 | 1.003-1.029 | 1.37, 1.62, 1.80, 2.16, 2.49, 2.44, 2.46 |
| band 0 x 0.5 | 0.98-1.04 | 1.001-1.013 | 1.29, 1.51, 1.65, 1.92, 2.17, 2.13, 2.13 |

The coarse rings move too because the coarse bands pool band 0's evidence. Up to 3 % of subject
detail for two to two and a half times the ground's noise: refused, the ground must stay black.

The arm also shows the E3 report misread band 0 here. Its "measured noise" stayed at 0.319 in
both arms. An unclamped reading would have gone to about 1.0 and 0.53. So even band 0's null
coefficients sit mostly under the 1 DN^2 unit clamp on this dark ground, and 0.265 measures the
clamp, not a model four times too high (MEASURED; the report's doc now says so). The survey's
"the gate runs near four times the true noise power" is not supported by this reading.

## I6: the stand's stillness in every render (default, report only)

Each render now prints a `stillness` line. Every group measurement the render already made
places members 2-4 against member 1 (integer offset plus sub-photosite residual). The actuator's
own error is the same at every plane and the stand's motion is not. So each member's mean placement
over the stack is removed, and what is left is reported as rms across and down. Base groups' members
average their exposure; a highlight group's members are frozen samples. A group counts only with
the parities covered and every fit's structure above 0.9. A tier needs 8 groups. The cost is a
pass over the cached measurements, nothing per pixel.

MEASURED, green-and-gold f/5.6 (prototype on the group journal, then the render's own line,
identical): base members 0.057 / 0.051 px rms across / down (135 groups); highlight members
(1/15 s) 0.086 / 0.075 (68 groups). Control: the per-member mean placements of the odd and even
planes agree to 0.027 / 0.021 px (base) and 0.017 / 0.014 (highlight), so the actuator's term is
stable and is what gets removed. Unit test: planted offsets alone read zero, planted +-0.1 /
+-0.05 px read back exactly. The survey's figure for the fast motion was 0.08-0.10 px rms.

## The byte-freeze moved with E2 and E10 (re-baselined, 63cd12cb7)

`tests/byte-freeze.rs` failed on `coffee-bean-20-gate2-pyramid` and its sidecar row. With
`STREHL_ENSEMBLE_N_REF=off` alone the hash moved again (to 2C521ED3...). With that **and**
`WEIGHT_LN_MIN` back at -80, all five rows held at their 2026-11-08 baselines. So the freeze was
intact before this round, and these two default changes are the whole move. E2 alone changes
0.087 % of that 20-frame render's samples (max 242 of 65,535). Both rows were re-baselined with the
attribution in their `why`. The four new fold switches joined `RENDER_ENV`. Eight `strehl-cli`
library tests fail on this host because they need a harness environment (`STREHL_GREEN_PROBE_OUTPUT`,
`STREHL_DEFECT=off`). They are independent of this round.

## C16: `strehl run-report <capture> [--groups <journal>] [--json <file>]`

One row per buffered group joined from `events.jsonl`: plane, tier, shutter, target, seconds from
the run's start, the focus move's time, the camera's group time, members, the retake number and
reason the journal announced before it, and its fate. **Kept** means the last complete group of its
plane and tier, which is what the render folds; earlier ones are **superseded**. With `--groups`,
each row also gets its members' largest distance from the tier's mean placement, read from the
group journal. A summary follows: groups per tier, kept, retakes by kind (the reason's words, its
numbers dropped), median camera time, error correction and the camera's power age (B1). It only
reads. VERIFIED on three captures: green-and-gold (203 groups, all kept; placements 0.05-0.12 px);
stack-1795947971615-23060 (324 groups, 55.6 min); stack-1795300522964-6430 (260 groups, 49 retakes:
2 for witness-pair misregistration, 47 for local tile disagreement; 211 kept, as its 211 planes).
Older journals do not record the exposure in `capture_buffered`; their shutter column reads `-`.

## C17: a temperature in the A7CR's maker note (not found)

ExifTool (run as a program; no source read) names no temperature for the ILCE-7CR. I restored
member 1 of 12 groups across a 55-minute capture from their archives and dumped every undecoded
Sony 0x94xx byte. Many bytes trend with time, and most are counters. The test that separates a
temperature from a counter is that a temperature falls while the camera is off. So the same bytes
were read at the first and last frame of eight captures over eleven days. `Tag940e` 0x0b6b is the
best candidate: 56 on a cold morning, 88 -> 93 through a long capture. But it sits in a table
repeated every 0x34 bytes, and the same slot read 71 at six frames over 3.3 hours. A fixed offset
is therefore not the current reading (UNVERIFIED which record is the latest). I13's hot-site
thermometer remains the way to read sensor warmth from the frames.

C13 was found mostly present: every group reply already carries the camera's member timeline
(`progress`: member counter and buffer state against seconds from the group's start, at the
bridge's polling interval) and the journal keeps it under `capture_buffered`; only an absolute
start time is missing (`unix_ms` there is the journal time, after transfer). Not changed.

## Desktop defects X56, X57, X58, X59, X60, X62, X2/X61 (merged 7e6a01519)

Built by a delegated agent in a worktree (branch `ui-defects-2026-12-05`, eight commits) and
merged here: an over-limit saved render opens with a note in Checks; a failed render shows why
it stopped (from the log's last 64 KiB) and offers "Render again on the CPU"
(`STREHL_GPU_FOLD=off`); "Shoot again with these settings" applies the stack's plan (shots,
exposure, aperture, rig settings, highlight groups, subject outline, both marks), each step
checked against the host's capabilities; the engine's reason tokens are percent-encoded, so
"remainder [-1.81, -4.47] px" survives, and older logs are decoded by a stated heuristic; the
export history scrolls and keeps an actions column; the four-shot row names its planes; the rig
strip takes the plan's names. Its checks: `cargo test -p strehl-ui` 1648 passed, clippy
`-D warnings` clean, offscreen screenshots before and after on the owner's saved runs (read
only). UNVERIFIED: X57 against the live host, a CPU re-render run to completion from the sheet,
scrolling the history to its fourth row.

## Aperture: f/7.1 and f/8 against f/5.6 on one subject

MEASURED, half-stacks rendered with the old gate (E1 and E2 off) so the arms differ only in the
capture; tiles classed on f/5.6, the stacks registered to within a pixel of each other:

| Arm | Subject signal ratio by ring | Subject noise ratio by ring | Capture time |
| --- | --- | --- | --- |
| f/7.1 | 1.025, 1.019, 1.069, 1.157, 1.277, 1.318, 1.351 (+- 0.02 to 0.10) | 1.20, 0.63, 0.81, 1.03, 1.09, 1.15, 1.16 (+- 0.1 to 0.3) | 1110 s (+12 %) |
| f/8 | 1.076, 1.056, 1.115, 1.204, 1.344, 1.423, 1.404 (+- 0.03 to 0.10) | 2.63, 0.72, 0.74, 0.77, 0.72, 0.74, 0.77 | 1187 s (+19 %) |

Dim tiles (legs, setae): signal 1.04-1.48 at f/7.1 and 1.13-2.08 at f/8. Restoration picked
0.59 px at f/8 against 0.58 px at f/5.6. Native crops at matched coordinates (pronotum, stripe,
scutellum, leg, tarsus, antenna) look alike at 1:1; at 2x the setae and leg edges are a little
crisper at f/8. This supports the survey's section 3.4 finding (f/7.1 to f/8 give more detail
than wide open on this lens with the converter) with a full stack instead of through-focus
probes. What can fool it: cross power counts any structure common to the halves, and the marks
were moved by the survey's offsets, so the slab covered is close to but not exactly f/5.6's.
The aperture default is the owner's decision (survey 15.2); nothing in the product was changed.

**Owner's decision (2026-12-05): make the aperture configurable.** Built in the desktop
(`capture-aperture.rs`): an aperture picker beside ISO and shutter in Capture's Exposure step,
from the camera's own list, where the host can set it (H24, on the Pi since round 1). A new
aperture keeps the exposure: the base shutter and each highlight shutter move by (f_new /
f_old)^2 to the camera's nearest, the base before the highlight groups when stopping down and
after them when opening up, so the groups stay shorter than the base at every step; a shutter
more than a sixth of a stop off is said. The test shot's levels are read at the aperture set now,
and a calibration taken at another aperture is stale (best focus moves about two planes from
f/5.6 to f/8). The engine already keys its stored blur fits on the f-number. VERIFIED by unit
and workspace tests (the three commands reach a fake host in order; f/5.6 0.4 s with 1/15 s
groups becomes f/8 0.8 s with 1/8 s groups) and an offscreen screenshot of the fixture.
UNVERIFIED: on the rig through the desktop (the desktop build is not installed; the host's
aperture command itself is the one the guide frames and proof picture have used since H24).

## A6: frame j's in-focus mask read where its band is (default)

The defect, VERIFIED by reading and by a unit test: in the in-focus tile fit, frame j's band is
sampled at the predicted shift, but its in-focus mask and glint weight were read at frame i's
sample, and each lives in its own plane's coordinates (off by the shift: up to 7.7 px at a corner
at span 32). `STREHL_ALIGN_INFOCUS_MASK=shifted` reads them at the sample the ordinary map predicts
in frame j; `same` is the first build's reading. Test `frame_js_mask_is_read_where_its_band_is`:
for a whole-cell shift the new reading equals, to the bit, the old reading of a frame j whose mask,
energy and glint holes were first moved into frame i's coordinates; the old path stays bit-exact
against its reference.

MEASURED, both arms solved fresh in a private cache, half-stacks and in-focus reports kept
([analysis/a6-compare.py](analysis/a6-compare.py), [results/a6.json](results/a6.json),
[results/a6-green.json](results/a6-green.json), halves in `results/a6*-halves.json`):

| Stack | Held-out census score (same -> shifted) | Placement change, corner median / max | Tiles moved > 0.05 px | Half-stack signal, shifted / same |
| --- | --- | --- | --- | --- |
| green-and-gold f/5.6 (135) | 0.401 -> 0.403 px | 0.016 / 0.29 px (frames 0-4) | 6308 of 41412, at radius 0.38 vs 0.33, span 16 vs 4 | subject 0.998-1.000, dim 0.996-1.000 (+- 0.001-0.01) |
| green scarab (182) | **0.532 -> 0.523 px** | 0.063 / 0.12 px | 18701 of 60412, span 16 vs 4 | subject 0.997-1.009, dim **1.001-1.034** (fine rings 1.012 +- 0.005, 1.034 +- 0.016) |

The moved tiles are at long spans and large radius, as the review predicted. The tracks score the
same on each other's tiles (a diagnostic, not held out). On the glint-rich green scarab the
census and the fine dim detail improve a little; on the green-and-gold scarab nothing moves beyond
noise. Cost: the tile pass took 5.8 s against 6.0 s (tile-fit thread-seconds 48.8 against 50.1)
on the green-and-gold scarab and 8.0 s against 8.2 s (74.9 against 75.3) on the green scarab;
single runs, so within noise; one index computation per sample. Made the default: the defect is real, the fix is free and nowhere
worse than noise. The solve's cache generation is bumped (4 -> 5), so cached in-focus maps are
solved again once (about 10 s a stack; the follower's survey journal is still used). The
byte-freeze rows run with alignment off or a fixed map and do not move.

## A5: masks rebuilt from the in-focus map, a second pass (refused)

The masks and each tile's starting shift come from the ordinary map, which the in-focus solve
replaces. A5 matters only where the two maps differ by about a survey cell (8 px) or more.
[analysis/a5-ladder-gap.py](analysis/a5-ladder-gap.py) on the A6 reports (common motion removed):
green-and-gold, median 1.4 px, max 4.1 px, no frame over a cell; green scarab, median 11 px, max
29 px, 136 of 182 frames over a cell. So the test was run where it could matter.

`STREHL_ALIGN_INFOCUS_PASSES=2` (align_cmd's `infocus_map`): when the first pass chose its map
and moved some frame more than a cell from the ordinary map, the same solve runs again with the
first pass's map as its starting map (masks, tile starts, the census's other arm), and the second
is kept only if its census is lower on its own tiles. MEASURED on the green scarab against the
default (A6 on): the first pass moved a frame 38.0 px from the ordinary map, so the second ran;
62052 tiles measured (60593 before), 30394 kept (30295, +0.3 %); census on its own tiles 0.539
against the first pass's 0.539 px; not kept; the second pass's map moved no frame more than
2.2 px from the first. Wall time 62.6 s against 51.0 s. The review's criterion (fewer than 1 % of
kept tiles change and the census is equal: drop) is met. Kept as a default-off switch with this
in its documentation; it costs nothing when off and declines itself where no frame moved a cell.

## E11: the device self-test covers the device finish; the restoration's fallback is said

The cached self-test (`strehl-gpu/src/selftest.rs`) compared the fold's accumulators and a CPU
collapse of them, so the device finish the default four-shot render runs (`resolve`, the expand
and clamp kernels, the null-window remainder) was covered only by `#[ignore]` tests. It now also
runs `compare_finish` (12 planes, 257 x 190, 6 bands, 7 frames): the device's `finish_planes`
against `finish_with_report`, bit for bit, with the ensemble report and the averaged fraction. The
verdict file is renamed `selftest2-<key>.ok`, so a device that passed the old scope is tested again
once. VERIFIED: all 15 ignored device tests of `strehl-gpu` pass on this host (release); the
self-test passes; mutation `o = sel + 0.5` in `resolve` (fold.wgsl) makes it fail with "12 planes
257x190: the device finish's planes differ from the CPU's" (exit 101), and restoring the line
passes again (the old self-test could not see this kernel). Cost: once per adapter, driver and
shader; the self-test binary's run went 2.66 -> 2.67 s including device start.

The restoration's device convolution fell back to the CPU without a line
(`optical-restore.rs` `convolve`); it now says once per process why the CPU convolves (the same
bits, slower). Not done from the review's list: an out-of-memory scope on the first allocations
and the raw/colour buffers in `device_bytes`.

## E12: the library's photograph compressed (desktop default; CLI unchanged)

`STREHL_TIFF_COMPRESS=deflate` writes the photograph (the file with a colour profile) with Deflate
and the horizontal predictor, 32-row strips compressed in parallel (`image_out.rs`
`write_rgb16_deflate`); unset or `off`, uncompressed as before. A measurement file (no profile) is
never compressed. The desktop sets it in `configure_render_environment`, so the library is
compressed; the CLI's default is unchanged, because many closed experiments memory-map
`result.tiff` with `tifffile.memmap`. The master is not compressed: the editor decodes it on open,
and a probe of the owner's latest render put the float master's saving at 19 % only.

MEASURED, green scarab, `render.py` (`--srgb`, 32 workers), alternating arms, two each, files kept
([analysis/e12-compare.py](analysis/e12-compare.py)): `result.tiff` 361.3 MB -> 97.4 MB (0.269);
decoded pixels identical (tifffile) in both pairs; `collapse+write` 3.4 / 3.2 s off against 3.3 /
3.4 s on; wall 40.1 / 36.3 s off against 36.9 / 36.6 s on (no cost within noise). On the owner's
latest library render a probe gave 0.62 (345 -> 225 MB): less black in that frame. Windows' own
decoder (WIC, which Explorer and Photos use) reads the compressed file to the same bytes over
sampled rows.

The library thumbnail's fast path seeked uncompressed strips; a compressed file fell back to a
full decode, 0.51 s against 8 ms (MEASURED, release, three reads each,
`thumbnail_timing` in `image-thumbnail-tests.rs`). The thumbnail now decodes only the strips
holding its sampled rows, in parallel, one decoder per worker: 38 ms. Once per photograph (the
explorer caches it) and off the interface thread. VERIFIED: compressed (Deflate with predictor,
LZW) thumbnails equal the uncompressed one bit for bit at a downsampling and a native size; the
byte-freeze test passes (`the_frozen_renders_still_produce_their_recorded_bytes`, 461 s); 1656
desktop tests pass. The 16 photographs already in the library are uncompressed; recompressing them
is the owner's call (about 2 to 4 GB).

## E16: halos at bright edges on the black ground (looked at; nothing to fix on this subject)

The decision record holds a long halo history (SYNTHESIS facts 1145-1406, 1703-1705, 1778,
1841-1901, 1984-1985; disciplines 572, 625, 626, 638): a halo remedy is judged on a picture and on
a control with no defect, never on the metric that names it, and the one shipped correction
(`STREHL_FIX_HALO`) stays off because it erases real detail. The glow beside bright edges was
reduced in November by pooled evidence with ratio 2 (bug-4, 8 px out: 195 -> 100 against 52 in the
frame focused there), so a residual of about twice the in-focus frame remains, which is where E16's
"weakly supported nearer pick" would act.

Looked first ([analysis/edge-crops.py](analysis/edge-crops.py)): the four brightest edges against
dark ground in the owner's latest library render (`strehl-1796517716087-30520-0`, 320 px native
crops at x,y 2134,2588; 3723,990; 4424,2052; 5502,1298), at the file's own values and with linear
values times 6. At 1:1 none shows a halo. Times 6, the elytron rim (3723,990) carries a faint brown
haze 20-40 px wide and the bristles (2134,2588) soft glows, below what the ground key leaves visible,
and part of it may be real defocused structure (OBSERVED). With no visible defect to remove on this
subject, E16 is not built; a subject with a visible rim at 1:1 is the precondition.

## E13, first half: the desktop's reading of the engine log pinned to the engine's source

The desktop reads the render log by line key (26 keys plus the summary's 12), by phrase (20) and
by event name (22). A wording change in the engine silently stopped a desktop check.
`crates/strehl-ui/src/pipeline-engine-contract-tests.rs` reads the engine's non-test sources
(comment lines dropped) and requires each: a key as the start of a string literal followed by `:`,
or alone padded to the column (`"averaged       "` printed by `"{} : {}"`, which the first version
of the checker missed); each phrase verbatim; each event as `event=<name>` or its quoted name.
VERIFIED: passes on main; the mutation "four-shot groups assembled" -> "built" in
`pixel-shift-cmd.rs` fails it naming `" four-shot groups assembled"` (exit 101); restored, it
passes. A doc comment held the same phrase and would have masked that drift, hence the comment
filter. The second half (the merge's facts as events stored with the render: sub-gate share and
blend per band, thresholds, band noise, half-stack noise, fold identity) is not done.

Full desktop suite: 1657 of 1658 passed once, the failure being
`frame_trace::tests::a_run_injects_due_events_at_their_targets_and_writes_once` ("the scrub is not
due yet"), a timing test that passed alone three times and in the previous full run (load-sensitive,
not this change).

## A15: the restoration's one cutoff, split by direction and field

The restoration fits one diffraction cutoff (`fit_cutoff_joint`: one green cutoff, channels tied by
wavelength, free slope and amplitude, cube-root domain, 0.20-0.49 cycles/photosite) to the radial
signal spectrum of in-focus reference tiles. The dump (`STREHL_OPTICAL_RESTORE_DUMP`, an experiment
record; nothing reaches the image) now also carries each tile's reference signal in four direction
sectors (`SpectrumSum::sector_terms`, 0/45/90/135 degrees; unit test: stripes land in their sector
and the sectors weighted by count sum to the radial spectrum).

```
python render.py a15-<stack> D:/StrehlCaptures/<stack> STREHL_OPTICAL_RESTORE_DUMP=<scratch>/<stack>.json
python a15-cutoff-split.py <scratch>/<stack>.json ... --null 200
```

The Python port of the estimator reproduces the render's own fit on its summed spectrum on all three
stacks (0.776 / 0.0010, 0.892 / 0.0004, 0.900 / 0.0060). Direction pairs share the photosite and
resampling responses (0 against 90 degrees, 45 against 135), so the model's approximations cancel
inside a pair. Nulls: a sector fitted on random halves of the tiles; radial and tangential swapped per
tile at random; field thirds as random splits of the same tiles (200 each).

| Stack (build of 2026-12-06) | Whole | 0 / 90 deg | 45 / 135 deg | Radial / tangential | Field thirds, inner to outer |
| --- | --- | --- | --- | --- | --- |
| `stack-1795371396674-6430` (189 tiles) | 0.776 | 0.900* / 0.804 (null +-0.03) | 0.708 / 0.772 (null +-0.03) | 0.724 / 0.740 (null +-0.065) | 0.800, 0.772, 0.732 (null -0.056 to +0.048) |
| `stack-1795433406862-8651` (175) | 0.892* | 0.900* / 0.676 | 0.900* / 0.772 (null +-0.05) | 0.736 / 0.900* (null +-0.13) | 0.900*, 0.896, 0.804 (null +-0.055) |
| `stack-1796516720085-650`, green-and-gold scarab (133) | 0.900* | 0.900* / 0.900* | 0.900* / 0.900* | ceiling | ceiling |

\* the estimator's ceiling (0.90): no roll-off found.

MEASURED:
- **One number does not hold by direction.** On the one stack that fits below the ceiling in most
  splits, horizontal and vertical frequencies differ by 0.096 and the diagonals by 0.064, both
  outside their nulls; the 8651 stack's split is larger. No astigmatism (radial against tangential
  inside the null), as the glints said (survey 2, 3.3).
- **The field softens outward** by 0.068 (6430) and 0.096 (8651), at or just outside the nulls.
- **The estimator is not stable.** The 8651 stack measured 0.776 in the owner's earlier render and
  hits the ceiling now; the 6430 stack read 0.768 then and 0.776 now; the prototype read 0.616 on
  the first scarab and the coin stack 0.537. Both scarab stacks cannot measure at all and are
  restored with the 6430 stack's stored 0.768 (another focus, an older build).
- **Why it cannot see the lens on the scarab:** the green signal stays well above the noise to the
  frequency corners (signal/noise 6.6 at 0.56, 2.7 at 0.66, 1.7 at 0.70 cycles/photosite), where the
  8651 stack is at noise by 0.46. The spectrum's shape in the fit band is the subject's as much as
  the lens's; with a free slope per channel, the cutoff is poorly identified.

DERIVED: the blur has to be measured on a known object, which is A28. Also: a stack at an f-number
with no stored fit (f/8, now offered in the desktop) that also cannot measure is written unrestored
(`Gear::matches` requires the same f-number).

## N13 on the camera: the green-and-gold scarab with a 1/125 s rung (captured 2026-12-06)

E14 traced this subject's highlight damage to clipping in its 1/15 s group. The same plan was run
again on the rig the same night with a second, shorter rung: base 0.4 s f/5.6 ISO 100, highlight
groups every second plane at 1/15 s then 1/125 s (`shorter` 65661), four shots each, 135 planes.

- Capture `D:/StrehlCaptures/stack-1796555766941-2293`: 1,084 RAWs (540 base, 272 + 272 highlight;
  exposures read back from `events.jsonl`: 68 of each shutter), 27 GB, 20.8 min, no retake. The
  earlier plan (one rung) took 16.6 min and 21 GB. MEASURED.
- A deeper plan (1/60 then 1/250 s) was refused at start: it needed 76.33 GB with headroom, with
  76.03 GB free. One attempt stopped at plane 27 when the Pi lost its route to the receiver
  ("No route to host"; the Pi reached the receiver's port again a minute later); its partial
  folders were deleted. A recovered fault clears the marked range and keeps the plan.
- **The clipping is gone.** Sites near the companion's own pin: 3,251,573 on the one-rung stack,
  6 with the ladder fused, 10 with the 1/125 s group alone (the render logs' highlight lines).
  MEASURED.

Ladder on (the default) against `STREHL_HIGHLIGHT_LADDER=off` (the 1/125 s group alone) on this
capture, with `STREHL_HIGHLIGHT_FUSION=off` (base exposure alone) as the referee:

```
python render.py ladder-on-1  <capture> --keep
python render.py ladder-off-1 <capture> STREHL_HIGHLIGHT_LADDER=off --keep
python render.py ladder-nr-{on,off,base} <capture> [arm switch] STREHL_OPTICAL_RESTORE=off --keep
python ladder-compare.py  out/ladder-on-1/master.tiff out/ladder-off-1/master.tiff
python ladder-crops.py    out/ladder-on-1/master.tiff out/ladder-off-1/master.tiff crops.png 1.0 2.0 --white 2.0
python ladder-referee.py  out/ladder-nr-base/master.tiff out/ladder-nr-on/master.tiff out/ladder-nr-off/master.tiff
```

- One scale: the two masters agree within 1 % below the hand-over and within -4 % to +12 % above
  it (binned on the mean of the two). The ladder's reported base ratio (11.3-12.8, not the nominal
  6) is the stored units: the fused companion is stored divided by `scale` (1.95 here) so the
  1/125 s pin fits a u16. MEASURED.
- Detail: on five highlight ridges ranked by difference, the 1/125 s group alone renders four
  of them blocky and smeared, and the ladder keeps their fine texture (native 96 px crops, x4,
  one linear transform per crop from the off master's p98; origins (4512, 2496), (2176, 4512),
  (7232, 3360), (4800, 2112), (7072, 4928)). VERIFIED by eye.
- Faithfulness, restoration off: across the falloff beside a bright stripe (master x 4947-4952,
  y 4620-4650), where the base is valid (green 0.47 down to 0.22, pin 1.41), the ladder reads
  0.500/0.398/0.331/0.297/0.224/0.241 against the base's 0.465/0.374/0.333/0.292/0.239/0.221; the
  1/125 s group alone reads 0.457/0.346/0.280/0.244/0.193/0.186, 15-20 % dark. Over the frame,
  at sites the fusion changed where the base is valid, the ladder is nearer the base in every
  band above 0.1 of the pin (0.5-0.7: green 0.754 against 0.673). Neither is near 1 there (the
  base-alone render is not a clean truth beside its own clipped neighbours). MEASURED.
- Defect, open: the ladder leaves a two-column alternation of about +-0.02 (8 %) on the dark side
  of that edge (green 0.224, 0.241 where the base falls 0.239, 0.221), present before the
  restoration and amplified by it (0.201, 0.232, 0.152): a visible green-yellow zipper at 1:1.
  Followed up below ("The ladder zipper"): the fold makes it, in every four-shot stack; the
  ladder shows more of it. Fix specified, not built.

- Time: the second render pass 37.2 s with the ladder against 22.4 s with the 1/125 s group
  alone (wall 46.6 against 28.4 s), one run each, 03:40 with the household asleep, nothing else
  running. MEASURED, single runs.
- Tone: the subject's diffuse top differs (0.367 on, 0.485 off) and white lands 0.63 stops
  apart (+2.05 against +1.42), because the ladder's brighter (truer) hand-over puts more of the
  subject at 0.95 of the base ceiling (pinned 1.449 % against 1.122 %).

DERIVED: on this subject the ladder is the better render and the 1/125 s rung is what removed the
clipping; the zipper at bright edges is the open defect.

### The ladder zipper: what it is and what it is not

**Corrected 2026-12-06.** The first version of this section (commit `f0f6f8eca`) concluded that
every single frame already carries the alternation. That is withdrawn: its metric reads a smooth
ramp as an alternation. The fold makes the zipper. The fix is specified, with its evidence, in
[the site-lift spec](../../docs/proposals/2026-12-site-lift-fold-spec.md); nothing is built.

Restoration off throughout; GPU fold unless stated; stack
`D:/StrehlCaptures/stack-1796555766941-2293`; "site 3 dark side" is master x 4955-4995,
y 4590-4670.

**The metric.** `analysis/period2.py`: the demodulated second difference
`(-1)^x * ([-1/4, 1/2, -1/4] along x) v`, and the same along y and for the checker, as a fraction
of the box's level. Controls (`python period2.py control`), MEASURED: a planted 5 % alternation
reads 0.0501; a flat field, a 16 % per photosite linear ramp and a 16 % per photosite exponential
falloff read 0.0000. The withdrawn metric, `mean((-1)^x v)` in `zipper-self.py` (deleted), reads
that exponential as +0.0798. Blind spot of the new one: on a sharp real edge or a thin line the
second difference is the structure itself, so blocks on glints read high in every arm; crops
decide those.

**Where it comes from.** Column alternation at site 3 dark side, R / G / B, MEASURED:

| Render | Column alternation |
| --- | --- |
| One frame alone (`STREHL_ONLY_FRAME=86`, plane 87) | -0.1 % |
| Merge, `STREHL_HIGHLIGHT_LADDER=off` | -0.35 / -0.30 / -0.34 % |
| Merge, ladder on | -2.31 / -2.02 / -2.50 % |
| Merge, ladder on, `STREHL_HULL=unclamped` | -22.7 / -17.1 / -34.0 % |

The frames are clean and the merge is not. The input-range hull hides most of what the fold
makes. ARGUED: the ladder shows more of it because its fused frames carry an unclipped, steeper
glow and a wider input range, so the clamp removes less.

**Cause.** DERIVED, then confirmed by the prototype and its placebo below. A colour's four site
planes are one image sampled half a photosite either side of the quad centre, and the fold gives
all twelve planes of a frame one weight map per band. The difference between two neighbouring
sites of a weighted blend contains the change of the weights across that half photosite times the
frames' values; the fold omits it. The omission alternates in sign from site to site and is large
where the weights hand over between frames that disagree by a lot: a defocused glow falling over
a sharp dark surface.

**Ruled out.**

- Each by a render that left the zipper in place, decided by crops (MEASURED): the N11 rebuild of
  refused groups (`STREHL_PIXEL_SHIFT_ASSEMBLY=gated`, identical); the members' residual
  compensation (`STREHL_PIXEL_SHIFT_RESIDUAL=off`); GPU against CPU fold (identical); the ladder's
  rewrite of dark sites (at most 1 DN of rounding); the rung groups' own assembly; `k_var = k`.
- The four-shot data (MEASURED 2026-12-06 with `strehl pixel-shift <capture> --json <path>` over
  the stack's groups and a direct fit of plane 87's four RAW members; the summary scripts were
  not kept): residual after compensation median 0.062 px, p90 0.117; green witness pair shift
  median 0.068 px, max 0.183, and at most 0.04 px on plane 87; member gain mismatch at most 0.2 %
  after the gains the pipeline divides out (those spread 0.83 % in the median, 8.2 % at most,
  within a group); black offsets at most 0.4 DN; no row banding.
- Arms that removed it at a cost, or made it worse (prototypes, not kept; ranked by crops; their
  block counts came from the withdrawn metric and are not repeated here): the fused samples'
  variance times 8 (clean, but the ladder's highlight ridges go soft); a relative variance term;
  the 8x only at the hand-over; folding log-compressed samples (a magenta veil); the election on
  a log-compressed luma (a wider glow); `STREHL_HULL=per-level`; each band's weights evaluated at
  every photosite's own position (a checker pattern beside edges, either sign).
- A notch at the photosite Nyquist frequency on the master, MEASURED: sigma 3 px keeps the
  0.25-0.35 band within 2 % but leaves stripes that hug an edge; sigma 1.5 px removes them and
  takes 28 % of that band. No setting does both.

**Withdrawn** from the first version: "every single frame already carries a coherent column
alternation" (3 %, 8-10 %: ramps read by the old metric); "the zipper is a four-shot alternation
in each frame's own data"; the argued sub-photosite placement difference between members; the
next step of a local correction in the assembly.

**The fix, on a CPU prototype.** `analysis/site-lift-prototype.py` (a patch script against
`f0f6f8eca`; `analysis/patch-revert.py` removes it) folds each colour's four site planes as their
quad mean and three details, with the part of the details that the mean's own gradient predicts
taken out before the fold and put back from the merged mean after it. CPU fold
(`STREHL_GPU_FOLD=off`), ladder on, env `STREHL_TMP_SITE_LIFT`. Site 3 dark side, column, R / G / B,
MEASURED:

| Arm | Hull on | Hull off (`STREHL_HULL=unclamped`) |
| --- | --- | --- |
| Baseline | -2.31 / -2.02 / -2.50 % | -22.7 / -17.1 / -34.0 % |
| `haar`: the change of basis alone (placebo) | -2.31 / -2.02 / -2.50 %; the master equals the baseline, max difference 0.0000 | not run |
| `on`: gradient prediction | -0.02 / -0.02 / -0.00 % | -1.7 / -1.3 / -2.5 % |
| `on-hh`: `on` plus the diagonal term (specified) | -0.02 / -0.02 / -0.01 % | not run |
| `on5`: 5-tap gradient | +0.11 / +0.09 / +0.14 % | -0.5 / -0.35 / -0.7 % |
| `on-mc`: limited slope | -0.60 / -0.53 / -0.64 % | -3.6 / -2.7 / -5.3 % |

- Other boxes, green column, baseline to `on-hh`: dark C (1872, 3488, 1888, 3520) -23.6 % to
  -2.6 %; dark D (5552, 1248, 5568, 1280) +25.6 % to -0.2 %; the line site (4836, 2174, 4852,
  2186) +1.5 % to +1.3 % with its checker +2.2 % to +2.1 % (real line texture, kept).
- Worse in relative terms, at the foot of bright point glints in near-black: glint A (3856, 1168,
  3872, 1184; level 0.0012) +7.4 % to +28.7 %; glint B (6000, 3312, 6016, 3328; level 0.031)
  +16.1 % to +22.9 %. At glint A, at 6x and extreme gain, the lift shows a faint grid where the
  baseline shows stripes; neither shows at a normal white (VERIFIED by eye). Glint B was read
  from photosite profiles only: most of its reading is the real edge of a 3-photosite glint in
  both arms.
- Whole frame, `on-hh` against baseline: 1.6 % of green photosites change by more than 1 %, 0.2 %
  by more than 5 %. Blocks of 16 photosites whose green alternation exceeds 3 / 6 / 12 % of level
  (`period2.py map`): column 894 / 171 / 19 to 698 / 113 / 8; row 445 / 69 / 6 to 320 / 48 / 4.
- One frame alone (`STREHL_ONLY_FRAME=100`): identical with the lift, max difference 0.
- An earlier prototype that clamped the hull in the lifted basis made site 3 worse (-3.1 %, a
  two-photosite staircase): the bounds and the clamp must stay on the site planes.
- Detail: power in bands up to 0.35 cycles per photosite agrees within 2 % in three texture crops
  (4 % in the darkest); above that it falls in two crops (0.47-0.50: 24 and 40 %). A spectrum
  cannot tell a removed alternation from removed detail, so see the known truth below.
- Known truths (`analysis/site-lift-known-truth-test.rs`, two tests for `strehl-core`), MEASURED:
  a smooth glow handing over to a textured dark frame, both free of any period-2 pattern, merges
  with a pattern of 0.0052 (0.0088 with four octaves of texture) on `main` and 0.0001 to 0.0006
  with the prototype; the test fails on `main`, passes with `on-hh`, fails with `haar`. A focus
  hand-over at one brightness with texture of period 2.9 photosites stays within 0.0010 of the
  sharper frame (fraction of the texture's rms) on `main` and 0.0013 to 0.0015 with the lift;
  detail gain in the hand-over 0.8492 and 0.8491.
- Crops (6x, one linear transform per crop): site 3 shows column stripes beside the edge in the
  baseline and none with the lift; the three 64 px blocks that differ most over the frame
  ((4864, 2176), (4288, 4544), (4736, 2240)) show no new pattern. VERIFIED by eye.

Helpers kept for the implementation: `analysis/zipper-arms.py` (render arms and print the boxes),
`zipper-compare.py`, `zipper-crops.py`, `zipper-rows.py`, `zipper-spectrum.py`. The masters were deleted and the tree
holds no prototype code.

## The site lift, implemented (2026-12-06)

Built to [the spec](../../docs/proposals/2026-12-site-lift-fold-spec.md) and on by default:
W1 `ebdacfa16` (transform, CPU fold), W2-W4 `7be711ded` (GPU fold and finish, green view, switch
and register, T9), W6 `9dc07aa0f` (one-pass CPU forward step, timings), W7 (default on).
`STREHL_SITE_LIFT=off` is the comparison arm; anything but `on`/`off` is refused. Twelve-plane
renders say `site lift       : on|off (STREHL_SITE_LIFT)` in their log.

**Deviations from the spec text.**

- T2's bound is 3 ulp, not 2: the change of basis alone measures 3 ulp on random planes; the
  prediction can add one rounding on small planes (17 x 9: 1.5 to 2).
- T6: `the_gpu_fold_is_bit_identical_to_the_cpu_fold` folds four planes and cannot lift, so the
  lift-on arms went to `twelve_planes_fold_bit_identically`, `two_accumulators_fold_two_half_stacks`
  and `the_device_finish_is_finish_with_report` (T7, both hulls).
- `FinishPlan` carries the lift; the device refuses a plan that disagrees with its fold.
- W4: no cache or journal under `STREHL_CACHE_DIR` holds a fold result (warp maps, journals,
  archive records, GPU pipeline caches keyed by the shader's words), so no key needed the lift.
  Checked on stack A: off and on each equal a render from an empty cache (0 samples differ).
- W6 changed the CPU forward step to one pass (below); the GPU keeps the specified two kernels.
  The test `one_pass_forward_is_the_two_pass_forward` holds the two forms to the same bits.

**Gates exercised** (each failed, then the code was put back): the inverse's add-back removed
(T2, T4, T10 fail); the prediction removed both ways, the placebo (T4 fails at 0.0052267457,
the prototype's `haar` bits; T3, T5 fail); the GPU's 1/64 written 0.0156 (every lift-on GPU arm
fails, the four-plane arms pass); T9 with the quad order swapped; the one-pass forward reading
the wrong row below.

**Real-stack checks**, stack A (`D:/StrehlCaptures/stack-1796555766941-2293`), restoration off,
MEASURED: `STREHL_FINISH_CHECK=1` with the lift on, the device finish is bit identical to the
CPU's; CPU fold against GPU fold with the lift on, 0 of 180652032 master samples differ (also
after W6); one frame alone (`STREHL_ONLY_FRAME=100`) on against off, 0 differ; the four-plane
byte-freeze (`STREHL_FREEZE_REQUIRE=1`, release) reproduces every row before and after W7. W7's
build with the switch unset equals the switch-off build's `on` master, and `off` its default
master (0 differ each).

**W3, the desktop** (built from the W7 tree, not installed), VERIFIED: a headless workspace
(`scripts/strehl-control.py launch`, scratch state) stacked A with its own engine in 108 s; the
run's `render.log` says `site lift       : on (STREHL_SITE_LIFT)` and the engine wrote its live
and evidence files. That run's Stack station, drawn offscreen (`screenshot --open-run ...
--route stack --plane-hold 1|68|135`), shows the photograph, every band's kept map and the depth
rail as before. Not drawn: the view during a running stack (the offscreen screenshot opens a
finished run and the agent's preview does not expose the live accumulator surface); T8 holds
the green view that view is drawn from (slot 4, green's quad mean).

**W5 acceptance**, stack A, restoration off, GPU fold, MEASURED (`analysis/zipper-arms.py`,
`period2.py map`); all rows hold and repeat the prototype's numbers:

| Check | Off | On | Accept |
| --- | --- | --- | --- |
| Site 3 dark side, column, R / G / B | -2.31 / -2.02 / -2.50 % | -0.02 / -0.02 / -0.01 % | at most 0.3 % |
| Dark C, green column | -23.6 % | -2.6 % | at most 5 % |
| Dark D, green column | +25.6 % | -0.2 % | at most 2 % |
| Line site, green column, checker | +1.49 %, +2.16 % | +1.32 %, +2.08 % | within 0.3 % |
| Census, green column, blocks over 3 / 6 / 12 % | 894 / 171 / 19 | 698 / 113 / 8 | at most the baseline |
| Census, green row | 445 / 69 / 6 | 320 / 48 / 4 | at most the baseline |
| Unclamped, site 3, column, R / G / B | -22.7 / -17.1 / -34.0 % | -1.7 / -1.3 / -2.5 % | green at most 3 % |
| One frame alone, on against off | | max difference 0 | 0 |
| CPU fold against GPU fold, lift on | | 0 samples differ | bit identical |

Census of green blocks of 16 photosites over 3 / 6 / 12 % of level, off to on, all stacks
(B `stack-1796516720085-650`, C `stack-1796268703331-23913`), MEASURED:

| Stack | Restoration | Column | Row | Checker |
| --- | --- | --- | --- | --- |
| A | off | 894/171/19 to 698/113/8 | 445/69/6 to 320/48/4 | 82/6/0 to 58/5/0 |
| A | on | 1339/249/33 to 1092/171/16 | 669/106/10 to 475/74/5 | 72/4/0 to 51/3/0 |
| B | off | 866/211/36 to 600/110/13 | 455/75/9 to 286/43/4 | 69/9/1 to 54/7/1 |
| B | on | 1296/284/59 to 954/158/20 | 660/113/12 to 441/64/5 | 63/11/1 to 50/7/1 |
| C | off | 6789/1931/269 to 2351/458/64 | 6351/1713/235 to 2148/379/74 | 679/88/21 to 511/72/18 |
| C | on | 6856/1819/261 to 3210/628/84 | 6182/1598/251 to 2668/523/105 | 518/63/7 to 366/46/9 |

Every count falls except C restored's checker over 12 % (7 to 9). Green photosites that change by
more than 1 / 5 / 20 % (`zipper-compare.py off on`): A 1.6 / 0.21 / 0.02 %, A restored
1.9 / 0.28 / 0.03 %, B 1.5 / 0.22 / 0.02 %, B restored 6.2 / 0.40 / 0.03 %, C 8.8 / 3.3 / 0.45 %,
C restored 12.1 / 4.2 / 0.71 %. C changes most because it carried the most zipper (its census
above).

**Crops** (6x, `zipper-crops.py`; linear master, gamma 1/2.2, no white balance; each at a normal
white, the stack's whole-frame green p99.5, and stretched to the crop's own p99.5), of site 3,
glint A and glint B (A, restoration off and on) and the blocks that differ most on each stack.
VERIFIED by eye:

- Site 3: column stripes beside the edge with the lift off, none with it on, both restorations.
- C (both restorations): a column and row grid over the blue-lit scales and the ground beside
  them in the off arm, visible at a normal white; gone with the lift. No new pattern.
- B's block at (4928, 4672), beside a blown highlight: off shows a strong green column zipper,
  on shows a smooth green fringe. The green is in both arms: over 2 x 2 photosite boxes the two
  differ by 0.3 % of level (raw samples 1.8 %), so the lift removed the alternation and kept the
  local mean (`box-mean`-style comparison, not kept). Reported, not a defect of the lift.
- Glint A: the residual of spec section 8 reads as predicted (+7.4 % to +28.7 % green column at
  a level of 0.0012). At a normal white the two arms look alike; at the crop's own stretch the
  glint's foot differs by a pixel or two, no grid. Glint B: no visible change.
- The largest absolute differences over the frame (A, up to 4.0 at levels of 24-28 against a
  white of 0.17) sit inside fused highlight glows; at a white of 40 neither arm shows a pattern.

How each number can be fooled (spec section 1.1). The period-2 metric reads the second
difference, so a sharp real edge or thin line reads as a pattern in every arm (counts biased
up equally in both), and a fix that blurred would lower it too: hence the line site (held within
0.3 %), T10 (fine detail kept, both arms within the test's limits) and the crops. The changed
fraction counts any change, wanted or not: the 2 x 2 comparison at B's block and the crops say
the changes are the period-2 part.

**W6, rule 51**, MEASURED. Release build, `STREHL_FOLD_TRACE=1`, restoration at its default,
pass 1 from an empty `STREHL_CACHE_DIR`, pass 2 reusing it; host idle (1-5 % CPU) before each
render, nothing else running; wall seconds:

| Fold | Stack | Order | Pass 1 off / on | Pass 2 off / on |
| --- | --- | --- | --- | --- |
| GPU | A | off, on, on, off | 100.4, 87.7 / 88.9, 90.6 | 55.5, 50.4 / 51.9, 50.7 |
| GPU | C | off, on, on, off | 83.9, 79.2 / 84.1, 80.0 | 37.1, 36.1 / 38.3, 37.7 |
| CPU | C | off, on, on, off | 256.4, 247.1 / 255.5, 251.2 (+0.6 %) | 206.3, 202.5 / 209.8, 207.6 (+2.1 %) |
| CPU | A | on, off | 222.6 / 228.1 | 185.2 / 190.1 (+2.6 %) |

- GPU fold: no difference above the run-to-run spread. The fold waits on decodes (19 of 28 s
  on A's pass 2) and the device never runs late (drain 0). Device kernel time
  (`STREHL_GPU_PROFILE=1`, A, restoration off): 6282 ms off, 6519 ms on; `site_predict` 136.8 ms
  and `site_haar` 127.4 ms over 135 frames, 2 ms a frame.
- CPU fold: the first build took the prediction out in a second pass (+7 to +8 s on C's
  passes, about 40 ms a frame over 182 frames, single runs). W6 made it one pass: C's pyramid
  stage 186.6 to 191.0 s on pass 2, about 24 ms a frame, the one pass the lift must make over the
  twelve level-0 planes. A ran on before off, which puts any drift on the lift; the first
  build's off-then-on run read +0.8 / +0.6 %.
- Under the spec's stop line (5 % of a render pass) on both folds.

**Open.** The glint-foot residual (spec section 8) stays; its limiter costs the main defect.
Four-plane Bayer stacks share one weight map between their two green sites in the same way:
it shows, and is built as the green-pair lift (next section). The desktop is not installed with
it.

Corrected (2026-12-06, later): "a region-only repair (E4) of a master rendered before this
default folds its region lifted and the rest not" was wrong. A region repair sets
`region_recipe`, and with it colour carry stays off on a four-shot stack
(`colour-carry.rs activate_if_requested`: "region repair is on"), so every depth repair, full or
region-only, folds four planes and the site lift never reaches it. What a region-only repair of a
four-shot render does mix is older: a four-plane region into a twelve-plane master.

## The green pair: the same fold defect in four-plane merges (2026-12-06)

A four-plane (Bayer) merge folds its two green sites, `(1,0)` and `(0,1)`, under one weight map,
as the twelve-plane merge folds a colour's four sites, and misses the weights' change across
their offset in the same way. It reads as a green checker (the two greens offset against each
other) where the fold hands over across a steep ramp; after the Malvar demosaic it is a maze in
green and in the red and blue built from it. Four-plane merges are every single-shot stack and
every four-shot render without colour carry: each depth repair (above), axial colour,
`STREHL_RESTORE`, temporal energy, `STREHL_CARRY_RGB=off`.

Built as the **green-pair lift**, `STREHL_GREEN_PAIR_LIFT` (`d84c099e7`; on by default since
2026-12-07, below): green is
folded as the pair's mean (slot 1) and half their difference (slot 2), less the part the mean
predicts, an eighth of the difference of its central differences along x and y (exact for a
quadratic field: the pair is symmetric about its mean's position), put back from the merged mean
after the collapse; the input-range hull then clamps the site planes, as for the site lift. Red,
blue, weights, election and hull bounds do not change. The GPU kernels `site_haar` and
`site_predict` gained a pair mode. Renders say `green pair lift : on|off (STREHL_GREEN_PAIR_LIFT)`.

**The metric**, `analysis/green-pair.py`: at each green site its value less the mean of its four
diagonal green neighbours, signed `+` on G1 rows and `-` on G2 rows; an offset `a` reads `a`, any
quadratic field 0 (control: flat, ramp, 16 %/px falloff, bowl 0.0000; a planted 5 % offset
+0.049). Blind spot as `period2.py`: sharp real edges read in every arm. Greens sit at x + y odd;
the script's `auto` phase guess chose `even` on stack C and the native stacks (Malvar's green at
a red or blue site carries that colour's Laplacian), which read nonsense, so `odd` is fixed.

**Tests** (`pyramid-site-lift-tests.rs`, `strehl-gpu/tests/fold.rs`): round trip 1 ulp; the
one-pass forward equals basis-then-prediction bit for bit; a quadratic field leaves no
difference (control: 0.1+ without the prediction); known-truth fold, a textured dark frame and a
glow falling along x, pair offset unclamped / input range, MEASURED: one octave off 0.0104 /
0.0103, on 0.00007 / 0.0011; four octaves off 0.0173 / 0.0170, on 0.00065 / 0.00068; fine
detail across a hand-over (period 2.9 px: off 0.0008, on 0.0016-0.0019 of the texture's rms,
limit 0.003; period 6 px: off 0.0054, on 0.0049-0.0051); placebo (basis only equals off, red and
blue bit-identical); green view. GPU: four planes lifted, bit-identical to the CPU in the fold,
two half-stacks and the device finish; writing the WGSL pair prediction as a quarter fails them
(`4 planes, lift true: num[2] differs`). Byte-freeze passes with the switch unset.

**Real stacks**, release build `d84c099e7`, `analysis/render.py`. Pair offset as a fraction of
the box's green level, MEASURED:

| Stack A four-plane (`STREHL_CARRY_RGB=off`, restoration off) | off | on | one frame (100) |
| --- | --- | --- | --- |
| site 3 dark side (4955, 4590, 4995, 4670) | +4.37 % | +0.08 % | +0.04 % |
| site 3 near edge (4944, 4590, 4966, 4670) | +1.10 % | -0.20 % | -0.45 % |
| line site (4836, 2174, 4852, 2186) | -3.26 % | -3.09 % | +1.21 % |
| dark C (1872, 3488, 1888, 3520) | +36.7 % | +3.7 % | +0.9 % |
| dark D (5552, 1248, 5568, 1280) | -85.5 % | +0.2 % | +0.2 % |
| glint A (3856, 1168, 3872, 1184), level 0.0011 | -22.1 % | -41.3 % | -0.2 % |
| glint B (6000, 3312, 6016, 3328), level 0.03 | -43.6 % | -60.0 % | +0.3 % |

Census, 16 px blocks over 3 / 6 / 12 % of level (`green-pair.py map`), and how the blocks move:

| Stack | off | on | blocks over 6 % cleared (on under 3 %) / new |
| --- | --- | --- | --- |
| A four-plane, restoration off | 6212 / 1535 / 284 | 5457 / 1288 / 250 | 186 / 44 |
| B four-plane (`stack-1796516720085-650`), restoration default | 5554 / 1491 / 334 | 4658 / 1151 / 211 | 253 / 31 |
| C four-plane (`stack-1796268703331-23913`), restoration default | 24148 / 11919 / 4245 | 15154 / 5339 / 1353 | 4674 / 336 |
| coffee-bean, native Bayer, 105 frames | 8 / 0 / 0 | 0 / 0 / 0 | 0 / 0 |
| bee-1-cpl, native Bayer, 299 frames | 400 / 22 / 2 | 8 / 0 / 0 | 21 / 0 |

- What A's census keeps is structure, not the defect: the default twelve-plane render of A
  (carry on, site lift on; no shared pair) reads 5255 / 1173 / 208 with the same metric; of the
  1072 blocks over 6 % in both of A's four-plane arms, 951 are over 6 % there too (median on/off
  0.955), and of the 186 the lift cleared, 185 are under 6 % there. One frame reads 1352 / 186 /
  25 because it is softer. On C the median on/off over the blocks over 6 % is 0.39; on the bee
  0.07.
- CPU and GPU folds, A lift on: 0 samples differ. One frame (`STREHL_ONLY_FRAME=100`) on against
  off: 0 differ.
- Crops (`zipper-crops.py`, 6x, white at the frame's p99.5 and at each crop's own): A's dark D
  and site 3, C's blue-lit scales and the bee beside a highlight show a checker or maze without
  the lift at a normal white, none with it. Glint A looks alike in both arms (both carry the
  demosaic's fringe at a blown point). In one persisting block a blown glint shows a dark dot
  with the lift: the twelve-plane reference has it too (green 0.02 there, on -0.01, off 0.15), so
  the off arm had smeared real detail.
- Glint feet read worse, the residual of the site lift's spec section 8, for the same reason.

How each number can be fooled: the census counts real edges in every arm (hence the twelve-plane
reference); a blurring change would lower it too (hence the line site, -3.26 % against -3.09 %,
the fine-detail test and the crops).

**Rule 51**, MEASURED 2026-12-06 23:10 onward, after the owner's game closed (watched for the
whole run; host idle, GPU 1 %, CPU 0-4 % before it). Release build `d84c099e7`,
`analysis/timing-pair.py`: `STREHL_FOLD_TRACE=1`, restoration at its default, arms off, on, on,
off, each pass 1 from an empty `STREHL_CACHE_DIR` and pass 2 reusing it; wall seconds:

| Fold | Stack | Pass 1 off / on | Pass 2 off / on |
| --- | --- | --- | --- |
| GPU | A four-plane (135 four-shot planes) | 79.2, 76.6 / 76.3, 75.5 | 39.0, 38.0 / 38.3, 38.5 |
| GPU | coffee-bean (105 native frames) | 15.1, 14.6 / 14.8, 14.5 | 4.8, 4.7 / 4.8, 4.8 |
| CPU | A four-plane | 168.8, 167.7 / 167.6, 167.9 | 131.4, 131.3 / 132.0, 133.0 (+0.9 %) |
| CPU | coffee-bean | 37.3, 37.3 / 37.4, 37.6 | 30.0, 29.8 / 29.7, 29.9 |

- GPU fold: no difference above the run-to-run spread; the fold waits on decodes (A pass 2:
  19.1 of 27.4 s off, 18.0 of 26.9 s on). The pair adds two kernels over two planes a frame,
  half the site lift's work.
- CPU fold: A's pass 2 +1.1 s over 135 frames, about 8 ms a frame, the one pass over two
  level-0 planes; nothing measurable on coffee-bean. Under the 5 % stop line on both folds.

**Default on** (W7's pattern): unset is on, `off` the comparison arm. The byte-freeze's two
pyramid rows moved and were re-baselined with attribution: each row's own command with
`STREHL_GREEN_PAIR_LIFT=off` reproduces its previous hash exactly (`27077917...`,
`8CC35892...`), with it unset the new one (`F0AA963E...`, `E8BEBDE4...`); the lift changes
3.43 % and 2.27 % of their samples (max 1233 and 417 of 65,535). The three estimator rows
held; all five hold in release and dev. Nine strehl-core tests compare a four-plane `BandMerge`
against folds that never lift (the accumulator-range controls' legacy and f64 references,
session fusion's equivalence to the ordinary merge, which feeds planes in `CfaPlane::ALL`
order); they now build that merge with `.with_site_lift(false)`, since the lift is not what
they test. Every product caller of a four-plane `BandMerge` (the band fold, region repair,
temporal CPU fold, the `blend-render` example) carries the planes as R, G1 `(1,0)`, G2 `(0,1)`,
B, so slots 1 and 2 are the pair everywhere it runs.

**Open.** Session merges (`SessionMerge`, opt-in multi-bracket fusion) have their own fold and
do not lift. Glint feet read worse, as for the site lift. A region-only repair of a four-plane
master rendered before this default folds its region lifted and keeps the rest's old pixels.
The desktop is not installed with either lift.

## A28, first step: the blur from the stacks' own glints -- not possible on these subjects

A15 says the cutoff has to come from a known object. The cheapest known objects on disk are the
glints of the four-shot highlight groups: near-points at the stack's own focus distance and
aperture. `a28-glint-mtf.py` assembles each group four-shot around a glint (members' whole-photosite
offsets found by correlation: (0,0), (-1,0), (-1,1), (0,1) on every group), takes a 32 px window at
the track's best focus, and measures each channel's transfer, with a diffraction cutoff fitted
directly (no free object slope).

```
python ../../improvement-opportunities-2026-12-05/analysis/glint-cache.py <stack> S/index.json S/hl 1 highlight
python ../../improvement-opportunities-2026-12-05/analysis/glint-track.py S/hl S/glints.npz
python a28-glint-mtf.py <stack> S/index.json S/hl S/glints.npz S/mtf.json --s0max 3
```

- Control (Airy points of known cutoff, photosite-integrated, random phases, photon noise, through
  the same spectral code with the 5 px taper): 0.50 / 0.65 / 0.80 read 0.544 / 0.714 / 0.884
  (without the taper 0.512 / 0.670 / 0.818). MEASURED; a proportional bias, correctable.
- **Without an isolation test the measurement reads the neighbours.** On the green-and-gold scarab
  the first pass (71 compact glints) read a transfer of 0.41 at 0.1 cycles/photosite, flat after
  it, which no diffraction cutoff fits and the tracker's own sizes (under 3 px^2) contradict. The
  windows (log-stretched, the 16 smallest glints) hold edges, ridges, sheen and other sparkle.
- **With one** (80 % of the light within 12 px lies within 4 px; signed sums): the green-and-gold
  scarab has 0 isolated glints of 159 compact (122 with neighbours, 37 clipped); the earlier green
  scarab (`stack-1796268703331-23913`, this tracker run: 25 compact under 3 px^2, 51 under 8) has 2.
  Those two read a green cutoff of 0.32-0.39 before the taper correction, far below the 0.768 the
  restoration borrows; two glints, chosen up to half a highlight step (7 lens units, about a 1 px
  disc) from their focus and with sizes of their own, establish nothing.

DERIVED: the blur cannot be measured from these subjects. A28 needs a known target at the scarab's
setup: a razor blade's edge, tilted about 5 degrees, at the subject's position (slanted-edge MTF in
both directions by rotating it, across the field by moving it), one in-focus four-shot group at
f/5.6 and at f/8. Until then the restoration's number on specular subjects is borrowed, and at
f/8, with no stored fit, such a stack is written unrestored.

## E14: glints as their own layer -- premise refuted on the green-and-gold scarab (not built)

E14 rests on a glint being the lamp's mirror image half a radius of curvature behind the cuticle,
so in focus at another depth than the surface under it. First step, before any engine code: does
it? Stack `D:\StrehlCaptures\stack-1796516720085-650` (135 four-shot planes, 6 lens units apart; a
1/15 s highlight group on every second plane against 0.4 s, measured ratio 6.3).

```
python ../../improvement-opportunities-2026-12-05/analysis/stack-index.py <stack> S/index.json
python ../../improvement-opportunities-2026-12-05/analysis/glint-cache.py <stack> S/index.json S/hl 1 highlight
python ../../improvement-opportunities-2026-12-05/analysis/glint-cache.py <stack> S/index.json S/base 1 base
python ../../improvement-opportunities-2026-12-05/analysis/glint-track.py S/hl S/glints.npz
python e14-glint-depth.py S/hl S/glints.npz S/base S/e14-depth-wide.json --s0max 25
python e14-same-metric.py S          python e14-sign-check.py S
python e14-hl-clip.py S              python e14-witness.py S <render>/result.tiff
```

(Members are numbered from 1 in this stack; member 0 selects nothing.) The tracker's own control
read a synthetic 1.0/0.7/0.2 px^2 glint as 0.998/0.699/0.198. Short and long exposures of one
plane register within 0.1 px (three planes), so glint positions carry across directly.

MEASURED:
- **This subject has few compact glints.** 102,000 tracks; 77 compact (in-focus size under
  3 px^2, the earlier green scarab's kind) and 160 under 25 px^2. Its specular light is broad
  sheens on the silver stripes and a fine sparkle from the green cuticle's microstructure.
- **Glint focus against the surface around it** (texture energy in a 12-60 px annulus of the long
  frames, capped at 8 x the median, capped pixels and a 3 px border excluded; 135 of 160 confident):
  by the glint's smallest size, +3.1 planes (se 0.46, sigma 4.2). The null, two independent
  half-annulus estimates of one surface, disagrees by sigma 1.9 planes per estimate. The offset did
  **not** grow with glint size as mirror curvature predicts (+3.5, +3.2, +1.3 planes for in-focus
  sizes under 3, 3-8, 8-25 px^2; correlation -0.19), and which lens direction is "behind" could not
  be settled from the legs (fore tarsus sharpest at plane 51, hind tarsus 113).
- **Same criterion both sides** (the glint's core located by the same fine-band energy as the
  surface): **+1.1 planes (se 0.20), sigma 1.89**, the null's own spread. Two thirds of the first
  offset was "smallest size" against "most fine detail", which a lens with spherical aberration
  puts at different focus; what remains has no glint-specific spread. At 1.1 planes the glint's
  disc at the surface's focus is about 0.7 px.
- **One-frame witness** on the brightest sheen (crop origin x 4042, y 2651, 400 px): the sheen's
  fine detail and the texture beside it peak at the same plane (109). At 1:1 under one display
  transform the render's sheen is not softer than the single frame at that plane; it holds more
  sparkle.
- **What the highlights do lack is range.** Every short frame has clipped photosites (median 10,498,
  at most 14,736); 20 of 68 clip inside the two stripe crops. The render log: 1.453 % of the
  subject pinned (a colour at 0.95 of saturation in the short exposure too), 3,251,573 fused sites
  near the companion's own pin. The orange and blue blotches inside the brightest sheen sit partly
  on those sites. The fix is a deeper highlight group (the N13-N16 ladder, built, never captured),
  not a layer.

DERIVED: on this subject the reflecting features are far smaller than a plane's depth of field, so
their mirror image lies within about a plane of the surface; a two-layer fusion would not change
the picture. Not measured: the earlier green scarab (`stack-1796268703331-23913`), whose compact
glints E14 was written from; the same scripts run on it in about an hour of machine time. Caches
(24 GB) deleted.

## F1, F2: two host defects (c90626ba0, on the Pi since 2026-12-05 19:12)

- **F1.** A positions run with a shutter per position and error correction on retook a plane
  expecting the run's first shutter while the camera held the last position's; the group check
  stopped the run ("ShutterSpeed changed during the run"). The retake now sets the plane's own
  shutter and is checked as a base group. VERIFIED: the new test
  `a_positions_run_retakes_a_plane_at_its_own_shutter` fails with exactly that error when the
  shutter is not set, and passes with it.
- **F2.** A highlight reaction whose check failed or did not come within 15 s was dropped with no
  journal event, and when error correction went off the reactions stopped, silently. Each one
  given up is now a `highlight_reaction` event with `shorter: null` and the reason;
  `error_correction_off` carries `highlight_reactions: "off"`. Test
  `a_highlight_reaction_given_up_is_said`.

`cargo test -p strehl-capture`: 107 passed; clippy `-D warnings` clean. Deployed with
`experiments/capture-implementation-2026-11-20/deploy.py install`; records in [rig/pi](rig/pi).

## B1, C15: the camera's power age (87ac9d425, on the Pi since 2026-12-05 19:22)

The host keeps the camera plug's age from its own readings: from the first "on" reading, and
`known` only once an "off" reading came first, otherwise a lower bound from the controller's
start. The power state carries `camera.on_for_s` and `on_for_known`; every run's journal opens
with `camera_power {on_for_s, known}`, the covariate A25's warm-up law and I13 need. VERIFIED on
the rig after the deploy: `{"on": true, "on_for_s": 5, "on_for_known": false, "watts": 3.9}`
(the plug had been on through the restart). Not built yet: the desktop clock in Capture ("camera
on 14 min").

## C12: the RAM spool

VERIFIED 2 GiB: the install of 2026-12-05 19:12 reads the live mount as
`size=2097152k` (`deploy.py` printed the mount point in place of its options until this round).

## Rig traps met

- A controller restart forgets the plan; `stack.py save` before and `stack.py reload` after.
- After the reload the camera reported 0.8 s, the last stopped-down capture's base shutter, not the
  0.4 s set before the deploy: run `stack.py restore` after a reload.
- The host refused the f/8 plan until the capacity fix of 0fcc0cc68 (it counted every RAW at the
  uncompressed bound and left out the highlight groups).
