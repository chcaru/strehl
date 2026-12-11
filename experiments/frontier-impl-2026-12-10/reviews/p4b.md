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
