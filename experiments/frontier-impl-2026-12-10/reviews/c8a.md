# Review of lane c8a: C8 holds (steps 1 to 5, 9, 10)

Reviewer: independent review session, 2026-12-10. Branch `impl/c8a`. The lane's head was 35eda9e7e.
My fixes are one commit on top of it. Specification: `docs/proposals/2026-12-image-quality-frontier/capture.md`, C8.

## Verdict

**REWORK**, with three small fixes already made (see "Fixes I made"). The core is sound. Commands are
file-only, nothing runs through a shell, and with no holds the journal matches the base commit. But
four things fall short of "release always" and "shot held", and the fixes they need are bigger than a
review should make:

1. **R1. A `hold` still running when its owner dies is applied after the watchdog's release, and then
   stays held.** (MEASURED, Windows.)
2. **R2. Killing the host leaves an `on: desktop` hold applied** until the desktop's record deadline,
   which is `max_minutes` plus 4 min (94 min by default). Restarting the host does not release it.
   (MEASURED.)
3. **R3. Frames that end up in the stack are taken with the hold released, and the journal still says
   "shot held".** This covers retakes after the capture and exposure passes (`followup`). It also
   covers marks lost in the run's tail. (DERIVED from the code.)
4. **R4. A hold whose release is still failing can be applied again by the next capture.** The old
   record's retry, Retry button or watchdog deadline then releases the appliance during the new
   capture. (ARGUED from the code.)

What to do for each is under "Rework".

## Fixes I made (one commit, tests run again)

- **F1. Test then Start race** (`hold.rs` `begin`/`test`, new field `Inner::starting`). A Test runs
  `hold` and then `release` in the background. A Start during that test applied the same hold at the
  same time. The test's release then undid the capture's hold while the host still showed "Heating
  held". MEASURED before the fix with a real demo host and a slow `hold` (`review.py race`): the
  capture's `hold` ran 289 ms after the test's, the test's release followed at +4.1 s, and the
  appliance read `running` 8 s into the stack while the state said `held`. Now `begin` refuses while
  a test runs ("A hold is being tested; start again when its test is done"). A test refuses while a
  `begin` is applying or another test runs. New test
  `a_start_during_a_test_is_refused_and_tests_do_not_overlap`. Control: with the refusal disabled it
  fails at the refused assertion (exit 101). Process level after the fix: the start is refused with
  that message.
- **F2. An argument leaked through a settings parse error.** serde quotes the offending value:
  `"hold": "prog --key=SECRET"` gave `invalid type: string "prog --key=SECRET"`. That string reached
  the network state (`holds.error`), the journal (`holds_unreadable`) and `result.json`. MEASURED
  (`review.py leak`: `argument_in_network_state: true`, two journal files). The new
  `hold::parse_error` keeps the line and column. It keeps the message only for unknown or missing
  fields, which name a key and nothing else. It is used for both the host's and the desktop's file.
  New test `a_settings_parse_error_quotes_no_argument`. Control: with the old message it fails (exit
  101). Process level after the fix: no argument in the state or the journal.
- **F3. An alert raised by the start-up sweep could not be retried.** `retry` looked only at holds of
  the current run, so Retry on "X could not be released after a restart" returned an error. On Windows
  no helper ever retried that record either. Retry now sweeps the records again and clears the alert
  once the record is released. New test `a_start_up_alert_is_cleared_by_retry`.

## Answers to the root's questions

### 1. Security

- **Host web interface (`/api/command`).** Every hold command (`hold_enable`, `hold_order`,
  `hold_test`, `hold_release_now`, `hold_retry`, `hold_dismiss`, `hold_confirm`, `hold_desktop`,
  `hold_result`) carries names, booleans, an id and an outcome word. None carries a program.
  `Command` has `deny_unknown_fields`, so extra fields such as `"hold": [...]` are refused (the lane's
  test, plus its mutation control). Nothing writes `holds.json`. The network-writable
  `holds-state.json` holds only `order` and `enabled`, keyed by names that must already exist.
  Release programs are copied into the record when a hold is applied, so reordering or renaming
  cannot redirect which release runs. VERIFIED by reading the code and the lane's tests.
- **What the network can trigger.** Anyone holding the pairing key can run any configured host hold's
  `hold` and `release` at any time between captures (Test), and release one during a capture. That is
  by design (step 4). Hold commands are not bound to a revision. They are also not deduplicated by
  request id, because `dispatch_hold` runs before the `recent` check, so a replayed request repeats
  its action. Low risk.
