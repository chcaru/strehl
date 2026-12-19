# Lane qf-survey: the close-up calibration survey finishes (Q7)

Status: built and checked on scratch; the rig pass is the root's (section 8). Branch `impl/qf-survey`, base main
`f145d884d`. A fault fix: on by default, no setting. Not a picture defect, so no owner crop pair (rule 57 does
not apply: nothing in a finished picture changes).

**The Pi host's payload does not change.** The diff touches `crates/strehl-ui`, `crates/strehl-cli` (the engine,
which the desktop runs as itself) and two documents; `crates/strehl-capture` is untouched (`git diff --stat
f145d884d -- crates/strehl-capture` is empty).

## 1. What was wrong, checked in the code

The log's reading (Q7; `reviews/qh-capture.md` 08; `reviews/qh-ux.md` qh-ux-18) holds, with one correction and
two additions.

- VERIFIED: the grid is `survey_grid` at `w0`, the lens memory's width in the seed's 2,000-unit bin, else
  `DEFAULT_DEPTH` 45. Replayed position for position: night 11's sweep facts (range from 54,082, busiest 60,990,
  read back from the survey's own manifest and journal by `qf-survey/grid_facts.py`) give the night's exact 300
  positions at 45, 208 long and 92 short (control 1). By the host's own timing those take 746 s (the night
  measured 814 s first to last).
- VERIFIED: the capture's deadline was 360 s plus the light's warm-up, plus another 360 s for a two-shutter
  survey: 720 s whatever the survey held. `plan_survey` ran only with the exposure rule on and fitted 360 s.
- VERIFIED, the reader: `dense_run` (`survey-cmd.rs`) took the closest two long-only positions for the cluster's
  gap. Grid positions fall inside the cluster 4 and 5 units from cluster positions (night 11: 60,922, 61,012 and
  61,102 among 60,882 to 61,098 at 9; day 10 the same), so every 9-unit gap broke the run and no cluster was
  found.
- Correction to fix (a): making the cluster count is not enough and alone would make the close-up worse. A
  cluster planned at 45 spans 216 units, under two of the close-up's 126-unit widths, and reads the width low.
  Day 10's 126 came from every long position, 45 apart, precisely because its cluster was missed. So the reader
  now falls back to every long position when the cluster spans under four of the widths it reads, and the
  planner seeds the cluster near the real width (b). MEASURED on night 11's survey RAWs (section 5, control 2c).
- Addition 1, the camera: a survey the desktop gave up on was never stopped on the host. Night 11: the desktop
  failed at 02:49:11; the host went on to 02:50:49 and all 300 RAWs.
- Addition 2, found on scratch: the pass reads nothing while the host's state is stale, so a give-up with the
  host not answering left the pass's line on its last count. Fixed (the pass ends with the give-up's words).

## 2. What was built

(a) The cluster counts (`crates/strehl-cli/src/survey-cmd.rs`).
- `dense_run`: a run found at the closest gap is used exactly as before. When that run has fewer than five
  shots (no cluster, before), each larger gap `g` is tried; the first whose longest run (gaps at most `2 g`) has
  five or more shots at a median gap of at most `1.5 g` is the cluster, grid positions inside it included.
- `run`: when the cluster's reading says `width_low`, the width is read again from every long position, source
  "every long position (the dense cluster spans under four sharp depths)".

(b) The seed for an unknown magnification (`capture-sweep.rs`, `capture-measure.rs`, `capture-workspace.rs`).
- `sweep::curve_width`: the median half-height width of the kept tiles' sweep curves, smoothed as `peaks`
  smooths them, from at least 8 tiles; kept as `Facts::sweep_curve` when the sweep ends.
- `measure::sweep_seed`: `W0 = sqrt(W^2 - 508.6^2) / 5.719`, through two points (section 4); used only above 45
  (else the default stands as before), at most 400.
- `measure::survey_seed`: the lens memory's width with the spec's cluster (25 at `0.2 W0`); else the sweep's seed
  with `Cluster::banded(W0, 1.5)`: spaced `0.2 W0 / 1.5` (five RAWs a width at `W0 / 1.5`, four down to
  `W0 / 1.875`), spanning 4.8 widths of `1.5 W0` (55 frames at 126); else 45 with the spec's cluster.
  `Pass::w0_remembered` says which; `Pass::survey_w0` is the width planned for, and the aperture comparison's arms
  and window follow it.

(c) Fitted to the real limit whatever the exposure switch (`measure::fit_survey`). `SURVEY_LIMIT_S` 720, filled
at most 90 % by the host's timing. With the rule on the long shutter is held shorter first, as before (now
against 720 s, not 360 s). Then, while it still does not fit, the grid is spaced 1.25, 1.5, 2, 2.5, 3, 4 or 6
times `W0`, the cluster kept, and `left_out` says so. `survey_grid` and `plan_survey` keep their output (they are
the `_with` versions at the spec's cluster, now test-only).

(d) Deadline, stall timer, words.
- The pass's survey is given `SurveyPlanned::deadline_s` at its Start: the host's time x 1.5, plus 60 s
  (`SURVEY_TAIL_S`, the last RAW's transfer and the run's close) and the light's warm-up. Every other run (test
  pair, aperture arms, `calibrate_step`) keeps the limit of before.
