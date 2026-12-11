# Lane c8b: C8 steps 6 to 8, and what the reviews of holds left open (2026-12-10)

Brief: [briefs/c8b.md](briefs/c8b.md) (in the main checkout; newer than this branch's base). Item:
`docs/proposals/2026-12-image-quality-frontier/capture.md`, C8. Worktree `C:\strehl-scratch\impl\wt\c8b`, branch
`impl/c8b`, base `59527213e` (`impl/integration`). Scripts and small results are in [c8b/](c8b/). A helper agent
built the two `strehl-cli` units and ran them on the rig's frames (its work is reported here as the lane's).

Nothing here names an appliance in the product: the furnace and the heating appear only in this record, the
rig instructions and fixtures' example names (as c8a's did).

## What was built

### The four points the reviews left open

| Point | What | Where |
| --- | --- | --- |
| `ask` and `outlet` holds made in the UI | Host: `UiHold` (name, route `ask`/`outlet`, outlet id or line, settle, cap, when, on_fail, enabled; no field can carry a program), kept in `<state_directory>/holds-ui.json` apart from `holds.json` (never written) and `holds-state.json`. Commands `hold_define {entry, previous?}`, `hold_remove {name}`. Refused: a `command` route, a name of the file's, a hold while applied, more than 16, the rig's own light and camera outlets (`Holds::reserve_plugs`, from `headless.json`'s `power`), an outlet that does not answer as itself on the capture LAN (identity read through the host's `PlugSwitch`). The file's holds win a name clash. Desktop: "Add a hold" in the rig settings, a square ruled form (name; By hand / Outlet; line or device id; settle; cap; shutter at least; if it fails shoot and mark), Change and Remove for holds made here. `command` holds show "defined in its settings file" and keep only tick, order, Test and Measure. | `hold.rs` (`UiHold`, `UiFile`, `Holds::{define, remove, reserve_plugs}`), `session.rs`, `bin/headless.rs`, `capture-holds.rs` (`Draft`, `Form`, `form_rows`) |
| A line in every stack's report | The Stack station's Capture tab (`run_events`, the capture's events kept with the stack) reads the hold events: a line per run of holds, "Holds: Heating (command), Fan (by hand) · settle 120 s · Heating released at its time limit · Fan released at the capture's end · Heating marked from plane 3 (cap) · not shot held"; retakes after the capture get their own line; each hold applied, settled, released, marked or failing is also an event (marks and failures "worth a look", on their plane). `CaptureRecord.holds`, `CaptureRecord.shot_held`. Nothing with no hold. | `run-events.rs` (`HoldsRun`), `app-station-stack-capture.rs` |
| A `hold` that died with its owner | The record notes the running `hold` program (`program: {pid, contained}`, written only while `hold` runs, cleared with the token). A watchdog that finds the owner gone and the program gone too releases at once instead of waiting `timeout_s` + 10 s. Gone: Windows, a contained program (its job killed what it started) whose process has exited or no longer exists; Unix, no process left in its process group (`hold` now leads a group of its own). A reused id reads as alive (the old wait). | `hold-sys.rs` (`program_gone`, `win::process_gone`, `unix::kill`), `hold.rs` (`RecordProgram`, `Lease::{set_program, run_hold}`, `run_program_noting`, `sweep`), `hold-desktop.rs` |
| The watchdog started inside the job | `start_watchdog` / `ensure_watchdog_started` say where the helper runs (`WatchdogStart::{Outside, InJob}`); a helper left in the starter's job sets a standing notice in the host's state (`holds.watchdog_warning`) and in the desktop agent's status (`watchdog_warning`) until a helper starts outside. Shown on the desktop (rig rows, plan's Holds, in flight) and on the phone page. `STREHL_HOLD_TEST_REFUSE_WMI=1` makes the WMI route refuse (Windows, only once breaking away was refused), for the process-level test. | `hold.rs`, `hold-desktop.rs`, `web/app.js`, `capture-holds.rs` |

### Step 6: "Measure this hold"

