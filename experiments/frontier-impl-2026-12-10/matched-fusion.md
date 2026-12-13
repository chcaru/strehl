# Lane matched-fusion: A8 (dropped), P1, the repaired planted-truth harness, F-A's first verdict

Brief: [briefs/matched-fusion.md](briefs/matched-fusion.md). Worktree `C:\strehl-scratch\impl\wt\matched-fusion`, branch
`impl/matched-fusion`, from 696f7c774. Scripts and results beside this file in
[matched-fusion/](matched-fusion/). Every figure below is from a command named here; the renders' environment is
the desktop's at every default ([matched-fusion/render.py](matched-fusion/render.py)), a fresh cache and warp map
per arm, the GPU lock taken through the queue for every render, the capture folders' listings unchanged after
every render (VERIFIED by `run.json`, `capture_unchanged`).

## Conclusion (lane closed, 2026-12-11)

**Matched fusion gets no more engine work now** (the root's decision, after the second review,
[reviews/matched-fusion.md](reviews/matched-fusion.md) "Second pass"). Later only in its depth-guided form
(F-B), after F1's depth product and the planes' variance scales exist, and only after a measurement shows that
a real subject has enough noise-limited fine detail to be worth it. On the repaired plant a perfect estimator
takes about 30 % off the finest band's error at the butterfly's noise (a third of its noise power, not the
Python's half); no energy-read arm built here reaches even half of that.

**Kept behind default-off switches** (worth keeping): P1 (`STREHL_PLANE_LEVEL`, `STREHL_PLANE_LEVEL_PLANT`;
off byte-identical, both folds agree when on); the planted-truth harness (`plant2.py`, the ignored tests
`plant_fold` and `planted_truth_fa`, the truth hooks); `STREHL_FRAME_PARITY=N:R`; the diagnostic
`STREHL_FUSION_EU_DUMP`.

**Remove before any merge** (unless a reviewer wants them as controls): arm A8
(`STREHL_FUSION_LIFTED_EXPONENT`, `pyramid-lifted-arm.rs`) and the first F-A arm (`STREHL_FUSION=matched`,
`pyramid-matched-fine.rs`, its accumulators in `BandMerge`, the `matched` value in `depth-guide.rs`). The
harness folds through them; keep them in a test-only form if the harness is kept.

**Corrections for the plan and fold.md** (for the docs lane):

1. Plan item 5 and fold.md F2 ("about half the election's sensor-noise power above 0.30 cycles/px"): on the
   repaired plant, the ideal estimator takes about a third of the election's B3 noise power at matched
   transfer (0.64) and about 30 % of its B3 error against the scene (0.70). The Python's half came from
   best-case tiles and split scores that favour averaging.
2. fold.md F2 item 13 (A8 "needs one table and the gain"): it needs a second weight map and normaliser on the
   levels it covers, because one weight per level serves all twelve slots. A8 is dropped: per ring it gains
   nothing in B3 and loses on bright texture.
3. Criterion 0: score per tile and ring in crisp bands; calibrate the plant in those bands; carry the oracle
   (must pass), a blur and the near-mean (must fail); the B3 bar is `1 - (1 - oracle) / 2` of the row (0.85
   at the butterfly's noise, 0.83 dim), since 0.70 sits on the oracle. Add member mismatch to the plant.
4. Criterion 0b: drop it as a gate. On the plant it fails the one arm the truth puts better (0.93) and cannot
   tell a 4 % gain from a 4 % loss. Keep it at most as a gross-error detector.
5. Criterion 10: restate as "at one fixed target and one restoration fit shared by both arms and both
   halves, B3 noise at matched transfer down at least 30 %, delivered signal per ring up to 0.40 cycles/px
   within 3 %, and criterion 0 on the restored outputs". The first clause as written cannot be met.
6. P1 control A1: cannot pass with `wander` as specified (the sigma-8 trend keeps the slow part of an AR(1)
   series by design). Run A1 with `flat` (2 % rms removed to at most 0.05 % rms), and for `wander` plant a
   series already detrended by step 5's line.
7. F2 Mechanism: the specification's `P = sqrt(2) S4 / S2` reads 1.41 times high where one plane holds the
   detail; the noise unit for lifted planes is not the luma's `beta`; a variance-blind source A reads a noisier
   plane's extra noise as signal (fold.md item 2 is necessary, not sufficient).

**Round 1 below, corrected after the review** ([reviews/matched-fusion.md](reviews/matched-fusion.md), at
01b930ef4). Round 2 (P1, F-A, the repaired harness) is in [Round 2](#round-2-p1-the-repaired-harness-and-f-a).
Withdrawn from round 1: every criterion-0 figure of A8 read with the stand-in score ("0.65 to 0.82 of the
election's error in B3", "0.75 to 0.82 with its gain", the table's B3 column and the bias row's magnitudes).
That score took one gain per wide, overlapping band and credits a blur: the election blurred by 0.5 px read
0.48 in B3 on it, and the matched filter with the true transfer 0.97 (MEASURED by the reviewer). Scored per
ring, as fold.md says, A8 gains nothing in B3 at the plant's noise (1.03 to 1.04) and reads 4.7 to 5.2 times
the election's B3 error on the bias row (the reviewer's figures). The plant's noise was also matched in the
stand-in bands: in the protocol's crisp B3 its "butterfly-like" row carried 7.1 noise over signal per plane,
not 0.33. Criterion 10's "fail" is struck: the Detail budget is a ratio, so a quieter fold cannot meet its
first clause (the review, section 5). Criterion 0b's fail of A8 on the dense run stands as a measurement but
not as a gate (round 2). The decision to drop A8 stands, on the reviewer's per-ring figures and round 2's.

## Summary

- **Built:** arm A8 of F2, `STREHL_FUSION_LIFTED_EXPONENT`, default off: the lifted site planes' two finest
  levels folded again at a lower exponent, with a level gain; CPU fold only. A planted-truth harness for F2's
  criterion 0 in the engine's own geometry. `STREHL_FRAME_PARITY=N:R` for criterion 0b.
- **Off is today** (MEASURED): product stack `8a3fde3a...` on the GPU fold, the CPU fold, and the arm at
  exponent 8 with its gain off (the wiring control, CPU fold); butterfly `3b5c42fe...` on the GPU fold.
- **Against a planted truth** (MEASURED, criterion 0, engine geometry): at the butterfly's noise A8 leaves 0.75
  to 0.82 of the election's error in B3 with its gain (0.65 to 0.75 without), and **it fails the bias-alone
  row at every exponent tried** (1.5 to 7.5 times the election's error in B3, 1.1 to 2.2 in B2). The election's
  error on bright texture in B3 is 0.4 % of the signal power; A8's is 0.7 to 3.3 %.
- **On real stacks, by the half-stack score** (MEASURED): butterfly, A8 at exponent 1 carries 0.58 / 0.84 /
  0.94 (B3 / B2 / B1) of the election's noise at matched transfer, at 0.78 / 0.96 / 1.00 of its delivered
  signal; the dense run of 2026-12-11 0.57 / 0.89 / 0.98. The score cannot see bias (the review). Product
  stack: no change (1.01 in B3), because at f/8 and close focus a half-stack holds no B3 signal to recover
  (signal over noise 0.065 in 0.30-0.38).
- **Criterion 0b at the product step** (MEASURED, dense run, sub-stacks of every fourth plane): A8 removes 0.35
  of the election's B3 noise, and the part of the two arms' difference that is not noise is 0.65 to 0.95 of
  that noise: **fail**, as the planted truth predicts.
- **So:** the engine's softened election reproduces the Python's "about half the noise" on the half-stack
  score, and two independent checks (a planted truth, and 0b on real planes) say much of it is a repeatable
  softening, not noise removed. A8 fails criteria 0, 0b, 2 and 10. Per fold.md falsifier 2 the fix is **not**
  a table of constants; F-A with the noise-limit gate is the next step. Details and what is not run below.

## What was built

| File | What |
| --- | --- |
| `crates/strehl-core/src/pyramid-lifted-arm.rs` | The arm: switch parsing, its accumulators, the second weight, the finish |
| `crates/strehl-core/src/pyramid.rs` | The arm wired into `BandMerge`: construction, the fold of each frame, `absorb`, the finish, the device refusal |
| `crates/strehl-core/src/pyramid-lifted-arm-tests.rs` | Unit tests (below) |
| `crates/strehl-core/src/pyramid-lifted-arm-plant.rs` | `planted_truth`, an ignored test that prints criterion 0's table |
| `crates/strehl-cli/src/merge_cmd.rs` | `STREHL_FRAME_PARITY=N:R`; the lateral-colour preview's stride starts at R |
| `experiments/frontier-impl-2026-12-10/matched-fusion/*.py` | Renders (`render.py`, `batch.py`), scores (`halves.py`, `zerob.py`), the election's participation (`neff.py`), crops (`places.py`, `crops.py`) |

Switches (all default off; off changes nothing and allocates nothing):

| Switch | Values | Meaning |
| --- | --- | --- |
| `STREHL_FUSION_LIFTED_EXPONENT` | unset or `off`; a number in (0, 8] | The exponent on the lifted slots (`LH, HL, HH` of each colour) of the finest levels |
| `STREHL_FUSION_LIFTED_LEVELS` | `2` (default), `1`, `3` | How many of the finest levels |
| `STREHL_FUSION_LIFTED_GAIN` | `level` (default), `off` | The level gain per slot and level: the projection of the election's level on the arm's over the coefficients both admit and the ensemble gate leaves to the election outright, held to 0.7-1.5 |
| `STREHL_FRAME_PARITY` | adds `N:R` | Experiment-only: every N-th frame from frame R |

Public items for later lanes: `strehl_core::pyramid::{LIFTED_EXPONENT_ENV, LIFTED_LEVELS_ENV, LIFTED_GAIN_ENV,
LIFTED_SLOTS, LiftedExponent, lifted_exponent_default}` and `BandMerge::with_lifted_arm`. A log line per slot and
level gives the gain and the coefficients it was fitted on.

**How it works.** The election's sums are untouched. With the arm on, the fold computes for each frame, on the
levels it covers, a second weight from the same pooled evidence, floor and admission (`select_weight` with the
arm's exponent; the evidence is read back from the workspace right after `fused_pooled_level`), and accumulates
the nine lifted slots and their normaliser into sums of its own. At the finish the lifted slots of those levels
take the arm's estimate (times the gain), through the ensemble gate's blend and the subgate fallback exactly as
the election's are resolved. `LL`, coarser levels, the base, the hull and the glint layer are unchanged.

**Correction to the specification.** fold.md F2 item 13 says A8 "needs one table and the gain". It needs more:
the fold computes one weight per level for all twelve slots, so an exponent on the lifted slots alone needs a
second weight map and a second normaliser on those levels. Built as separate accumulators: nine slots and a
normaliser on levels 0 and 1, about 0.75 GB at 61 MP per merge, plus a level-0 weight scratch (DERIVED from the
layout). Not built on the device: a merge with the arm refuses the device fold (`external_fold_refusal`,
`new_released_refusal`), so `auto` folds on the CPU and says why. With the switch set, every merge refuses the
device, including merges the arm cannot act on (stated, a limit of an experiment switch).

**P1 was not built.** The diagnostic patch the plan names exists
(`experiments/frontier-2026-12-10/photometric/group-gain-diagnostic.patch`) and so do the Python level series and
factor files (`photometric/series.py`, `mkgains.py`). Porting the patch as a switch is not enough for the
specification, and reading it found one more reason: on the device it divides the highlight companion's group by
the base frame's factor (`cgroup.map(|m| raw_group(m, audit))`), while on the CPU the companion's rows are
assembled with the companion's own path, which has no entry in the factor file, so the two folds would differ
under the patch (VERIFIED by reading; the lane only ever rendered the device fold). The rebuilt and single-shot
planes are not reached by it either. A8 does not depend on P1 (ARGUED: a lamp step multiplies a plane's lifted
detail by its level; fold.md F2 item 9 bounds a 2 % amplitude error over five planes at `4e-4 / EW` of the
signal power, against A8's B3 effects of tens of per cent). The decision to measure the cheapest arm first and
leave P1 was mine, against the brief's order; P1 is owed.

## Builds and tests

All with `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables debug info, `--locked`, the worktree's own
`target`.

| Command | Result |
| --- | --- |
| `cargo build --locked --release -p strehl-cli --bin strehl` (twice: the arm; then `N:R`) | exit 0, "Compiling strehl-core ... strehl-cli" both times, 0 warnings; binaries sha256 `642aa74b...` (`strehl-arm1.exe`, renders of the product stack and the butterfly) and `d98b268b...` (`strehl-arm2.exe`, the dense sub-stacks) |
| `cargo test --locked -p strehl-core` | exit 0: 902 passed, 13 ignored in the library (the arm's 4 tests among them), every other target passed |
| `cargo test --release --locked -p strehl-core --lib planted_truth -- --ignored --nocapture` | exit 0, the tables below (`matched-fusion/results/plant-*.log`) |
| `cargo test --locked -p strehl-cli --lib frame_parity_every` | exit 0, 1 passed |
| `cargo clippy --locked -p strehl-core --all-targets --no-deps -- -D warnings` | exit 101 with 48 errors, **none in this lane's lines**: every error lies in files or lines the lane did not touch (VERIFIED by location against `git diff -U0`); the base line is not clippy-clean |
| `cargo clippy --locked -p strehl-cli --lib --no-deps -- -D warnings` | exit 101, 8 errors, none in this lane's lines (VERIFIED by location) |
| `rustfmt --edition 2024 --check` on the three new files | exit 0. `cargo fmt -p strehl-core -- --check` fails on many untouched files of the base line; the remaining diffs in `pyramid.rs` and `merge_cmd.rs` are outside this lane's lines (VERIFIED by location) |

Unit tests (`pyramid-lifted-arm-tests.rs`): the switch's values and refusals; the arm is off where nothing is
lifted and makes a merge refuse the device; **the wiring control**: the arm at the election's own exponent with
the gain off gives the election's bits, folded whole and folded in two absorbed halves, and exponent 1 does not
(not vacuous); **a known truth**: nine frames of one scene with independent noise, exponent 1 lowers the error of
each colour's site differences against the scene below 0.8 of the election's and leaves the quad means within
5 %.

## Off is today, and the wiring control on a real stack

MEASURED, `python -I batch.py <cli> <capture> <prefix> off offcpu wire ...`; master SHA-256 in each `run.json`.

| Stack | Arm | Fold | Master |
| --- | --- | --- | --- |
| product `stack-1796903300319-8919` | off | GPU | `8a3fde3a14b0...` (equal to the protocol's master) |
| product | off | CPU (`STREHL_GPU_FOLD=off`) | `8a3fde3a14b0...` |
| product | exponent 8, gain off (wiring) | CPU (the device refuses the arm) | `8a3fde3a14b0...` |
| butterfly `stack-1796648455445-2293` | off | GPU | `3b5c42fe67c6...` |

Not run: the scarab `7b7dcaf4` (the protocol's third stack) and the butterfly on the CPU fold.

## Controls first

- **The metric can fail** (MEASURED, `halves.py --misregister 3`): the product halves with the odd half shifted 3
  px read signal 0.49 / -0.34 / 0.18 and noise at matched transfer 31 / - / 3.9 of A0's.
- **Flat ground** (MEASURED): on the product stack's 12 darkest tiles (the keyed black ground) the half-stack
  signal over noise is 0.10 / 0.03 / 0.01 for A0 and the arm alike: no signal is read where there is none. On the
  butterfly the 12 darkest tiles are not ground (signal over noise 2600 / 830 / 144): the butterfly has no flat
  ROI in this tile grid, so its flat control is not run.
- **A planted failing input** for criterion 0: a near-mean on the lifted planes (exponent 0.05) must lose on bright
  texture; it does, 11 to 14 times the election's error in B3 (bias-alone rows below).
- **The causal placebo** is the wiring control (above): the arm's code path at the election's exponent gives the
  election's bytes; only the exponent moves the picture.

## Criterion 0: error against a planted truth, in the engine's geometry

**Superseded (2026-12-11, after the review).** This section's score (stand-in bands, one gain per band) and
calibration are wrong for criterion 0; its numbers are withdrawn as evidence for any arm. It is kept as the
record of what was run. The repaired harness and its verdicts are in Round 2.

MEASURED, `planted_truth` (`pyramid-lifted-arm-plant.rs`; `results/plant-2.log`, `plant-3.log`). The plant is
described in the file: a grey scene of 360 sinusoids (`f^-1.5` with a lens roll-off, texture rms 0.3 of 229 DN),
41 planes with a Gaussian through-focus amplitude per frequency fitted to the butterfly's measured widths (2.31
planes in B3), a smooth random depth surface (2.5 planes rms) or a 2-plane tilt, Gaussian shot and read noise per
photosite, cut into the twelve site planes and folded by `BandMerge` with the site lift. Score: green at every
photosite, error against the scene in three band-pass images (`1 - B`, `B (1 - B^3)`, `B^4 (1 - B^9)`, B the
5-tap binomial; stand-ins for B3, B2, B1 that overlap) after the best gain per band. Arms over the election's
error, B1 / B2 / B3. "Butterfly-like" is one plane's noise over signal 2.6e-4 / 4.2e-3 / 0.41 (the butterfly's
8.1e-4 / 1.0e-2 / 0.33).

| Variant | A8 p=1, gain | A8 p=1, no gain | A8 p=2, gain | A8 p=2, no gain | A8 p=4, no gain | near-mean (must fail) | fold.md requires |
| --- | --- | --- | --- | --- | --- | --- | --- |
| butterfly-like, rough surface | 1.00 / 1.08 / 0.76 | 1.15 / 1.39 / 0.75 | 0.99 / 1.01 / 0.79 | 1.08 / 1.18 / 0.68 | 1.03 / 1.04 / 0.75 | 1.23 / 1.68 / 1.05 | at most 1.05 / 1.05 / 0.70 |
| butterfly-like, 2-plane tilt | 1.01 / 1.09 / 0.75 | 1.17 / 1.41 / 0.75 | 0.99 / 1.01 / 0.78 | 1.09 / 1.19 / 0.67 | 1.03 / 1.04 / 0.75 | 1.27 / 1.74 / 1.06 | |
| bias alone (noise / 100) | 1.00 / 1.32 / 2.63 | 1.20 / 2.17 / 7.49 | 0.97 / 1.09 / 1.68 | 1.11 / 1.62 / 3.79 | 1.04 / 1.22 / 1.74 | 1.37 / 2.96 / 13.6 | at most 1.05 in every band |
| ten times the noise power (a dim subject) | 1.01 / 0.94 / 0.76 | 1.02 / 0.93 / 0.62 | 1.00 / 0.94 / 0.87 | 1.01 / 0.92 / 0.71 | 1.00 / 0.94 / 0.85 | 1.03 / 0.96 / 0.64 | the dark row, stage 1: at most 1.05 / 1.05 / 0.50 |
| two hundred times (B3 all noise) | 1.00 / 0.99 / 1.00 | 1.00 / 0.99 / 1.00 | 1.00 / 0.99 / 1.00 | 1.00 / 0.99 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 0.98 / 1.00 | |
| butterfly-like, twice the step | 1.00 / 1.04 / 0.78 | 1.13 / 1.23 / 0.65 | 0.99 / 1.00 / 0.82 | 1.06 / 1.10 / 0.66 | 1.02 / 1.01 / 0.78 | 1.20 / 1.44 / 0.81 | |
| bias alone, twice the step | 1.00 / 1.32 / 2.32 | 1.20 / 2.14 / 6.23 | 0.97 / 1.09 / 1.53 | 1.10 / 1.61 / 3.24 | 1.04 / 1.22 / 1.58 | 1.39 / 2.94 / 11.4 | |
| butterfly-like, four times the step | 1.00 / 1.00 / 0.83 | 1.09 / 1.09 / 0.65 | 0.98 / 0.98 / 0.88 | 1.04 / 1.02 / 0.71 | 1.01 / 0.99 / 0.84 | 1.19 / 1.23 / 0.73 | |

- **A8 fails criterion 0.** No exponent passes both the butterfly-like row (B3 at most 0.70) and the bias-alone row
  (at most 1.05): the arms that reach 0.67-0.68 in B3 (exponent 2, no gain) cost 1.18 in B2 and 3.8 on bright
  texture; the arm that holds B1 and B2 (exponent 2, gain) leaves 0.79 in B3 and 1.68 on bright texture. On the
  dim row (taken as fold.md's dark row; the reviewer's multiplier is not stated as power or amplitude) none
  reaches 0.50 in B3 (best 0.62), where the reviewer's one-pass matched form read 0.30.
- In absolute terms (the table's last column in the log): the election's error in B3 is 0.4 % of the signal power
  on bright texture and 9 % at the butterfly's noise. A8's error on bright texture (0.7 to 3.3 % of B3 signal
  power, 8 to 18 % of amplitude) is below the butterfly's noise and above a bright subject's. That is the
  noise-limit gate's case, as fold.md derived it.
- The plant is kind to averaging (one surface, no occlusion, no haze) and its depth changes are local
  attenuations, not blur; the bands are overlapping stand-ins; one scene, one seed.
- The level gain (projection, 0.7-1.5) removes most of A8's excess in B1 and B2 and part of its B3 bias on bright
  texture (2.63 against 7.49 at exponent 1); where noise rules it costs B3 (0.76 against 0.62 at ten times the
  noise).

## Real stacks: the half-stack score

MEASURED, `halves.py` on `STREHL_FRAME_PARITY=even|odd` renders, restoration off, 48 tiles of 384 px ranked by
A0's B3 signal, none reaching 0.9 of the masters' maximum, above the 60th percentile of tile means
(`results/*-halves*.json`). Noise at matched transfer, arm over A0, B1 / B2 / B3.

| Stack | Arm | Delivered signal | Noise as delivered | Noise at matched transfer | Dark pixels: median, worst tile |
| --- | --- | --- | --- | --- | --- |
| product, f/8, closest focus (B3 read to 0.38) | A8 p=1, gain | 1.00 / 1.01 / 1.00 | 1.00 / 1.00 / 1.01 | 1.00 / 0.99 / 1.01 | 0.0000, 0.0000 |
| product | A8 p=2, gain | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.01 | 0.0000, 0.0000 |
| butterfly, f/8 (B3 to 0.50) | A8 p=1, gain | 1.00 / 0.96 / 0.78 | 0.93 / 0.80 / 0.45 | **0.94 / 0.84 / 0.58** | +0.0002, +0.0070 |

- **Butterfly.** The arm's half-stack reading, 0.58 in B3, is the size the Python promised (0.50 energy-matched,
  0.59 the engine at exponent 1 on every level; fold.md F2 Evidence). It delivers 0.78 of the election's B3
  signal although the level gain sits at its cap of 1.5 on every lifted slot and level (log lines): the
  estimate is a softer one. The dark-pixel shift is within criterion 5's 1 % (worst +0.7 %). Ranking the tiles by
  B2 instead gives the same figures (`bfly-halves-b2.json`).
- **Product stack.** No change, and the reason is measured: on its tiles the half-stack signal over noise is 1.7 /
  0.22 / 0.065 in B1 / B2 / B3. At f/8 and closest focus the optics end at about 0.38 cycles/px, so there is
  nothing in B3 to average; the plant's dark row shows the same (1.00). Also measured on this stack, full
  density, `STREHL_PYRAMID_WEIGHT_DUMP` (`results/prod-neff.txt`, `neff.py`): at level 0 only 9.3 % of the
  coefficients admit any plane (the rest are the plain mean of all planes under every exponent), and the
  election's own participation there has a median of 1.9 planes (p90 3.1); at level 1, 34 % admitted, 38 % of
  those held at the plain mean by the ensemble gate. So the arm can act on few coefficients of this stack.
- **How it can be fooled.** The half-stack score counts the two halves' disagreement as noise and rewards any
  averaging; a repeatable error common to both halves counts as signal (the review). The halves are at twice the
  shipping step. Criterion 0 is the check this score cannot make, and it says the 0.58 is partly a softening.

## Dense stack of 2026-12-11

The brief's dense stack (151 planes at step 4, 59524..60124, f/8, 1 s) was taken as four separate survey runs
(`rig-day2.md`), which the engine reads as four captures. Not combined here; **run 2**
(`C:\strehl-scratch\impl\rig\caps\day2\stack-1797018380337-643`, 38 planes, 59676..59824, around the
calibration's busiest position) was used whole. It was not decimated to the product step by a re-capture; the
sub-stacks of `STREHL_FRAME_PARITY=4:R` give that step (16 units, about the product's 15 to 20) with
independent noise.

**Half-stacks at step 8** (MEASURED, `results/dense-halves.json`; B3 read to 0.38; A0's half-stack signal over
noise 405 / 280 / 21, so here there is signal in B3 to recover):

| Arm | Delivered signal | Noise as delivered | Noise at matched transfer | Dark pixels: median, worst |
| --- | --- | --- | --- | --- |
| A8 p=1, gain | 0.99 / 0.98 / 1.11 | 0.97 / 0.88 / 0.65 | **0.98 / 0.89 / 0.57** | +0.05 %, +0.7 % |

The level gains here are 1.23 to 1.25 and over-deliver B3 by 11 %.

**Criterion 0b at the product step** (MEASURED, `zerob.py`, `results/dense-0b.json`): four sub-stacks of 9 to 10
planes each, every fourth plane, offset from each other by 1 to 3 dense planes (4 to 12 units); A0 on the GPU
fold, A8 at exponent 1 with its gain on the CPU fold, restoration off, 48 tiles. In A0's noise units, B1 / B2 /
B3:

| Offset (dense planes) | Noise at matched transfer | Noise removed | Not-noise difference between the arms | Delivered signal |
| --- | --- | --- | --- | --- |
| 1 | 0.97 / 0.92 / 0.65 | 0.03 / 0.08 / 0.35 | -0.19 / -0.06 / **0.87** | 0.99 / 0.98 / 1.09 |
| 2 | 1.00 / 0.96 / 0.65 | 0.00 / 0.04 / 0.35 | -0.44 / -0.72 / **0.67** | 0.99 / 0.98 / 1.10 |
| 3 | 1.03 / 0.98 / 0.65 | -0.03 / 0.02 / 0.35 | -0.54 / -0.69 / **0.65** | 0.99 / 0.98 / 1.10 |
| 0, extrapolated | 0.95 / 0.89 / 0.66 | | -0.05 / 0.14 / 0.95 | |

- **B3 fails 0b**: the part of the two arms' difference that is not noise (0.65 to 0.95 of A0's noise power,
  charged in full to the arm as fold.md asks) is about twice the noise the arm removes (0.35). Read with the
  planted truth, that is A8's repeatable softening and re-gain on real texture.
- In B1 and B2 the arm acts little (noise 0.9 to 1.0) and the not-noise statistic is unstable there (negative
  values: it is a ratio of cross spectra on signal hundreds of times the noise, where a tiny decorrelation
  is many noise units); it is not read.
- How it can be fooled: the focus offset makes two sub-stacks differ for both arms alike (it cancels in the
  ratio only to first order); 9 to 10 planes per sub-stack over a 148-unit run leaves some tiles' focus near
  the run's ends; one run, one subject.

## Pictures for the owner

Native 400 px crops of the linear masters, as shipped (restoration on), "A" today and "B" A8 at exponent 1 with
its gain, one display transform (A's 99.9th percentile of green as white, the sRGB curve), places chosen where
the two differ most in fine detail (`places.py`):

| Picture (`matched-fusion/pictures/`) | Stack, origin y, x | What is there |
| --- | --- | --- |
| `bfly-p1-y400-x2800.png` | butterfly, 400, 2800 | scales at the wing's edge: the largest fine-detail difference of the frame |
| `bfly-p1-y800-x1600.png` | butterfly, 800, 1600 | scales, second largest difference |
| `bfly-p1-y2400-x4800.png` | butterfly, 2400, 4800 | the frame's most detailed block |
| `bfly-p1-y2000-x6400.png` | butterfly, 2000, 6400 | detailed scales with glints |
| `prod-p1-y4800-x8000.png` | product stack, 4800, 8000 | cuticle, the largest difference |
| `prod-p1-y2000-x7200.png` | product stack, 2000, 7200 | the dot pattern of the head's cuticle, most detail |
| `prod-p1-y2400-x7600.png` | product stack, 2400, 7600 | cuticle |

The places and the white of each set are in `pictures/*-places.txt`. By eye (mine, at native scale): B's finest
speckle on the butterfly's scales is quieter and slightly softer; on the product stack the two are hard to
tell apart. UNVERIFIED as a preference: the owner's eye decides (criterion 12).

As shipped the restoration re-fits per render and sees the arm's softer fine band. Product stack: green cutoff
0.464 to 0.452 cycles/px, designed noise rise 4.84 to 6.73. Butterfly: the fold's measured blend transfer at
0.3 / 0.4 cycles/px 0.96 / 0.96 to 0.93 / 0.91, and the Detail budget chose a **softer** target (0.69 px against
0.67 px; rise 1.60 against 1.65). So the shipped difference mixes the fold and the restoration, and criterion 10
(a sharper chosen target, or B3 noise down 30 % at the same target) is **not** met on the butterfly (MEASURED,
log lines).

## The specification's acceptance lines

| Line | State |
| --- | --- |
| Off is today, GPU and CPU fold | **Pass** on the product stack (GPU, CPU) and the butterfly (GPU); the scarab and the butterfly's CPU fold not run |
| Criterion 7, wiring | **Pass**: unit test (whole and absorbed) and the product stack's master with the restoration on |
| Criterion 0, planted truth | **Fail** for A8 at every exponent tried (table above). Its must-fail input fails as required |
| Criterion 0b | **Fail** in B3 on the dense run at the product step: not-noise difference 0.65-0.95 against 0.35 of noise removed |
| Criterion 1, noise at matched MTF in B3 at most 0.75 | Half-stacks: butterfly 0.58, dense run 0.57 (**pass** by that score); product 1.01 (**fail**: nothing to recover); dense sub-stacks at the product step 0.65; the `sites` split is not built |
| Criterion 2, delivered signal within 3 % | **Fail**: butterfly B3 0.78, B2 0.96; dense run B3 1.11 (half-stacks) and 1.09-1.10 (sub-stacks); pass on the product stack |
| Criterion 5, dark level within 1 % | **Pass** on the butterfly (+0.02 % median, +0.7 % worst), the dense run (+0.05 %, +0.7 %) and the product stack |
| Criterion 10, the restoration at the same budget | **Fail** on the butterfly: a softer target was chosen (0.69 against 0.67 px) |
| Criterion 12, the owner's crops | Crops made (above); the owner's judgement owed |
| Criteria 3, 4, 6, 8, 9, 11 | Not run (two-layer tiles, glint tiles, ground means, F1, rule 51, colour) |
| Rule 51 timings | Owed (the machine is busy). Extra work when on: a second weight per coefficient on two levels and nine more multiply-adds per coefficient there, on the CPU fold only (the device refuses it); the arm's renders took 89 to 121 s against 44 to 87 s on the GPU (not timings: other lanes rendered and built beside them) |

## What I recommend next

1. **Do not build A8 further.** It is the softened election the review warned about: in the engine it reads like
   the Python on the half-stack score, and against a truth it trades noise for a repeatable softening that is
   larger than the election's error on bright texture. fold.md falsifier 2 ("A8 passes, the fix is a table") is
   not met, so the item continues.
2. **F-A with the noise-limit gate (rule 0) on the lifted planes, built on this lane's accumulators.** The
   harness `planted_truth` is ready to judge it: add the gate as an arm and read the same rows. The plant's dark
   and bright rows bracket what the gate must do.
3. **Judge at the shipping step**, not by half-stacks alone: criterion 0b's sub-stacks (`N:R`, `zerob.py`, as
   here) and a `sites` split of the fold (a debug output, not built). Join the four dense runs into one capture
   for a 0b over the whole 600-unit depth.
4. **P1** as specified, with the companion's factor on the CPU fold fixed first.

## What is not proven

- On real data the noise figures are the half-stack score, which cannot see bias, and 0b on one run of one
  subject; criterion 0 is a plant with one scene and one seed. No independent review has read any of it.
- A8's 0b and criterion-0 failures say the arm differs from the election repeatably; that the difference is
  the arm's error and not the election's is what the plant shows, and is ARGUED (not shown) for real planes.
- The plant's noise calibration matches the butterfly in B3 only (B1 and B2 are 3 and 2.4 times quieter).
- No red or blue measurement; no glint, two-layer or ground-mean check; no device fold of the arm.
- Whether a gated estimate keeps the butterfly's B3 gain without the bright-texture bias is the open question.
- The level gain's 0.7-1.5 bounds bind on the butterfly half-stacks; what it does at the shipping step is not
  measured.

## Round 2: P1, the repaired harness and F-A

On the root's word after round 1 (P1 first; then F1 as far as F-A needs it and F-A on green), changed by the
review of 01b930ef4 (repair the harness first). Branch `impl/matched-fusion`; the review branch is merged
(d72e95c9a). Binaries: `strehl-fa1.exe` (P1 renders, sha256 `71461dfc...`), `strehl-fa2.exe` (`bf41167c...`),
`strehl-fa3.exe` (the F-A judged here, `67a1ab21...`). Off is today with the round's binaries: product
`8a3fde3a...` on the GPU and the CPU fold (`strehl-fa1.exe`), butterfly `3b5c42fe...` (`strehl-fa2.exe`);
`strehl-fa3.exe` changes only F-A's code against `fa2`, not the off path (ARGUED from the diff; not rendered
off). F1 was not built: F-A (source A) reads no depth
product (fold.md F2 item 7), so nothing of F1 was needed.

### P1: one level per plane

**Built** (`crates/strehl-cli/src/plane-level.rs`): `STREHL_PLANE_LEVEL=off|wander|flat|placebo`, and
`STREHL_PLANE_LEVEL_PLANT=<file>` (lines `<plane index> <p>`: control A1). With either set, every stacked
frame's member 1 is decoded once before the fold and reduced to green block means (128 x 128 photosites,
clipped flags); the series, the robust trend (sigma 8 planes, three reweightings) and the factors are
before-the-fold.md P1 steps 4 and 5; a banner line gives the wander, the largest step, the unmeasured steps
and the divisors. `STREHL_PLANE_LEVEL_DUMP=1` prints the series.

**Where it acts, and the asymmetry fixed.** The level divides a four-shot group's member inverse gains, on the
CPU (`align_cmd` `measured_rows`) and the device (`RawGroup::inv`) through one function keyed by the member-1
path; groups rebuilt from measured positions pass through the same gains. The highlight companion is looked up
by its own path on both folds, so it stays at 1 on both: its ratio to the base is fitted per plane from the
data. The photometric lane's diagnostic patch divided the companion on the device only. A first attempt scaled
the white-balance gains instead and did nothing at all: the gather divides the white balance back out
(`strehl-gpu` `lib.rs` `inv = 1.0 / frame.gain[ci]`, `align_cmd` `inv = 1.0 / gain[s.ci]`; VERIFIED by reading;
MEASURED: a plane doubled by the plant left the master's bytes unchanged). Not covered: single frames and groups
demoted to one shot (no inverse gains; they stay at 1), the noise model's per-frame terms (an error of about
`|1 - c|` in the gate floor, under 1 % here), the ceilings, the journal.

**Measured** on the product stack (MEASURED; `p1.py compare`, green on 16 px cells over lit cells; renders in
`results/render-log-lines.txt`):

| Check | Result |
| --- | --- |
| Off, GPU and CPU fold | `8a3fde3a...` both (the protocol's master) |
| `wander`, GPU against CPU fold (restoration on) | identical, `db3c3ba1...`: the two folds agree with P1 on |
| A plane doubled by the plant (causal check that it acts) | the master moves 20 % rms over lit cells |
| The stack's own light | wander 0.144 % rms, largest step 0.51 %; the master moves 0.018 % rms (restoration off) |
| A1, planted AR(1) series of 2.0 % rms: the plant alone against the unplanted `wander` master (must fail first) | 0.41 % rms |
| A1 with `wander` | **0.196 % rms: fails** the 0.05 % bar |
| A1 with `flat` (against `flat` unplanted) | **0.0097 % rms** (pass); largest 0.44 % (the bar's 0.3 % missed) |
| A4, placebo `1 / c` | 0.78 % rms: about double the plant alone, as required |

A1's bar cannot be met by `wander` as specified: step 5's local line (sigma 8 planes) keeps the slow part of an
AR(1) series by design, so it is left in the planes (ARGUED from the specification; the measured divisors span
0.983..1.008 against the plant's 0.957..1.038). With `flat` the measurement and the division are exact to
0.01 % rms. **A1 cannot pass with `wander` as specified**, and the specification should say instead: *A1 is
run twice. With `flat`, a planted series of 2 % rms is removed to at most 0.05 % rms (this tests the
measurement and the division). With `wander`, the planted series is first detrended by step 5's own local
line, so that it holds only what `wander` is meant to remove, and that is removed to at most 0.05 % rms; the
slow part of a real lamp is left in the planes by design and is reported, not tested.* P1 is kept as built.

### The repaired harness (criterion 0), after the review

`matched-fusion/plant2.py` (generation and scores) and the ignored test `plant_fold` in
`pyramid-lifted-arm-plant.rs` (the fold). What changed against round 1, item by item of the review's list:

1. **Score per tile and ring**: 16 tiles of 128 px, 0.03 cycles/photosite rings, crisp bands B1 0.06-0.15, B2
   0.15-0.30, B3 0.30-0.50, the best gain per tile and ring.
2. **Calibrated in the protocol's bands**: the scene is a periodic Gaussian random field whose spectrum is
   fitted so that one in-focus plane carries **8.08e-4 / 1.01e-2 / 0.330** noise over signal (the butterfly:
   8.1e-4 / 1.0e-2 / 0.33). Rows at 1/100 of the noise power ("bright") and 10 times ("dim"). The dense run
   was not used for calibration: its per-plane figure is not measured (owed).
3. **Three controls**: the oracle (the matched filter with the true transfer, by FFT on the periodic planes:
   exact), a 0.5 px Gaussian blur of A0, the near-mean (lifted planes at exponent 0.05).
4. **Realism**: 0.03 px placement error and 0.4 % flux wander per plane; every plane displaced by its own
   sub-pixel phase, noise added, and pulled back with the Catmull-Rom kernel (so the noise is resampled too);
   the butterfly's measured width law; a variant with the 1 s dense stack's unequal planes (46 % at 4 times
   the variance and softened, 42 % at 1.5 times, given the nominal variance as today); a rough surface (2.5
   planes rms); a dense variant (four interleaved sub-stacks at a quarter plane) for 0b.
5. A **noise-only** variant: the noise unit's control (below).

**The bars, re-derived where the oracle could not meet them** (fold.md's 0.70 in B3 sits on the oracle, 0.70
and 0.70; its dark row's 0.50 is below the oracle's 0.67): B1 and B2 at most 1.05 (stage 1 acts above 0.25
cycles/px only), B3 at most `1 - (1 - oracle) / 2` of the row: half the ideal estimator's gain. Bright row: at
most 1.05 everywhere (fold.md's).

**The controls land** (MEASURED, `results/plant2-scores.txt`; error over A0, B1 / B2 / B3):

| Row (one plane's B3 noise/signal) | Oracle (must pass) | Blur 0.5 px (must fail) | Near-mean (must fail) | B3 bar |
| --- | --- | --- | --- | --- |
| butterfly, flat (0.33) | 0.40 / 0.58 / **0.70** pass | 1.38 / 1.14 / 1.01 fail | 1.42 / 6.81 / 6.28 fail | 0.85 |
| bright, flat (0.0033) | 0.06 / 0.34 / 0.60 pass | 2.38 / 1.58 / 1.11 fail | 3.63 / 26.0 / 32.5 fail | 1.05 |
| dim, flat (3.3) | 0.30 / 0.44 / **0.67** pass | 1.02 / 1.01 / 1.00 fail | 1.00 / 1.11 / 1.06 fail | 0.83 |
| unequal planes, flat (0.33) | 0.38 / 0.64 / 0.89 (it does not know the variances) | 1.17 / 1.06 / 1.00 fail | 1.16 / 4.11 / 3.95 fail | 0.85 (the butterfly row's) |

The oracle passes every bar it can be held to, the blur and the near-mean fail every row. Rough rows have no
oracle (the transfer varies in space) and use the flat rows' bars.

**The noise unit** (MEASURED on the noise-only variant, the fold's mean `e / u` over every frame and
coefficient): 0.94 at level 0, 0.89 at level 1 with the unit F-A now uses (white noise through the
Catmull-Rom pull at four phases, lifted and decomposed on the merge's own pyramid). With the luma's `beta` it
read 1.02 and 0.38 on round 1's plant; with a white unit and no gather, 1.40 and 0.73 where signal was present.
The same noise-only run shows a weakness: at level 1 the admission (`e > 1.5 u`) let noise through at 100 % of
coefficients and the estimate took 75 % of them on a scene-free field.

### F-A, the first verdict

**Built** (`crates/strehl-core/src/pyramid-matched-fine.rs`), `STREHL_FUSION=matched`, default off, CPU fold
only (the device is refused, as for A8): fold.md F2 items 1, 3, 5 (rules 0 and 3; rule 1, the glint mask, not
built), 6, 7 (F-A, stage 1: the lifted planes of levels 0 and 1). Switches `STREHL_FUSION_GATE`, `_GATE_P`
(default 30,120), `_LEVELS`, `_POOL`, `_CHECK`, `_GAIN`, `_Q`, `_BANDS` (only `fine`), `_ADMIT` (default
1.5). Differences from the specification, each found on the plant and recorded in the module: the noise unit
(above; not the luma's `beta`); `P` read at the peak weight (`W^2`) instead of `sqrt(2) S4 / S2`, which reads
1.41 times high where one plane holds the detail (MEASURED: the known-truth unit test read 5.2 times the
election's error with the moment form and the gain off); admission at 1.5 noise units instead of the election's
gate of 2, which admitted 8 % of coefficients and one plane each; `n_eff` under 2 sent to the election. Planes'
variance scales (item 2) are not used. Unit tests: switches, a closed gate gives the election's bits, a known
truth (the lifted planes' error falls, the quad means stay).

**Criterion 0 on the repaired plant** (MEASURED; error over A0, B1 / B2 / B3; F-A with gate, check and gain at
their defaults; the gate-off arm is fold.md's must-fail on bright texture):

| Row | F-A | F-A, gate off | A8 (dropped) | Bars | Verdict |
| --- | --- | --- | --- | --- | --- |
| butterfly, flat | 0.96 / 0.88 / 0.95 | the same | 1.03 / 1.22 / 1.10 | 1.05 / 1.05 / 0.85 | **fail** (B3) |
| butterfly, rough | 1.07 / **1.47** / **1.34** | the same | 1.03 / 1.16 / 1.05 | 1.05 / 1.05 / 0.85 | **fail** |
| bright, flat | 1.00 / 1.00 / 1.00 | 0.92 / 0.94 / **1.40** | 1.11 / 2.02 / 2.72 | 1.05 everywhere | pass; the gate is what passes it |
| bright, rough | 1.00 / 1.00 / 1.00 | 1.07 / 1.58 / 2.06 | 1.04 / 1.56 / 1.89 | 1.05 everywhere | pass |
| dim, flat | 1.00 / 1.08 / 1.09 | the same | 0.98 / 0.88 / 0.81 | 1.05 / 1.05 / 0.83 | **fail** |
| unequal planes, flat | 1.10 / **2.78** / **3.11** | the same | 1.01 / 1.14 / 1.07 | 1.05 / 1.05 / 0.85 | **fail** |
| dense (a quarter of the step), flat | 0.96 / 0.87 / 0.93 | the same | 1.02 / 1.14 / 1.04 | 1.05 / 1.05 / 0.85 | fail (B3) |

- **No B3 gain at the butterfly's noise** (0.95 against a bar of 0.85, where the oracle reaches 0.70); a gain
  in B2 (0.87 to 0.88) on flat texture, from the lifted planes' share of 0.25-0.30 cycles/px.
- **Harm where its model is wrong**: on a rough surface (B2 +47 %, B3 +34 %); on the dim row (+8 to 9 %),
  where the gate opens on noise; with unequal planes (2.8 to 3.1 times: single-shot planes are weighted by
  their own noise energy, since item 2's variance scales are not built).
- **The gate does its job on bright texture**: closed, F-A equals the election to three decimals; opened, the
  bright rows lose 1.40 and 2.06 in B3. How much of the picture F-A still acts on (the estimate's share of
  the coefficients, levels 0 / 1, `results/plant2-fold-log.txt`): butterfly flat 100 / 99 %, rough 95 / 99 %,
  dim 82 / 83 %, both bright rows 0 / 0 %. So the gate takes everything back on bright texture and nothing at
  the butterfly's noise, and where it is open the estimate does not beat the bar.
- The `ideal-flat` row (no placement error, no resampling) is not used for the verdict: the noise unit now
  assumes the gather's resampling, which that row lacks (F-A 1.06 / 1.72 / 1.41 there; with the white unit it
  read 0.98 / 0.90 / 0.89).

**Verdict: F-A as built fails criterion 0.** It removes less error than half the ideal estimator's gain in B3
on flat texture at the butterfly's noise, and adds error on a rough surface, on dim detail and with unequal
planes. The gap to the oracle (0.95 against 0.70 in B3) says the loss is in the estimator, not in the plant:
candidates, ARGUED and not separated: the energy weights read from a ~9 x 9 pool mix depths on relief; the
admission lets noise in (the noise-only run); single-shot planes need item 2's variance scales; `P` from one
peak weight is noisy.

### Criterion 0b on the plant

MEASURED (`plant2.py`, dense variant, the lane's statistic on 128 px tiles, offsets 1 to 3 quarter planes,
B3: noise removed / not-noise part, against each arm's true error):

| Arm | 0b | Truth, B3 over A0 | 0b right? |
| --- | --- | --- | --- |
| F-A | 0.27-0.34 / 0.15-0.27: fail at offset 2 | **0.93** (better) | no |
| A8 | 0.33-0.36 / 0.27-0.39: fail | 1.04 (worse) | yes |
| near-mean | 0.50-0.52 / 4.4-4.8: fail | 5.83 (worse) | yes |
| blur 0.5 px | 0.02 / 0.01: pass | 1.00 (neutral in B3; 1.26 worse in B1) | yes in B3 |

0b fails the one arm the truth says is better, by a margin smaller than its own scatter across offsets. It
cannot separate a 4 % gain from a 4 % loss here. **Recommendation: stop using 0b as a gate.** It catches gross
errors (the near-mean) and nothing finer; the planted truth is the gate, and real-data figures are read as
supporting evidence only.

### Criterion 10, restated

The review showed the first clause ("a sharper chosen target") cannot be met by a fold that only lowers noise,
because the Detail budget is a ratio of restored to unrestored noise. Proposed wording for fold.md F2
criterion 10: *with the restoration on, at one fixed target (`STREHL_OPTICAL_RESTORE_SIGMA`) and one
restoration fit (the cutoffs and blend transfer measured on A0 and given to the arm and to both halves of
both arms), the arm's B3 noise at matched transfer is at least 30 % below A0's, its delivered signal per ring
up to 0.40 cycles/px within 3 % of A0's, and criterion 0 holds for the restored outputs (the planted stacks
restored by the same filter).* The first and third conditions can fail; the second guards against buying the
first with softness. Not run here (the restoration's fit is not yet injectable from a file).

### Pictures (F-A)

Places chosen by rule on today's master alone, before the F-A render existed (`places_rule.py`, 400 px grid
of the butterfly's green): **bright texture** 1600, 6000 (top quarter of means, most fine detail); **dark,
noise-limited** 2400, 1200 (bottom quarter of subject means, median fine detail); **edge** 2000, 4800 (ground
and bright subject in one cell, largest step; the bright cell excluded). "A" today (`fa-bfly-off`, master
`3b5c42fe...`, the protocol's), "B" F-A (`strehl-fa3.exe`, `STREHL_FUSION=matched`, CPU fold, master
`e0568d15...`), restoration on, one display transform (A's 99.9th percentile of green as white, the sRGB
curve), native 400 px: `pictures/bfly-fa-y1600-x6000.png`, `pictures/bfly-fa-y2400-x1200.png`,
`pictures/bfly-fa-y2000-x4800.png`. They show the arm the plant failed; they are for the owner's eye, not
evidence of a gain.

On the butterfly the F-A log reads the estimate's share at 43 % of level 0 and 52 % of level 1, and a mean
`e / u` of 69 to 73 at level 0 and 45 at level 1 (MEASURED, render log), where the noise-only plant reads
0.94 and 0.89. The lifted planes of a real four-shot stack hold far more than sensor noise; the members'
mismatch (fusion.md 3.9: two assembled planes differ by 1.7 to 2.3 times the pipeline's noise above 0.2
cycles/px) is the likely content (ARGUED, not separated). The plant has no member mismatch, so it cannot
represent this; it is the next thing the plant needs.

### Builds and tests (round 2)

Same environment as round 1. `cargo build --locked --release -p strehl-cli --bin strehl` three times (fa1, fa2,
fa3), exit 0, "Compiling strehl-core ... strehl-cli", no warnings. `cargo test --locked -p strehl-core`: exit 0,
905 passed, 16 ignored in the library (the lane's 7 unit tests and 3 ignored harnesses among them), every other
target passed; after the clippy fixes the lane's tests again (7 passed). `cargo test --locked -p strehl-cli
--lib -- plane_level frame_parity`: exit 0, 3 passed. `cargo clippy ... -D warnings` on strehl-core
(`--all-targets`) and strehl-cli (`--lib`): exit 101 on the base line's errors; none in the lane's files or
hunks after the fixes (VERIFIED by location). `rustfmt --edition 2024 --check` on the lane's five new files:
exit 0. `cargo test --release --locked -p strehl-core --lib plant_fold -- --ignored --nocapture` with
`PLANT2_DIR`, `PLANT2_VARIANTS`: exit 0, every variant folded; `python -I plant2.py gen|score`: exit 0.

### What this round recommends

1. **Do not build F-A further in this form**, and do not make it the device's job. Before another estimator
   arm: build item 2 (planes' variance scales, the unequal row is the largest failure) and a depth-aware source
   (F-B with F1's regularised depth, or a narrower pool) for the rough row, then judge on this harness. The
   oracle's 0.70 in B3 at the butterfly's noise says there is a real gain to find; neither cheap arm finds it.
2. **Fix the specification**: criterion 0's B3 bars (0.85 at the butterfly's noise, 0.83 dim, from the oracle),
   criterion 10's wording (above), 0b out of the gates, P1's A1 tested with `flat`.
3. **P1** can be reviewed as built; it changes no byte when off and the two folds agree when on.

## Round 3: what the real lifted planes hold, and what a correct arm could reach

The root's two questions after round 2, with no new arm built for the engine. Test-only hooks were added to
F-A for the plant (`set_truth_variance`, `set_truth_depth`, `set_truth_focus`; `STREHL_FUSION_BANDS=all`), and
a diagnostic dump (`STREHL_FUSION_EU_DUMP`); neither changes a pixel when unset.

### Question 2: the arm with the true plane variances, then the true depth (plant only)

MEASURED (`results/q2-truth-arms*.txt`, `results/q2-oracle-restricted.txt`); B3 error over A0, per tile and
ring; the oracle is 0.70 on the flat butterfly row, 0.67 dim, 0.89 for the unequal planes:

| Row | F-A | + true variances | + true depth (gate off) | both | B3 bar |
| --- | --- | --- | --- | --- | --- |
| butterfly, flat | 0.95 | 0.95 | **1.13** | 1.13 | 0.85 |
| butterfly, rough | 1.34 | 1.34 | 1.20 | 1.20 | 0.85 |
| unequal planes | **3.11** | **0.88** | 1.03 | 0.91 | 0.85 |
| dim | 1.09 | 1.09 | **0.77** | 0.77 | 0.83 |
| bright | 1.00 | 1.00 | 3.10 | 3.10 | 1.05 |

- **Plane variances (item 2) remove the unequal-planes failure whole**: 3.11 to 0.88, as good as the oracle
  there (0.89, which does not know the variances). On the other rows every plane has the nominal variance, so
  nothing changes. This piece is worth building.
- **The true depth does not bring the arm near the oracle.** It helps where noise rules (dim 1.09 to 0.77,
  passing its bar) and on the rough surface (1.34 to 1.20, still failing), and it hurts on flat texture (0.95 to
  1.13); without the gate it loses bright texture (3.10).
- **Why, as far as it was run down.** The oracle's gain lives where F-A acts: the matched filter applied only
  to the frequencies the lifted planes' levels 0 and 1 hold, with one width per level, reads 0.71 in B3
  (flat), and 0.14 of A0's error even with no noise. But the true-depth arm, with no noise, carries 33 times the
  election's B3 error (2.2 % of B3 signal power against 0.065 %): a bias, not noise. The mechanism I propose
  (ARGUED, not separated): a pyramid level of a lifted plane mixes components whose through-focus transfer is
  wider than the level's (the low-frequency residue of the site lift's prediction, and frequencies that fall on
  that level across the 2-D lattice), and the matched normaliser `sum t L / sum t^2` passes content with a wider
  transfer at up to `sqrt 2` its gain, where the election's `sum w L / sum w` passes any transfer at 1. Giving
  the arm every slot of the fine levels (`all`) with the lifted widths is worse (B3 1.74 to 1.81; not a fair
  test: `LL`'s widths differ).
- The second review's per-frequency arms on the same plant (depth known: 0.60 on the rough row;
  variance-aware: 0.635 on the unequal row) show what the method can reach. The engine's per-level form with
  the same truths does not reach it (1.20; 0.88), and with no noise it is biased: the gap is the per-level
  matched sum, not the truths.
- **So what buys what:** variance scales buy the unequal-planes row outright; the true depth buys the dim row
  and part of the rough one; neither, nor both, buys the flat butterfly row, where the gap to the oracle (1.13
  or 0.95 against 0.70) is the per-level matched sum in the pyramid itself. Before F-B is built for real, the
  estimator should be prototyped where each coefficient has one transfer (per frequency, in tiles), or with a
  normaliser measured per level, and judged on this harness.

### Question 1: what the real lifted planes' energy is made of

MEASURED with `STREHL_FUSION_EU_DUMP` (per frame and level, percentiles of `e / u` over every 7th coefficient;
`eu.py`, `eu_compare.py`; `results/q1-eu.txt`), F-A on, CPU fold, restoration off, `strehl-fa4.exe`; the
butterfly (99 planes) and the product stack (52, black ground), default assembly and `exact` assembly. Level 0
(level 1 agrees):

| Cause | How it was isolated | What it is |
| --- | --- | --- |
| The noise model | the frames' median coefficient; the darkest tenth (the product stack's ground); defocused butterfly frames | the typical coefficient reads **0.43 to 0.61** of the unit (product ground 0.47, defocused butterfly frames 0.5): on real lifted planes the model reads the noise about twice too high, not too low (the plant's noise-only run reads 0.94). It hides energy rather than adds it; it also makes `P` read low, so the gate opens more readily |
| Real in-focus detail | in-focus frames' 90th percentile against the plant's one in-focus plane | in-focus butterfly frames: p90 **10** (assembled groups) and 4.7 (refused groups); the plant's in-focus plane reads 12.7 (the reviewer). The body of the in-focus distribution sits at the calibrated detail level |
| The frame mean (32 to 70) | mean against percentiles | carried by the top tenth of coefficients (scales' edges, glints): the wrong statistic, as the reviewer said |
| Member mismatch, refused groups | `exact` assembly against the default rebuild, same frames | in-focus p90 unchanged (ratio **1.000** over 79 frames); defocused p50 0.95. No measurable share |
| Member mismatch, gate-assembled groups | not isolated: no exact arm for them; a one-shot fold (`STREHL_PIXEL_SHIFT=member1`) has no lifted planes, so F-A and the dump stay off | UNVERIFIED |
| Placement between planes | by construction: `e` is one frame's own energy | none |
| Plane levels (P1) | the measured divisors, 0.996 to 1.004 | under 1 % of energy (DERIVED) |
| The product stack | all frames | p90 0.73: no fine detail above the noise at f/8 and close focus, as round 1's half-stacks said |

**Conclusion:** the large figure was a mean over a tail of real, high-contrast detail; the typical real
coefficient sits below the noise unit; nothing found makes planes differ for reasons other than noise and
detail, and the one mismatch that could be tested (refused groups) contributes nothing measurable. The gate
does open on real stacks (43 to 53 % of coefficients). The noise unit for lifted planes should be measured on
the stack (it reads about twice too high), and the share of noise-limited fine detail in a real subject is
still the measurement to make before more estimator work.

## Disk

The worktree's `target` holds 4.6 GB (release CLI, debug and release test builds of strehl-core, the debug test
build of strehl-cli). Scratch under `C:\strehl-scratch\impl\matched-fusion\` is deleted at hand-back; what the
record cites is in `matched-fusion/results/` (scores, plant tables, the election's participation, every
render's exit, master SHA-256 and key log lines in `render-log-lines.txt`) and `matched-fusion/pictures/`. C:
fell to 108 to 119 GB free during the lane while other lanes rendered and built (this lane's scratch peaked
near 6 GB); 162 GB at the end of the renders. Round 2: `target` holds 4.7 GB (`dir /s`, 7,353 files); the
plant's stacks (about 0.6 GB) and every render are deleted at hand-back; C: 134 GB free then.
