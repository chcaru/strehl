# Lane closeup-cal (2026-12-17): the calibration at the close-up, and the plan's size

Branch `impl/closeup-cal` from main 740ddf815, worktree `C:\strehl-scratch\impl\wt\closeup-cal`. No rig use. Brief:
the root's message of 2026-12-17 (two gaps from rig night 9, [rig-night9.md](rig-night9.md)). Scripts and small
results in [closeup-cal/](closeup-cal/). Every check here is author-run; an independent review follows.

**After the review** ([closeup-cal-review.md](closeup-cal-review.md), "fit after the listed fixes"): sections 1 to
9 stand as the first round's record; where a later fix changed what they say, section 10 says so and wins.
**After rig day 10** (candidate 18 on the real lens): section 11 replaces section 10's N2 rule for the size
figure and answers the root's two questions; where it differs from sections 3, 4 and 10, section 11 wins.

## 1. Gap (a): why the calibration could not finish at the close-up

**The cause is in the desktop, not the host** (VERIFIED by reading the code; the host only moves the lens where it
is told, inside the ends it has met, `session.rs` `keep_inside`).

- The pass sweeps 33 positions over a window of 6,000 units centred on its seed (`capture-sweep.rs` `window`,
  `HALF_WINDOW = 3000`, clamped inside the lens's travel). When at least 3 % of the prominent tiles peak at a
  window end (`Peaks::off_end`), the pass moves the window **half its width once** that way and, if the moved
  sweep runs off an end too, fails with "still in focus at the sweep's ... end" (main 740ddf815,
  `capture-workspace.rs` lines 2069 to 2096, "Moved half its width that way, once (spec 4.1)"). VERIFIED.
- Night 9's three runs follow that rule exactly (DERIVED from `results/night9/d3log.txt`, the failures' words and
  `calibration-step.json`):
  - lens at 62,000: first window 57,487 to 63,487 (clamped at the travel's end; the moves to 59,174, 60,112,
    61,237 and 62,549 in `d3log.txt` lie on its grid). The subject ran off its **low** end (the part from 56,225
    to 57,487), so the window moved down 3,000 to **54,487 to 60,487**, and then ran off that window's **high**
    end. Failure at 60,487.
  - lens at 60,400: 57,400 to 63,400, then 54,400 to 60,400: failure at 60,400 (the record says so).
  - the whole-travel search (found 59,918): 56,918 to 62,918, then 53,918 to 59,918: failure at 59,918.
- So **60,487 is not a margin from the travel's end**: it is the first window's low end plus 3,000, and the first
  window's low end was 63,487 - 6,000 only because that window was clamped at the end. The window's last position
  equals the seed of the moved window plus 3,000 in every case. Nothing in the lens or the host stops at 60,487:
  the search itself went to 63,487 ("Moving to 63487", `d3log.txt` 02:29:42). Not a lens limit, so a code fix is
  right (the brief's stop condition does not apply).
- **Why both ends cannot fit one move** (ARGUED): the subject, as the live view reads it, spans more than half a
  window. A move of half the window trades the overrun at one end for an overrun at the other.
- **The far side was sharper than "60,153"** (DERIVED from `Peaks::off_end`): the failing sweep's kept peaks ended
  at 60,157 and its histogram has 0 tiles at 60,300 and 60,487 (`calibration-step.json`), yet the pass judged the
  subject off the high end. That takes at least 3 % of the prominent tiles, each with three such neighbours,
  peaking at the window's last position: detail sharp past about 60,400 that the window never reached. Whether
  that is the weevil or a defocused highlight is UNVERIFIED. The rig lane's "in focus 56,225 to 60,153" is the
  interior range of the failed sweeps, not the subject's near-focus end, so the tile (58,197 to 60,220) may have
  left out depth at that end too.

## 2. The fix of (a): the window grows instead of moving

Switch **`STREHL_SWEEP_EXTEND`**, **on** by default (a bug fix), `off` for the behaviour before (trimmed, any case);
read once when a pass starts (`Pass.extend`). Declared in `scripts/check-defaults.py` (control). Desktop only.

- On, after a sweep the pass reads **every sweep of this place together** (`sweep::union`, one frame a position).
  Each end is judged alone (`Peaks::off_ends`). A side the subject runs off is:
  - **cut by the lens** when the window reaches the end the host has met there (`lens_travel` near or far): the
    lens cannot focus past it, so nothing moves, the range stops there, and the end is named
    (`Facts.lens_cut`; the readout's In focus row ends ", cut off at the lens's end of travel"; the snapshot gains
    `lens_cut` `{low, high}` only then);
  - **swept further** otherwise: a window beside the swept one on the same spacing (`sweep::extension`: 32 more
    positions, the first next to the swept end, none past the lens's reach, its end itself where the spacing
    steps over it), at most `MAX_EXTENSIONS = 3` windows (24,000 units in all). Each sweep moves upward from below,
    as before.
  - With no room or windows left, the pass fails with the words of before.
- A side cut by the lens is **surveyed to the lens's end** (`start_survey`), so the survey's in-focus range and the
  fill's marks reach it (`measured_bounds` already takes the in-focus end where the survey reaches it).
- The plan's Depth line (`plan::lens_end_line`): when the survey is still in focus at the lens's end on every side
  it reaches, it says "Still in focus at the lens's end of travel, 63,487: the lens cannot focus past it, so the
  stack ends there and the subject is cut off." with **Use** setting the marks to that end; it no longer offers
  "Search further" past an end the lens cannot pass. Short of a lens end, the line of before.
- Generic: no constant of this lens. The ends come from what the host has learnt (`lens_travel`); a lens whose end
  is not yet known stops at it during the sweep, the host learns it, and the pass reads it so (tested).
- Unchanged: the first window, the whole-travel search, the W1 redirect, the "nothing found" path, the survey grid
  for an uncut range, and everything off.

**The off path is the code before, untouched.** `Pass::default()` has `extend: false`; only `start_pass` reads the
switch. With `extend` false the sweep's branch, the facts and the snapshot are as on main (the new key is absent),
`lens_cut` is never set, and the survey range and the plan line read as before. One snapshot key is added only when
a lens end is met. ARGUED from the diff and tested below.

## 3. Gap (b): why the plan's size read 38.6 GB for a stack that stored 29.8 GB

Two figures exist; the one the rig lane used was the **expected size** in the strip ("120 planes · 480 RAWs · 37 min
· 38.6 GB") and the step table (`capture-plan.rs` `step_row`, main line 488; `strip_summary`, line 703). VERIFIED by
reading the code and the drivers' logs (`closeup-cal/view_lines.py` over `results/night9/TILE.log`, `ARM.log`,
`H3.log`):

| What | Formula on main | Night 9's tile (120 planes, 960 RAWs, 29.83 GB stored) |
| --- | --- | --- |
| Expected size (strip, step table, review card) | the newest registered run's **mean** stored bytes per RAW x **planes x shots** | before the tile: 38.6 GB, i.e. 80.4 MB a RAW over 480 RAWs (DERIVED; 3.3 GB / 41 and 2.6 GB / 32 before the arm and H3 give the same 80 MB); after it: **14.9 GB** (31.07 MB x 480, the tile's own mean): **0.50 of stored** |
| Admission ("needs up to", the host's refusal) | 1.15 x the largest stored at the ISO for every RAW but the first group, that group at the camera's limit (160 MiB), plus 512 MiB | **44.22 GB** after the tile (the blocker in `TILE.log`), DERIVED exactly from 39,070,310 B, the tile's largest: **1.48 of stored** |

- **The expected size counts only the base groups' RAWs** (planes x shots = 480): the highlight ladder's 480 RAWs are
  left out. With the right per-RAW figure it reads half the stack. VERIFIED (code), MEASURED (14.9 GB after).
- **Its per-RAW figure is one run's mean, whatever that run was.** Before the tile it came from some older
  registered run of the test desktop's scratch registry at about 80 MB a RAW (which run is UNVERIFIED: that
  registry was deleted after the night). The two errors happened to net to 1.29 x on night 9.
