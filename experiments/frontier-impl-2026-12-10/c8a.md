# Lane c8a: C8 holds, the core (2026-12-10)

Item: `docs/proposals/2026-12-image-quality-frontier/capture.md`, C8, steps 1 to 5, 9 and 10.
Steps 6 to 8 belong to `c8b`; the hooks for them are listed at the end.

## What was built

A hold is something the user names, put into a quiet state before a capture and put back after it,
by a route the user supplies. No product string, setting name or code path names heating; the
heating appears only as an example in `docs/pi-capture.md`.

| File | What |
| --- | --- |
| `crates/strehl-capture/src/hold.rs` | Settings (`HoldFile`, `HoldEntry`), the program runner, outlet switch, hold records, sweep, watchdog, and the host's `Holds` (sequence steps, caps, retries, alerts, desktop link, public state, planner). |
| `crates/strehl-capture/src/hold-desktop.rs` | The desktop's agent: runs `on: desktop` commands from the desktop's own file when the host asks. |
| `crates/strehl-capture/src/hold-tests.rs` | 15 tests on a no-hardware hold. |
| `crates/strehl-capture/examples/hold-fixture.rs` | The no-hardware hold: `hold`/`release` write a state file, `check` reads it; fault files make it fail. |
| `crates/strehl-capture/examples/hold-desktop-agent.rs` | The desktop's agent without its window, for the kill-the-desktop test. |
| `crates/strehl-capture/src/worker.rs` | `Snapshot.holds`, `Worker::attach_holds`/`holds`; in `capture_program`: hold after the warm-ups, settle (starting stage `hold`), marks per plane, release right after the run's closure; settle in `RunTiming`. Scheduled stacks pass `scheduled`. |
| `crates/strehl-capture/src/session.rs` | Commands `hold_enable`, `hold_order`, `hold_test`, `hold_release_now`, `hold_retry`, `hold_dismiss`, `hold_confirm`, `hold_desktop`, `hold_result` (none bound to a revision, none names a program); state `holds`, `capabilities.holds`; settle in `initial_seconds`. |
| `crates/strehl-capture/src/bin/headless.rs` | `--hold-watchdog <dir> [--once]`; config field `holds` (path; default `holds.json` beside the config); attaches `Holds`. |
| `crates/strehl-capture/web/{index.html,app.js}` | "Hold during capture" on the phone page: tick, order, test, ask ticks, caps, held until, Release now, alerts with Retry, reminders; schedule hint lists the warnings. |
| `crates/strehl-ui/src/capture-holds.rs` (+ tests) | Desktop: rig-settings list, ticks and caps before Start, in-flight lines, schedule warnings. |
| `crates/strehl-ui/src/{capture-plan,capture-flight,capture-station,capture-schedule,capture-workspace,capture-client,main}.rs` | Wiring: `PlanIntent::Hold`, `FlightIntent::Hold`, starting stage `hold`, the agent in the client thread, `Strehl --hold-watchdog`. |
| `tools/sony-control/provision-pi.py` | `strehl-hold-watchdog.service` + `.timer` (every 20 s, `--once`). |
| `docs/pi-capture.md` | The holds file, for users. |
| `experiments/frontier-impl-2026-12-10/c8a/{e2e-holds.py,mutations.py}` | Process-level acceptance; the controls. |

### Switches and defaults

There is no new switch: a hold exists only when a settings file defines it. With no file (the
default everywhere) nothing runs, nothing is shown outside the rig settings' empty list, and the
journal gains no event (step 10; test `with_no_holds_nothing_runs_and_nothing_is_journalled`).
The engine is not touched, so off-is-identical by SHA-256 does not apply: no renderer path reads
anything this lane wrote. The host's state gains `holds` and `capabilities.holds` (additive).

### Files and fields (for the next lanes)