- `tools::SurveyWatch` (driven by `watch_survey`): gives up when no new RAW has been taken and the lens has not
  moved for the larger of 60 s and five of its median intervals. A host that says what it does before its first
  exposure (`starting`) holds it off; a stale state never counts as progress.
- At a give-up (stall or deadline) the calibration fails, the pass ends with the same words, and the host is
  asked to stop the survey (the owner's Stop path, H18). Words: "The survey: no new RAW for 61 s (10 of 129
  taken). The camera host is asked to stop it; its RAWs are not read"; "The survey: the camera host stopped
  answering (10 of 129 RAWs taken, nothing heard for 61 s). The camera host is asked to stop it if it answers
  within a minute; ..."; "The survey: not finished in time: 12 of 129 RAWs taken in about 9 min, against about 5
  min planned. ...".
- The running line: "Survey: 142 of 300 RAWs, about 7 min left" (before the first RAW "Survey: N single RAWs,
  about M min, then read on this PC"; at the end "Survey: N RAWs taken, read on this PC").
- The price beside Calibrate (`measure::survey_price`, worked out every 5 s from a fresh state while no pass
  runs): "Survey at the plan's range: about 129 single RAWs, about 5 min (sharp depth 126 units, remembered
  here)." or "up to N single RAWs, ... (no sharp depth remembered here: the sweep may set a wider one, and fewer
  RAWs)."

New fields, all additive: snapshot `capture.tools.calibration.pass.sweep_curve_width` (`width`, `tiles`),
`.survey_plan` (`w0`, `source`, `spacing`, `cluster.count`, `cluster.spacing`, `raws`, `seconds`, `deadline_s`),
`.survey_progress` (`done`, `total`, `left_s`), each only once known; `capture.plan_view.calibration.survey_price`.
New fixture `--capture-fixture plan+calibrating-progress`. Documents: `docs/desktop-control.md`; the calibration
spec 4.2 (an amendment under the rule).

## 3. The camera is never left on

Today, at base `f145d884d` (line numbers there):
- The survey is sent with `keep_power_on: true` (`capture-workspace.rs` 1389-1399); on the host that keeps managed
  power from switching the camera or light off after it (`strehl-capture/src/worker.rs` 1772-1775), because the
  pass goes on to more camera work.
- At the deadline, `Calibration::expire` (`capture-tools.rs` 484-504) calls `stop` (442-448): `Capturing`
  becomes `Failed` and nothing is sent to the host; the survey is only marked not followed
  (`capture-workspace.rs` 1651-1664). The restore (1618-1639) then sets four-shot once the host is idle.
- No desktop path switches the camera's power after a calibration, failed or finished: the camera stays on as
  after any calibration in an attended session. The power cuts are the host's: `camera_safe` (`worker.rs`
  1184-1240, called at 1958 and 2006) cuts a camera that stops answering, with managed power; `shut_down_camera`
  (225-269); `clean_stop` (302-329); the watchdog after a host's death; the owner's "Shut down camera".

This lane keeps every one of those unchanged and adds:
- A survey given up on (deadline or stall) is stopped on the host as the owner's Stop stops it (`stop_sequence`,
  for a minute, only the run judged the one asked for): the camera stops taking RAWs within a group instead of
  running the survey to its end. VERIFIED in the real desktop on scratch: Stop sent 60 s after the stand-in froze
  (section 5, control 3).
- The wait is bounded. The deadline is the plan's time x 1.5 + 60 s + warm-up, the plan fitted to 648 s: at most
  1,032 s plus warm-up while the plan fits (DERIVED; before 720 s plus warm-up). Within it, the stall timer ends
  any wait in which no RAW arrives and the lens does not move for 60 s (or five intervals). Nothing is bounded
  only by frames times a gap. The camera's power when the host does not answer stays the host's `camera_safe`
  and watchdog, as before.
- Not done (a question for the architect): cutting the camera's plug from the desktop after a failed
  calibration. It would change what the owner meets after a failure (a camera to switch on again before the
  next try) and it cannot reach a host that does not answer.

## 4. The seed's two points

The preview's curve widths scale with the RAW sharp depth, but not in proportion (a constant from the preview's
own resolution and smoothing). Two points, `W^2 = 508.6^2 + (5.719 w)^2`:

| Input | Spacing | Curve width | Tiles | Sharp depth | Label |
| --- | --- | --- | --- | --- | --- |
| The dragonfly, the rig's real wide sweep (grounding R2.4) | 190 | 570 | | 45 | MEASURED (earlier) |
| The dragonfly, the rig's real dense sweep (R2.4) | 20 | 400 | | 45 | MEASURED (earlier) |
| The dragonfly stack reduced to a live view | 20 | 431 | 324 | 45 | MEASURED here: the simulation against the real 400, +8 % |
| Night 11's survey RAWs reduced to a live view | 187.5 | 882 | 249 | 126 (day 10's survey; 121 to 133) | MEASURED here (simulated) |
| The same | 45 | 798 | 276 | 126 | MEASURED here (simulated) |

