# Lane ctl: Capture's newer controls in the control interface (2026-12-11)

Brief: the root's message of 2026-12-11 (no file). Branch `impl/ctl`, base c5b715cb6 (`impl/integration`, every
reviewed lane merged). Worktree `C:\strehl-scratch\impl\wt\ctl`. Scripts and results in [ctl/](ctl/).

The problem: today's lanes added controls to the Capture step that the local control interface
(`docs/desktop-control.md`, `scripts/strehl-control.py`) could not press, so tonight's rig session could not
run "Measure this hold" or the Cancel links, and nobody had exercised them in a running desktop. Step 1 (this
section) adds what unblocks the rig session; step 2 (the audit of every control the lanes added) follows.

## Step 1: what was built

### Operations

Each is one `AgentCommand` variant (`crates/strehl-ui/src/agent-interface.rs`), dispatched in
`app-agent.rs`, and each runs the code its button runs. Nothing measures, cancels or decides twice.

| Operation | Helper command | Button | Code it runs |
| --- | --- | --- | --- |
| `cancel_stillness_probe` | `cancel-stillness-probe` | the probe's Cancel (plan column) | `CaptureWorkspace::cancel_still_probe` (as `PlanIntent::CancelStillnessProbe`) |
| `cancel_lamp_check` | `cancel-lamp-check` | the lamp check's Cancel | `CaptureWorkspace::cancel_lamp_check` (as `PlanIntent::CancelLampCheck`) |
| `hold_measure_open` `{name}` | `hold-measure open NAME` | a hold row's "Measure" | `apply_plan(PlanIntent::Hold(HoldIntent::Measure(name)))` |
| `hold_measure_start` | `hold-measure start` | the explanation's Start | `apply_plan(... HoldIntent::MeasureStart)` |
| `hold_measure_done` | `hold-measure done` | Done (an `ask` hold set by hand) | `apply_plan(... HoldIntent::MeasureHeld)` |
| `hold_measure_stop` | `hold-measure stop` | Stop | `apply_plan(... HoldIntent::MeasureStop)` |
| `hold_measure_close` | `hold-measure close` | Cancel on the explanation, Close on a result | `apply_plan(... HoldIntent::MeasureClose)` |
| (read) | `hold-measure state` | what the rows show | `capture.tools.hold_measure`, `capture.tools.hold_measure_refused` |

- The hold buttons go through `CaptureWorkspace::press_hold_measure(MeasureButton)`
  (`capture-hold-measure.rs`). It refuses, with the reason, exactly where the rows do not offer the button:
  Measure where `holds::measure_refusal` says no (the host busy or not fresh, a measure already open, or
  `hold_measure_blocked`: no engine, not calibrated, not four-shot, a calibration or probe running, holds kept
  standing), or the host cannot keep holds standing, or no hold has that name; Start only on the explanation;
  Done only when it waits for a hand; Stop only while it runs; Close only when it does not run. The rows'
  Measure button now reads the same `measure_refusal` (it used to compute the same three conditions inline),
  so the button and the operation cannot drift apart.
- Helper commands (`scripts/strehl-control.py`) have the form of `shutdown`: one fresh snapshot, one
  revision-bound request, never retried; the reply printed and the exit code 1 with the reason on a refusal.
  `hold-measure state` changes nothing.

### Snapshot fields (additive)

- `capture.tools.hold_measure`: null when none is open; else `name`, `route`, `stage` (`explain`, `measuring`,
  `applying`, `releasing`, `by_hand`, `done`, `failed`), `running`, `phase` (`index`, `of` 3, `kind`
  `released`/`held`, `elapsed_seconds`, `left_seconds`, `probes_read`), `probes_asked`, `probes_read`
  (`released`, `held`), `probe_waiting`, `failures_in_a_row`, `left_seconds` (the phases' time left: what is
  left of the phase measured plus the phases not begun at five minutes each; the host's apply and release
  waits and a by-hand wait not counted), `verdict` (`helps`, `no_difference`, `worse`, `inconclusive`),
  `speed`, `comparison` (the engine's whole `stillness_phases::Comparison`: arms with `kept`, `err`, `loss`,
  `smallest`, `two_sigma`; `settle_s`; `lines`), `probe_reading` (`stillness_hold::HoldMeasure`, the probe's
  own long-against-short reading), `error`, and the rows' words: `status`, `by_hand`, `lines`, `failed`,
  `offered_settle_s`. Public function `HoldMeasure::public(now) -> Value`.
