# Lane qf-apcompare: the aperture comparison repeats; within the error the standing aperture stays

Status: built and checked on scratch; the rig pass is the root's (section 8). Branch `impl/qf-apcompare`, base
`impl/qf-review-survey` `7258a2334`. A fault fix: on by default, no setting. Not a picture defect, so no owner crop
pair (rule 57: nothing in a finished picture changes; what changes is which aperture the plan is left at).

**The Pi host's payload does not change.** The diff touches `crates/strehl-ui` (the desktop), `crates/strehl-cli`
(the engine, which the desktop runs as itself) and `docs/desktop-control.md`; `git diff --stat 7258a2334 --
crates/strehl-capture` is empty. `AperturePreference` is read there, not changed.

## 1. The cause, checked in the code

The analysis lane's account holds (VERIFIED by reading at `7258a2334`), with three additions.

- `capture-measure.rs` `arms`: nine positions (`ARM_POSITIONS`) `ARM_SPACING_CLUSTERS` 3 cluster spacings apart,
  that is 0.6 of the sharp depth the survey was *planned* for (`survey_w0`): pass 1 planned 119.3, so 71.6 units,
  59,867 to 60,440 (the pass's JSON). `aperture-check-cmd.rs` `fit_arm`: each ring's height at the focus band's
  `z0` by `gauss_fit(.., Some(z0))`, its own width free from `S_MIN` 10; `good` checks only the focus fit's width.
  A narrow ring width centred between frames divides by a small sum of g^2 and the height grows to many times the
  data.
- Addition 1, **the flips to f/5.6 were ties broken wide.** `choose` took the widest aperture within max(2 sigma,
  10 %) of the best, the reference included. Pass 2: f/5.6 1.167 +- 0.214, margin 0.43, f/8 tied, f/5.6 chosen.
  Pass 3: 0.882 +- 0.079, margin 0.158, tied, f/5.6 chosen. Only pass 1 (0.876 +- 0.045, outside 0.10) was a
  clear verdict. The sampling made the readings noisy; the tie rule turned noise into a move of the plan.
- Addition 2, **the words did not follow the rule.** `reason` wrote "finest detail" whenever the ratio passed a
  fixed 1.10, whatever the error: pass 2's line "f/5.6: finest detail x1.17 over f/8" described a tie.
- Addition 3, **f/11 is never judged at the close-up.** Its focus-band width (s about 80, FWHM 188) sits on the
  width grid's top (`S_MAX` 80), so `good` fails: 0 to 3 tiles on the rig, 0 of 2 to 0 of 18 runs here (base).
- The error did not see the sampling: the bootstrap is over tiles only. On today's geometry it left two of ten
  readings outside two of its errors of the dense truth (control 2d).

## 2. What was built

Engine (`crates/strehl-cli/src/aperture-check-cmd.rs`):
- **Choice** (`choose`, `tied_with_best`, `within_error`): the candidates are the reference (1, no error) and
  the judged arms with their whole error. Within the error of the best reading the reference stays. Only when
  the reference is outside it does the choice move, as before to the widest aperture within the error of the
  best. The tie margin is unchanged: max(2 sigma of both, 10 % of the larger).
- **Error**: `fine_error_frames`, a delete-one-frame jackknife: each of the arm's frames left out in turn (against
  the full reference) and each of the reference's (against the full arm), refitted on the same tiles with the
  focus band free and each ring's width held at the full fit's; the two jackknife variances added.
  `fine_error_total` = hypot(`fine_error` (the bootstrap over tiles, unchanged), `fine_error_frames`); the
  choice and the words use it (`Compared::error`). `fine_leave_one_out` lists the jackknife's readings.
  Why held widths: with free widths a frame left out opens a 60-unit gap in a 30-unit arm, where the free width
  finds the narrow overshooting peak again; that jackknife read 0.04 to 0.10 for f/5.6 on dense arms whose
  readings agree to 0.01 over sampling offsets (round 1), and pushed f/5.6's clear 0.80 to the edge of the margin.
  Held widths read 0.007 to 0.051 there and still covered every sparse miss (control 2d).
- **Width grid** (`s_max`): up to a third of the frames' span when that is more than 80 (160 for a 480-unit
  arm). The reference cluster at life size spans about 216 units, so its grid is unchanged.
