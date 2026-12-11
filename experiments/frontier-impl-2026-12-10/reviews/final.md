# Final review: the late changes on top of 71a2ada52 (2026-12-11, small hours)

Reviewer: independent; I wrote none of these changes. Worktree `C:\strehl-scratch\impl\wt\rr-final`,
branch `impl/rr-final`, started at 80907831b (the build installed tonight). Scope: `git log --first-parent
71a2ada52..80907831b` (11 commits: the p4b, p4c, c8c and ctl merges, the integration's member-offsets
patch and its final checks), read with `git diff 71a2ada52 80907831b -- <path>` and the lanes' notes.
Limits tonight: at most four build jobs, no graphics card until the root's word (renders queued until
then), no rig, no installs, no timings.

## Verdict

**ACCEPT WITH FIXES.** The master is byte-identical on the GPU fold, the CPU fold and across a forced device loss (renders below, run after the rig session).

The engine's per-run state is right on the default path: the N11 rebuild's scale now rides on the
parked group and the arithmetic that reaches the fold is the same as before, bit for bit (argued below
and checked by renders). I found no double count and no loss in the four-shot counts, including across a
retried pass. The control operations call the buttons' own code and are refused where the buttons are
not offered. I fixed three small defects, each with a test that failed first; two findings go to the
root for a decision (they change what the owner sees or reach past the late changes).

## Fixes I made

| Commit | What | Control |
| --- | --- | --- |
| 9ace379d4 | **A reminder to put a hold back went even when the hold was not applied again.** The host cleared "you can put it back now" before applying the hold, so a by-hand hold that failed at the next start (its box not ticked) or a standing hold that failed lost its reminder, though nothing had changed and the hold may still be in its quiet state. Now it goes only when the hold is applied (or a standing hold is taken over). `crates/strehl-capture/src/hold.rs` (`apply_all`, `apply_standing`). | `a_reminder_stays_when_the_hold_is_not_applied_again` failed before the fix (`left: []`, `right: ["Fan"]`, the start case), passes after; the acceptance lane's `a_reminder_to_put_a_hold_back_goes_when_it_is_applied_again` still passes. Host suite 182 passed. |
| ae710d75a | **The control interface's time left for "Measure this hold" left out the settle waits.** The held-first order (c8c) made a held phase its settle wait and five minutes; `HoldMeasure::public` (ctl, written before) still counted every phase at five minutes: a held phase read 0 s left with its settle still to run, and the whole measure left out both settle waits. An integration adaptation missed at merge dedcd26e5. The `hold_measure_start` documentation (agent interface, `docs/desktop-control.md`) still gave the old released-first order; corrected. | `public_time_left_counts_the_held_phases_settle` failed before (`left: 900`, `right: 1140`), passes after. |
| 51fdee482 | **A stopped by-hand measure did not say the hold could be put back.** An `ask` hold set in its quiet state by hand and then stopped in its held phase is still in that state; only a finished measure said "You can put ... back now." | `a_stopped_ask_measure_in_its_held_phase_says_put_it_back` failed before (lines `["Measure stopped"]`), passes after; it also checks that a measure stopped in a released phase says nothing. |

## Four pieces I broke, each caught

`scratch/mutate.sh`-style: one line changed, the test binary rebuilt, the named tests run, the file
restored from Git (logs were in my scratch).

| Broken | Caught by | Exit |
| --- | --- | --- |
| N11's scale not carried on the parked group (`n11_scale` returns `None`, `pixel-shift-cmd.rs:2560`) | `exact::tests::a_run_does_not_take_another_runs_rebuild_scale` | 101 |
| The measure's end does not release the hold it applied (`finish`, `capture-hold-measure.rs:367`) | `hold_measure::tests::a_measure_runs_held_released_held_and_finds_a_shared_loss` | 101 |
| The raw `capture_command` passes `hold_result` (`agent-interface.rs:697`) | `capture_command_tests::the_raw_capture_command_does_not_pass_the_hold_runners_reports` | 101 |
| The Checks tab ignores the engine's four-shot line (`run-record.rs:295`) | `run_record::tests::the_four_shot_row_counts_every_group_the_render_did` | 101 |

Each restored file was checked clean against `HEAD` afterwards.

## The root's questions

### 1. Per-run state in the engine

- **Ownership (VERIFIED by reading).** `StackGroups` is built once per pass attempt
  (`run_pyramid_attempt`, `merge_cmd.rs` ~9942) and dropped with it. `n11_scales` (a `Mutex<HashMap>`) is
  written by `assemble_measured` on the decoder threads and read by `assemble_measured_rows` (the partial
  rebuild) on the same; the fold never reads it. The fold reads the scale from the parked
  `MeasuredGroup::noise_scales`, which moves with the group: `take_measured` on the CPU fold
  (`load_frame_impl_observed`, `merge_cmd.rs` 8775-8777, into `WarpScratch::noise_scales`, set for every
  frame as `assembled` is) and on the GPU fold (`gpu_start`, carried in `GpuStarted` to `gpu_finish`, which
  builds the frame model). A group parked by one thread and taken by another carries its own scale; no
  shared map is read by frame index any more. `frame_model` is called only from those two places.
