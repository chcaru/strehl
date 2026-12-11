# Independent review of the reviewers' rework: lanes c6 and c1

Reviewer: an agent that wrote none of this code. Tree: worktree `rr-lanes`, branch `impl/rr-lanes`,
from fbfcb2912 (the head of `impl/integration`, both lanes merged). Scope: the c6 reviewer's commits after
the lane's record (d234afecf, abaac670f, c3bdf6e2d, as integration left them: the refusal check now lives in
`OwnRun::observe_guessed`) and the c1 reviewer's rework 2591b1040..c460a7740. CPU only, apart from four
offscreen renders under the GPU lock. No rig, no timings, no installs, no push.

## Verdicts

- **c6: ACCEPT WITH FIXES.** One real hole in the rework's own claim ("the disk never goes below the
  headroom"), fixed in 2dccb2c7b with a test that failed first. The rest holds.
- **c1: REWORK**, after two fixes I made (54a07986b, 2cf62b590). Four points remain. Each is exact below
  (findings c1-3 to c1-6). The rule is still behind `plan.exposure`, off by default, and off it is still
  byte-identical (VERIFIED).

## c6, storage admission

### Findings

**c6-1. Fixed (2dccb2c7b): retakes past the plan were not counted in flight.**
`PcCamera::prepare_capture` counted `max(planned - taken + queue, shots)` RAWs, with the queue and this group
(`queue + shots`) at the camera's limit, clipped by `required_in_flight` to the frame count. `taken` is the
host's `ordinal`, and that counts every RAW, retakes included (`transfer.rs`, `capture`). Once retakes have used
up the plan, `planned - taken` is 0. The check then counted the queue and the group about to be taken as one
group: four RAWs at the limit (671 MB) were left out, which is more than the 512 MiB headroom. Retakes come at
the end of a run, when the disk is fullest.
- Fix: `capacity::run_check_frames(planned, taken, pending, shots)` gives
  `(max(planned - taken, shots) + pending, pending + shots)`. On a run that has not passed its plan, the count
  is the same as before. `prepare_capture` uses it.