- **Words** (`reason`): "finest detail xN over f/k" only when outside the error; within it "f/k xN, within the
  error" when the other reads more, "f/k no better" when it reads less (the old band kept for that).
- New `Check` fields: `within_error` (apertures within the error of the best), `kept_within_error`.
- `gauss_fit` takes the Gaussian at whole distances from one table per width (lens positions and the 1-unit grid
  are whole numbers); the values are the loop's own, bit for bit (test `a_wide_peak_is_judged_...` compares a
  fit on whole positions with the same fit on half positions, which takes the loop).

Desktop (`crates/strehl-ui`):
- `capture-measure.rs`: `ARM_POSITIONS` 17; `ARM_SPACING_DEPTHS` 0.25 replaces `ARM_SPACING_CLUSTERS`;
  `arm_spacing(width)` = max(0.25 width, 4); `arm_width(survey, planned)` = the survey's measured
  `step.width`, else the planned one. `arms` centres each arm on the busiest position moved by the lens's focus
  offset for that aperture, as before. `arms_price` (RAWs and seconds by the host's timing, per arm and in all)
  goes to `Facts::compare_plan`, shown in the snapshot as `pass.aperture.plan`.
- `at_aperture` (a survey restated at the chosen aperture) now restates the summary too: "At f/5.6, the aperture
  chosen: in focus from A to B; detail stays sharp over about W focus units; a step of S suits it. As measured
  at f/8: <the measured summary>". The readout's Sharp depth row names it: "at f/5.6, from 116 measured at f/8 ·
  ...". `capture-workspace.rs` copies the restated summary into the calibration's result beside its width and
  step, and spaces the arms by `arm_width`.
- `capture-plan.rs` `APERTURE_HOVER`: "17 single RAWs each, deleted after), and keeps f/8 unless another is
  sharper beyond the error" (was "nine ..., then uses the sharpest").
- `docs/desktop-control.md`: the pass's comparison and the new fields.

**The standing aperture**, as represented today: `AperturePreference::owners_macro().preferred` (800, in
`strehl-capture`, read by `pass_apertures`). The pass sets it before its first frame, surveys at it, and compares
only from it (held aperture, another lens or a camera that does not take it: nothing is compared). So the check's
`--reference` is the standing aperture whenever a comparison runs, and the engine's rule keeps the reference.

**Which words are right after a pick.** The readout's: when the plan is moved to another aperture, the capture
runs at it, so its in-focus range (moved by the measured focus shift), its sharp depth (scaled by the measured
width ratio) and the step from it are what the plan uses. The summary kept the f/8 values and now leads with the
restated ones and names the measured ones as f/8's. With the standing rule a restatement happens only on a clear
verdict, which this close-up never gave once the arms were dense.

## 3. The new geometry and its cost

17 frames an arm, a quarter of the measured sharp depth apart (30 units at the close-up's 120: a third of f/5.6's
fine-ring FWHM of about 90), spanning four sharp depths about each aperture's own focus. Before: 9 frames 0.6
planned depths apart (72 units), spanning 4.8.

- **Frames:** +8 an arm, +16 a pass with the owner's two arms (34 against 18). DERIVED.
- **Seconds:** by the host's timing at the close-up (f/5.6 at 0.6 s, f/11 at 2.5 s, settle 500 ms), the arms take
  108.4 s against 58.8 s: **+49.6 s** (test `the_arms_are_dense_about_their_own_focus_and_priced`). On rig day 12
  the series ran 2.3 s a frame at f/5.6 0.5 s and 3.8 s at f/11 2 s (wall time over 33 frames), so about +49 s on
  the rig (DERIVED). Rig day 12's compare stage took 73 to 76 s; expect about 120 to 130 s. The reading on this
  PC adds the jackknife's refits: 1.8 to 6.7 s a check here in a release build (the engine's own `seconds`; not
  a timing, other work ran beside it), the base build 2.0 to 13.4 s on its runs. `MEASURE_TIMEOUT` is 300 s.
- **Limits:** each arm is its own run under the survey machinery's 360 s plus warm-up. At the 4 s shutter cap 17
  frames take under 90 % of it (asserted in the same test). The survey's plan, deadline and stall timer from
  qf-survey are untouched.
