# Lane closeup-cal (2026-12-17): the calibration at the close-up, and the plan's size

Branch `impl/closeup-cal` from main 740ddf815, worktree `C:\strehl-scratch\impl\wt\closeup-cal`. No rig use. Brief:
the root's message of 2026-12-17 (two gaps from rig night 9, [rig-night9.md](rig-night9.md)). Scripts and small
results in [closeup-cal/](closeup-cal/). Every check here is author-run; an independent review follows.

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
