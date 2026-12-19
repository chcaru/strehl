# Review of lane qf-survey (Q7: the close-up calibration survey finishes)

Reviewer `qf-review-survey`, 2026-12-18. Branch `impl/qf-review-survey`, based on the lane's head `754ed6e43`
(lane base main `f145d884d`). Scripts, results and crops are in `reviews/qf-survey/`.

**Verdict: ready for the rig pass**, with the review's one fix (section 9) and the expectations in point 9
changed. Nothing found makes a width wrong in the direction that loses detail by more than about 12 %, and
that only on paths the rig pass does not take. Decisions for the architect are in section 10.

## 1. The width (verdict: confirmed, with one defect corrected)

Method. A scratch patch (never committed; `reviews/qf-survey/dump-scratch-only.patch`) made `strehl survey`
dump every long frame's 32 px tile energies and the subject mask at each long position, from night 11's
read-only A5 survey, then stop. `replay_step.py` ports `step_from`, `half_width`, `percentile_sorted` and the
lane's fall-back line for line. The port is exact: the engine's own readings in the dump, cluster 88.567 and
every long position 125.785, are reproduced to the last digit (VERIFIED). Results:
`reviews/qf-survey/exp-n11.txt`.

Commands: `strehl survey <A5> --json <scratch> --decodes 4` with `QFR_DUMP` (release build of the lane's head
plus the dump patch, no LTO), exit 0; `python -I experiments_n11.py dump/n11.json`, exit 0.

- **The cluster's own reading on night 11 is 88.6 units from 79 tiles, flagged low (span 2.48 widths).** The
  fall-back then reads 125.8 (step 17) from 208 long positions. The grid alone (183 positions, no cluster
  frames) reads 126.3 (step 18). Day 10's survey read 126.2 (step 18). MEASURED.
- **Sound, not lucky, but the estimator depends on sampling.** Dropping frames at random raises it: 10 %
  dropped 126.8 to 132.0 (step 18), 25 % 132.0 to 142.5 (steps 18 to 20), 50 % 142.5 to 178.0 (20 to 25),
  60 trials each. The grid thinned: every 2nd 147, every 3rd 165, every 4th 201, every 6th 285. The
  half-height width over-reads once the spacing nears the width (MEASURED). Step 17 sits on the edge
  (125.8 / 7 = 17.97): read 17 or 18.
- **The fall-back forced off** gives 88.6 (step 12). **Forced on** gives 125.8, identical to the reader
  before the lane, which never found the cluster at the close-up and read every long position (same set,
  same mask: VERIFIED by the port).
- **Short clusters read low, and the flag misses the milder cases.** A cluster of every long within a
  window centred on 60,990: span 216 reads 86.4 (low, falls back), 400 reads 103.2 (low, falls back), 500
  reads 111.3 (4.45 widths: not flagged, used, step 15), 600 115.3, 907 118.9, 1,200 121.2 (MEASURED). The
  flag compares the span with the cluster's own, biased reading, so a cluster of 4 to 7 widths is used
  while it reads 6 to 12 % under the every-long reading. That errs fine (more planes, longer stacks), not
  coarse. Placed elsewhere along the subject (grid-only windows of 600 and 907 units from 56,500 to 61,500)
  the reading stays 116 to 132 (steps 16 to 18); off the subject it gives no width.
- **Defect, corrected (section 9): a cluster that gives no width does not fall back.** The core shortened to
  6 to 20 of its 9-unit positions (40 to 153 units) gives no width (0 to 14 tiles). The lane's reader then
  returns no width where the reader before the lane read 125.8. In the product a pass then starts a second
  step survey at 32 units (`capture-workspace.rs` 1571-1593). This path is reachable whenever the planned
  cluster spans under about 1.3 true widths: a stale lens-memory width under about 0.27 of the truth, or the
  default 45 with no sweep seed at a width over about 170. With the fix the reader falls back and reads
  125.8.
- **Can the fall-back return a confident wrong width where today's code would have refused?** Today's code
  never refused. It used a low-flagged cluster's (under-)reading, or every long position. On the close-up
  surveys (grid positions inside the cluster) the fall-back is exactly today's reading. Where today's code
  found a clean cluster and used its low reading, the fall-back now reads the grid. When that grid's
  spacing nears the width, it over-reads. Planned at night 11's range with a remembered width of 0.5 or 0.6
  of the truth, the grid is 63 or 76 units (2.0 or 1.67 frames a width). By the thinning curve above, the
  fall-back then reads about 130 to 139 (steps 18 to 19) against 126 (DERIVED). A thinned grid (the fitted
  default) adds a few percent the same way. This is the one coarse-direction risk found, bounded at about
  +12 %.
- **Earlier surveys.** Only night 11's survey has RAWs. Day 10's has its journal and manifest
  (`caps\day10\calibration\stack-1797538211272-115392`). Night 7's, the night-3 beetle's and the 2026-11-23
  weevil-b and pronotum surveys have result JSONs only: their RAWs and journals are gone. No survey-kind run
  is in `D:\StrehlCaptures`. `replay_classify.py` (old and new `classify`/`dense_run`, ported) on the
  journals:
  - Night 11: before, no cluster (3 shots at 5); now 28 shots, 60,882 to 61,102 at 9. The new reading
    125.785 (step 17) equals the old one (VERIFIED by port and by the lane's engine run).
  - Day 10: before, no cluster; now 28 shots, 59,994 to 60,215. Its old reading (126.23, step 18, every
    long position) is kept whenever its cluster reads low or nothing. Same subject and geometry as night
    11, whose cluster read 88.6 and low: ARGUED the same. Not measurable without its RAWs.
  - Night-3 beetle (every long position, 61 at 45, 136.3) and night 7 (every long position, 53 positions,
    57.5): no journals to replay. If their clusters were found now, the beetle's (216 units against 136)
    falls back to the same reading (ARGUED). Night 7's cluster (216 units against 57.5, 3.8 widths) by the
    night-11 curve reads about 50 and is not flagged, so it gives step 7 where the record gave 8 (DERIVED,
    finer).
  - Weevil-b and pronotum (clusters found then, 161 and 192 units against 46.6 and 72.3): by today's flag
    both are low, so the new reader would read every long position instead. Their RAWs are gone, so this
    is not measurable.

## 2. The seed (verdict: lowered)

`W^2 = 508.6^2 + (5.719 w)^2` passes through its two points exactly (VERIFIED: 570 gives 45.0, 882 gives
126.0). Planned at night 11's range (a temporary test, printed only, then
removed; its lines are in `reviews/qf-survey/seed-sensitivity.txt`):

