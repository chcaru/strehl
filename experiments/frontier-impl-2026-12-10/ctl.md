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
smallest change that lets "Start begins a capture at once" after a Stop. For the root's review.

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

- The full strehl-ui suite: the GPU lock was held by the accept lane. Run in step 2 when the lock is free.
- MCP: the capture operations have never been in the MCP tool catalog (`agent-mcp.rs` lists none of them);
  the new ones are not added either. A question for the root if acceptance uses MCP.
- A verdict end to end: only the rig gives the desktop real frames to read (as integration round 3 found).
