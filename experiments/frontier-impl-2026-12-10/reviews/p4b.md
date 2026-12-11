# Review of lane p4b (P4 steps 3 to 5: the exact assembly), bars 1 to 5

Reviewer: independent; I reviewed the prototype (`reviews/p4-proto.md`) and did not write this lane's work.
Branch `impl/p4b`, lane head e97171219. Bar 6 is held by the root and is not judged here. Scratch was
`C:\strehl-scratch\impl\p4b-review\` (deleted at the end); my scripts and their printed output are kept in
`reviews/p4b/`. `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables-only debug, the lane's `target`.

## Verdict (bar 6 excepted): ACCEPT WITH FIXES

The fixes are for the root to schedule. I made no code change. Bars 1 to 5 reproduce to the digit. The
kernel agrees with the prototype as a second, independent implementation (Rust against Python, 2e-10 in
the weights). The switch-off path is clean. Before bar 6 is run, four things must change or be decided:

1. **The position-error gate measures the wrong quantity** (finding 1). It divides the tiles' scatter by
   the square root of their count, which is the error of the mean position. When the scatter is real
   variation across the frame, the error at a given place is the scatter itself, 3.5 times larger.
2. **Rule 51**: a heavy per-pixel CPU stage now runs ahead of the fold for almost every group (finding 2).
   The `accept` lane must time it before `exact` is offered anywhere. Moving it to the device is the
   root's decision, as the lane says.