- Why 17 and not 13: on the dense series 13 frames at 30 read as steadily (0.794 to 0.812 over 9 placements and
  both reference phases) with 84 to 99 tiles against 112 to 121 for 17. The span decides the tiles judged; on
  the butterfly at life size a span of 3.2 depths judged 10 to 45 tiles against 16 to 88 at 4.8
  (`aperture/short-arms.py`, decisions of 2026-12-07), and 12 are needed. 17 keeps four depths. A question for the
  architect (the hand-back).

## 4. Controls

Data: rig day 12's dense aperture series (`day12\aperture`, 33 positions 15 units apart, two rounds), read only,
by the product's own `strehl aperture-check` with `--window` and `--stride` per arm
([qf-apcompare/geom.py](qf-apcompare/geom.py), tables by [table.py](qf-apcompare/table.py), results in
[qf-apcompare/results/](qf-apcompare/results/)). The reference is f/8 every second position (30 units, as the
survey's cluster at 26 to 30) at both phases. Binaries: base `7258a2334` release `strehl` (SHA-256 `27685ADE...`),
this lane's release at `ab888774f` (`final`; section 6).

| # | Control | Result |
| --- | --- | --- |
| 1a | Failing input: rig day 12's three passes | Their arms were deleted by the product (each pass folder holds only its survey), so the arms cannot be replayed from RAWs. Replayed from the passes' recorded readings instead: today's rule gave f/8, f/5.6, f/5.6 on the rig (the JSONs are today's code's own output, MEASURED); the old rule restored by mutation M1 fails the test that holds those three readings (control 3). The new rule keeps f/8 all three times: "f/8: finest detail x1.14 over f/5.6", "f/8: f/5.6 x1.17, within the error", "f/8: f/5.6 no better" (test `rig_day12_passes_keep_the_standing_aperture_within_the_error`). **pass** |
| 1b | Failing input: the dense series at today's geometry (arms every 5th position, 75 units, five offsets), base build | f/5.6 reads 1.018, 1.645, 3.061, 2.186, 0.811 at offsets 0 to 4 (round 1; max/min 3.78) and 0.887, 1.223, 1.307, 0.938, 1.311 (round 2; 1.48); f/5.6 chosen 4 of 5 times in each round; f/11 judged 0 times. Equal to the analysis lane's `product-check.json`. **pass (fails as it should)** |
| 2a | New geometry, f/5.6 against f/8, both rounds, every offset | 17 frames at 30: 0.799 to 0.802 (four runs); 13 frames at 30, nine placements x two reference phases: 0.794 to 0.812 (round 1), 0.793 to 0.807 (round 2), max/min 1.02. **f/8 every time, "finest detail x1.23 to x1.26 over f/5.6"**; whole error 0.012 to 0.053. **pass** |
| 2b | f/7.1 against f/8 | 0.962 to 0.983 over every placement; within the error; **f/8 kept every time, "f/7.1 no better"**. The base build at the same geometry chose f/7.1 (the tie went wide): the geometry alone does not keep f/8. **pass** |
| 2c | f/11 | judged now (84 to 121 tiles): 0.821 to 0.840, **"finest detail x1.19 to x1.22 over f/11" every time**. **pass** |
| 2d | The error at the old geometry | the whole error covers the miss from the dense 0.80 in 10 of 10 sparse runs (the bootstrap alone: 8 of 10); every sparse run keeps f/8 |
| 2e | 45-unit arms (stride 3, 11 frames, three placements x two reference phases) | 0.794 to 0.812, f/8 every time: a margin if the survey reads the width 1.5 times high |
| 3 | Unit tests for the rules, each failing when its rule is disabled | see section 5 |
| 4 | The pass's limits; qf-survey's tests unchanged | the arms fit their run's limit at the 4 s cap; the full `strehl-ui` suite (qf-survey's `survey_fit_tests` and flow tests in it) passes, the one changed test being the arms' own count and spacing. **pass** |
| 5 | The lines in the real UI | section 7 |
| 6 | Tests, clippy, fmt | section 6 |

Spread of f/5.6's reading over sampling offsets (max/min): **before 3.78 (round 1) and 1.48 (round 2); after 1.00
(17 frames) and 1.02 (13 frames, nine placements and both reference phases).** The base estimator with dense arms
already reads 1.02 (0.793 to 0.812): the geometry is the cure of the reading, as the review said; the rule and the
error are what keep the plan where it stands.