- **Stored size per RAW by kind** (MEASURED by `closeup-cal/stored_sizes.py` from receipts paired with each journal's
  `capture_buffered` files, all pairs matched by original size; [stored-sizes.json](closeup-cal/stored-sizes.json)):

| Stack | Base frames | Highlight rungs | Mean all |
| --- | --- | --- | --- |
| Night 9 tile (four-shot) | 480 at 2.5 s: 37.98 MB (37.24 to 39.07) | 240 at 1/8 s: 26.37 MB; 240 at 1/80 s: 21.93 MB | 31.07 MB |
| Night 9 single-shot arm (2 stops more exposure) | 41 at 10 s: 46.63 MB | 21 at 0.5 s: 31.01 MB; 21 at 1/20 s: 24.09 MB | 36.98 MB |
| Night 7 `...18181422` | 244 at 5 s: 38.07 MB | 124 at 0.5 s: 29.19 MB | 35.08 MB |
| Night 7 `...22515933` | 244 at 5 s: 38.18 MB | 124 at 0.5 s: 29.20 MB | 35.15 MB |

- **Stored size depends on exposure** (MEASURED): each RAW holds about 125 MB before the archive; darker frames
  compress more, falling about 2.7 MB a stop over the first 3 to 4 stops below the base and flatter after. Base
  frames exposed as the owner exposes them store alike across subjects and shutters (38.0 MB at 2.5 s, 38.1 MB at
  5 s); the arm's base, 2 stops brighter, stores 46.6 MB.

## 4. The fix of (b): every RAW, each by its kind

Switch **`STREHL_PLAN_BYTES`**, **on** by default (a bug fix), `off` for the estimate before. Declared. Desktop only.

- `plan::stack_raws` counts the RAWs the host counts (`capacity::plan_frames` and the program's sentinel groups):
  base RAWs, and each rung's shutter and RAWs. The strip's "RAWs" shows them all (960 here, not 480).
- `plan::expected_stack_bytes` prices base RAWs at the newest run's size at its own base, and each rung at that run's
  size the same number of stops below its base (`stored_at_stops`: linear in stops between the shutters the run
  took, held at the first and last, never extrapolated darker; a darker RAW counted at the darkest measured only
  over-counts). The run's base is its longest shutter. Scaled as before for archive format 1 runs; uncompressed or
  unpaired runs give every RAW at the run's mean.
- The sizes by shutter come from **what the receiver and host already record** in the run folder: the receipts
  (`storage_bytes`) paired in order with the journal's `capture_buffered` files (`shutter_sizes`, checked by
  original byte count; any mismatch gives none). Read once per finished newest run of each camera, on the capture
  client's thread, and kept in its cache (`StoredRaws.by_shutter`, not in snapshots). Off, no journal is read.
- **No margin on the expected size.** It is an estimate ("about"); the host's admission keeps the worst case and the
  run's own check stops a run before the disk fills (`capacity.rs`). A margin on the expected figure would make it
  read high again.

**How it reads on the four stacks** (MEASURED, `closeup-cal/predict.py` over `stored-sizes.json`,
[predict.txt](closeup-cal/predict.txt); each target's own RAW mix priced from the source's sizes):

| Source -> target | Stored | By kind (new) | Mean of all RAWs | Before (base RAWs at the mean) |
| --- | --- | --- | --- | --- |
| tile -> tile | 29.83 | 29.83 (1.000) | 29.83 (1.000) | 14.91 (0.500) |
| night 7 -> tile | 29.83 | 32.29 (1.083) | 33.68 (1.129) | 16.84 (0.565) |
| tile -> night 7 | 12.91 | 12.87 (0.997) | 11.43 (0.886) | 7.58 (0.587) |
| night 7 -> night 7 (other) | 12.94 | 12.91 (0.998) | 12.91 (0.998) | 8.56 (0.662) |
| arm -> tile | 29.83 | 35.61 (1.194) | 35.50 (1.190) | 17.75 (0.595) |
| tile -> arm | 3.07 | 2.57 (0.838) | 2.58 (0.840) | 1.27 (0.415) |

The arm's base had 2 stops more exposure, set by hand; no rule that prices by stops below the base can see that. On
the three stacks exposed as the owner exposes, the new figure is within -0.3 % to +8.3 %; the +8 % is night 7
having no rung as dark as 1/80 s (held at its 0.5 s size).

The product's reader on the real tile (read only, the ignored test `the_night9_tile_reads_by_shutter` with
`CLOSEUP_RUN` set): three shutters, 960 RAWs, sizes equal to the script's, expected **29,825,917,920 B against
29,825,918,005 B stored**. MEASURED.

**Left as it is, for the root:** the admission ("needs up to", host side) still counts every RAW at 1.15 x the
largest, 1.48 x this stack. It is the figure that refuses a stack: with the owner's 55 GB free it admits about
149 planes of the tile's plan, where about 219 would fit by stored size with the 512 MiB headroom (DERIVED).
Counting rungs by kind there needs the receiver's history by shutter (a header from the host and a receiver
change: both payloads) or a lower factor; either changes a safety default, so it is a question, not done here.

## 5. Tests and checks

All commands from the worktree with `CARGO_BUILD_JOBS=4`, `CARGO_INCREMENTAL=0`, line-table debug info, target in
`C:\strehl-scratch\impl\closeup-cal\target`, NASM on PATH (`C:\strehl-scratch\impl\closeup-cal\cargo.ps1`).