- **A retried pass after a lost device** (`gpu_lost::surviving` re-runs `run_pyramid_attempt`) builds a
  fresh `StackGroups`: it re-measures (from the process's `measured_groups` cache) and re-parks every
  group with its scale. Before, the scale map outlived the failed attempt; its values were the same, so
  no difference in bytes is expected. Where a partial rebuild finds no scale yet it returns `None` and the
  frame is decoded whole, which parks the scale: the same as before.
- **Default path arithmetic (VERIFIED by reading).** Old: `noise.with_variance_scale(s)` (times
  `ASSEMBLED_VARIANCE` only under `STREHL_DEMOTED_NOISE=model`), refused at `s == 1` or non-finite. New:
  `[s; 3]` through the colour branch, `k = 1.0` unless `model`, then `with_plane_variance_scales` with the
  same value for every plane: the same two float operations on each of the four planes (`noise.rs`
  355-391), the same refusals. `measured-unscaled` still carries no scale (old: `record_scale` returned
  early; new: `n11_scale` returns `None`).
- **Renders (MEASURED).** Release build of this branch (engine source identical to 80907831b's), `strehl.exe`
  sha256 `5120afa3...`; `reviews/final/render.py` (the integration's: the desktop's render settings, a fresh
  `STREHL_CACHE_DIR` per arm, the GPU queue and lock) on `stack-1796903300319-8919`. The capture folder's
  listing (names, sizes, mtimes) was the same before and after every arm.

  | Arm | Exit | master.tiff | result.tiff |
  | --- | --- | --- | --- |
  | GPU fold | 0 | `8a3fde3a14b0...` | `d2c19aa35a04...` |
  | CPU fold (`STREHL_GPU_FOLD=off`) | 0 | `8a3fde3a14b0...` | `d2c19aa35a04...` |
  | GPU, `STREHL_GPU_LOSE_AT=20` | 0 | `8a3fde3a14b0...` | `d2c19aa35a04...` |

  The loss arm's log: "destroying the device after the fold's frame 20", then "gpu lost: ... loss 1 of this
  render, STREHL_GPU_LOST=retry" and the pass again from its start. The default path exercises the changed
  code: the render rebuilt 22 refused groups (N11), each gated with its carried scale.
  `STREHL_WARPMAP` could not be used: it names an existing map, and this render solves two (the
  lateral-colour preview's 7 frames and the full 52, which the named map's frame-count check would refuse);
  the fresh cache directory isolates instead, as the integration's renders did, and the unchanged listing
  shows no write into the capture.
- **A lost pass's report (finding, minor).** The interrupted attempt printed its own `four-shot groups: 40
  groups ...` line and wrote the per-group record for the 40 groups it had reached; the retry printed the
  52-group line and overwrote the record (52 entries, one per frame, byte-identical to the GPU arm's
  record). The desktop keeps the latest line, so it shows 52. If the retried pass itself failed, a CLI user
  would be left with the partial record beside no output (the desktop removes it).

Left as the p4b lane left them (off by default, ARGUED harmless on shipped paths, which render one stack
per process): `demoted_noise::folded` keyed by frame index (`STREHL_DEMOTED_MEMBERS=fold` only);
`measured_groups` and `windowed` keyed by member files. The exact plans are now built once per pass, not
once per process: twice under `--refine-ca` with `exact` (default off; a cost for rule 51 when `exact`
ships).

### 2. Each pass reports its own refused groups

- **No double count (VERIFIED by reading, tests pass).** The per-group record is a `BTreeMap` by frame
  index in each pass's `StackGroups`: one entry per group, written only by the render pass (not the
  lateral-colour preview, `merge_cmd.rs` ~10111). The desktop's Checks tab now takes its numbers from the
  engine's `four-shot groups:` line (`four_shot_counts`, which also checks that the parts sum to the
  whole), the latest full pass's value (`pipeline.rs` `summarise`; the preview's lines are skipped), and
  names planes from the per-plane lines, which it keeps in a map and a set by frame.
- **A retried pass** now says each group's lines again (per-pass `Said`); before, the retry stayed silent
  for groups the lost attempt had said. The desktop keys those lines by frame, so nothing is counted twice;
  the line and the record come from the retry alone. Nothing is lost.
- Older renders without the line fall back to the per-plane count (`four_shot_check`).

### 3. The calibration's member offsets from the engine's measurement

- **Same numbers as the engine for the same frames (ARGUED by reading).** `stillness::group_placement`
  calls `pixel_shift_windows::measure` on the same views (`view` = `views_of`) with `settings(level_floor_dn
  (G1 read floor, G1 gain))`, the model from `profile::noise_model_for(camera, iso, levels)`: the stack's
  model (`StackGroups::noise_of`) and the exact assembly's `window_settings`. They differ only when the
  camera profile is not trustworthy: the probe then uses 40 DN, the engine the untrusted model. The
  integration's ignored plant test asserts equality (`integ_stilld_plant`); I did not run it (needs the
  RAWs, minutes in release).
- **When the engine refuses a member,** the probe still reports its position (by design, `accepted` and
  `reason` in the JSON), and a member with no finite position makes the group "unmeasured". **Finding for
  the root (it changes what the owner sees):** the probe's text never says a member was refused, so
  "drift", "worst" and "more than half a photosite from its place" may rest on a member placed from one or
  two windows or with a spread above the engine's limit; and an unmeasured group is worded "not measured
  (no window with detail)" also when windows were found but a member's kept set emptied
  (`stillness-cmd.rs` ~2225).

### 4. The control operations

- **Each calls the button's code (VERIFIED by reading and tests).** `capture_hold` goes through
  `holds::refusal` (the same test the rows' buttons now read for being shown and enabled), then the form's
  own check for Define, then `apply_plan(PlanIntent::Hold)`, as a click does. `hold_measure_*` go through
  `press_hold_measure` (refused unless the panel shows that button) and `apply_plan`. `use_exposure_rule`
  reads `rule_refusal`, which the row's button now reads; the refusal equals the old `editable && !current`.
  `set_lamp_setting` takes only the two ripples the row offers. The cancels call `cancel_still_probe` /
  `cancel_lamp_check`. A `command` hold cannot be defined: the form's `ui_hold` makes `ask` and `outlet`
  only, and the host's `HoldDefine` carries no program (`UiHold`). Tests:
  `the_holds_buttons_work_through_the_interface_and_never_define_a_command` and the other six in
  `capture_command_tests` pass.
- **The raw `capture_command` (finding for the root, older than these changes).** Only `hold_desktop` and
  `hold_result` are refused now. It still sends `hold_stand`, `hold_define` (ask/outlet), `hold_enable`,
  `hold_order`, `hold_remove`, `hold_confirm` at any time: the host refuses `hold_test` mid-capture and
  `hold_stand` while a capture's holds are held, but not the list changes, which the buttons offer only
  between captures (`session.rs` 405-460). Nothing there can create a program or a `command` hold.
- **Who can reach it (ARGUED by reading).** The local agent mailbox, not a network listener: a session
  directory created private under the user's application data, with a random capability in
  `session.json` (`agent-bridge.rs` 66-78); enabled by `--agent`/`--headless` or the Agent pane. Any
  process of the same user that can read that file can call it.
- Minor: a tick through `capture_hold` is accepted for any enabled by-hand hold (`asks()`), where the plan
  rows show only those that apply to the plan.

### 5. The hold measurement

- **Held first, settled baseline, "not settled" (VERIFIED by tests).** `stillness_phases` tests pass
  (including `an_unsettled_held_phase_after_the_release_is_not_a_baseline`,
  `a_first_held_phase_still_changing_says_the_stand_was_not_settled`), and
  `held_first_reads_the_loss_where_released_first_has_no_baseline`. Each phase is cut in two blocks
  (halves), so a held phase longer by its settle wait is still two blocks: unequal lengths change block
  sizes, not the logic. The first phase's drift is said, not acted on: the verdict still uses it as the
  reference (the lines say so).
- **Release (VERIFIED by reading, tests).** End: `finish` releases what it applied (the last phase is held).
  Stop and every failure go through `stop`: releases if applied, cancels an asked probe. A hold lost
  during a held phase: finishes with what was read. Not applied within three minutes: fails and releases.
  Leaving Capture: `leaving_capture` stops and releases standing holds. **Desktop dies or quits:** nothing
  releases a standing hold but its cap (`max_minutes`, 90 by default) or the next capture taking it over;
  `on_exit` does not stop the measure. That was so for the calibration's standing holds and for the old
  middle phase; held first makes the window the whole measure. ARGUED, not tested.
- Minor, older than these changes: when `measure_stillness` refuses a probe the measure asked for, the
  error path releases but does not carry out `Do::CancelProbe`, so `still_probe_powers` keeps the
  measure's detail path for the next ordinary probe (`capture-hold-measure.rs` ~850).

### 6. The four-shot record under its final name

- A completed render publishes it (read whole, checked to be a record, `publish_no_replace`); a failed or
  cancelled one removes the partial name (`discard_partial_record`). If publication fails after the record
  is published and before the photograph, the record stays under its final name beside no photograph; a
  failed render's folder is its own and no run record points at it, so no reader takes it for a finished
  render (ARGUED). An older stack without a record: nothing to publish, and the Capture tab says "No
  stillness trace: ..." (`trace_missing`). Minor: that sentence also shows while a render is still running.
  Test `the_group_record_is_published_with_the_render_and_the_trace_reads_it` passes.

### 7. The reminder

Cleared when applied again (host `forget_reminder`; the desktop also hides a reminder for a hold that is
held or releasing). It was also cleared when it should have stayed: fixed in 9ace379d4 (above).

### 8. The integration's adaptations

The four merges in round 3 had one textual conflict (`StackGroups` gaining both `n11_scales` and `said`):
both kept, rightly. The ctl operations met held first correctly (they press the button's code), but
`HoldMeasure::public` and the Start documentation were not adapted: fixed in ae710d75a.

## The hold list changed while a hold is applied (root's question, after the renders)

Demo host only: `strehl-capture-headless.exe --demo` (debug build of this branch), its own configuration,
state folder and `holds.json` in my scratch; a `command` hold "Heating" whose hold and release run the
test fixture (`hold-fixture.exe`) against a mark file in my scratch; driven over the host's own HTTP API
by `reviews/final/drive.py`. In each case, once the hold was applied, the raw command `hold_enable` turned
it off and `holds.json` was rewritten without it; the mark still read `held` two seconds later.

| Case | Result (MEASURED) |
| --- | --- |
| The capture ends (13 planes) | released; journal `hold_released`, `ended: capture_end`; no record left |
| The capture is cancelled (`stop`) | released; `ended: capture_end`; no record left |
| The host process is stopped (killed by its id mid-capture) | released about 2 s after the kill by the host's detached watchdog helper, from its record |
| "Measure this hold" (`hold_stand`, then `hold_release_standing`) | released |

The host releases from the record it wrote when it applied the hold (its release program and token, the
lease in the state folder), never from the list as it reads now. No hold was left applied, so there is no
defect and I wrote no fix. Two tests now pin it in-process (010452a63, tests only):
`a_hold_taken_off_the_list_mid_capture_is_still_released` (off, rewritten, unreadable file; end and cancel)
and `a_standing_hold_taken_off_the_list_is_still_released`. A list change while a hold is applied is still
accepted (only removing or changing a hold made here is refused while it is applied); harmless for
release, as shown. A graceful host stop (Ctrl-C) was not tried: the binary exits right after asking the
worker to stop, so its release would also fall to the watchdog helper or the next start's sweep (ARGUED).
Every host I started was stopped by its id; their watchdog helpers exited by themselves. Five other
`strehl-capture-headless` processes from `c8a-review` scratch are running; not mine, left alone.

## What I ran

All with `CARGO_BUILD_JOBS=4 CARGO_INCREMENTAL=0`, line-table debug info, `STREHL_GPU_FOLD=off` for
tests, never `-q`.

| Command | Result |
| --- | --- |
| `cargo test --locked -p strehl-cli -p strehl-ui -p strehl-capture --lib --bins --tests --no-run` | exit 0 (all targets: the base line's `native-cfa-develop` example error) |
| strehl-cli lib tests `demoted_noise pixel_shift_cmd:: stillness measured_assembly` (CPU) | 105 passed, 6 ignored, exit 0 |
| strehl-ui tests `capture_command_tests hold_measure capture_workspace::holds run_record ...` (CPU; the full desktop suite has GPU tests, not run tonight) | 33 passed at 80907831b; after my fixes 31 + 22 of the narrower sets, exit 0 |
| `cargo test --locked -p strehl-capture` | 181 passed at 80907831b; 182 after 9ace379d4, exit 0 |
| `cargo clippy --locked -p strehl-capture / -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0 |
| `cargo fmt -p strehl-capture / -p strehl-ui -- --check` | exit 0 |
| `cargo test --locked -p strehl-capture --no-default-features` (the Pi's build) | 182 passed, exit 0 |
| `cargo build --locked --release -p strehl-cli --bin strehl` (engine source identical to 80907831b's: my commits touch no crate the CLI depends on) | exit 0, `strehl.exe` sha256 `5120afa3...` |

## Not checked

- The full desktop suite and the CLI suite with GPU tests (graphics card reserved tonight).
- The plant test `integ_stilld_plant` (RAWs, minutes in release).
- The desktop in the real UI (no instance started).
- Anything on the rig.

## Fit to stay installed

Yes. Its master is byte-identical on both folds and across a lost device (MEASURED above), and no hold is left applied when the list changes under it. The three defects I fixed (a lost reminder, a wrong time-left figure in the control interface, a missing 'put it back' line) are small and none harms a capture or a render; they can wait for the next install.