3. **Only green's noise factor reaches the fold, and only the gates N11 already fed** (finding 3).
4. **Bar 6 needs the reworked offsets' uncertainty in `Plan::build`** in place of `1.2533 * spread /
   sqrt(n)`. Until then the windows branch of the gate is not honest, as the lane says.

## Findings, in order of weight

1. **Position error: the standard error of a mean, where an error per place is needed.**
   `pixel-shift-exact.rs:320-334` reads a member's position error as `rms / sqrt(tiles)` from N11's twelve
   tile fits (or `1.2533 * spread / sqrt(n)` from the windows). That is how well the *average* position is
   known. The kernel uses one position everywhere (unless N11 keeps a field), so what costs noise is how
   far the true position sits from it at each place. When the tiles disagree because the member really
   moved differently across the frame (rotation, the row term of the electronic shutter; the prototype's
   review measured 0.016 to 0.056 photosite within the tiles and extrapolated 0.06 to 0.17 to the corners),
   that error is the rms itself.
   - On the 2 s product stack the four groups refused sat at 0.052 to 0.070. With twelve tiles that means
     tile rms of 0.18 to 0.24 photosite.
   - Groups that passed just under the gate (0.045) have tile rms near 0.16.
   - The prototype's position-error plant costs 14 to 20 % of a noise power at 0.1 photosite rms.

   So either the scatter is estimator noise (then the gate is right and the 0.05 limit is loose), or it
   is real (then the gate passes groups placed 0.15 photosite wrong in parts of the frame). Nothing in the
   lane tells the two apart. Fix: gate on the rms about the placement used, or test whether an affine
   field explains the scatter and keep it (N11's `FIELD_GAIN` decides that today, not this gate). ARGUED
   from the code and the record's numbers; not measured per place.
2. **Rule 51.** The kernel runs on the decoder thread that decoded the group (`merge_cmd.rs:5922-5929`,
   `RawPyramidSource::decode_with`), with its bands on the shared rayon pool (`pixel-shift-exact.rs:513-555`).
   That is where and how N11's rebuild runs, so the cost is of the same kind. The volume is not the same:
   - N11 rebuilt the refused groups (22 of 52 on the product stack, 6 of 30 on `stillD`). `exact` takes
     43 of 52 and 29 of 30.
   - Each assembled site computes red, green and blue (37, 74-81 and 37 taps): about 9 to 10 G
     multiply-adds a 61 MP group, plus the leave-one-out guard on every 16th row pair, plus four 66 MB
     buffer copies.
   - `SLOTS = 2` (a mutex and condvar, `:237-265`) blocks any further decoder thread until a slot frees.
     When decoding runs behind the fold, the fold waits on it.
   - Under `exact` every four-shot group is decoded whole (`assembles_measured`, `assemble_measured_rows`
     returns `None`), so the restoration's partial decodes become whole decodes.

   Nothing is listed, sorted or uploaded per site. The kernel table is per group (12 designs and 8 guard
   designs; one set per 512-photosite block when a field is kept). With the switch off nothing of this runs:
   every new branch is behind `self.assembly.exact()`, and `measure_fields` now also computes the rms over
   points it already holds (`measured-assembly.rs:609-618`), which is O(tiles). VERIFIED by reading;
   timings are the `accept` lane's.
3. **Noise reaches the fold as N11's did, in green only, as one whole-band number.**
   - `record_scale(index, noise_factor[1])` (`:677-678`) carries green's factor. `demoted_noise::frame_model`
     applies it in the two fold gates that already read N11's factor: the CPU fold's luma variance
     (`merge_cmd.rs:7981`) and the GPU fold's green noise (`:7280`).
   - Red and blue factors are not carried. On `stillD` they differ little at the median (1.04 / 1.05 /
     1.04), but g29's are 1.56 / 1.27 / 1.56 (`p4b/engine-summaries.json`).
   - The focus pass, highlight fusion and the restoration's noise gates read the stack's model, as they do
     for N11's planes.
   - The factor is `sum w^2`, a whole-band number. The kernel's noise rises with frequency: for g02, green
     is 1.011 / 1.023 / 1.054 / 1.058 over nominal from 0.05 to 0.45 cycles/px (`noise_rings.py`).
   - The assembled values are written back as `u16` (`:526-541`; green keeps half a DN). That adds 1/12 DN²
     to red and blue, about 5 % of the read noise's variance at black. N11 does the same, and no factor
     counts it.

   Spec step 4 asks for "the injected noise model for that plane", so this is the same plumbing as N11,
   not "everywhere a later stage reads it". MEASURED (factors) and VERIFIED by reading (paths).
4. **Bar 1's flat-prior control fails only red.** Green reads 0.93 / 0.93 / 0.91 / 0.92 / 0.92 on the score,
   on the floor. It fails on noise (1.10-1.24 over nominal). The record says "fails red's floor by 0.03 to
   0.11", which is right; the acceptance table's "flat prior ... fail" should say red and noise. My own
   controls fail in both colours (question 1).
5. **Fallback tests: one path is tested only in the core.** Members nearly coincident reaching `singular`
   is tested in `strehl-core` (a strict ladder) but not through `Plan::build`'s fallback in the CLI. Every
   other fallback has a CLI or core test (question 2).
6. **Bar 3's worst pair (1.27) is scene structure, not noise** (question 3). The bar's statistic is a
   whole-band spatial variance of a difference. It carries defocused structure wherever two arms register
   differently.

## Questions

### 1. Bars 1 to 5 reproduced

| Bar | Lane | Mine (exit 0 each) |
| --- | --- | --- |
| 1. Plant, engine kernel | green 0.92 / 0.92 / 0.91 / 0.92 / 0.93, red 0.91 / 0.91 / 0.91 / 0.91 / 0.92 | identical to the digit (`bars.py plant`, same seed) |
| 1. Swapped, flat prior, 0.1 told wrong | fail as listed | identical |
| 2a. Weights against `kernel.design`, 34 sets | 2.3e-10 | 2.28e-10, 15,982 taps, none in one design only |
| 2b. Planes against `kernel.apply`, 30 groups x 20 tiles x 3 colours | 5.3e-3 DN, 5.8e-6 of the signal | 5.305e-3 DN, 5.80e-6 (my own crops from the probe) |
| 3. Flat-tile noise over prediction, median | 1.0004 / 1.0067 / 0.9944 | 1.0004 / 1.0067 / 0.9944; pooled pairs 0.92-1.27 green |
| 4. Continuity at 0.01 photosite | 0.027 | the core test passes (rebuilt, "Compiling strehl-core" seen) |
| 5. GPU fold, `exact` | `09c60107...` | `09c60107...` (own cache) |
| 5. CPU fold, `exact` | `09c60107...` | `09c60107...` (own cache) |
| 5. Off, GPU / CPU | `8a3fde3a...` both | `8a3fde3a...` both (own caches) |

Bar 5: `render.py` (the lane's, my scratch and queue tickets), the 2 s product stack, each render with its own fresh cache folder, so no warp map or group journal was shared between the GPU and CPU arms. All four exit 0.

Tests: `cargo test --locked -p strehl-core --lib exact_assembly`, 12 passed after a forced rebuild;
`cargo test --locked -p strehl-cli --lib -- exact measured_assembly pixel_shift`, 73 passed, 3 ignored
("Compiling strehl-cli" seen). Clippy (`-D warnings`): 44 errors in `strehl-core` and some in
`strehl-cli`, none in this lane's lines. The two in `measured-assembly.rs` are at lines 2363 and 3897,
untouched by the lane. `rustfmt --edition 2024 --check` on the three new files: exit 0.

**My own must-fail controls** (`ctl.py`): Rust designs for positions an implementation could get wrong,
applied to the planted scene with the samples at the true positions. Noise-free error over signal at
0.15-0.20 cycles/px, against the same group told right:

| Defect | g10 green | g10 red | g29 green | g29 red |
| --- | --- | --- | --- | --- |
| told right | 4.2e-7 | 1.8e-5 | 5.7e-7 | 1.6e-5 |
| every position negated (the "q sees q - p" convention reversed) | 0.82 | 1.0 | 1.2 | 1.4 |
| x and y exchanged | 0.71 | 0.98 | 1.1 | 1.2 |
| member 3 a whole photosite off, lattice not reassigned | 4.1e-2 | 6.1e-2 | 7.1e-2 | 0.15 |

The noisy pair score with only g29's kernel wrong: negated positions read 1879 / 1218 / 570 / 164 / 43 in
green on the pairs with g29 (0.92 on the others). The unreassigned slip reads 1.56 / 4.68 / 7.58 / 4.92 /
2.24 green and 1.97 / 4.14 / 4.40 / 3.73 / 4.91 red. Every control fails both instruments. MEASURED.

**Is bar 5 a real agreement?** No, not of two implementations. The kernel exists once: it runs on the CPU
decoder threads and writes N11's virtual group (`OUTPUT_OFFSETS`, gains 1, no residual). Both folds then
gather the same `u16` samples. So "GPU = CPU with `exact` on" follows from the folds' existing agreement
on any virtual group. It shows that the exact path adds no fold-specific code, which is worth knowing,
but it tests the folds, not the assembly. The independent agreement is bar 2: Rust against Python, in
the weights (2e-10) and in the planes (6e-6). Bar 5 becomes a real test only when the kernel is ported
to the device (finding 2).

### 2. Fallbacks

| Case | Built | Test | Falls back to | Reason in the record |
| --- | --- | --- | --- | --- |
| Failed measurement (member not placed, unmeasurable) | yes | CLI `groups_it_does_not_take_go_as_refused_sends_them` | today's path | `exact.fallback` "a member not placed ..." |
| Large uncertainty | yes, but the statistic is wrong (finding 1) | CLI `a_position_not_known_well_enough_falls_back` | `refused`'s path | "member k position known to x (tiles/windows)" |
| Nearly coincident, by noise gain | yes: ladder 0.1 / 0.3 / 1.0, then `singular` | core only (finding 5) | `refused`'s path | "members nearly coincident ..." |
| Whole-photosite slip | yes, not a fallback: the measured integer offset is part of the position; the lattice is the member's own | core and CLI `a_slipped_member_is_assembled_on_its_own_lattice` | n/a (assembled) | `positions` |
| Clipped samples | yes, per site: a support that reads a clipped sample takes the nearest sample(s); pinned if those clip | core `a_clipped_sample_is_not_spread_into_its_neighbours` | per site, the nominal estimate | `nearest_sites`, `pinned_sites` |
| Motion not one shift | yes: leave-one-out guard, chi over 3 in over 2 % of tiles | core guard test, CLI `motion_in_part_of_a_group_falls_back_to_todays_path` | `refused`'s path | "members disagree after assembly ..." |
| Positions varying across the field | partly: N11's twelve-tile affine field when N11 keeps it; designs per 512-photosite block; the windows-based field the review asked for is not built | core `a_field_designs_each_block_at_its_own_positions` | n/a | `field_px`, `designs` |

Every fallback goes to what `refused` does with that group: a passing group at its offsets with residuals
compensated, a refused one rebuilt by N11. VERIFIED (`fallback()`, `:704-743`). The reason is written to
`exact.fallback` and printed once per process.

**Gain limit: 4 is right.** The number that decides it: on `stillD` the worst real group, g29, has its
worst red parity at **3.12 times** the nominal gain at s2 = 0.03. It is the only group between 2 and 4;
every other is under 2 (`p4b/engine-summaries.json`, the engine's own summary). With a limit of 2 the ladder must
go to s2 = 1 for g29: the prototype review measured 2.25 / 0.81 = 2.8 at 0.1 and 2.4 at 0.3. That is the
Wiener softening (red 0.91 at 0.30-0.35) on the series' most displaced group, and the lane's measured red
error rises 19 times (7e-4 to 1.3e-2). With 4, a member 0.1 photosite from another's parity is still
caught: it lands at s2 = 0.3 with 3.76 (the probe's `near-parity-0.1` set), where it would otherwise read
19 to 64. The limit's job is near-singular groups, whose gains run to tens, not displaced ones at 1.5
to 3.

### 3. Noise

Carried into the one injected model by the same route as N11's planes, in two places, green only, whole
band (finding 3). Not everywhere a later stage reads noise.

The worst pair, 1.27 (g02, g10, green), split by ring (`noise_rings.py`; Monte Carlo prediction through
each group's Rust weights):

- Over all 435 pairs, measured over predicted: green median 1.002 / 1.004 / 1.007 / 1.004 in 0.05-0.15 /
  0.15-0.25 / 0.25-0.35 / 0.35-0.45 cycles/px; 95th percentile 1.063 / 1.026 / 1.030 / 1.022. Red and blue
  are within 3 % at the 95th percentile above 0.15.
- (g02, g10): 1.174 / 1.040 / 1.033 / 1.005. The excess sits in the lowest ring, which carries defocused
  structure. Tile 4 (4992, 7296, 1117 DN) reads 1.64 there and 1.05 / 1.06 / 0.97 above.

So the kernel's noise is its prediction within about 1 % at the median in every ring, and the 1.27 is
structure that does not cancel. The exact plane sits at member 1's frame and the nominal one at the
members' mean, so the two arms' differences between groups carry different misregistration. MEASURED.

### 4. Where it runs

Finding 2. It is the existing rebuild's place and kind (decoder thread, shared pool, virtual group), at
roughly twice N11's group count and with a heavier kernel. Nothing new is serial on the thread that feeds
the device. But `SLOTS = 2` can stall the decoders behind it, and whole decodes replace partial ones.
Nothing is computed with the switch off. Nothing is listed or uploaded per site per frame.

### 5. Fields

Built in the core (`KernelGrid::by_blocks`): one design set per 512-photosite block, at the block centre's
positions quantised to 1/1024 photosite, with blocks of equal positions sharing a set. The table stays
small: at most 19 x 13 = 247 sets on a 61 MP frame, each 12 designs of up to 81 taps and 8 guard designs.
The stack feeds it only N11's affine fields, which N11 keeps when they cut the tiles' rms by `FIELD_GAIN`.
None was kept on `stillD`. A field fitted over windows spread across the frame (the prototype review's
question 5) is not built. The plane's noise factor is the worst block's, which is conservative.

### 6. Bar 6 so far

- `stillD` 29 of 30 is the probe's decision (`p4b-exact-probe groups`, `decide_exact`) with the witness's
  positions. These are groups the engine *would* assemble exactly, not a render. The 30th, g29, is refused
  by the witness's local test, which `exact` does not override.
- The product stack's 43 of 52 is from a render's four-shot line: assembled exactly in the render that
  produced `09c60107...` (I reproduced that render). It is 30 assembled plus 13 more than the default. The
  master comparison against the default is flat tiles first, but has no native crops and no pair readings.
- Left to run once the offsets are reworked:
  - the 1 s dense stack (at least 115 of 121, and no worse than first shots on detail and blank tiles);
  - the equal-time pair;
  - `stillD`'s per-plane noise within 1.1 of design, pair differences at 0.20-0.35 and red's plane shift
    (one-group renders);
  - today's product stack;
  - native crops of formerly rebuilt groups under one display transform;
  - rule 51 timings (`accept` lane).
- Before those: replace the windows branch's error with the reworked uncertainty and fix finding 1.
  Otherwise bar 6's counts depend on a gate statistic that does not measure what costs noise.

### 7. The place for `STREHL_FILLED_SITES=assemble`

The place is right: the design (`design_at`'s sample filter) and the grid lookup, which `assemble_band`
already does once per row segment. Two cautions for the P6 lane:

- The filter today is by member (`&dyn Fn(usize) -> bool`). Filled blue rows are whole sensor rows at
  irregular gaps (P6: 514 of 3088 blue rows), so the filter must take the sample's absolute row. The
  designs then depend on which filled rows fall inside the support near each output row. That is a small
  table keyed by row pattern, not per site.
- The record suggests handling them "as a clipped sample is left out per site". Do not do that. The
  clipped path drops to the nearest samples (the nominal estimate). With one blue row in six filled and a
  2.5-photosite support, most blue sites would lose the exact assembly. Re-design without those taps
  instead.

Nothing in the lane's code is in the way of either.

## Evidence labels

| Claim | Label |
| --- | --- |
| Bar 1 at the floor, controls fail | VERIFIED; flat prior fails red and noise only |
| Bar 2 weights 2.3e-10, planes 5.8e-6 | VERIFIED |
| Bar 3 within 1 % at the median | VERIFIED; per ring as well |
| Bar 4 0.027 at 0.01 | VERIFIED (the test passes; the number not re-printed) |
| Bar 5 GPU = CPU, off identical | VERIFIED (four renders, own caches); the exact-on agreement follows from one CPU implementation (question 1) |
| Gain limit 4 | VERIFIED (g29 3.12, the only group between 2 and 4) |
| Position error "derived from the measurement's own error" | ARGUED wrong statistic (finding 1) |
| Plane noise into the injected model | VERIFIED for the two fold gates, green only (finding 3) |
| `stillD` 29 of 30, product 43 of 52 | VERIFIED as the probe's decision and one render's line |

## What I could not check

- The lane's research-test failures (18 need root inputs; 2 pass alone): not re-run.
- The guard's level on a bright, very textured subject: no such stack in the set.
- Rule 51 timings: not mine.

## Hygiene

Lane commits scoped to its files and its records. Scratch `C:\strehl-scratch\impl\p4b\` is gone. No
lane process found running. My GPU use went through the queue (tickets `...-p4b-review.txt`), holding
the lock for one render at a time.

## Bar 6 (second review, lane head a5ec97652)

Reviewer's scratch `C:\strehl-scratch\impl\p4b-review2\` (deleted at the end). Kept: `p4b/` (scripts, outputs,
`restoration-lines.txt`, `renders2.txt`) and `p4b/crops/` (native crops, 384 px, no resampling, one display
transform per pair, origins in each `*-crops.json`). Binary built from a5ec97652 ("Compiling strehl-core /
strehl-cli" seen). Seventeen renders through the GPU queue (tickets `...-p4b-review2.txt`), each with its own
fresh cache, exit 0 each.

### Verdict on bar 6: ACCEPT, with three findings for the root

`exact` does what the record says on the masters, and every master byte the lane cites that I re-rendered
reproduces (`renders2.txt`: D, B5, B6, the dense chunk 1, restored and not; the product stack off).

The worrying result, D softer after the restoration, is not a defect of the assembly. With the restoration
off, `exact` carries as much detail that repeats between captures as the default, or more, in green and
blue, and far less that does not repeat. Its red at 0.15-0.25 cycles/px is lower because the default's
red there is green's detail carried into red. The restoration then treats the two arms differently, for
reasons that are the restoration's own (finding B1).

Findings:

- **B1. The restoration decides per arm, and can switch itself off.** It fits the system's cutoff on each
  render, and its noise gate keys on one frame's modelled noise, not on the master's. Under `exact`:
  - D's cutoff fits higher (red 0.414 against 0.392, green 0.464 against 0.440). The designed lift is
    smaller: red x1.29 / 1.78 against x1.40 / 1.89 at 0.1-0.2 / 0.2-0.3 cycles/px; green x1.31 / 1.61 / 2.32
    against x1.37 / 1.76 / 2.80.
  - The gate opens less: red's mean weight is 0.032 against 0.046, samples over 0.9 are 0.4 % against
    2.4 %; green 0.052 against 0.055. The gate compares the increment with one frame's noise, so a master
    that is quieter than that (exact) is left alone more often.
  - **B5 under `exact` plans 7 in-focus tiles against the default's 8, and the restoration is NOT
    APPLIED** ("at least 8 are needed"). A stored fit (B6's, given through the cache) does not change that
    (bytes `25f17ea1...` again).

  So whether, and how hard, a stack is restored flips with the assembly for reasons unrelated to the
  picture's real sharpness.
- **B2. The guard cannot catch motion confined to the subject.** With the witness's local test no longer a
  fallback, the guard is the only check on motion inside a group. It falls back when more than 2 % of
  *judged* tiles disagree, and every tile of the frame is judged: 3,750 of 128 px, so 75 tiles. On every
  real group of the lane's records it read 0 disagreeing tiles (295 groups), 1 (7) or 10 (1). That
  includes the eleven groups the local test refuses today (0.56 to 0.92 px at p99), all assembled.

  A focus-stack plane's in-focus region is often under 2 % of the frame, and defocused ground cannot show
  a misplacement. So motion confined to the subject is accepted by construction. ARGUED from the code
  (`exact_assembly::GuardSummary`, `GUARD_SHARE`) and the records; I did not plant it in the stack. Fix:
  count the share over tiles whose leave-one-out prediction carries detail above the noise, or fall back
  on any tile over a higher level inside the subject.
- **B3. The two slots are documented, not fixed** (as the lane says). Now the windows measurement also runs
  on every group, on the decoder threads. For the `accept` lane.

### Question 1: the headline numbers, reproduced

| Stack | Measure (`masters2.py`), exact over default, median over tiles | Lane | Mine |
| --- | --- | --- | --- |
| D | flat-tile noise R / G / B | 0.85-0.63 / 0.64-0.83 / 0.86-0.60 | R 0.854 / 0.726 / 0.628 / 0.805; G 0.644 / 0.585 / 0.674 / 0.831; B 0.862 / 0.675 / 0.596 / 0.796 |
| D | detail, restored | R 0.86 / 0.72 / 0.71 / 0.70; G 0.96 / 0.93 / 0.85 / 0.71 | R 0.857 / 0.715 / 0.713 / 0.704; G 0.957 / 0.930 / 0.850 / 0.711; B 0.883 / 0.855 / 0.813 / 0.712 |
| D | detail, restoration off | R 0.97 / 0.87 / 0.96 / 0.93; G 1.02 / 1.07 / 1.14 / 1.02 | R 0.969 / 0.869 / 0.963 / 0.930; G 1.018 / 1.072 / 1.138 / 1.019; B 0.965 / 0.963 / 1.052 / 0.980 |
| dense chunk 1 | flat-tile noise | 0.39-0.73 | R 0.454 / 0.459 / 0.403 / 0.650; G 0.463 / 0.512 / 0.557 / 0.724; B 0.487 / 0.423 / 0.383 / 0.641 |
| dense chunk 1 | detail, restored | R 1.02 / 0.67 / 0.92 / 0.56; G 1.07 / 1.33 / 1.66 / 0.69 | R 1.024 / 0.668 / 0.912 / 0.568; G 1.067 / 1.326 / 1.659 / 0.696; B 0.932 / 0.976 / 1.291 / 0.606 |
| B6 over B5 (null), restoration off | relative flat noise | default up to 1.24, exact within 9 % | default 1.00-1.24; exact 0.91-1.02 |

Rings 0.05-0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.50 cycles/px. The measures, each in a sentence:

- **Flat-tile noise.** The ring power of the 60 flattest tiles (ranked on both masters), exact over
  default. It is read first. It can be fooled by structure left in a "flat" tile, which reads as noise in
  both arms, and by the restoration's gate, which leaves flat tiles alone, so it says nothing of restored
  noise on detail.
- **Detail** (`masters2.py`). A textured tile's ring power less a noise fitted on the flat tiles at its
  level. It counts any power: aliasing, colour borrowed from green, the restoration's lift, and noise the
  restoration amplifies on detail (the flat fit does not see that noise, because the gate is shut on flat
  tiles). It therefore reads in favour of the arm with more artefacts and more restored noise.
- **Repeating detail** (`repeat.py`, mine). The cross power of two captures of the same plan (B5, B6),
  each B6 tile registered to B5's per arm. Only what both captures carry counts. Controls (`repeat_ctl.txt`,
  on B5's master): added noise leaves it at 1.000; a [1 2 1] blur reads 0.85 / 0.43 / 0.18 / 0.03, the
  blur's squared transfer. It can be fooled by anything the pipeline makes deterministically from the
  scene, such as a demosaic's colour borrowing or a restoration halo: those repeat. So it is paired with
  the coherence test below.

### Question 2: red and blue at 0.15-0.25, with the truth in hand

Planted (`redplant.py`; a field with the prior's spectrum, noise-free, at stillD's g10 and g29 positions and
the nominal places; red either sharing green's detail or with its own). Red at 0.15-0.25 cycles/px:

| Arm | Output power over truth | Transfer (cross with truth) | Error over signal |
| --- | --- | --- | --- |
| exact kernel (prior, s2 0.03, R 2.5) | 1.000-1.002 | 1.000-1.001 | under 1e-3 |
| nominal places, displaced group (g10 / g29) | 0.82 / 0.92 | 0.83 / 0.84 | 0.16 / 0.24 |
| first-order compensation (the default for passing groups) | 1.12-1.15 | 1.06 | 0.01-0.02 |
| one shot, colour-difference demosaic (emulated), shared detail | 1.72 | 1.31 | 0.10 |
| one shot, red with its own detail | 0.89 | 0.67 | 0.55 |

Real data, restoration off:
- B5/B6 repeating detail, exact over default (`rep-nr.txt`): red 1.02 / **0.80** / 1.01 / 1.39, green
  1.07 / 1.22 / 1.39 / 1.59, blue 0.96 / 0.97 / 1.17 / 1.45. Not repeating: 0.29 to 0.79 of the default's
  in every ring and colour.
- Red-green coherence at 0.15-0.25 (`coherence.py`): default 0.826, exact 0.735 on B6; 0.843 against
  0.803 on D.

The default's extra red power at 0.15-0.25 repeats, so it is not noise. But it is entirely the part
coherent with green: scaling by coherence, the default's green-coherent red is about 1.03 of exact's total
red power against exact's 0.735, and its red independent of green is about 0.22 against exact's 0.27.
**So the 0.67-0.96 is not a loss from the kernel.** The default fills red from green (one-shot and
rebuilt planes) and overshoots it (first-order compensation, 1.12-1.15 on the plant). The exact kernel
returns what the red samples carry, within 0.2 % on the plant. Whether a picture wants green's detail lent
to red is a demosaic's choice, but it is not red's measurement. MEASURED (plant and real data); the
one-shot demosaic is an emulation (DERIVED).

### Question 3: softer after the restoration

The mechanism is finding B1, with the numbers from the restoration's own report (`restoration-lines.txt`).
Both arms restore towards the same target MTF (0.68 / 0.42 at 0.2 / 0.3 cycles/px). But the gate applies
the lift to about 3 to 5 % of samples, and fewer under `exact`. Where the gate is shut, each arm keeps its
own planes, and those are sharper under `exact`. Where it opens, the default gets a larger lift on planes
that carry more borrowed and non-repeating content.

Which arm is right, by detail that repeats? With the restoration on, B5 and B6 are not comparable under
`exact`: B5 is not restored at all (finding B1). The restored cross power (`rep-restored.txt`, red 0.60 at
0.15-0.25) therefore compares an unrestored capture with a restored one, and I do not use it. With the
restoration off, the planes the restoration works from keep as much repeating detail or more under
`exact`, and much less that does not repeat (question 2). D's restored master, which reads 0.70-0.96, takes
less lift for the restoration's reasons, not the assembly's.

What a viewer sees (`crops/D-restored-*`, `D-unrestored-1-*`, `B6-unrestored-0-*`; origins in the JSON;
default left, exact right when viewed as pairs):
- Restored D. The beads' outlines are the same. The default is crunchier: more single-pixel colour grain,
  darker rims between beads, and red, green and blue specks. `exact` is cleaner and very slightly softer
  at the bead edges.
- Unrestored. The default shows dark single-pixel specks inside the blue beads (`D-unrestored-1`, at about
  (60-130, 180-250) of the crop) that `exact` does not have.
- Dark ground (`B6-unrestored-0`, `D-corner-3` at 8x gain). The default carries coloured speckle that
  `exact` mostly does not.
- **Both: cleaner, and a little softer after the restoration.** Softer is not visible without the
  restoration.

### Question 4: the smallest correct change

Not inside P4: it belongs to the restoration items. In order of size:

1. Key the noise gate's threshold on the noise the master actually carries. The restoration already
   measures it on the half-stacks. Today it uses one frame's modelled noise (`optical-restore.rs`
   `gate_weights`, `set_noise`). That alone puts a quiet master's lift through where the detail exceeds
   its own noise.
2. Fit the cutoff once per gear (the cutoff store exists for that), not per arm. Then the target and lift
   do not move with the assembly.
3. Make the "at least 8 in-focus tiles" rule fall back to a stored fit, not to no restoration.

Item 1 is the one that makes `exact` read as sharp after the restoration as before it. None of them
changes the assembly. P4 has nothing to change for this, beyond not being made a default before them.
ARGUED from the report lines and the code; not built.

### Question 5: the witness's local test, and few windows

- Dropping the local test under `exact` is right in principle. The test reads motion at the witness's
  inflated scale, and the positions now come from the windows. But it leaves the guard as the only check,
  and the guard is diluted (finding B2). Until B2 is fixed, I would keep the local test as a fallback when
  the guard has fewer than about 20 detailed tiles to judge.
- The few-windows rule (2-4 windows accepted when their chi-square about the combined position is under
  the 95th percentile for n-1 degrees of freedom, sigma widened by sqrt(5/n)) is coded as the record
  describes (`pixel-shift-windows.rs:1241-1290`). The chosen windows never overlap (module doc, step 3),
  so the agreement test is between independent windows. A false accept I could construct: two windows on
  one small subject that agree while a member slipped non-rigidly elsewhere. The guard should then catch
  it, but it is diluted (B2).
- Off is unchanged: the rule runs only under `STREHL_PIXEL_SHIFT_OFFSETS=windows` or `exact`. The default
  (witness) master is byte-identical (question 6). Under `windows`, outputs change for groups with 2 to 4
  windows; that mode is opt-in.

### Question 6: folds

| Render | GPU fold | CPU fold |
| --- | --- | --- |
| 2 s product stack, every switch at its default | `8a3fde3a...` | `8a3fde3a...` (the base's bytes) |
| D, `exact` | `5e850f36...` | `5e850f36...` |

Both arms used a fresh cache each. As before, the exact-on agreement is the folds agreeing on one CPU
assembly's samples.

### Question 7: artefacts

- No zipper or colour fringe at the subject's edge or along hairs (`B6-unrestored-0` at the edge and hair).
- Flat areas (`nyquist.py`, the 60 flattest tiles of D). Power at the Nyquist corners over the
  surrounding ring: default (0.5, 0) 10.6, (0, 0.5) 12.1, (0.5, 0.5) 1.45; exact 9.7, 9.6, 0.59. Both arms
  carry a strong period-two row and column pattern of about equal size, so it is not the kernel's (P6's
  filled rows or the sensor's pattern are the candidates; not run down here). `exact` adds nothing at
  Nyquist and has less on the diagonal. The parities' level spread is the same in both (8.5 of the
  parity mean's noise, median).
- Corners (`D-corner-*`). The bright defocused corner is smooth in both. The dark corners are cleaner
  under `exact` at 8x gain. No field was kept on these stacks (the lane's field is held constant past the
  windows' box), so nothing is extrapolated there to look at.

### Evidence labels for bar 6

| Claim | Label |
| --- | --- |
| Assembled counts (dense 121, D 52, B6 32, B5 31) | VERIFIED for the renders I repeated (same master bytes) |
| Noise lower under `exact` (dense 0.4-0.7, D 0.58-0.86) | VERIFIED |
| Red and blue at 0.15-0.25 lower | VERIFIED; it is borrowed green, not a loss (MEASURED on plant and real data) |
| D softer after the restoration | VERIFIED as a reading; the mechanism is the restoration's per-arm cutoff and gate (B1) |
| Equal-time null within 9 % under `exact` | VERIFIED (0.91-1.02) |
| The guard replaces the local test | not shown; diluted by construction (B2, ARGUED) |
| Off identical, folds equal with `exact` on | VERIFIED |

Not re-run: the equal-time pair proper (B7), the product stack's masters, the one-group renders, the
few-windows sweep (`review2_controls`).

## The guard after rework (lane head 73ff187f5)

Scratch `C:\strehl-scratch\impl\p4b-review3\` (deleted at the end); outputs kept in `p4b/guard/`. Binary
from 73ff187f5 plus my fix below ("Compiling strehl-core / strehl-cli" seen), renders through the GPU queue
(tickets `...-p4b-review3.txt`), each with a fresh cache.

### Verdict: ACCEPT WITH ONE FIX (made, one commit on `impl/p4b` after 73ff187f5)

The rework does what it says: tiles with detail, a cluster of four, chi 2.5. It catches every movement of
0.3 photosite or more that I planted on a subject with four or more tiles of detail, and it makes no false
alarm on real stacks. One defect, fixed: **a subject with fewer than four tiles of detail could never fall
back**, because the cluster rule needs four touching tiles and the share rule four disagreeing ones. A
subject of 0.1 % of the frame (one tile with detail), moved a whole photosite in one member, passed with
chi 16.6 on its tile.

The fix (`GuardSummary::falls_back`):
- When fewer tiles have detail than a cluster needs (`too_small_for_a_cluster`), any one of them that
  disagrees falls the group back.
- `judged()` is false when no tile has detail. The record gains `guard.judged`, and the line now says
  "guard COULD NOT JUDGE movement" instead of passing in silence.
- The line counts the guard on the tiles with detail ("k of n tiles with detail disagree, largest
  cluster c"), no longer "0 of 3750 tiles".

Test: `a_subject_too_small_for_a_cluster_is_still_judged` (the same plant unmoved passes). Every real group
I probed has 30 or more tiles with detail, so no real master changes (below).

### 1. Confined movements (`review_guard_plants`, ignored test, release, exit 0; `p4b/guard/plants.txt`)

The frame is 4096 x 3072 (768 tiles); the plants are the lane's (black ground, textured subject), member 3
moved unless stated. Before the fix:

| Plant | Smallest caught | Slips |
| --- | --- | --- |
| Disk 30 % | 0.1 | none |
| Disk 3 %, members 2 and 3 moved together | 0.1 (cluster 12) | none |
| Disk 0.3 % (4 tiles with detail) | 0.3 | 0.1 (no tile disagrees: below detection) |
| Disk 3 % at the frame's left edge (6 tiles with detail) | 0.3 | 0.1 (2 tiles disagree, cluster 2) |
| Disk 0.1 % (1 tile with detail) | **none before the fix**; 0.5 and 1.0 after | before the fix: 1.0 (chi 16.6) |
| Disk 3 %, weak texture | 1.0 | (the lane: 0.3 slips, 0.5 caught) |
| Antenna 4 px wide, moved across | 0.3 (cluster 11) | none at 0.3 to 2 |
| Leg 6 px wide, horizontal, edge 1.5 px | 0.3 (5 tiles disagree; share rule) | none |
| Leg 6 px wide, edge 2.5 px (softer) | none at 0.3 | 0.3 (2 tiles, cluster 1) |

A false alarm I found on a plant: the same horizontal leg *still*, with a 0.8 px edge, falls back (4 of 19
tiles disagree). An edge that sharp carries content above the optics' band, which the kernel's model
excludes. With 1.5 or 2.5 px edges the still leg passes, so I read it as an artefact of an unphysical
plant (ARGUED). It is worth knowing for clipped glints, which are excluded from the guard.

Is what slips visible after the fold and restoration? An engine render of a planted group is not
possible: the stack takes real captures only. The lane's assembled-plane crops (`results3/crops/`, weak
texture, 3 %, 0.3 photosite) show the moved plane and the still plane indistinguishable at native size;
the difference is visible only amplified eight times. The fold does not hide it: where that plane is the
sharpest it wins the selection. The restoration lifts the echo with the texture, so its relative size
stays about 12 % of a low-contrast texture. A shift of 0.3 photosite does not double an edge; it softens
it slightly. ARGUED, not rendered.

### 2. Where the numbers come from, and where the guard cannot speak

- `GUARD_DETAIL` 0.5 is a design statement: 0.2 photosite of misplacement would add half a noise unit to
  a tile's chi.
- `GUARD_CHI_DETAIL` 2.5 is the lowest level at which the false alarms on 182 real still groups stay at
  one.
- `GUARD_CLUSTER` 4: the real groups' largest cluster is 1, apart from B6 plane 7; the still plants'
  largest is 3. These numbers come from five stacks at ISO 100, 1 to 3.2 s.
- I probed (`p4b-exact-probe groups`, `p4b/guard/probes.txt`):
  - three ISO 800, 0.4 s groups (`C-hold`): 30 and 31 tiles with detail and none disagreeing; the third
    is not placed by its windows ("uncertainty above the limit");
  - B6: 40 to 48 tiles with detail per group.

  The dim end is held up before the guard: lamp-off (`dark4`) and defocused flat groups (ISO 1600, 6400)
  are refused by the windows ("no window above the level floor", "fewer than five windows") and go to
  today's path.
- The guard is short of tiles only for a subject the windows can place but which has under four
  128-photosite tiles of detail (about a 0.3 % subject or smaller). After the fix it judges tile by tile
  there, and says "COULD NOT JUDGE" with none. It is not a fallback with none: a group without detail has
  nothing a misplacement could double.

### 3. B6 plane 7 (group index 6)

Per window of 256 photosites with detail (`localpos.py`, binned, phase correlation 1/100 cell), against the
neighbouring group as control (`p4b/guard/localpos.txt`):
- **No local movement.** Every member's displacement is the same inside the run of disagreeing tiles as
  outside: deviation 0.02 photosite median, at most 0.1 in one window. The control reads the same.
- **The members differ in sharpness, two against two, over the whole frame.** High-band power over member
  1's: member 2 0.97, member 3 1.13, member 4 1.14-1.18, inside the run and outside alike. The control
  group reads 0.99 to 1.03.

So shots 1 and 2 are softer than 3 and 4 (a focus or blur change part-way through the group). It is not a
member slip and not an edge effect of the measurement. The guard is right to send the group back. Its
culprits, members 2 and 4 in turn, are the two halves predicting each other.

With the production thresholds the guard reads 19 of 42 tiles, cluster 11. The record's "10 of 23,
cluster 4" comes from `guardmaps.py`'s trial thresholds (detail at least 1, chi 3), not the shipped ones.

**Today's default with this group:** the witness reads "offsets unmeasurable" and the group is demoted to
member 1, **one shot**. The default is not "rebuilt from measured positions", as the record says. Under
`exact` the fallback does the same (`one shot` in the four-shot line). The frame line's words "rebuilt from
measured positions as refused groups are" are therefore wrong for this group; they should name what
happened. That is cosmetic, and I left it.

### 4. False alarms and off

| Render (fresh caches) | Master | Reading |
| --- | --- | --- |
| D, `exact`, new guard and fix | `5e850f36...` | the same bytes as before the new guard: no group of D changed |
| B6, `exact`, new guard and fix | `1614d8ec...` | 31 assembled exactly; plane 7 falls back (the only one); one shot |
| 2 s product stack, defaults, GPU fold | `8a3fde3a...` | the base's bytes |
| 2 s product stack, defaults, CPU fold | `8a3fde3a...` | the base's bytes: off identical on both folds |

Tests:
- `cargo test --locked --release -p strehl-core --lib -- the_guard a_subject_too_small guard`: 10 passed, 2
  ignored, exit 0.
- `cargo test --locked -p strehl-cli --lib -- pixel_shift_cmd::exact`: 7 passed, exit 0.
- Clippy `-D warnings` on both crates: no lint in the touched files (the base's lints elsewhere).
- `rustfmt --edition 2024 --check` on the three touched files: exit 0.
