# Lane matched-fusion: F2's cheapest arm (A8) in the engine; P1 not built

Brief: [briefs/matched-fusion.md](briefs/matched-fusion.md). Worktree `C:\strehl-scratch\impl\wt\matched-fusion`, branch
`impl/matched-fusion`, from 696f7c774. Scripts and results beside this file in
[matched-fusion/](matched-fusion/). Every figure below is from a command named here; the renders' environment is
the desktop's at every default ([matched-fusion/render.py](matched-fusion/render.py)), a fresh cache and warp map
per arm, the GPU lock taken through the queue for every render, the capture folders' listings unchanged after
every render (VERIFIED by `run.json`, `capture_unchanged`).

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

## Disk

The worktree's `target` holds 4.6 GB (release CLI, debug and release test builds of strehl-core, the debug test
build of strehl-cli). Scratch under `C:\strehl-scratch\impl\matched-fusion\` is deleted at hand-back; what the
record cites is in `matched-fusion/results/` (scores, plant tables, the election's participation, every
render's exit, master SHA-256 and key log lines in `render-log-lines.txt`) and `matched-fusion/pictures/`. C:
fell to 108 to 119 GB free during the lane while other lanes rendered and built (this lane's scratch peaked
near 6 GB); 162 GB at the end of the renders.