- Host commands file: `holds.json` beside `headless.json` (on the Pi `/etc/strehl-capture/`, which
  the service cannot write). `{"watchdog": "helper"|"timer" (optional), "holds": [HoldEntry]}`.
  `HoldEntry`: `name`, `route` (`command`|`outlet`|`ask`), `on` (`host`|`desktop`), `hold`,
  `release`, `check` (argv arrays, host commands only), `timeout_s` (20), `outlet` (`{id, ip}`),
  `line` (ask), `settle_s` (0), `max_minutes` (90), `when` (`"always"` or
  `{"shutter_at_least_s": s}`), `on_fail` (`stop`|`continue`), `enabled` (true). Unknown fields
  are refused.
- Network-changeable state: `<state_directory>/holds-state.json` (`order`, `enabled`), kept apart
  from the commands file.
- Records: `<state_directory>/holds/<id>.json` + `<id>.lock` (0600/0700 on Unix). The owner holds
  an OS file lock on `.lock` while it lives; a free lock means the owner is gone.
- Desktop: `%LOCALAPPDATA%\Strehl\holds.json` (`{"holds": [{name, hold, release, check?,
  timeout_s?}]}`) and `%LOCALAPPDATA%\Strehl\holds\` records.
- Journal events (step 9): `hold_applied` {name, route, on?, held_at_unix_ms, outcome
  `held|unknown|failed|reminder`, on_fail, failure?}; `holds_settled` {settled_at_unix_ms, holds};
  `hold_marked` {name, from_plane, reason `failed|cap|by_hand`}; `hold_released` /
  `hold_release_failed` {name, route, held_at, settled_at, released_at, ended
  `capture_end|cap|watchdog|by_hand`, outcome, failure?, release_failure?, retrying?};
  `holds` {held: bool, holds: [...]} (the report line "shot held"); `holds_unreadable` {error}.
- State `holds`: `entries` (public fields only), `error`, `settings_file`, `watchdog`, `active`
  (state `held|releasing|released|failing`, `until_unix_ms`, ...), `alerts`, `reminders`,
  `confirmed`, `test`, `desktop_requests`, `startup_sweep`, `plan` {names, settle_s, caps
  [{name, after_plane, planned, message}], ask, desktop}, `schedule_warnings`.
- Public functions: `Holds::{start, begin, settled, journal_marks, take_marks, end, release_now,
  retry, test, set_enabled, set_order, set_next, plan, settle_for, schedule_warnings, public,
  desktop_seen, desktop_reply, desktop_connected}`; `hold::{run_program, sweep, undo, Lease,
  spawn_watchdog, watchdog_main}`; `hold::desktop::{Agent, AgentConfig, DesktopFile, http_poster}`.

### Design choices made inside the item

- Holds go on after the warm-ups and before the approach, so they last no longer than needed; the
  settle is waited as starting stage `hold` (pausable, stoppable).
- Holds apply to stacks (plan and positions runs), not to test shots or calibration surveys
  (step 8 is c8b's). Retakes after a capture (`followup`) take no holds.
- A stack is marked from the plane before which a cap or "Release now" release *began*.
- The `ask` ticks travel as a separate `hold_confirm` command (forgotten after ten minutes and used
  up by the next start), because adding a field to `start` broke every existing constructor.
- An unknown shutter takes the hold (`when`); an unreadable holds file refuses the start.
- A failed `hold` is still released (it may have half-applied).
- On Linux the default watchdog is the systemd timer (a detached helper would die with the
  service's cgroup); elsewhere a detached helper (Windows: DETACHED_PROCESS, new group, breakaway
  where allowed). `"watchdog"` in the file overrides.
- Late outcomes of background retries are not appended to the run's journal (that could interleave
  with a follow-up's writer); the journal holds `hold_release_failed` with `retrying`, the state the
  alert.
- The desktop reads `holds` leniently from the raw state (display and named commands only), not
  through `HostState`, so `KNOWN_KEYS` and its test are untouched.

## Commands and results

Machine: Windows 11, this worktree, `CARGO_BUILD_JOBS=8`, debug builds. No GPU, no rig, no timings.

- `cargo test --locked -p strehl-capture --lib hold::` (after the cap-mark fix, five runs): `test
  result: ok. 15 passed` each, exit 0. MEASURED.
- `cargo test --locked -p strehl-capture` (final code, "Compiling strehl-capture" seen): 142
  passed, exit 0. `cargo clippy ... -p strehl-capture --all-targets --no-deps -- -D warnings`
  ("Checking" seen): exit 0. `cargo fmt -p strehl-capture -p strehl-ui -- --check`: exit 0.
- Desktop (NASM on `PATH` from `%LOCALAPPDATA%\bin\NASM`): `cargo test --locked -p strehl-ui
  capture` 373 passed, 2 failed: `a_failed_engine_reports_its_last_error_line` (10 s deadline)
  and `process_capture_inspection_can_promote_between_equal_sized_texture_tiers` (30 s deadline),
  both outside this lane's code; rerun alone, both passed (exit 0). They timed out under the
  shared machine's load. `cargo test -p strehl-ui holds::` 3 passed; clippy ("Checking
  strehl-ui" seen) exit 0.
- `python experiments/frontier-impl-2026-12-10/c8a/e2e-holds.py --bin target/debug --out <scratch>`
  (real `strehl-capture-headless --demo`, processes killed with TerminateProcess): exit 0.
  - cancel half-way: released 127 ms after Stop; `release` got the token as last argument and in
    `STREHL_HOLD_TOKEN`; no journal file holds an argument or the token. MEASURED.
  - kill the host: the detached watchdog released 3.7 s after the kill. MEASURED.
  - control: host killed with no watchdog running: still held after 12 s. Then the restart's
    start-up sweep released it (42 ms after the process was started); the timer's command
    (`--hold-watchdog <dir> --once`) released a second dead host's hold, exit 0. MEASURED.
  - kill the desktop (`on: desktop`, the agent process): released 3.7 s after the kill by the
    desktop's own helper; token received; `schedule_warnings` names the hold. MEASURED.
  - No watchdog, agent or fixture process left afterwards (`tasklist`). VERIFIED.
- Controls, `python experiments/frontier-impl-2026-12-10/c8a/mutations.py`: 18 mutations, each
  breaking one acceptance property; every one made its test fail (exit 101, rebuilt, no compile
  error after fixing the cap mutation), and the restored suite passes. MEASURED. This run also
  found a real race (below).

### Desktop, exercised in the real UI

My own `strehl-ui.exe` build, offscreen through `scripts/strehl-control.py screenshot`, with
`LOCALAPPDATA` pointed at scratch (never the owner's instance or settings). VERIFIED by
inspection of the renders:

- Fixtures added for it: `--capture-fixture plan+holds` (rig settings open; render at
  `--size 1440x3400` to reach the list and the Start step), `plan+holds-schedule`,
  `flight+holds`. Seen: "Hold during capture" with square toggles, Earlier, Test, route words, the
  last test and where holds are defined with the advice; before Start the ask tick "Fridge off?
  tick before Start", the settle and "Heating will be released after plane 212 of 300"; the
  Schedule dialog's two hold warnings; in flight "Heating held until 16:59" with Release now, the
  alert with Retry and "Fridge: you can put it back now". (Renders are not committed: PNGs under
  `experiments/` are ignored by the repository; the commands reproduce them.)
- Live: a demo host with three holds (fixture command on the host, a command on "the desktop" run
  by the agent example, an ask hold ticked through `hold_confirm`); a 600-plane stack started;
  the render shows "Heating held until 16:24 / Release now" and "Fan held until 17:49 / Release
  now" from the host's real state; Stop released both (state files `released`).
- Not exercised by a click: the buttons (Release now, Retry, Test, the ticks). The helper renders
  without input; their commands are covered by `capture_workspace::holds::tests` and by the
  host-side tests of the same commands.
- Smoothness was not measured (contract rule 6: no timings outside `accept`). The rows are drawn
  only when the host reports holds; with none, `View::read` returns early.
- One layout fix after the first render: the alert's text ran under its Retry button; Retry now
  sits on its own line.

### Found and fixed

The cap test failed once under parallel load: the mark was pushed only after `release` and
`check` had run, and the stack ended first. The mark is now pushed when the release begins. Five
reruns of the suite passed.

## Acceptance (first list, no-hardware hold)

| Line | Windows | Linux (Pi) | macOS |
| --- | --- | --- | --- |
| Cancelled half-way releases within a minute | pass (127 ms; unit + e2e) | not run | not run |
| Killing the host releases within a minute (watchdog) | pass (3.7 s, helper) | not run (timer unit written, `--once` path run on Windows) | not run |
| Killing the desktop releases within a minute (`on = desktop`) | pass (3.7 s) | not run | not run |
| Cutting the host's power and starting it again | pass (start-up sweep; simulated by kill + restart) | not run | not run |
| `max_minutes` releases mid-capture and marks from that plane | pass (unit; cap forced by a test hook, the real minimum cap is 1 min) | not run | not run |
| `hold` non-zero: `stop` stops before the first exposure, `continue` marks | pass | not run | not run |
| `check` reads released after `hold`: same | pass | not run | not run |
| `release` failing five times raises the alert; Retry clears it | pass (control: four failures raise none) | not run | not run |
| `release` receives the line `hold` printed; journal holds neither arguments nor token | pass (unit + e2e) | not run | not run |
| Scheduled stack with an `on = desktop` hold flagged in the Schedule dialog | pass in state and phone page; desktop dialog: see UI below | n/a | n/a |
| Security (step 4): no command creates or changes what a hold runs | pass (serde refusals, file never written, state shows no program) | not run | not run |

Linux: WSL would not start here (`HCS_E_CONNECTION_TIMEOUT`) and installing a Linux target is
outside the contract, so the Linux path was neither compiled nor run. Its platform code is small
(`#[cfg(unix)]` file modes and `process_group(0)`); the systemd units are written but unexercised.
macOS: not run.