**The failing inputs** (`crates/strehl-ui/src/capture-closeup-pass-tests.rs`). The pass runs through `poll_pass`
against a simulated lens and live view: each frame the host state carries the lens position, its known travel
(1,509 to 63,487) and a new 640 x 384 preview whose 32 px tiles are sharp near their own focus (a curve 400 units
wide, a weak texture elsewhere); the lens stops at its ends as the host does and learns an end when sent past it.
The subject: ten bands two tiles wide in focus from 56,225 to 60,149, two rows of ground, and a 16-tile patch
sharp at 60,600 (what the night's failure needs, section 1).

| Test | Off (before) | On |
| --- | --- | --- |
| `off_the_close_up_fails_as_on_the_rig` | lens 62,000: "still in focus at the sweep's far end, 60,487", Focus requests exactly the night's two windows (57,487 to 63,487, 54,487 to 60,487, each approached 128 below); lens 60,400: fails at 60,400 | |
| `off_the_band_alone_is_found` | without the patch the band is found (56,225 to 60,149) | |
| `on_the_close_up_finds_both_ends` | | from 62,000, 60,400 and the whole-travel search: Light reached, range 56,225 to 60,600 within 60 units, no end off, no lens end named, every request inside the travel |
| `past_the_lens_end_is_cut_there_and_said` (in focus 59,500 to 64,900) | "far end, 63,487: move the lens past it" | Light reached, `lens_cut` (None, 63,487), the row ends "63,487, cut off at the lens's end of travel", nothing past 63,487; the same with the far end not yet known to the host |
| `an_ordinary_subject_is_swept_the_same_on_and_off` (32,400 to 32,940) | | the same Focus requests on and off (window(32,700), approached from below), the same peaks and snapshot but for elapsed seconds, no extension |
| `a_subject_deeper_than_the_windows_allowed_still_fails` (20,000 to 59,984) | | three windows added, then the words of before |
| `an_extension_continues_the_grid_and_stops_at_the_lens` | | 32 positions on the 187.5 spacing, none past either end, the near end itself last |
| `the_plan_says_cut_off_at_the_lens_end` | | the cut-off line and Use (59,340, 63,487); short of the end, none |
| `the_expected_size_counts_every_raw_by_its_kind` | before: 480 RAWs, 14.92 GB (0.500 of stored) | 960 RAWs; own sizes within 0.1 % of stored; night 7's within +10 %; no ladder: base size only; no sizes: the mean for all |
| `stored_sizes_by_stops_interpolate_and_hold_at_the_ends` | | linear between, held at the darkest |
| `sizes_by_shutter_pair_receipts_with_the_journal` | | a run folder read; unfinished: none; a size or count mismatch: none |

The night 9 tile through the product's reader: `the_night9_tile_reads_by_shutter` (ignored by default; run with
`CLOSEUP_RUN` set to the tile's folder, read only): exit 0, the figures in section 4.

**Mutation check** (`closeup-cal/mutate.py`, [mutate.txt](closeup-cal/mutate.txt); each wrong fix applied alone, the
lane's tests run, the file written back byte for byte and checked): every one compiled and failed at least one test.

| Wrong fix | Tests that failed |
| --- | --- |
| M1 a lens end treated as open | `past_the_lens_end_is_cut_there_and_said` |
| M2 the latest sweep read alone (no union) | `on_the_close_up_finds_both_ends`, `past_the_lens_end...` |
| M3 no window may be added | `on_the_close_up_finds_both_ends` |
| M4 any off-end accepted as found | `on_the_close_up_finds_both_ends`, `a_subject_deeper...` |
| M5 highlight groups' RAWs not counted | `the_expected_size_counts_every_raw_by_its_kind` |
| M6 every RAW at the run's mean | `the_expected_size_counts_every_raw_by_its_kind` (night 7's 1.129 is over 1.10) |
| M7 sizes extrapolated past the darkest | `stored_sizes_by_stops...`, `the_expected_size...` |
| M8 receipts paired without the size check | `sizes_by_shutter_pair_receipts_with_the_journal` |

**Suites** (logs in the scratch folder, deleted at the end; the lines below copied from them). Each run showed
"Compiling strehl-ui" first.

| Command | Exit | Result |
| --- | --- | --- |
| `cargo test --locked -p strehl-ui closeup_pass_tests` | 0 | 11 passed, 1 ignored |
| `cargo test --locked -p strehl-ui` | 0 | 1956 passed, 0 failed, 63 ignored |
| `cargo test --locked -p strehl-ui --features multi-stack` | 0 | 1962 passed, 0 failed, 63 ignored |
| `cargo test --locked -p strehl-ui` with `STREHL_SWEEP_EXTEND=off STREHL_PLAN_BYTES=off` | 101 | 1954 passed, 2 failed: `frame_trace::...writes_once` (a known wall-clock test, small fault 5) and `workspace_history::evidence_tests::a_run_reopens_with_its_stack_maps...` ("The saved TIFF is missing" in its temp folder) |
| the same two alone, switches off | 0 | 2 passed |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | 0 | clean (a first run found two `bool::then` closures in the new tests; fixed) |
| the same with `--features multi-stack` | 0 | clean |
| `cargo fmt -p strehl-ui -- --check` | 0 | clean |
| `python scripts/check-defaults.py` | 1 | as on main: 14 undeclared, all older; this lane's two declared (control); found 363 against main's 361 |

The off suite is main's own tests with both switches off: every test that reads the plan's line, the step table,
the summary or the pass reads as before (ARGUED: the off paths are main's code).

## 6. Desktop

**Not exercised in the real desktop; left to the review.** What changed shows only with a live host: a pass's
sweeps need a camera's live view moving with the lens, and the plan's size changes only for a plan with highlight
groups and a finished run beside it. No `--capture-fixture` holds either (the fixtures' plans have no highlight
groups and their stored run has no sizes by shutter, so they draw as before: ARGUED from `capture-fixture.rs`). The
host's simulator (`strehl-capture-headless --demo`) could draw a ladder plan's strip, but a test desktop connected to
any host can reach the hold programs, and I could not make that safe enough here without the guarded launcher's
rig set-up; so I did not start one. The tests drive the product's own `poll_pass` with the host's state and live
frames, and read the plan views' functions, which is as far as this lane goes.

## 7. What a rig check must show (for the root; not run)

Only the real lens and live view can show that the close-up's ends come out inside the travel. PC payload only (a
test desktop built from this branch through the guarded launcher; the Pi as installed). The calibration takes the
Heating hold as a stand, as on night 9. About 60 minutes with the stand, the light's 150 s and one full pass.

1. **Setup.** The weevil (or any subject) at the lens's closest focus, framed as night 9. Record the lens position
   as found, the plan, the exposure; light on.
2. **Off control** (`STREHL_SWEEP_EXTEND=off`, one run, lens at 62,000): "still in focus at the sweep's far end,
   60,487". **Pass line:** the failure reproduces (the control shows the input still fails without the fix).
3. **On, three starts** (lens at 62,000; lens at 60,400; "Search the whole travel"), each stopped once the pass
   leaves the sweep (stage `light`). **Pass line:** every run leaves the sweep with no failure; `sweep.range`
   reaches below 56,400 and above the old failure's 60,157; `sweep.window` lies inside 1,509 to 63,487; at most
   four windows (the sweep's `positions` at most 33 + 3 x 32); the range's high end and the readout said. Note
   where the high end lies: past 60,400 means night 9's tile left that depth out too.
4. **One full pass on** (from the lens at 62,000) through survey and compare. **Pass line:** "Calibrated"; the In
   focus row matches step 3's range within a sharp width or two; Accept sets Start and End around it. Then the plan's
   strip: RAWs count the highlight groups (8 a plane for the four-shot two-rung ladder every second plane); after a
   short stack of 8 planes with the owner's ladder, its expected GB (the strip, from the run before) within 10 % of
   what the run stores (`transfer-receipts.jsonl`), and a second short stack's estimate from the first within 3 %.
5. **Optional, the lens's end:** only if a subject can be framed still sharp at 63,487. **Pass line:** the readout
   names "cut off at the lens's end of travel, 63,487", the Depth line says the subject is cut off and Use sets End
   63,487; no request past 63,487.

**Restore:** the owner's plan, exposure and lens position as found; the test desktop closed; the Heating hold
released and Heat 21 read back; plugs as found; the short stacks moved off D:.

## 8. New switches, fields and functions (all in `crates/strehl-ui`)

- Switches: `STREHL_SWEEP_EXTEND` (`sweep::EXTEND_ENV`, `extend_on`, `extend_off`), `STREHL_PLAN_BYTES`
  (`capture_client::PLAN_BYTES_ENV`, `plan_bytes_on`, `plan_bytes_off`); both on unless `off`.
- `capture-sweep.rs`: `Peaks::off_ends`, `MAX_EXTENSIONS`, `extension`, `union`, `Next`, `next_extending`.
- `capture-measure.rs`: `Pass.extend`, `Pass.swept`, `Pass.extended`, `Pass.swept_since`; `Facts.lens_cut`; the
  snapshot's `capture.tools.calibration.pass.lens_cut` (`{low, high}`, present only when a lens end was met).
- `capture-plan.rs`: `stack_raws`, `stack_raw_count`, `stored_at_stops`, `expected_stack_bytes`, `lens_end_line`.
- `capture-client.rs`: `StoredRaws.by_shutter` (not serialised), `ShutterStored`, `stored_by_shutter`,
  `shutter_sizes`.
- No saved state and no file format changes.

## 9. Payloads, risks and what is not checked

- **PC payload only.** The diff touches `crates/strehl-ui` and `scripts/check-defaults.py`; `strehl-capture` and the
  host are unchanged, so the Pi needs nothing (DERIVED from the diff).
- **Risk: a descending plan to the lens's end.** Use sets End to the lens's end. A plan captured from high to low
  starting at that end would have its approach start past the end, which the host refuses ("The approach to ...
  would start at ..., past the lens's end"; `session.rs` `within_travel`). The owner's plans run upward, where the
  approach is below Start. Not changed here.
- **Risk: more sweeping time** when the subject is deep: each added window is one more sweep (night 9's took 40 s),
  at most three. ARGUED.
- **Not checked:** the real lens and live view (only the rig shows whether the close-up's ends come out as the
  simulation's, and what sat past 60,400 on night 9); the full pass after the sweep (test pair, survey, compare)
  with a cut side, beyond the survey range and the plan line in unit tests; rule 51 smoothness and timings (no
  timings in this lane; the new work is a few hundred frames' arithmetic once per sweep on the UI thread, and one
  journal read per finished run on the client's thread: ARGUED small); the admission (host) figure, left as is.

## 10. After the review (2026-12-17, second round)

The review's branch (`impl/review-closeup-cal` dd0d4af26) is merged (e56838766), so its record, stand-in host and
traces are here. Its failing inputs are now product tests, `crates/strehl-ui/src/capture-closeup-review-tests.rs`,
with the architect's rulings as their expectations; the lane's own tests are amended where a ruling changed them.

### What changed (each labelled by the review's finding)

- **F1, a lens end named for detail that is not the subject** (`capture-sweep.rs` `next_extending`, `end_reach`).
  A side whose window stands at a lens end is still not swept further, but the end is named (`lens_cut`), surveyed
  to and offered through Use only when the kept range itself reaches within two sweep spacings (375 units) of it.
  Otherwise the range is the kept range, as on main, with no words about an end. The 3 % share of end-peaking
  tiles still decides whether a window is added; it no longer decides the range's end.
- **F2, a recorded end taken for the lens's end** (`next_extending`'s `met`; `Sweep.met`, set where a sweep asked
  past an end and the lens stood there; `Pass.met`; `LensEnd { at, met }`). An end is "met" only when a sweep of
  this pass asked past it and the lens stood at it; every other end is the host's recorded one, which may be a
  stall. Words: readout "to the lens's recorded end of travel" (met: "cut off at the lens's end of travel"); Depth
  line "Still in focus at the lens's recorded end, X: the plan stops there. If the lens can focus further, move it
  past that end and calibrate again." (met: "... end of travel, X, met in this calibration: the lens cannot focus
  past it, so the stack ends there and the subject is cut off."). Use still sets the end as the limit, so the plan
  stays usable. On the owner's rig, whose ends are on record from `lens-travel.json`, the windows never ask past a
  known end, so the recorded wording is the one the owner will see there (ARGUED from `window`, `extension` and
  the host's `keep_inside`); "met" comes only from an end learnt during the sweep.
- **F3, the near end** (fixed, not fenced). `measure::survey_reach`: with the switch on, the survey's lowest
  position is held the plan's approach (128) inside the near end, so its upward approach starts inside the travel.
  `plan::startable`: the starting mark (an upward plan's Start, a downward plan's Start at the far end) is held the
  approach inside the lens end on its side; used by the Depth line's Use and, through
  `CaptureWorkspace::fence_bounds`, by the pass's fill and "Use the calibrated values" when a lens end was named.
  The line then adds "The starting mark is held 128 units inside it, where the lens can approach from." Checked
  against the host's travel check (`within_travel`, mirrored with `LensTravel::outside` in the tests). Not fenced:
  the measured-step offer's own Use (`capture-step-offer.rs`, an option off by default), and the review card's
  comparison, which on a downward plan cut at the far end would still name the bounds as differing by 128 units.
- **N1** (`next_extending`): after three added windows, "The subject is deeper than the calibration can follow:
  still in focus at the sweep's far end, X, after 3 added windows. Mark Start and End by hand". With no room left
  inside the lens's reach before the cap, the words of before.
- **N2** (`capture-client.rs` `stored_by_model`, `SIZE_RUNS = 8`, `StoredRaws.earlier`; `capture-plan.rs`
  `expected_stack_bytes`, `stops_span`, `STOPS_NEAR = 0.5`). Sizes by shutter are read once for each camera's
  newest finished stacks (at most eight with sizes); test shots and surveys give none (`shutter_sizes` reads the
  manifest's `capture_kind`). Base frames are priced from the newest stack with sizes; each rung from the newest
  stack whose shutters reach within half a stop of its exposure below the base, else from the newest stack with
  any rung held at its darkest, else at the base size. Each rule reads high rather than low where no stack stored
  the exposure, since stored size falls with exposure. Expected error (the review's out-of-sample figures,
  MEASURED there): -0.5 % to +8.3 % from a stack exposed as the owner exposes; -16 % to +21 % where the source's
  base was exposed differently by hand; a newest run with no rungs and no earlier stack with any, +22 % (DERIVED,
  `each_exposure_is_priced_from_the_newest_stack_that_stored_it`).
- **N3, the pairing key**: not strengthened; the limit recorded. The receipts carry the frame name, sizes, a hash
  and the save time; the journal's `capture_buffered` files carry the camera's names, the Pi's paths, group and
  member and sizes. No key is shared but the order and the original size. The save time was tried: on the tile and
  on night 7 a RAW was saved up to 8.2 s and 15.5 s *before* its group's `capture_buffered` line (the transfer runs
  while the group is still being taken), so it cannot order groups (MEASURED, read only:
  [after-review/timecheck.py](closeup-cal/after-review/timecheck.py), [timecheck.txt](closeup-cal/after-review/timecheck.txt)). Two neighbouring groups swapped with equal sizes would pass; the price then moves by the size
  difference of those groups only.
- **N4** (`Peaks::histogram`): over a grown window the bars keep one sweep spacing (187.5 units; 65 bars over the
  12,000 units of night 9's input); one window keeps its 33 bars, so the off path is unchanged.
- **F4, the words**: `docs/desktop-control.md` (the `calibrate` sweep, the expected size, `kept_by_position`,
  `lens_cut`), `docs/native-capture.md` (the expected size and its error), `crates/strehl-ui/README.md` "Disk
  space", and the calibration spec's 4.1 (an amendment under the old rule, which stays as the `off` behaviour).
  Headings and anchors unchanged.
- **A trap, recorded (on main too)**: the offscreen Capture screenshot is "ready" before the first stored-run read
  (the client reads stored runs every 5 s), so a first shot can show the worst case in the disk column (the review
  saw 161.7 GB on and 81.1 GB off). Hold the live view back a few seconds, as the review's stand-in does, or take
  the figure from `plan-view` in a running session. Not fixed.

### The review's failing inputs, before and after

`capture-closeup-review-tests.rs` is written to compile on the code before these fixes too. Run there (a hand-made
worktree at e56838766 with the file wired in, its own target; both deleted after): 3 passed, **3 failed**, exit 101
([after-review/review-tests-before-fix.txt](closeup-cal/after-review/review-tests-before-fix.txt)). After the
fixes: 6 passed.

| Test (finding) | Before the fix | After |
| --- | --- | --- |
| `review_detail_past_the_lens_end_beside_a_subject_that_fits` (F1) | `lens_cut {"high":63487}`, row "... cut off at the lens's end of travel" | no `lens_cut`; row "56,240 - 60,175", the kept range, as main |
| `review_a_stale_far_end_is_taken_for_the_lens_end` (F2) | "56,243 - 60,000, cut off at the lens's end of travel" | "56,243 - 60,000, to the lens's recorded end of travel" (off and main: "move the lens past it") |
| `review_cut_at_the_near_end` (F3) | survey from 1,509: "The approach to 1509 would start at 1381, past the lens's near end (1509)" | the survey from 1,637; the travel check accepts every position and the approach |
| `review_ordinary...`, `review_one_move...`, `review_both_sides_grow` | pass | pass |

New lane tests: `the_use_marks_are_ones_the_host_accepts` (F3: Use (1,637, 4,450) at the near end; a downward plan
cut at the far end gets Start 63,359; `survey_reach` off returns the travel as before);
`each_exposure_is_priced_from_the_newest_stack_that_stored_it` (N2). Amended: `past_the_lens_end_is_cut_there_and_said`
(bands from 59,700 so the last kept band, 63,300, lies within 375 of the end; recorded wording with the end known,
"cut off" only when the sweep met the end), `the_plan_says_cut_off_at_the_lens_end` (both wordings; no end from the
sweep gives the line of before), `a_subject_deeper_than_the_windows_allowed_still_fails` (N1's words),
`on_the_close_up_finds_both_ends` (N4's bars), `sizes_by_shutter_pair_receipts_with_the_journal` (a survey gives none).

### Off is main; on is main for ordinary subjects (the four traces and the 23,850 to 25,206 subject)

`REVIEW_OUT` traces from the review tests on this build ([after-review/traces/](closeup-cal/after-review/traces/)),
compared line by line with the review's `*-main.txt` traces of main 740ddf815
([closeup-cal-review/results/traces/](closeup-cal-review/results/traces/)). MEASURED:

| Case | Off against main | On against off | Focus requests on / off / main |
| --- | --- | --- | --- |
| ordinary seed (23,850 to 25,206, from the marks' middle) | identical | identical | 34 / 34 / 34 |
| ordinary search (the same subject, whole-travel search) | identical | identical | 88 / 88 / 88 |
| one move (20,000 to 23,400 seeded at 25,000) | identical | differs by design (one window added, same range within 60) | 67 / 68 / 68 |
| past end (finding 1's input) | identical | differs by design (window grown down; same kept range, no end named) | 67 / 68 / 68 |

The simulated host now keeps a move at a recorded end from inside it (`LensTravel::keep_inside`) and widens an end
the lens lands beyond; for every case above no request crosses an end, so the traces are as the review's rig gave.

### The real desktop on scratch, against the review's stand-in host

`drive.py` and `fakehost.py` from the review (a `stale` scenario added to `fakehost.py`: the band, lens at 59,000,
far end recorded at 60,000, real end 63,487, moves kept at the recorded end from inside it). The test desktop was
this branch's debug build (built before the last clippy fix, `for folder in &runs`, which changes no behaviour, and
the tests' bar tolerance) copied to `C:\strehl-scratch\impl\closeup-cal\desk\bin\Strehl.exe`, started only through
`rig-night/launch.py` (scratch settings, receiver config, library and `LOCALAPPDATA`; `scratchguard.py` checks);
never the installed Strehl, never the real host. `calibrate` through the control helper; the stand-in refuses every
capture, so each pass stops at the test pair. Records in [after-review/desktop/](closeup-cal/after-review/desktop/),
summary [after-review/desktop-summary.txt](closeup-cal/after-review/desktop-summary.txt). MEASURED:

| Run | Pass | `lens_cut` | Readout's In focus row (`plan-view`) | Host requests |
| --- | --- | --- | --- | --- |
| F1 input, on | test pair next; window 51,487 to 63,487, 65 bars | absent | 56,240 - 60,175 | 67 focus, 1 pixel_shift |
| F1 input, off | test pair next; window 54,487 to 60,487 | absent | 56,239 - 60,176 | 68 focus, 1 pixel_shift |
| F2 input (`stale`), on | test pair next; window 54,000 to 60,000 | high {at 60,000, met false} | 56,243 - 60,000, to the lens's recorded end of travel | 34 focus, 1 pixel_shift |
| F2 input, off | failed: "The subject is still in focus at the sweep's far end, 60,000: move the lens past it and calibrate again" | absent | 56,243 - 59,746 | 68 focus |
| night 9's input, on | test pair next; 65 bars | absent | 56,240 - 60,633 | 67 focus, 1 pixel_shift |

No sweep asked for a capture: every request before the test pair was a focus move (no shutter spent, VERIFIED from
the stand-in's request log). Not shown on the desktop: the Depth line (it follows the survey, which the stand-in
cannot take) and the near end (F3), which the unit tests cover against the host's travel check. No screenshot: the
words above come from the running session's `plan-view`; an offscreen shot is a fresh process and cannot run a pass.

### Rig run sheet (the review's six steps as the base; PC payload only; not run)

1. **Set-up** as before: the close-up framed, the lens position, plan and exposure recorded; record
   `lens_travel` from the host's state (and whether both ends are on record).
2. **Off control** (`STREHL_SWEEP_EXTEND=off`) from 62,000. Pass: night 9's words at 60,487.
3. **On**, from 62,000, from 60,400 and from the whole-travel search. Pass: no failure; at most 33 + 3 x 32
   positions; `lens_cut` absent (the weevil does not reach the lens's end); the range's low end within a sharp
   width or two of 56,225. Then move the lens to the range's high end and take a live-view screenshot: the sharp
   detail there must be the weevil (if it is a pin, glint or fibre, say so: the range then includes it).
4. **One full pass on** from 62,000 through survey and compare. Pass: "Calibrated"; In focus within two sharp
   widths of step 3; Accept sets Start and End around it, and the host accepts Start (no travel refusal).
5. **Size**: before the first short stack, note which run `capture.stored_raws` names (a stack, not a survey or a
   test pair). Pass: the strip counts 8 RAWs a plane on ladder planes; the second 8-plane stack's estimate within
   3 % of what it stores; the first's within 10 % only if its source was a stack at the same base exposure, and
   never low where its rungs came from no stored exposure.
6. **Restore**: plan, exposure and lens as found; test desktop closed; Heating hold released and Heat 21 read
   back; the camera's plug cut (never left on); short stacks moved off D:. Optional, only with a subject really
   sharp at 63,487: the readout says "to the lens's recorded end of travel" (the end is on record), the Depth line
   keeps the advice to move past it, and Use's End is 63,487.

About 60 minutes with the hold, as before.

### Checks of this round

Same environment as section 5 (`cargo.ps1`, 4 jobs, target in scratch). Each cargo run below showed "Compiling
strehl-ui" first. MEASURED:

| Command | Exit | Result |
| --- | --- | --- |
| `cargo fmt -p strehl-ui -- --check` | 0 | clean |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | 0 | clean (a first run found an `iter().cloned()` in `stored_by_model`; fixed) |
| the same with `--features multi-stack` | 0 | clean |
| `cargo test --locked -p strehl-ui` | 0 | 1964 passed, 0 failed, 63 ignored |
| `cargo test --locked -p strehl-ui --features multi-stack` | 0 | 1970 passed, 0 failed, 63 ignored |
| `cargo test --locked -p strehl-ui`, `STREHL_SWEEP_EXTEND=off STREHL_PLAN_BYTES=off` | 0 | 1964 passed, 0 failed |
| `cargo test --locked -p strehl-ui closeup_review_tests` with `REVIEW_OUT` (the traces) | 0 | 6 passed |
| the review tests on the code before the fixes (e56838766) | 101 | 3 passed, 3 failed (F1, F2, F3) |
| `python scripts/check-defaults.py` | 1 | as on main: 14 undeclared, all older; 363 found; no new switch |
| `mutate.py` (15 wrong fixes, the first eight as before with two snippets updated) | 0 | every one compiled and failed at least one test ([mutate.txt](closeup-cal/mutate.txt)) |

The mutations added for this round: M9 (F1, the reach test removed: fails the review's F1 test), M10 (F2, a recorded
end worded as certain), M11 (F2, a recorded end taken as met), M12 (F3, the survey from the near end), M13 (F3, Use's
Start at the near end), M14 (N1, no cap on windows), M15 (N2, rungs from the newest run only).

New names (all `crates/strehl-ui`): `sweep::LensEnd { at, met }`, `sweep::spacing`, `sweep::end_reach`,
`Sweep.met`, `Pass.met`, `PassView.lens_cut`, `measure::survey_reach`, `measure::lens_end_words`,
`plan::startable`, `plan::stops_span`, `plan::STOPS_NEAR`, `CaptureWorkspace::fence_bounds`,
`capture_client::SIZE_RUNS`, `StoredRaws.earlier` (not serialised). `next_extending` takes the met ends; `Facts.lens_cut`
holds `LensEnd`s; `lens_end_line` takes the pass's `lens_cut`. The snapshot's `lens_cut` sides are now `{at, met}`
objects (the key is still absent when no end is named). No switch, saved state or file format added.

### What is still not checked

- The real lens and live view (steps 3 to 5 above); what sat past 60,400 on night 9.
- A "met" end on the rig: with both ends on record it cannot occur there (the windows stay inside them), so only
  the recorded wording is reachable on the owner's rig (ARGUED).
- The Depth line and Use in the real desktop (no survey against the stand-in); covered by unit tests only.
- The measured-step offer's Use with a lens end (off by default), and the review card on a downward plan cut at
  the far end (section 10, F3).
- Rule 51 smoothness and timings (none allowed here); N2 adds one journal read per finished stack, at most eight
  per camera, once, on the client's thread (ARGUED small).

## 11. After rig day 10 (2026-12-17, third round)

Rig day 10 ran candidate 18 (9fd9f93df) on the real lens (`rig-day10.md` on the rig agent's branch, its
record, MEASURED there, unreviewed). The sweep fix held; the size figure did not; two questions were
asked. Scripts and results of this round: [closeup-cal/day10/](closeup-cal/day10/). Nothing was sent to the real
host, receiver or rig; the owner's registry and `D:\StrehlCaptures` were read only (names, sizes and the small
record files of each run: manifest, receipts, journal, result; never a RAW).

### Why the figures were wrong

| Figure (rig) | Cause | Label |
| --- | --- | --- |
| 235.6 GB for Accept's plan (strip, after a restart) | c18 priced the base RAWs from the newest registered run with sizes, `stack-1796854665711-8919`: an **ISO 800** stack whose base frames (1.6 s) store 99.2 MB, its 0.4 s frames 86.5 MB, its 1/40 s frames 55.3 MB; the rungs from older stacks (the 6-stop rung from an ISO 3200 stack). The plan is ISO 100. Its "80 MB a RAW" is its true mean: its 192 `.straw` files hold 15,420,423,542 B, as its receipts say; noise at ISO 800 compresses poorly. Not a unit error. | MEASURED (its journal and files, `day10/eligible.txt`, `registry-scan.json`); reproduced exactly on scratch (below) |
| 472.5 GB (the Depth table, before the restart; 1597.7, 1141.8, 800.1, 502.0, 472.5 for steps 5, 7, 10, 16, 17) | Not 4 x 42. Every row equals the camera's worst case, every RAW at 160 MiB + 64 KiB plus 512 MiB (`worst_bytes`), to the digit. c18's step row fell back to it whenever its expected figure was unavailable: no camera model, no stored run of the camera, or the receiver's status not `ok`. | DERIVED (all five rows); reproduced exactly with the receiver's status refused (below); which of the three held on the rig is UNVERIFIED (no record of the receiver's status at that moment; the proof plane `stack-1797538955092`, a test run, is deleted) |
| 5.2 GB before block B's first stack (8 planes, 2.5 s, 1/8 + 1/80) | The same ISO 800 stack. The stack stored **1.942 GB** (B2: 1.992 GB). | MEASURED (`day10/blockb-stored.json`, read only from `caps\day10`) |
| Expected above "needs up to" (235.6 > 147.8; 5.2 > 4.3; the owner's plan 110.4 > 72.6) | Nothing held the expected figure under the host's bound; the bound uses the receiver's own history at the plan's ISO (1.15 x its largest, 45.3 MB: `receiver.stored-sizes.json`), the figure did not. The host's figure was the right one. | MEASURED |
| A change across a restart | The newest registered run of the camera of any kind (here the proof plane, deleted after its check) decided `stored_raws`, and c18's scale. | ARGUED from the code and the rig's two readings |

Failing inputs, on scratch (the c18 desktop built from 9fd9f93df, `Strehl.exe` `3000709A…FB92`, against the review's
stand-in host with the plans added, and a scratch copy of the real registry's records, 156 runs, 39 MB; the host's
admission figures computed as the host computes them from the owner's receiver history; `day10/desktop/`):
- Accept's plan: "351 planes · 2812 RAWs · 251 min · **235.6 GB**" beside "needs up to 147.8 GB". MEASURED.
- The same with the receiver's status refused (503, as the real receiver answers when its folder or free space
  cannot be read): "… · **472.5 GB**". MEASURED.
- Block B's plan: "8 planes · 64 RAWs · 2 min · **5.2 GB**" beside "needs up to 4.3 GB · 52 MB a RAW". MEASURED.

### The rule now (`STREHL_PLAN_BYTES` on; off unchanged)

- **R1, the sample** (`capture_client::size_sample`): a finished capture stack: `result.json` written, the
  manifest's `capture_kind` `plan` (a test shot, a proof plane, a survey, an aperture arm (`positions`) and a run of
  a host too old to say are never samples), at least 8 RAWs, every RAW at one ISO, receipts pairing with the journal.
  The figure is priced from the **newest sample of the camera at the plan's ISO** (`Snapshot::samples`, listed in
  the snapshot as `size_samples`). Why the newest and not a median of several: a backtest over the owner's 13 ISO
  100 stacks, each priced from the stacks before it ([day10/backtest.txt](closeup-cal/day10/backtest.txt)): the
  newest gives a median error of 10 % (range -43 % to +73 %), a median of five or nine 30 % (range -36 % to +69 %).
- **R2, the bytes**: each RAW's `storage_bytes` from its receipt, paired with the journal's file of the same order
  and original size (VERIFIED by the reader test on night 9's tile: 29,825,917,920 B priced against 29,825,918,005 B
  stored).
- **R3, an exposure never stored**: priced from the same sample, at its nearest stored exposure (its darkest; a
  darker RAW stores smaller, so this reads high) **plus 5 %** (`UNSTORED_MARGIN`), never from an older run.
- **R4**: the figure depends on the registry only (the newest sample by last activity; each run read once and
  cached); three fresh desktops on the same registry read 131.8 GB each (MEASURED, `new-accept-on*.json`).
- **R5**: never above the host's own bound for the same RAWs (`plan::host_bound`, the host's
  `capacity::required_in_flight` over its reported `storage_frame_bytes`). Where they would disagree, the expected
  figure is the wrong one: the host's bound is the receiver's own history at this ISO.
- **R6**: one function, `plan::expected_stack_bytes`, gives the Depth table's DISK column (`step_rows` ->
  `step_row`), the strip (`strip_summary`, the current row) and the review card's plan line. The footer's disk row
  (`footer_lines`, the pre-flight's "needs up to … · 52 MB a RAW") is the host's upper bound and says so. With no
  sample at the plan's ISO, or no ready receiver, no expected figure is shown (the strip leaves out its GB, the table
  shows a dash): **never the camera's worst case** as an expected figure.
- **R7**: off, main's path unchanged (MEASURED: off reads "351 planes · 1404 RAWs · 251 min · 112.8 GB", the rig's
  off figure; the stored runs are read on the client thread exactly as main does).
- The registry is read on a thread of its own when the switch is on (question 1).

### Before and after

| Plan | Truth | c18 | Now | Host "needs up to" |
| --- | --- | --- | --- | --- |
| (b) Accept's: 56,169 to 62,109, step 17, 351 planes, 2,812 RAWs, 8 s with 1.3 s and 1/8 s rungs | 92.1 GB priced from night 9's tile by stops (base 38.0 MB): DERIVED | 235.6 GB (2.56 x) | **131.8 GB (+43 %)** | 147.8 GB |
| (a) the owner's: 23,850 to 25,206, step 8, 171 planes, 1,372 RAWs, 1 s with 1/20 s and 1/200 s rungs | 42.7 to 45.2 GB (night 7's F1 and F2: base 38.1 MB; rungs between 21.9 and 29.2 MB): DERIVED | 110.4 GB (2.4 to 2.6 x) | **60.7 GB (+34 to +42 %)** | 72.6 GB |
| Block B: 8 planes, 64 RAWs, 2.5 s with 1/8 s and 1/80 s | 1.942 GB stored: MEASURED | 5.2 GB (2.68 x) | **2.8 GB (+44 %)** | 4.3 GB |
| Block B's second stack, once the first is a sample | 1.992 GB stored: MEASURED | | 1.942 GB (-2.5 %): DERIVED | |
| Accept's plan, receiver status refused | | 472.5 GB | **none shown** | 147.8 GB |

"Now" is MEASURED from the new desktop's own strip on the scratch registry (`day10/desktop-summary.txt`). The
newest ISO 100 sample in the owner's registry today is `stack-1796815577662-6379`, whose base frames (0.5 s) store
61.3 MB: a different, brighter subject. **The error left is the subject, not the rule**: the owner's ISO 100 stacks
store their base frames at 29 to 62 MB a RAW (MEASURED, `day10/eligible.txt`), and night 9's and day 10's stacks,
whose 38 MB frames would have priced the close-up within 3 %, were moved off D: and so off the registry. A rule that
reads high on a new subject and close on the next stack of the same one is what these records allow.

**Proposed, not built:** price the first stack of a new subject from the calibration's own survey (the same
subject, the same ISO, its exposures known), recording its RAWs' stored sizes by shutter before the pass deletes
them. That would remove most of the error left; it is a change to what a calibration keeps, so it is the root's
call.

### Question 1: the hold request at 12:03:30

**Which thread answers, and the time limit** (VERIFIED from the code). The host puts a request for the desktop in its
state (`hold.rs` `desktop_send`) and waits for the reply up to the hold's `timeout_s` x 2 + 15 s (`desktop_call`).
The desktop's holds agent runs on its own thread (`hold-desktop.rs` `run`), but it learns of requests only from the
states the capture client thread passes it after each `/api/state` read (`capture-client.rs`, `holds.observe`). So
anything that stalls the client thread delays the answer. c18 read the registry (with its new journal reads) on
that thread every 5 s.

**What a grown sweep asks at its seam**: nothing. An added window is a new `Sweep` that sends focus moves only
(`capture-sweep.rs` `Sweep::poll`); no hold command is sent anywhere in the sweep's code. VERIFIED by the code and
by the lane's test `on_the_close_up_finds_both_ends`, now asserting that across the seams of every grown sweep the
pass sends the host nothing but focus moves.

**The calibration's hold rule (main's, unchanged)**: a pass takes the heating as a stand at its start
(`start_pass` -> `stand_for_calibration` -> `HoldStand`), for plain `calibrate` and for the search alike, and keeps
it through the review. The rig's reading "plain calibrate takes it at its test stage" does not fit its own log:
A3b started 12:04:12 and held at 12:04:18; A3c started 12:06:15 and held at 12:06:21 (`d3log.txt`); on scratch the
request appears 0.4 s after `calibrate` and is held 0.4 s later (below).

**What 12:03:30 was** (DERIVED from the times): A3a's own start-of-pass stand, sent at 12:02:49, failed 41 s later,
the host's wait for a `timeout_s` of 13 s; the seam (12:03:2x to 12:03:36) only coincides with it. The hold program
ran nothing (no `check`, no `hold` in its log), so the desktop never handled the request. Why is UNVERIFIED: A2's
pass at 12:01:12 took no stand at all, A3b's and A3c's were answered within 6 s, and nothing in the records shows
the desktop's state reads or the request's target desktop in those 41 s.

**Measured on scratch** ([day10/q1/](closeup-cal/day10/q1/), the real `strehl-capture-headless --demo` built from
9fd9f93df, a Heating hold run by the desktop through the hold fixture, a scratch test desktop):
- c18, switch on: the request 0.39 s after `calibrate`, held at 0.85 s; held through 75 s of sweeping; no
  failure, no alert. The new build: held at 0.86 s, the same.
- A pass stopped 0.6 to 0.8 s after `calibrate`, while its request was pending (c18 with both switches off, as main;
  and the new build): the stand is applied anyway (held at 1.3 to 1.4 s) and stays standing until released; no
  "unknown", no "failed", no alert. So **"unknown / failed" with the lost-desktop alert is not what main does at a
  stop**, and was not caused by the rig agent's stop at 12:04:07 (after the failure).
- The client thread's service, as the longest gap between its state reads (the stand-in host logs each read), over
  the first 45 s of a desktop on the scratch copy of the owner's registry (156 runs; files warm in the PC's cache,
  on C:): c18 on 0.86 s (its first registry read, at start); new on 0.42 s; new off 0.53 s. MEASURED, indicative only
  (the integrate lane and the rig session ran beside it; host load not recorded). A gap of under a second cannot
  lose a request the host waits 35 s or more for. On the owner's `D:`, cold, c18's first read also read the journals
  of the stacks it priced from; its length there is UNVERIFIED.

**So**: c18's size reads could delay a hold answer by as long as one registry read takes on the client thread; the
rig's 41 s is not explained by that (ARGUED: the sweep's moves, sent from the same thread, kept coming every few
seconds through A3a: 12:03:17, 12:03:20, 12:03:36). The size reads are now on a thread of their own with the
switch on, so they cannot delay it. No defect of the grown sweep was found, and the rig failure was not reproduced. **What the owner would see** if it
recurs: one lost-desktop alert at a calibration's start, cleared by the next stand (as at 12:04:18). The run sheet
below asks the rig to watch for it.

### Question 2: "56,169 - 62,109, and past an end"

**The words are main's, and right for what was measured.** The survey reads its own frames: its first frame
(56,169) holds 15 subject tiles in focus and its last (62,109) holds 5, each above the 4 the survey needs
(`tiles_needed`), so it reports `reaches_first` and `reaches_last` (MEASURED, `cal-A5.json`: `per_position` 15,
29, 50 … at the start and … 31, 7, 5, 17, 29, 27, 18, 5 at the end). The survey's grid runs from the sweep's kept
range less 3 sharp depths to the range plus 2 (`survey_grid`), and the sharp depth it used is the seed, 45 units
(`seeded.sharp_depth` 45: no lens memory at this position), while the survey itself measured 126. So the grid
stopped 135 and 90 units past the sweep's range, about one sharp width at this magnification, where the subject is
fading but not gone. It is not an effect of the grown window (the range is the sweep's kept peaks either way; no end
was named). The sweep's own bars show the subject thinning out within one sweep spacing past each end
(`kept_by_position`: 1 tile at 56,174.5 and 0 below; 1 at 62,174.5 and 0 above). Not changed here: margins in measured sharp depths, or
one sweep spacing, would let the survey see both ends, at the cost of about 4 to 8 more survey frames at the
close-up and a change for every calibration; the root's call.

### Note: the rail's START and END labels

Not touched by this lane (`git diff 740ddf815 -- crates/strehl-ui/src/capture-rail.rs` is empty), so main draws
them the same way. Not fixed, as asked.

### Checks of this round

All on the worktree at the commit of this section (strehl-ui only; `CARGO_BUILD_JOBS=4`; logs in scratch, deleted
after). Each build line was seen (Compiling for test, Checking for clippy). MEASURED:

| Check | Exit | Result |
| --- | --- | --- |
| `cargo fmt -p strehl-ui -- --check` | 0 | clean |
| clippy `--all-targets --no-deps -D warnings`, default and `--features multi-stack` | 0, 0 | clean |
| `cargo test --locked -p strehl-ui`, default | 0 | 1964 passed, 63 ignored |
| the same, `--features multi-stack` | 0 | 1970 passed |
| the same, `STREHL_SWEEP_EXTEND=off STREHL_PLAN_BYTES=off` | 0 | 1964 passed |
| `closeup_review_tests` with `REVIEW_OUT`, on and both off | 0, 0 | 6 passed each; traces in [day10/traces/](closeup-cal/day10/traces/) |
| the night 9 reader (`CLOSEUP_RUN`, ignored test) | 0 | 29,825,917,920 B priced against 29,825,918,005 B stored |
| `mutate.py`, 20 wrong fixes (M15 retired with the rule it tested; M16 to M21 new for R1, R3, R5, R6) | 0 | all 20 caught ([day10/mutate.txt](closeup-cal/day10/mutate.txt)) |
| `python scripts/check-defaults.py` | 1 | 14 undeclared, 363 found: main's baseline; `STREHL_PLAN_BYTES` re-declared to the new rule |

The four request traces and the ordinary subject (23,850 to 25,206, seeded and searched), compared line by line
with the review's traces of main 740ddf815: off equals main in all four (34, 88, 68, 68 requests); on equals off
and main for the ordinary subject (34 and 88); one move and past end differ by design as in section 10 (67
against 68), unchanged from round 2. MEASURED.

The first run of the suites this round failed in two old tests and one new one: two tests of the step table and
review card gave the snapshot no size sample, and the new test expected the new figure with the switch off. The
fixture now carries a sample; the new test asks the new rule only with the switch on. The mutation run on that
first tree is not counted; the rerun above is.

The scratch desktop (`Strehl.exe` `62F10B0B…AA52`) was built before those test-only edits and a `cargo fmt`; its
product code is the committed code (ARGUED: only test files and formatting changed after it).

Not checked: the fix on the real rig; the cold read of the owner's `D:` registry on the client thread (c18) or the
new thread; which of the three conditions blanked c18's figure on the rig; why A3a's stand went unanswered.

### Rig run sheet (PC payload only; the reviewer's six steps, with this round's)

1. Set-up as before; record `lens_travel` and `capture.size_samples` (which run, its ISO).
2. Off control (`STREHL_SWEEP_EXTEND=off`) from 62,000: night 9's words at 60,487.
3. On, from 62,000, 60,400 and the search; for each, read the host's `holds.desktop_requests` and the Heating row
   every second for the first 60 s. Pass: no failure; at most 129 positions; `lens_cut` absent; the stand held
   within 10 s of each start and no "did not answer in time". If it fails, keep the desktop's log and the host's
   state reads of those 60 s.
4. One full pass on from 62,000 through survey and compare; Accept. Pass: "Calibrated"; the host accepts Start.
5. Size: before each short stack, record the strip and footer, `size_samples` and the stored bytes after. Pass: no
   expected figure above "needs up to"; with no ISO 100 sample on D:, the strip shows no GB rather than a wrong
   one; the second short stack of the same subject within 3 % (priced from the first, if it stays on D:).
6. Restore as before; the camera's plug cut.
