# Lane restore-short: short stacks that come out unrestored

Worktree `C:\strehl-scratch\impl\wt\restore-short`, branch `impl/restore-short`, from main 58123f626 (the code of
candidate 10, the installed build). Brief: [briefs/restore-short.md](briefs/restore-short.md). Scripts and results:
[restore-short/](restore-short/). Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED.

## How every render here was made

- Engines: candidate 10's packaged CLI, copied to scratch (`strehl-c10.exe`, SHA-256 `8cb96750786e...`, "strehl
  0.1.0-alpha.6 (desktop-4d02a6766be6b4b2)", equal to `integration\c10\package\strehl-cli.exe`); the 2026-12-09
  build from the rollback folder `Strehl-backup-20261209-pre-handover`, copied (`strehl-1209.exe`, `c27a7c3b...`,
  "desktop-bb08ab2446905786").
- Script [render.py](restore-short/scripts/render.py): the desktop's default render settings, every caller
  `STREHL_*` removed, a fresh private cache per render, the GPU lock, 35 GB free first, the quiet flag and a running
  game waited on, below-normal priority, the capture listing compared before and after (unchanged in every row of
  [renders.txt](restore-short/results/renders.txt)).
- **The store:** every render's fresh cache got a copy of the owner's store and choices, copied once at 11:03 on
  2026-12-14 (`optical-cutoffs.json` SHA-256 `e5fb8436...`, `optical-restore-choices.json` `c67b6a05...`, the
  hashes night 5 found). It holds seven fits of the A7CR with the FE 100 mm and the 2x converter: f/5.6 at focus
  58 375 (0.852) and 22 667 (0.876, from `stack-1796590004308-2293`), unscreened; f/8 at 22 657 (0.632), 56 490
  (0.452 and 0.476), unscreened; and two screened f/8 fits, 56 270 (0.464, the product stack) and 59 814 (0.436).
  The choices hold one record (B7, 0.464).
- `STREHL_RESTORE_PLAN_LOG=1` on every cause render: it prints the planner's tile counts and changes no pixel.
- Arms: night 5's D1 and D3 rebuilt in product form by [arm.py](restore-short/scripts/arm.py) (lane expose-long's
  `n5_arm.py` with copies in place of hard links); the weevil windows by lane step-thin's `make_arm.py` (copies).
  One capture's frames in scratch at a time, deleted before the next.

## 1. Why each case is written unrestored (MEASURED, fresh renders, logs in [cause-lines.txt](restore-short/results/cause-lines.txt))

| Case | Planes, step, span | Candidate 10 | The 2026-12-09 build | Stage that refused, on what numbers |
| --- | --- | --- | --- | --- |
| P, night 5's product-path D1 (`caps\night5\stack-1797247677323-52011`, read in place) | 8, 20, 140 units (half the beetle) | not restored; master `99695a36` (as screen-rest's review) | not restored, the same reason | **the depth map**: "only 3 908 of 235 224 cells show a focus peak" (1.66 %; the map needs over 2 %, `depth-guide.rs` `analyse`). The fold's depth was unusable, the render ran again without the restoration. The 12-09 build read 4 186. |
| D1, night 5 (assembled) | 8, 20, 140 | not restored; `dbad011b` | not restored, the same | **tile planning**: "0 tiles at or over half their 256 cells confident ... tiles up to 4 cells short of half" (none). The depth map passed (4.7 % of cells with a peak), but only 18 of 235 224 cells reached the planner's confidence (contrast at least 5); median contrast 1.30 |
| D3, night 5 (assembled) | 8, 20, 140 | not restored; `1108134c` | not restored, the same | **tile planning**, as D1: 11 confident cells, median contrast 1.30 |
| Weevil window, every 2nd plane of planes 116 to 137 (`D:\StrehlCaptures\stack-1795460665629-8651`, f/5.6, 1/4 s, no rungs) | 11, 14, 140 | not restored; `fa1dd9e4` (step-thin's `wK2w-r`, equal) | not restored: "3 usable (27 planned, 24 near clipping)" | **near clipping, then the stored-fit rule**: 28 tiles planned, 23 refused near clipping in member 1, 5 cool (3 in the merged planes, so the member fallback keeps member 1's). The short path then needs a screened stored fit within 1 000 units: "none of 7 stored fits is a screened fit for ILCE-7CR / lens 33094 / f/5.6 (diffraction) within 1000 focus units of 25357". Its own fit, green 0.900, sits at the ceiling. |

Its long siblings, the same store:

| Sibling | Planes | Restored on | Tiles | Target, designed rise |
| --- | --- | --- | --- | --- |
| The window's every plane (planes 116 to 137) | 22, 7 | the **unscreened** stored f/5.6 fit 0.876 of `stack-1796590004308-2293` (focus 22 667, this stack 25 360), because its own fit "ran to its ceiling: green 0.900" | 11 of 39 (28 near clipping) | 0.50 px, x1.67; blend transfer 1.02 |
| The whole weevil (199 planes, read in place) | 199, 7 | the same fit, 0.876 | 98 of 200 (102 near clipping) | 0.50 px, x1.70; blend transfer 1.02 |

Master of the whole: `b5f74401`, step-thin's `wWh-r`, equal (VERIFIED). Of the window: `ee4b9f74`, step-thin's
`wWw-r`, equal.

**The causes, in the planner's terms:**

- **D1, D3 and P: too little depth around each place to see a focus peak.** The depth measurement takes a cell as
  confident when the finest band's energy, smoothed over the frames, peaks at least 2 frames from the first and 3
  from the last, stays over 30 % of the peak for at least 4 frames, and the peak is at least 5 times the curve's
  lowest value (`axial-colour.rs` `peak`, `depth-guide.rs` `plan_restoration`). Eight planes at step 20 span 140
  units, a few through-focus widths on this lens (18 to 43 units depending on focus, reviews/step-thin.md section
  7). The lowest value over so short a span is still high, so the contrast stays near 1.3 (10th to 90th percentile
  1.04 to 2.07) and almost no cell reaches 5. With no confident tile no tile is planned (D1, D3); with under 2 % of cells peaked in the
  second band the depth map fails altogether (P). MEASURED (depth map pages, [depth-cells.txt](restore-short/results/depth-cells.txt));
  ARGUED (why the contrast is low).
- **Control for that measure:** on the weevil window the same reading of the depth map gives 28 tiles at least half
  confident, the engine's own count (28). VERIFIED.
- **Why the stored-fit rule did not save D1, D3 and P:** it needs at least one usable tile, because the noise and
  object spectra that design the filter come from the stack's own tiles (`gear_rules::short_rule`). They have none.
  The member fallback needs 8 cool tiles in the merged planes. No stored fit can help a stack with no tile.
- **Not exposure, not clipping:** 0 tiles near clipping in D1 and D3 (reviews/expose-long.md said so; confirmed).
- **The weevil window: glints first, then the store.** Thinning to every second plane still plans 28 tiles (the
  22-plane window plans 39). Most of them hold a sample over 0.80 of the base's range in member 1 (the weevil's
  sparkling scales), so 5 stay usable, under the 8 a fit needs. The short path then asks for a **screened** stored
  fit within 1 000 units. The store's only fits at f/5.6 were written before the screen existed, so none qualifies.
  The long siblings take a different path: they have 8 or more tiles, their own fit runs to its ceiling (0.900), and
  the long path then reads the store without the screen and within 16 000 units. So the same set-up is restored when
  long and not when short, and the short window's own fit (0.900) says it could not have measured either.
- **Not a regression (question 3):** the 2026-12-09 build does not restore any of the four either (same stages;
  the weevil window 3 usable of 27 on the merged planes). A cure goes behind a switch that is off. MEASURED.

## 2. What the owner is told today (question 4; VERIFIED by reading the code and the logs above)

- The Stack station's checks (and the run record the library keeps, `run-record.rs`) show a row "Optical
  restoration" marked for a look, with "Not restored: " and the engine's reason, decoded from the `reason=` token of
  `event=optical-restore state=off` (`pipeline.rs` `OpticalRestore::fact`).
- That reason is the engine's error text cut at 160 characters (`ui-progress.rs` `reason_token`). For D1 and D3:
  "Not restored: optical restoration: 0 usable in-focus tiles (0 planned, 0 missing a reference frame, 0 near
  clipping); at least 8 are needed to measure the system". For P: "Not restored: its depth measurement failed:
  STREHL_FUSION=depth: only 3908 of 235224 cells show a focus peak; this stack has no usable depth". For the weevil
  window the cut falls before the reason: "Not restored: optical restoration: only 5 usable in-focus tiles, fewer
  than the 8 this stack needs to measure its own cutoff (STREHL_RESTORE_STORED_WHEN_SHORT is on; its own" (the
  desktop test `a_skipped_restoration_reads_in_plain_words_when_the_engine_gives_them` decodes the logged token).
  So something is said, in engine words, and in the short-stack case the reason is lost. Nothing says the picture
  is softer for it.

## 3. Where the line is (question 2)