| Seed / truth | w0 | Cluster | Span (true widths) | Frames a true width | Grid | RAWs | Host s | Deadline s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.5 | 63 | 55 x 8.4 | 3.60 | 15.0 | 63 | 254 | 645 | 1,028 |
| 0.7 | 88 | 55 x 11.8 | 5.04 | 10.7 | 88 | 200 | 513 | 829 |
| 1.0 | 126 | 55 x 16.8 | 7.20 | 7.5 | 126 | 159 | 413 | 679 |
| 1.3 | 164 | 55 x 21.8 | 9.36 | 5.8 | 164 | 138 | 361 | 602 |
| 2.0 | 252 | 55 x 33.6 | 14.4 | 3.75 | 252 | 113 | 300 | 509 |
| 3.0 | 378 | 55 x 50.4 | 21.6 | 2.5 | 378 | 96 | 258 | 447 |

- Every case fits and finishes by the host's timing. At 0.5 the plan fills 645 of 648 s; at night 11's real
  pace (2.96 s a frame) 254 RAWs take about 750 s, inside 1,028 s (DERIVED).
- The reading (by the night-11 curves above): at 0.5 the cluster spans 3.6 widths and reads about 107. Its
  span over that is 4.2, so it is used (step 15, finer). At 0.7, about 115 (step 16). From 1.0 to 3.0 the
  cluster holds 2.5 or more frames a width over 7 or more widths. The grid at 45 (2.8 a width) read 126,
  so these read about right (DERIVED, not measured on a cluster of those spacings).
- **The floor of four long frames a measured width holds only within the band.** It holds for a seed up to
  1.875 times the truth; at 2.0 it is 3.75, at 3.0 2.5. No floor stops that; `SWEEP_SEED_MAX` 400 caps the
  seed only. The cost found is small: the reading stays near right at those spacings. The under-sampling
  the log feared appears only on the fall-back's grid (section 1).
- **Near the floor term the seed is steep.** Curve 570 gives no seed, 600 gives 55.7, 650 70.8, 700 84.1. The
  first point (570 for 45) is the threshold itself, so a first calibration at an ordinary magnification
  whose live curve reads a little over 570 seeds a banded cluster. At the owner's 1x range a curve of 600
  plans 102 RAWs (273 s) against 81 (210 s) before. The width is not harmed (the cluster is finer), but
  "ordinary plans exactly as before" holds only with a remembered width or a curve at or under 570 (see
  point 6). The second point is a simulation; the live close-up curve is UNVERIFIED until the rig pass.

## 3. The fitted frame count (verdict: confirmed, with a note)

`fit_survey` (rule off) spaces the grid 1.25 to 6 times `w0` and keeps the cluster whole. Grid longs and
shorts go together (shorts stay at every second grid position and at the ends). Night 11 at 45: 300 to
245 RAWs at 56.2. The census loses pairs in proportion (about 92 to about 74, DERIVED). The in-focus range
and the fall-back are read from a coarser grid: by section 1 the fall-back's width rises a few percent at
56 units, and steeply past about 0.7 of a width. The margins (`3 x spacing` below, `2 x spacing` above in
`survey_grid_with`) grow with the spacing, so a thinned grid spends frames outside the range. With the rule
on, the long shutter is shortened first (1.3 to 0.4 s, all 300 kept); the body is then read at 0.4 s. If
the plan still does not fit at 6 x, the 6 x plan is returned and its words still say it was fitted to
finish (not reached on any input tried).

## 4. How the survey ends (verdict: confirmed; the Stop cannot hit another capture)

| End | Wait bounded by | Sent to the host | Camera and lamp after |
| --- | --- | --- | --- |
| Finished | the plan's deadline | four-shot (`pixel_shift 4`) after the read | on (survey sent `keep_power_on`) |
| Deadline (`watch_survey`, workspace 1754-1812) | `deadline_s` from Start | Stop if the run is seen capturing within 60 s; four-shot once idle (Restoring, 405 s) | on |
| Stall (no new RAW, lens still, 60 s or 5 intervals) | 60 s or more after the last progress | the same | on |
| Host not answering | stall timer on stale state, 60 s | Stop only if it answers within 60 s; else nothing. The survey runs on to its end on the host | on; the host's `camera_safe` cuts a camera that stops answering, with managed power |
| Owner's Stop (`stop_calibration`, 1866-1888) | immediate | Stop (60 s window); the run's RAWs deleted | on |
| Desktop closed | nothing waits | nothing: the survey runs to its end on the host | on |

- **The Stop only reaches the survey.** It is sent only while the host reports the same sequence number
  capturing, and while `Asked::judge` says Mine: kind `survey`, the exact focus positions, one RAW a plane,
  and a manifest written after the request (`capture-own-run.rs` 81-118). A stack or a scheduled stack is
  kind `plan` (NotMine). Any later run has a higher sequence number, which clears the Stop
  (`capture-workspace.rs` 1101-1119). Refuted as a risk (ARGUED from code). Mutations R2 and R3 (section 6)
  exercise the watch.
- A give-up before the host has reported the survey's sequence sends no Stop at all, as before the lane. If
  the request was delivered, the host can still start the survey afterwards and take it with nobody
  reading it. The words "is asked to stop it" are then not true. Not fixed (no certain small fix); see
  section 10.
- The stall timer is held off for as long as the host reports another run busy, but not past the plan's
  deadline. The real survey finishes 0.6 to 1.2 s after its last RAW (night 11 and day 10 journals: the
  `finished` event follows the last `capture_buffered`), so no false stall waits at the end. Frame gaps
  were 2.9 s median, 3.6 s at most (MEASURED, `tail_times` on both journals).

## 5. The camera left powered (fact for the architect)

