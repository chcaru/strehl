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

## Rework

The review ([reviews/c8b.md](reviews/c8b.md)) accepted everything except step 6, with fixes. Step 6 is rebuilt to the
root's ruling. The rest is as reviewed, plus the trace items below.

### The defect

"Measure this hold" judged each probe by C3's ratio of a long exposure to a short one taken in the same minute. A
disturbance that blurs both exposures alike (the furnace: fast vibration, moving warm air) cancels in that ratio. On
series C it read "no measurable difference", but the same shutter compared across the phases reads 0.88 to 0.89
with the heater running, against about 1.00 off (MEASURED by the review).

### What step 6 measures now

- **Phases at the same shutter.** `strehl_cli::stillness_phases` (`stillness-phases.rs`, tests
  `stillness-phases-tests.rs`) compares the frames taken while the hold was held with the frames taken while it was
  released.
  - Per group, each member's two green lattices' cross power: detail that repeats. Noise is independent between
    the lattices, so it does not count.
  - The cross power is in contrast units (the level divided out), averaged over the members, and summed over the
    tiles that are clear in every group of that shutter.
  - The reading is in B2, the probe's band. B1 is kept as well.
- **Each arm on its own.** The long groups (the plan's shutter) are compared with each other, and the short groups
  with each other.
  - The verdict is the long arm's.
  - If the short arm loses at least half as much as the long arm, the line says "fast: a shorter shutter will not
    escape it".
  - If only the long arm loses, it says "slow".
- **Phases alternate.** A released phase is judged against the held phases on both sides of it in time.
- **The error comes from the scatter between blocks of the same kind.**
  - Each phase is cut into two blocks. Consecutive blocks of one kind, in time order and across phases, give the
    scatter.
  - The error is never smaller than the blocks' own error.
  - With no two blocks of one kind the reading is inconclusive.
  - With only one phase of each kind, a line says that a drift between the phases is not in the error.
- **Held groups taken within `settle_s` of the hold are left out.**
- **The verdict in plain words.**
  - A loss beyond two errors reads "helps"; below minus two errors, "less still with the hold applied"; otherwise
    "no measurable difference".
  - "No measurable difference" also says how much more loss these frames would have needed to read as one, gives
    the two-error band, and adds: "What the hold stops may not have been active while it was released: measure
    again while it is."
  - The settle time is offered only when the hold helps.
- **The probe's own long-against-short reading** stays as a second line. It is labelled as seeing only blur inside
  one exposure, and is never the verdict.
- **CLI.**
  - `strehl stillness powers <run> [--groups a-b] --json`: each group's detail per tile, small enough to keep.
  - `strehl stillness probe ... --powers FILE`: the probe writes its two groups' detail as a by-product. No second
    decode and no new capture logic.
  - `strehl stillness compare <phases.json> [--plant-loss x]`: the comparison. `--plant-loss` is a hidden control.
- **Desktop.**
  - The measure runs released, held and released again, five minutes each (about 15 min). Probes run back to back,
    and each writes its detail file into a temporary folder that is removed with the measure. The comparison runs
    on those files at the end.
  - An `ask` hold is applied and put back by hand ("Put X back now, then press Done").
  - The explanation tells the user to start while the disturbance runs.
  - Changed: `capture-hold-measure.rs` (stage machine `Measuring`/`Applying`/`Releasing`/`ByHand`;
    `Do::Probe(path)`), `capture-workspace.rs` (`still_probe_powers`, passed as `--powers` to the probe), and
    `capture-holds.rs` (the words).

### Real frames (MEASURED)

Commands: `python -I c8b/phases.py <release strehl.exe> <scratch> c8b/rework`, exit 0, each command exit 0. Output
is in [c8b/rework/](c8b/rework/) (`phases.txt`, `compare-*.json`). The captures were read only. Phases of series C
come from `heater-switches.json`:
- phase 0: off, the furnace idle;
- phase 1: Heat, the furnace running throughout;
- phase 2: off, with the fan's run-on at its start;
- phase 3: Heat, the furnace idle.

| Reading | 3.2 s arm (B2 kept, 1 sigma) | 0.4 s arm | Verdict |
| --- | --- | --- | --- |
| Failing input first: the old pairing on series C (released 1, held 2) | | | no measurable difference (lane's first round, `c8b/hold-a.txt`) |
| **Series C as the measure runs it: held 0, released 1, held 2** | **0.920 +- 0.020** | 0.899 +- 0.023 | **helps**; fast; settle offered 90 s; two errors 4 % |
| The same, held phase's first 150 s left out | 0.917 +- 0.026 | 0.897 +- 0.022 | helps; fast |
| All four phases (released 3 is Heat, furnace idle) | 0.966 +- 0.021 | 0.957 +- 0.022 | no measurable difference: the idle phase dilutes it (the honest sentence applies) |
| **The night's series: groups 0-9 held, 10-29 released** | **0.946 +- 0.009** | (one arm) | **helps**; one phase of each kind, so a drift is not in the error (stated) |
| Two heater-off phases, 0 against 2 | 1.057 +- 0.012 | 1.042 +- 0.013 | **less still with phase 2**, not "no difference" (below) |
| **Control: furnace not running in either: 2 (first 150 s left out) held, 3 released** | **1.034 +- 0.032** | 1.033 +- 0.026 | **no measurable difference**; a further loss of 10 % would have read; two errors 6 % |
| The control with a planted loss of its stated size (10.0 %) | 0.931 +- 0.029 | 0.929 +- 0.025 | **found** (helps) |
| The control with half of it (4.9 %) | 0.984 +- 0.030 | 0.982 +- 0.026 | **not claimed** (no measurable difference) |

The readings against the root's acceptance lines:
- **Series C reads "helps", near the review's figures.**
  - 0.92 here against the review's 0.89. The review judged against phase 0 alone; here the released phase is
    judged against both held neighbours, and phase 2 sits lower (below).
  - The short arm reads 0.90, against the review's 0.88.
- **The night reads "helps".** 0.946 here, against the review's 0.934 and the record's 0.925 (against all ten off
  groups).
- **"Two heater-off phases read no measurable difference" is not met as stated, and I believe the frames are
  right.**
  - At the same shutter, phase 2 holds about 5 % less detail than phase 0, at both shutters and with the run-on
    left out.
  - The review's own per-probe figures show the same: phase 2 at 0.89 to 0.96 against phase 0's last group, phase
    0 at 0.98 to 1.00.
  - Phase 2 follows five minutes of the furnace running. Phase 3 (no furnace) reads like phase 2, not like phase 0.
    So the stand had not returned to phase 0's state, or it drifted over the ten minutes.
  - With one phase of each kind, the comparison cannot tell those two apart, and says so.
  - The pair in which the furnace ran in neither (2 against 3) reads no measurable difference. That pair is used as
    the null and carries the planted-loss controls.
  - The root may prefer another null.
- **Planted loss:** found at the stated smallest size (10 %); not claimed at half (4.9 %).
- **Smallest detectable loss:** two errors.
  - About 4 % at 3.2 s for series C as the measure runs it.
  - 6 % on the weaker two-phase control. Its held phase has 3 groups after the settle.
  - About 2 % on the night's 30 groups.

### Tests and controls

- **`cargo test --locked -p strehl-cli --lib -- stillness_phases stillness_trace stillness_hold stillness::`**: 35
  passed, exit 0, "Compiling strehl-cli" seen.
  - The 7 new `stillness_phases` tests: the old pairing misses a shared loss and the phases find it, fast; a slow
    disturbance; a drift judged against both sides (failing input first: one side reads it as a loss, and the
    reading says it could be); no difference with the smallest size and the honest sentence; a planted loss found
    at its smallest size and not at half; too few groups inconclusive; the held phase's settle left out.
  - Desktop `hold_measure::tests` (5, rewritten): released, held, released; the shared loss found; the probe's
    pairing reads no difference and is the second line (the old test's pairing, now shown failing for the right
    reason); no difference says why; `ask` sends nothing to the host; failure released; stop releases only what
    it applied, and the detail files are removed.
- **`cargo test --locked -p strehl-ui`**: 1767 passed, 57 ignored, exit 0.
- **Clippy.** `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings`: exit 0. `cargo clippy
  --locked -p strehl-cli --lib --tests --no-deps`: no finding in the lane's files. Two were fixed: a negated float
  comparison, and a range loop.
- **Format.** `rustfmt --edition 2024 --check` on the CLI files and `cargo fmt -p strehl-ui -p strehl-capture --
  --check`: exit 0.
- **The real-frame readings were rerun on the final binary.** `phases.txt` is byte-identical to the run before the
  lint fixes.
- **Mutations** (`c8b/mutations.py <wt> rework`): both caught, exit 101.
  - The released phase judged against the held phase before it only.
  - The measure ending after two phases.

### The trace (the review's two items)

- **A fixture opens the Stack station's Capture tab.** `--capture-fixture plan+stack-trace` with `--route stack`
  (`app-station-stack-capture.rs` `trace_fixture`, `load_stack_trace_fixture`).
  - It draws a 60-group version-2 record: planes 26 to 37 shaken, held by "Heating" until its cap marked it from
    plane 41. It is read by the real `stillness_trace::trace` and `run_events::read`.
  - Rendered offscreen at 1440x940 and 1060x720 (my build, the GPU queue and lock, settings in scratch), exit 0
    each.
  - VERIFIED by inspection:
    - the plot, square and ruled;
    - the less-still span shaded, and the mark's tick at plane 41;
    - the hold's band beneath;
    - the "Holds:" report line above;
    - the lines under it.
  - Everything fits at both widths. At 1060 the events list scrolls.
  - The tab strip is not drawn: there is no stack, and the fixture forces the tab.
- **What the trace cannot see.** A line on the trace itself: "The trace shows how far the shots of a group moved
  between exposures, not blur within one exposure: a fast disturbance (vibration, moving air) blurs every shot
  alike and does not show here at any shutter; 'Measure this hold' measures that."
- **Which record it read.** A line: "Read from the per-group record, version N", with what that version does to
  members.
- **Why versions 1 and 2 read the product stack differently.**
  - The positions are identical in both records. Version 2 adds each member's `sigma`, and the trace leaves out a
    member whose sigma is null.
  - The gate gives a null sigma when it cannot measure the fit. On the product stack that is 5 of 156 members,
    with witness structure 0.766 to 0.799, just under the gate's 0.8.
  - Without them, group 35's score drops from 0.215 to 0.175 photosite. The window around planes 34 to 38 goes from
    +0.005 above its limit (named) to 0.010 below it (not named).
  - The call turns on fit-quality values within 0.03 of a gate, so a span named at such a margin is not a finding.
  - Version 1 cannot know those members are unmeasured and uses their positions. Version 2's reading is the one to
    trust. These figures are the review's, MEASURED.
- **The renders of the rig rows were redone with the measure's new lines.** At 1060 they wrap within the column.

### What the night's on-rig run must do for step 6

1. Furnace running, thermostat log kept: Capture, calibrate at f/8, shutter at the plan's (1 s for the acceptance),
   press **Measure** beside the heating hold and **Start** while the furnace runs. It takes about 15 minutes:
   released, held, released.
2. The log must show the furnace running in **both** released phases. If it stopped in one, the reading is diluted
   (as in "all four phases" above): repeat.
3. Expect "The hold helps", the 1 s arm within 0.02 of the night's 0.89 kept, and the short arm saying fast or slow.
4. A control the same night, with the furnace idle throughout: expect "no measurable difference", with its
   smallest size stated.
5. Before pressing Close, copy the measure's detail files (`%TEMP%\strehl-hold-measure-*`; the probes' RAWs are
   deleted after each probe), so that the reading can be recomputed with `strehl stillness compare`.

## Unsettled baseline

The root's ruling after the night session of 2026-12-10/11 (record: `rig-night.md` on `impl/rig-night`). Worked in
worktree `C:\strehl-scratch\impl\wt\c8c`, branch `impl/c8c`, from the integration head c5b715cb6.

### The defect

Tonight's furnace series ran held for 10 min (H1), released for 5 min with the furnace running (R), then held for
15 min (H2). Judged in its own order, the tool said **"slow"**.

H2 had not come back fourteen minutes after the furnace stopped, and the tool used it as a baseline. The short
exposure's loss then fell inside its error. The settle line did say "had not settled", but the unsettled phase
still set the number and the fast-or-slow word.

Control (failing first, MEASURED): this tree with the new rule switched off, run on tonight's frames, read
0.957 +- 0.018 at 1 s and 0.974 +- 0.018 at 1/8 s, and said "Only the long exposure loses ...: the disturbance is
slow". The rig lane read the same with the earlier build.

### The rule (`stillness-phases.rs`, `unsettled_baseline`)

- **When there is a held phase before the first release.** Each block of a later held phase is compared with
  the level before the release, using the blocks' own errors (group scatter). A block is used only from the
  point where it has come back within two errors and stays there. The other blocks are left out.
  - The scatter between blocks is not used here, because the unsettled blocks themselves inflate it.
- **When no held phase comes before the release.** A later held phase counts only once it has levelled: no
  earlier block may sit below its last block beyond error, because a rise through the phase means a recovery
  still under way. Otherwise all of it is left out: nothing says what level it was settling towards.
  - The check is one-sided. A two-sided version (every block agreeing within error) left out the steady held
    phase of the desktop's own measure test: ordinary block-to-block scatter exceeds the blocks' own error. The
    test then lost its fast-or-slow word (`a_measure_runs_released_held_released_and_finds_a_shared_loss`
    failed, MEASURED), and the rule was narrowed.
- **When no settled held frames remain,** the verdict is "inconclusive: no settled held phase to judge against:
  the stand had not settled after the hold", and no fast-or-slow word is given. More generally, no word is
  given when the short arm is inconclusive.
- **The result says so in one plain sentence:** "The held phase after the release had not come back to the level
  before it, so it is not a baseline: the loss is judged against the settled held frames only."
  - That sentence also warns that a slow drift of the stand would read the same way and overstate the loss
    (below).
- **The settle.**
  - When the phase ended unsettled: "The stand had not settled N min after the hold, when its held phase ended:
    its settle is at least that long. No settle time is offered." N is the lower bound, from the phase's start
    to its last group.
  - When it came back within the phase, the line says about when. The frames before that are left out.
  - The old settle offer is made only when nothing was left out.
- **New fields in `ArmReading`** (all additive, serde default): `unsettled` (groups left out),
  `unsettled_at_least_s`, `settled_after_s`.

### Readings on real frames (MEASURED)

`python -I c8b/unsettled.py <release strehl.exe> <scratch> c8b/unsettled`: exit 0, 174 commands, each exit 0.
Captures were read only. Output in [c8b/unsettled/](c8b/unsettled/).

| Series | 1 s / 3.2 s arm | Short arm | Words |
| --- | --- | --- | --- |
| **Tonight's furnace series, own order (H1, R, H2)** | **0.935 +- 0.004** | **0.953 +- 0.009** (1/8 s) | **helps, fast**; "had not settled 14 min after the hold"; H2 left out |
| **Tonight's control, same layout** | **1.032 +- 0.027, no measurable difference** | 1.018 +- 0.008 | The headline reads no difference. The short arm alone reads "worse", as the rig lane found at this band (released 1.8 % stiller): one-arm noise, not a verdict |
| **Series C (held 0, released 1, held 2)** | **0.896 +- 0.020** (was 0.920) | 0.881 +- 0.030 (was 0.899) | helps, fast, as before. Phase 2 is left out as unsettled ("had not settled 5 min after the hold"), which brings the reading to the review's 0.89/0.88 |
| **The earlier night series (groups 0-9 held, 10-29 released)** | **0.946 +- 0.009** | (one arm) | helps; unchanged (no held phase after the release) |

None of the four got worse. Tonight's furnace series now matches the reading against H1 (0.935 / 0.953) and says
"fast".

### Tests

- `cargo test --locked -p strehl-cli --lib -- stillness_phases stillness_hold stillness_trace stillness::`: 38
  passed, exit 0 (rerun after the one-sided change: 9 `stillness_phases` passed; desktop `hold` filter 44 passed).
  Before the fix the new test failed (MEASURED in the first
  run).
- New test `an_unsettled_held_phase_after_the_release_is_not_a_baseline`:
  - tonight in miniature: held 10, released 5 (0.935 / 0.953), held 15, recovering without coming back. It must
    read helps, fast, and "had not settled 14 min";
  - the control: a held phase that comes back within itself is a baseline from that point, and says when;
  - the planted series with no held phase before the release and a held phase that never recovers: it must read
    "inconclusive", with no word.
- **Changed by the rule, on purpose:**
  - `a_drift_is_judged_against_the_neighbours_on_both_sides`: a 7 % drift over the run now reads "helps" against
    the held phase before, with the drift warning. A drift within the errors still reads no difference.
  - `the_held_phases_settle_is_left_out`: without the settle, the only held phase, unlevelled and with nothing
    before it, now reads inconclusive.
  - **This is the rule's cost:** it cannot tell a stand that has not settled from one that drifts. The root's
    ruling puts the unsettled reading first.
- The real-frame control above: the rule switched off by a mutation (`unsettled_baseline` not called), the
  release build rebuilt ("Compiling strehl-cli" seen), then restored byte for byte and rebuilt.

### For the root

- **The desktop measure runs released, held, released.** It has no held phase before the first release. If the
  stand needs longer than one held phase to settle (tonight: more than 14 min), the measure will read
  "inconclusive" under this rule rather than a wrong word. To get a number on such a stand, the order would
  need to be held, released, held, with a long first held phase. That changes what the owner sees, so it is not
  made here.

## Two defects found by the acceptance lane (same branch, `impl/c8c`)

### 1. The stillness trace never found its record in the desktop

- **Cause.** The engine writes the per-group record beside its `--out`. A desktop render's out is
  `result.partial.tiff`, so the record was `result.partial.four-shot-groups.json`. The trace looks for
  `result.four-shot-groups.json`, beside the run's output. The desktop renames its outputs when a render
  completes, and the record was not one of them.
- **Fix (`jobs.rs`).** `publish_render_outputs`, the render's finishing path, now publishes the record with the
  other outputs (`publish_group_record`). It reads the record whole, requires `version` and `groups`, and gives it
  its final name without replacing anything, as the TIFFs are published.
  - A record that is not a record fails the render, as a bad confidence map does.
  - A render without one (not four-shot) has nothing to publish.
- **Failed and cancelled renders.** `discard_partial_record` removes the partial record when a render fails or is
  cancelled, so no partial record is left to be read as a finished render's.
- **No record.** The Stack station's Capture tab now says so plainly when the stack's render left no record (the
  new `CaptureEvents.trace_missing`): "No stillness trace: this render left no record of its four-shot groups.
  Only a four-shot stack rendered by this version keeps one beside its photograph." Before, it showed nothing.
- **Tests.**
  - `jobs::tests::the_group_record_is_published_with_the_render_and_the_trace_reads_it`: a partial TIFF and a
    partial record go through `publish_render_outputs`; the record then sits at `record_path(output)` and
    `stillness_trace::trace` reads it. The test also checks that a failed render's partial record is discarded
    and that an empty `{}` record is refused.
  - `app::station_stack_capture::tests::a_stack_without_a_record_says_so_and_one_with_it_is_read`.

### 2. A stale "you can put it back now"

- **Cause.** After an `ask` hold was released, the reminder stood until it was dismissed, including through the
  next capture that held the same hold again.
- **Fix.**
  - On the host (`hold.rs`, `forget_reminder`), a hold's reminder is cleared whenever that hold is applied again:
    by a capture's start (taken over or applied) or as a standing hold.
  - On the desktop (`capture-holds.rs` `View::read`), no reminder is shown for a hold that is held or being
    released, so the screen never asks for two opposite things, even against a host without this fix.
- **Tests.**
  - `hold::tests::a_reminder_to_put_a_hold_back_goes_when_it_is_applied_again`: released, reminder; applied
    again, none; released again, one; stood for a calibration, none.
  - `holds::tests::a_held_hold_shows_no_reminder_to_put_it_back`: the control shows it while the hold is
    released.

### Controls (failing first, MEASURED)

`python -I c8b/mutations.py <wt> fixes`: four mutations, each caught (exit 101, "Compiling" seen, each file
restored byte for byte):

- the record keeps its partial name;
- `trace_missing` is never set;
- `forget_reminder` does nothing;
- the desktop's reminder filter is off.
- After both fixes: `cargo test --locked -p strehl-capture` 181 passed; `cargo test --locked -p strehl-ui` 1800
  passed, 57 ignored; clippy `-D warnings` on both crates exit 0; `cargo fmt -p strehl-ui -p strehl-capture --
  --check` exit 0 ("Compiling" seen for both crates).

## The measure runs held first (root's ruling, `impl/c8c`)

- **The order.** The desktop's "Measure this hold" now runs **held, released, held**.
  - The first phase is the baseline. It is taken after the hold's settle wait: a held phase lasts the settle wait
    plus five minutes, and the comparison leaves out the frames taken during the settle wait.
  - In `capture-hold-measure.rs` the stage machine alternates from `first: Phase::Held`:
    - `start` applies the hold, or asks for it by hand for an `ask` hold;
    - each phase change applies the hold, or releases it;
    - the end releases it.
  - The words before Start say what the measure does and that it takes about fifteen minutes plus two settle
    waits.
- **A first held phase still drifting.** If its two halves differ beyond their errors, the result says: "The
  stand was not settled when the measurement began: the first held phase was still changing. Give the hold a
  longer settle wait and measure again." It invents no number. (`ArmReading.first_unsettled`, in
  `stillness-phases.rs`.)