- `strehl_cli::stillness_hold` (helper agent): `HoldProbe::from_report` (a `strehl stillness probe` JSON),
  `measure(probes, held_at) -> HoldMeasure` (B2, "mid-band signal kept", per phase: mean, error = the larger of
  sd/sqrt(n) and rms(stated errors)/sqrt(n); inconclusive probes unused; under 2 usable a phase is
  Inconclusive; difference within two sigmas is NoDifference, else Helps or Worse; settle offered only when it
  helps: the first held probe from which all later ones sit within two of their own sigmas of the late-half
  mean, rounded up to 10 s). CLI `strehl stillness hold --released <probe.json>... --held ... [--held-at MS]`
  or `--released-runs/--held-runs long,short` (probed by hand).
- Desktop: a **Measure** button beside each hold (any route). It explains first and waits for Start ("A probe
  reads only the minute it runs in, so start while whatever X quiets is running"). Then probes back to back
  (each about 33 s on the rig, so not every 30 s) for five minutes released; then the hold is applied as a
  standing hold (`hold_stand {names:[X]}`) or, for `ask`, by hand with Done; probes for five minutes from when
  it held; released (`hold_release_standing`, or "You can put X back now"); the result's lines under the hold,
  and for a hold made here "Use N s as its settle" (a `hold_define` with the settle changed), for a file's hold
  "set its settle_s to N in the settings file". Stop, Close, and leaving Capture release what it applied. Three
  failed probes in a row, a hold that could not be applied, or one not applied within three minutes end it.
  Blocked (with the reason on hover): no engine, not calibrated (the busiest position), not four-shot, a
  calibration or probe running, holds standing for a calibration.
- `capture-hold-measure.rs`: the pure stage machine `HoldMeasure::step(&Seen) -> Vec<Do>` and its workspace
  wiring (`hold_measure_intent`, `poll_hold_measure`, `holds_local`).

### Step 7: the stillness trace

- `strehl_cli::stillness_trace` (helper agent): `trace(record, journal)` / `trace_at_offset`, `record_path(out)`
  (`<out>` with `four-shot-groups.json`). Reads p4a's per-group record version 1, and version 2's member
  `sigma`, member times and `member1_captured_unix_ms` when present. Per group the score is the rms over
  members 2-4 of each member's distance from that member's median position over the stack (the pixel-shift
  mechanism's own bias removed), photosites; a v2 member with a null sigma counts as unmeasured. Less still:
  a group above baseline + max(3 MAD sigma, 2 sigma, 0.05), or a 5-group window whose groups clear the
  window's limit; runs of 3 or more (one gap allowed) are named ("Planes 23 to 29 (05:16 to 05:17) were less
  still: ... 0.43 photosite rms ... against 0.21 elsewhere"). Hold spans and marks from the capture's journal.
  CLI `strehl stillness trace <record.json> [--capture DIR] [--json OUT]`.
- Desktop: the Stack station's Capture tab draws it under the capture's facts when the render wrote a record
  beside its output (`Run.output`): score against capture time, the usual level and the limit as hairlines,
  less-still spans shaded, marks as ticks, each hold's span as a ruled band beneath, the trace's lines under
  it, a tooltip per group. Read on a worker; the record's file is looked at once a second at most (so a record
  written when the render ends is picked up).
- C3's figure where the plan repeats frames is not drawn (no stack plan repeats frames today).

### Step 8: holds through a calibration and its review

- Host: standing holds. `hold_stand {names}` applies (in the background, in order) every enabled hold, or the
  named one, outside a capture and keeps it, with `settle_until_unix_ms`; caps still release it (marking
  nothing); a hold already standing is not applied again; refused while a capture's holds are applied or while
  that hold is being released. The next capture **takes them over** (`hold_applied` with `adopted: true` and the
  original held time; no second `hold`; only the settle still left is waited); standing holds the capture does
  not take (disabled since, or `when` does not apply) are released at its start. `hold_release_standing`
  releases them. A standing hold that failed is released at once.
- Desktop: a calibration sends `hold_stand` at its start when holds are enabled; the calibration's stillness
  probe waits until every standing hold is applied and settled; the plan's Holds rows show "Heating held until
  22:40 (29 min left); the next capture keeps it, and leaving Capture releases it; settling for 90 s more" with
  Release now; leaving the Capture station releases them (and stops a measure).
- Interpretation: "leaving the Capture step" is leaving the Capture station.

### Switches and defaults

No new switch. As with c8a's holds, everything here exists only when a hold is configured: with no
`holds.json`, no `holds-ui.json` and no desktop holds file nothing is applied, shown or journalled beyond what
c8a showed (the empty list in the rig settings, now with "Add a hold" where the host can make holds). The
engine is untouched (no file of the fold, gather, assembly or merge; `strehl-cli` gains two analysis modules
and two subcommands), so off-is-identical by SHA-256 does not apply (ARGUED from `git show --name-only`).

### Interfaces (all additive)

- Commands: `hold_define {entry: UiHold, previous?}`, `hold_remove {name}`, `hold_stand {names}`,
  `hold_release_standing {}`. Capabilities: `hold_define`, `hold_stand`.
- State `holds`: `entries[].defined` (`file`|`ui`), `entries[].outlet.id` (holds made in the UI only),
  `active[].standing`, `active[].settle_until_unix_ms`, `watchdog_warning`, `ui_settings_file`,
  `standing_applying`. Desktop agent status: `watchdog_warning`.
- Files: `<state_directory>/holds-ui.json` (`{"holds": [UiHold]}`). Hold record: `program {pid, contained}`
  (only while `hold` runs).
- Journal: `hold_applied.adopted` (taken over from a calibration).
- Env: `STREHL_HOLD_TEST_REFUSE_WMI` (test hook, see above).
- Public functions: `hold::{UiHold, RecordProgram, WatchdogStart, WATCHDOG_IN_JOB, start_watchdog,
  ensure_watchdog_started, run_program_noting}`, `hold::sys::program_gone`, `Lease::{set_program, run_hold}`,
  `Holds::{stand, release_standing, define, remove, reserve_plugs}`; `strehl_cli::stillness_hold::{Phase,
  HoldProbe, Verdict, PhaseFigure, HoldMeasure, measure}`, `strehl_cli::stillness_trace::{Trace, TraceGroup,
  HoldSpan, TraceMark, LessStill, trace, trace_at_offset, record_path}`.

### New `cfg(unix)` code (never compiled for Linux)

`hold-sys.rs`: `command.process_group(0)` in `spawn_contained` (Linux branch and the other-Unix branch);
`program_gone`'s Unix branch (`kill(-pgid, 0)`, `ESRCH`); `mod unix` (`extern "C" fn kill`, `ESRCH = 3`).

## Commands and results

Windows 11, this worktree, debug builds, `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables debug info,
NASM on `PATH`. No rig, no install, no timings. "Compiling"/"Checking" seen on every build quoted.

### Host

- `cargo test --locked -p strehl-capture` and `--no-default-features`: 177 passed each, exit 0 (base 172; new:
  `a_hold_program_that_died_with_its_owner_is_not_waited_for`, `a_watchdog_left_in_the_job_is_a_standing_notice`,
  `holds_made_in_the_ui_are_ask_or_outlet_and_never_run_a_program`,
  `standing_holds_are_kept_taken_over_by_the_capture_and_released_on_leaving`,
  `sys::a_program_that_ended_is_gone_and_a_running_one_is_not`). Rerun after the last host change: 177 passed each, exit 0.
- `cargo clippy --locked -p strehl-capture [--no-default-features] --all-targets --no-deps -- -D warnings`: exit
  101 first (one `iter().any` lint, fixed), then exit 0 both. `cargo fmt -p strehl-capture -- --check`: exit 0.
- Process level, `python -I c8b/e2e-c8b.py --bin target/debug --out <scratch>` (c8a's harness, the real
  `strehl-capture-headless --demo`, the hold fixture, processes killed with TerminateProcess), all four passed
  (MEASURED):

  | Scenario | Result |
  | --- | --- |
  | Kill the host 0.5 s into a 6 s `hold` (timeout 10 s) | released 4.5 s after the kill (c8a: 19.5 s, its second review 29.4 s with a 20 s limit); `hold` did not finish after the kill; final `released` |
  | Host in a kill-on-close job without breakaway | control (WMI allowed): no notice; with the WMI route refused: `watchdog_warning` set |
  | `hold_define` over HTTP | three program-carrying or command entries refused; an ask hold made, listed `defined: ui`, removed; a file's hold not removable; no argument in the state; `holds.json` byte-identical |
  | Standing | applied and kept; a 40-plane capture took it over (one `hold` run in all); released at Stop; `hold_release_standing` released it; host killed while standing: released 4.9 s later by the watchdog |

  A first run of `standing` failed: the third `hold_stand` came while the second release was still running
  and was silently skipped. Fixed: `stand` now refuses a hold being released ("apply it again when that is
  done"), and the script waits for the state. Another first-run failure was the script's (a fixture log reused
  from an earlier run).
- Controls, `python -I c8b/mutations.py <wt> host` (each mutation rebuilt, its test run, the file restored byte
  for byte): 5 of 5 caught, exit 101 each (the dead-program check off; no notice for a helper in the job; a
  command hold allowed in the UI; the rig's own outlet allowed; a standing hold applied again instead of taken
  over). A sixth (a cap of a standing hold marks a stack) is not observable: a capture's start clears pending
  marks; kept in the script, labelled so.
- No process left: a `Win32_Process` query for command lines with `c8b` after the runs returned none of mine.

### Desktop

- `cargo test --locked -p strehl-ui`: 1767 passed, 57 ignored, exit 0 (base 1760). After the last fix (a probe that cannot be asked for now also releases what the measure applied; found by clippy's lint on that branch), `cargo test --locked -p strehl-ui --bin strehl-ui -- hold`: 41 passed, exit 0.
- New tests: `hold_measure::tests` (5: released then held and released at the end, 9-10 probes a phase at 33 s;
  no difference; `ask` by hand sends nothing to the host; a hold that cannot be applied fails and is released;
  stop releases only what it applied), `run_events::tests::the_report_says_which_holds_were_applied_settled_released_and_marked`,
  `holds::tests::the_form_makes_ask_and_outlet_holds_and_says_what_is_wrong`. Controls
  (`mutations.py desktop`): the report line without marks, a measure that does not release what it applied:
  both caught (exit 101).
- Rendered offscreen from my own build (`c8b/shots.py`: the GPU queue and lock, `LOCALAPPDATA` and
  `--capture-settings` in my scratch), fixtures `plan+holds-c8b` (rig settings open, a measure finished, two
  holds made here, both notices, Heating standing and settling) at 1440x3400 and 1060x3400, `plan+holds-c8b`
  at 1060x720, `flight+holds-c8b` at 1440x940 and 1060x720; exit 0 each. VERIFIED by inspection: the first
  render at 1060 showed a hold's five buttons over its name (Pump, Fridge); the buttons now sit on a line of
  their own, right-aligned, and nothing overlaps at either width; the flight rows scroll above Pause and Stop;
  the ± of the result lines drew as a blot in this font, now written `+/-`. Not clicked (the helper renders
  without input); the form itself was not rendered (it opens from a click). PNGs are not committed.
- The trace's drawing was not rendered: no stack with a per-group record can be opened in this tree (p4a's
  writer is not merged here). Its reading is unit-tested in `strehl-cli`.
- `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings`, `cargo fmt -p strehl-ui --
  --check`: clippy exit 101 first (one `collapsible_if`, which hid a lost release: fixed above), then exit 0 ("Checking strehl-ui" seen); fmt exit 0.

### CLI units (helper agent)

- `cargo test --locked -p strehl-cli --lib -- stillness_hold stillness_trace`: exit 101 first (2 failures,
  fixed), then 19 passed, exit 0; every guarding test asserts its failing variant. `rustfmt --edition 2024
  --check` on the four files: exit 0. `cargo clippy --locked -p strehl-cli --lib --tests --no-deps`: no lint in
  these files (the crate's base lints remain). Rerun here: `cargo test --locked -p strehl-cli --lib -- stillness_hold stillness_trace stillness::` 28 passed, exit 0; clippy `--lib --tests --no-deps` exit 0 without `-D warnings`; rustfmt check exit 0.

## "Measure this hold" on the rig's series C

`c8b/chold.py`: the 24 probes of series C (`C:\strehl-scratch\impl\rig\caps`, read only; 3.2 s ISO 100 against
0.4 s ISO 800, four-shot, at 56500, f/8) with the current probe, then `strehl stillness hold`. All 24 probes
usable; B2 reproduces c3c2's `chold.txt` (0.9899 against 0.98987). Outputs `c8b/hold-{a,b,c}.{txt,json}`,
`c8b/chold-probes.json`. MEASURED.

| Reading | Released | Held | Difference | Verdict |
| --- | --- | --- | --- | --- |
| (a) the measure as specified: phase 1 (Heat, furnace running throughout) released, phase 2 (off) held | 1.009 +/- 0.022 | 0.978 +/- 0.015 | -0.031 +/- 0.026 | no measurable difference (within +/-0.05) |
| (b) phase 0 (off) released, phase 1 (running) "held" | 0.990 +/- 0.011 | 1.009 +/- 0.022 | +0.019 +/- 0.024 | no measurable difference |
| (c) control: phase 3 (Heat, idle) released, phase 2 held | 0.983 +/- 0.013 | 0.978 +/- 0.015 | -0.005 +/- 0.020 | no measurable difference |

**What it reads: the hold makes no measurable difference on series C.** Not believable as a reading of the
furnace against the research record (0.89 released, 0.98 held at 1 s; 0.910 / 0.900 at 3.2 s on the night's
series): this afternoon's running furnace cost nothing measurable at 3.2 s (B2 1.01, the stillest phase).
The action itself is not at fault: its two-sigma band here is +/-0.05, so the night's 0.08 to 0.10 loss would
have read "helps" (DERIVED). The specification's on-rig acceptance (within 0.02 of 0.89 / 0.98 at 1 s) is not
met by these frames and cannot be: they are at 3.2 s and show no furnace effect. It needs a run while the
furnace's effect is present (the night). The spec's falsifier ("no difference with the furnace running") is
met by this one reading; one afternoon is not enough to call the hold not worth having.

## The trace on real records (helper agent; `c8b/trace-*.txt`)

- Control, the 1 s repeat series through a furnace start (`results-memberstack-stillE.json`, converted to a
  version-1 record by `c8b/memberstack_record.py`): names planes 23-29 (0.43 rms) and 40-44 (0.44) against 0.21
  elsewhere; furnace running from plane 17. Both named spans are inside it; the quiet middle (30-39) is not
  named. PASS (the step is shown, not its whole span).
- Failing input first: stillE's furnace-off groups alone name nothing. PASS.
- Held out, the 3.2 s furnace series (stillD): names nothing, so it does **not** show its furnace (the spec's
  control is stillE; recorded as a limit).
- p4a's version-1 product record names planes 34-37; p4b's version-2 records of the same stack and of D name
  nothing (the call sits at the margin between versions). A dense v2 record with 9 of 31 groups measurable is
  unreliable.
- The rule was chosen after looking at stillE (the per-group rule alone named one group); a variant that
  flagged window groups above the baseline failed its control (one shaken group in eight named as spans).

## Acceptance

| Line | Result |
| --- | --- |
| Review: `ask`/`outlet` holds made in the UI; `command` file-only; network rule kept | PASS (unit, process, mutations) |
| Review: a line in every stack's report | PASS (unit; drawn in the Stack station's Capture tab, not rendered) |
| Review: a `hold` dead with its owner is not waited for | PASS on Windows (4.5 s against 19.5-29.4 s); Linux not compiled |
| Review: standing notice when the watchdog is left in the job | PASS on Windows (control and refusal); Linux: the timer cannot be seen from the host, no notice |
| Step 6: released then held, five minutes each, as often as the probe allows; helps / no difference / inconclusive from the stated error; settle offered; by-hand path | PASS on the stage machine and the analysis (unit); not run against a camera |
| Step 6 on series C | no measurable difference; not believable against the night's furnace (above) |
| Step 6 on the rig: within 0.02 of 0.89 / 0.98 at 1 s | NOT RUN (rig lane) |
| Step 7: positions per group against time, holds and marks drawn, less-still planes named | PASS on stillE (control) and its failing input; stillD not shown (limit); drawing not rendered |
| Step 7 on the rig: flat when held, the step through a furnace start | NOT RUN (rig lane) |
| Step 8: probe taken applied and settled; kept through review within caps; capture reuses; time left shown; leaving releases | PASS (host unit and process; desktop wiring by reading and render); the calibration flow itself not run against a camera |
| Everything fits at 1440 and 1060 | PASS for the rig rows, plan rows and flight rows (renders); the form and the trace not rendered |
| Linux, macOS | NOT RUN (no target) |

## What the rig lane must do

1. Install this build of the host on the Pi and the desktop on the PC (the root's install), the watchdog units
   enabled; the thermostat script as a `command` hold in `/etc/strehl-capture/holds.json` (`settle_s` 0,
   `max_minutes` above the run), as c8a's record says.
2. Measure while the furnace's effect is present (at night, the furnace running): Capture, calibrate the
   subject at f/8, set the plan's shutter to **1 s**, open the rig settings, press **Measure** beside the hold
   and **Start** while the furnace runs. Leave it ten minutes (it applies the hold at five, releases at ten).
   Keep the thermostat log (every 20 s) for the window. Read the result lines under the hold: acceptance is
   released within 0.02 of 0.89 and held within 0.02 of 0.98. Also note the settle it offers. If the furnace
   stops by itself in the first five minutes, the reading is void: repeat.
3. A control the same night: Measure again while the furnace is idle (expect no measurable difference).
4. Two stacks for the trace, both rendered with the per-group record (p4a's writer merged): one shot held, one
   shot through a furnace start (hold disabled, start it while the furnace is idle and let it start). Open each
   in the Stack station's Capture tab: the held one flat, the other naming planes from the furnace's start;
   check the hold's band and the report's "Holds:" line on the held one.
5. Step 8 on the rig: calibrate with the hold enabled; check the hold applies at the calibration's start, the
   stillness probe waits its settle (with `plan.stillness_probe` on), the plan shows the time left, Start takes
   the hold over (one thermostat change, not two), and leaving Capture before Start releases it.
6. Compile the host for the Pi first: the new Unix code (above) has never been compiled.

## Not done, and why

- Rig and Linux: as above. macOS not run.
- The trace's drawing and the hold form were not rendered (no record in this tree; the form opens on a click).
- C3's figure for repeated frames in the trace: no plan repeats frames.
- The phone page shows the notice and standing holds but cannot make holds (the desktop is "the UI").
- The measure's probes are also recorded in the stand's record (`LensMemory.stand`, C1's input); the last probe
  of a measure is a held one.

## Risks

- Step 8 changes what a calibration does for a user with holds enabled (they now go on at its start). That is
  the specification; with no hold nothing changes.
- A standing hold lasts until its cap if the desktop goes away without leaving Capture (crash): the cap and
  the watchdog are the guard, as for a capture's hold.
- A `hold` that detaches a helper on purpose (breakaway or a new session) is not seen by `program_gone`; such a
  helper could apply the hold after the early release (as c8a's review noted for breakaway).
- An outlet hold made in the UI can be pointed at any plug of that model on the capture LAN that answers as
  itself; the cap is unchanged (1 to 1440 min).
- `STREHL_HOLD_TEST_REFUSE_WMI` is a test hook read by shipped code (as `STREHL_HOLD_WATCHDOG_EVERY_MS`).