## 5. Unit tests and their mutations

New or changed tests: engine `rig_day12_passes_keep_the_standing_aperture_within_the_error`,
`the_frames_error_sees_a_sparse_arm` (a synthetic f/5.6 whose fine rings are narrower and 20 units off its focus
band: nine frames 72 apart read 0.87 to 4.03 over five offsets, 17 frames 30 apart 0.768 at both; the frames'
error is six times larger for the sparse arm), `a_wide_peak_is_judged_when_the_frames_span_it`,
`a_tie_keeps_the_standing_and_a_clear_win_takes_the_widest_tied` (was `the_tie_rule_prefers_the_widest...`),
`the_sharper_aperture_is_chosen_and_a_tie_keeps_the_standing` (was `..._a_tie_goes_wide`), and two expectations
in `a_narrower_aperture_must_beat_the_wider_by_ten_percent` (f/5.6 at 0.935 and at 0.9 +- 0.06 now keep f/8).
Desktop `the_arms_are_dense_about_their_own_focus_and_priced`, `the_readout_and_the_summary_agree_after_a_restatement`,
and the flow test `the_arms_are_taken_one_command_a_frame_and_deleted` (17 positions, 11 apart at 45).

Mutations ([qf-apcompare/mutate.py](qf-apcompare/mutate.py), outcomes in
[qf-apcompare/mutate.txt](qf-apcompare/mutate.txt)): each rule disabled alone, compiled ("Compiling" seen), its
tests run, the file written back byte for byte (SHA-256 checked). Every one failed (exit 101):

| # | Rule disabled | Failing tests |
| --- | --- | --- |
| M1 | the standing stays (the old widest-tied choice) | `a_tie_keeps_the_standing...`, `a_narrower_aperture_must_beat...`, `rig_day12_passes...`, `the_sharper_aperture_is_chosen_and_a_tie_keeps_the_standing` |
| M2 | the words follow the error (the old fixed 10 %) | `rig_day12_passes...` |
| M3 | the frames' error (set to 0) | `the_frames_error_sees_a_sparse_arm` |
| M4 | the width grid's new top | `a_wide_peak_is_judged_when_the_frames_span_it` |
| M5 | 17 RAWs an arm (back to 9) | `the_arms_are_dense_about_their_own_focus_and_priced`, `the_arms_are_taken_one_command_a_frame_and_deleted` |
| M6 | a quarter-depth spacing (back to 0.6) | the same two |
| M7 | the measured sharp depth (the planned one instead) | `the_arms_are_dense_about_their_own_focus_and_priced` |
| M8 | the summary restated | `the_readout_and_the_summary_agree_after_a_restatement` |
| M9 | the readout's depth named as restated | the same |

## 6. Commands and exit codes

Environment for every cargo run (`C:\strehl-scratch\impl\qf-apcompare\test.ps1`, `build-cli.ps1`,
`build-ui.ps1`): `CARGO_BUILD_JOBS=4`, `CARGO_INCREMENTAL=0`, line-table debug info for tests, NASM on PATH,
`--locked`, never `-q`, the exit code taken before any filter; "Compiling" (or "Checking") seen for the crate.
The quiet flag was absent at every start. No speed was measured; the seconds quoted are the engine's own field.