- `capture.tools.hold_measure_refused`: why no hold's Measure is offered now, null when it is
  (`CaptureWorkspace::hold_measure_refused`).

### One behaviour change: Stop cancels the measure's own probe

`HoldMeasure::stop` (Stop, Close of an open measure, leaving Capture) released what the measure applied but
left a probe it had asked for running. The probe then held Start ("The stillness probe is running") for its
two groups and its reading, and the measure would never read it. Stop now also returns `Do::CancelProbe`
when a probe was asked and not read; the workspace runs the probe's own Cancel (`cancel_still_probe`), or,
for a probe only asked for and not yet started, withdraws the request. This is c8b's code; it is the
smallest change that lets "Start begins a capture at once" after a Stop. The root accepted it with step 1
(2c28b944e).

What the button did before: the panel's Stop sent `HoldIntent::MeasureStop`, which released what the measure
applied and marked it stopped; a probe it had asked for kept running to its end (two four-shot groups and
the engine's reading, about half a minute on the rig), holding Start meanwhile, and its reading was then
discarded. Now the button and the operation `hold_measure_stop` share one path (`apply_plan` with
`HoldIntent::MeasureStop`, then `HoldMeasure::stop`), and both cancel that probe. The same goes for Close
on an open measure and for leaving Capture.

### Who can reach the interface

Unchanged by this lane. The interface is the desktop's local mailbox (`agent-bridge.rs`): a folder with an
owner-only DACL and a capability in a protected `session.json`, enabled by the owner's "Enable agent access"
in a window, or by a headless/`--agent` launch that publishes the descriptor path. No network listener. The
new operations sit behind the same bridge, revision check and command pump as every other mutation. Anyone
who can read the owner's protected descriptor (the owner's account) can press these buttons; nobody else.

## Step 1: evidence

Environment: `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables-only debug, NASM from
`%LOCALAPPDATA%\bin\NASM` on `PATH` (the first build failed without it: "Unable to run nasm"). Debug builds in
the worktree's `target`. The accept lane held the GPU lock throughout; no GPU job was run.

| Check | Command | Result | Label |
| --- | --- | --- | --- |
| Interface tests against the host's own simulator | `cargo test --locked -p strehl-ui -- capture_command_tests hold_measure` (three runs, the first "Compiling strehl-ui") | exit 0 each, 11 passed | VERIFIED |
| Control: Stop without the probe cancel | the same test with `HoldMeasure::stop`'s new branch disabled | exit 101: `a_hold_measure_is_started_followed_and_stopped_through_the_interface` fails (`stillness.running` true after Stop) | MEASURED |
| Capture, agent and hold tests | `cargo test --locked -p strehl-ui -- capture agent hold` | exit 0, 563 passed, 18 ignored | VERIFIED |
| Clippy | `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0, "Checking strehl-ui" | VERIFIED |
| Format | `cargo fmt -p strehl-ui -- --check` | exit 0 | VERIFIED |
| End to end through the helper | `python -I experiments/frontier-impl-2026-12-10/ctl/e2e-ctl.py --repo . --bin target/debug --out C:\strehl-scratch\impl\ctl\e2e-4` | exit 0, every check passed ([ctl/e2e-ctl-result.json](ctl/e2e-ctl-result.json)) | VERIFIED |

The tests (`crates/strehl-ui/src/app-agent-capture-tests.rs`; harness `capture-control-harness.rs`) send
request JSON at a fresh snapshot's revision, check it and apply it as the bridge does, with the desktop's
Capture wired to `strehl_capture::session::Session` in demo mode (what `strehl-capture-headless --demo` runs):