The simulation (`the_sweep_curve_width_simulated_from_raws`, ignored by default; a port of the grounding's
`sim-live.py` read by the sweep's own `frame_tiles`, `peaks` and `curve_width`): each RAW's quads averaged,
box-reduced to the camera's 1024 x 680 preview, toned as a preview. If it reads the close-up 8 % wide as it read
the dragonfly, the real close-up sweep gives about 817 and the seed 112 (DERIVED), inside the cluster's band.
The close-up's real sweep curve width is UNVERIFIED until the rig pass (section 8 reads it).

## 5. Controls

| # | Control | Result | Evidence |
| --- | --- | --- | --- |
| 1 | Failing input: night 11's sweep through today's grid at 45 gives the night's 300 frames | pass | `night11_grid_at_the_default_width_is_the_nights_300` (first run 09:42, before any planner change, exit 0; and after) |
| 2a | The same sweep at 126 (lens memory): about 129 frames, the cluster found, inside its deadline | pass | `night11_at_its_width_fits_and_its_cluster_counts`: 129 RAWs (94 long, 35 short), 327 s by the host's timing, deadline 551 s; at the night's own 2.96 s a frame 382 s, inside; dense set 25 to 29 shots at a median 25 units |
| 2b | Unknown magnification, seeded from the sweep (882): w0 126, cluster 55 x 16.8 | pass | `the_sweep_seeds_an_unknown_magnification`, `start_survey_seeds_fits_and_reports`: 159 RAWs, 413 s, deadline 679 s; the reader finds the cluster |
| 2c | The fixed reader on night 11's real survey RAWs | pass | `strehl survey` (this build) on the read-only survey: cluster found (28 shots), spans too short, width read from every long position: **125.8 units** (p10 103.6, p90 165.2), step 17, in focus 56,152 to 62,137 (day 10: 126, step 17-18). Exit 0, 692 s in a debug build |
| 2d | Before or better: day 10's sweep at 45 plans its 225 frames position for position; at 126, 104; an ordinary 1x plan (23,850 to 25,206) at 45 and at a remembered 48, either switch, plans exactly as before | pass | `ordinary_and_day10_plans_are_as_before` (day 10: 562 s by the host's timing, 610.5 s measured) |
| 2e | No width and no seed: the night's 300 are fitted (switch off: grid at 56 units, 245 RAWs, 611 s; on: long frames held to 0.4 s) and said | pass | `a_survey_that_cannot_fit_is_fitted_and_says_so` |
| 3a | A host that answers but takes no more RAWs: plain words, Stop sent, four-shot restore follows | pass | unit `a_stalled_survey_ends_and_is_stopped_on_the_host`; real desktop on scratch (`qfdrive.py ... stall pass`, FAKE_STALL_AT=30): line ran "Survey: 0 of 110 RAWs, about 5 min left" to "30 of 110 ... about 80 s left", then the pass failed with "The survey: no new RAW for 60 s (30 of 110 taken). The camera host is asked to stop it; its RAWs are not read"; the stand-in's log: `stop` at 131.4 s, then `pixel_shift` (four-shot again). `qf-survey/ui-runs.txt` |
| 3b | A host that stops answering | pass (after a fix) | unit `a_host_that_stops_answering_ends_the_survey`; real desktop (FAKE_SILENT_AT=20): first run, the calibration gave up and went to restoring four-shot but the pass's line stayed on "Survey: 20 of 110 RAWs, about 89 s left" for four minutes (stale state). Fixed; re-run on the final build: at 113 s "The survey: the camera host stopped answering (20 of 110 RAWs taken, nothing heard for 60 s). The camera host is asked to stop it if it answers within a minute; its RAWs are not read", the calibration restoring four-shot (waits for the host, its own 405 s limit) |
| 3c | Progress holds the timer off; the deadline is the plan's | pass | `progress_holds_the_stall_and_the_deadline_is_the_plans`, `the_surveys_deadline_follows_its_plan` (540 s for 320 s; other runs 720 s) |
| 4a | The price line in the real UI against the stand-in | pass | `qfdrive.py ... price price`: plan-view `survey_price` "Survey at the plan's range: up to 228 single RAWs, about 9 min (no sharp depth remembered here: ...)"; screenshot `qf-survey/price-line-full-1600x1100.png`, crop `price-line-1256-260-344x180.png` |
| 4b | The progress line in the real UI | pass | words from the running instance against the stand-in (3a above, plan-view `calibration.doing`); screenshot from the fixture `plan+calibrating-progress` (an offscreen screenshot is a fresh process and cannot hold a running pass): `progress-line-fixture-full-1600x1100.png`, crop `progress-line-fixture-1256-250-344x190.png`, "Survey: 24 of 62 RAWs, about 2 min left" |
| 5 | Tests, clippy, fmt | see section 6 | |

Mutations (`qf-survey/mutate.py`, summary `qf-survey/mutate.txt`): eight wrong fixes, each applied alone, each
compiled and failed its test, each file written back byte for byte: M1 the reader's closest gap only; M2 the
fixed 720 s deadline; M3 a stall timer that never runs out; M4 no Stop on the host; M5 fitting only with the
rule on; M6 the sweep's width unused; M7 no band on a sweep seed; M8 the pass not ended at the give-up. (The
script's first tally read the mixed-encoding logs wrongly; the outcomes are from the logs; its first run's M1
did not compile through the crate's broken example and is replaced by the second run.)

## 6. Commands and exit codes

Environment for every cargo run (`C:\strehl-scratch\impl\qf-survey\test.ps1`): `CARGO_BUILD_JOBS=4`,
`CARGO_INCREMENTAL=0`, line-table debug info, NASM on PATH, `--locked`, never `-q`, the exit code taken before any
filter. Each run showed "Compiling" or "Checking" for the crate. Final round (`suite4.ps1`, 10:33 to 10:44, head
`7305276eb` plus the uncommitted give-up words and pass end, committed after):

