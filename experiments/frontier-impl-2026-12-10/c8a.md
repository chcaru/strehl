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