By the code, after a calibration (failed or finished) with nobody at the desk, **the camera, and with managed
power the lamp, stay on with no time limit.** The survey is sent with `keep_power_on: true`
(`capture-workspace.rs` 1411). On the host that clears both `light_off` and `camera_off` (`worker.rs`
1772-1775), and `run_stack` switches power only when they are set (`worker.rs` 2110-2133). Neither the host
nor the desktop has an idle power-down. The host cuts power only:
- on the owner's Shut down camera (`Action::Power`, `worker.rs` 1520-1521, `shut_down_camera` 225);
- at a clean host exit, the camera only and only if this host powered it (`clean_stop` 302-329);
- for a camera that stops answering after a failed command, with managed power (`camera_safe` 1192);
- by the watchdog after the host process dies;
- at the end of the next stack run with managed power.

A successful calibration followed by nobody pressing Start leaves the same: camera and lamp on. Without
managed power nothing is ever switched; the camera stays as the owner left it. The lane changes none of
this.

## 6. The claims (verdict: Pi payload confirmed; ordinary plans lowered; mutations corrected)

- **Pi payload unchanged: confirmed.** `git diff --name-only f145d884d..754ed6e43 -- crates/strehl-capture
  crates/strehl-raw-codec Cargo.lock Cargo.toml` is empty (exit 0). `strehl-capture`'s only workspace
  dependency is `strehl-raw-codec`; it depends on neither `strehl-ui` nor `strehl-cli` (VERIFIED,
  `Cargo.toml`). The desktop takes `strehl_capture::timing` from the Pi's crate, not the reverse.
- **Ordinary plans exactly as before: lowered.** True for a remembered width, for no sweep seed with the
  rule off, and for the rule on while the plan fits 324 s. Not true in three cases:
  - a first calibration whose live curve reads over 570 (section 2);
  - with the rule on, a survey between 324 and 648 s now keeps its long shutter, where it was shortened
    before. The rule's own cost line still uses the 360 s limit (`capture-exposure-rule.rs` 1203), so the
    two now disagree;
  - a survey over 648 s is thinned, where before it ran against 720 s.

  All the planned surveys the lane tested do come out as before (its test, rerun here: exit 0).
- **The lane's eight mutations: corrected.** Its tests pass and fail as recorded. Three of my own
  (`rmutate.py`, on the lane's head in a scratch worktree, file written back byte for byte):
  - R1, the fall-back never taken: **survived**: `survey_cmd` tests 23 passed and `survey_fit_tests` 11
    passed, both exit 0. No unit test covered the fall-back; only the manual RAW run did.
  - R2, the stall timer counting another run's RAWs as the survey's: **survived** (11 passed, exit 0).
  - R3, the plan's own deadline an hour late: caught by
    `progress_holds_the_stall_and_the_deadline_is_the_plans` (exit 101).

  The review adds tests that catch R1 and R2 (section 9).

## 7. The base (verdict: confirmed; no product defect)

On `f145d884d` in a scratch worktree, toolchain pinned 1.98.0 (`rust-toolchain.toml`):
- `cargo test --locked -p strehl-cli --no-run`: exit 101. The example `native-cfa-develop`
  (`experiments/raw-quality-2026-10-27/native-spectral-fusion/pilot/native-cfa-develop.rs` 156) misses the
  field `body` of `image_out::Tone`. A broken research example, not product code.
- `cargo test --locked -p strehl-cli --lib --bins --tests`: exit 101, 670 passed, 13 failed, 31 ignored.
  All 13 are in `merge_cmd`'s private controls (`native-green-probe`, `m194f`, `m194g`). They need an
  output folder from `STREHL_GREEN_PROBE_OUTPUT` or private files (`NotFound`). Test-hygiene defect: the
  m194f controls leave a folder in `%TEMP%` on every failing run. Mine (five) are deleted; 410 others from
  earlier runs remain.
- `cargo clippy --locked -p strehl-cli --lib --no-deps -- -D warnings`: exit 101, 8 errors. They are
  `needless_range_loop`, manual `chunks_exact`, `type_complexity`, `collapsible_if` and
  `large_enum_variant` in `image_out.rs` and `merge_cmd.rs`, and `neg_cmp_op_on_partial_ord` in
  `focus-step-cmd.rs` 195, which is deliberate NaN rejection (`survey-cmd.rs` allows the same). Style
  lints. `--all-targets` adds unused `mut` and dead code (`gatefloor.rs` `variance_warp`, `variance_crop`).
- `cargo fmt -p strehl-cli -- --check`: exit 1, nine files: `guide-tone`, `image_out`, `lib`, `merge_cmd`,
  `merge-ui-observer-tests`, `session-align`, `session-alpha-output`, `session-consumer`,
  `session-sampling`.

None of the failures is in `survey-cmd.rs`, and none is a product defect.

## 8. The UI (verdict: confirmed)

My own debug build (`bin\strehl-ui.exe`), my own scratch Capture settings, receiver config and registry
(`rdrive.py`), scratch `LOCALAPPDATA`, library and output, no `STREHL_*` inherited, the lane's `qfhost.py`
on 127.0.0.1. Each desktop was stopped through the control interface's `shutdown` (exit 0), the stand-in
by its own pid, and `tasklist` then showed no `strehl-ui.exe`. The installed Strehl and the owner's window
were never touched. Log: `reviews/qf-survey/ui-runs.txt`.

- Price, nothing remembered: "Survey at the plan's range: up to 228 single RAWs, about 9 min (no sharp
  depth remembered here: the sweep may set a wider one, and fewer RAWs)."
- Price, 126 remembered in the 60,000 bin: "about 107 single RAWs, about 5 min (sharp depth 126 units,
  remembered here)". Crop `price126-1256-260-344x180.png`: plain, under Calibrate's own note, nothing
  overlapping.