| Command | Exit | Result |
| --- | --- | --- |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | 0 | clean |
| `cargo fmt -p strehl-ui -- --check` | 0 | clean |
| `cargo test --locked -p strehl-ui` | 0 | 2030 passed, 0 failed, 65 ignored |
| `cargo test --locked -p strehl-ui -- survey_fit_tests --nocapture` | 0 | 11 passed, 1 ignored (the RAW simulation) |
| `cargo test --locked -p strehl-cli --lib -- survey_cmd` | 0 | 23 passed |
| `cargo build --locked -p strehl-ui` | 0 | the scratch desktop (`bin\ui\Strehl.exe`, SHA-256 `7b1ba042...e3fa`) |
| `cargo test --locked -p strehl-cli --lib --bins --tests` (10:04) | 101 | 671 passed, 14 failed: 13 in `merge_cmd` needing private files or variables (`STREHL_M194G_BRIDGE_PRIVATE_OUTPUT`, `STREHL_DEFECT=off`, missing files), untouched; 1 mine, a wrong expectation in `a_clean_cluster_is_found_as_before` (grid pairs inside the cluster are pairs), fixed and passing since |
| `cargo test --locked -p strehl-cli` (10:00) | 101 | does not compile: example `native-cfa-develop` (`experiments/raw-quality-2026-10-27/...`, missing field `body` in `image_out::Tone`), not touched here |
| `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings` | 101 | 8 errors in the lib, in `image_out.rs`, `merge_cmd.rs`, `focus-step-cmd.rs`; none in `survey-cmd.rs` (0 lines name it) |
| `cargo fmt -p strehl-cli` (applied, 10:03) | 0 | reformatted nine untouched files, which were restored with `git checkout --` (the base is not fmt-clean for this crate); `survey-cmd.rs` and its tests are in rustfmt's form |
| `strehl survey <night 11 A5 survey> --json <scratch> --decodes 4` (this build, debug) | 0 | section 5, 2c |
| `the_sweep_curve_width_simulated_from_raws` with `QF_RAW_RUN` night 11 (187.5; 45) and the dragonfly stack on D: (20), read only | 0 | section 4 |
| `python -I qfdrive.py ... price price`, `... stall2b pass`, `... silent2 pass`, `... fixture fixture` | 0 | section 5; `qf-survey/ui-runs.txt` |
| `python -I mutate.py` | 0 | section 5 |

The scratch desktops ran from `C:\strehl-scratch\impl\qf-survey\bin\ui\Strehl.exe` (this branch's debug
build) through `qfdrive.py`: Capture settings, receiver config and registry written by the script, a scratch
`LOCALAPPDATA`, library and output, no `STREHL_*` inherited, every path checked under
`C:\strehl-scratch\impl\qf-survey`; the host was `qfhost.py` on 127.0.0.1 (no camera, plugs or holds; it copies
two of night 11's RAWs, read only, for the test pair). Never the installed Strehl, the owner's window, settings,
receiver or host.

## 7. Risks and what is not done

- The seed's second point is a simulation, not the rig's live view; the band (1.5 either way) is ARGUED from two
  points. A sweep far off makes a coarse grid (seed too high) or a long survey (too low); the reader's fallback
  and the lens memory (the width is remembered after the first pass) limit the cost. The rig pass reads it.
- The reader's fallback decodes every long frame when the cluster is short (as the no-cluster path did before):
  night 11's took 692 s in a debug build. The product's release read is faster; `MEASURE_TIMEOUT` is 300 s. Not
  timed here (no timings in this lane). It happens only when a survey was planned far from the real width.
- The deadline can now be longer than before (at most about 1,032 s plus warm-up against 720 s), and shorter for
  small surveys (an ordinary 60-frame survey gets about 1.5 x 150 + 60 s). The host's timing read 8 to 9 % under
  the rig on day 10 and night 11; slower links or a slow receiver would show as a deadline failure with its
  count.
- The stall timer reads `completed` and the lens position: a host that took a RAW but reports it late shows as a
  quiet minute. At 1.3 s frames 60 s is about 20 frames' time.
- With the exposure rule on, `fit_survey` fits against 720 s where `plan_survey` fitted 360 s: longer shutters can
  stand (less left out). Behind its switch, off by default.
- The aperture comparison's window (`cluster_window` at `survey_w0`) spans 4.8 w0, inside a banded cluster's 7.2:
  it reads the middle of the cluster. Not exercised on RAWs.
- Not done: the readout does not flag a width read from fewer than four RAWs a width (the band is designed to
  keep four; a flag would change what the owner sees: a question).
- Pre-existing, not this lane's: `cargo test -p strehl-cli` and its clippy fail on main code outside
  `survey-cmd.rs` (an example `native-cfa-develop` that does not compile, `image_out.rs` and `merge_cmd.rs`
  lints, 13 lib tests needing private files or variables); `cargo fmt -p strehl-cli -- --check` reports nine
  untouched files. The lane's own files are clean (section 6).

## 8. The rig pass: the run sheet for the next pass (the root's; not run)

Rewritten after rig day 12 part 3 refuted the lens-memory path, the review's fix and this lane's check of it
(section 11). PC payload only: a candidate desktop built from `impl/qf-survey` at the check's head; the Pi as
installed. The weevil at the close-up as on day 12 (lens at 62,000), f/8, four-shot, the lamp warm; a scratch
lens memory with no entry in the 56,000 to 58,000 bins. Three passes, the second and third from the lens memory.
About 45 minutes. Only the root drives the rig.

**At every end** (a pass finished, failed, given up or stopped; the desktop closed or crashed): check the host is
idle (`capture.state.phase` not `capturing`; Stop it by hand if it is), then switch the lamp off and cut the
camera's plug. A calibration leaves both on with no time limit; nothing in this fix switches them.

Read in each pass: `pass.sweep_curve_width` (pass 1), `pass.survey_plan` (`source`, `w0`, `cluster`, `raws`,
`seconds`, `deadline_s`), the readout's Sharp depth row and its source words, `step.fallback` and `step.held`
(absent when all is well), the aperture row, the control (f/8 even against odd), the camera's aperture after the
pass. Copy each survey's folder to scratch read-only before the next pass starts (the pass deletes it at the next
calibration).

