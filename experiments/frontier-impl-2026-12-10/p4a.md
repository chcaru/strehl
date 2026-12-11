# Lane p4a: P4 steps 1, 2 and 6 (record)

Branch `impl/p4a`, base e7b7bd752. Specification: `docs/proposals/2026-12-image-quality-frontier/before-the-fold.md`,
P4, steps 1, 2, 6. Brief: `briefs/p4a.md`. Scratch was `C:\strehl-scratch\impl\p4a\` (deleted at the end); what this
record cites is in `p4a/` beside it.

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