- `a_hold_measure_is_started_followed_and_stopped_through_the_interface`: controls first (an unknown hold, a
  Start with nothing open, a Stop with nothing running: each refused with its reason); open `Fan` (an `ask`
  hold), explain, a second open refused; start and follow until its probe's run is on the host (stage
  `measuring`, phase 1 of 3 `released`, one probe asked, 880 to 900 s left, the rows' status line); Close while
  running refused; Stop (stage `failed`, "Measure stopped", the probe neither running nor wanted, its run
  followed, the host told to stop it when it was running); Close; then `start_capture` begins a run on the host
  (the host idle 65 ms after the Stop in the first run).
- `a_stillness_probe_is_cancelled_through_the_interface`: Cancel with none running refused; `measure_stillness`;
  its run on the host; Cancel (ended, "The stillness probe was cancelled"); a second Cancel refused; the host
  stopped, the run's folder removed, the plan's shutter (0.6 s) back.
- `a_lamp_check_is_cancelled_through_the_interface`: refused with none running; `check_lamp`; Cancel while its
  frames are taken; the host stopped, four-shot back, stage `failed`; a second Cancel refused.
- `a_hold_measure_is_refused_where_the_host_has_no_holds`.
- `stopping_cancels_the_probe_it_asked_for` (`capture-hold-measure-tests.rs`): the stage machine's part.

