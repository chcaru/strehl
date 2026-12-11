# Lane p4a: P4 steps 1, 2 and 6 (record)

Branch `impl/p4a`, base e7b7bd752. Specification: `docs/proposals/2026-12-image-quality-frontier/before-the-fold.md`,
P4, steps 1, 2, 6. Brief: `briefs/p4a.md`. Scratch was `C:\strehl-scratch\impl\p4a\` (deleted at the end); what this
record cites is in `p4a/` beside it.

**After the review** the window estimator, its acceptance and the record changed: see "Rework after review" at the end.
Where it and the sections before it differ, the rework section holds.

## What was built

| Piece | Files | Switch, default |
| --- | --- | --- |
| Window measurement of a group's member positions (P4 step 2) | `crates/strehl-core/src/pixel-shift-windows.rs`, `-tests.rs` | none (a library) |
| Tile registration made public for it | `crates/strehl-core/src/ca-refine.rs` (`SHIFT_TILE`, `TileSpectrum`, `tile_spectrum`, `spectrum_shift`) | none; nothing in `ca_refine` changed |
| The switch and the re-measurement in the stack | `crates/strehl-cli/src/pixel-shift-offsets.rs` (child of `pixel-shift-cmd.rs`) | `STREHL_PIXEL_SHIFT_OFFSETS = witness \| windows`, default `witness` |
| The four-shot line and the per-group record (P4 step 1) | `crates/strehl-cli/src/pixel-shift-report.rs` (child of `pixel-shift-cmd.rs`), `merge_cmd.rs` (prints and writes after the stillness line) | none: a report, no pixels |
| `strehl pixel-shift` measures windows too under the switch | `pixel-shift-cmd.rs` `run` | `STREHL_PIXEL_SHIFT_OFFSETS` |
| Desktop: the line is a stack-report summary line | `crates/strehl-ui/src/pipeline.rs` (`SUMMARY_LINES`, one row, one test) | none |
| Probes and scripts (evidence only) | `p4a/windows-probe.rs` (example `p4a-windows-probe`), `p4a/red-probe.rs` (example `p4a-red-probe`), `p4a/compare.py`, `p4a/measure-red.py`, `p4a/render.py` | none |

### Step 2: `STREHL_PIXEL_SHIFT_OFFSETS`

- `witness` (unset, empty): today's code path, nothing else runs. The banner says nothing new.
- `windows`: a group whose witness measurement *failed* is measured again from its own windows before the gate judges
  it. "Failed" (`pixel_shift_cmd::witness_failed`) means the gate's reason is "offsets unmeasurable", or the offsets do
  not cover the four parities with no member measured off zero (the "offsets read as zeros" case: the fixed pattern read
  as the scene). A group the witness measured and refused for what it saw (a slip it measured, misregistration, local
  motion) is not measured again. Design choice, from the brief ("unmeasurable and the like") and its acceptance line
  that the product stack's verdicts must not change: the plan's step 2 also lists "offsets that do not cover the
  parities", which would re-measure every slip.
- The measurement is one function, `strehl_core::pixel_shift_windows::measure(&[MemberView; 4], &Settings) ->
  Placement` (per member: position [x, y], spread [x, y], gain, accepted, and a reason when not accepted). Windows are
  chosen as the round's `rig/memberstack.py` chooses them: members binned 2 x 2 from the active origin; candidates of
  256 x 256 cells (512 photosites) every 128 cells, 64 in from the edges, scored by fine-detail variance over mean on
  member 1; set aside under the level floor and where any member has a photosite near white; ten best, no two
  overlapping by more than half. **Each member is then registered on each window by `Estimator::Block`**: the group
  check's own unbinned registration (`pixel_shift::Reference::new_in` on the window, Lucas-Kanade on white-balanced
  8 x 8 block luma, search 3, every second position; a window whose fit's structure is under 0.5 is set aside), the
  method of lane c3c2's `stillness::group_placement`. Position = median over windows, spread = robust standard
  deviation (1.4826 MAD) per axis. Two other estimators stay as settings for comparison: `Binned` (memberstack's
  cross-correlation of the binned windows, ca_refine's Hann window and 1/400-cell peak) and `Luma` (the binned
  estimate refined on a colour-blind `[1, 2, 1]` luma at photosite resolution). The method changed during the lane,
  after the root relayed a reviewer's finding that the binned estimate is the noisy one; numbers for all three below.
- Level floor from the injected noise model (`window_settings`): the signal at which the first green plane's shot
  variance is ten times its read variance (44 DN at ISO 100 on the A7CR; memberstack used 40).
- Accepted when every member has at least 5 windows and both spreads under 0.05 photosite (the plan's number). Then
  the group's measurement becomes: integer offsets = rounded positions, residuals = the remainders, structure 1,
  gains = the windows' flux ratios, the green witness run again at those offsets (CPU), and the gate judges it as any
  group; N11 rebuilds a refused one from those positions. Otherwise the witness measurement stands and the windows are
  only reported.
- The windowed measurement lives for the process (`offsets::windowed()`, beside `measured_groups()`), never in the
  group journal; N11's member fields of a windowed group are neither read from nor written to the journal (they were
  measured from other fits).
- Runs where the group is measured: in `prepare_with`, on the decoder thread, on its one-thread pool under
  decode-ahead, once per group per process, timed under the fold trace's GroupCheck step. Nothing per frame on the
  fold's critical path; only groups the witness failed on pay.
- A line per re-measured group: `pixel shift     : frame N offsets from its own windows (...): placed|NOT placed from
  10 windows at L DN: m2 (x, y) +- (sx, sy), ... (witness: <reason>)`.
- The estimators are compared under "Step 2: which estimator" below.

### Step 1: the line and the record

The line, printed after `stillness` (desktop key `four-shot groups`, label "Four-shot groups"):

```text
four-shot groups: 52 groups: A assembled from four shots (A with residuals compensated to first order), R rebuilt
from measured positions (n from 4 shots, ...), F folded as one shot; refused: <count> <kind>, ...; W of T the witness
could not place placed from their own windows (STREHL_PIXEL_SHIFT_OFFSETS=windows); members' residuals Y / X
photosite rms down / across over G groups
```

The windows clause appears only when windows were asked for. Kinds: offsets do not cover the four CFA parities,
witness pairs misregistered, witness tiles disagree locally, offsets unmeasurable, shifted photosites leave the sensor,
members disagree in level, comparison arm, other. Residual rms: members 2-4's sub-photosite residuals over the groups
whose three members were measured (structure over 0.8).

The record: `<out>` with its extension replaced by `four-shot-groups.json` (`result.tiff` gives
`result.four-shot-groups.json`), written after the render when the render has `--out` (else beside
`--linear-master`), not for the lateral-colour preview. A line `four-shot record: <path>` says where. Schema, version
1 (fields are only added):

| Field | Meaning |
| --- | --- |
| `version`, `capture`, `offsets_mode`, `residual_mode`, `assembly_mode` | The record and the render's switches. |
| `groups[]` | One per group, frame order. |
| `.frame` | The frame index the stack folds the group as. |
| `.plane`, `.group_id`, `.target` | The capture journal's plane, group id and focus target. |
| `.captured_unix_ms` | `events.jsonl` `unix_ms` of the event that bound member 1. |
| `.member1` | Member 1's file. |
| `.measured_by` | `witness` or `windows`: which measurement the gate judged. |
| `.members[]` | Members 2-4: `member`, `offset` [x, y], `residual` [x, y], `position` = offset + residual, `structure`, `spread` [x, y] (windows only), `gain`. Photosites; member k's photosite p + position sees member 1's p; x across, y down. |
| `.witness` | `pair_shift` [[x, y], [x, y]] and `local_px`, when the witness ran. |
| `.windows` | When asked: `used`, `witness_reason`, `windows` (top-left [x, y] in photosites), `level_dn`, `members[]` (`position`, `spread`, `gain`, `accepted`). |
| `.verdict` | `assembled`, `rebuilt`, `one shot` (`pending` only if a render stopped between decode and assembly). |
| `.reason` | The gate's reason (null when assembled). |
| `.compensated` | Assembled with residuals compensated to first order. |
| `.members_used` | Shots whose light the plane carries (4 assembled, N11's placed count, 1). |
| `.variance_scale` | A rebuilt plane's variance over an assembled plane's. |

Public items for the next wave: `pixel_shift_cmd::{OFFSETS_ENV, OffsetsMode, witness_failed, measure_windows,
window_settings, WindowRemeasure, GroupRecord, MemberRecord, Verdict, RECORD_VERSION, record_path}`,
`StackGroups::{records, groups_line, write_records}`, `strehl_core::pixel_shift_windows::{measure, settings,
level_floor_dn, Settings, Score, Estimator, Placement, MemberPosition}`, `strehl_core::ca_refine::{SHIFT_TILE, TileSpectrum,
tile_spectrum, spectrum_shift}`.

## Commands and results

Builds: `cargo build --locked --release -p strehl-cli --bin strehl` (NASM from `%LOCALAPPDATA%\bin\NASM`, 8 jobs),
"Compiling strehl-core / strehl-cli" seen, exit 0. The base binary (e7b7bd752, SHA-256 `371d3e70...`) was built in
the same worktree before any edit and kept as `strehl-base.exe`. Kept-stack folders are read only; every render ran
with a private `STREHL_CACHE_DIR` under the lane's scratch (`p4a/render.py`).

### Step 2: which estimator, on the planted control (MEASURED)

The plant that binds is a physical one: a band-limited scene sampled through the CFA at known sub-photosite member
positions (0.13, -0.93), (1.08, -1.21), (0.87, 0.06), with photon and read noise
(`cargo test --locked -p strehl-core --lib pixel_shift_windows`, 6 passed, exit 0). Worst error over members and axes:

| Estimator | Scene detail to 0.2 cycles/photosite | Detail to 0.4 cycles/photosite (the optics' cutoff is 0.41-0.46) |
| --- | --- | --- |
| `Block` (the default) | 0.014 | 0.023 |
| `Binned` (memberstack) | 0.000 | 0.29 (aliasing: the binned planes sample every two photosites) |
| `Luma` | 0.001 | 0.001 |

So `Block` passes the 0.02 bar on the first plant and misses it by 0.003 on the second (the one linear step from the
nearest whole offset leaves a little); the test's bound there is 0.03, and the test says why. `Binned` fails the
second by a factor of fourteen.

A plant made from one real frame by moving its buffer (`p4a-windows-probe --plant`): even offsets (2, 0), (0, 2),
(-2, -2) read exactly (0.0000) by `Block` and `Luma`, within 0.0075 by `Binned`. Odd offsets, the camera's own, are not
a physical plant: moving a mosaic by one photosite puts each value on a site of another colour, which a real member
never sees. Read anyway: `Binned` 0.055 off, `Block` fails (0.26, or no structure: its white balance weights each value
by the wrong colour), `Luma` (colour-blind) exact. This plant can test whole-cell offsets only.

The other controls (same test run): the failing input (dark ground with a 3 DN fixed pattern, the same at each
photosite of every member, beside a lit subject): windows by variance over the squared mean with no floor all land on
the dark ground and read every member at (0.00, 0.00) +- 0.007, a photosite from the plant; variance over mean above
the floor reads the plant within 0.03. A frame of dark ground alone: no window clears the floor, nothing accepted
(refused by its level). A flat lit frame: spreads of 20 to 70 photosites, refused by its spread. A photosite at white
in one member's best window sets that window aside.

### Step 2: the stacks (MEASURED, `p4a-windows-probe`, `P4A_ESTIMATOR=`, `p4a/compare.py`)

`cargo run --release -p strehl-cli --example p4a-windows-probe -- <capture> <out.json>` on the four chunks of the 1 s
dense stack and on the 2 s product stack, exit 0 each; `python p4a/compare.py rig/results-memberstack-<stack>.json
<out.json>...` (`results/compare-*.txt` binned, `results/block-compare-*.txt` block). Against `memberstack.py`, every
member value of the 121 dense groups (726 values):

| Estimator | rms difference | 90th percentile | largest | values over 0.05 | spread over windows, median / 90th pct |
| --- | --- | --- | --- | --- | --- |
| `Block` | 0.027 | 0.044 | 0.102 | 6.5 % | 0.019 / 0.037 |
| `Binned` | 0.0046 | 0.008 | 0.010 | 0 % | 0.022 / 0.044 |

`Binned` is the Python's method and agrees with it; `Block` differs from it as the reviewer's unbinned estimator does
(up to 0.08, 8 % over 0.05 there). Per the root's note the 0.05 bar against the Python is not chased; the plant decides,
and the plant prefers `Block` to `Binned`. `Luma` on two chunks: 0.046 median largest difference and larger spreads (it
placed 22 of the 46 witness failures there; `Binned` 42): not used.

What the gate then does on the dense stack (82 witness failures: 65 unmeasurable, 17 offsets read as zeros):

| After the windows | `Block` (the default) | `Binned` |
| --- | --- | --- |
| Placed, gate passes: assembled from four shots | 67 | 56 |
| Placed, a member past half a photosite (a slip): refused, N11 rebuilds from these positions | 7 | 8 |
| Placed, witness pairs misregistered / tiles disagree locally: refused, N11 rebuilds | 0 / 1 | 2 / 0 |
| NOT placed (a member's spread over 0.05, or under five windows registered): one shot, as today | 7 | 16 |

FAIL against "no group is unmeasurable": 7 groups stay unmeasurable or read as zeros under `Block`.

Product stack (22 of 52 refused today: 15 parities, 4 misregistered, 2 local, 1 unmeasurable; the probe's witness
reproduces the engine's 22): the windows touch only the unmeasurable group (plane 26). Both estimators place it and
the gate then passes it. So 21 refused, not 22: the 21 verdicts the witness reached by measuring are unchanged; the one
it could not reach changes. FAIL against the brief's "windows must not change them" read literally; the root decides.
Every product group's `Block` position is within 0.10 of the Python (42 of 52 within 0.05).

### Step 1: the line and the record

Renders of the 2 s product stack (`python p4a/render.py <tag> <exe> <capture> [KEY=VALUE]`, the round's desktop
settings, exit 0). The line, off (`new-gpu`):

```text
four-shot groups: 52 groups: 30 assembled from four shots (30 with residuals compensated to first order), 22 rebuilt
from measured positions (18 from 4 shots, 3 from 3 shots, 1 from 2 shots), 0 folded as one shot; refused: 15 offsets do
not cover the four CFA parities, 4 witness pairs misregistered, 2 witness tiles disagree locally, 1 offsets
unmeasurable; members' residuals 0.269 / 0.122 photosite rms down / across over 48 groups
```

The same with `STREHL_PIXEL_SHIFT_OFFSETS=windows` (`win-gpu`, a build with the binned estimator): 31 assembled, 21
rebuilt, refusals 15 / 4 / 2, "1 of 1 the witness could not place placed from their own windows", residuals 0.268 /
0.120 over 49 groups. The counts match the engine's per-group log lines and the round's tally (22 refused: 15 / 4 / 2 /
1). The record: `results/product-default.four-shot-groups.json` and `results/product-windows-binned.four-shot-groups.json`
(52 groups each, schema above). The lateral-colour preview pass prints its own line first (7 groups); the desktop
drops lines of the preview, and the record is written for the render only.

### Off is identical (MEASURED)

`8a3fde3a14b047e74e51125bc4e36cda9d4965636a3961db4250a59dfa6a2c78` is the master of the 2 s product stack (52
groups, the round's desktop settings) from the base binary, GPU fold and CPU fold (`STREHL_GPU_FOLD=off`) alike. The
lane's build with every switch at its default gives the same SHA-256 on the GPU fold and on the CPU fold (`new-gpu`,
`new-cpu`; that build used the binned estimator, which the off path never calls). The final build (block estimator):
GPU fold not run: the GPU lock was held by other lanes for the 40 minutes the render waited (the build differs only in the estimator, which the off path never calls: ARGUED identical). The windows arm on the same stack changes the master (`c10f00c7...`, one group more
assembled), as it should.

### Step 6: the red of a rebuilt plane (MEASURED)

**At the assembly, a rebuilt red is where the assembled red is.** `p4a-red-probe` (`cargo run --release -p strehl-cli
--example p4a-red-probe -- <stillD> red-stillD.json 0 2 3 4`, exit 0) builds a `stillD` group two ways, the default
assembly with its first-order compensation and N11's rebuild from the same measurement, and registers 40 tiles of 256
photosites (the most green structure) between them: group 0 (gate passes) red 0.027 px rms, green 0.026, blue 0.032;
group 2 (refused, rebuilt in renders) red 0.033, green 0.027, blue 0.049; group 3 red 0.014, green 0.015. Between
groups the red and green shifts are the same (group 0 against 2: red 0.362, green 0.347 px rms, both the plane's own
motion, which the warp map removes). So the rebuild does not displace red. Unanswered here: red against green inside
one arm reads several pixels on a few tiles (the raw channels' contrast differs; registration of unlike channels is
not this instrument's job).

**In the render, the red moves with the lateral-colour refinement each one-group render measures for itself.** The
round measured the 0.47 px by rendering every group alone (`STREHL_FRAME_PARITY=k-k`). Under that switch the
lateral-colour preview keeps only frames from k on (`ca_refine::on_stride`), so each render fits its own red
correction from one plane, and applies it. Renders of `stillD` group 0 (assembled) and group 2 (rebuilt), base binary,
`p4a/render.py`, `STREHL_OPTICAL_RESTORE=off`, the round's settings otherwise:

| Arm | Lateral-colour fit in the log | Red less green, between the two masters | Red | Green |
| --- | --- | --- | --- | --- |
| Default | group 0: red t (+0.119, -0.257) px, +39.9 ppm (104 tiles, rms 1.546 px); group 2: (-0.090, +0.078) px, +371.6 ppm (175 tiles, rms 0.657) | 0.734 px rms, mean (+0.405, +0.272) | 0.758 | 0.134 |
| `STREHL_REFINE_CA=off` | none | 0.066 px rms, mean (-0.029, +0.015) | 0.150 | 0.130 |

`python p4a/measure-red.py A B` (40 tiles of 256 px; control A against A reads 0.000 in every channel). Blue shows the
same, smaller (0.240 against 0.105). The same group rendered twice, assembled
(default) and rebuilt (`STREHL_PIXEL_SHIFT_ASSEMBLY=measured`, which rebuilds a passing group): green agrees within
0.027 px rms, red differs by 0.175 px rms (red less green 0.175), and the two renders' fits differ (+0.119, -0.257) px,
+39.9 ppm, rms 1.546 against (-0.163, -0.245) px, +229.0 ppm, rms 1.080 (`results/red-meas.json`,
`results/log-sD-p0-*.txt`). So the rebuild changes what a one-plane preview fits, and the fit moves red.

**Cause.** The red displacement the round measured between rebuilt and assembled planes is the lateral-colour
refinement fitted separately in each one-group render: a different red translation and scale for each plane, applied
to that plane alone. It is a property of the instrument (one group per render), not of the rebuild. In a stack
render the preview spans every few planes of the whole stack and one correction is applied to every plane, so
rebuilt and assembled planes get the same red correction, and at the assembly they agree within 0.014 to 0.033 px
(above). ARGUED for a whole-stack render (no per-plane red can be read out of a fused master). **No engine change and
no switch**: nothing in the default path is wrong. The round's instrument should render one-group planes with
`STREHL_REFINE_CA=off` or `--reuse-ca-from` one log, so every plane gets the same correction. Why a single assembled
group's fit is poorer (rms 1.5 px against 0.66 for the rebuilt one) is not run down here.

## Tests, lint, format

- `cargo test --locked -p strehl-core --lib pixel_shift_windows`: 6 passed, exit 0.
- `cargo test --locked -p strehl-cli --lib pixel_shift`: 28 passed, 3 ignored (GPU f64, capture fixtures), exit 0
  (includes `offsets::tests` for the switch and `witness_failed`).
- `cargo test --locked -p strehl-ui --bin strehl-ui pipeline::`: 49 passed; `run_record`: 5 passed; the new
  `the_four_shot_line_is_a_summary_line` among them.
- `cargo clippy --locked -p strehl-core --all-targets --no-deps -- -D warnings` and the same for `strehl-cli` (lib and
  tests): exit 101 on lints that exist at the base commit in files this lane did not touch (`align.rs`,
  `edgeaware.rs`, `merge_cmd.rs` 2363/3833/5134, `image_out.rs`, `measured-assembly.rs`, experiment sources), under
  this toolchain; none in the lane's files. `--all-targets` on `strehl-cli` also fails to build the
  `native-cfa-develop` example at the base (missing `Tone::body`). `strehl-ui --bins --tests`: exit 0.
- `cargo fmt --check` fails at the base in other files under this toolchain; the lane's files are formatted
  (`rustfmt --edition 2024 --check` on each, exit 0), and the lane's hunks in `pixel-shift-cmd.rs`, `merge_cmd.rs`,
  `ca-refine.rs`, `pipeline.rs` add no rustfmt difference.

## Acceptance lines

| Line | Result |
| --- | --- |
| Dense stack with `windows`: no group unmeasurable | FAIL: 75 of 82 witness failures placed (block estimator), 7 not (binned: 66, 16 not) |
| Dense stack: positions agree with `results-memberstack-dense-f8.json` within 0.05 | Not chased (root's note): block rms 0.027, 90th pct 0.044, largest 0.102, 6.5 % of values over 0.05; the binned estimator agrees within 0.010 |
| Dense stack: what the gate then does with each group | Stated above (block: 67 assembled, 8 refused and rebuilt, 7 one shot as today); per group in the probe outputs |
| Product stack: `windows` does not change the 22 verdicts | FAIL as worded: 21 unchanged, the one "unmeasurable" group is placed and passes; needs the root's reading |
| Planted control within 0.02 photosite | Block: 0.014 (detail to 0.2 cycles) PASS, 0.023 (detail to 0.4 cycles) FAIL by 0.003; real frames moved by even offsets exact. Odd moves of one frame are not a physical plant (see above) |
| Failing input (dark ground, variance over squared mean) in the tests | PASS: shown failing, and refused by level and spread |
| Switches off: master SHA-256 identical to the base, GPU and CPU fold | PASS: base, GPU = CPU = the lane's off build (`8a3fde3a...`); final build GPU not run: the GPU lock was held by other lanes for the 40 minutes the render waited (the build differs only in the estimator, which the off path never calls: ARGUED identical) |
| Step 1: line in the banner and desktop report, per-group record | PASS in the engine (line, record, counts as the gate logged them); desktop: unit test only, the real UI was not exercised (see Not done) |
| Step 6: cause of the rebuilt red | Found: the instrument's per-render lateral-colour fit; no engine defect, no switch |

## Not done, and why

- Not one shared function with the calibration's version yet (the root's note): `pixel_shift_windows::measure` takes
  the four members' views and settings and returns, per member, position, spread, gain, accepted and a reason, so a
  later lane can fold lane c3c2's `group_placement` into it (same estimator; window choice differs: c3c2 asks every
  quarter of a window to be lit, this follows memberstack).
- The per-group record carries the windows' `accepted` per member but not the new failure `reason` text (the renders
  were made before it was added; the engine's line says "spread over 0.05 photosite or too few windows").

- The plan's rename "a shot slipped by a whole photosite" to "a shot sits more than half a photosite from its place
  (x.xx)": not made. The words are parsed by the desktop (`run-record.rs`, `capture-flight.rs`, tests) and written by
  the capture host (`strehl-capture` `backend.rs`); changing them changes what the owner sees and other lanes' code.
  Question for the root.
- The desktop was not exercised in a running instance: the change is one row of the summary table, covered by a unit
  test; building and starting a second desktop beside the owner's was not attempted in this lane.
- No timings (rule 51 is the `accept` lane's). The cost per re-measured group is not known in the engine.

## Risks

- The block positions carry up to 0.023 photosite of bias on a planted scene with detail to the optics' cutoff (the
  one linear step from the nearest whole offset); P4b's exact assembly will consume these positions. Truth on real
  groups is not available without a rig plant of sub-photosite motion.
- The block estimator weighs colours by the data's white balance, as the group check does; strong colour detail can
  move it (it cannot be tested with a plant moved by one photosite, see above).
- A windowed group's gains are the windows' flux ratios, not the witness fit's; its witness is re-run on the CPU even
  where the group check ran on the device (bits differ from a device check; only the windowed groups).
- Windowed measurements are not journaled: every render process measures them again (about 0.3 s of one decoder
  thread a group, not timed).

## Rework after review

The review (`reviews/p4a.md`) accepted the lane with fixes and found the window estimator unfit for lane p4b: it
over-read sub-photosite positions, its spread did not state its error, and it accepted weak dim texture far off. The
root asked for six things. Branch `impl/p4a`, from 64c6c79d5. Every switch default is unchanged; everything below acts
only under `STREHL_PIXEL_SHIFT_OFFSETS=windows` or in reports.

### What changed

| Piece | Files | Default |
| --- | --- | --- |
| `Estimator::Iterated`, the plan's estimator now (`settings()`): the block fit as the start, then Gauss-Newton on the block luma of **green alone**, smoothed by a 0.8-photosite Gaussian, member k's luma resampled at the estimate by a 12-tap Lanczos kernel made exact to the fifth moment, gain and offset fitted beside the shift, until the step is under 1e-4 photosite; per-window error from a sandwich variance over 64-photosite clusters; windows combined by inverse variance (windows over five errors from the median set aside), the error times the Birge ratio | `crates/strehl-core/src/pixel-shift-windows.rs` | `windows` only |
| New `Settings` fields: `quarters_lit` (lane c3c2's rule), `accept_sigma` (0.008), `green_only` (true). `settings_before_review()` keeps the lane's first settings | same | — |
| New `MemberPosition` fields: `sigma` (stated uncertainty, one standard deviation), `windows_used`. New `Placement::fits` (per window, per member: position, `se`, steps, used). New reason "uncertainty above the limit" | same | — |
| `witness_sigma(residual, structure)`: an uncertainty for a position the gate's whole-frame fit measured (`hypot(0.0045, 0.07 r)`, none under the gate's 0.8 structure) | same | — |
| Per-group record version 2 | `crates/strehl-cli/src/pixel-shift-report.rs` | report only |
| The windows line shows sigma and the reason | `crates/strehl-cli/src/pixel-shift-offsets.rs` | report only |
| Tests: four new unit tests in core, two in the CLI; ignored sweeps `rework_sweep`, `sensor_effects_sweep` (core) and `witness_scale_on_planted_groups` (CLI) | `pixel-shift-windows-tests.rs`, `pixel-shift-offsets.rs`, `pixel-shift-report.rs` | — |
| Evidence scripts | `p4a/rework-sweep.py`, `p4a/witness-scale.py`, `p4a/rework-stacks.py`; `p4a/windows-probe.rs` gains `P4A_ESTIMATOR=iterated|iterated-wb|before` and writes sigma, fits and the witness's pairs; `p4a/render.py` takes the GPU lock through the queue | — |

Nothing in `pixel_shift.rs`, the gate, the journal or the fold changed. The interface only gained fields; no name
changed. Consumers that build `Settings` by struct literal must add the three fields (none in the tree do: the CLI uses
`settings()` through `window_settings`).

### The instrument

The review's planted groups, extended (`rework_sweep`, `planted_group`): six contents (fine, mid, coarse detail, fine at
20 % contrast, fine and mid with strong colour detail), four exposures (1500 DN, 300 DN, 300 DN at three times the
noise, 80 DN), members at `[0.03, -1 + r]`, `[1 - 0.3 r, -1 - r]`, `[1.1, 0.8 r]` for r = 0 to 0.6 in steps of 0.1, six
seeds: 1008 groups, 6048 member-axis values. Seeds 0 and 1 at r = 0, 0.25 (not run here), 0.4 and 0.5 are the review's
own groups (same generator and seeds). Each group is measured with the lane's settings before the review
(`settings_before_review`, the present code's path: block estimator, whole-window floor, no sigma limit) and with the
plan's settings now. `cargo test --locked --release -p strehl-core --lib rework_sweep -- --ignored` with
`P4A_SWEEP_SEEDS=0,1,2,3,4,5 P4A_SWEEP_OUT=...`, exit 0; `python p4a/rework-sweep.py <tsv> --fit 0,1`. Output:
`results/rework-sweep-analysis.txt`, `results/rework-sweep-acceptance.txt`.

### 1. Bias: FIXED (MEASURED, planted)

| Accepted values | Before (lane's estimator) | Now |
| --- | --- | --- |
| Count | 5594 | 4892 |
| rms error | 0.043 | 0.0028 |
| 95th percentile | 0.037 | 0.0062 |
| Worst | 0.80 | 0.0193 |
| Values off by 0.02 or more | 829 | 0 |
| Slope of error on the offset from the nearest whole photosite | +0.032 (fine: +0.052) | +0.0001 (every content within ±0.0005) |
| Signed mean error per tenth of a photosite of offset, 0 to 0.5 | +0.0035 to +0.0169 | -0.0001 to +0.0003 |
| By planted r, 0 to 0.6: rms / worst | 0.028-0.054 / 0.36-0.80 | 0.0026-0.0032 / 0.013-0.019 |

Worst accepted error per content now: coarse 0.0067, mid 0.0112, fine 0.0193, fine at 20 % contrast 0.0173, colour mid
0.0126, colour fine 0.0190. The bar (under 0.02 at every offset 0 to 0.6, no trend) is met on all 1008 groups.

What did it, in order of discovery (each MEASURED on the sweep or a subset):
- Iterating to a vanishing remainder removed the gain bias (fine at 1500 DN, r = 0.45: 0.040 before, 0.006 after). With
  a plain normalised Lanczos-4 resampler the fixed point then sat 0.005-0.013 toward the nearest whole photosite: that
  kernel's first moment is not zero, so it reads a slow ramp 0.01 off. Making the kernel exact to the fifth moment (12
  taps) fixed it (DERIVED from its response: under 0.0001 photosite of phase to 0.15 cycles).
- On colour detail the white-balanced luma of every colour read members up to 0.044 off with errors stated as 0.001: red
  against blue detail near the CFA's Nyquist frequency aliases to near zero frequency with a sign set by the member's
  parity. Green alone does not alias there (its lattice aliases only near (0.5, 0.5) cycles). The light smoothing (0.8)
  takes out what green's lattice aliases into the luma's side lobes: unsmoothed worst 0.037, 0.8 worst 0.022 (at the
  0.01 limit), 1.2 worst 0.030 and fewer placed.
- The test that fails against the present code: `half_a_photosite_on_fine_detail_is_read_without_bias` (before 0.0397,
  now 0.0034; the before arm is asserted to exceed 0.03).

### 2. An honest error: FIXED (MEASURED, planted, held out)

`sigma = sqrt((SIGMA_SCALE s)^2 + SIGMA_FLOOR^2)`, `s` the inverse-variance combination's error times its Birge ratio.
Fitted on seeds 0 and 1 (1630 accepted values, 95 % within two sigmas in each half by size): scale 0.97, floor 0.0001.
Shipped as 1.0 and 0 (the raw combination). Held out, seeds 2 to 5: **96.0 % of 3262 errors within two sigmas**; by
content 94.9 % (mid) to 97.0 % (fine at 20 % contrast); colour fine 95.4 %. The test
`half_a_photosite_on_fine_detail_is_read_without_bias` also checks each error against two sigmas.

Witness-measured positions (item 5 needs one): the gate's whole-frame fit (`Reference::new(m1, 2)`, step 2, as
`check_group`) on the same groups. Its own `se` covers 82 % of its errors at two `se` (it does not hold its gain bias).
The model `hypot(0.0045, 0.07 |residual|)`, fitted on seeds 0 and 1, holds **95.7 % of 3502** held-out errors within two
sigmas; by content: coarse 100 %, mid 99.7 %, colour mid 100 %, fine 92.6 %, fine at 20 % contrast 90.5 %, colour fine
87.3 %. It is a population model, honest on this population, not a per-group error. ARGUED: on real groups lateral
colour adds to the whole-frame fit's error at odd offsets (below), which this model does not hold.

### 3. Refuse what cannot be measured: FIXED (MEASURED)

A member is accepted only with five or more windows used, a spread under 0.05 and both sigmas under 0.008. On the sweep
(`results/rework-sweep-acceptance.txt`), weak dim texture (fine at 20 % contrast): at 80 DN 0 of 126 members accepted
now (before 43, worst 0.80 off); at 300 DN 2 of 126 (before 116, worst 0.41), both within 0.017; at 300 DN and three
times the noise 0 (before 1). The other contents keep their members except fine and colour fine at 300 DN with three
times the noise (64 and 42 of 126 kept, worst 0.019) and a few at 80 DN. Every refused member says why (`reason`): 219
too few windows, 258 uncertainty over the limit, 101 spread over the limit, of 578 refused.

The limit 0.008 is a choice on the sweep: at 0.010, 3 accepted values of 4032 (four seeds) were off by 0.0205-0.0221 (at
2.1-2.6 sigma); at 0.008 none, for 4 % fewer members. 2 sigma is then at most 0.016, inside p4b's 0.01-0.03.

The test that fails against the present code: `weak_dim_texture_is_refused_not_misread` (the review's group `lowc-fine
L80 n1 r0.5 s0`: before, members accepted 0.39 and 0.47 off; now refused with reasons). A control the review asked for:
`a_fixed_pattern_on_a_ground_above_the_floor_is_not_read_as_the_scene` (its finding 5, untested until now: a 60 DN
ground carrying a 6 DN fixed pattern beside a lit subject; windows on the ground are chosen; every member is refused for
its spread, none returned wrong; the lane's estimator refused it too, by spreads of 0.02 to 1.6, so this one is a
control, not a failing input).

**The dark-ground control still refuses.** `windows_on_the_dark_ground_read_the_fixed_pattern_and_are_refused`: a frame
of dark ground alone has no window over the floor, nothing accepted. The failing input (windows by variance over the
squared mean, no floor) still picks the dark ground and its binned estimate reads the fixed pattern at zero; the block
and iterated fits there are now refused (uncertainties 0.08-0.3). One change to that test, stated: with the lit area on
the left half only five windows qualified and the rework's outlier rule set aside the one straddling the edge (it reads
part fixed pattern), leaving four, so the group was refused for too few windows. The lit edge moved to x = 2176 so eight
windows are wholly lit; the test's claims are otherwise unchanged and tightened (0.03 to 0.02).

**The 7 dim dense groups are now measured** (`results/rework-stacks.txt`). Dense-a planes 20, 21, 23, 25, dense-b plane
4, dense-c planes 26 and 31: every member accepted, sigmas 0.0011 to 0.0046, spreads 0.003 to 0.013 (lane c3c2's SD
there: 0.002 to 0.046), all ten windows used but one. Against lane c3c2's `group_placement`: within 0.055, and
systematically higher across: +0.010 to +0.055 (median about +0.025). Which is right is ARGUED, not measured on these
groups (there is no truth for real groups): c3c2 measures with the one-step block estimator on the white-balanced luma
of every colour, which carries two biases the planted sweep shows: about +5 % of the residual (its gain), and lateral
colour. `sensor_effects_sweep` (planted, 24 groups each): with red's image 0.3 photosite across from green's and blue's
0.3 the other way, the block estimator reads members at an odd offset across +0.040 (mid detail) to +0.089 (fine) off;
the iterated estimator on every colour +0.007 to +0.021; on green alone under 0.0003. A 2 % gain between the two greens
moves none of them. On the real stacks, on the same windows, iterated less block is +0.015 to +0.018 across for the
members at an odd offset across and +0.003 to +0.006 for the member at an even one (product stack and dense-a; MEASURED,
`P4A_ESTIMATOR=block`): the signature of lateral colour. Then the gate places the 7: 6 pass and dense-c plane 31 is a
slip (offsets (0, -1), (1, -1), (1, -1)).

Whole stacks with `windows` now (`p4a-windows-probe`, `STREHL_GROUP_CHECK_DEVICE=off`, exit 0 each,
`results/rework-win-*.txt`): dense, all 363 members of 121 groups accepted (median larger sigma 0.0023, 90th percentile
0.0037, largest 0.0078); all 82 witness failures placed, against 75 before; the gate then passes 74 and finds 8 slips
(before: 67 pass, 7 slips, 1 local, 7 unplaced). Product: all 156 members accepted (largest sigma 0.0065); the one
unmeasurable group (plane 26) is placed and passes, as before: 21 refused, not 22.

### 4. The quarter-lit rule: DONE

`Settings::quarters_lit` (on in `settings()`): a window's four quarters must each clear the level floor, as
`stillness::placement_windows` (lane c3c2, read only) asks. The floor is the noise model's (`level_floor_dn`, 44 DN at
ISO 100), where c3c2 uses a fixed 40. Test: `a_window_with_a_dark_quarter_is_not_chosen_when_quarters_must_be_lit` (a
dark band one quarter wide on the quarters' grid: floored on the whole window, windows with a dark quarter are chosen;
with the rule, none). The other differences the review lists stay (overlap, spread statistic, acceptance);
`group_placement` itself was not touched. To make this the one shared measurement, c3c2's `group_placement` can call
`pixel_shift_windows::measure` with `settings()` and keep its places, displacements and drift; C1 and the c8b trace then
read `sigma` instead of c3c2's SD.

### 5. The record: DONE

`RECORD_VERSION` 2. Added, nothing of version 1 changed: per member `sigma` (the windows' own for a windowed group,
`witness_sigma` for a witness-measured one, null where the gate calls the fit unmeasurable) and `captured_unix_ms` (when
the host had that member's file: the binding event's `unix_ms` less the camera's seconds after that file, from
`camera_reply`'s per-file `seconds` against `camera_seconds`; DERIVED, to the millisecond. One event binds all four
files, so its own time is the group's end: on the product stack members arrive about 2.5 s apart in its base groups and
0.7-0.9 s apart in its shorter highlight groups. Member 1's group-level `captured_unix_ms` is unchanged, the event's
time); `witness.pair_members`; and in `windows`, per member `sigma`, `reason`, `windows_used`, and `fits` (per window,
per member: `position`, `se`, `used`). Tests: `the_record_carries_what_a_stillness_trace_needs`,
`member_times_come_from_the_cameras_seconds`.

### 6. The witness: CONFIRMED, default unchanged

Planted, through the real gate (`witness_scale_on_planted_groups` in `pixel-shift-offsets.rs`, ignored; release, exit 0;
`results/rework-witness-planted.txt`): 48 rigid, perfectly registered groups (fine, mid, coarse and colour-fine detail
at 1500 DN, two seeds, witness pair differences D = 0 to 0.7 photosite across and D/4 down), measured by
`measure_with_tiles` (the CPU group check the stack journals, bit for bit the device's) and judged by `judge` with
residual compensation, as the stack does. The witness pair shift over the truth: **fine 1.43, colour fine 1.40, mid
1.22, coarse 1.04** (MEASURED; the review's 1.30 / 1.25 / 1.13 / 0.92 came from the core witness at the true integer
offsets, a different set-up). The whole-frame fit's residuals, which the gate subtracts, read 1.04 to 1.19 of the truth
on fine detail. So the gate's misregistration grows with the pair difference: on fine detail 0.10 to 0.13 at D = 0.2,
0.17 to 0.18 at 0.4, 0.13 to 0.19 at 0.5, 0.10 to 0.28 at 0.6 and 0.7. **9 of the 48 rigid groups are refused**, all
with D of 0.5 to 0.7 and fine or colour-fine detail: 6 as "witness pairs misregistered" (0.213 to 0.282) and 3 as
"witness tiles disagree locally" (0.60 to 0.67 px at p99, limit 0.51): the tile-local test reads the same scale. None of
the mid or coarse groups is refused. The review's derivation holds, and it reaches the local test too.

Real stacks (`results/rework-witness-scale.txt`; `p4a/witness-scale.py` on the probe outputs, MEASURED): against the
iterated windows' pair differences on groups whose windows were accepted, the witness pair shift reads **1.320 ± 0.006**
times on the product stack (148 values, 37 groups) and **1.283 ± 0.005** on the dense stack (360 values, 90 groups). The
whole-frame fit's residual differences read 0.978 and 1.163 times.

What it does to the refusals. Product stack: the gate refuses 4 groups as "witness pairs misregistered" (planes 2, 5, 31
and 33 at 0.215, 0.208, 0.262 and 0.226 photosite). With the pair shift divided by 1.320 every one passes (0.051-0.148),
and against the windows' differences they read 0.012-0.053. No group the gate passes would be refused. So 4 of the
product stack's 22 refusals come from the witness's own scale. Dense stack: 3 of its witness-measured groups are refused
so (0.236-0.260); all 3 pass de-scaled (0.086-0.165; against the windows 0.022-0.024). None the other way. What
`windows` does about it: nothing. It re-measures only groups the witness failed to place; a misregistered group was
placed, and the gate's pair test always reads the witness's pair shift. The groups `windows` places are judged by the
same test (the dense stack's 82: none refused as misregistered).

### Off is identical

VERIFIED on the final build (head e2061088f, `strehl.exe` SHA-256 `feacc871...`, "Compiling strehl-cli" seen): the 2 s
product stack `stack-1796903300319-8919` with the round's desktop settings (`p4a/render.py`), every switch at its
default, each arm with its own fresh `STREHL_CACHE_DIR` (so no warp map or group journal is shared; `STREHL_WARPMAP`
only names an existing sidecar, as the review found), GPU lock through the queue. Master SHA-256
`8a3fde3a14b047e74e51125bc4e36cda9d4965636a3961db4250a59dfa6a2c78` on the GPU fold and on the CPU fold
(`STREHL_GPU_FOLD=off`), exit 0 both: the base's hash. An earlier build of the rework (`189f63b4...`, before the
member-time change) gave the same on both folds. The record beside it is version 2 (52 groups; 151 of 156 members carry
a sigma, the other 5 the gate calls unmeasurable). The capture folder's newest file is still from 04:00.

### Tests, lint, format

Release builds throughout ("Compiling strehl-core" / "strehl-cli" seen after each edit; `CARGO_BUILD_JOBS=8`).
- `cargo test --locked --release -p strehl-core --lib pixel_shift`: 23 passed, 3 ignored, exit 0 (after the last core
  edit). The new tests: `half_a_photosite_on_fine_detail_is_read_without_bias`,
  `weak_dim_texture_is_refused_not_misread`, `a_fixed_pattern_on_a_ground_above_the_floor_is_not_read_as_the_scene`,
  `a_window_with_a_dark_quarter_is_not_chosen_when_quarters_must_be_lit`; changed:
  `windows_on_the_dark_ground_read_the_fixed_pattern_and_are_refused` (above). The first two and the quarter test each
  assert the failing input on the lane's first settings or rule; the fixed-pattern test is a control (the lane's
  settings refuse it too).
- `strehl_cli` lib tests (release) filtered `pixel_shift`: 30 passed, 4 ignored, exit 0, including
  `the_record_carries_what_a_stillness_trace_needs` and `member_times_come_from_the_cameras_seconds`.
- Ignored sweeps, run by hand, exit 0: `rework_sweep`, `sensor_effects_sweep` (core), `witness_scale_on_planted_groups`
  (CLI).
- `cargo clippy --locked -p strehl-core --all-targets --no-deps -- -D warnings`: exit 101 on 26 lib and 44 test lints,
  none in `pixel-shift-windows*.rs` (one was, a range loop in the solver; fixed). `cargo clippy --locked -p strehl-cli
  --lib --tests --example p4a-windows-probe --no-deps -- -D warnings`: exit 101 on 8 lib and 33 test lints, none in the
  lane's files; the probe without `-D warnings`: exit 0, no lint. The other files' lints are the base's (the lane's
  record lists them).
- `rustfmt --edition 2024 --check` on every changed Rust file: exit 0.

### Not done, and risks

- The witness's scale is not corrected in the gate (a default; the root's decision). Ways to do it are in the final
  message.
- The record's `sigma` for witness-measured groups is a population model from plants. Lateral colour biases the
  whole-frame fit at odd offsets across (planted, above) and is not in that model.
- The 7 dim groups' positions are argued right against c3c2's, not measured against a truth.
- `green_only` trades photons for freedom from colour aliasing. On green-poor subjects (deep red, blue) it may refuse
  where the white-balanced luma would place. Not seen on the two stacks (every member placed).
- `quarters_lit` uses the noise model's floor (44 DN at ISO 100), not c3c2's fixed 40.
- Cost under `windows`: the iterated fit adds resampling and two to six solves per window per member; on the decoder
  thread, only for groups the witness failed. Not timed (no timings in this lane).

## Counts reconciled

Lane p4c (2026-12-11), branch `impl/p4c` from the integration head c5b715cb6. The root found three numbers for the
product stack `stack-1796903300319-8919`: the desktop's Checks tab said 19 groups were rebuilt, the four-shot line said
22, and this record said "21 refused, not 22".

### What each number counted

| Number | Where | What it counted | Reproduced |
| --- | --- | --- | --- |
| 22 rebuilt | the engine's four-shot line, from the per-group record (`StackGroups::groups_line`) | groups of the render pass whose verdict is `rebuilt`: refused by the gate, then rebuilt from where their shots landed (18 from 4 shots, 3 from 3, 1 from 2). 30 assembled, 0 one shot; refused 15 + 4 + 2 + 1 = 22 | MEASURED: base render's log |
| 19 rebuilt | the desktop's Checks tab, "Four-shot planes" (`run_record::four_shot_check`) | per-plane log lines of the render pass: a "frame N demoted to member 1" line with a "frame N assembled from measured positions" line. The engine said each group's demotion and rebuild once per **process**. The lateral-colour preview pass (every 8th plane: 7 groups) came first and said its 3 refused groups (frames 0, 24, 32); the render pass then stayed silent about them, and the desktop skips the preview's lines by design. So 22 − 3 = 19. The same row said "52 of 52 planes from four shots", counting the 4 groups rebuilt from 2 or 3 shots as four-shot | MEASURED: in the base log the render pass names 19 frames (1, 2, 4, 20-23, 25, 27, 28, 30, 34-36, 42-44, 46, 49), the preview 0, 24, 32 |
| 21 refused | this record, "Step 2: the stacks" and the rework section | a different arm: `STREHL_PIXEL_SHIFT_OFFSETS=windows`, where the one group the witness could not measure (plane 26) is placed from its windows and passes. At defaults the stack refuses 22 | the lane's `win-gpu` render (21 rebuilt, 31 assembled) and the default render (22) |

Nothing is dropped, and no retake rule enters any of the three (a render does not retake; the capture's checker is not
involved). The 22 and the 21 are both right, for different switches. The 19 was wrong.

### What changed

- **Engine** (`pixel-shift-cmd.rs`, `pixel-shift-exact.rs`): what is said once is now said once per pass. The three
  process-wide sets (`first_report`, `first_assembly_report`, `first_fold_report`) became one `Said` per `StackGroups`,
  which is one per pass. Each pass names each of its groups once, also when a decode repeats within the pass
  (`STREHL_AXIAL_CA`). A CLI log now names the preview's refused groups twice, once per pass. Lines only; no pixel,
  record or journal changes.
- **Desktop** (`run-record.rs`): the four-shot row takes its numbers from the engine's four-shot line (the per-group
  record), through `four_shot_counts`, and names planes from the per-plane lines only. It says what each count is: "30
  of 52 planes assembled from four shots · 22 rebuilt from where their shots landed (18 from 4 shots, 3 from 3 shots, 1
  from 2 shots)", and "· N from one shot: plane P: reason" when any are. A rebuilt plane is no longer counted as one
  "from four shots". A render without the line (one made before P4 step 1) keeps the old row (`four_shot_check`), whose
  numbers are now right too.
- The four-shot line itself was right and is unchanged.

### Tests

- `run_record::tests::the_four_shot_row_counts_every_group_the_render_did`: the product stack's log as the base engine
  wrote it (and as it writes it now). Present code: "52 of 52 planes from four shots · 19 of them rebuilt from where
  their shots landed"; the test asserts that failing row too (the old row on the base-style log says 19).
- `run_record::tests::the_four_shot_line_is_read_or_left_alone`: the line read (the `windows` arm's line too), counts
  that do not add up and moved words left alone.
- `pixel_shift_cmd::tests::each_pass_says_its_own_groups`: a second pass says a group the first pass said. The
  process-wide sets it replaces returned false there (the test is new with the type; the log reading above is its
  failing input).

### What the stack's report says now (MEASURED)

Renders of the product stack with the round's desktop settings (`p4a/render.py`, a private `STREHL_CACHE_DIR` per arm,
GPU lock through the queue), base binary (c5b715cb6, SHA-256 `c3ce0219...`) and final binary (`5626f61c...`, "Compiling
strehl-cli" seen), each log read by the desktop's own parser (`the_four_shot_row_of_a_render_log`, ignored, with
`P4C_LOG`):

| | Base | Now |
| --- | --- | --- |
| Render pass: groups named demoted / rebuilt | 19 / 19 | 22 / 22 |
| Checks tab, "Four-shot planes" | 52 of 52 planes from four shots · 19 of them rebuilt from where their shots landed | 30 of 52 planes assembled from four shots · 22 rebuilt from where their shots landed (18 from 4 shots, 3 from 3 shots, 1 from 2 shots) |
| Four-shot line | 30 assembled, 22 rebuilt (18 / 3 / 1 from 4 / 3 / 2 shots), 0 one shot; refused 15 + 4 + 2 + 1 | the same |
| Master SHA-256, GPU fold | `8a3fde3a...` | `8a3fde3a...` |
| Master SHA-256, CPU fold (`STREHL_GPU_FOLD=off`) | not run | `8a3fde3a...` |

`8a3fde3a14b047e74e51125bc4e36cda9d4965636a3961db4250a59dfa6a2c78`, exit 0 for each render. The capture folder was not
written.

Checks: `strehl-ui` tests (release, lean settings) `run_record` 7 passed, 1 ignored; `four_shot` 11 passed; `pipeline::`
50 passed; all exit 0. `strehl-cli` lib tests (release) filtered `pixel_shift`: 40 passed, 6 ignored, exit 0. `rustfmt
--edition 2024 --check` on the changed files: exit 0.
`cargo clippy --locked -p strehl-ui --bins --tests --no-deps -- -D warnings`: exit 0. The same for `strehl-cli --lib --tests`:
exit 101 on the base's 8 lib and 33 test lints, none in the changed files.