- **Tests.**
  - `hold_measure::tests::held_first_reads_the_loss_where_released_first_has_no_baseline` uses a stand that
    settles slowly after each release.
  - In the old order (released first, kept behind the test-only `released_first`) it reads "inconclusive": the
    failing input.
  - Held first, it reads "helps" near the planted 0.93, and "fast".
  - `a_measure_runs_held_released_held_and_finds_a_shared_loss` (renamed): the hold is applied twice and
    released twice, the last action being a release.
  - The failure test now passes through the first apply.
  - `stillness_phases::tests::a_first_held_phase_still_changing_says_the_stand_was_not_settled`, with a steady
    control.
- **Control operations.** `hold_measure_open`, `_start`, `_done`, `_stop` and `_close` are not in this tree; they
  are on the integration branch. The integration branch must make these adjustments:
  - **`_start`.** It now leaves the measure in `Applying` with the hold to be applied, not in a released phase.
    The first `Do` is `Stand`, or `ByHand` for an `ask` hold. A caller that waits for "Measuring released" must
    wait for "Measuring held" first.
  - **`_done`.** It is now asked for three times for an `ask` hold:
    - before the first held phase;
    - after it ("put it back");
    - before the third phase.

    At the end there is no press: the line "You can put X back now" is shown instead. The operation itself is
    unchanged: `done_by_hand` takes the next phase from the last one.
  - **`_stop` and `_close`.** Unchanged. They release only what the measure applied, which is now the case in
    phases 1 and 3.
  - **Snapshot.** The status words still read "(phase n of 3)". A snapshot that reported the phase kind by
    index must read it from the phase instead.
- **Checks.**
  - `cargo test --locked -p strehl-ui`: 1801 passed, 57 ignored, exit 0.
  - `cargo test --locked -p strehl-cli --lib -- stillness_phases stillness_hold stillness_trace`: 30 passed, exit
    0.
  - Clippy `-D warnings` on strehl-ui: exit 0. Clippy on strehl-cli: no finding in the lane's files.
  - `cargo fmt -p strehl-ui -- --check` and `rustfmt --check` on the CLI files: exit 0.