Night 5's A1 (1 s, step 9, 32 planes, 62 599 to 62 878, restored on its own fit) thinned and windowed, each arm
copied from the capture and rendered on candidate 10 with a fresh copy of the owner's store
([line-a1.sh](restore-short/scripts/line-a1.sh); [line-a1.txt](restore-short/results/line-a1.txt)). MEASURED:

| Arm | Planes, step, span (units) | Cells with a peak / confident | Median contrast | Tiles planned | Restored? |
| --- | --- | --- | --- | --- | --- |
| A1 whole | 32, 9, 279 | 27.0 % / 14.0 % | 5.21 | 79 | yes, own fit 0.476 |
| every 2nd | 16, 18, 270 | 25.3 % / 9.4 % | 3.94 | 19 | yes, own fit 0.408 |
| every 3rd | 11, 27, 270 | 22.5 % / 6.3 % | 3.32 | 4 | **no**: 4 usable, own fit 0.404, no screened fit within 1 000 units |
| every 4th | 8, 36, 252 | 17.9 % / 2.0 % | 2.29 | 0 | **no**: 0 planned |
| middle 16 | 16, 9, 135 | 7.3 % / 0.05 % | 1.33 | 0 | **no**: 0 planned (D1's case at step 9) |
| middle 20 | 20, 9, 171 | 16.6 % / 1.2 % | 1.88 | 0 | **no**: 0 planned |

- **Span decides first, then step; the plane count alone does not.** Twenty planes over 171 units plan nothing;
  sixteen over 270 plan 19. A cell is confident only when the stack runs far enough past its focus on both sides
  for the finest band's energy to fall to a fifth of its peak. MEASURED (the table); ARGUED (why).
- **At a fixed span, coarser steps lose tiles fast:** 79, 19, 4, 0 at steps 9, 18, 27, 36. The peak rule counts
  frames (a peak at least 2 frames from the first plane and 3 from the last, and at least 4 frames over 30 % of the
  peak), so a step that is large against the through-focus width leaves few cells that pass it.
- **The floor of 20 base planes is not the safe quantity.** On this beetle at this focus `plan.step` offers 20 units
  at the 0.45 margin and about 27 at 0.6 (width about 45; reviews/expose-long.md, step-thin's review section 7).
  Over this 270-unit part of the beetle step 27 plans 4 tiles, so a stack of that step is unrestored unless the
  rest of the subject adds at least 4 more. A full-span plan at step 26 to 27 (expose-long's survey: 63 planes)
  covers more of the subject and may plan enough; not rendered here. UNVERIFIED.
- **Which subjects are at risk** (ARGUED from the two subjects measured): high magnification at closest focus
  (the beetle at 62 700, a wide width in lens units, so the planner's step is large in units and the confident band
  small); and glinting subjects at any step, where the tiles that are planned are then refused near clipping (the
  weevil window: 23 of 28; whole: 102 of 200). Near 19 500 to 25 900, where the owner shoots and the width is 18 to
  21 units, the weevil's window still planned 28 of its 39 tiles at every second plane (step 14, 0.69 of its width
  20.4): there it was the glints, not the step, that left it short.
- **A safer floor would count span and step, not planes:** travel well past the subject at each end (so every
  in-focus surface has a peak to see), and a step small against the width (step 18 of about 45 kept 19 tiles; 27
  kept 4). ARGUED from one subject; the planner change is not built and its numbers are not measured.

## 4. What is built

(Round 2, section 9, supersedes this section where they differ: the plain line is on by default with new wording
for every branch, and the stand-in stays off and is not offered.)

Commits on `impl/restore-short` (see the end). Two switches, both **off** by default, declared in
`scripts/check-defaults.py` (its output differs from the parent's only in those two rows and the counts; it exits 1
before and after on its own bookkeeping line). New file `crates/strehl-cli/src/merge_cmd/restore-short.rs`
(module `short_rules` inside `optical_restore`).

### `STREHL_RESTORE_SAY_WHY` (`on` / `off`, default off): the plain line

- When the restoration is on by default and the render is written without it, the render also says why in plain
  words. One log line, `optical restore : NOT RESTORED -- <words>`, and one more token, `plain=<words>`, on the
  existing `event=optical-restore state=off` line. Nothing else changes. Off: the log and the event are those of
  candidate 10 (`optical_restore_off_line(reason, None)` equals the old line, a test).
- The desktop (`pipeline.rs`) reads `plain=` into `OpticalRestore::Off { reason, plain }` (new field) and the
  Stack station's "Optical restoration" check then reads "Not restored: <plain words>" in place of the engine's
  reason, still marked for a look; without `plain=` it reads as before. Plain words are shown up to 480 characters
  (`plain_words`); the reason keeps its 160.
- The words, by the stage that ended it (`short_rules`):
  - depth map failed: "too little of the subject came into focus and went out of it again within the stack's planes
    to map its depth. Fine detail is softer than in a restored picture. More planes, from before the subject's
    nearest point to past its farthest, would let it restore." (P, MEASURED in the log of `say-P`)
  - no tile planned: "no area of the subject came sharply into focus and went out of it again within the stack's
    planes, so the lens could not be measured." and the same two sentences (beetle every 4th plane, `say-a1-k4`)
  - every planned tile too bright: "every area sharp enough to measure the lens is too bright there (N of M near
    clipping), so the lens could not be measured. Fine detail is softer than in a restored picture. A shorter base
    exposure would keep those areas."
  - short and no stored fit: "only 5 clean, sharp areas could measure the lens, fewer than the 8 it needs, and no
    saved lens value matches this lens, aperture and focus. Fine detail is softer than in a restored picture."
    (weevil window, `say-wK2w`)
  - a fit that cannot measure and no stored fit; a half-stack with no frames: shorter forms of the same.
- **Can it ship on by default?** It changes no picture: every master with it on equals candidate 10's (section
  5). It changes what the owner reads in one check row, and only on a picture written unrestored. ARGUED: yes, on
  by default, after the owner reads the wording. The owner's choice (wording and default), not made here. It was
  not exercised in a running desktop: the root's rule for this lane forbids starting one. The desktop's parsing is
  covered by `a_skipped_restoration_reads_in_plain_words_when_the_engine_gives_them`, which failed first on the
  desktop's 160-character cut (the words were cut mid-sentence) and passes since `plain_words`.