| Pass | Confirms | Refutes |
| --- | --- | --- |
| 1, sweep seed (from 62,000) | `source` "sweep", curve 750 to 1,000, `w0` 100 to 140; cluster 55; the source words "dense cluster: 55 to 63 positions spaced about 26"; Sharp depth 106 to 124 (day 12: 114.1); step 15 to 17; no `fallback`, no `held`; the journal `complete` before `deadline_s` | a `fallback` or `held`; a dense set under 45; a width outside 100 to 130 |
| 2, lens memory | `source` "lens memory", `w0` equal to pass 1's reading; cluster 41 at about `w0 / 4`; "dense cluster: 35 or more positions"; Sharp depth within 5 % of pass 1 (the replay of day 12's pass 2 read 118.0 against 114.1); no `fallback`, no `held` | "the dense cluster gave no width"; a dense set under 30; a width more than 7 % from pass 1; any `held` line (the rule caught a fall-back: the camera's plan is safe, but the cluster fix is refuted) |
| 3, lens memory | `w0` equal to pass 2's reading; as pass 2; Sharp depth within 5 % of pass 2 | a width over pass 1's by more than 6 % (a ratchet); the faults of pass 2 |

The aperture in every pass: f/8 kept and left on the camera; f/5.6 `fine` 0.70 to 0.86 and f/11 0.74 to 0.90 of
f/8; the control (f/8 even against odd) passes, 0.95 to 1.05, in all three (on day 12 it failed only on the
ratcheted pass 3). Refutes: another aperture chosen or left; a failed control on a pass whose survey read no
fall-back.

Then: the three survey folders kept and replayed offline (`day12_runs.py` for the cluster found; the reader for
the width from the cluster against every long position). Restore: plan, exposure (ISO 100, 1 s, f/8, four-shot)
and lens as found, read back before power-off; the test desktop closed; lamp off; camera plug cut, 0 W read;
the kept folders off `D:`.

## 9. What a reviewer should attack

- The seed (section 4): two points, one simulated. Is the simulation's preview (quad mean, box reduction, tone)
  close enough to the camera's live view at the close-up? Check `curve_width` against the half-height measure
  the review prefers; a sweep that extends (65 positions) or is cut at a lens end.
- `dense_run`'s second pass: construct a survey where a larger gap passes the median test but is not the cluster
  (grid long-only positions closer than twice a gap that exists elsewhere), and an old survey that read a
  cluster before and now reads another. The control test keeps the first-gap run whenever it has five shots.
- The reader's fallback on `width_low`: a subject with genuinely wide tiles beside narrow ones; does falling back
  to every long position change a survey that was right before?
- The deadline's model: 1.5 x host timing + 60 s against a slow Wi-Fi receiver or a long first approach; the
  60 s floor of the stall timer against a long shutter (8 s frames give five intervals of about 50 s).
- The Stop at a give-up: only the run judged the one asked for, only for a minute; is there a case where the
  host has moved on to another run of the owner's at that sequence?
- The pass ending at the give-up (new): it no longer waits for four-shot to be set again before it reads
  "failed"; the calibration's restore still runs. Check "Run the rest" after such a failure.
- The price line: it reads the lens memory every 5 s and fits a plan; a plan's range of 0 to 65,535 would plan a
  large grid every 5 s (the fit caps it, but the work is not timed here).

## 10. Check of the follow-up (`b1b1512d8`, the review's `a9e49349f` and follow-up)

Roles swapped: this lane checked the reviewer's delta. Brought up with `git merge --ff-only impl/qf-review-survey`
(exit 0); the check's changes are on top.

### Verdicts

1. **The geometry's simulation: the port is faithful; the reference and the emulation are not neutral (lowered).**
   - The port (`reviews/qf-survey/replay_step.py`) matches `step_from`, `half_width` and the constants
     (`PEAK_OVER_FLOOR` 6, `MIN_TILES` 30, `survey-cmd.rs` 119-120) line for line (VERIFIED by reading; the
     reviewer reproduced the engine's 88.567 and 125.785).
   - The emulation reads each planned cluster on night 11's long frames, 45 apart outside the 9-unit core: the
     "41 x w/4" at 31.5 was read as 32 frames at 45 (its own `sim-geometry2.txt`). It measures the span effect,
     not the density of the plan.
   - The reference is not neutral. Synthetic curves of known width, read by the same port (`qf-survey/density.py`,
     `density.txt`; a Gaussian core with a broad defocus pedestal of 0.1, which reproduces both night-11
     relations: the old cluster 6.7 % and the emulated 41 x w/4 1.5 % under every long position, against
     6.6 % and 1.8 % on the RAWs): every long position 45 apart reads **+4.7 %** over the true width (+3.8 to
     +7.8 % over four shapes); the old 25 x w/5 reads -2.3 %; the planned 41 x w/4 **+0.7 %** (emulated at 45:
     +3.1 %); the seeded 55 x w0/4.5 +0.4 %. DERIVED: the close-up's true width is about 120, and the new
     clusters will read about 120 to 121 on the rig, not the review's 123.5. The decision's target ("within 5 %
     of every long position's 125.8") is met, but by the clusters reading the truth while the reference reads
     high: steps come out about 4 % finer than the every-long readings the owner's recent plans used (17 either
     way at the close-up; 120 / 7 = 17.1).
   - Placement: the chosen 41 x w/4 was read on RAWs at one centre (60,990); 37 x w/4 at three (-2.5 to +1.3 %).
     The synthetic readings move the subject at random over 40 placements; the spread is inside the numbers above
     (ARGUED; the dump is gone, not re-made).
   - The owner's ordinary magnification (width 45 to 58, range 1,350): the clusters fit (450 to 696 units). The
     synthetic readings in widths are the same as at the close-up (+0.7 to +0.9 % for 41 x w/4). Every long
     position there is about one frame a width and reads **+15 to +34 %**: a fall-back at 1x is coarse. It is
     reached only when the cluster spans under six of its widths (a remembered width under about 0.6 of the
     truth). ARGUED; no 1x RAWs exist.
   - Tuned to one survey: yes. Every constant (41, w/4, 55, w0/4.5, six widths) comes from night 11's subject;
     the rig pass is on the same subject, so it does not test another. The mechanism (the floor percentile over
     the window, sampling at the peak) is in units of the width (ARGUED general).
2. **The plans: confirmed, the flagged case is near-unreachable and self-correcting.** Every case in
   `plans-old-new.txt` fits 648 s (largest 608 s, day 10 at 45) and its deadline (1.5 x + 60 s + warm-up). The grid
   is thinned only for the close-up with no width and no seed (67.5 units, under the width: the depth census is
   not starved). That case needs no lens-memory entry and no sweep seed: `curve_width` gave 218 to 249 tiles on the
   close-up (the simulation and the stand-in), against the 8 it needs, so it takes a sweep that reads almost
   nothing. The next pass corrects it: it remembers 138.8, plans 41 x 34.7 (1.15 of the truth) and reads within
   about 1 % (DERIVED from the model). Its step 19 against 17 is width / 6.3, inside the edge (width / 3.6).
3. **`step.fallback`: confirmed additive.** `StepJson` derives `Serialize` only; nothing in the workspace
   deserialises it into a type (`grep StepJson` outside `survey-cmd.rs`: none); the desktop reads `step.width`,
   `suggested_step` and `coherent` from a `Value`, and the field is skipped when absent, so a survey with no
   fall-back writes the JSON of before. No per-photograph state holds it (rule 56 not engaged). Nothing renamed.
4. **The stop-once-named watch: bounded and safe, but its guessed Stop was still sent; the owner's Stop had the
   defect (fixed here).**
   - Bounded: dropped when `Lost`, or after the Stop's 60 s wait (now tested); it cannot stop another run once
     named (the number is the host's, the guard as before). Camera at each end: as before (on; nothing switches
     power).
   - Defect: `OwnRun::by_request()` is true for every run the desktop sends (the request id is never empty), and
     the give-up still set the guessed `stop_sequence` beside the watch. So did the owner's Stop
     (`stop_calibration`), with `discard_sequence` too. **What went wrong for the owner:** a Stop (or a give-up)
     after the survey's request was sent and before the host started it left a guessed number (the host's, plus
     one). If the request then failed and the owner's next run took that number within a minute with the same
     manifest kind and positions (a calibration's test pair `[at, at]` or survey from the same sweep), that run
     was stopped and its RAWs deleted once finished. Stacks are never touched (`judge`: kind `plan` is not ours;
     `remove` refuses a stack). Reproduced: `a_stop_before_the_survey_is_named_waits_for_its_name` fails on the
     follow-up's code, "owner true: the Stop went to another run" (exit 101).
   - Fix (small, certain): with a host that names its runs (`capabilities.run_request`) and the survey not yet
     named, the owner's Stop and the give-up use the watch only, never the guess; once named, the Stop goes to the
     named number and, for the owner's Stop, its RAWs are deleted (`stop_unnamed` carries that). An older host
     keeps the guess, as before. Not fixed: one `stop_sequence` slot, so two give-ups within a minute keep only
     the later Stop.
5. **The owner's lines with the new counts (scratch instance, the lane's stand-in): confirmed.** Price, nothing
   remembered: "up to 238 single RAWs, about 10 min (...)"; 126 remembered: "about 123 single RAWs, about 5 min
   (sharp depth 126 units, remembered here)" (crop `qf-survey/check-price126-1256-260-344x180.png`). A seeded pass:
   `survey_plan` 110 RAWs, cluster 55 x 33.1, deadline 498 s, "Survey: 0 of 110 RAWs, about 5 min left" to "40
   of 110", stalled: "The survey: no new RAW for 60 s (40 of 110 taken). The camera host is asked to stop it; its
   RAWs are not read", host ops `stop` then `pixel_shift`. A remembered 126: 94 RAWs, cluster 41 x 31.5, deadline
   426 s, the same ends (`qf-survey/check-ui-runs.txt`).
6. **Its tests: two breaks of my own, both survived; tests added, both caught now.** X1 the unnamed watch never
   ends (its wait ignored): `survey_fit_tests` 15 passed, exit 0. X2 the fall-back threshold at five widths: 
   `survey_cmd` 25 passed, exit 0. Added `the_watch_of_an_unnamed_survey_ends_with_its_wait` and spans 5.0, 5.5,
   5.99 in `every_long_position_replaces_a_cluster_that_reads_low_or_nothing`; rerun: both fail, exit 101, files
   written back byte for byte (`qf-survey/mutate-check.txt` before, `mutate-check-after.txt` after).

### What this check changed

- `capture-workspace.rs`: `stop_unnamed` carries a delete flag; the give-up and `stop_calibration` use the watch,
  not the guessed number, for an unnamed survey on a host that names its runs.
- `capture-survey-fit-tests.rs`: `a_stop_before_the_survey_is_named_waits_for_its_name` (the owner's Stop and the
  give-up), `the_watch_of_an_unnamed_survey_ends_with_its_wait`. `survey-cmd-tests.rs`: the 5 to 6 width cases.
- `qf-survey/qfdrive.py`: `QF_REMEMBER` (a remembered width in the scratch lens memory). `density.py`,
  `mutate_check.py` and their outputs. Section 8 rewritten.

### Commands and exit codes

| Command | Exit | Result |
| --- | --- | --- |
| `git merge --ff-only impl/qf-review-survey` | 0 | to `b1b1512d8` |
| `python -I density.py density.txt gauss,lorentz2,tail0.1,tail0.2` | 0 | point 1 |
| `cargo test --locked -p strehl-ui -- survey_fit_tests::a_stop_before` on the follow-up's `capture-workspace.rs` (copied in, then restored: SHA-256 `76151648...` before and after) | 101 | "owner true: the Stop went to another run" (the command sent: Stop) |
| `python -I mutate_check.py` before the new tests | 0 | X1, X2 survived (exit 0 each) |
| the same after | 0 | X1, X2 each fail one test (exit 101) |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | 0 | clean |
| `cargo fmt -p strehl-ui -- --check` | 0 | clean; `rustfmt --edition 2024 --check survey-cmd-tests.rs` 0 |
| `cargo test --locked -p strehl-cli --lib -- survey_cmd` | 0 | 25 passed |
| `cargo test --locked -p strehl-ui` | 101, then 0 | first: `frame_trace::...writes_once` (wall-clock, under load; the review saw it); alone exit 0; full rerun 2035 passed, 65 ignored |
| `cargo build --locked -p strehl-ui` | 0 | scratch desktop SHA-256 `c6c84aa0...96f3f5` |
| `python -I qfdrive.py ... chkprice price`, `QF_REMEMBER=126 ... chkprice126 price`, `FAKE_STALL_AT=40 ... chkseed pass`, `QF_REMEMBER=126 ... chkmem pass` | 0 each | point 5 |

### For the architect

- Ready for the rig pass with section 8 as written. The rig reads the live curve, the clusters' readings on a
  real banded cluster and the passes' agreement.
- The target: the clusters read the true width, about 4 % under the every-long readings of recent surveys (point
  1). Accept, or not.
- The camera and lamp stay on after any calibration with nobody there: still the owner's call.

## 11. Check of the rig-day-12 fix (`e65882bbe`, the review's `2 g + 2` and ratchet rule)

Brought up with `git merge --ff-only impl/qf-review-survey` (exit 0). The `target` folder and this lane's scratch
had been cleared by housekeeping: rebuilt (each run showed "Compiling" for the crates); no quiet flag.

### Verdicts

1. **The cause: reproduced; rounding is the trigger here, not the whole story.** From the kept journals (read
   only; `qf-survey/day12_runs.py`, `day12-runs.txt`), the finder ported: ap-pass2 takes 7 (gaps 28 and 29,
   double gaps 57 over the old limit 56), after `2 g + 2` 37; ap-pass3 10 (double gaps 73 over 72, a grid frame
   1 unit from a cluster frame making the smallest gap 1), after 39; ap-pass1 61, pass1 62, pass2 61 either
   way; the noon pass3 36, after 37 (MEASURED). Not the whole story: the run is found at the first gap that
   passes, and a grid long frame between two cluster positions splits a gap into `d` and `s - d`. At such a
   smaller gap the limit falls short of the double gaps elsewhere, whatever the rounding.
2. **`2 g + 2`: refuted as complete; fixed here.** The property test
   `the_cluster_finder_takes_every_planned_cluster_whole` plans every survey the planner can make (widths 30 to
   400 every 0.7, both cluster geometries, the grid at 1, 1.25, 1.5 and 2 times `w0`, two ranges, three
   busiest places, four fractional offsets; positions rounded and clamped as sent; 66,304 cases) and reads each
   through `classify`. On the review's code **3,140 cases (4.7 %) lost part of the cluster**, every width and
   both geometries, some keeping 5 of 54 single frames. The fix (`survey-cmd.rs` `dense_run`): a run found is
   grown outward while the next gap is at most twice the run's own median gap plus 2, repeated until it stops
   growing (a first run can be mostly split pieces). Result: **0 of 66,304**; nothing beyond one double gap of
   the cluster's ends; outside the cluster the grid's long frames lie eight or more spacings apart, so no second
   run joins (ARGUED, and none found). The day-12 replays are unchanged (37, 39, 61, 62, 61, 37). Reader test
   `a_cluster_split_by_grid_frames_is_found_whole`: without the growth 47 of 51 single frames are missing.
3. **The ratchet rule: sound; wiring now tested end to end; the first calibration is the gap.**
   - The 2.5 threshold is taken on the fall-back's own (high) reading over the planned grid, so it errs by the
     over-read: a grid of about 2.4 true frames a width can pass, over-reading about 5 to 7 % (night 11's
     curve; `density.txt`). Such a width is remembered and the next pass's 41-frame cluster, planned 5 to 7 %
     wide, reads near the truth: no runaway (ARGUED).
   - `a_held_width_reaches_the_plan_and_never_the_lens_memory` drives the engine's result through the
     workspace and the pass: with 114.1 remembered and 146.3 read from 1.28 frames a width, the plan's width
     is 114.1, the readout says "114 units, held: the survey read 146 from too few frames; not remembered", and
     the lens memory still seeds the next pass with 114.1. The review's tests did not cover the wiring (Y1, Y2
     below survived them).
   - The first calibration with no memory and no sweep seed (the default 45): the held reading is used as it
     is, not remembered. At the close-up that is a fall-back from a grid thinned to 67.5 (2.06 frames a width),
     reading about 139 against about 120: one capture's step about 15 % coarse (19 against 17, still width /
     6.3). The readout says "139 units, from too few frames; not remembered". Reachable only when the sweep
     gives no curve width (8 tiles needed; the close-up gave 218 to 249) or a seed under 45. Not changed: capping
     it by the cluster's own (low) reading would make a finer, longer stack; for the architect.