## Not done, and why

- Steps 6, 7, 8 (c8b). Hooks: `Holds::begin`/`settled` return the names and settle times;
  `holds_settled` and `hold_marked` events give the spans a hold covered (for the stillness trace);
  `HoldEntry.settle_s` is what "Measure this hold" would offer; a calibration's probe can call
  `Holds::begin`/`end` around itself (step 8) — `begin` refuses while another hold is applied.
- The stack report line on the desktop: the journal's `holds` event carries `held`; no report
  view reads it yet.
- Adding holds from the UI: the conservative reading of step 4 is that holds are created only by
  editing the settings file. See the question below.

## How the rig lane configures a real hold

1. On the Pi, a script (say `/usr/local/bin/heating-hold`) taking `hold` (prints the thermostat's
   mode and set point on one line, sets a timed hold that ends by itself), `release` (puts back
   what its last argument / `STREHL_HOLD_TOKEN` says) and `check` (exit 0 held, 1 released).
   It runs as user `strehl` under the service's sandbox (`ProtectSystem=strict`,
   `ProtectHome=yes`): keep it under `/usr/local/bin` and any key it needs readable by `strehl`.
2. `/etc/strehl-capture/holds.json` with one `command` entry on `host` (example in
   `docs/pi-capture.md`), `settle_s` from the night's settle, `max_minutes` above the stack.
