# Lane p4b: P4 steps 3 to 5, the exact assembly of a four-shot group (record)

Branch `impl/p4b`, base 5dc59a375 (head of `impl/p4a` with `impl/p4-proto` merged). Specification:
`docs/proposals/2026-12-image-quality-frontier/before-the-fold.md`, P4 steps 3 to 5. Brief: `briefs/p4b.md` (main
checkout). Scratch was `C:\strehl-scratch\impl\p4b\` (deleted at the end); what this record cites is in `p4b/`.

## What was built

| Piece | Files | Switch, default |
| --- | --- | --- |
| The kernel: design, application, guard | `crates/strehl-core/src/exact-assembly.rs`, `-tests.rs` | none (a library) |
| The value `exact` | `crates/strehl-cli/src/measured-assembly.rs` (`Mode::Exact`, `Mode::exact`) | `STREHL_PIXEL_SHIFT_ASSEMBLY = exact`; default stays `refused` |
| The exact assembly in the stack | `crates/strehl-cli/src/pixel-shift-exact.rs` (child of `pixel-shift-cmd.rs`) | the same switch |
| N11's fields with the tiles' scatter | `measured-assembly.rs` (`field_fits`, `FieldFit`; `measure_fields` now maps it, same fields) | none |
| The four-shot line and record | `pixel-shift-report.rs` (`GroupRecord::exact`, the line's counts) | none (fields added) |
| Probe and evidence scripts | `p4b/exact-probe.rs` (example `p4b-exact-probe`), `p4b/bars.py`, `p4b/render.py`, `p4b/masters.py` | none |

### The kernel (`strehl_core::exact_assembly`)

- `w = inv(C + s2 I) c` with `sum(w) = 1` (ordinary kriging, a bordered solve), `C[i, j] = k(p_i - p_j)`, `c[i] = k(p_i - q)`,
  over every sample of the colour within a radius of the output site, all four members. `k` is the Hankel transform of
  the prototype's prior (`PRIOR_F`, `PRIOR_S`, nothing above `FCUT = 0.47`), tabulated once a process on the prototype's
  own grids (4001 frequencies, 6401 distances to 16 photosites, trapezoid, linear interpolation), with a Bessel `J0` of
  this file (series below 16, asymptotic above; within 2e-10 of scipy at the tested points). The table is built on
  plain scoped threads, not the rayon pool: built inside a `OnceLock` that rayon tasks also read, a pool worker waiting
  on its own loop could steal such a task and wait on the lock it holds. This lane's first CLI test hung exactly so.
- `SETTINGS`: `s2 = 0.03` (the review's rule: the largest `s2` with transfer at least 0.99 to 0.35 cycles a photosite at
  the nominal places), radius red 2.5, green 3.5, blue 2.5 (the review: green at 2.5 is up to 40 % over the bound; red
  is noisier at 3.5), prior `Scene`.
- Per group, colour and output parity one design (`design_group`), 12 a group; with gains folded into the weights
  (`Applied`). Where a member's position varies across the frame, one set a 512-photosite block (`KernelGrid::by_blocks`,
  positions at the block centre quantised to 1/1024 photosite, blocks with equal positions share a design).
- Noise: `sum w^2` per parity; `noise_factor(c)` = the mean over parities over the same design's at the nominal places
  (1.00 for a perfect group, by construction).
- Near a lost parity (step 5): `s2` raised along `[0.1, 0.3, 1.0]` until every parity's gain is at most 4 times the
  nominal mean (the specification's 4); `singular` when no step gets there. Design choice: a limit of 2 (the prototype
  record's) raised `s2` for g29, the worst real group of `stillD`, and its red error at 0.30-0.35 cycles from 7e-4 to
  1.3e-2 on an even ring of sinusoids; 4 does not.
- Clipped samples: a site-colour whose support reads a sample at or over the clip level takes its nearest samples (one
  red or blue, the mean of two greens: the nominal assembly) and is written pinned when one of those is clipped. The
  clip level is N11's (container maximum less 2, black subtracted).
- The guard: each member's greens predicted from the other three members' greens by the same design (leave one member
  out, 8 designs a group), `e^2` over the injected model's variance of the difference, every 16th row pair, per tile of
  128 photosites. A tile disagrees when a member reads over `GUARD_CHI = 3`. Design choice: an absolute level, not a
  ratio to the tile's median member: with one member moved, its siblings' predictions read it too and the median rises
  with it (the planted test: moved member 9.2, siblings 4.3 and 5.0, member 1 1.9).

### In the stack (`pixel_shift_cmd`'s `exact` module)

Every four-shot group whose members the measurement placed goes to the exact assembly, whatever the gate said of a slip,
a misregistration or photosites leaving the buffer (the kernel reflects at the frame's edges and needs no margin beyond
the virtual group's one photosite). The gate's refusal and the first-order correction are not used. Each fallback goes
to what `refused` does with the group (a passing one assembled at its offsets with residuals compensated, a refused one
rebuilt by N11 and listed as demoted), and the record says which and why:

| Fallback | Test |
| --- | --- |
| At its places: every member within 0.01 photosite of whole and the gate passed it | `groups_it_does_not_take_go_as_refused_sends_them` |
| A member not placed (structure, non-finite, over `MAX_SHIFT`) | same |
| A gate reason positions do not answer (the witness's local test, levels that disagree, unmeasurable, other) | same |
| A position error over `POSITION_ERROR = 0.05` photosite, or none measurable | `a_position_not_known_well_enough_falls_back` |
| Members nearly coincident (`singular`) | core `near_coincident_members_raise_the_regulariser_and_say_so` |
| Members disagree after assembly in over `GUARD_SHARE = 2 %` of judged tiles | `motion_in_part_of_a_group_falls_back_to_todays_path`; core guard test |
| Clipped samples (per site, not per group) | core `a_clipped_sample_is_not_spread_into_its_neighbours` |
| A member more than half a photosite off: not a fallback, its own lattice | `a_slipped_member_is_assembled_on_its_own_lattice`, core `a_member_a_whole_photosite_off_...` |

The position error, derived from the measurement's own error as the brief asks: from the windows (when they placed the
group) 1.2533 times the larger spread over the root of the windows' count (the standard error of a median); otherwise
from N11's twelve tile fits, their rms about the placement used over the root of their count, at least 3 tiles. On
`stillD` it reads 0.017 photosite at the median, 0.045 at the largest (below). The root's note of the review of
`impl/p4a`: the windows' spread is not yet an honest error and its scale will change; the gate is written against the
stated error as a quantity, and when the reworked measurement adds an uncertainty field the windows branch should read
it in place of `1.2533 * spread / sqrt(n)` (one line, `Plan::build`).

Where it runs (rule 51): the decision and the designs once a process per group (`plans()`, by the group's files), on
the decoder thread that decoded it; the guard and the assembly on the shared pool from that thread, as N11's rebuild
runs; nothing per site listed or sorted; nothing on the fold's critical path beyond what N11 already puts there. The
result is the virtual group N11 parks (`OUTPUT_OFFSETS`, gains 1, no residual), so the GPU fold and the CPU fold read
the same samples and the device does its per-pixel gather as for any group. **Not on the device:** the per-pixel
kernel itself runs on the CPU decoder threads (two groups at a time, each holding four output buffers). The brief asks
for the per-pixel work on the device where the fold runs there. That is a decision for the root (below). Off, nothing
of this runs: `exact_members` stays empty and no plan is made.

The plane's noise (step 4): `measured_assembly::record_scale(index, noise_factor[green])`, which the fold already reads
for N11's rebuilt planes (`demoted_noise::frame_model`): one injected model, scaled per frame.

Under `exact` every four-shot group is decoded whole (`assembles_measured`), never assembled over rows
(`assemble_measured_rows` returns `None`): the restoration's partial decodes then decode whole.

P6's `assemble` value of `STREHL_FILLED_SITES` (not built): its place is `Plan::build` / `exact_assembly::design_at`,
whose member filter extends to a site filter: a site the map marks as filled is left out of the designs that would read
it, as a clipped sample is left out per site in `assemble_band`.

### New public items and fields

- `strehl_core::exact_assembly::{FCUT, PRIOR_F, PRIOR_S, Prior, Settings, SETTINGS, NOMINAL_TOLERANCE, NOMINAL,
  bessel_j0, autocorrelation, Tap, Design, design_at, design, Applied, ColourKernels, GroupKernels, nominal_gains,
  design_group, BLOCK, KernelGrid, Members, BandStats, assemble_band, Guard, GuardSummary, GUARD_CHI,
  GUARD_MIN_SAMPLES, GUARD_EVERY, guard}`.
- `strehl_cli::measured_assembly::{Mode::Exact, Mode::exact, FieldFit, field_fits}`.
- `strehl_cli::pixel_shift_cmd::{ExactRecord, decide_exact, POSITION_ERROR, GUARD_SHARE}`.
- Record (`*.four-shot-groups.json`, schema version unchanged, a field added): `groups[].exact`, null unless `exact`:
  `used`, `fallback`, `positions` (members 1-4, `[x, y]`), `gains`, `position_error` (members 2-4), `error_from`
  (`windows` | `tiles`), `field_px` (members 2-4), `designs`, `s2` `[r, g, b]`, `noise_factor` `[r, g, b]`,
  `worst_gain` `[r, g, b]` (worst parity over the nominal mean), `taps` `[r, g, b]`, `filled`, `guard` (`tiles`,
  `disagree`, `culprit` per member), `nearest_sites`, `pinned_sites`. An exactly assembled group has `verdict`
  `assembled`, `members_used` 4, `compensated` false, `variance_scale` its green noise factor.
- The four-shot line: "A assembled from four shots (E exactly from where the shots landed, ...)" and "; not assembled
  exactly (STREHL_PIXEL_SHIFT_ASSEMBLY=exact): n <kind>, ...". A group assembled exactly prints "pixel shift     : frame
  N assembled EXACTLY from where its shots landed (...)" once a process; a fallback "... NOT assembled exactly (...)".

## Commands and results

Builds: `cargo build --locked --release -p strehl-cli --bin strehl --example p4b-exact-probe` (NASM from
`%LOCALAPPDATA%\bin\NASM`, `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`), "Compiling strehl-core / strehl-cli" seen, exit
0. Binaries copied to scratch: `strehl` SHA-256 `5a47d941...`, probe `36b9f2a5...`, built from the tree of commit
5de61e906 less two edits made after the build: clippy's loop rewrites in `pixel-shift-exact.rs` and a removed debug
print (no change to what runs: ARGUED). Scratch: `C:\strehl-scratch\impl\p4b\`; kept results in `p4b/results/`.

### Bar 1: the plant (MEASURED, `bars.py plant`, `results/bar1.txt`, `bar1.json`)

The prototype's planted control (`kernel.py cmd_plant`) with the engine's weights: truths from `stillD` group 1's
tiles (6 textured, 12 flat; the Rust probe's crops), the prototype's ten groups (0, 2, 5, 10, 12, 16, 21, 25, 27, 29) at
`memberstack.py`'s positions (independent of lane p4a's estimator), model noise, the prototype's score
(`ea.score_arm`). The engine's weights are exported by `p4b-exact-probe design` (production settings: s2 0.03, R 2.5 /
3.5 / 2.5) and applied in Python. Exit 0.

| Arm | Registered, green | Registered, red | Flat noise over nominal, green / red | Noise-free error / signal, largest, 0.30-0.35, green / red |
| --- | --- | --- | --- | --- |
| nominal assembly (control) | 1.40 / 3.03 / 3.37 / 2.72 / 1.93 | 0.99 / 1.11 / 1.22 / 1.42 / 1.76 | 1 / 1 | 0.62 / 1.3 |
| Fourier prototype | 0.91 / 0.92 / 0.91 / 0.92 / 0.93 | 0.91 / 0.91 / 0.91 / 0.91 / 0.92 | 1.00-1.02 / 1.07-1.11 | 2.1e-4 / 4.0e-3 |
| **engine kernel** | **0.92 / 0.92 / 0.91 / 0.92 / 0.93** | **0.91 / 0.91 / 0.91 / 0.91 / 0.92** | 1.02-1.11 / 1.09-1.26 | **2.5e-5 / 1.3e-3** |
| members 2 and 3 swapped in g29 (must fail) | 5.35 / 8.70 / 12.7 / 9.48 / 5.65 | 1.16 / 1.41 / 1.55 / 1.59 / 1.89 | | 0.48 / 2.3 |
| flat prior, s2 1e-4 (must fail) | 0.93 / 0.93 / 0.91 / 0.92 / 0.92 | 1.02 / 0.97 / 1.02 / 0.98 / 0.95 | 1.10-1.24 / 1.11-1.42 | 1.7e-5 / 1.0e-2 |

Against the plant's floor of 0.92 (the prototype reads 0.91-0.93): the engine's kernel reads 0.91-0.93 in every ring
and both colours. **PASS.** Controls: swapped members fail grossly; the flat prior fails red's floor by 0.03 to 0.11
and is noisier in both colours (it is not the score, it is the design). One member's position told 0.1 photosite wrong
(g29, member 3, its samples where they are) is invisible to the pair score, as the review found, so it is judged on the
noise-free error against the truth: green 1.9e-4 / 1.1e-3 / 1.6e-3 / 2.7e-3 / 5.8e-3 against 3.8e-7 / 5.7e-7 / 1.5e-6
/ 2.7e-6 / 2.5e-5 told right (230 to 2000 times), red 3.4e-5 to 2.3e-2 against 8.8e-6 to 9.3e-4 (4 to 30 times):
fails, as it must. The kernel is noisier than the Fourier prototype (finite support), as the review measured for its
Python form; bar 3 says the noise is the design's own.

Exact ring plants in Rust (core tests, `a_planted_scene_at_real_positions_is_recovered_and_the_controls_fail`, exit 0):
an even ring of sinusoids at g00, g10, g18, g26, g29's positions reads at most 7.3e-4 (red, g29) and 3.5e-5 (green,
g29) at 0.30-0.35; 0.1 photosite wrong raises it more than ten times; swapped members over 1e-2; the flat prior's green
worst-parity gain over 1.3 times nominal where the scene prior's is lower.

### Bar 2: agreement with the prototype (MEASURED, `bars.py weights`, `bars.py planes`)

- **Weights**: the Rust design against `kernel.design` for the 30 `stillD` groups, the nominal places, a member 0.1
  from another's parity, and g29 with a member told 0.1 off or two swapped; every colour and parity. Production
  settings: 15,982 taps, largest difference 2.3e-10 (weights and gains), no tap in one design only. The prototype's
  settings (s2 0.01, R 2.5): 11,192 taps, 1.3e-9. The flat prior: 1.3e-10. Tolerance stated: 1e-6. **PASS.**
- **Planes**: the probe cut the members of every `stillD` group at 8 textured and 12 flat tiles of 480 photosites and
  assembled them with `exact_assembly::assemble_band` (the render's application, clipping off); `kernel.apply` on the
  same crops at the same positions: largest difference 5.3e-3 DN, 5.8e-6 of the mean signal, over 30 groups, 20
  tiles, 3 colours, the central 384 photosites. Tolerance stated: 1e-4 of the signal. **PASS.**
- Pair readings: not repeated (the review: the pair score is blind to noise and to a common softening; the two lines
  above are the stronger form the review proposed).

### Bar 3: noise (MEASURED, `bars.py noise`, `results/bar3*.json`)

`stillD`'s 12 flat tiles, every pair of the 30 groups (435): the variance of the difference of the two exactly
assembled planes over that of the two nominal assemblies of the same crops, over the ratio the designs predict (sum w^2
averaged over parities, against 1 for red and blue and 1/2 for green). Fixed pattern and scene cancel in each
difference; the model's level cancels in the ratio.

| Colour | Median | 5th-95th percentile over pair-tiles | Per tile, median over pairs | Worst pair, pooled over tiles |
| --- | --- | --- | --- | --- |
| red | 1.0004 | 0.986-1.019 | 0.999-1.001 | 0.974 / 1.042 |
| green | 1.0067 | 0.955-1.113 | 1.004-1.013, and 1.031 on one tile | 0.921 / 1.274 |
| blue | 0.9944 | 0.983-1.008 | 0.992-0.997 | 0.974 / 1.032 |

Within 1 % at the median in every colour: **PASS.** The worst case over the series: green, one "flat" tile (centre
4992, 7296, at 1117 DN) carries structure and reads 1.03 at its median and up to 2.4 on single pairs; the worst pooled
pair is (g02, g10) at 1.27. The Rust flat-field test (`flat_tile_noise_is_the_designs_prediction`, 800 x 800, g29 and
g18 positions) holds within 1 % for every colour (exit 0).

### Bar 4: continuity at 0.01 photosite (MEASURED, core test, exit 0)

`kernel_and_nominal_assembly_agree_at_the_nominal_tolerance`: members moved 0.01 photosite in random directions from
their places, a plant at the prior's signal-to-noise (the series' level), the same noise in both arms, the kernel less
the nominal assembly of the same samples, difference power over one nominal plane's noise power in each ring to 0.35
cycles (direct DFT of the central 64 x 64): largest over rings, colours and two seeds **0.027** (bar: under 0.1,
**PASS**). The failing input: at 0.03 photosite green reads 0.20 / 0.18 / 0.23 / 0.12 / 0.06. The engine assembles a
group within 0.01 at its places as today, with its residuals compensated, which agrees with the kernel better than the
uncompensated nominal assembly measured here (ARGUED).

### Bar 5: GPU fold and CPU fold (MEASURED, `render.py`, `results/shas.txt`)

The 2 s product stack (`stack-1796903300319-8919`, 52 groups), lane p4a's desktop settings:

| Arm | GPU fold | CPU fold (`STREHL_GPU_FOLD=off`) |
| --- | --- | --- |
| switches at their defaults | `8a3fde3a...` | `8a3fde3a...` |
| `STREHL_PIXEL_SHIFT_ASSEMBLY=exact` | `09c60107...` | `09c60107...` |

The folds agree today to the byte, and with the switch on they agree to the byte as well: **PASS**. Off is
byte-identical to the start of this lane and to lane p4a's base build (`8a3fde3a...`, p4a's record), GPU fold and CPU
fold: **off is identical, PASS**. The two exact renders also wrote identical per-group records (the same render twice,
assembled the same).

### Bar 6: P4's acceptance lines on the kept stacks (partly run; held by the root)

The root asked for bar 6 after the reworked `impl/p4a` is merged. What was run before that, on the witness
measurement alone (independent of the rework):

- `stillD` (`p4b-exact-probe groups`, `results/groups-stillD.txt`): **29 of 30 groups assembled exactly** (the line: at
  least 28). Six of them the gate refuses today (groups 2, 7 and 13
  misregistered; 4, 5 and 21 slips). The one not taken, g29, the witness's local test refuses (0.89 px at p99). Position
  error from the tiles 0.017 photosite at the median, 0.045 at the largest; noise factor over the nominal places
  1.04 / 1.05 / 1.04 (red / green / blue) at the median, 1.17 / 1.19 / 1.17 at the largest; no field kept, no parity
  filled; the guard at most 4 of 3,750 tiles (g12, the blurred member; 0.1 %).
- The 2 s product stack, rendered (`results/product-exact-lines.txt`): **43 of 52 assembled exactly**, 9 rebuilt by N11
  (today: 30 assembled, 22 rebuilt). Not taken: 4 a member not placed, 4 a position error over 0.05 (0.052 to 0.070
  from the tiles), 1 refused for other than positions. Masters, exact against default, both GPU fold
  (`masters.py`; controls: the master against itself reads 1.000, against a [1 2 1] blur of itself 0.81 / 0.45 / 0.14
  / 0.01 on flat tiles and 0.83 / 0.44 / 0.17 / 0.03 on textured): **flat tiles first**, R 1.10 / 1.09 / 1.05 / 1.02,
  G 1.02 / 1.02 / 1.03 / 1.02, B 1.10 / 1.08 / 1.03 / 1.01 in 0.05-0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.50 cycles/px;
  textured tiles R 1.01 / 1.02 / 1.08 / 1.19, G 1.02 / 1.05 / 1.10 / 1.20, B 1.04 / 1.04 / 1.09 / 1.19. Red and blue
  signal in 0.15-0.50 not lower: holds on the textured tiles; in 0.15-0.25 the rise is under the flat tiles' noise rise,
  so there it is not shown to be signal. Native crops of the formerly rebuilt groups: not inspected.
- Not run: the 1 s dense stack (its groups need the windows measurement), the equal-time pair, today's product stack
  (`D-product`), `stillD`'s plane-pair and red-shift lines (they need one-group renders), rule 51 timings (the
  `accept` lane's).

## Tests, lint, format

- `cargo test --locked -p strehl-core`: 882 passed, 6 ignored (lib) and every other target, exit 0; among them the 12
  `exact_assembly` tests.
- `cargo test --locked -p strehl-cli --lib pixel_shift_cmd::exact`: 6 passed; `-- measured_assembly pixel_shift`: 56
  passed, 3 ignored, exit 0. The whole `--lib`: 516 passed, 20 failed, 26 ignored (exit 101): 18 are research tests of
  `experiments/` (m194*, native-green-probe, native-parallel-writeback) that need inputs a root provides ("root
  provides a fresh output directory"); the other two (`placement_check_through_the_render`,
  `lookahead_preparation_folds_bit_identically_to_the_serial_fold`) pass when run alone (`--test-threads 1`, exit 0
  for those two), so they meet another test's state when run side by side. Not checked at the base (ARGUED
  pre-existing: none touches pixel shift).
- `cargo clippy --locked -p strehl-core --all-targets --no-deps -- -D warnings` and `-p strehl-cli --lib --tests
  --example p4b-exact-probe`: exit 101 on lints in files this lane did not touch (as p4a recorded); none in this lane's
  files after its fixes.
- `rustfmt --edition 2024 --check` on this lane's files and on `pixel-shift-cmd.rs`, `pixel-shift-report.rs`,
  `measured-assembly.rs`: exit 0. `cargo fmt --check` fails at the base in other files.

## Acceptance lines

| Bar or line | Result |
| --- | --- |
| 1. Plant against the floor 0.92, three controls fail | PASS: 0.91-0.93 both colours; swap, flat prior and 0.1 photosite (noise-free error) fail |
| 2. Weights and planes agree with the prototype | PASS: weights 2.3e-10 (bar 1e-6), planes 5.8e-6 of the signal (bar 1e-4) |
| 3. Flat-tile noise within 1 % of the kernel's prediction | PASS at the median (1.000 / 1.007 / 0.994); worst one tile 1.031, worst pair 1.27 (green, a tile with structure) |
| 4. Continuity at 0.01: under a tenth of the sensor noise | PASS: 0.027 (0.23 at 0.03) |
| 5. GPU fold = CPU fold with the switch on | PASS: byte-identical (`09c60107...`) |
| Off identical, GPU and CPU fold | PASS: `8a3fde3a...` both |
| 6. `stillD` at least 28 of 30 from four shots | 29 of 30 (probe, witness positions) |
| 6. `stillD` noise within 1.1 of design; pair differences; red shift | noise: bar 3; the rest not run (held) |
| 6. 1 s dense stack at least 115 of 121; render no worse than first shots | not run (held for the reworked windows) |
| 6. Equal-time pair | not run (held) |
| 6. 2 s product stack: red and blue not lower, the line before and after, no fringe | line 30 -> 43 assembled; red/blue higher on textured tiles, not separated from noise at 0.15-0.25; crops not inspected |
| Rule 51 timings | not run (the `accept` lane's) |

## Not done, and why

- Bar 6 on the dense stack, the equal-time pair, today's product stack and the one-group renders of `stillD`: held by
  the root until the reworked `impl/p4a` is merged and reviewed.
- The per-pixel kernel on the device (see the decision below).
- The windows' branch of the position error reads the present spread; when the reworked measurement adds an
  uncertainty it should read that (`Plan::build`).
- Fields: the stack uses N11's twelve-tile affine fields; none was kept on `stillD`. A field over windows spread across
  the frame (the review's question 5) is not built.
- No desktop work: the desktop's switch list (`strehl-ui` `jobs.rs`) was not given `exact`.

## Risks

- The tile-scatter position error is a weak, conservative estimator; it refused 4 of 52 product groups at 0.052 to
  0.070 and reads up to 0.045 on `stillD`, close to its limit.
- The guard's level (3 times the predicted noise, 2 % of tiles) is set on `stillD` (largest 0.1 %) and one plant; a
  bright, very textured subject with model error could trip it (it falls back, it does not damage).
- Exact mode raises flat-tile noise in the master by 2 to 10 % on the product stack (more groups of four shots, each
  at its kernel's noise; step 4 tells the fold).
- Decoding every four-shot group whole under `exact` costs the restoration's partial decodes.

## Decisions for the root

1. **Rule 51, the device.** The kernel runs on the CPU decoder threads and writes N11's virtual group, which both folds
   gather on their own device or CPU; the brief asks for the per-pixel work on the device where the fold runs there.
   Port the kernel to the GPU fold before `exact` can ship, or accept the N11-like CPU stage after the `accept` lane's
   timings.
2. **The gain limit for a lost parity**: 4 (the specification's) rather than the prototype record's 2, which traded
   g29's red error (7e-4 to 1.3e-2) for noise.
3. **The fallback for refused groups** is today's `refused` path; a second value (fallback to `measured`) was not made.

## After the offsets rework

The root resumed the lane after the independent review of bars 1 to 5 (`reviews/p4b.md`, accept with fixes) and the
rework of lane p4a. Where this section and the sections above differ, this one holds. Commits: merges 31edb259d
(`impl/p4a` 94bdcf456) and 6bb6bb58f (396df021d); 207959fb4 (positions from the windows, the per-place gate, noise per
colour); 310017849 (`exact-unscaled`, scripts); 74fc43fb5 (few windows); 606d35fac (lints). Final build `strehl.exe`
SHA-256 `f9acf690...` from 74fc43fb5 (606d35fac changes a test loop, a `contains` and a script only).

### What changed

- **Positions from the windows, never the witness** (the root's ruling). Under `exact` every four-shot group is
  measured by `pixel_shift_windows::measure` with the plan's settings (reused where `STREHL_PIXEL_SHIFT_OFFSETS=windows`
  already measured it), on the decoder thread, once a process; its members' positions and gains come from there. A
  member the windows do not accept sends the group to today's path with the windows' reason. **Cost, counted in groups
  measured:** every four-shot group of every stack below (52 + 52 + 121 + 32 + 32 + 15), recorded per group
  (`exact.windows_measured`) and on the four-shot line ("N groups measured from their windows for the exact
  assembly"). The default path and its gate are unchanged.
- **Gate reasons.** Before measuring, only reasons that positions do not answer send a group back: levels that
  disagree, a comparison arm, another. Slips, misregistration, unmeasurable fits, the buffer's edge and **the
  witness's local test** are now taken: the local test reads at the witness's inflated scale (2 pi f / sin 2 pi f), and
  the guard measures the same motion from honest positions. A design choice for the root to see.
- **The position gate reads the error at a place** (review finding 1). `PlaceFit` per member: the used windows' fits
  across the field; their rms scatter about the placement used, less the mean of their own squared standard errors,
  combined with the measurement's `sigma`. Where an affine field across the windows lowers that excess by 0.01
  photosite or more (at least six windows) it is kept, drives the per-block designs and is held constant past the
  windows' box. Gate: `POSITION_ERROR` 0.05 at a place. Record: `position_error`, `position_sigma`,
  `position_scatter`, `field_px`, `error_from` = `windows`. Test `the_position_gate_reads_the_error_at_each_place`:
  0.042 photosite of scatter over ten windows is 0.042 at a place (the mean's error would be 0.013); 0.057 is refused;
  a gradient of 0.1 photosite across the windows is a field, not an error.
- **Noise per colour** (finding 3). `NoiseModel::with_plane_variance_scales` (core, additive); the exact assembly
  records `[r, g, b]` noise factors (`measured_assembly::record_colour_scales`); `demoted_noise::frame_model` builds
  the frame's model plane by plane from them, before N11's single scale. With no colour scale recorded nothing changes
  (an atomic flag, no lock). A diagnostic value `STREHL_PIXEL_SHIFT_ASSEMBLY=exact-unscaled` assembles as `exact` but
  gates every plane at the stack's model.
- **Nearly coincident members through the stack** (finding 5). `nearly_coincident_members_through_the_stack`: member 2
  0.02 photosite from member 1's parity, measured from its windows and assembled through `assemble_measured`: red's
  `s2` raised (`filled`), the group assembled, and the frame model the fold reads carries each colour's factor (red,
  green, blue checked against the recorded scales); with a ladder that cannot reach the limit
  (`Plan::build_with`) the same group falls back as "members nearly coincident".
- **Few windows** (the root's second item; `impl/p4a` finished, so the change is this lane's). Iterated positions are
  accepted from `MIN_FEW_WINDOWS` = 2 windows when, on each axis, the squared deviations of the used windows from the
  combined position in units of their own errors sum to no more than the chi-squared 95th percentile with n - 1
  degrees (`AGREE_CHI2`); the sigma is then widened by `sqrt(5 / n)`. Windows that disagree are refused ("fewer than
  five windows registered, and they disagree"). The test `a_dark_subject_with_few_windows_is_placed_when_they_agree`
  failed first (the review's dark-subject plant at 160 DN: 4 windows, every member refused) and passes now; its
  control, one half of member 3 moved 0.3 photosite, is refused; the dark-ground control still refuses. The review's
  sweep (`review2_controls`, release, `results2/review2-sweep-few-windows.txt`): dark-80 and dark-160 **34 of 36 values
  accepted each** (0 before), worst error 0.0057 and 0.0033, **all within two sigmas**; dark-40 still refused by level;
  blurred step edges still all refused; the other contents as the review found them (226 of 360 accepted, 222 within
  two sigmas, worst 0.016).
- **The two slots** (finding 2). The exact assembly takes one of two process-wide slots (`Slot`, a mutex and a
  condition variable) to bound memory: each group holds four output buffers (four copies of 122 MB) beside its four
  decoded members. N11 has the same kind of limit (`ASSEMBLY_SLOTS`, two). With more decoder threads than slots, a
  third decoder thread that reaches its assembly blocks until a slot frees; under decode-ahead the fold can wait behind
  it. Removing the stall cheaply is not possible here: dropping the limit trades it for memory (sixteen decoders
  would hold about 16 GB), and writing the virtual group in place needs N11's delayed band write-back. Left for the
  timing lane: measure whether the fold waits on it (`STREHL_FOLD_TRACE`), and if so either raise the limit with the
  machine's memory or write in place.

### Bar 6

Every render: lane p4a's desktop settings (`render.py`), its own fresh cache, GPU fold, through the GPU queue, exit
0; masters kept only for the analysis. Measures (`masters2.py`): noise first, the flat tiles' ring power, exact over
default; then detail, each textured tile's ring power **less the noise fitted on the flat tiles at its level**, exact
over default. Controls (on the product master): the master against itself 1.000 everywhere; against itself plus
noise hundreds of times its own, detail 0.996 to 1.006 (noise does not inflate it); against a [1 2 1] blur of
itself, detail 0.84 / 0.43 / 0.17 / 0.03. Tiles ranked on both masters (a ranking on one arm favours that arm's
noise). Rings 0.05-0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.50 cycles/px.

**What happened to every group** (`groups.py`; records in `results2/`):

| Stack | Groups | Today: assembled / rebuilt / one shot | Exact | Fell back | Error at a place, median / largest | Noise factor r / g / b, median (largest) |
| --- | --- | --- | --- | --- | --- | --- |
| 2 s product (frontier) | 52 | 30 / 22 / 0 | 52 | 0 | 0.0060 / 0.0140 | 1.03 / 1.05 / 1.03 (1.80 / 1.34 / 1.80) |
| D, today's product | 52 | 26 / 23 / 3 | 52 | 0 | 0.0056 / 0.0143 | 1.07 / 1.05 / 1.07 (1.98 / 1.58 / 1.98) |
| 1 s dense, four chunks | 121 | 14 / 51 / 56 | **121** | 0 | 0.0065-0.0075 / 0.0176 | 1.02 / 1.05 / 1.02 (1.66 / 1.29 / 1.66) |
| B5, 1 s | 32 | 4 / 18 / 10 | 31 | 1 (member 4's windows: uncertainty over the limit) | 0.0076 / 0.0205 | 1.03 / 1.06 / 1.03 |
| B6, 1 s | 32 | 5 / 20 / 7 | 32 | 0 | 0.0079 / 0.0214 | 1.03 / 1.05 / 1.03 |
| B7, 3.2 s | 15 | 10 / 5 / 0 | 15 | 0 | 0.0055 / 0.0120 | 1.04 / 1.06 / 1.04 |

The dense stack's line (at least 115 of 121 from four shots; today 14): **121**. The guard refused none.

**Masters, exact over default** (median over tiles):

| Stack | Flat-tile noise R / G / B (rings) | Detail, restored masters | Detail, `STREHL_OPTICAL_RESTORE=off` |
| --- | --- | --- | --- |
| 2 s product | R 1.07 / 1.09 / 1.05 / 0.99; G 0.98 / 0.99 / 1.01 / 0.99; B 1.08 / 1.06 / 0.98 / 0.97 | R 1.01-1.45, G 1.07-1.46, B 1.05-1.44 | R 0.99 / 0.95 / 1.04 / 1.02; G 1.02 / 1.05 / 1.10 / 1.04; B 0.97 / 0.96 / 1.03 / 1.02 |
| D | R 0.85 / 0.73 / 0.63 / 0.80; G 0.64 / 0.58 / 0.67 / 0.83; B 0.86 / 0.68 / 0.60 / 0.80 | **R 0.86 / 0.72 / 0.71 / 0.70; G 0.96 / 0.93 / 0.85 / 0.71; B 0.88-0.71** | R 0.97 / 0.87 / 0.96 / 0.93; G 1.02 / 1.07 / 1.14 / 1.02; B 0.96 / 0.96 / 1.05 / 0.98 |
| 1 s dense, chunk 1 (chunks 2-4 alike) | R 0.46 / 0.46 / 0.41 / 0.66; G 0.47 / 0.52 / 0.57 / 0.73; B 0.50 / 0.44 / 0.39 / 0.65 | R 1.02 / 0.67 / 0.92 / 0.56; G 1.07 / 1.33 / 1.66 / 0.69; B 0.93 / 0.98 / 1.29 / 0.61 | the same within 0.01 |

Reading:
- **Noise.** The dense stack's master carries about half the default's flat-tile noise power in every band (the
  default folds 56 of 121 groups as one shot); D 0.58 to 0.86; the 2 s product stack about level in green, 5 to 9 %
  more in red and blue (52 groups at their kernels' noise where the default had 22 rebuilt).
- **Detail without the restoration**, the assembly's own: green 1.02 to 1.14 on every stack; red and blue within 5 %
  but in 0.15-0.25 cycles/px, where they read 0.87 to 0.96 on the product stacks and 0.67 to 0.87 on the dense stack.
  ARGUED, not shown: a plane rebuilt by N11 or folded as one shot fills red and blue from green (colour differences,
  demosaic), so its "red detail" at those frequencies is partly green's; the exact assembly's red is red's own
  samples. One-group renders below agree (formerly rebuilt planes lose red at 0.15-0.25, formerly assembled ones do
  not). Above 0.35 the dense stack's default reads more: one-shot planes' aliasing (ARGUED).
- **The restoration changes the picture on D.** Restored, D's exact master reads 0.70 to 0.96 of the default's detail
  (visible in native crops, `D-master-*`: softer grain). Without the restoration it reads 0.87 to 1.14. The
  restoration measures the stack's own MTF and restores to a fixed target: on D's exact planes it measured the system
  higher (red cutoff 0.414 against 0.392, MTF at 0.2 0.44 against 0.39) and applied less gain. Diagnostics that ruled
  other causes out: `exact-unscaled` (no colour scales) gives the same (0.86-0.97 / 0.72-0.94); the default's cache
  (its warp map and journal) gives the same master bytes as a fresh one (`5e850f36...` both); one-group renders of D
  at native size are level (frame 11, formerly assembled: noise 0.95-1.01, detail 0.96-1.01) or noisier in red and
  blue as their design says and no softer (frame 0, formerly a rebuilt slip: noise 1.08-1.64 against design factors
  1.70 / 1.16 / 1.70, detail 0.93-1.29).
  On the product stack the restoration moves the other way (exact 1.01-1.46 restored, 0.95-1.10 not). So what a
  restored master shows depends on the restoration's measurement on each arm. A decision for the root (below).
- **One-group renders** (`STREHL_FRAME_PARITY=k-k`, `STREHL_REFINE_CA=off`, product stack): frame 3 (assembled today):
  noise R / B +4 to +14 %, G level; detail +0 to +4 %. Frame 24 (rebuilt from two shots today): noise 0.54 to 0.70;
  detail G +4 to +21 %, R and B 0.72 to 0.90 at 0.15-0.25. Frame 36 (a rebuilt slip): noise R +7 to +26 %, G -7 to +6 %;
  detail 0.89 to 1.07. Native crops of 384 px, no resampling, one transform (`crops.py`; origins in the crops' JSON):
  `results2/crops/`.

**The equal-time pair** (B7 at 3.2 s against B6 at 1 s; null B5 against B6, both 1 s). Flat tiles of the first
master, the same places in the second, relative noise power (ring power over level squared), second over first:

| Arm | B7 over B6 | Null: B6 over B5 |
| --- | --- | --- |
| default | R 0.42 / 0.36 / 0.31 / 0.44; G 0.40 / 0.36 / 0.39 / 0.47; B 0.43 / 0.36 / 0.32 / 0.44 | R 1.00 / 1.13 / 1.18 / 1.22; G 1.07 / 1.21 / 1.24 / 1.22; B 1.02-1.22 |
| exact | **R 0.79 / 0.74 / 0.72 / 0.72; G 0.78 / 0.72 / 0.72 / 0.72; B 0.76 / 0.74 / 0.71 / 0.70** | R 0.91 / 0.94 / 0.99 / 1.01; G 0.99 / 0.99 / 0.99 / 1.02; B 0.94-1.02 |

P4's line (within 15 % of the light's 0.68 in every band, 0.58 to 0.78; today 0.20 to 0.42): exact holds in every
band but red and green at 0.05-0.15 (0.786 and 0.784, just over 0.78). The null says how far to trust the default's
reading: two 1 s stacks of the same scene differ by up to 24 % under the default (a different mix of one-shot and
rebuilt groups), by at most 9 % under exact. The same pair without the restoration reads the same to three
figures (the restoration leaves these flat tiles alone).

### Off is identical

VERIFIED on the final build (`f9acf690...`, from 74fc43fb5): the 2 s product stack, every switch at its default,
each fold with its own fresh cache, through the GPU queue: master `8a3fde3a14b047e74e51125bc4e36cda9d4965636a3961db4250a59dfa6a2c78`
on the GPU fold and on the CPU fold (`STREHL_GPU_FOLD=off`), exit 0 both: the base's bytes.

### Tests, lint, format (after the rework)

- `cargo test --locked -p strehl-cli --lib -- pixel_shift measured_assembly demoted_noise exact` (debug): 81 passed, 5
  ignored, exit 0. `cargo test --locked -p strehl-core --lib -- exact_assembly noise pixel_shift`: 93 passed, 6
  ignored, exit 0. `cargo test --locked --release -p strehl-core --lib pixel_shift_windows`: 11 passed, 5 ignored, exit
  0, among them the new test. The review's sweep `review2_controls --ignored` (release): exit 0.
- Clippy `-D warnings`, `strehl-core --all-targets` and `strehl-cli --lib --tests --example p4b-exact-probe`: no lint
  in this lane's files after 606d35fac (the others' are the base's). `rustfmt --edition 2024 --check` on every file
  changed: exit 0 (`noise.rs` keeps base diffs outside this lane's hunk).

### Item 3 of the root's message

| Item | State |
| --- | --- |
| Position gate: the error at a place, with the measurement's sigma, reaching `Plan::build` | Done (`PlaceFit`) |
| Noise per colour into the injected model | Done (`with_plane_variance_scales`, `record_colour_scales`, `frame_model`) |
| Nearly coincident members through the fold path | Done (`nearly_coincident_members_through_the_stack`) |
| The two slots | Described; not removed (memory); for the timing lane |

### Decisions for the root (after the rework)

1. **The restoration and the exact assembly.** On D the restored master is softer under `exact` (0.70-0.96 of the
   default's detail) though the assembled planes are not; the restoration's MTF measurement sees the exact planes as
   sharper and restores them less. Whether the restoration should be told the planes' assembly (or measure on a fixed
   arm) is the restoration's lane's question; until then `exact` should not be a default.
2. **The witness's local test** is no longer a fallback under `exact`; the guard decides.
3. Rule 51 as before: the kernel and now the windows measurement of every group run on the decoder threads.

## The guard

The review of bar 6 (`reviews/p4b.md`, "Bar 6", finding B2) found the guard that replaced the witness's local test
diluted: it counted disagreeing tiles over all 3,750 tiles of the frame and fell back at 2 % (75 tiles), while a
focus plane's subject on a black ground covers a few per cent. The root asked for a count against the tiles that can
show a misplacement, clusters that fall a group back however small, and thresholds from evidence on both sides.

### What changed (`strehl_core::exact_assembly`)

- `Guard::detail` per tile: how much a member moved by `GUARD_DELTA` = 0.2 photosite would add to its chi there, from
  member 1's green gradient (the four diagonal greens around each checked green) over the model's variance.
- `GuardSummary` gains `measurable` (tiles with `detail` at least `GUARD_DETAIL` = 0.5), `disagree_measurable` (those
  where a member reads over `GUARD_CHI_DETAIL` = 2.5) and `largest_cluster` (disagreeing measurable tiles touching
  through eight neighbours). `disagree` and `tiles` keep their meaning (every judged tile, chi over 3).
- `GuardSummary::falls_back`: a cluster of at least `GUARD_CLUSTER` = 4 tiles, however small a share of the frame; or
  more than `GUARD_SHARE` = 10 % of the measurable tiles disagreeing, at least four of them. Single scattered tiles do
  not. The stack's `Plan::build` calls it; the record's `guard` object gains the three fields.
- Tests: `the_guard_catches_a_small_subject_that_moved_in_one_member` (written first; it failed on the old rule,
  which passed the plant: 12 disagreeing tiles of 768, under 2 %) and the ignored sweep `guard_sweep`.

### The thresholds, from evidence

**False alarms: real still groups.** `p4b-exact-probe groups` on D, the 2 s product stack, B6, B7 and dense chunk 1
(182 groups; `guardmaps.py`, `results3/guard-real-groups.txt`). Tiles with detail per group: median 38 (detail at
least 1), 43 to 82 with detail at least 0.5; their detail median 1.3 to 2.5, the groups' largest 3 to 16. Groups sent
back by trial thresholds: chi 3.0 or 2.5, any detail floor 0.25-1, any cluster 2-4: **one** (below); chi 2.0: two or
three; 1.8: three to six; 1.6: four to twelve. So chi 2.5 is the lowest level with the false-alarm side unchanged.

**Detection: planted groups** (`guard_sweep`, release, exit 0, `results3/guard-sweep.txt`). A 9504 x 6336 frame, black
ground (2 DN, a 1.5 DN fixed pattern, photon and read noise), one disk subject covering 1, 3 or 10 % of the frame at
about 300 DN, its in-focus core (40 % of its area) textured, the rim smooth; member 3's subject moved 0.1 to 0.5
photosite down, the ground not; three seeds; two texture strengths (the strong one's core detail 2.5 to 4, like the
real product stacks' subjects; the weak one half its amplitude, detail about 1, like the dim end of the dense stack).

| Texture | Subject | 0 (still) | 0.1 | 0.2 | 0.3 | 0.5 |
| --- | --- | --- | --- | --- | --- | --- |
| strong | 1 % | 0 of 3 back | 3 of 3 | 3 | 3 | 3 |
| strong | 3 % | 0 | 3 | 3 | 3 | 3 |
| strong | 10 % | 0 (one reads a cluster of 3) | 3 | 3 | 3 | 3 |
| weak | 1 % | 0 | 0 | 0 | 0 | 2 of 3 |
| weak | 3 % | 0 | 0 | 0 | 0 | 3 |
| weak | 10 % | 0 | 0 | 0 | 0 | 3 |
| old rule, any | 1 %, 3 % | 0 | 0 | 0 | 0 | 0 |
| old rule, strong | 10 % | 0 | 0 | 3 | 3 | 3 |

Counts are from the run at chi 2.5, detail 0.5, cluster 3 and the share rule at 2 %, re-read for cluster 4 and 10 %
from the printed clusters (`guard-sweep.txt`): the one still plant with a cluster of 3 passes at 4, and every moved
case caught at 3 is caught at 4 (the smallest cluster among them 5, or a share over 10 % with at least four tiles).

**The smallest movement caught** depends on the subject's detail, not its size: on a subject as detailed as the
product stacks' (core detail 2.5 to 4), **0.1 photosite** at 1, 3 and 10 % of the frame; on a subject with half that
contrast, **0.5**, not 0.3. **Just below** (weak texture, 3 %, 0.3 photosite, uncaught): the assembled plane's crop
over the subject's core (`results3/crops/plant-1e5-0.03-0.3.png` against the still plant `plant-1e5-0.03-0.png`, 384
px, no resampling, one transform; difference amplified eight times in `-minus-still.png`) shows no doubling or zipper
that the eye finds at native size; the difference is 9.2 DN rms against the texture's 78 DN rms (12 %), a faint
low-contrast echo of the texture. At 0.5 (caught) it is 15.2 DN.

### The one real group that falls back

B6 plane 7 (frame 6; the witness calls it "offsets unmeasurable", so today it is rebuilt from measured positions): 10 of
its 23 tiles with detail disagree (chi 3.1 to 5.3), in a run of tiles along the subject from (6016, 896) to (8448,
4224) photosites, members 2 and 4 in turn, the largest cluster 4. Its windows place the members with scatter 0.017 /
0.014 / 0.003 and sigma 0.005 / 0.004 / 0.002 photosite, and its neighbours (planes 6 and 8) read no disagreeing tile.
The excess there is what a misplacement of about 0.25-0.3 photosite at that detail would give. So the shots genuinely
differ there: not noise (a still group reads at most one tile over 3); whether the subject moved or a member is blurred
or lit differently there is not settled (ARGUED). Falling back is the conservative answer either way.

### The stacks again (the new guard, `strehl.exe` `279a6f5f...`, exact arm, fresh caches)

Every render exit 0, through the GPU queue (`newguard.py`, against the records before the new guard in
`results2/records`):

| Stack | Assembled exactly | Before the new guard | Newly falls back |
| --- | --- | --- | --- |
| 2 s product | 52 of 52 | 52 | none (master `1d26361e...`, the same bytes as before) |
| D | 52 of 52 | 52 | none (`5e850f36...`, the same) |
| 1 s dense, four chunks | 121 of 121 | 121 | none (the four masters the same bytes) |
| B5 | 31 of 32 | 31 | none (the one is member 4's windows, as before) |
| B6 | 31 of 32 | 32 | **plane 7**: a cluster of 4 of 23 tiles with detail (above): a real disagreement between shots |
| B7 | 15 of 15 | 15 | none |

302 of 304 groups. The render's fallback line still counted every tile ("10 of 3750 tiles"); its words now give the
tiles with detail and the cluster (after the render; text only).

### Off is identical (after the guard)

The 2 s product stack, every switch at its default, fresh caches, the build `279a6f5f...` (from 91ed92b28 less the
fallback line's words and the record's three added guard fields, which the default never writes): master
`8a3fde3a14b047e74e51125bc4e36cda9d4965636a3961db4250a59dfa6a2c78` on the GPU fold and on the CPU fold, exit 0: the
base's bytes.

### Tests (after the guard)

`cargo test --locked --release -p strehl-core --lib the_guard`: 5 passed, exit 0 (among them the new test);
`guard_sweep --ignored` exit 0; `cargo test --locked -p strehl-cli --lib -- pixel_shift_cmd::exact`: 7 passed, exit 0.
Clippy `-D warnings` on `strehl-core --all-targets` and `strehl-cli --lib --tests --example p4b-exact-probe`: no lint
in this lane's files. `rustfmt --edition 2024 --check` on the changed files: exit 0.

### Rulings recorded

- **Red and blue at 0.15-0.25 cycles/px.** The reviewer measured it with the truth in hand (`reviews/p4b.md`, Bar 6,
  question 2). On a plant, the exact kernel returns red within 0.2 % at 0.15-0.25 (output power over truth 1.000 to
  1.002, transfer 1.000 to 1.001), while the default's paths do not: first-order compensation overshoots (1.12 to 1.15),
  a one-shot colour-difference demosaic carries green's detail into red (1.72 of the truth's power where red shares
  green's detail, 0.89 and a transfer of 0.67 where red has its own). On B5/B6 with the restoration off, exact's red
  detail that repeats between captures is 0.80 of the default's at 0.15-0.25, and the default's surplus is all
  coherent with green (red-green coherence 0.826 default, 0.735 exact on B6; 0.843 against 0.803 on D). So the
  0.67 to 0.96 is the removal of green detail that the default path copies into red and blue: a finding about the
  default path, not a loss in the kernel.
- **`exact` cannot become a default before the restoration's items are done** (its noise gate keys on one frame's
  modelled noise and so lifts the cleaner exact planes less, or not at all; the review's finding B1).

## State that outlived a run

Integration found that three of this lane's CLI tests failed in the full suite and passed alone: the exact
assembly's colour noise scales sat in a process-wide map keyed by frame index, never cleared.

### Reproduced (MEASURED, a test written first)

`a_run_does_not_take_another_runs_noise_scales`: two runs in one process (two `StackGroups`, as two renders or two
tests are). Stack A assembles its frame 5 exactly (a group near a lost red parity: noise factors 1.09 / 1.25 / 1.09);
stack B's frame 5 is a group at its places, assembled as today, which its fold must gate at the stack's model. On the
code before the fix the test failed: **stack B's frame 5 was gated at stack A's noise, green 1.253 times the model's
variance** (red and blue 1.092). In the fold that model sets the plane's noise gates (the CPU fold's luma variance, the
GPU fold's green noise), so B's frame would have been treated as noisier than it is and lost elections it should win.

Not reproduced as a wrong master, because no shipped path renders two stacks in one process: the desktop starts each
render in its own engine process (`strehl-ui` `engine.rs`, `--engine-worker`), the CLI renders one stack a process
(`merge_cmd::run`; `strehl session`, which runs several captures in a process, is behind the non-default
`multi-stack` feature and does not assemble four-shot groups), and the passes of one render (the lateral-colour
preview, the fold) each build their own `StackGroups` over the same frame list, so the same index is the same group
and the scales agreed. ARGUED from the code; the tests were the second run.

### The fix

The scales belong to the group that carries them: `MeasuredGroup::noise_scales` (set by the exact assembly when it
parks its virtual group, `None` for every other group and under `exact-unscaled`), copied into the fold's per-frame
state (`WarpScratch::noise_scales` on the CPU fold, `GpuStarted::Ready::noise_scales` on the GPU fold) where
`assembled` already was, and passed to `demoted_noise::frame_model(noise, index, assembled, colour_scales)`. The
process-wide map, its flag and `record_colour_scales` / `recorded_colour_scales` are gone. The test now passes, and the
exact tests pass side by side in the full suite (`cargo test --locked -p strehl-cli --lib`: 526 passed, 15 failed, all
15 research tests of `merge_cmd` that need a root's inputs, as before; none in pixel shift).

### Other state of this lane and the offsets lane

| State | Was | Now |
| --- | --- | --- |
| The exact assembly's plans (decision, kernels, guard) | process-wide, keyed by the group's files only, though a plan also depends on the gate's verdict (residual and offsets modes) | per run: `StackGroups::exact_plans`, built and dropped with the run (the preview pass and the fold each build their own: the preview's groups are designed twice) |
| The windows' replacement of the witness's measurement (offsets lane) | written into the process's witness cache (`measured_groups`) under the same key, so a later run under `witness` would judge the group by the windows | kept beside the windows (`WindowRemeasure::replacement`, a field added) and read only by a run under `windows` (`StackGroups::measurement`); test `a_witness_run_reads_the_witness_after_a_windows_run` |
| The windows' measurement (`offsets::windowed`) | process-wide, keyed by the files and the model | kept: a pure function of those, a cache, not a leak |
| The witness's measurement (`measured_groups`), N11's fields and extras, the kernel's autocorrelation table and nominal gains | process-wide | kept: each keyed by everything it depends on, or a constant |
| The exact assembly's two slots | process-wide counter | kept: transient, released with each assembly |

Found, not this lane's, and not changed (each a default path; the root's decision):
- **N11's per-frame variance scale** (`measured_assembly::record_scale` / `recorded_scale`) is the same defect: a
  process-wide map keyed by frame index, read by the fold in the default `refused` mode. Unreachable today for the
  same reasons; the same fix (carry it on the parked group) would apply.
- **The stillness line** (`StackGroups::stillness_line`) reads every group measured in the process: in a process with
  two stacks the second's "short" tier would take the first's groups.
- **The print-once lines** (`first_assembly_report`, `first_report`) are per process: a second run prints no group
  lines. Text only.

### The three tests

On `impl/p4b` they were never renumbered: `run` assembles at frame 0, as written; the renumbering is on
`impl/integration` and should be dropped there in favour of this branch, so the tests would catch a leak again (they
now pass side by side because nothing leaks).

### Off and exact identical

The 2 s product stack, the build `61ddd801...` of this fix, each render with a fresh cache, through the GPU queue,
exit 0 each (MEASURED):

| Arm | GPU fold | CPU fold |
| --- | --- | --- |
| every switch at its default | `8a3fde3a14b047e74e51125bc4e36cda9d4965636a3961db4250a59dfa6a2c78` | `8a3fde3a...` |
| `STREHL_PIXEL_SHIFT_ASSEMBLY=exact` | `1d26361ea2dd84961dbc06e00ef115b3ee849a15c20228756d87d635b92178de` (52 of 52 exactly) | `1d26361e...` |

So moving the scales from the process map onto the group changed no byte of a single render.

## N11's scale outlived a run too

Integration, after merging the fix above with the three tests back on frame 0: `m194c` failed in 4 of 4 full-suite
runs and `m194d` in 2 of 3; moved off frame 0, they passed. So state keyed by frame index still outlived a run.

### Reproduced (MEASURED, a test written first)

`a_run_does_not_take_another_runs_rebuild_scale`: two `StackGroups` in one process. Stack A's frame 9 is refused by
the gate (0.3 photosite after compensation) and rebuilt from measured positions by survey N11 (the default `refused`
mode, older than this lane); stack B's frame 9 is a group at its places, assembled as today. On the code before the
fix the test failed: **stack B's frame 9 was gated at stack A's rebuilt plane's noise, green 1.178 times the model's
variance.** The state was N11's `measured_assembly::record_scale` / `recorded_scale`, a process-wide map by frame
index, never cleared, read by `demoted_noise::frame_model` for any frame of that index. This lane's tests rebuild
frame 0 by N11 (the displaced and slipped groups), and the research tests then fold their own frame 0 at that noise.

### The fix

The same as for the exact scales, mechanical: N11 puts its scale on the group it parks (`MeasuredGroup::noise_scales`
as `[s; 3]`, `None` under `measured-unscaled` as before) and keeps it for the run in `StackGroups::n11_scales`, which
the partial rebuild for the restoration's rows (`assemble_measured_rows`) reads where it read the process map; the
partial rebuild parks the same scale. `frame_model` loses its N11 branch: a uniform `[s; 3]` goes through the colour
branch, `with_plane_variance_scales` with one value, the same arithmetic as `with_variance_scale(s)` (gain times s,
read noise over sqrt s; `model` mode times `ASSEMBLED_VARIANCE`; `None` at exactly 1). The map and both functions are
gone.

- The test now passes; `cargo test --locked -p strehl-cli --lib -- pixel_shift measured_assembly demoted_noise exact
  highlight`: 107 passed.
- Full suite, the three tests on frame 0, four runs (one compiling, three not): 529 passed, 13 failed each time, **none
  of `m194c` / `m194d`** (13 research tests of `merge_cmd` that need a root's inputs: two gatefloor independent
  controls, five `m194f`, six `m194g`; 15 on this branch before the fix; integration found the two more to be `m194c` and `m194d`).
- Clippy on the crate: no finding in a changed line (37 earlier ones elsewhere in the crate); rustfmt clean on the
  changed files.

The 2 s product stack (22 of 52 groups rebuilt by N11 at defaults, and 3 of 7 in the lateral-colour preview), build
`3b661ea5...` of this fix, fresh caches, through the GPU queue, exit 0 each (MEASURED):

| Arm | GPU fold | CPU fold |
| --- | --- | --- |
| every switch at its default | `8a3fde3a14b047e74e51125bc4e36cda9d4965636a3961db4250a59dfa6a2c78` | `8a3fde3a...` |
| `STREHL_PIXEL_SHIFT_ASSEMBLY=exact` | `1d26361ea2dd84961dbc06e00ef115b3ee849a15c20228756d87d635b92178de` (52 of 52 exactly) | `1d26361e...` |

### Could a `multi-stack` run have rendered a wrong picture?

No (ARGUED from the code). The map was written only by `StackGroups::assemble_n11`, and the `strehl session`
consumer (`session-consumer.rs`, its independent views included) never builds `StackGroups` or calls the pyramid
merge (`run_pyramid_once`), so in a session process the map stayed empty. The passes of one CLI render that do run in
one process (the lateral-colour preview, calibrated fusion's two passes, the restoration's retry) each built their own
`StackGroups` over the same frame list (the preview folds every 8th index of it, `preview_keeps`, not a renumbered
subset) and recorded the same scale for the same index; the unchanged masters above are consistent with that. The test harness was the only process that ran two different stacks. Nothing cheap to show.

### Process-wide state keyed by frame, plane or group index (searched by pattern)

Searched `static` `OnceLock` / `LazyLock` / `Mutex` / `RwLock` holding maps, sets or vectors in every crate but the
desktop's, and `thread_local!`.

| State | Key | Per run? |
| --- | --- | --- |
| `measured_assembly` N11 scale map | frame index | **removed** (now on the group and `StackGroups::n11_scales`) |
| `demoted_noise::folded` (Q26) | frame index | **never cleared**; written only under `STREHL_DEMOTED_MEMBERS=fold` (default off), read by `frame_model` for frames not assembled. The same defect, behind a switch; not changed |
| `highlight_fusion` stats (fused / refused) | plane index | cleared when the run ends (`clear`) |
| `highlight_fusion` pending, pass | device tag; the pass | cleared at each pass's end |
| `frame_refine::CORRECTION` | frame (vector position) | dropped when the render ends (`Installed`) |
| `fusion_calibrated::KEPT` / `HALVES` | frame planes | dropped when the render ends (`Reset`) |
| `optical_restore::PREDICTION` and `STATE` | frame and tile | cleared when the restoration ends (`Active`) and at its start |
| `self_flat` maps (`map_for(index)`) | plane index | keyed by the stack (first file, count, mode); reused only for the same stack |
| `tone_subject::FUSED_CEILINGS` | step | replaced by each run |
| `depth_guide` active guide and last map, `glint_layer` layer and ready, `axial_colour` active | per frame inside | set and taken per run |
| `measured_groups`, N11 fields and extras, `offsets::windowed`, the exact kernel cache | member files / inputs | not cleared: caches keyed by what they depend on |
| print-once sets (`first_report`, `first_assembly_report`, ...) | group key or path | per process: a second run prints no group lines (text only) |