The end-to-end script runs this build's headless desktop (`strehl-control.py launch --capture
--capture-settings` in scratch, `LOCALAPPDATA` in scratch, no receiver started) against the real
`strehl-capture-headless --demo` on a free port of its own, and presses everything through the helper's new
commands and `call`. MEASURED in run 4: a calibration on the demo host found its busiest position on the third
try (the first two sweeps failed "The lens did not reach its position", a demo-host behaviour the script now
retries); the measure followed with `hold-measure state` (phase 1 of 3 released, 299.8 s left in the phase, 899 s
in all); Stop; `start_capture` accepted 0.46 s after the Stop with no refusal and a run began on the host; the
probe cancelled mid-run ("The stillness probe was cancelled"); the lamp check cancelled ("The lamp check was
cancelled"); `shutdown` exit 0 and the desktop gone. Earlier runs, kept as findings: run 2 (a build that by my
mistake still had the control's disabled branch) showed the demo host's probe can end by itself at once ("The
probe's folder was not reported": with no receiver on this PC the demo's runs name no folder), so the
Cancel mid-run is not always reachable on the demo host; the script accepts that outcome and says which it saw
(`probe_cancel_reached`), and the in-process test is the evidence for it. Runs 1 and 3 stopped at the
calibration's failed sweeps.

Processes: every desktop and host the script started was stopped by it (checked with `tasklist` and the
process list after each run). The other `strehl-capture-headless` and `strehl-ui` processes on the machine
belong to the c8a review and the accept lane; none was touched.

## Step 1: not done

- The full strehl-ui suite: the GPU lock was held by the accept lane. Run in step 2 (below): it passed.
- MCP: the capture operations have never been in the MCP tool catalog (`agent-mcp.rs` lists none of them);
  the new ones are not added either. A question for the root if acceptance uses MCP.
- A verdict end to end: only the rig gives the desktop real frames to read (as integration round 3 found).

## Step 2: the audit

Scope: every control and every state read today's lanes (c1, c3c2, c5, c6, c8a, c8b, g1 and the reworks)
added to the Capture step, its pre-flight strip, the rig settings and the holds' rows. Found by diffing
`crates/strehl-ui/src` from the plan's commit 413166fd8 to c5b715cb6 (new `PlanIntent`, `HoldIntent`,
`FlightIntent` and `Fix` variants, and every new button, link, toggle and line in `capture-plan.rs`,
`capture-holds.rs`, `capture-flight.rs`, `capture-rig-settings.rs`, `capture-preflight.rs`, `capture-lamp.rs`).
g1, x1, d1, p4 and p6 added no Capture control. "Raw" below means only the generic `capture_command`, which
sends a host command as written and skips the rows' own tests (which button is offered, what the command
carries).

| Control (lane) | Operation before ctl | Operation after |
| --- | --- | --- |
| Check lamp / Measure again; the lamp chip's fix (c5) | `check_lamp` | `check_lamp` |
| The lamp check's Cancel (c1 rework) | none | `cancel_lamp_check` |
| Measure stillness (c1) | `measure_stillness` | `measure_stillness` |
| The stillness probe's Cancel (c1 rework) | none | `cancel_stillness_probe` |
| "By capture time", the exposure rule's choice (c1) | none | `use_exposure_rule` |
| The step from the coherent width (c2) | no button: applied by the calibration's fill and Accept all | `accept_calibration` (unchanged) |
| Lamp rows in the rig settings: in each calibration, ripple rule, 100/120 Hz (c5) | none | `set_lamp_setting` |
| Disk row; remedies row and the Disk blocker's fix (c6) | open "Captures, storage and connection", a native window: Compact is `compact_capture`; another disk is chosen in the native UI only (documented) | unchanged; the rows are now readable |
| Measure this hold: Measure, Start, Done, Stop, Cancel/Close (c8b) | none | `hold_measure_open`, `_start`, `_done`, `_stop`, `_close` |
| "Use N s as its settle" (c8b) | raw | `capture_hold` `use_settle` |
| Hold switch (enable) (c8a) | raw | `capture_hold` `enable` |
| Earlier (c8a) | raw (a whole new order) | `capture_hold` `earlier` |
| Test (c8a) | raw | `capture_hold` `test` |
| Add a hold / Change, the form's Save (c8b) | raw | `capture_hold` `define` (`ask`, `outlet` only) |
| Remove (c8b) | raw | `capture_hold` `remove` |
| A by-hand hold's tick before Start (c8a) | raw (the whole ticked list) | `capture_hold` `tick` |
| Release now, holds kept standing (c8b) | raw | `capture_hold` `release_standing` |
| Release now, during a capture (c8a) | raw | `capture_hold` `release_now` |
| Retry a failed release (c8a) | raw | `capture_hold` `retry` |
| Done on "you can put it back now" (c8a) | raw | `capture_hold` `dismiss` |

| State read (lane) | Before ctl | After |
| --- | --- | --- |
| Pre-flight strip: chips (the lamp's among them), blockers, summary (c5, c6) | none (only `start_capture`'s refusal) | `capture.plan_view.preflight` |
| Plan footer: ends, disk row, "does not fit", remedies row (c6) | partly (`storage_required_bytes`, `storage_error`) | `capture.plan_view.footer` |
| Calibration readout, "what the rule adds", the probe's line (c1, c3c2) | partly (`stillness.row`, `exposure_rule.rows`) | `capture.plan_view.calibration` |
| Lamp line, its time on, "Measure again" (c5) | the line only (`tools.lamp_check.line`) | `capture.plan_view.lamp` |
| Measure this hold: stage, phase, probes, time left, verdict, numbers (c8b) | none | `capture.tools.hold_measure`, `hold_measure_refused` |
| Holds' rows: standing notices (watchdog), each hold's words, kept standing, ticks, caps, held, alerts, reminders, test line, errors (c8a, c8b) | raw host state only; this desktop's own holds error not at all | `capture.plan_view.holds` |
| In flight: "Holds applied, the stand settling: n of m s" (c8a) | the host's `starting` in the raw state | unchanged (computed from that state) |

Every new operation runs the code its control runs (`apply_plan` with the control's own intent) and is
refused, with the reason, where the control is not offered now. The rows and the operations read one test
for that: `holds::shown` and `holds::refusal` (the rig rows, plan rows, flight rows and the settle button now
use them for what they show and enable), `plan::rule_refusal` (the "By capture time" button), and step 1's
`holds::measure_refusal`. The form and the operation share `holds::shutter_ms` and `Draft::ui_hold`. The
words in `plan_view` come from the station's own functions (`strip_parts`, `footer_lines`/`footer_disk`,
`pass_view`, `lamp_view`, `standing_line`, `held_line`, `route_words`, `test_line`, factored out of the rig
rows).

### The limits

- A `command` hold is never created or altered through the interface: `capture_hold define` takes only the
  form's fields (`deny_unknown_fields`: a `hold`, `release` or `check` program is refused before anything
  runs), `Draft::ui_hold` refuses any route but `ask` and `outlet`, and `define` with `previous`, `remove` and
  `use_settle` are refused for a hold of a settings file. Through the raw `capture_command` the host refuses
  the same (`hold_define` with a command route or a program, changing or removing a settings file's hold):
  tested both ways. The settings file is never written (tested by its bytes).
- Enable, Earlier and Test of a `command` hold are offered, as the rig rows offer them ("ticked, ordered,
  tested and measured, nothing else"): they change no program or argument.
- Nothing is bound wider: no new listener, no new transport, the same mailbox and revision check.
- The raw `capture_command` passed `hold_desktop` and `hold_result`, the desktop hold runner's own reports;
  a caller could make the host believe a desktop `command` hold was applied or released when it was not.
  The root ruled (after step 2) that it refuses them, with a sentence pointing to `capture_hold`
  (`AgentCommand::validate`, so the bridge refuses before the pump). The other host commands were checked
  for the same kind (a report of a state rather than a request for an action): `hold_confirm` and
  `hold_dismiss` are the owner's own ticks and Done, `queue_retakes` asks for retakes; none else reports.
  Test `the_raw_capture_command_does_not_pass_the_hold_runners_reports`: failed first (exit 101, the report
  accepted), then `cargo test --locked -p strehl-ui -- capture_command_tests agent` exit 0, 85 passed;
  `-- capture hold` exit 0; clippy and fmt exit 0. VERIFIED.

### Step 2: evidence

| Check | Command | Result | Label |
| --- | --- | --- | --- |
| Interface tests against the host's own simulator | `cargo test --locked -p strehl-ui -- capture_command_tests` | exit 0, 6 passed (step 1's four, and `the_holds_buttons_work_through_the_interface_and_never_define_a_command`, `the_exposure_rule_and_the_lamp_settings_through_the_interface`) | VERIFIED |
| Capture, agent and hold tests | `cargo test --locked -p strehl-ui -- capture agent hold` | exit 0, 565 passed, 18 ignored | VERIFIED |
| Clippy, format | `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings`; `cargo fmt -p strehl-ui -- --check` | exit 0 ("Checking strehl-ui"); exit 0 | VERIFIED |
| The full desktop suite, at 7e9ac8503 | `cargo test --locked -p strehl-ui`, GPU lock held (queued behind p4c; 03:33:35 to 03:34:48) | exit 0, "Compiling strehl-ui", 1804 passed, 57 ignored | VERIFIED |
| End to end through the helper | `python -I experiments/frontier-impl-2026-12-10/ctl/e2e-ctl-2.py --repo . --bin target/debug --out C:\strehl-scratch\impl\ctl\e2e2-2` | exit 0, 16 checks passed ([ctl/e2e-ctl-2-result.json](ctl/e2e-ctl-2-result.json)) | VERIFIED |

The holds test, against a settings file with a `command` hold (programs given, never run) and an `ask` hold:
controls first (a command route, a program field, a change and a removal of the file's hold, its settle, an
Earlier on the first, a Test of a by-hand hold, a release with nothing standing, an unknown name: each refused
with its reason; the same four definitions through the raw `capture_command`, each refused by the host); then
an `ask` hold made, changed (settle 30 to 45), Fan moved first, ticked, Heater switched off, the rows' words
read from `plan_view` (no argument in them), the hold removed, and the settings file's bytes unchanged. The
end-to-end script does the same through the helper's `hold`, `plan-view`, `use-exposure-rule` and
`set-lamp-setting` against the real demo host: the refusals came back with exit 1 (2 for the program field:
the request does not parse), the host listed the changes, and the lamp settings were written to
`capture-lamp.json` in the scratch settings folder.

Scratch: `C:\strehl-scratch\impl\ctl` is removed at the end of the lane; what this record cites is in [ctl/](ctl/).