| Command | Exit | Result |
| --- | --- | --- |
| `cargo build --locked --release -p strehl-cli --bin strehl` at `7258a2334` (base) | 0 | SHA-256 `27685ADE...8E91` |
| the same at `ab888774f` (final) | 0 | SHA-256 `F01712B6...482D` |
| `cargo build --locked --release -p strehl-ui --bin strehl-ui` at `ab888774f` | 0 | SHA-256 `4981F586...5560` (control 5) |
| `python -I geom.py <base> runs-base today arms:2:17:p arms:2:13:p arms:2:17:q` | 0 | `results/runs-base.csv`, `table-base.json` (54 runs) |
| `python -I geom.py <final> runs-final today arms:2:17:p arms:2:17:q arms:2:13:p arms:2:13:q arms:3:11:p` | 0 | `results/runs-final.csv`, `table-final.json` (102 runs, every one exit 0) |
| `cargo test --locked -p strehl-ui` at `ab888774f` | 0 | 2037 passed, 0 failed, 65 ignored |
| `cargo test --locked -p strehl-cli --lib -- aperture_check_cmd --nocapture` | 0 | 15 passed |
| `cargo test --locked -p strehl-cli --lib` at `ab888774f` | 101 | 677 passed, 13 failed: all 13 in `merge_cmd` needing private files or variables (`m194f`, `m194g`, `gatefloor` independent controls), as on the base (lane qf-survey's 13); none in this lane's files |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | 0 | clean |
| `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings` | 101 | the base's errors in `image_out.rs`, `merge_cmd.rs`, `measured-assembly.rs`, `focus-step-cmd.rs` and others; 0 lines name `aperture-check-cmd` |
| `cargo fmt -p strehl-ui -- --check`; `rustfmt --check --edition 2024` on the two engine files | 0, 0 | clean (`cargo fmt -p strehl-cli` is not used: the base is not fmt-clean for that crate) |
| `python -I mutate.py` | 0 | section 5, nine of nine fail |
| `python -I apdrive.py <ui1> pass1 ...` | 0 | section 7 |

Intermediate builds `new1` (free-width jackknife) and `new2` (held widths behind a scratch variable, since
removed) and their runs are in the record's history only: `new2` read exactly as `final`.

## 7. The lines in the real UI (control 5)

Run in a scratch desktop (this branch's release build at `ab888774f`, `strehl-ui` SHA-256 `4981F586...5560`)
against the stand-in host [qf-apcompare/aphost.py](qf-apcompare/aphost.py), driven by
[qf-apcompare/apdrive.py](qf-apcompare/apdrive.py) through `scripts/strehl-control.py` (both built from lane
qf-survey's): a Capture settings file the script writes (loopback host and receiver, made-up keys), scratch
`LOCALAPPDATA`, library, output and lens memory (pass 1's 120.2 remembered at the start bin), no `STREHL_*`
variable inherited, every path checked under `C:\strehl-scratch\impl\qf-apcompare`. The stand-in names the
owner's lens, offers f/5.6 to f/45, serves rig day 12 pass 1's survey (copied) for the survey and, for each arm,
the aperture series' round-1 frames nearest the positions asked (copied). Never the installed Strehl, the owner's
window, settings, receiver, host, camera, plugs or holds. Lines as read from the running desktop
([qf-apcompare/ui-run.txt](qf-apcompare/ui-run.txt)):

- Running: "Survey: 0 of 71 RAWs, about 3 min left", "Comparing apertures: 17 single RAWs at f/5.6", "Comparing
  apertures: reading the sweeps on this PC, 4 s", "Calibrated".
- Host requests: `aperture` 560, an arm of 17 positions 30 apart (59,865 to 60,346, about 60,094 + 11.5), then
  `aperture` 1100 and its 17 (59,852 to 60,332), then `aperture` 800: the camera left at f/8.
- `pass.aperture.plan`: 34 RAWs, spacing 30.0 (a quarter of the survey's 120.2), 115 s by the host's timing.
- Aperture row: "f/8: finest detail x1.36 over f/5.6; finest detail x1.30 over f/11" | "16 RAWs each at f/5.6
  and f/11 against the survey's 33 at f/8; 109 tiles, 8 s" (16: the stand-in's doing, not the product's. The
  arms asked 17 distinct positions from 59,865 and 59,852, below the series' first frame at 59,902, so the
  stand-in's nearest-frame pick (`aphost.py` `arm`, a set of ordinals) gave 59,902 for the two lowest positions
  of each arm and copied 16 frames. The real host takes 17 distinct positions, and `arm_shots` keeps one shot a
  position, so a real arm reads 17; only a position clamped at an end of the lens's travel could repeat. 16 at
  30 units reads as steadily as 17: the 13- and 15-frame runs of control 2a.) `within_error` [800], `kept_within_error` false; frames' errors 0.007 and 0.002.
- Readout Sharp depth "120 units" with "101 to 146 across the subject · 62 RAWs 26 apart"; the result's summary
  "... about 120 focus units; a step of 17 suits it"; Plan "Step 17": readout and summary agree (no
  restatement: f/8 kept).

Not a measurement: the reference is an earlier session's survey and the arms another's frames, so f/5.6's 0.73
and its +43 focus shift are not readings of the subject. Not run in the real UI: a restated pass (no real data
gives a clear win for another aperture); the restated words are held by the unit test. No screenshot: an
offscreen screenshot is a fresh process and cannot hold a finished pass (as lane qf-survey found).

## 8. The rig pass: run sheet (the root's; not run)

PC payload only: a candidate desktop with this branch; the Pi as installed (no host change). The weevil at the
close-up as rig day 12 (lens at 62,000), f/8 standing, four-shot; the lamp warm. About 40 minutes.

**At every end of every step** (finished, failed, a give-up, a Stop, a desktop crash or close): the host idle
(`capture.state.phase` not `capturing`; Stop it by hand if it is), then the lamp off and the camera's plug cut. A
calibration leaves both on.

1. Set-up as rig day 12 (scratch lens memory, a copy, never the owner's). Record lens, plan, exposure.
2. **Three passes**, each `calibrate` from where the last left the lens (pass 1 from 62,000). For each read
   `pass.aperture.plan` (34 RAWs, `spacing` 0.25 of the measured width: 29 to 30 for 116 to 120), the journal
   of each arm (17 RAWs, ascending, at the planned positions), and `pass.aperture.check`.
3. **What must repeat:** `choice` 800 in all three; `kept_within_error` false and `within_error` [800] (f/5.6
   and f/11 clearly behind); f/5.6 `fine` 0.75 to 0.86 (0.80 here, at the body; the club at about 56,600 may
   differ a little) and within 0.05 between passes at the same busiest position; f/11 judged (12 or more
   tiles), 0.78 to 0.88; `fine_error_frames` under 0.06; the Aperture row "f/8: finest detail x1.2 over
   f/5.6; finest detail x1.1 to x1.3 over f/11"; the Plan row does not set an aperture; Sharp depth and summary
   both f/8's (no "As measured at" sentence).
4. **What refutes the fix:** any pass leaving the camera at another aperture; f/5.6's `fine` differing by more
   than 0.08 between passes at one busiest position; a dense arm's `fine_error_frames` over 0.1; the control
   failing; f/11 "not judged"; the compare stage over 200 s or the check over 60 s.
5. Restore: plan, exposure and lens as found; holds released; lamp off; camera plug cut; the test desktop closed.

## 9. Risks and what is not done

- The arms' centre still uses the scarab's focus-offset table (f/5.6 +11.5 units); at the close-up f/5.6 focuses
  about +30. The 4-depth span absorbs it (tiles judged at both ends of the 480-unit series), but the arm sits 18
  units low. Not changed: scaling the table by magnification is a new rule (a question in the hand-back).
- The life-size case (sharp depth 45 to 50: arms 11 to 12 units apart over 180 to 200) is ARGUED, not measured:
  no dense life-size series exists here. Tile counts there are the risk.
- The held-width jackknife is conservative on the synthetic arm (0.03 where offsets agree to 0.001) and on the
  synthetic sparse arm it flags but does not cover the miss; on the rig data it covered 10 of 10 sparse misses.
- The frames' error and the bootstrap overlap (each frame's noise is in both): the sum is conservative, which
  only keeps the standing aperture more often.
- The width grid's new top lets broad fits count where they did not; at the close-up it judges f/11, and at a
  216-unit life-size cluster it is unchanged. A deep arm at another magnification could admit broad flat tiles
  (R^2 over 0.6 still required).
- Not done: a guard that says "could not tell" when an arm's spacing is coarse against its own fitted ring
  widths. Not done: the readout does not show the error.

## 10. What a reviewer should attack

- The held-width jackknife: does holding ring widths hide a frame's leverage that a free refit would show? Compare
  `fine_leave_one_out` with a free refit on the sparse runs (the free one read 1.3 to 17,000 there).
- Whether "within the error the standing stays" can ever let a real gain through at the owner's settings: f/5.6
  must beat f/8 by max(2 sigma, 10 %). Plant a gain (`--plant-blur` on f/8) and read when the choice moves.
- The 13 against 17 decision and the 0.25 spacing at life size (no data).
- That the reason line's three word bands match `within_error` at their edges (0.98, the margin).
- The tie margin's 10 % floor is a bias allowance from the review of 2026-12-07, not an error; it is kept.
- The stand-in's arms are the series' nearest frames, not frames at the asked positions (section 7).