4. **The replays: explained; the fall-back is harmless where it can now be reached.** The port's median index is
   Python's `round`, half to even; the engine's `percentile_sorted` rounds half away from zero. With an even
   tile count the two take neighbouring widths, the port's the lower: 117.8 against 118.03 (ARGUED from the
   code; the dump is gone; the sign agrees). Every long position on these plans reads 146 to 167 (1.0 to 1.3
   frames a width). After the cluster fix the fall-back is not reached on any plan the property test makes; where
   a cluster still gives nothing (a stale memory under about 0.6 of the truth), the ratchet caps the step at the
   planned width and keeps the memory. The default path above is the one place it is not capped.
5. **Breaks of my own** (`qf-survey/mutate_day12.py`, `mutate-day12.txt`; each file written back byte for byte):
   Y1 the lens memory written with the held width, Y2 the hold never capped by the planned width: both
   **survived** the review's tests and fail `a_held_width_reaches_the_plan_and_never_the_lens_memory` (exit
   101). Y3 the run not grown (the review's fix alone), Y4 grown once: both fail the property test (exit 101);
   Y3 also fails the reader's own new test.

### What this check changed

- `crates/strehl-cli/src/survey-cmd.rs`: `dense_run` grows a found run by its own median gap until stable.
- `crates/strehl-cli/src/survey-cmd-tests.rs`: `a_cluster_split_by_grid_frames_is_found_whole`.
- `crates/strehl-ui/src/capture-survey-fit-tests.rs`: the property test; the ratchet's end-to-end test.
- `crates/strehl-ui/src/capture-tools.rs`: `EngineJob::finished` (test only).
- `qf-survey/day12_runs.py`, `finder_case.py`, `mutate_day12.py` and their outputs; section 8 rewritten.

### Commands and exit codes

| Command | Exit | Result |
| --- | --- | --- |
| `git merge --ff-only impl/qf-review-survey` | 0 | to `e65882bbe` |
| `python -I day12_runs.py <six kept runs>` | 0 | verdict 1 |
| `cargo test --locked -p strehl-ui -- survey_fit_tests::the_cluster_finder --nocapture` on the review's code | 101 | 3,140 of 66,304 |
| the same with the growth (once; until stable) | 101; 0 | 16 of 66,304; 0 |
| `cargo test --locked -p strehl-ui -- survey_fit_tests::a_held_width --nocapture` | 0 | both paths |
| `python -I mutate_day12.py` | 0 | Y1 to Y4 each fail a test (exit 101) |
| `cargo test --locked -p strehl-cli --lib -- survey_cmd` (without the growth; with it) | 101; 0 | 47 of 51 missing; 27 passed |
| `cargo test --locked -p strehl-cli --lib -- aperture_check` | 0 | 18 passed |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | 0 | clean |
| `cargo fmt -p strehl-ui -- --check`; `rustfmt --edition 2024 --check` on `survey-cmd.rs` and its tests | 0; 0 | clean |
| `cargo test --locked -p strehl-ui` | 0 | 2040 passed, 65 ignored |

### For the architect

- Ready for the rig pass with section 8.
- The first calibration with no memory and no sweep seed uses a sparse fall-back's reading uncapped (one
  capture, about 15 % coarse at the close-up; rare). Cap it by the cluster's own reading (finer, longer), or not.