3. Deploy `strehl-capture-headless`, install the two `strehl-hold-watchdog` units (the
   provisioning script writes them for new images) and `systemctl enable --now
   strehl-hold-watchdog.timer`. Check the records folder matches `state_directory` + `/holds`.
4. In the desktop, Rig settings: "Hold during capture" lists it; Test; then a stack.

## Risks

- A hold left applied when no machine restarts: guarded by the cap, the watchdog, the start-up
  sweep and the alert; the advice is a hold that ends by itself.
- `on: desktop` with the desktop gone at the end: the desktop's own helper releases it, but the
  host cannot see that and raises an alert ("no desktop ... connected").
- The token is on disk in the record (owner-only on Unix; the user's profile on Windows).
- A program that ignores its kill (Windows kills only the process, not its children).

## Rework after review (2026-12-10)

The review (`reviews/c8a.md`) returned REWORK with R1 to R4 and further findings; the root added
a ruling on R3. This section records what changed. The sections above are left as they were.

### What changed

| Finding | Fix | Where |
| --- | --- | --- |
| R1: a `hold` still running when its owner died applied the hold after the watchdog's release | `hold`, `release` and `check` are contained: on Windows each runs in its own job object that kills its processes when the owner's handle closes (started suspended, put in the job, then resumed, so nothing escapes; at its timeout the whole job is killed; after a normal exit what it left running is let go, as on Unix). On Linux `PR_SET_PDEATHSIG` (and the service's control group). Second layer everywhere: the record carries `applying_until_boot_ms` while `hold` runs; a watchdog that finds the owner gone waits until `hold` would have timed out (its `timeout_s` + 10 s) before it releases. | `hold-sys.rs` (`spawn_contained`), `hold.rs` (`run_program`, `Lease::create_applying`, `sweep`) |
| R2: killing the host left an `on: desktop` hold applied (75 s, and after a restart) | The desktop agent releases a hold its host no longer asks for: the host's `holds.boot` changed (restarted: at once), its state has not shown the hold as held by this desktop for 10 s, or the host has not been reached (no state read, no call answered) for 30 s. The host marks the stack (`hold_marked`, reason `desktop_lost`) when that desktop has not called for 15 s, before the desktop gives up. | `hold-desktop.rs` (`release_unwanted`, `note_wanted`), `hold.rs` (`desktops_lost`, `boot`) |
| R3 (root's ruling): retakes and passes after a capture took no holds; tail marks lost; `when` on the first shutter only | `followup` applies the holds as a capture does: hold (`Holds::begin_followup`), settle (starting stage `hold`), frames, release at its end, the cap, release-always; `on_fail: stop` refuses the retakes ("Retakes not started · ..."). A mark is journalled in `take_group` after each group's exposure and before its record, so every kind of group (plane, error-correction and manual retakes, highlight, reaction, pass, sentinel) is covered and a release that began during an exposure marks that group. Marks no shot followed are flushed at the end (`from_plane: null`, `after_last_shot: true`). `when` is judged over every shutter the run uses (its own, a positions run's, its highlight groups'; for a pass, the pass's). Test shots and surveys take none, as before. | `worker.rs` (`followup`, `take_group`, `capture_program`), `hold.rs` (`journal_marks`, `end`, `longest_shutter`), `session.rs` (planner's shutter) |
| R4: a hold whose release was still failing could be applied again | One record per hold: a hold with a failing release (retrying, an alert, or a record the start-up sweep could not release) is not applied; it fails by its `on_fail` ("its earlier release has not succeeded yet; Retry it ..."). Test refuses it too. The desktop agent refuses a `hold` for a name it still holds. A start-up alert whose record a watchdog released meanwhile is cleared by Retry. | `hold.rs` (`Inner::release_pending`, `apply_all`, `test`, `sweep_again`), `hold-desktop.rs` (`handle`) |
| Wall-clock deadlines | Record deadlines are kept on a clock from boot that the wall clock does not move: `GetTickCount64` (Windows), `/proc/uptime` = `CLOCK_BOOTTIME` (Linux); elsewhere (macOS) the wall clock. A deadline is consulted only while the owner lives, which means the same boot, so readings compare. Across a restart every owner is gone and its records are released for that alone; an applying window is ignored once the clock reads below the record's start. `deadline_unix_ms` stays in the record for people, unused. | `hold-sys.rs` (`boot_ms`), `hold.rs` (`Record`, `sweep`) |
| The helper died with a host in a kill-on-close job that forbids breakaway | `spawn_watchdog` starts the helper with breakaway; if that is refused, or the helper still lands in a job, Windows' own process service starts it (WMI `Win32_Process.Create`, asked through PowerShell with an encoded command), outside every job of the starter; only if that fails too is it started in the job. A second helper started while one sweeps now stands by (instead of leaving) and takes over when the first dies; the host's clock and the desktop's agent check every 5 s that a helper runs while they hold records (one that was killed is replaced). | `hold-sys.rs` (`spawn_outside_jobs`, `in_job`), `hold.rs` (`spawn_watchdog`, `ensure_watchdog`, `watchdog_running`, `watchdog_main`, `keep_watchdog`) |
| Two desktops connected at once both ran the hold | Each desktop agent has an id (random at its start). `hold_desktop` and `hold_result` carry it; the host keeps each desktop apart, asks one (of those connected that define the hold, the one connected longest) and sends the release to the same one; only the desktop asked may answer. | `session.rs` (`desktop` fields), `hold.rs` (`DesktopLink`, `desktop_for`, `desktop_call`), `hold-desktop.rs` |
| Hold commands were not de-duplicated by request id | A hold command is refused when its request id was seen recently, as every other command is. | `session.rs` (`is_hold`, `fresh_request`) |
| A hanging release delayed other holds' caps and retries | Caps and retries run on threads of their own; a capture's end waits for its own releases in flight, so its summary has their outcome; a run's summary reports only its own holds (not an earlier run's still retrying). | `hold.rs` (`tick`, `take_release`/`finish_release`, `take_retries`/`run_retries`, `Active::run`, `end`) |
| UI strings named heating and a thermostat | Removed from the rig rows ("something that shakes the stand"; "a timed hold the appliance keeps itself"). | `crates/strehl-ui/src/capture-holds.rs` |
| Empty token, `.bat`, `PrivateTmp`, helper keeps `Strehl.exe` open | Documented. | `docs/pi-capture.md` |

Not fixed: the "line in every stack's report" still exists only in the journal (`holds` event);
no report view reads it (see the question at the end). The Linux code was not compiled (no Linux
target here; WSL does not start).

### Interfaces (additive unless said)

- Commands: `hold_desktop.desktop`, `hold_result.desktop` (optional string, the agent's id).
- State `holds`: `boot` (per host start), `active[].desktop`, `desktop_requests[].desktop`.
- Journal: `hold_marked.reason` may be `desktop_lost`; `hold_marked` with `from_plane: null,
  after_last_shot: true` at the end; a run's retakes and passes after it have their own
  `hold_applied`, `holds_settled`, `hold_released`/`hold_release_failed` and `holds` events, the
  last with `followup: true`. Meaning of `holds.held` (changed): true when every hold was applied
  and held and no shot's record came after a mark of it (a cap or "Release now" after the last
  shot no longer makes it false; a watchdog's release does).
- Hold records: `created_boot_ms`, `deadline_boot_ms`, `applying_until_boot_ms` (defaulted when
  absent).
- Functions: `hold::sys::{boot_ms, spawn_contained, Contained, in_job, spawn_outside_jobs,
  quote_windows}`, `hold::{longest_shutter, watchdog_running, ensure_watchdog}`,
  `Lease::create_applying`, `Holds::begin_followup`, `Ended::word`, `Agent::id`. Changed
  signatures (this lane's own, not merged): `Holds::desktop_seen(desktop, names)`,
  `Holds::desktop_reply(desktop, id, outcome, detail)`. `Mark.reason` replaces `Mark.ended`.
  `AgentConfig` gains `unwanted_after` (10 s), `lost_after` (30 s), `retry_every` (24 s).

### Design choices made in the rework

- The group during whose exposure a release began counts as not held (marked before its record).
- On Windows a program's background descendants survive its normal exit (as on Unix); only an
  owner's death or the timeout kills them.
- The desktop gives up a hold after 30 s without contact; the host marks the stack after 15 s
  without the desktop's call. A network break longer than 15 s therefore marks the stack even if
  the desktop kept the hold.
- `release_pending` makes a hold with an unreleased predecessor fail by its `on_fail` rather than
  refusing every capture.
- `run_program` now waits up to 5 s (was 500 ms) after a program's exit for its first line.
  Under the full suite's load `release` once received an empty token (MEASURED once, in
  `a_desktop_hold_is_run_by_the_desktop_and_fails_without_one`; the cause, the output reader
  lagging the exit, is ARGUED). Three full runs passed after it.

### Commands and results

Windows 11, this worktree, `CARGO_BUILD_JOBS=8`, debug builds, no GPU, no rig, no timings beyond
the release delays the acceptance asks for.

Controls first (each new test or scenario failed against the lane's head 92e39e79a):

- Process level, `python experiments/frontier-impl-2026-12-10/c8a/e2e-holds.py --bin target/debug
  --out <scratch> --only <name>` on the head's host and fixtures (only the fixture's new
  `slow-hold` fault added), each exit 1. MEASURED:
  - R1 (`during_hold`, `hold` takes 6 s, host killed while it runs): the watchdog released at
    4.45 s, then the orphaned `hold` finished and the state ended `held`, no record left.
  - R2 (`host_desktop`): not released within 75 s of killing the host.
  - Job without breakaway (`breakaway`, host started suspended in a kill-on-close job without
    BREAKAWAY_OK, then the job closed): not released within 75 s; the record stayed.
  - Two desktops (`two_desktops`): both ran `hold` ([1, 1]).
- Unit level, `cargo test --locked -p strehl-capture --lib -- <names>` with the new tests and the
  head's code: exit 101, 6 failed for the stated reason: a wall-clock jump released a live
  owner's hold; `when` took no hold for a 0.6 s position (0 applied); R4 applied the hold again;
  the tail release left no `hold_marked`; two desktops [1, 1]; and (rerun on `git archive
  92e39e79a` in scratch, after the test was corrected to ask a retake of a plane that failed its
  check) retakes after the capture ran `hold` once, not twice. `a_replayed_hold_command_is_refused`
  on the same export: exit 101 (the replay was accepted).
- Tests that need the new interfaces (`a_watchdog_waits_for_a_hold_that_may_still_be_running`,
  `a_second_watchdog_stands_by_and_takes_over`,
  `the_desktop_releases_a_hold_its_host_no_longer_asks_for`) cannot compile on the head; their
  controls are the process scenarios above and the mutations below.

After the rework:

- `cargo test --locked -p strehl-capture` ("Compiling strehl-capture" seen): 157 passed, exit 0,
  three runs in a row (first try of the series failed twice on test timing under load; the R2
  test's limits were widened, and the token wait above was found and fixed).
- `cargo clippy --locked -p strehl-capture --all-targets --no-deps -- -D warnings` ("Checking
  strehl-capture" seen): exit 0. `cargo fmt -p strehl-capture -p strehl-ui -- --check`: exit 0.
- Desktop (NASM on `PATH`): `cargo test --locked -p strehl-ui holds` 14 passed, exit 0; `cargo
  clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` ("Checking strehl-ui"
  seen) exit 0; `cargo build --locked -p strehl-ui` exit 0. Offscreen render of my own build
  with `LOCALAPPDATA` in scratch (`scripts/strehl-control.py --exe target/debug/strehl-ui.exe
  screenshot --route capture --capture-fixture plan+holds --size 1440x3400`): exit 0; the rig
  rows read "... (a timed hold the appliance keeps itself) ...". VERIFIED by inspection (the PNG
  is not committed).
- `e2e-holds.py`, all eight scenarios on the final build, exit 0. MEASURED:

  | Scenario | Result |
  | --- | --- |
  | Cancel half-way | released 238 ms after Stop; token received; no journal leak |
  | Kill the host (helper) | released 3.7 s after the kill |
  | Power cut (start-up sweep), timer pass | control held 12 s; start-up 77 ms; `--once` exit 0 |
  | Kill the desktop | released 3.8 s after the kill; token received |
  | R1: kill the host while `hold` runs | `hold` killed with the host (no `hold was=` after the kill); released 19.5 s after the kill (its 10 s timeout + 10 s margin from its start); state `released` |
  | R2: kill the host with a desktop hold | released 30.1 s after the kill (the desktop's 30 s) |
  | Host in a kill-on-close job without breakaway | released 3.9 s after the job closed; the helper's parent `WmiPrvSE.exe` (an earlier run: 2.9 s and two helpers, both from WMI: the 5 s check started a second before the first held its lock; the second stands by and leaves) |
  | Two desktops | one ran `hold` ([1, 0]) and released it |

- Control for containment (R1, Windows): with the job removed from `spawn_contained`, the R1
  scenario fails (exit 1): the orphaned `hold` ran to its end after the kill; the watchdog's
  wait still released at 19.6 s, so the appliance ended released. MEASURED. Restored (byte
  compare) and rebuilt.
- `python experiments/frontier-impl-2026-12-10/c8a/mutations.py` (extended: the lane's 18, three
  patterns renewed after the rework, 14 new): every mutation made its test fail (exit 101,
  rebuilt, no compile error); the restored suite passes. One pattern ("the capture end does not
  release") matched twice after the retakes got their own end, so it was split in two and those
  rerun with `C8A_ONLY=release`: both caught. MEASURED.
- No process left: a `Win32_Process` query for `--hold-watchdog`, `strehl-capture-headless`,
  `hold-fixture` and `hold-desktop-agent` after the runs returned nothing. VERIFIED.

### Acceptance lines again

| Line | Windows | Linux (Pi) | macOS |
| --- | --- | --- | --- |
| Cancelled half-way releases within a minute | pass (238 ms) | not run | not run |
| Killing the host releases within a minute (watchdog) | pass (3.7 s; in a no-breakaway job 3.9 s) | not run | not run |
| Killing the host while `hold` runs leaves nothing held (R1) | pass (19.5 s; `hold` killed) | not run (not compiled) | not run |
| Killing the desktop releases within a minute | pass (3.8 s) | not run | not run |
| Killing the host releases a desktop's hold within a minute (R2) | pass (30.1 s; restart: immediate in the unit test) | not run | not run |
| Cutting the host's power and starting it again | pass (start-up sweep 77 ms) | not run | not run |
| `max_minutes` releases mid-capture and marks from that shot | pass (unit) | not run | not run |
| Retakes and passes after a capture are held, settled, released (R3) | pass (unit) | not run | not run |
| Every shot's record says truthfully whether it was held; tail marks kept (R3) | pass (unit) | not run | not run |
| A hold with a failing release is not applied again (R4) | pass (unit) | not run | not run |
| A wall-clock jump does not release a live owner's hold | pass (unit) | not run | not run |
| Two desktops: one runs the hold | pass (unit and process) | not run | not run |
| `hold` non-zero / `check` released: `stop` stops, `continue` marks | pass | not run | not run |
| `release` failing five times raises the alert; Retry clears it | pass | not run | not run |
| `release` receives the token; journal holds neither arguments nor token | pass | not run | not run |
| Scheduled stack with an `on = desktop` hold flagged when scheduled | pass (state, phone page, desktop) | n/a | n/a |
| Security (step 4): no command creates or changes what a hold runs; replays refused | pass | not run | not run |
| A line in every stack's report | not built (journal only) | | |

### Not done, risks, questions

- Linux and macOS: not compiled. The new Linux code is small (`prctl(PR_SET_PDEATHSIG)` in
  `pre_exec`, `/proc/uptime`); UNVERIFIED. On the Pi the service's control group should kill a
  running `hold` with the service (ARGUED).
- The stack report line: the journal's `holds` event carries it; no desktop view shows a stack's
  report yet. Step 7's stack report (c8b) is the natural home; needs the root's decision.
- On Windows the WMI route starts PowerShell (about 0.4 s) only when breaking away is refused.
- Steps 6 to 8 and holds made in the UI remain for later lanes, as the brief says.