- A pass against the stand-in: sweep curve 992.6 (218 tiles), seed 149.0, cluster 55 x 19.9, grid 149,
  110 RAWs, 292.2 s, deadline 498.3 s (= 1.5 x 292.2 + 60: VERIFIED). The line ran "Survey: 0 of 110
  RAWs, about 5 min left" to "107 of 110, about 3 s left". The time switched to the measured pace after
  three RAWs (the stand-in takes 1 s a RAW against the host's 2.7 s: 5 min to 2 min). The pass then failed
  "no timed single shots" because the stand-in writes no RAWs (expected).
- Fixture `plan+calibrating-progress` (offscreen screenshot, exit 0): "Survey: 24 of 62 RAWs, about 2 min
  left" sits clear above the stage bar (crop `fixture-progress-1256-240-344x200.png`).

## 9. What the review changed

1. `crates/strehl-cli/src/survey-cmd.rs`: `every_long_instead(plan, step)` (new, public). The reader reads
   every long position when the found cluster reads low (the lane's rule, unchanged) **or gives no width
   at all**. Source words: "every long position (the dense cluster gave no width)". Reason: section 1.
   The reader before the lane read every long position in that case. Without the fix a close-up survey
   whose cluster is too short returns no width and the pass starts a second step survey.
2. `crates/strehl-cli/src/survey-cmd-tests.rs`:
   `every_long_position_replaces_a_cluster_that_reads_low_or_nothing` (catches R1, and the fix's absence).
3. `crates/strehl-ui/src/capture-survey-fit-tests.rs`: `another_runs_raws_are_not_the_surveys` (catches R2).
4. `docs/proposals/2026-11-capture-calibration-spec.md`: the 4.2 amendment names the new case.

Commands with the review's changes (`suite2.ps1`; each run showed "Compiling" or "Checking" for the
crate):

| Command | Exit | Result |
| --- | --- | --- |
| `cargo test --locked -p strehl-cli --lib -- survey_cmd` | 0 | 24 passed (the lane's 23 and the new one) |
| `cargo test --locked -p strehl-cli --lib --bins --tests` | 101 | 673 passed, 13 failed: the base's 13 `merge_cmd` private controls (section 7), none other |
| `cargo clippy --locked -p strehl-cli --lib --tests --no-deps -- -D warnings` | 101 | base files only (`image_out`, `merge_cmd`, `focus-step-cmd`, experiments); none in `survey-cmd*` |
| `cargo fmt -p strehl-cli -- --check` | 1 | the base's nine files; none of `survey-cmd*` |
| `cargo test --locked -p strehl-ui -- survey_fit_tests` | 0 | 12 passed, 1 ignored |
| `cargo test --locked -p strehl-ui` | 101, then 0 | first run: `frame_trace::...a_run_injects_due_events_at_their_targets_and_writes_once` failed ("the scrub is not due yet", a timing test, under a parallel build); rerun alone: 2031 passed |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | 0 | clean |
| `cargo fmt -p strehl-ui -- --check` | 0 | clean |
| `python -I rmutate2.py` (on this branch) | 0 | F1 (fall-back never taken), F2 (no fall-back on no width, the lane's rule) and R2 each fail one test, exit 101 |

Lane's head before the changes (`suite1.ps1`): `strehl-ui` tests 2030 passed, survey tests 11 and 23
passed, clippy and fmt clean, build exit 0.

## 10. The rig pass (lane section 8) and decisions for the architect

The pass reads what would prove or refute the fix: whether the journal finishes before `deadline_s`, the
cluster's source line, the live curve and the second pass. Changes needed:
- **Expected widths (after the follow-up, section 12).** First pass (seeded from the sweep, 55 frames
  `W0 / 4.5` apart): about 121 to 126, step 17 (simulated 123.1 at a seed of 126; 121.9 to 131.7 for a
  seed 0.67 to 2 times the truth). Second pass (lens memory, 41 frames `w / 4` apart, 10 widths): about
  122 to 126, step 17 (simulated 123.5; repeated passes settle at 123.2). Both with the source "dense
  cluster", not a fall-back (no `fallback` field). A reading under about 118 or over about 132, or a
  `fallback` on either pass, refutes the geometry. (Before the follow-up: about 115 to 122, then 110 to
  117.)
- **Keep the first pass's survey folder** (copy it before Start or New capture deletes it). The reader can
  then be replayed offline against every long position. That is the only measurement of the cluster's
  bias on a real banded cluster.
- **Read the sweep curve width once at an ordinary magnification** in any routine calibration: the seed's
  first point is the 570 threshold itself (section 2).
- **Safety.** Every end of the pass must cut the camera's plug **and switch the lamp off**: after a
  finished pass, a failed pass, a Stop, a desktop crash or close. The survey leaves the lamp on with
  managed power (section 5); the lane's step 5 names only the plug. After a give-up, check that the host is
  idle (no survey left running; Stop it by hand if it is) before the cut. The run sheet's restore runs on
  every path, not only at the end.

For the architect to decide (decided after this review; see section 12):
1. The camera and lamp stay on after any calibration with nobody there (section 5): a timed power-down
   after a failed calibration, or not.
2. The spec cluster's 4.8 widths read about 7 to 10 % low, and `MIN_SPAN_WIDTHS` 4 misses it. Accept the
   finer steps, or widen the cluster or the flag.
3. The fall-back's over-read on a grid spaced near the width (up to about +12 % on the paths found). A
   minimum of frames a width before a fall-back width is used would need a design choice.
4. A give-up before the host reports the survey's sequence sends no Stop.

## 11. An incident of this review

Linked worktrees made by hand in this submodule take the shared `core.worktree`
(`../../../../projects/strehl`), which resolves to the git directory. One `git -C <scratch worktree>
checkout -- crates/strehl-cli/src/survey-cmd.rs` therefore wrote that file under
`C:\dev\blog\death-of-software\.git\modules\projects\strehl\crates\` (11:07). It was found at once and
that `crates` folder, holding only the file, deleted. The main checkout was untouched (`git status`: only
`day.log`, as at the start). Both scratch worktrees then got their own `core.worktree` (`git config
--worktree`). A lane making worktrees by hand here must set it before any git command in them.

## 12. Follow-up after the architect's decisions

Decisions: (1) power-down after a calibration: the owner's call, nothing built; (2) no cluster that
reads low by design, no fitted correction: widen the clusters at about the same frame count, about
three or more long frames a width, within 5 % of the every-long 125.8, the flag raised to about six
widths; (3) one additive field saying a width came from the fall-back; (4) a give-up before the host
names the survey's run still stops it within the existing wait.

### What changed (code)

- `capture-measure.rs`: `Cluster::spec(w)` (lens memory, or the default 45) is now 41 positions `w / 4`
  apart (10 widths; `CLUSTER_KNOWN`, `CLUSTER_KNOWN_PER_WIDTH`). `Cluster::banded(w0, 1.5)` (the sweep's
  seed) is 55 positions `w0 / 4.5` apart: three a width at `1.5 w0`, 12 `w0` in all
  (`CLUSTER_SEEDED`, `CLUSTER_SEEDED_PER_WIDTH`). The old cluster stays as `Cluster::before` (test only)
  for the controls that replay night 11 and day 10. `CLUSTER_SPAN_DEPTHS` is gone. The aperture
  comparison's `cluster_window` is unchanged.
- `survey-cmd.rs`: `CLUSTER_MIN_SPAN_WIDTHS` 6. `every_long_instead` falls back when the cluster's span
  in its own widths is under 6 (or it gives no width). `width_low` keeps its meaning (under 4) for the
  readout. New additive `step.fallback`, present only after a fall-back (`fallback_json`): `reason`,
  `cluster` (`width`, `positions`, `span_widths`), `grid_positions`, `grid_spacing` and
  `grid_frames_per_width` (the long positions outside the cluster). Absent otherwise: the JSON is as
  before.
- `capture-own-run.rs`: `OwnRun::named()` and `OwnRun::by_request()`. `capture-workspace.rs`:
  `stop_unnamed`. Correction to section 4: a give-up always had a number to stop, because
  `OwnRun::sequence()` falls back to a guess (the host's number at the send, plus one). When another run
  took that number, the Stop was refused by `judge`, or cleared once the host moved past it, and the real
  survey was never stopped. Now a survey given up on before a host that names its runs has named it is
  watched until the Stop's 60 s wait runs out. Once named, its own number goes to the Stop (still sent
  only while it is capturing and judged Mine). The owner's own Stop (`stop_calibration`) has the same
  guess and is not changed (outside the decision).
- Tests: `old_and_new_plans_side_by_side`, `a_survey_named_after_its_give_up_is_still_stopped`,
  `the_fall_back_says_where_its_width_came_from`; the six-width cases added to
  `every_long_position_replaces_a_cluster_that_reads_low_or_nothing`. The lane's
  `night11_at_its_width_fits_and_its_cluster_counts` and `the_sweep_seeds_an_unknown_magnification`
  were moved to the new geometry (145 RAWs, dense 41 to 49 at 30 to 32; three a width at the band's
  top, 12 widths), and its "as before" replays to `Cluster::before`. Spec 4.2 is amended again.

### The evidence (simulated on night 11's dump; MEASURED by the port, DERIVED as a plan's reading)

The dump was made again (release build of `a9e49349f` plus the scratch dump patch; `strehl survey`
exit 0). Each planned cluster is emulated by the long frame nearest each of its lattice points, so
spacings under 45 come out as 45 except in the 9-unit core (stated with each line). Files:
`sim-geometry.txt` and `sim-geometry2.txt` (from `sim_geometry.py` and `sim_geometry2.py`), and
`sim-default.txt`.

| Cluster | Reading at 60,990 / 59,500 / 58,000 | Off 125.8 | Span (own widths) |
| --- | --- | --- | --- |
| before, memory: 25 x `w / 5` | 117.5 / 123.7 / 124.7 | -6.6 to -0.9 % | 4.7 to 5.1 (now falls back) |
| chosen, memory: 41 x `w / 4` (w 126) | 123.5 at 60,990 | -1.8 % | 10.2 |
| 37 x `w / 4`, three placements | 122.6 / 126.2 / 127.4 | -2.5 to +1.3 % | 8.9 to 9.2 |
| 31 x `w / 3`, three placements | 123.9 / 126.4 / 127.6 | -1.5 to +1.4 % | 9.9 to 10.2 |
| before, seeded: 55 x `w0 / 7.5` (seed 126) | 120.6 | -4.2 % | 7.8 |
| chosen, seeded: 55 x `w0 / 4.5` (seed 126) | 123.1 | -2.2 % | 12.1 |

- Memory wrong by a factor m with 41 x `w / 4`: m 0.5 falls back (125.8); m 0.7 gives 120.5 (-4.2 %);
  m 1.3 124.1; m 1.5 125.1; m 2.0 135.5 (+7.7 %, 1.9 frames a true width). `w / 3` was rejected for this:
  at m 1.5 it read +7.0 % and at m 2.0 +13.0 %.
- The seed wrong by f with 55 x `w0 / 4.5`: f 0.5 -5.5 %, f 0.6 -4.2 %, f 0.67 -3.1 %, f 0.8 -2.3 %, f 1.25
  -1.0 %, f 1.5 -0.6 %, f 2.0 +4.7 %; at f 0.4 it falls back. `w0 / 3` was rejected: +8.1 % at f 1.5,
  +14.0 % at f 2.0.
- Fixed point of repeated passes (memory = last reading): 41 x `w / 4` settles at 123.2 (-2.1 %), from
  118 in one pass (31 x `w / 3`: 123.5; 25 x `w / 3`: 122.3; before: about 113).
- Caveat: no 1x RAWs exist (night 7's and the older surveys are gone), so the 1x readings are ARGUED
  from the night-11 curves in units of the width.

### Old plan against new (`old_and_new_plans_side_by_side`, exit 0; `plans-old-new.txt`)

| Case | Old RAWs, s | New RAWs, s | Old reading, step | New reading, step |
| --- | --- | --- | --- | --- |
| Night 11, memory 126 | 129, 327 | 145, 373 | 117.5, 16 (cluster) | 123.5, 17 |
| Night 11, seeded 126 | 159, 413 | 159, 413 | 120.6, 17 | 123.1, 17 |
| Night 11, default 45 (no seed) | 245, 611 (grid 56) | 224, 564 (grid 67.5) | fall-back 132.9, 18 | fall-back 138.8, 19 |
| Day 10, memory 126 | 104, 265 | 120, 311 | as night 11 | as night 11 |
| Day 10, default 45 | 225, 562 | 241, 608 (grid 45) | every long 126.2, 18 (measured on the rig) | fall-back about 126, 17 to 18 (ARGUED: grid 45 as before) |
| 1x, memory 45 | 81, 210 | 97, 255 | about -7 %, a step finer (ARGUED) | about -2 % (ARGUED) |
| 1x, memory 58 | 71, 185 | 87, 230 | as above | as above |
| 1x, seeded 58 | 101, 270 | 101, 270 | about -4 % | about -2 % (ARGUED) |

Every new cluster is found by the reader at its spacing (41 to 47 dense shots for 41 planned; 61 to 62
for 55) and lies inside the 1x range (580 to 696 units of 1,356). Ordinary plans change: +16 RAWs, about
45 s, for a remembered or default width; the seeded cluster keeps its count.

### Commands and exit codes

| Command | Exit | Result |
| --- | --- | --- |
| `cargo test --locked -p strehl-cli --lib -- survey_cmd` | 0 | 25 passed |
| `cargo clippy --locked -p strehl-cli --lib --tests --no-deps -- -D warnings` | 101 | base files only; none in `survey-cmd*` |
| `cargo fmt -p strehl-cli -- --check` | 1 | the base's nine files only (`rustfmt --edition 2024` run on the review's test file) |
| `cargo test --locked -p strehl-ui` | 0 | 2033 passed, 65 ignored |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | 0 | clean (after `Cluster::before` was gated to tests) |
| `cargo fmt -p strehl-ui -- --check` | 0 | clean |
| `python -I rmutate3.py` | 0 | each mutation fails a test, exit 101: F1, F2 (fall-back), R2 (stall timer), D4 (decision 4 undone), G2 (the known-width cluster as before) |

### What the lane's author should attack

- **Default 45 with no sweep seed at the close-up (remaining, for the architect).** The larger cluster
  makes the fit thin the grid to 67.5. The fall-back then reads 138.8 (+10.3 %, step 19) against the old
  plan's 132.9 (+5.7 %). The default's wider cluster is needed at 1x (its 10 widths keep a 1x first
  calibration from falling back onto a grid of one frame a width), so it was not narrowed. At the
  close-up this path needs a missing sweep seed.
- The emulation: no cluster finer than 45 exists outside night 11's 9-unit core, so the clusters at 28 to
  31.5 were read on frames 45 apart; at 1x nothing was measured. Is the reading the same on a real
  `w / 4` cluster? The rig pass's first and second passes measure it.
- `CLUSTER_MIN_SPAN_WIDTHS` 6 against `MIN_SPAN_WIDTHS` 4: `width_low` and the fall-back now disagree.
  A cluster at 4 to 6 widths falls back but its readout says nothing about it being low.
- Stale memory twice the truth reads +7.7 % (coarser): the remaining coarse-direction case.
- `stop_unnamed` holds an `OwnRun` clone; it is cleared on Lost or after 60 s, and replaces any
  `stop_sequence` once named. Check against a second calibration started inside that minute.

## 13. Check of the lane's Stop change (`4e3e553f9`)

The lane's author changed the Stop for a survey a host that names its runs has not yet named (the owner's
Stop and a give-up): the watch only, never the guessed number. This branch was fast-forwarded to it.

- **The defect: real, narrower than its test (lowered).** `OwnRun::sequence()` returns a guess (the host's
  number at the send, plus one) until the host names the run. The guessed Stop and delete still need
  `Asked::judge` to say Mine. That needs kind `survey`, the exact focus positions, one RAW a plane and a
  manifest written after the send (`capture-own-run.rs` 81-118). The lane's test reproduces it with an
  `Asked` that carries no positions. In the product the other run must be a survey at identical
  positions, such as the owner's next calibration landing on the same plan, within the minute. The change
  is right anyway. On a naming host an unnamed survey has not started: the host names it in the same
  update that counts it and sets Capturing, before any warm-up (`worker.rs` 2588-2597, warm-ups from
  2677). So the guess could never stop the survey itself.
- **Cases after the change** (the owner sees "Calibration stopped. The survey may still be running on
  the camera; it is not checked or listed as a stack" in each; camera and lamp stay on as after any
  calibration, section 5):
  - Named within 60 s: stopped after its group, RAWs deleted.
  - **Named after 60 s: nothing was stopped; the survey ran to its end (about 5 to 7 min), RAWs kept
    unlisted.** Possible while the host waits for upload room before counting the run
    (`prepare_capture`, `transfer.rs` 1170). **Fixed here** (below).
  - Never named: the host refuses it or stops listing it, so the watch ends (`Lost`) and nothing runs. A
    request listed and never started is watched on; it cannot run unseen.
  - Desktop closed during the watch: nothing can be sent. If the host starts it later it runs to its end.
    This is the same as before the lane. Closing it would need a Stop by request id on the host (a Pi
    change), not built.
  - A second Stop press: the calibration has already failed, so the press does nothing; the first watch
    goes on.
  - Stop during the sweep: no survey request exists; the pass stops as before.
  - Stop of an ordinary capture: another code path, untouched by the diff (VERIFIED,
    `git diff b1b1512d8..4e3e553f9 -- crates`).
  - A host that does not name runs: the guess as before.
- **Fixed** (`capture-workspace.rs`, the `stop_unnamed` block): after the owner's Stop the watch no
  longer lapses at 60 s. It lasts while the host lists the request unstarted, and ends when the host
  names, refuses or drops it. A survey named late gets a fresh 60 s wait for its Stop and its delete. A
  give-up's watch keeps the 60 s bound (decision 4). The lane's
  `the_watch_of_an_unnamed_survey_ends_with_its_wait` now checks both, and a late-named survey being
  stopped.
- **Its tests, broken my way** (`rmutate4.py`, `mutations4.txt`):
  - S1, the owner's unnamed Stop keeping the RAWs: caught by
    `a_stop_before_the_survey_is_named_waits_for_its_name` (exit 101).
  - S2, my fix undone: caught by `the_watch_of_an_unnamed_survey_ends_with_its_wait` (exit 101).
- Commands:
  - `cargo test --locked -p strehl-ui`: exit 0, 2035 passed.
  - `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings`: exit 0.
  - `cargo fmt -p strehl-ui -- --check`: exit 0.
  - `cargo test --locked -p strehl-ui -- survey_fit_tests`: exit 0, 16 passed.

## 14. The rig's refutation of the lens-memory path, and the fix

Rig day 12 part 3 (`rig-day12.md` on `impl/rig-day12`, build `07974f8f9`): the lens-memory passes counted a
cluster of 7 and then 10 positions of the 41 planned, fell back, read 146.3 and then 167.0, and the lens
memory carried each reading into the next plan. This branch merged `impl/qf-review-apcompare`
(`4418bc26a`) before the fix.

### The cause (VERIFIED from the journals)

`journal_shots.py` reads each run's shots as `strehl survey` does: targets equal the manifest's plan in all
four, no read-back differs, and 138, 123, 113 and 120 shots. The aperture arms are separate runs and never
enter a survey's journal, so they are ruled out. The apcompare merge does not touch the survey's plan or
journal (its `capture-measure.rs` changes are the arms and the comparison), so it is ruled out. The fitted
count thinned nothing: the pairs lie two `w0` apart in each run, so the grid was `w0`. The cluster's
centre moved by 63 units at most between the passes and does not matter.

The cause is the cluster finder's limit of exactly twice the smallest gap (`dense_run`, `survey-cmd.rs`),
met by whole-unit rounding and by my follow-up's geometry:
- My spacing `w / 4` puts a grid position on every fourth cluster position. Every second grid position
  is a pair (long and short), so every eighth or so cluster position is a pair and not a single, which
  leaves a double gap.
- At 28.5 apart (pass 2, `w0` 114.1) the gaps are 28 and 29, and a double gap is 57, over 2 x 28 = 56.
  The run broke into pieces, and the first piece of 7 was taken as the cluster.
- At 36.6 (pass 3) the gaps are 36 and 37, a double gap of 73 over 72, and a grid frame 1 unit from a
  cluster frame made the smallest gap 1; the second search found 10.
- At noon `w0` was 116.1, so 29.0 apart: gaps of exactly 29 and double gaps of 58 = 2 x 29, and the cluster
  of 36 held.

Before my follow-up, clusters at `w / 5` met the grid less often. The same break was possible there too.

### The fix

- `survey-cmd.rs`: `ROUNDING_SLACK` 2. The run's limit is `2 g + 2`, in both searches. Positions are whole
  units, so two gaps of a cluster `s` apart are at most `2 floor(s) + 2`. The noon pass now counts 37: a
  grid frame two gaps below joins.
- Test `the_rig_day12_clusters_are_found_whole` replays the four journals (positions and shutters in
  `day12-*-grid.json`): ap-pass2 37 at 29, ap-pass3 39 at 37, pass3 37 at 29, ap-pass1 61 at 26. It adds a
  synthetic 28.9-unit cluster whose double gap is 58. Without the fix it fails (C1, slack 0); with a slack
  of 1 it fails on the synthetic case (C2); `mutations5-6.txt`.

### The ratchet rule

**A width read by the fall-back from a grid of fewer than 2.5 long frames a width is never written to the
lens memory, and the step uses the smaller of it and the width the survey was planned for (lens memory
or sweep seed; the default 45 caps nothing).**
- Code: `measure::hold_sparse_fallback`, applied where a pass's survey result arrives, and
  `measure::width_to_remember` where the lens memory is written. It uses `step.fallback` (section 12).
- The threshold comes from rig night 11's grid: 2.8 frames a width read 126.3 against 125.8, and 1.4 read
  147.
- The owner reads, in the summary: "The sharp depth is held at 114 units, the width this survey was
  planned for: it read 146 from too few frames to trust, so the step is not made coarser and the reading
  is not remembered."
- In the readout's Sharp depth row: "114 units, held: the survey read 146 from too few frames; not
  remembered".
- A finer reading than planned is used as it is and not remembered.
- Test: `a_sparse_fall_back_never_coarsens_the_step_nor_is_remembered`. It fails with the rule switched
  off (H1).

### The four surveys replayed (`replay_day12.py`, `replay-day12.txt`)

The release CLI with the fix and the scratch dump patch, `strehl survey` on each read-only run (exit 0
each; nothing written under the capture folders). The port matches the engine: pass3 117.694 against
117.7, ap-pass1 114.150; ap-pass2 engine 118.03 against the port's 117.8.

| Run (planned) | Cluster before → after | Cluster reading after | Every long position | Final before (rig) | Final after |
| --- | --- | --- | --- | --- | --- |
| ap-pass1 (sweep 118.7) | 61 → 61 | 114.1, step 16 | 147.8 | 114.1, 16 | 114.1, 16 |
| ap-pass2 (memory 114.1) | 7 → 37 | 118.0, step 16 | 146.3 | 146.3, 20 | 118.0, 16 |
| ap-pass3 (memory 146.3) | 10 → 39 | 124.2, step 17 | 167.1 | 167.1, 23 | 124.2, 17 |
| pass3, noon (memory 116.1) | 36 → 37 | 117.7, step 16 | 147.6 | 117.7, 16 | 117.7, 16 |

All three failed-path readings come back inside 114 to 128. ap-pass3's 124.2 is read from a cluster
planned for 146.3 (3.4 frames a true width, 12 widths): on the fixed code that pass would have been
planned from pass 2's 118.0. Every-long readings on these surveys' grids (1.0 to 1.3 frames a width) read
147 to 167. They are the sparse fall-back the ratchet rule now holds.

### Point 5: pass 3's f/8 control

The control failed because the plan was ratcheted. The reference is the survey's frames inside
`cluster_window(busiest, survey_w0)`. With `survey_w0` 146.3 they lay 36.6 apart, so its even and odd
halves were 73 apart: about 1.6 frames a true width each. The halves read 0.17 +- 0.25 and failed. Passes
1 and 2, at 26.4 and 28.5 apart, passed (1.001, 1.008). With the fix pass 3 is planned from about 118, at
about 29.5, like pass 2 (ARGUED). No new guard is needed: the existing control turned the sparse
reference into "could not tell, f/8 kept", the safe outcome.

### What the next rig pass must show

Three passes at the close-up: sweep seed, then the lens memory twice.

| Pass | Confirms | Refutes |
| --- | --- | --- |
| 1 (seed) | Source "dense cluster: about 61 positions spaced about 26"; width 112 to 124; step 16 | A fall-back, or a width over 128 |
| 2 (memory) | Source "dense cluster: 35 or more positions spaced about 29"; width 112 to 126; step 16 or 17; no `step.fallback`, no `step.held` | "the dense cluster gave no width", a cluster under 30 positions, a width over 128 |
| 3 (memory) | As pass 2; its planned `w0` within 5 % of pass 2's reading; width within 5 % of pass 2's | A reading more than 5 % above pass 2's, or a ratchet over the three passes |

- A `held` line means the rule caught a sparse fall-back: the camera is safe, but the cluster fix is then
  refuted.
- The aperture control should pass in all three passes.
- The lamp is switched off and the plug cut at every end, as in section 10.

Commands (each run showed "Compiling" or "Checking"):

| Command | Exit | Result |
| --- | --- | --- |
| `cargo test --locked -p strehl-cli --lib -- survey_cmd` | 0 | 26 passed |
| `cargo clippy --locked -p strehl-cli --lib --tests --no-deps -- -D warnings` | 101 | base files only; none in `survey-cmd*` |
| `cargo fmt -p strehl-cli -- --check` | 1 | the base's nine files only |
| `cargo test --locked -p strehl-ui` | 0 | 2038 passed |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | 0 | clean |
| `cargo fmt -p strehl-ui -- --check` | 0 | clean |
| `python -I rmutate5.py`, `rmutate6.py` | 0 | C1, C2 and H1 each fail their test (exit 101) |

## 15. Check of the author's growing cluster finder (`452e5c033`), and the default's cap

This branch was fast-forwarded to `452e5c033`.

**1. The growing run: confirmed on the kept journals.** It has one gap, a frame missing, which is now
measured. `grow_check.py` ports `dense_run` at `452e5c033` (`grow-check.txt`). It fits each survey's
planned cluster, count and spacing from `w0`, to its journal (55 of 55 matched on the seeded passes,
39 to 41 of 41 on the lens-memory ones, 25 of 25 at night 11 and day 10).

- **As recorded:** every planned single long frame is in the dense set (missing 0) on all eight journals
  (day 12 `pass1` to `pass3` and `ap-pass1` to `ap-pass3`, night 11, day 10). Nothing lies beyond one
  double gap of the cluster's ends, except one frame on `ap-pass3` (55,797, 73 below: 2 x 36 + 1). The
  dense sets, and with them the readings, are those of section 14: `ap-pass1` 61, `ap-pass2` 37,
  `ap-pass3` 39, `pass3` 37, night 11 and day 10 28.
- **Read-back off by one or two units does not reach the reader.** It takes the commanded target of the
  capture event (`pixel-shift-cmd.rs` `all_groups`, `data.target`), not the read-back. A jitter test on
  the targets (`jitter2` in the file) is only a stress: on the known-width journals it costs 1 to 8
  frames, and nothing joins.
- **Not covered by the author's generator, now in
  `the_cluster_finder_on_frames_a_host_returns`** (1,182 plans: widths 30 to 400 every 3.7, both
  kinds, grids at 1 and 1.5 `w0`):
  - a frame shot twice (a retake later in order): no change, in every plan;
  - a cluster at the travel's far end, positions clamped there: found whole, nothing beyond;
  - a subject range shorter than the cluster (300 units): found whole, nothing beyond;
  - one cluster frame missing (a skipped group), each in turn (50,508 cases): never anything beyond, and
    the cluster is always found. But in 246 cases (0.5 %) the missing frame sits beside a grid pair, and
    the triple gap it leaves splits the cluster: up to 39 more frames lost, over half the cluster in 20.
    On the real known-width journals, one missing frame in the worst place costs 15 to 18 frames. The
    reader then keeps the larger piece. A piece under six of its widths falls back, and a sparse
    fall-back is held (section 14). So the cost is precision, not a coarse step.
  - Bridging a missing frame (growing by three median gaps) would close this. Grid singles lie at two
    `w0` and the cluster's spacing is at most `w0 / 4`, so it could not reach them; but up to one more grid
    frame within `3 s` of an end would join. Not built: a choice for the architect.

**2. The ratchet's end-to-end test: confirmed, it tests the product's path.**
`a_held_width_reaches_the_plan_and_never_the_lens_memory` puts the engine's result in through
`Calibration::Measuring` (`EngineJob::finished`) and `poll_tools`. It then lets the pass take it through
`poll_pass` (`P::Survey`, `C::Done`, where `memory.record` takes `width_to_remember`), and reads the
lens memory file and the readout row. Those are the product's calls. One gap: it did not check the step
the plan is offered. Added: `v["suggested_step"] == step_for(held width)`. Not covered: the aperture
comparison's restatement of a held width (`at_aperture` scales it like any width; `held` stays).

**3. Built: the default path's cap.** `measure::hold_sparse_fallback`: with no planned width (nothing
remembered, no sweep seed), a sparse fall-back is capped by the dense cluster's own reading
(`step.fallback.cluster.width`) when it gave one. The owner reads: "The sharp depth is held at 112 units,
what the survey's dense cluster read: every position together read 139 from too few frames to trust, so
the step is not made coarser and the reading is not remembered." When the cluster gave none, the reading
is used as before: "The sharp depth 139 was read from too few frames to trust: it is used as it is and
not remembered." Neither is remembered. `step.held` gains `cluster`. Test:
`a_default_sparse_fall_back_is_capped_by_the_clusters_own_reading` (both cases, and a planned width
still capping first).

| Command | Exit | Result |
| --- | --- | --- |
| `cargo test --locked -p strehl-ui` | 0 | 2042 passed |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | 0 | clean |
| `cargo fmt -p strehl-ui -- --check` | 0 | clean |
| `cargo test --locked -p strehl-cli --lib -- survey_cmd` | 0 | 27 passed |
| `cargo test --locked -p strehl-ui -- the_cluster_finder_on_frames_a_host_returns --nocapture` | 0 | the counts above |

Nothing found should stop the candidate: the losses found end in a held width (precision, not a coarser
step).