- **Host to desktop.** The desktop runs only entries from its own `holds.json`, chosen by name. It
  appends no host-supplied argument and no host token, and it replies with an outcome word plus a
  short detail. So no: the host cannot make the desktop run a program the host names. The host can
  pick any entry in the desktop's file, including one the host's own list lacks, and choose hold or
  release. The desktop does not authenticate the host's state (plain HTTP polling of the controller
  URL). Anyone who can stand in for the host on the LAN can therefore start the desktop's own
  hold/release programs, but cannot change them. The desktop's `max_minutes` comes from the host and
  is clamped to 1 to 1440.
- **Local control interface and settings sync.** No path in this lane's diff writes either holds file
  or the records folder. Hold records are written only by `Lease::create`, from local settings.
  Journal folders are `stack-<ms>-<pid>`, so no run name can land in `holds/`. The rig-settings sync
  does not touch holds. VERIFIED by grep.
- **Shell.** None. `Command::new(argv[0])` is called with the arguments as given (the lane's test
  passes `$(exit 9)` through literally). Caveat: on Windows a `.bat` or `.cmd` program is run by
  `cmd.exe` through Rust's batch-file handling. Rust 1.77.2 and later refuse arguments it cannot
  escape safely. The token that `hold` prints becomes an argument of `release`, so such a script may
  fail to start rather than be injected. Worth a line in `docs/pi-capture.md`.
- **Leaks.** The token stays in the record file only. The watchdog's stderr shows names and outcome
  words. `public()` holds no program, argument or token. After F2, parse errors quote nothing.
  Remaining minor leak: a failure on the desktop is sent to the host as `detail` and journalled
  there. It is a description, a path or (before F2) a parse error, so it is now clean.

### 2. "Holds skip test shots, surveys and retakes after a capture"