- Test: the rework's simulation `a_run_of_large_raws_never_takes_the_disk_below_the_headroom` now runs 0 to 2
  retaken groups past the plan through the same function. MEASURED: with the old count it fails ("4 RAWs and 1
  retakes at 125000000, every 1, eager false: 208221696" bytes left, under the 536,870,912 headroom). With the
  fix it passes.

**c6-2. The worst-case test is above the headroom, as a simulation.** The simulation now calls the same
counting function the host calls. It covers RAWs at 125 MB and at the limit plus framing, plans of 4 to 64
RAWs, a round trip every 1 to 4 groups, eager and lazy delivery, and retakes. Its lowest free space is at or
above 512 MiB in every case, and the lane's rule (the control) fills the disk. The real loop still needs the
camera bridge and was not run. Read by hand, ARGUED:
- `stored_since` is reset before the reading.
- A RAW leaves the queue only after `stored_since` has counted it, so it is counted twice at worst, never
  missed (`deliver_pending`, then the queue's `jobs.remove`).
- Highlight groups and retakes go through `prepare_capture` (worker.rs 2928).
- Duplicate receipts add bytes that were not written. That over-counts, which is the safe direction.

**c6-3. Inputs that admit a plan and then fill the disk (task 4).** With c6-1 fixed I found none that come
from history. A history from another ISO, another camera or another storage, or a receiver restarted mid-run,
can make the readout say "fits" when the run will be refused part-way. That is a stopped run, not a full
disk: every group is checked with the RAWs in flight at the limit. What is left, ARGUED:
- **Other programs writing in the 5 s between readings** are covered only by the headroom, about 100 MB/s.
- **Two hosts sending to one receiver.** Each host counts only its own `stored_since` and its own RAWs in
  flight. Two runs can commit 2 x 12 RAWs at the limit (about 4 GB) against one 512 MiB headroom. Two
  desktops on one host are safe: the second Start is refused as busy.
- In both cases the receiver's own check before each write (`free > length + 512 MiB`, receiver.rs 612)
  refuses the RAW. The run then fails, and the RAWs stay on the Pi. The disk does not fill.

**c6-4. Inputs that refuse a plan that plainly fits.** Neither is a defect.
- Accepted, by the specification: an ISO with no history of its own is counted at twice the largest stored at
  any ISO, for example 106 MB a RAW against about 55 MB. A 340-plane plan is then refused with 100 GB free.
  The rework adds 0.43 GB on the A7CR, because the first group is counted at the limit.
- Already noted by the first reviewer: the refusal at dispatch reads free space up to 4 s old.

**c6-5. Minor, open.** `Snapshot::run_refused`, on the guessed path (older hosts only), takes any command
error as the refusal. This includes an error from a later, unrelated command sent after Start was answered
OK but before the sequence moved. A flow would then fail while the host captures. It is rare: older hosts
only, and a window of a few seconds.

**c6-6. Minor, open.** The plan fixture still carries `storage_required_bytes` 23,966,836,736. That is the
figure without the first group at the limit; the host would now give 24.40 GB. It affects the fixture only.

**Words and fit.** The footer reads "371 GB free · needs up to 24.0 GB · 61 MB a RAW". When the plan does not
fit, "does not fit" is in the warning colour, with "Compact older stacks or choose another disk" on its own
row. The words are plain and name nothing of this house. The renders `integration/plan-all-1440-tall.png` and
`reviews/c6/footer-does-not-fit-1060.png` show no overlap at either width (inspected).

## c1, the exposure rule

### Fixed

**c1-1. Fixed (54a07986b): a short measured range capped the rule under 1.3 s.**
- `decide` capped the candidates at the stand's longest measured shutter, else 1.3 s.
- With the rule off, the probe runs at the plan's shutter. So a rig that probed at 1/4 s before turning the
  rule on had a record capping the rule at 1/4 s. That is below what a rig that measured nothing gets, and
  below `long_max_s`, which already takes the larger of the two.
- The cap is now the longest measured or 1.3 s, whichever is longer.
- Test `a_short_measured_range_does_not_cap_under_the_calibrations_own`. MEASURED: it failed before the fix
  (1/4 s chosen, Q 0.217) and chooses 1.3 s after.

**c1-2. Fixed (2cf62b590): one stand entry that does not read emptied the lens memory.** Task 3.
- `LensMemory::load` turns any parse error into an empty memory. The memory is saved whole: the light's
  switch-on time is saved without the owner doing anything.
- The rework's `stand` has required fields. One hand-edited probe, or another build's shape, failed the whole
  file. The next save then wrote the focus memory, the subjects and the light times empty.
- Fix: `stand::lenient`. The probes that read are kept; anything else is nothing measured.
- Test `a_stand_that_does_not_read_costs_only_itself`. MEASURED: before the fix the file did not parse
  ("invalid type: string \"4 s\", expected f64"); after it, the focus entry and the good probe load.

Other answers to task 3:
- Every read and write of the stand goes through `lens_memory_path()`, beside `--capture-settings`
  (VERIFIED by reading; integration's test covers the same path). My renders wrote only into the scratch
  settings folder.
- An old build ignores `stand` and does not crash, but its next save drops the record (DERIVED).
- Absurd values that do parse, such as `long_s == short_s` or a negative `kept`, give a misleading "no
  offered shutter" refusal and no panic. I traced the `expect` at `decide` and it cannot fire.

### Open: REWORK, exactly

**c1-3. The calibration can outgrow its own time limit.**
- With the rule on, `probe_long` probes at up to twice the longest measured shutter, so the measured range
  doubles each calibration (1.3, 2.6, 5.2, 10.4 s) until the full exposure. This happens whatever the probe
  finds.
- `long_max_s` then sends the survey's 37 long frames to that shutter on a dim subject.
- The survey's limit is a fixed 360 s plus warm-up (`tools::SURVEY_TIMEOUT`). At 10.4 s the long frames
  alone take 37 x 12 s = 444 s (DERIVED, single RAW at T + 1.6 s).
- So from about the third probed calibration of a dim subject, every calibration fails. The rework's
  calibration-cost note announces the extra time but cannot prevent this.
- Fix, either of:
  - (a) Bound the survey's long frame (for example at 4 s, or at the longest shutter whose 37 frames fit the
    limit).
  - (b) Lengthen the survey's limit by 37 x (long - 1.3) s.
- In both cases, also stop growing the probe once a probe shows a significant loss.

**c1-4. The detail floor is judged with the optimistic reading** (task 2).
- When a probe's loss is within two of its errors, `Stillness::kept` returns 1 at every shutter, so the 0.97
  line passes everything.
- MEASURED, same point estimate (0.93 kept at 4 s against 1/2 s, today's 1 s):
  - with error 0.01 the rule takes 3.2 s (detail 0.978);
  - with error 0.04 it takes 4 s and shows "detail 1.000", while the point estimate gives 0.969, under the line.
- A noisier measurement buys the longer shutter. The gate on acting (Q) can stay as it is.
- Decision for the root: judge the floor at the point estimate (the least that is honest), or at its lower
  bound (`kept - 2 err`).

**c1-5. The choice can be worse than today's by the rule's own measure** (task 2).
- Today's planner takes the survey's full exposure without a cap (`fill_with` uses `advice.accept.code`). The
  rule caps its candidates at the measured range, or 1.3 s when nothing is measured.
- MEASURED: on a dim subject (today 5 s, nothing measured) the rule takes 1.26 s. That is duty 0.618 against
  0.865: 0.71 of today's light per capture second, with no loss assumed on either side.
- Inside its range, the 3 % tie band alone can put the choice up to 3 % under today's. That is by the
  specification.
- Decision for the root: always admit today's shutter as a candidate, or keep the cap and say on screen that
  the choice is shorter than today's for want of a measurement.

**c1-6. An earlier probe is used whatever lens, magnification or aperture it was taken at** (task 2).
- `StandProbe` records no lens, focus position or f-number. With no conclusive probe in this calibration, the
  rule uses the stand's newest probe, labelled "(an earlier calibration's)". The floor also pools every probe.
- Motion in photosites scales with magnification, so a probe at 1x tells little about a plan at 5x.
- Fix: record the lens (`lens_travel.lens`), the focus bin (as the lens memory's entries do) and the
  f-number with each probe. Use an earlier probe, and pool for the floor, only where they match; otherwise
  treat the stand as not measured.

The rest of task 2:
- **Inconclusive probe:** the stand's newest probe, else not measured, and the reason is shown (VERIFIED).
- **No probe:** no loss assumed within 1.3 s.
- **Nothing qualifies:** an error, the plan keeps today's fill and says why (test
  `the_rule_keeps_the_items_detail_line`, VERIFIED).
- **Stand facts as data:** nothing of this stand is left in the rule's constants (`QUIET_B2`, `MEMBER_RMS`,
  `shutter_max_s` are gone; VERIFIED by search).
- One residue, which the rule does not read: the Stillness row still shows the CLI's `kept_err`, built with
  this stand's `FLOOR_KEPT`. The same probe is therefore shown as "+-0.025" in one row and "+- 0.010" in the
  next.

### Task 2: switch off

Off, the planner's output is identical (VERIFIED). The lane's golden harness (`c1/head-macros.rs` +
`c1/common.rs`, a temporary module, removed after) was rebuilt at my head:
- SHA-256 `d9d39436b86db609b48cbdddbd6b0b8771eae2821dbff5b060ba5c71c696373d`;
- `cmp` equal to `c1/base.txt` with CR stripped (the checkout adds CRLF).

Off, nothing extra is read or written (by reading):
- The stand, the profile and the cost are read only behind `by_capture_time()`.
- The stand is written only behind the probe's own switch.
- The survey's `p25` is a percentile of an existing histogram, not a decode.

## Breaks (task 1)

Each break was planted, run, then restored with `git checkout`. "Compiling" was seen each time.

| Lane | Break | Tests that caught it (exit 101) |
| --- | --- | --- |
| c6 | RAWs in flight counted at the bound, not the limit | `a_run_of_large_raws_never_takes_the_disk_below_the_headroom`, `a_run_the_pc_cannot_hold_is_refused_when_asked` |
| c6 | `frame_bound_for` always the compressed history | `compressed_and_uncompressed_sizes_are_kept_apart` |
| c6 | `fold_history` ignores `storage_encoding` | `a_tagged_raw_bounds_the_runs_check_by_its_iso` |
| c1 | detail line retains everything | `the_rule_keeps_the_items_detail_line` (and `the_plan_says_what_the_choice_costs_in_time`) |
| c1 | highlight groups' time set to 0 | `the_ladder_is_paid_for_in_capture_time`, `the_choice_replaces_the_advice_in_a_fill` |
| c1 | stand floor ignored | `the_sigma_is_the_probes_own_error_and_the_stands_floor` |

One run, 4 of 172 capture tests failed and 5 of 22 rule tests failed, as planned. The integration's refusal
check in `observe_guessed` was broken and caught by integration itself (MEASURED there); I did not repeat it.

## Arithmetic (task 5)

- **c6, the rig night's plan** (484 RAWs, 64 KiB a file, 512 MiB headroom):
  - base rule: 484 x 167,837,696 + 536,870,912 = 81,770,315,776 bytes (81.77 GB, as the record says);
  - C6: 484 x 61,015,536 + 536,870,912 = 30,068,390,336 bytes (30.07 GB, "under 30.1");
  - with the rework's first group at the limit: 30.50 GB, the +0.43 GB it states.
- **c6, the session test** (simulator limit 256 MiB): 268,500,992 + 9 x 115,065,536 + 536,870,912 =
  1.841 GB (1.84 as written).
- **c1, the detail line** (0.6 kept at 4 s against 1/2 s, today's 1 s):
  - at 1.26 s: sqrt(0.6^(1.26/3.5) / 0.6^(1/3.5)) = 0.981;
  - at 1.587 s: 0.958, as the commit says.
- **c1, the ladder:** 8 / (8 + 3.12 + 2.3) = 0.596.
- **c1, the calibration cost:**
  - survey: 37 x 2.7 = 99.9 s;
  - probe: (4 x 8 + 4) + (4 x 1 + 4) = 44 s.

All agree.

## Words on screen (task 6)

New renders of the rule's rows (switch on, a stand record probed to 4 s, settings and `LOCALAPPDATA` in
scratch, GPU lock held for the batch). `plan+readout` at 1440x2000 and 1060x2000, `plan+calibrated` at
1440x2600 and 1060x2600. Each exited 0. No image was kept, because I changed no row. By inspection:
- Everything wraps and nothing overlaps at 1060. The Exposure step's "By capture time" entry is a 23-line
  paragraph in the narrow column at 1060.
- Nothing of this house is named.
- Jargon on screen: "B2", "B2 amplitude", "+-", "(plan.step)" (a settings key), "the finest band keeps 0.950
  at half a step", and "this stand's probe floor is not measured (3 probes at the same shutters measure it):
  the probe's own error is used, which can only shorten the shutter".
- The "Capture time" row says 117 planes and 13.9 min "as today". The card above it says 112 planes and
  13.5 min. The row takes the survey's suggested bounds, the card the marks (fixture; ARGUED as the cause).

## What I ran

All runs used `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables-only and `--locked`. Exit codes were
captured before any filter.

| Command | Exit | Result |
| --- | --- | --- |
| `cargo test -p strehl-capture` at fbfcb2912 | 101 | 171 passed, 1 failed: `hold::tests::the_desktop_releases_a_hold_its_host_no_longer_asks_for` ("unreachable: 4.23 s", c8a's, under load) |
| that test alone | 0 | passed |
| `cargo test -p strehl-capture --no-fail-fast` | 0 | 172 passed |
| c6-1 test on the old count / after the fix | 101 / 0 | as above |
| `cargo test -p strehl-capture --no-fail-fast` after the fix | 0 | 172 passed |
| `cargo clippy -p strehl-capture --all-targets --no-deps -- -D warnings`; `cargo fmt -p strehl-capture -- --check`; `cargo check -p strehl-capture --no-default-features` | 0, 0, 0 | clean |
| desktop `exposure_rule stand:: refused disk_check plan_settings` at fbfcb2912 | 0 | 41 passed |
| c1-1 and c1-2 tests before / after their fixes | 101 / 0 | as above |
| `cargo clippy -p strehl-ui --all-targets --no-deps -- -D warnings`; `cargo fmt -p strehl-ui -- --check` | 0, 0 | clean |
| desktop `-- capture` at my head | 0 | 430 passed, 18 ignored |
| golden off-path harness | 0 | identical (above) |
| four offscreen renders | 0 each | above |

Not run: the whole desktop suite (it holds GPU tests), the real `prepare_capture` loop (it needs the camera
bridge), and anything on the rig.

## Head

The first review's commit is 36c95d90d on `impl/rr-lanes`; the second section's commit follows dc5f123d4.

## Second rework, re-checked

Scope: the c1 reviewer's second rework, 3e5caa99e (points 1 to 7, `reviews/c1.md` "Second rework"), read
narrowly against the root's questions. CPU only. I took no GPU lock and made no render.

**Verdict: ACCEPT WITH FIXES** (dc5f123d4), with two findings for the root (S1, S2) and the rig proof below
still owed. The rulings of points 2 and 3 are built as stated.

### S1. On a real survey the rule now always gives today's exposure, or a shorter one (for the root)

Today's exposure is the survey's own advice. `advice.accept.code` is the offered shutter nearest `accept.s`,
the full exposure (survey-cmd.rs: `base_s = t_long * 0.8 / body_top`, uncapped). That full exposure is also
the ceiling of every candidate (`t <= full * 1.02`). So no candidate is longer than today's by more than the
rounding of one third-stop. The low-noise ISO candidates sit at or under a quarter of the full exposure, so
they are shorter, and need a measured reason.

MEASURED with a temporary test (removed). Surveys written as the CLI writes them, at full exposures of 0.3, 1,
2, 5 and 10 s, and the recorded pronotum survey, with a still stand:
- every run admits **one** candidate, today's own shutter;
- the rule returns it every time.

What this means:
- Point 2's floor on longer shutters never acts on a real survey. It acts only in tests that set today's code
  under the full exposure.
- The rule cannot lengthen the shutter at all. Its only effect is to shorten it on measured motion.
- What C1 promised (more light than today) is not reachable while today's fill already takes the full
  exposure. Either the item's premise ("stacks shot at 1/4 s to 1 s") describes held exposures, or the item
  needs restating. This is the root's question, not a code defect.

The floor also has a latent flaw. A longer candidate is judged on `r - err`, where `err` is the error of the
probe's `kept`. The amplitude at the candidate's shutter carries
`r (t_c - t_today) / (2 (long - short)) * err / kept`, which is larger than `err` when the candidate lies
more than twice the probe's span past today's. Example: probe 1 s against 1/8 s, kept 0.99 +- 0.01, today 1 s,
candidate 4 s. Then r = 0.983, `r - err` = 0.973 is admitted, but the propagated error 0.017 gives 0.966,
which should not be. Unreachable on real surveys, as S1 shows. ARGUED, DERIVED.

### S2. Boundaries of points 2 and 3 (task)

- **An estimate equal to the bound:** admitted. `>= 0.97 - 1e-9` both for longer candidates (`r - err`) and
  for the justified shorter one (`today_against + err < 0.97`, strict). Consistent.
- **Zero or missing error:**
  - Nothing measured gives error 0 and kept 1: nothing shorter is justified (`measured` is false), and the
    longer side is empty (S1).
  - A probe without `kept_err` uses its own error. A probe without `kept_se` is not read.
  - A floor measured at 0 from three repeats reduces the error to the probe's own. That is acceptable: the
    three agreeing repeats are themselves the evidence.
- **`inconclusive`:** this calibration's probe is not used. The newest stand record for the same lens,
  aperture and focus is used instead, said as "an earlier calibration's" with this calibration's reason.
  Without such a record, nothing is measured. VERIFIED by reading and the tests.
- **A probe whose one shutter pair the camera cannot offer:** `probe_shutters` returns `None` and the probe
  fails with a reason. Nothing reaches the rule.
- **Below today's light without a sentence:** none found. Only a justified shorter choice can sit below
  today's duty. Its sentence is in the Detail row and in the Exposure line.
  - One gap: when the step from the measured width also loses the line (`why_today` is set), the Exposure
    line shows only the step's sentence and the shorter reason appears only in the Detail row
    (`line()`: `why_today.or(shorter_reason)`). Minor.
- **Lengthening on evidence that cannot carry it:** none on real surveys (S1). The latent unit mismatch is
  above.

### Point 4: the focus position as magnification

- The tolerance is 1000 lens units, 1.6 % of the 1509 to 63,487 travel, about 1.5 times a stack's depth
  (664 units in the fixture). Inside it the magnification changes by about what a stack's own depth changes
  it. That is a sound stand-in on one focus-by-wire lens. ARGUED: the desktop has no map from position to
  magnification, and I had none to check.
- A record made at one end is not used at the other: `mismatch` refuses anything more than 1000 units away
  (VERIFIED by reading, and by the test I broke below).
- Not covered: a teleconverter, extension tube or another camera body on the same lens. These change the
  magnification without changing the lens name the host reports. The record would then be used wrongly.
- A rig whose host reports no lens never matches, so it stays "not measured". That is safe, but such a rig
  cannot use its stand's record.

### Point 5: the probe as two runs

- **Drift between the runs.** The level-offset fix of the first probe review is in the path (`finish_probe`,
  unchanged). The rig pair reports "short frames' levels corrected by +3.59 to +3.96 DN" (MEASURED there).
- A shift of the subject between runs is not registered. The reading compares tile power spectra (Hann
  window, tile mean removed), which a small translation leaves nearly unchanged. A large one changes tile
  content, and tiles whose ratios spread beyond the members' noise make the pair **inconclusive**, not blurred.
  ARGUED.
- A re-approach to the same focus position between runs can move focus. That reads as a flat loss, which also
  makes the pair inconclusive.
- **Each run is the desktop's own:** `OwnRun::sent` per run, observed named or guessed.
- **A refused or missing second run:** `Lost` puts the shutter back, removes the long run and fails, or the
  run limit does. VERIFIED by reading and the callers' tests.
- **The camera after the probe.** The host restores the exposure after a run with shutters. The desktop also
  sends the plan's shutter at the plan's ISO: the shutter the next Start expects, because Start takes the
  camera as it stands. A Start before that command clears what is owed. Correct.
- **Found and fixed (dc5f123d4): Cancel during a probe run removed that run's folder at once.** The host may
  still have been sending the group's RAWs to that folder.
  - The receiver answers a registered run whose folder is missing with 409 ("Stack folder is missing",
    receiver.rs `create_run`). The upload then fails.
  - A failed upload leaves the host's transfer queue in error (`UploadQueue::check`): every later
    `prepare_stack`/`reset` fails until reconnect, with the RAWs held on the Pi.
  - The simulator writes no RAWs, so no test could see this.
  - Now the complete long run goes at once, and the run being taken goes once the host is idle.
  - Test `a_cancelled_probe_run_is_removed_only_once_the_host_is_idle`: it failed first ("not removed while
    the host is still taking it") and passes now.

### Point 6: cancel and limits

- **A host that stops answering:** the run's limit ends the probe. The shutter and the light are owed until the
  host answers. Start is free on the desktop.
- **Cancel while the reading runs:** the engine child is killed (`EngineJob::cancel`) and both runs are
  removed.
- **Cancel during the camera's exposure:** Stop is sent. The desktop is free at once, but the host finishes the
  group in hand (up to 4 T + 3 s) before it is idle, so a Start in that time is refused as busy. The rework's
  test allows that ("any error but the probe's").
- **Open: Cancel while the request is sent but the host has not yet started the run.** No Stop is sent
  (`phase.active()` is false), and the run starts afterwards. It takes its group, holds the host for that
  long, and leaves its folder behind: never marked as a test run, never removed. Fix: when the request has
  been sent and its run is not yet seen, keep the `OwnRun` and send Stop once it is seen, then remove it as
  now.
- **Also left behind:** when a silent host passes the limit, the run being taken is not removed either. Only
  the long run is.
- **The lamp check's Cancel** keeps its stage until the camera's shots are put back, then frees Start. It
  removes no folder under the host. Read, not run.

### Point 7: power as found

Only the light is restored.
- **The camera:** found on, it is left on. It cannot be found off, because the probe starts only with the
  camera's exposure and four-shot mode known, that is, with the camera on.
- **Managed power off:** neither the host nor the desktop switches anything (`StackPower::default`).
- **Light found on:** nothing is switched. **Found off with managed power:** it is switched off after the
  shutter is back. VERIFIED by reading and the tests.
- **Lamp warm-up:** switching a lamp off between calibration and stack costs the next stack a warm-up (C5).
  "As found" is what was asked.

### Breaks (task)

| Point | Break | Caught by (exit 101) |
| --- | --- | --- |
| 3 | `justified` always true | `never_less_light_than_today_without_a_measured_reason`, `ties_take_the_shorter_shutter` |
| 4 | focus tolerance ignored | `a_probe_holds_only_where_it_was_taken`, `an_earlier_probe_counts_only_for_its_own_lens_aperture_and_focus` |
| 7 | light never owed after the probe | `the_probe_leaves_the_lamp_as_it_found_it` |

One build, 5 of 47 failed as planned, then restored.

### What I ran

| Command | Exit | Result |
| --- | --- | --- |
| new cancel test before / after the fix | 101 / 0 | as above |
| `cargo test -p strehl-ui --bin strehl-ui -- own_run_callers probe` | 0 | 55 passed |
| `cargo test -p strehl-ui --bin strehl-ui -- capture` | 0 | 446 passed, 18 ignored |
| `cargo clippy -p strehl-ui --all-targets --no-deps -- -D warnings`; `cargo fmt -p strehl-ui -- --check` | 0, 0 | clean |
| `cargo test -p strehl-cli --lib -- stillness` | 0 | 10 passed |
| temporary measurement of the candidates on CLI-shaped surveys (removed) | 0 | S1 |

Not run: the whole desktop suite (it holds GPU tests). The golden off harness was not rerun; my change is
behind the probe's own switch and touches no planner function.

### What only the rig can prove, and the shortest procedure

Unproven until a rig run:
- that two one-position test runs really bring 4 + 4 RAWs to the PC and read conclusive;
- that seconds between the runs do not read as blur;
- Cancel mid-exposure with real RAWs in flight (the fix above);
- the shutter and the light as found;
- the survey's real time at a held long shutter.

Procedure: desktop from this branch, its own `--capture-settings` with `capture-plan.json` =
`{"plan":{"stillness_probe":true}}`, lamp managed and off before starting. About 15 minutes.
1. Calibrate on any subject. Let the probe run. Record:
   - two test runs of one group each at the busiest position;
   - a conclusive Stillness row;
   - both folders gone;
   - the host's shutter back at the plan's;
   - the light off again.
2. **Null for the time between runs:** two test shots of one four-shot group at the same short shutter, at
   the busiest position, taken one after the other as the probe takes them. Then
   `strehl stillness probe --long <first> --short <second> --json <out>`. It must read B1 and B2 kept
   1.00 within its stated error, conclusive. If it reads a loss, the probe's reading carries the gap.
3. **Cancel:** Calibrate again and press Cancel during the long run's exposure. Wait for the host to be idle.
   Check:
   - the host's transfer state is not failed;
   - the run folder is removed;
   - a two-plane stack started at once completes.
4. With `"exposure":"by-capture-time"` added, one calibration on a dim subject. Compare the survey's stated
   hold ("held to n s") with its actual duration in the journal, under 360 s.