### `STREHL_RESTORE_SHORT_STAND_IN` (`on` / `off`, default off): the cure for the weevil's class

- A stack with 1 to 7 usable tiles that finds no screened stored fit within the short path's 1 000 units, **and**
  whose own fit cannot measure the cutoff either, takes the stored fit a long stack of the same gear takes in that
  case: `stand_in` (the nearest record within 16 000 units, screened or not, fits over the residual limit dropped,
  the built-in seeds behind). "Cannot measure" is exactly the long path's condition: the joint fit is not under
  0.88 with a residual at most 0.05, and green's own fit does not stand either (`own_fit_cannot_measure`). The
  blend transfer stays the short path's, 1 (the long siblings measured 1.02). The choice is not recorded in the
  choices file (the long path does not record its stand-in either), so off after on reads the same store as before.
- Log: "STORED fit of <capture> (...; not screened), because only N usable ..., no screened stored fit stands in
  (...), and its own fit cannot measure the cutoff either (...): the fit a long stack of this gear takes then
  (STREHL_RESTORE_SHORT_STAND_IN=on); blend transfer 1; not recorded". Event: `state=stored ... why=too-few-tiles
  stand-in=long-path`, which the desktop already shows as "Restored with a stored lens cutoff ...".
- A short stack whose own fit stands (an f/8 stack with a real roll-off) is not touched: it stays unrestored
  unless a screened fit is near, as today (beetle every 3rd plane, own fit 0.404: master unchanged with the switch
  on).
- Not a regression fix (the 2026-12-09 build never restored these), so off by default with off identical.

## 5. Evidence

Build: `cargo build --release --locked -p strehl-cli --bin strehl` at 33f27fe25 plus the working changes
("Compiling strehl-cli", exit 0, no warning; `strehl 0.1.0-alpha.6 (33f27fe250d2-dirty)`, scratch copy
`strehl-rs.exe` SHA-256 `ba072676...`). After the build only test code and `rustfmt` layout changed in the engine.
Renders: [queue2.sh](restore-short/scripts/queue2.sh) and [queue3.sh](restore-short/scripts/queue3.sh); lines in
[cure-lines.txt](restore-short/results/cure-lines.txt); every capture listing unchanged
([renders.txt](restore-short/results/renders.txt)). No timings.

### Off is candidate 10, and on changes no standing master (MEASURED)

| Stack | Store | Fold | Switches unset | Both switches on | Candidate 10 |
| --- | --- | --- | --- | --- | --- |
| product, default | none | GPU | `dbbd6f27` | `dbbd6f27` | `dbbd6f27` |
| product, `witness` | none | GPU | `8a3fde3a` | `8a3fde3a` | `8a3fde3a` |
| E1 | none | GPU | `dcc1f031` | `dcc1f031` | `dcc1f031` |
| B7 | the product's screened seed | GPU | `58876af3` | `58876af3` | `58876af3` |
| B7 | the same | CPU | `58876af3` | `58876af3` | `58876af3` |
| P (depth failed) | owner's copy | GPU | `99695a36` | `99695a36` (say only) | `99695a36` |
| weevil 11-plane window | owner's copy | GPU | `fa1dd9e4` | `fa1dd9e4` with say only; **`5bce05fb`** with the stand-in (CPU fold `5bce05fb` too) | `fa1dd9e4` |
| weevil 22-plane window | owner's copy | GPU | | `ee4b9f74` | `ee4b9f74` |
| whole weevil | owner's copy | GPU | | `b5f74401` | `b5f74401` |
| beetle every 4th / every 3rd | owner's copy | GPU | | `c2bf8853` / `d4dfcd3d` | the same |

### The short window against its long siblings (MEASURED)

Restored on the same stored fit (green 0.876 from `stack-1796590004308-2293`): the short window 5 tiles, target
0.49 px, designed rise x1.61; the 22-plane window 11 tiles, 0.50 px, x1.67; the whole 98 tiles, 0.50 px, x1.70.

[compare.py](restore-short/scripts/compare.py), green transfer T and own power P per band against the long
sibling, median [10th percentile] over textured tiles; controls first on the 22-plane window (identity 1.000 in
every band; a 0.6 px blur reads T 0.939 / 0.758 / 0.471, so the measure sees a softer picture):

| Against the 22-plane window as installed (67 textured tiles, placement 0.11 px rms) | B1 T | B2 T | B3 T | B1 / B2 / B3 P |
| --- | --- | --- | --- | --- |
| 11 planes, today (unrestored) | 0.935 [0.913] | 0.902 [0.836] | 0.916 [0.772] | 0.877 / 0.822 / 0.868 |
| **11 planes, stand-in on** | **1.021 [1.009]** | **1.008 [0.990]** | **0.995 [0.956]** | **1.044 / 1.021 / 1.009** |
| both restoration off (the thinning alone) | 1.003 [0.994] | 0.999 [0.975] | 0.995 [0.928] | 1.006 / 1.004 / 1.007 |

| Against the whole weevil (11 textured tiles focused 40 units inside the window, placement 0.19 px) | B1 T | B2 T | B3 T | B1 / B2 / B3 P |
| --- | --- | --- | --- | --- |
| 11 planes, today | 0.939 | 0.861 | 0.748 | 0.916 / 0.921 / 0.949 |
| **11 planes, stand-in on** | **1.002** | **0.933** | **0.771** | **1.050 / 1.030 / 1.001** |
| 22 planes, as installed | 0.992 | 0.924 | 0.773 | 1.019 / 1.017 / 0.995 |
| 11 planes, restoration off | 0.920 | 0.816 | 0.587 | 0.882 / 0.833 / 0.703 |

- So the cured short window carries what its long sibling carries, within 1 to 2 % in B2 and B3, and 2 to 5 %
  more power in the coarsest band (B1). Today it carries 8 to 10 % less in B2. The thinning alone costs about
  nothing here (restoration off on both: 0.995 to 1.003), so the gap today is the missing restoration.
- **Edges and glints** ([rings.py](restore-short/scripts/rings.py), the restore-plan review's measure; its
  controls pass: noise 1.276 / 2.123 / 2.929 / 3.471 against 1.282 / 2.113 / 2.931 / 3.479 predicted; blur and
  blind lifts as expected). Each render over its own capture with the restoration off:

  | | Textured rings 1-4 | Smooth | Outline 1 / 2 / 3 px outside, 1st percentile | Glint peak / 2 px / 3 px (median) |
  | --- | --- | --- | --- | --- |
  | 11 planes, stand-in on | 1.080 / 1.141 / 1.122 / 1.252 | 1.000 | -0.040 / -0.034 / -0.031 | 1.100 / 0.416 / 0.231 |
  | 22 planes, as installed | 1.061 / 1.131 / 1.128 / 1.247 | 1.000 | -0.034 / -0.027 / -0.022 | 1.079 / 0.404 / 0.224 |

  The short one lifts 1 to 2 % more in rings 1 and 2, 0.5 % less in ring 3, and darkens just outside the outline a
  little more at its worst pixel (0.6 to 0.9 % of the local level). The noise gate holds smooth tiles at 1.000 in
  both. MEASURED. Not stronger than the long sibling beyond the size of these differences; whether that is
  "today's strength" is the owner's eye (ARGUED: within the null of lane step-thin, 1 to 4 %).
- **Crops** (native, 384 px each, one display transform; origins in the JSON beside each): A the 11-plane window as
  installed, B with the stand-in, C the 22-plane window as installed.
  - [1-weevil-detail.png](restore-short/pictures/1-weevil-detail.png): the place where B differs most from A.
  - [2-weevil-outline.png](restore-short/pictures/2-weevil-outline.png): around B's deepest darkening 1 to 3 px
    outside the subject.
  - [3-weevil-glint.png](restore-short/pictures/3-weevil-glint.png): the brightest glint.
  By eye B and C look alike in the scales and the glints; A is softer. No ring beside the glint or the edge in B
  that C lacks. ARGUED (inspection).

### Tests and checks (VERIFIED)

- `cargo test --locked -p strehl-cli --lib`: 664 passed, 13 failed (the known private-corpus set: gatefloor 2,
  m194f 5, m194g 6), 31 ignored; "Compiling strehl-cli". After a test-only edit, `-- short_rules ui_progress
  optical_restore`: 73 passed. New tests: `the_switches_are_off_unless_on_and_refuse_a_typo`,
  `a_skipped_error_prints_its_detail_and_carries_its_plain_words`, `the_plain_reason_follows_the_count_that_ended_it`,
  `the_stand_in_condition_is_the_long_paths`, `a_skipped_restoration_line_adds_plain_words_only_when_given`.
- `cargo test --locked -p strehl-ui --bins` (`LOCALAPPDATA` and `STREHL_CACHE_DIR` pointed at an empty scratch
  folder): 1 841 passed, 0 failed, 58 ignored; "Compiling strehl-ui". The new desktop test failed on the first run
  (the 160-character cut) and passes now.
- Clippy (`--all-targets --no-deps -D warnings`): `strehl-ui` exit 0; `strehl-cli` exit 101 on 33 findings, none in
  `optical-restore.rs`, `restore-short.rs` or `ui-progress.rs`, and none on the lines changed in `merge_cmd.rs`
  (its findings are at lines 2367, 3839 and 5140; the rest in `image_out.rs`, `gatefloor.rs`,
  `measured-assembly.rs`, other files and experiment sources), as on main.
- `cargo fmt --check`: `strehl-ui` clean; `strehl-cli` reports only files not touched and older places in
  `merge_cmd.rs`.

## 6. Labels

| Claim | Label |
| --- | --- |
| D1, D3: no tile planned (contrast too low over 140 units); P: depth map under its 2 % | MEASURED |
| Weevil window: 23 of 28 refused near clipping, 5 usable, no screened f/5.6 fit; long siblings on the unscreened fit | MEASURED |
| The 2026-12-09 build restores none of the four | MEASURED |
| The owner today reads "Not restored: <engine text cut at 160 characters>" | VERIFIED (code, logs, desktop test) |
| Span, then step, decides the tile plan; 20 planes is not the safe quantity | MEASURED (one beetle) / ARGUED (in general) |
| The plain line changes no master | MEASURED |
| Off is candidate 10 on the four masters, GPU and CPU (B7) | MEASURED |
| The stand-in restores the weevil window as its long siblings are, within 1 to 2 % (B2, B3) | MEASURED |
| No visible ring beside edges or glints | ARGUED (crops) |
| Plain line fit to ship on by default | ARGUED (the owner's choice) |

## 7. What is left

- **D1, D3 and P have no cure here.** With no tile the filter has nothing to be designed from. The cure is in the
  plan (span past the subject and a step small against the width), which the measured-step planner owns. Not built.
- **A short f/8 stack whose own few-tile fit stands** (the beetle every 3rd plane: 4 tiles, 0.404) is still
  unrestored with no screened fit near; making a fit from fewer tiles safe needs its own measurement round. Note the
  fit falls with the step (0.476, 0.408, 0.404 at steps 9, 18, 27), so a few-tile fit at a coarse step would
  sharpen harder than the owner's preferred strength.
- **Unverified:** the stand-in on a second subject or gear; f/8 stacks under the stand-in (an f/8 short stack whose
  own fit runs to the ceiling would take the nearest unscreened f/8 record within 16 000 units, which the screen
  was built to keep out; no such stack was tried); the plain line in a running desktop; the beetle at a full-span
  plan with the 0.6 margin.
- **An aside, not followed:** a render whose defaulted restoration fails is not the same picture as one with the
  restoration switched off (`fa1dd9e4` against `0aca035f` on the weevil window: rings 1.02 / 1.08 / 1.06 / 1.20 over
  the off render, nothing at the outline). Something besides the filter differs between those two paths.

## 8. Scratch

`C:\strehl-scratch\impl\restore-short\` held at most about 11 GB (arms copied one capture at a time). Kept for a
review to re-measure, 4.15 GB in all: the six masters (with their logs) `off-wK2w`, `cure-wK2w`, `nr-wK2w`,
`c10-wWw`, `nr-wWw`, `c10-wAll` under `out\`; the reference CLIs `strehl-c10.exe`, `strehl-1209.exe` and this
lane's `strehl-rs.exe` under `bin\`; the owner's store copy under `owner-store\`. Every capture arm and every other
render folder was deleted, and the worktree's `target` folder (6.5 GB) too, as the root asked.

Round 2: the six masters, `strehl-rs.exe` and `strehl-1209.exe` were deleted after the review re-measured them
(one `Remove-Item -LiteralPath` each). Left: `strehl-c10.exe`, this round's `strehl-rs2.exe`, the owner's store copy
and the round's logs (0.12 GB), kept for the second job.

## 9. Round 2: the review's rulings (2026-12-14)

Review: `reviews/restore-short.md` on `impl/review-short` 528c1c515. Rulings of the root: the plain line ships on by
default once true in every branch, with `off` giving today's text exactly; the stand-in stays off and is not offered.

### The plain line, on by default

`STREHL_RESTORE_SAY_WHY` is on unless set to `off` (`short_rules::say_why`); `off` gives candidate 10's log and
event. Declared in `scripts/check-defaults.py` (default on). Every branch that can skip a defaulted restoration, the
engine's own reason, and the sentence the owner reads after "Not restored: " (each ends "Fine detail is softer than
in a restored picture."; tested in `every_skipping_branch_gets_its_own_true_sentence`):

| Branch (code) | Engine reason | Plain sentence |
| --- | --- | --- |
| Activation blocker (`activate_if_requested`) | "colour carry is off ..." | the frames do not carry full colour from four shots, which the restoration needs |
| | "the output is not --demosaic" | the output is not a full-colour (demosaicked) picture, which the restoration needs |
| | "region repair is on" | region repair is on, and the two do not run together |
| | "STREHL_RESTORE is on" | the older gather restoration is on, and the two do not run together |
| | "temporal energy is on" | temporal energy is on, and the two do not run together |
| | any other | a setting of this render keeps it off (the render's log names it) |
| Depth failed (`abandon_depth`, three call sites) | "only N of M cells show a focus peak" | too little of the subject came into focus and went out of it again within the stack's planes to map its depth (1.7 % of the picture did; over 2 % is needed). ... More planes, running past the subject at both ends, may let it restore. |
| | "N placed frames; a depth map needs at least 7" | only N frames could be placed, and mapping the subject's depth needs at least 7 |
| | "the frame is too small for a depth map" | the picture is too small to map the subject's depth |
| | any other | the subject's depth could not be measured (the render's log has the engine's reason) |
| A half-stack folded no frames (`abandon_half`) | "a half-stack folded no frames ..." | the frames could not be split into the two halves the lens measurement compares |
| `restore()`, no tile planned | "0 usable in-focus tiles (0 planned, ...)" | no area of the subject came sharply into focus and went out of it again within the stack's planes, so the lens could not be measured. ... More planes, running past the subject at both ends, may let it restore. |
| `restore()`, tiles planned, none usable | "0 usable ... (P planned, R missing a reference frame, H near clipping)" | of P areas sharp enough to measure the lens, H were too bright (near clipping) [and R lacked the frames to measure them], leaving none of the 8 it needs, so the lens could not be measured |
| `restore()`, 1 to 7 usable, short path `off` | the same | of P areas ..., leaving U of the 8 it needs, and using a saved lens value for a short stack is switched off |
| Short path, no screened value within 1 000 units | "only U usable ..., and no stored fit can stand in: ..." | of P areas sharp enough to measure the lens, H were too bright (near clipping), leaving U of the 8 it needs, and no checked lens value is saved for this lens and aperture near this focus |
| Long path, fit cannot measure, no stored value within 16 000 units | "the diffraction cutoff is not measurable ..., and no stored fit can stand in" | the lens could not be measured on this stack, and no lens value is saved for this lens and aperture near this focus |
| Any other error of a defaulted restoration (`not_applied`) | the error's text | the restoration stopped on an engine error (the render's log has it) |

- The weevil's sentence now names its cause and is true about the store: "of 28 areas sharp enough to measure the
  lens, 23 were too bright (near clipping), leaving 5 of the 8 it needs, and no checked lens value is saved for this
  lens and aperture near this focus." The owner's f/5.6 value is saved but not checked (screened); "checked" is the
  word the short path's rule turns on. The counts come from the render (`short_rules::recount`); the cutoff choice
  alone does not know them.
- **No sentence is cut.** The engine writes up to 480 characters (`PLAIN_LIMIT`); the desktop decodes up to 480
  (`plain_words`; the engine's reason keeps its 160). The longest sentence the counts can make is under 400
  characters (tested). The desktop test feeds the engine's own token for the weevil, character for character as
  logged, and reads the whole sentence back.
- **Evidence** (build `strehl 0.1.0-alpha.6 (4b3b9bdf81e2-dirty)`, `strehl-rs2.exe` `1dd04d9dcf246453...`,
  "Compiling strehl-cli"; [queue4.sh](restore-short/scripts/queue4.sh), lines in
  [round2-lines.txt](restore-short/results/round2-lines.txt)). MEASURED:

  | Stack | Fold | Switch unset (on) | `off` |
  | --- | --- | --- | --- |
  | product, default | GPU | `dbbd6f27` | `dbbd6f27` |
  | product, `witness` | GPU | `8a3fde3a` | `8a3fde3a` |
  | E1 | GPU | `dcc1f031` | `dcc1f031` |
  | B7, seeded | GPU / CPU | `58876af3` | `58876af3` / `58876af3` |
  | P (depth failed) | GPU | `99695a36` | `99695a36` |
  | weevil 11-plane window | GPU | `fa1dd9e4` | `fa1dd9e4` |

  With `off`, P's and the weevil window's restoration lines (the "off for this render" or "NOT APPLIED" line and the
  `event=optical-restore` line) are equal byte for byte to candidate 10's renders of section 1 (`cmp`, exit 0). With
  the switch unset, the plain line appears as in the table above; the restored stacks print none.
- Tests: `cargo test --locked -p strehl-cli --lib` 665 passed, 13 failed (the known private-corpus set), 31
  ignored; `-- short_rules ui_progress optical_restore` 74 passed, "Compiling strehl-cli". `cargo test --locked -p
  strehl-ui --bins` (empty scratch `LOCALAPPDATA` and `STREHL_CACHE_DIR`) 1 841 passed. Clippy: `strehl-ui` exit 0;
  `strehl-cli` exit 101 on findings none of which is in the touched files or lines (merge_cmd.rs 2367, 3839, 5140;
  the rest elsewhere). `cargo fmt --check`: `strehl-ui` clean; `strehl-cli` only files and places not touched.
  VERIFIED.

### The stand-in: off, not offered

- Left behind its switch, default off. Its documentation line (`restore-short.rs`, and its `check-defaults.py`
  row) says it reads unscreened values and why that is unsafe. The review's planted case is a test,
  `the_stand_in_takes_a_planted_unscreened_value_unchecked`: with the owner's unscreened f/5.6 record (0.876 at
  22 667) and a planted unscreened 0.55 at 25 300, the stand-in's reader takes 0.55 and the screened reader takes
  neither. VERIFIED (test).
- **What the right cure would take (not done):**
  1. Render the owner's f/5.6 source stack, `D:\StrehlCaptures\stack-1796590004308-2293` (focus 22 667, 63 tiles,
     written 2026-12-06 by a build older than the screen), once with the installed build and the owner's own store.
     Its fit is then measured again and stored with a screen if it passes; the log says which. This writes the
     owner's store, so it is the owner's decision. Whether it passes is not known: its joint fit sat 0.004 under the
     long path's ceiling, and its red-over-green and effective tiles were never recorded. About two minutes of render.
  2. Even if it passes, it serves short f/5.6 stacks only within 1 000 units of 22 667. The weevil (25 357) is
     2 690 units away, and its own whole stack cannot be a source: its fit runs to the ceiling (0.900). The weevil
     would need either an f/5.6 stack near its focus whose fit measures (a calibration capture), or a measured case
     for a wider f/5.6 window: the cutoff moves 1.4 to 2.6 % per 1 000 units on this lens (restore-gear), about 4 to
     7 % over 2 700. ARGUED.

## Commits

- 33f27fe25: the cause record (sections 1 and 2) before anything was built.
- ccc6b8bc7: the code (both switches, the desktop's plain words, `check-defaults.py`).
- 4b3b9bdf8: this record, scripts, results and the three crops.
- Round 2: the wording, the default and the stand-in's test (code), then this section.