The specification's `when` is `always` or a shutter threshold, and its intent is that every frame of
the stack is shot in the quiet state. A test shot and a survey are not part of a stack, and holds
through a calibration are step 8 (c8b's). That part is fine. For frames that do end up in a stack:

- **Error-correction and deferred retakes inside the run:** taken with the hold applied, because they
  come before `Holds::end` (`worker.rs` plane loop and tail loop). One exception: after a cap or a
  Release now, retakes of *earlier* planes are unheld, but the mark only says "from plane N". In the
  tail loop (`worker.rs` 2211-2242) `journal_marks` is never called and `end()` does not flush pending
  marks. A cap or Release now during the tail leaves no `hold_marked` event. `hold_released` still
  says `ended: cap` and `holds.held` is false. DERIVED.
- **Manual retakes after the capture and exposure passes (`followup`, `worker.rs` 3509 on):** no hold
  at all. They are written under their own plane numbers into the same run, and the stack uses a
  plane's last complete group, so they replace held frames with unheld ones. The run's `holds` event,
  written earlier, still says `held: true`. This contradicts the specification's intent and makes the
  report line wrong. DERIVED.
- **`when` with several shutters:** it is judged on the run's initial shutter only. A positions run
  with its own shutters, or a pass at a longer shutter, can fall above the threshold without the
  hold. Minor. DERIVED.

### 3. Release always: sequences that leave something held

- **Killed after `hold` starts and before its token is written:** the record exists with an empty
  token, and the watchdog runs `release` with `""` (MEASURED: `release token= -> running`). Scripts
  must handle an empty token; the documentation should say so.
- **Killed while `hold` is still running (R1):** the child program outlives its owner. The helper
  releases about 5 s later, then the orphaned `hold` finishes and applies the hold. The record is gone
  and nothing releases it. MEASURED (`review.py killduringhold`): release at +4.95 s with an empty
  token, `hold` done at +9.0 s, appliance `held` 20 s later, no record left. On the Pi, systemd
  (`KillMode` control-group) should kill the child with the service. That is ARGUED, not run. The
  desktop on Windows has the same exposure.
- **A release that hangs:** it is killed at `timeout_s` (on Windows the process only, not its
  children) and then retried. The cap clock runs releases on its own thread, so a hanging release
  (up to 600 s) delays other holds' caps and retries. Minor.
- **Two holds where the first release fails:** each is released on its own. Correct. But see R4.
- **The watchdog dying:** a helper that is killed is replaced only at the next apply. Windows and macOS
  have no periodic fallback, so the start-up sweep is the backstop.
- **Clock changes:** record deadlines are wall-clock. A forward jump (a Pi without a real-time clock
  syncing NTP, or a manual change) lets the watchdog release a live owner's hold mid-capture. The host
  learns of it only at release time (`ended: watchdog`), and no plane is marked. A backward jump only
  delays releases for owners that are alive but hung. Caps use monotonic time. ARGUED.
- **A second host instance on the same records folder:** it skips records whose owner's lock is held.
  Safe. ARGUED.
- **Two desktops answering one host** (two PCs or two instances with a holds file naming the same
  hold): both run `hold`. The second records the token "was=held" and may restore "held" at release.
  ARGUED.
- **Kill the host with an `on: desktop` hold (R2):** still held at 30, 60 and 75 s, and 10 s after
  the host restarted. Released only when the desktop agent was killed. MEASURED.
- **Windows job object and console:** the helper uses `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP`
  plus `CREATE_BREAKAWAY_FROM_JOB`, and falls back to spawning without breakaway. MEASURED with a
  kill-on-close job around the host:
  - Breakaway allowed: the helper survived and released 3.1 s after the job was closed.
  - Breakaway not allowed: the fallback put the helper inside the job, it died with the host, and the
    hold stayed held until I ran `--hold-watchdog <dir> --once`.

  So the helper is outside the job only where the job permits it. The Python launcher here was not in
  a job. Console independence is ARGUED from `DETACHED_PROCESS`, not tested.
- A running helper keeps the desktop's `Strehl.exe` open for as long as records exist (up to 48 h).
  An in-place install meets a locked file in that window. Operational note.

### 4. The Linux path

`rustup target list --installed` shows only `x86_64-pc-windows-msvc`, so **nothing was compiled for
Linux**. Reading the code:

- The `cfg(unix)` code (`OpenOptionsExt::mode`, `PermissionsExt::from_mode`,
  `CommandExt::process_group`, `File::try_lock`/`unlock`, which use flock) uses stable APIs with
  matching types. I found nothing a compiler would reject.
- Units: `strehl-hold-watchdog.service` runs as `strehl` with `ReadWritePaths=/var/lib/strehl-capture`
  and a hard-coded `/var/lib/strehl-capture/holds`. That must match `state_directory`.
- It lacks the main unit's `LD_LIBRARY_PATH`. That is harmless: the SDK is loaded by `libloading`
  and the watchdog branch exits before any SDK use.
- It has its own `PrivateTmp`. A script that keeps state in `/tmp` will not find it at the
  watchdog's release. The documentation should say to keep state in the token or under
  `/var/lib/strehl-capture`.
- The timer is `OnBootSec=20s` plus `OnUnitActiveSec=20s`, which is fine.

### 5. Leftovers

Before my runs: no process from `C:\strehl-scratch\impl\wt\c8a\target` and no `--hold-watchdog`
process (checked with `Win32_Process`). After my runs: see "Process check" at the end.

### 6. Nothing shown and nothing run with no holds

- **Host:** MEASURED (`review.py nohold`). The base commit's headless host and this branch's, both
  without a holds file, each shot a 12-plane demo stack. The journals have the same 54 events with
  the same event names and key sets, the same files with the same top-level keys, and the same final
  message. The state directory is empty on both. The branch's state has `capabilities.holds: true`
  and `holds.entries: []`.
- **Desktop:** MEASURED (`ui-nohold.py`, scratch). This branch's `strehl-ui.exe`, freshly built,
  rendered offscreen through `scripts/strehl-control.py screenshot --capture --capture-settings` with
  `LOCALAPPDATA` in scratch. It was connected to a real demo host with no holds file, before Start and
  during a 3000-plane stack. Neither render shows any hold row: no "Holds" block above "While it runs,
  and after", and no held or alert lines in flight. The rig settings were collapsed, and there an
  empty "Hold during capture" list is shown by design ("empty by default"). The desktop wrote no file
  under its `LOCALAPPDATA` and sent no `hold_desktop` (the host state shows no desktop and no
  requests).
- With no holds, the desktop's agent thread still reads the absent `holds.json` about 4 times a second
  once a holds-capable host is polled. It sends nothing. That I/O is negligible.

### The ruling: `ask` and `outlet` holds created in the UI

Nothing in the design makes this unsafe:

- The commands file is already separate from the network-writable `holds-state.json`. UI-made holds
  belong in a third file under `state_directory`, merged with the same checks: `validate`, unique
  names across both files, at most 16.
- `Overrides` has `deny_unknown_fields`, and the host discards an unreadable state file. A newer file
  read by an older host loses `order` and `enabled`. Add fields carefully.

Two cautions:

- **The reach of `outlet`.** A UI-made outlet hold turns any Shelly Plug US Gen4 on the capture LAN
  into something the pairing key can switch off for up to 24 h. Refuse the rig's own lamp and camera
  plugs, and consider confirmation on the plug and a lower cap.
- **The route word.** The UI path must refuse `route: command` entirely, including an `on: desktop`
  host entry, to keep the ruling simple.

## Rework (exactly what)

- **R1.** Make `hold`, `release` and `check` die with their owner. On Windows, put them in a
  kill-on-close job held by the owner. On Unix, use a process group the owner kills, or
  `PR_SET_PDEATHSIG`. Also, or instead, have the watchdog wait until `created + timeout_s` plus a
  margin before releasing an owner-gone record whose token is still empty. Add the process-level test
  (`review.py killduringhold` is a template).
- **R2.** The desktop agent releases its held leases when the host no longer asks for them. That
  means: the host's state shows no active hold of that name, the host's boot changed, or the host is
  unreachable for longer than a short grace period. Alternatively the host's start-up sweep asks
  connected desktops to release. Test: kill the host mid-stack with an `on: desktop` hold and expect a
  release within a minute.
- **R3.** Apply holds around `followup` (begin, settle, end, with its shutter), or at the least
  journal that the retaken planes were unheld and amend the run's `held`. Flush pending marks in the
  tail loop or in `end()` (`from_plane` = the retaken plane, or a `during: retakes` field). Decide
  `when` over every shutter the run uses.
- **R4.** `begin` should refuse (or retire) a hold whose earlier release is still `Failing`, so that
  only one record per hold name is live at a time.
- **Smaller items:**
  - The UI strings name heating and a thermostat ("a heating system, a fan, a pump" and "a
    thermostat's own timed hold" in `capture-holds.rs` `rig_rows`). The brief keeps those words to
    the documentation.
  - Document the empty token and the `.bat` caveat.
  - The "line in the stack's report" (step 5 and "What the owner will see") exists only in the
    journal. No report view reads it yet; the lane's record says so.

## What I ran

All in `C:\strehl-scratch\impl\wt\c8a`, `CARGO_BUILD_JOBS=8`, debug builds, no GPU, no rig.

- `cargo test --locked -p strehl-capture` on the lane's head ("Compiling strehl-capture" seen):
  142 passed, exit 0.
- After my fixes: `cargo test --locked -p strehl-capture --lib hold::`: 18 passed, exit 0. Full
  suite: see "Final checks" below.
- `cargo clippy --locked -p strehl-capture --all-targets --no-deps -- -D warnings` ("Checking" seen):
  exit 0.
- `cargo fmt -p strehl-capture -- --check`: exit 0, after one `cargo fmt` of my additions.
- The lane's `e2e-holds.py` with freshly built binaries: exit 0. Cancel released at 57 ms. Killing
  the host: 3.6 s. Start-up sweep: 141 ms. Timer pass: 55 ms. Killing the desktop: 3.6 s. Token
  received. No journal leak. The control held for 12 s without a watchdog. This reproduces the lane's
  lines.
- My `review.py` scenarios (scratch, deleted): `nohold`, `leak`, `race`, `killduringhold`, `job`,
  `killhost_desktop`, with the results quoted above. The base host was built from `git archive
  e7b7bd752` in scratch.
- Desktop: `cargo build --locked -p strehl-ui` exit 0 ("Compiling strehl-ui" seen).
  `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` exit 0.
  `cargo fmt -p strehl-ui -- --check` exit 0. `cargo test --locked -p strehl-ui holds` 14 passed,
  exit 0. I did not rerun the full 375-test capture filter; the lane reports two load-related
  timeouts outside its code.
- Security control: I added `"argv": self.hold` to `HoldEntry::public`, and
  `the_network_can_enable_reorder_and_test_but_never_change_what_runs` failed (exit 101). Restored.

## Final checks (after my fixes)

- `cargo test --locked -p strehl-capture` ("Compiling strehl-capture" seen): 145 passed, exit 0.
- `cargo clippy --locked -p strehl-capture --all-targets --no-deps -- -D warnings` ("Checking" seen):
  exit 0.
- `cargo fmt -p strehl-capture -- --check`: exit 0.

## Not checked

- Linux and macOS: not compiled, not run.
- On-rig behaviour; the real outlet route (only the lane's mock test).
- Clicks on the UI buttons: I rendered the desktop and did not click anything, as the lane also did.
- The lane's 18 mutations were not rerun. I read the list, which is credible, and ran three controls
  of my own (F1, F2, and the security assertion below).

## Evidence labels for the lane's headline claims

| Claim | Label |
| --- | --- |
| Cancel releases within a minute (127 ms) | VERIFIED (57 ms here) |
| Killing the host releases through the helper (3.7 s) | VERIFIED on Windows; fails when the job forbids breakaway and when `hold` is mid-run (R1) |
| Killing the desktop releases (3.7 s) | VERIFIED |
| Power cut: the start-up sweep releases | VERIFIED (simulated by kill and restart) |
| The token reaches `release`; the journal is free of tokens and arguments | VERIFIED; parse-error leak found and fixed (F2) |
| The network cannot change commands | VERIFIED by reading the code and the tests |
| No holds: nothing run or journalled | VERIFIED against the base commit's host (MEASURED) |
| Linux timer path | UNVERIFIED (not compiled) |

## Process check

After all my runs, a `Win32_Process` query for executables under this worktree's `target`, for any
`--hold-watchdog` command line, for `c8a-review`, and for `hold-fixture`, `hold-desktop-agent` or
`strehl-capture-headless` returned nothing. No process of the lane or of this review is running.
Review scratch (`C:\strehl-scratch\impl\c8a-review`) deleted.

## Second review (rework 06c731508)

Verdict: **ACCEPT WITH FIXES**. R1 to R4 are fixed: I measured R1, R2 and the job cases myself, and
R3 through the worker with a new test that checks every shot against the fixture's own clock. I made
two small fixes, listed below, and committed them on top. What stays open is listed at the end. None
of it blocks the merge.

### Fixes I made (second round)

- **S1. A `hold` that detaches its helper with an explicit request to leave the job failed** (new in
  the rework). The containing job object did not allow breakaway, so Python's `Popen` with
  `CREATE_BREAKAWAY_FROM_JOB` got "Access is denied", and the hold failed. MEASURED with
  `detach.py` run through Test. Fix in `hold-sys.rs`: the job also gets
  `JOB_OBJECT_LIMIT_BREAKAWAY_OK`. Only a process that asks to leave the job leaves; everything else
  still dies with its owner, and the watchdog's wait for a running `hold` still covers what left.
  - After the fix: the breakaway helper lived and the hold read "held".
  - A plain detached helper lived both before and after.
  - The grandchild case below still passed: the process the `hold` started was killed with the host.
- **S2. A refused start journalled a failing release twice.** `begin`'s refusal path ends the holds,
  and then the capture's own `end` reported the `Failing` hold a second time: two
  `hold_release_failed` and two `holds` events. This was already in the first round. A retained hold
  is now detached from its run once reported. New test
  `a_refused_start_journals_its_failed_release_once`. Control: with the fix undone it fails (exit
  101).
- New test `worker::hold_tests::every_shot_of_a_capture_its_retakes_and_a_pass_is_held`, for question
  3 below. Control: with the holds removed from `followup` it fails (exit 101).

### 1. Kill measurements (MEASURED; my own scripts, scratch build of the final code)

| Case | First review | Now |
| --- | --- | --- |
| Kill the host mid-capture (helper) | 3.6 s | 3.5 s (lane's script: 2.2 s) |
| R1: kill the host 0.5 s into a 9 s `hold` (timeout 20 s) | hold applied after release, left held | `hold` killed with the host (no "hold done"), released 29.4 s after the kill, final `running` |
| R1 with the write done by a grandchild of `hold` | not run | grandchild killed too, released 29.5 s, final `running` |
| R2: kill the host with an `on: desktop` hold | held after 75 s and after restart | released 32.2 s (lane's script: 30.4 s) |
| Kill-on-close job, breakaway allowed | 3.1 s | 3.4 s |
| Kill-on-close job, breakaway forbidden | never (helper died) | 4.0 s; the helper's parent is `WmiPrvSE.exe` (lane's script: 2.6 s) |
| Host ends while its `release` runs (6 s release, killed 1 s in) | not run | killed release re-run by the helper 2.3 s later; final `running` |

The lane's updated `e2e-holds.py` on the final build: all 8 scenarios pass, exit 0. It reported
19.5 s for R1, 30.4 s for R2, 2.6 s for the job case, and "two desktops: hold run once".

Are these as fast as the design allows?

- **R1: no.** The watchdog waits `timeout_s` + 10 s from the record's creation whenever the owner
  died during `hold`. That is 30 s with the default 20 s timeout, and up to about 10 min with
  `timeout_s: 600`. On Windows the wait is unnecessary when the job was assigned, because the
  program (grandchildren included) died with its owner. The record does not say whether it was
  contained, so the watchdog cannot skip the wait. Suggest writing `contained: true` once the job is
  assigned and skipping the wait then.
  - On Linux keep the wait: `PR_SET_PDEATHSIG` kills only the direct child, and the timer cannot know
    whether systemd's control group took the rest.
  - The 19.5 s in the lane's record is the fixture's 10 s timeout plus 10 s.
- **R2: by choice.** The desktop releases once it has had no contact with the host for 30 s. That is
  set above the host's own 15 s `desktop_fresh`, so the host marks the stack before the desktop lets
  go. 16 to 20 s would also keep that order. 30 s is within the minute, so this is a tuning choice,
  not a defect. The desktop polls at least once a second in every cadence, so a slow poll cannot
  trigger a false "lost".

### 2. The WMI route

- **How it is called:** not COM from Rust. `hold-sys.rs` `spawn_outside_jobs` starts
  `%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe` (or `powershell.exe` on `PATH`)
  with `-NoProfile -NonInteractive -ExecutionPolicy Bypass -EncodedCommand`, which runs
  `Invoke-CimMethod Win32_Process Create`. Its time limit is 30 s.
- **When it is used:** only when breaking away from the job is refused or the helper still lands in a
  job. It runs in `apply` before `hold`, and from the clock thread's `keep_watchdog` when no helper
  is running. A cold PowerShell start (seconds; up to the 30 s limit if it hangs) delays the
  capture's start, and while it runs it holds the clock thread, so caps and retries are taken late.
- **If PowerShell is missing, or WMI is disabled or refused** (Constrained Language mode, AppLocker,
  the WMI service stopped): it falls back to a helper inside the job, which dies with the job (the
  case measured in the first review).
  - The only notice is one `eprintln` line in the host's log. Nothing reaches the state, the UI or
    the journal.
  - `docs/pi-capture.md` says WMI starts the helper. It does not say that release after death is not
    guaranteed when it cannot.
  - **Open (low):** say it in the state (for example `holds.watchdog_warning`) and in the docs.
- **Smaller points:**
  - A process started through WMI gets the user's default environment and WMI's working directory.
    A relative `state_directory` in the host's configuration would make that helper look in the
    wrong folder. The desktop's paths are absolute. ARGUED.
  - I saw a normally started helper running with the relative path `out\probe\state\holds` from my
    own probe, which only works because it inherits the working directory.

### 3. R3 driven end to end

- **The headless host cannot do it.** `--demo` saves to the card. `queue_retakes` is refused ("Retakes
  after a capture need it to have ended cleanly, stored on the PC"), and `queue_pass` is refused for
  the same reason. MEASURED.
- **What I ran instead:** the same worker code (`capture` then `followup` twice, retake and then pass)
  on the simulated PC camera, in the new test. Results:
  - All 7 shots (3 planes, 1 retake, 3 pass groups) come after a `holds_settled` with no mark since.
  - There are three `holds` summaries, all `held: true`.
  - The fixture's own log puts every shot's time between a `hold` and the next `release`.
  - Control: with the holds removed from `followup` the test fails.
- **Remaining gap (low):** retakes or a pass after a capture whose hold was since disabled write no
  `holds` event at all. A report reading only the capture's `held: true` would then call the stack
  held. A pass whose shutter is below `when` correctly takes none, so the report needs the per-run
  `holds` events plus the absence of one. The report lane should read them that way.

### 4. "Processes die with their owner": side effects

- **A release in progress when the host exits** (on the Pi, SIGINT makes `main` return right after
  `request_stop`, without waiting for the worker's `end`): the release is killed and the record stays.
  The helper (Windows) or the timer (Pi) runs it again with the same token. MEASURED on Windows: not
  left held. A release script must be safe to run twice; the docs imply this, and could say so.
- **A hold program that deliberately detaches a helper:**
  - A plain detached child is kept: after `hold` exits, the job's kill-on-close is lifted.
  - A child that asks to break away failed; fixed (S1).
  - If the owner dies while `hold` is still running, its detached children die too, which is
    intended.
  - At a `hold` timeout, `TerminateJobObject` kills what it started, which is also intended.

### 5. New defects and what is still open

- **New and fixed:** S1. **Older and fixed:** S2.
- **New and open (low):**
  - The WMI failure is not shown to the user (above).
  - PowerShell's time blocks the clock thread (above).
  - The stdout reader's wait went from 0.5 s to 5 s. A `hold` that prints its token without a newline
    while a detached child keeps its stdout open now costs 5 s, after which the token is read as
    empty.
  - An updated desktop facing a host without the `desktop` field in `holds.active` would release its
    holds after 10 s. Today both ship together; keep them deployed together.
- **Open from the first review:**
  - Linux and macOS: not compiled. No Linux target is installed here.
  - The report line in a desktop report view: journal only.
  - The `outlet` reach caution, for the UI ruling.
- **The R1 wait** when contained (above).

### 6. Leftover processes

All of these were started by **this review**: hosts from two scenario runs whose script failed before
its cleanup, and their helpers. I tried to stop them and the permission system refused, so they are
listed for the root.

| PID | Started | Command |
| --- | --- | --- |
| 82716 | 17:58:41 | `target\debug\strehl-capture-headless.exe --config ...\c8a-review\out\kdh\headless.json --demo` |
| 82684 | 17:58:42 | `... --hold-watchdog ...\c8a-review\out\kdh\state\holds` (child of 82716) |
| 76932 | 17:59:11 | `target\debug\strehl-capture-headless.exe --config ...\c8a-review\out\kdh-grand\headless.json --demo` |
| 69404 | 17:59:12 | `... --hold-watchdog ...\c8a-review\out\kdh-grand\state\holds` (child of 76932) |
| 31332 | 18:00:07 | `... --hold-watchdog out\probe\state\holds` (its record can never be released, so it retries every 5 s for up to 48 h) |

They hold `target\debug\strehl-capture-headless.exe` open, so my final build went to a scratch
target. See "Process check (second round)" for what is left when this is committed.

### Desktop instances (the root's new rule)

In this round I started no desktop. In the first round I started two offscreen `strehl-ui.exe`
renders at about 16:53 and 16:54. Both had `--capture-settings` pointing into the review scratch and
`LOCALAPPDATA` set to scratch. The lens memory file is written beside the capture settings
(`capture-workspace.rs` 686), so nothing went under the owner's `%LOCALAPPDATA%\Strehl`. The
owner's `capture-lens-memory.json` was last written at 18:04, after both renders.

### Checks after my second-round fixes

- `cargo test --locked -p strehl-capture` ("Compiling strehl-capture" seen): 159 passed, exit 0.
- `cargo clippy --locked -p strehl-capture --all-targets --no-deps -- -D warnings` ("Checking" seen):
  exit 0.
- `cargo fmt -p strehl-capture -- --check`: exit 0.
- strehl-ui is untouched in this round; the rework changed two strings and no logic there.

### On-rig acceptance still owed

- A real `command` hold on the Pi: the thermostat script, `holds.json` in `/etc/strehl-capture`, and
  the `strehl-hold-watchdog` units installed and enabled.
- Kill the service mid-stack: released within about 20 s by the timer.
- Kill it mid-`hold`: no late apply (systemd's control group).
- A reboot (the start-up sweep).
- "Measure this hold" and the stillness trace (c8b).
- A desktop hold with the real desktop.
- The Linux build has never been compiled. It needs a Linux target or a build on the Pi before any
  of this. In particular `hold-sys.rs` (`prctl` through `pre_exec`, `/proc/uptime`) and the
  `cfg(unix)` code paths.

### Process check (second round)

At commit time the same five processes listed above are running (PIDs 82716, 82684, 76932, 69404
and 31332, all started by this review). No other process runs from this worktree's `target` or
from the review's scratch build. Review scratch is deleted except `C:\strehl-scratch\impl\c8a-review\out`,
which those processes still use. It can go once they are stopped.
