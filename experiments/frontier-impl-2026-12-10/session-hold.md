# Lane session-hold: the hold stays on between the stacks of a session (2026-12-15)

Brief: [briefs/session-hold.md](briefs/session-hold.md). Ledger row `frontier-impl-session-hold-2026-12-15`.
Worktree `C:\strehl-scratch\impl\wt\session-hold`, branch `impl/session-hold`, from f80dbdd37. The owner's
word: "yes" to "Build the heating hold stays on between the stacks of one session, so only the first stack
waits the 15 minutes?". No rig, no install, no deploy, no push.

Nothing in the product names a furnace, a thermostat or this house. "Heating" appears here only as the
owner's hold's name.

## 1. How a hold is taken, adopted, released and capped today (f80dbdd37)

All in `crates/strehl-capture/src/hold.rs` unless named.

- **Taken.** The worker's `capture_program` (`worker.rs`) calls `Holds::begin_cancellable` after the
  warm-ups. `begin_run` confirms standing holds (`confirm_standing`), then `apply_all` runs `apply` per
  enabled hold: a host `command` runs `hold` and `check` under a `Lease` record; an `on: desktop` command is
  asked of the desktop's agent (`hold-desktop.rs`, `handle("hold")`); an `outlet` is switched off and read
  back; an `ask` hold needs its tick. The worker then waits the longest `settle_s` (`settle_holds`).
- **Adopted.** A standing hold (made by `stand`, for a calibration or "Measure this hold") is taken over by
  the next capture: `begin_run` confirms it with its holder (`confirm_standing`: a desktop answers
  `alive` and `confirm`; a host `command` with a check runs it), then `apply_all` calls `adopt`, which keeps
  its `held_at`, its cap and its `settle_until`, so only the settle still left is waited.
- **Released at a stack's end.** `capture_program` and `followup` call `Holds::end` whatever the outcome
  (complete, stopped, failed, refused): `release_where(Ended::CaptureEnd, ...)` takes the run's holds,
  `finish_release` runs `release_one`, and the journal gets `hold_released` (or `hold_release_failed`) and
  the `holds` summary.
- **Capped.** Each `Active` has `cap_at` = hold-on + `max_minutes` (90 by default). The clock (`tick`,
  every 200 ms) releases any held hold past its cap (`Ended::Cap`) and marks the stack from that plane.
  An adopted hold keeps its cap from when it went on.

**Every path that releases a hold today:**

| Path | Where | What runs |
| --- | --- | --- |
| The end of a Start (complete, stopped, failed, refused) | `Holds::end` from `worker.rs` | the release, journalled |
| Stop | the worker's checkpoint ends the run, then `Holds::end` | the same |
| A fault | `capture_program` returns `Err`; `Holds::end` ran first | the same |
| The cap | `tick` -> `take_release(Ended::Cap)` | the release, the stack marked |
| By hand: Release now | `release_now` (`hold_release_now`), `release_standing` (`hold_release_standing`) | the release |
| By hand, a lost desktop's hold | `release_lost` (another desktop runs the release) | the release |
| Leaving the Capture station | the desktop sends `hold_release_standing` (`capture-hold-measure.rs`, `poll_hold_measure`) | standing holds released |
| A Start that does not take a standing hold | `begin_run`, the leftovers | released |
| The host dies or is stopped | its `Lease` locks go; the watchdog helper (Windows) or the timer (Pi) sweeps the records (`sweep_impl`) | the release program |
| The host restarts | `open_switching`: the start-up sweep | the release program |
| The desktop dies (`on: desktop`) | the desktop's own watchdog helper sweeps its records | the release program |
| The desktop closes | the desktop runs its releases on its way out | the release program |
| The link drops (`on: desktop`) | the agent releases a hold the host has not wanted for 10 s, or after 30 s without contact (`hold-desktop.rs`, `release_unwanted`) | the release program |
| A record's own deadline | the record's `deadline_boot_ms` (cap plus margin), swept by any watchdog | the release program |

## 2. The behaviour to build (design, written before the code)

### Point 1: the hold lingers after a stack

- When a stack (or its retakes after the capture) **completes**, each of its holds that is eligible is not
  released. It becomes a standing hold, "kept for the next stack", with `kept_until` = the stack's end
  plus that hold's own `settle_s`, and never later than its cap.
- **Eligible:** held and applied (`outcome` held), not marked during the run, its desktop not lost, a
  `settle_s` above zero, not an `ask` hold, and **a read-back the next Start can use**: a host `command`
  with a `check`; an `outlet` (its plug is read); an `on: desktop` command whose desktop answers `alive`
  with "check" at the end (its record has a check). It must also still be listed and enabled, with the
  settings readable (added during the build: a hold switched off or taken off the list during the stack is
  released at its end, as the existing test `a_hold_taken_off_the_list_mid_capture_is_still_released`
  requires). Everything else is released at the end, as today.
- **A Start before `kept_until`** confirms the hold with its read-back and takes it over (`adopt`). Its
  settle ended long ago, so the first exposure follows at once. The journal says `adopted`, with
  `kept_from_stack: true` and the settle left.
- **No Start in time:** the host's clock releases it at `kept_until` (`Ended::BetweenStacks`, word
  `between_stacks`). The release runs the hold's own release program, so the appliance goes back as found.
- **A stack that is stopped, faults or is refused** keeps nothing: its holds are released at its end, and
  so is any hold kept from an earlier stack and not taken over (Stop gives everything back).
- Holds that are not eligible, and every hold of a stack that did not complete, behave as candidate 14.

### Why the linger is the hold's settle (no new value)

The question is how long a hold should stay on in the hope of a next Start. Compare, for a Start that
comes `g` minutes after a stack ends:

- Release at the end (today): the appliance runs for `g`, then the next Start holds it again and waits the
  settle `S` before its first exposure. The appliance is held off for `S` of the gap and the next stack
  begins `g + S` after the last one.
- Keep it: the appliance is held off for `g` and the next stack begins after `g`.

For any `g` up to `S`, keeping holds the appliance off no longer than the release-and-hold-again path
would, and saves the owner `S` of waiting. Past `S`, keeping costs more held-off time than it saves. So
the settle already says how long a hold is worth keeping: **the linger is `settle_s`**. A hold with no
settle has nothing to save and is released at the end, exactly as today, so `settle_s` 0 is "off". No
field is added to `holds.json`, `holds-ui.json` or the capture settings, and no setting is added. On the
owner's rig (`settle_s` 900) a hold is kept 15 minutes after each stack.

### Point 2: the cap across a session

- **The cap counts from the first hold-on and is never reset by a stack** (the safe default the brief
  names). `adopt` already keeps `cap_at`; a kept hold is never kept past it.
- **Before Start:** the plan's caps (`Holds::plan`) count a kept hold's cap from its hold-on, with the
  settle left (zero) rather than the full settle. When the planned stack runs past it, the plan says so
  plainly: "Heating will be released after plane N of M: it has been held X of its Y minutes". The desktop
  adds what the owner can do: release it now and Start holds it afresh after its settle, or split the stack.
- **During the stack:** as today, the cap releases it and marks the stack from that plane (never cut
  silently: the frames are taken and marked, the run is "not shot held").
- After the cap has released it, the next Start holds it afresh with the full settle and a new cap.

### Point 3: by-hand release

- On the desktop, a kept hold has its own line ("Heating held for the next stack until 22:15 (12 min
  left): a Start before then begins without its settle") and one **Release now** button for it
  (`hold_release_now` by name). Release now during a stack is unchanged.
- The host's `hold_release_standing` also releases kept holds, and the phone page's Release now works on
  them. The by-hand path for rigs without a driver (`ask` holds) is unchanged: they are not kept, and the
  "you can put it back now" reminder comes at each stack's end.
- If a release fails, the existing failing row, retries and "could not be released" alert with Retry apply.
  A desktop hold whose desktop is lost when it is released gives the existing "state unknown; check it by
  hand" notice.

### Point 4: generic and optional

No product word names a furnace or a thermostat. The behaviour depends only on a hold's route, its check
and its `settle_s`. With `settle_s` 0, no check, or an `ask` hold, nothing changes.

### Point 5: the settle after a real interruption

- A kept hold that was released (by its time, by hand, by its cap, by a watchdog) no longer exists: the
  next Start applies the hold afresh and waits the full settle.
- At a Start the kept hold is read back first. If its check reads released (changed by hand), cannot say,
  or the hold has no check after all, the hold is released and applied afresh with the full settle. A kept
  host hold whose check fails is released by its own program (not shown as a lost desktop).
- If its desktop was lost while it was kept, it is superseded as today (a notice, then applied afresh).

### Release paths with the linger

| Path | With the linger |
| --- | --- |
| No Start before `kept_until` | the host's clock releases it (`between_stacks`); this needs no desktop for a host hold |
| A stack stopped, faulted or refused | its holds and any kept hold are released at its end |
| The cap | unchanged: releases a kept hold too, counted from the first hold-on |
| By hand | Release now on the desktop (per hold) and on the phone page; `hold_release_standing` |
| Leaving the Capture station | a kept hold is not released by it (the host's clock owns it); an older desktop still releases it, the safe side |
| A Start that does not take it (disabled, `when` not met) | released at that Start, as a standing hold is |
| The host dies, is stopped or restarts | unchanged: the kept hold's record is a standing record, swept by the watchdog, the timer or the start-up sweep; a desktop hold is released by its desktop when the host's boot changes or after 30 s without contact |
| The desktop dies, closes, or the PC sleeps (`on: desktop`) | unchanged: its watchdog, its close, or its own rule on waking |
| The link drops (`on: desktop`) | the desktop releases it after 30 s without contact; at `kept_until` the host gives the "state unknown" notice |

The linger adds no path that keeps a hold: a kept hold is a standing hold with an earlier end. Its
`kept_until` is never after its cap, and every record keeps its own deadline (cap plus a margin).

### Saved state and interfaces (additive)

- State `holds.active[]`: `kept_until_unix_ms` (only for a kept hold); `ended` may be `between_stacks`.
  The plan's `caps[]` may carry `kept: true` and `held_min`.
- Journal: `hold_kept` {name, route, held_at_unix_ms, settled_at_unix_ms, kept_until_unix_ms, outcome}
  at a completed stack's end, in place of its `hold_released`; the `holds` summary record of a kept hold
  has `ended: null` and `kept: true`; an adopted `hold_applied` of a kept hold adds `kept_from_stack: true`
  and `settle_left_s`.
- No settings file changes. Older desktops ignore the new fields (read leniently); an older desktop shows a
  kept hold as a standing hold with Release now, and releases it when the Capture station is left.

## 3. What was built

| File | What |
| --- | --- |
| `crates/strehl-capture/src/hold.rs` | `Holds::end_complete(log, complete)` (`end` is `end_complete(log, false)`); `keep_for_next` (which holds a completed run keeps, until when); `take_kept_due` and the clock's release at that time (`Ended::BetweenStacks`, word `between_stacks`); `give_back_kept` (a fault after the end); `adopt` hands back whether the hold was kept and ends its time; the journal's `hold_kept`, `kept_from_stack`, `settle_left_s`; `confirm_standing` reads a kept hold back before a Start takes it (host `check`, outlet read, desktop `check`), else releases it and holds it afresh; a stand over a kept hold makes it the stand's; `settle_for` and `plan` count a kept hold's settle left and its cap from its first hold-on, with the plain words; `public` adds `kept_until_unix_ms` to a kept row only; the flag `beginning` (no kept hold is released by its time while a Start takes over standing holds) |
| `crates/strehl-capture/src/worker.rs` | the capture and the retakes after it call `end_complete` with whether they completed; a fault after the end gives kept holds back |
| `crates/strehl-capture/src/hold-session-tests.rs` (new; declared in `hold-tests.rs`) | 13 tests, the holds without their clock thread (a kept hold's time is passed by the test) |
| `crates/strehl-capture/src/worker-hold-tests.rs` | R3's retakes test on a hold that is not kept; a new test of retakes over a kept hold; `Bench::new_with` (holds without their clock) |
| `crates/strehl-capture/web/app.js` | the phone page's row: "Heating held for the next stack until 22:15; a Start before then waits no settle", with Release now |
| `crates/strehl-ui/src/capture-holds.rs` | `Active.kept_until_unix_ms`; `View::kept`, `View::stood`, `View::cap_lines`; `kept_line`; the plan's rows show a kept hold with its own Release now (`hold_release_now`); "kept from the stack before, so no settle"; a cap counted from the first hold-on offers "release it now and Start holds it afresh after its settle, or split the stack" |
| `crates/strehl-ui/src/capture-hold-measure.rs` | leaving the Capture station releases a calibration's standing holds, not a kept one; a measure is refused while a hold is kept ("Release the holds kept for the next stack first") |
| `crates/strehl-ui/src/run-events.rs` | the stack's report: "Heating kept for the next stack"; the next: "kept from the stack before", its settle from `settle_left_s` |
| `crates/strehl-ui/src/capture-fixture.rs`, `capture-station.rs` | the fixture `plan+holds-kept` |
| `crates/strehl-ui/src/{capture-holds,capture-workspace,run-events}-tests.rs` | 3 tests |
| `docs/pi-capture.md` | the behaviour, for users |
| `experiments/frontier-impl-2026-12-10/session-hold/` | `e2e-session.py` (processes), `desk-session.py` (a real desktop, this lane's and candidate 14's), `mutations.py` (controls) |

**No switch and no new value.** The time a hold is kept is its own `settle_s`; `settle_s` 0 keeps nothing.
The behaviour is on wherever a hold has a settle and a read-back. Installing it is the owner's decision.

**Interfaces (additive):** state `holds.active[].kept_until_unix_ms` (kept rows only), `ended:
"between_stacks"`, `plan.caps[].kept` and `held_min` (kept holds only); journal `hold_kept`,
`hold_applied.kept_from_stack` and `settle_left_s` (kept holds only), `holds.holds[].kept`; public functions
`Holds::end_complete`, `Holds::give_back_kept`, `Ended::BetweenStacks`.

## 4. Evidence

Windows 11, this worktree, debug builds, `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables debug
info, NASM on `PATH`. Every host and desktop started here used scratch folders, a scratch
`--capture-settings`, the hold fixture and `LOCALAPPDATA` in scratch; never the owner's settings, the
Pi's `holds.json`, the rig or the owner's receiver. Another lane was building at the same time. No timings
(none are claimed beyond the release delays the scenarios measure).

### 4.1 Process level, failing first (MEASURED)

`python -I experiments/frontier-impl-2026-12-10/session-hold/e2e-session.py --bin <bins> --out <scratch>`:
the real `strehl-capture-headless --demo`, the hold fixture (`check` included), the `hold-desktop-agent`
example as the desktop; processes killed with TerminateProcess; times from the fixture's log and the
journals. `<bins>` was the base f80dbdd37 (built before any change) and this branch.

| Scenario | Base f80dbdd37 | This branch, 60434f181 |
| --- | --- | --- |
| Three stacks in a row (host hold, settle 8 s) | **fail**: every stack settled 8.03 s, `hold` ran 3 times, released at each end | pass: stack 1 settled 8.03 s and `hold_kept`; stacks 2 and 3 settled 0.001 s, `kept_from_stack`; `hold` ran once |
| A pause longer than the kept time | fail (nothing kept) | pass: released 8.16 s after stack 3's end, `ended: between_stacks`; the next stack settled 8.04 s afresh |
| By hand (`hold_release_now` on the kept hold) | fail: refused, "Heating is not held" (already released) | pass: released 0.12 s after, `ended: by_hand`; the next stack settled 8.03 s |
| Stop of a stack that took the kept hold over | pass (released 0.11 s) | pass: released 0.23 s after Stop, `hold_released` `capture_end`, nothing kept |
| The cap across stacks (cap 1 min, settle 3 s) | fail: nothing kept; the plan's line for a fresh hold | pass: the plan before stack 2: `settle_s` 0, "...: it has been held 0 of its 1 minute", `kept: true`; released 60.33 s after the first hold-on, mid stack 2, marked `cap` from plane 234, `held: false` |
| The host killed while a hold is kept (helper watchdog) | fail (nothing kept) | pass: released 4.0 s after the kill |
| The host's power cut while kept (timer, no watchdog), then started again | fail (nothing kept) | pass: the control still held 12 s later; released 60 ms after the start (start-up sweep) |
| A desktop hold kept, no Start (settle 6 s) | fail (nothing kept) | pass: released 6.6 s after the stack's end by the desktop, with the first token, `between_stacks`, no alert |
| The desktop killed while its hold is kept | fail (nothing kept) | pass: released 4.0 s after the kill by its watchdog; the host read `unknown`. Control: with its watchdog killed too, still held 20 s later; a desktop started on that folder put it back |
| The host killed while a desktop hold is kept | fail (nothing kept) | pass: the desktop released it 30.7 s after the kill |
| The desktop suspended 30 s past the kept time (6 s) | fail (nothing kept) | pass: held while asleep, the host's request waiting (`releasing`); released 0.08 s after it woke; no alert |
| The desktop silent past the host's 15 s when the kept time (20 s) came | not run on the base (added later) | pass: row `unknown`, `ended: desktop_lost`, the notice "... check it by hand"; released 0.58 s after it woke, the notice cleared by itself |

The base fails each scenario at its first check (the hold is released at the stack's end); the safety
assertions after it hold trivially there. The controls that show those assertions can fail are the
"no watchdog" control (power cut) and the "watchdog killed too" control (desktop killed), above.

The base column is from the base build; the other column from 60434f181's build. An earlier run of the
same script on this branch before its last change (the "still listed" rule) also passed every scenario
(eight in one run, the ninth in a run of its own).

Regression, the same release paths as before (this branch's binaries before the "still listed" rule,
which does not touch them: c8a's holds have no settle; MEASURED): c8a's
`e2e-holds.py`, 8 of 8 pass, exit 0 (cancel 0.22 s, host killed 3.7 s, power cut and the timer pass, the
desktop killed 3.7 s, the host killed while `hold` runs 4.5 s, the host killed with a desktop hold 29.6 s,
a job without breakaway 3.5 s, two desktops run one hold once).

### 4.2 A real desktop, this lane's and the older ones (rule 56's round trip, MEASURED)

`desk-session.py` (run on this branch's build before its last change; the demo host with a host hold,
settle 20 s; one stack; then the
desktop's words from `strehl-control.py plan-view`; then `hold release-now --name Heating` through the
desktop):

| Desktop | Its words for the kept hold | Release now |
| --- | --- | --- |
| this branch (`strehl-ui.exe`, debug) | "Heating held for the next stack until 14:24 (1 min left): a Start before then begins without its settle; after that it is released" | applied; released, `ended: by_hand`, no alert |
| candidate 14 (`c14\package\Strehl.exe`) | "Heating held until 15:54 (90 min left); the next capture keeps it, and leaving Capture releases it" | the same |
| candidate 10 | as candidate 14 | the same |
| candidate 7 | as candidate 14 | the same |

An older desktop reads the host's state as before and shows a kept hold as a standing hold with its true
cap. It releases it when its Capture station is left (its code, unchanged since c8b), the safe side. No
settings file and no saved file changed, so nothing older can drop a field: `holds.json`, `holds-ui.json`,
`holds-state.json`, `holds-desktop.json` and the capture settings are written as before. An older
desktop's stack report ignores `hold_kept` and a summary row with `ended: null` (`run-events.rs` at
f80dbdd37: unknown events give nothing, and a row without `ended` is skipped; ARGUED from the code).

Also with the agent of the base build as the desktop and this branch's host (mixed `bins`), the "desktop
hold kept, no Start" scenario passes: the older agent answers `alive` with its check, the hold is kept and
released at its time, 6.6 s (MEASURED).

### 4.3 Offscreen render (VERIFIED by inspection)

`scripts/strehl-control.py --exe <this build, 60434f181> screenshot --route capture --capture-fixture
plan+holds-kept --size 1440x3000` (the GPU lock held; `LOCALAPPDATA` in scratch), exit 0. The plan's Holds
rows: "Heating held for the next stack until 14:51 (12 min left): a Start before then begins without its
settle; after that it is released" with its own **Release now** on a ruled line; "Heating, Fan held for the
capture; Heating kept from the stack before, so no settle"; the cap in
the warning colour: "Heating will be released after plane 212 of 300: it has been held 38 of its 90
minutes: release it now and Start holds it afresh after its settle, or split the stack". Square, ruled, the
lines wrap inside the column. The PNG is not committed (renders are ignored by the repository).

### 4.4 Unit tests, suites, lint (MEASURED, at the code of 60434f181)

| Check | Result |
| --- | --- |
| `cargo test --locked -p strehl-capture` ("Compiling strehl-capture" seen) | **281 passed**, exit 0 (base 267; 13 in `hold::tests::session`, 1 in `worker::hold_tests`) |
| the same, `--no-default-features` | **281 passed**, exit 0 |
| `cargo clippy --locked -p strehl-capture [--no-default-features] --all-targets --no-deps -- -D warnings` | exit 0, both ("Checking" seen) |
| `cargo test --locked -p strehl-ui` ("Compiling strehl-ui" seen) | **1890 passed**, 61 ignored, exit 0 (base 1887; 3 new) |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0 |
| `cargo fmt -p strehl-capture -p strehl-ui -- --check` | exit 0 |
| `node --check crates/strehl-capture/web/app.js` | exit 0 |

The first full host run, before the last change, failed two existing tests, both for the new behaviour:
- `a_hold_taken_off_the_list_mid_capture_is_still_released` (a completed stack kept a hold switched off
  during it). Fixed in the product: only a hold still listed and enabled is kept. The test is unchanged.
- `worker::hold_tests::retakes_after_the_capture_take_the_holds_again` (R3: retakes apply the hold again
  and settle). Its hold had a settle and a check, so the capture now kept it and the retakes took it over.
  The test now runs on a hold with no `check` (not kept), its assertions unchanged; the kept case is the
  new `retakes_after_the_capture_take_over_a_kept_hold` (run without the holds' clock, so it cannot race the
  kept time). This is the one existing test whose input changed.

The host's new tests (`hold-session-tests.rs`) run the holds without their clock thread: a kept hold's time
is passed by the test (`release_kept_due` with a later instant), so none of them depends on the wall clock
for the kept time. The settle itself (1 s) is waited with a sleep where a test needs it passed; load only
lengthens that sleep's effect in the safe direction. The desktop hold tests use the real agent (`FedAgent`)
or a fake desktop, as the existing hold tests do.

| Test | What it shows |
| --- | --- |
| `a_completed_stack_keeps_its_hold_and_the_next_start_waits_no_settle` | points 1 and 2: three stacks, one `hold`, settles 1 s, 0, 0; held time and cap stay the first's; a stack that does not complete releases it with the first token |
| `a_kept_hold_is_released_at_its_time_and_the_next_start_settles_in_full` | point 1 and 5: not before its time; at it, `between_stacks`; the next Start settles 30 s afresh |
| `a_start_that_does_not_complete_gives_back_a_kept_hold` | a Start stopped before its holds, and a fault after a completed end, give it back |
| `the_cap_counts_from_the_first_hold_across_the_session` | point 2: the plan's settle 0, its cap counted from the first hold-on with the plain words; the cap releases a kept hold; never kept past the cap |
| `a_kept_hold_is_released_by_hand_and_the_next_start_settles_in_full` | point 3: Release now and release-standing; the next Start settles in full |
| `a_hold_without_settle_read_back_or_success_is_released_as_before` | point 4: no settle, no check, by hand, failed: the journal (clock readings aside), the appliance and the host's state identical to the old `end` |
| `a_kept_hold_changed_by_hand_is_held_again_with_its_settle` | point 5: read back released at the Start: released by its program, held afresh, full settle, no notice |
| `a_kept_hold_is_not_released_by_its_time_while_a_start_begins` | no race between the kept time and a Start taking it over |
| `a_stand_over_a_kept_hold_makes_it_a_plain_stand` | a calibration or measure takes it as its own; not applied twice |
| `a_kept_hold_is_released_when_the_host_dies_or_restarts` | the watchdog's sweep and the start-up sweep release a kept record (its lock gone) and leave it while the owner lives |
| `a_desktop_hold_is_kept_only_when_its_desktop_can_read_it_back` | a desktop hold with a check is kept and taken over (real agent); without one it is released at the end as before |
| `a_kept_desktop_hold_whose_desktop_went_silent_is_told_at_its_time` | the link drops: at its time, `unknown`, `desktop_lost`, "check it by hand" |
| `stacks_in_a_row_through_the_worker_take_the_kept_hold_and_stop_releases_it` | the worker: complete keeps, the next Start takes it over, Stop releases it |
| `retakes_after_the_capture_take_over_a_kept_hold` | retakes after a capture take the kept hold over, held, and keep it in turn |
| desktop `a_hold_kept_for_the_next_stack_reads_so_with_its_own_release` | the words, the Release now by name, the cap's advice; control: a calibration's stand as before |
| desktop `leaving_capture_releases_a_calibrations_hold_not_one_kept_for_the_next_stack` | leaving Capture sends `hold_release_standing` for a calibration's hold, nothing for a kept one |
| desktop `a_hold_kept_between_stacks_is_told_as_kept_not_released` | the stack's report: "kept for the next stack"; the next: "kept from the stack before", no settle; control: a calibration's adoption as before |

### 4.5 Controls: each test fails when its property is broken (MEASURED)

`python -I experiments/frontier-impl-2026-12-10/session-hold/mutations.py` from the worktree: each
mutation written, its test rebuilt and run ("Compiling" seen), the file restored byte for byte. **14 of 14
caught** (exit 101 each, none by a compile error); the restored `hold::tests::session` and the desktop's
`hold` tests pass (exit 0); `git status` clean afterwards.

| Broken | Caught by |
| --- | --- |
| a kept hold is never released by its time | `a_kept_hold_is_released_at_its_time_...` |
| a stack that did not complete keeps its holds | `a_completed_stack_keeps_its_hold_...` |
| an end that did not complete leaves an earlier kept hold | `a_start_that_does_not_complete_gives_back_a_kept_hold` |
| a hold is kept past its cap | `the_cap_counts_from_the_first_hold_across_the_session` |
| a hold with no settle is kept | `a_hold_without_settle_read_back_or_success_is_released_as_before` |
| a host hold with no check is kept | the same |
| a kept host hold is taken over without its read-back | `a_kept_hold_changed_by_hand_is_held_again_with_its_settle` |
| a kept hold is released by its time while a Start begins | `a_kept_hold_is_not_released_by_its_time_while_a_start_begins` |
| a stand leaves the hold kept | `a_stand_over_a_kept_hold_makes_it_a_plain_stand` |
| a desktop hold is kept without a check | `a_desktop_hold_is_kept_only_when_its_desktop_can_read_it_back` |
| the worker never keeps | `stacks_in_a_row_through_the_worker_...` |
| Stop keeps the hold (a stopped run counted as complete) | the same |
| leaving Capture releases a kept hold (desktop) | `leaving_capture_releases_a_calibrations_hold_not_one_kept_for_the_next_stack` |
| the desktop shows a kept hold as held to its cap | `a_hold_kept_for_the_next_stack_reads_so_with_its_own_release` |

**The hold rule, as a regression (incomplete).** `python -I experiments/frontier-impl-2026-12-10/
hold-state/rule.py --bin <60434f181's build> --out <scratch>`: the first 16 of its 62 runs passed (plain,
release-now, dismiss, dismiss-kill, restart, restart-kill, night3, night3n, each with and without a
check), none failed. The run was stopped by this lane at 15:13 for the root's quiet window (its 17th run,
interrupted, is not counted); the other 46 were not run. The rule's holds have no settle, so nothing in it
is kept; the unit suites above cover the same code. Owed: `rule.py` again, after the window.

### 4.6 The Pi payload (MEASURED)

The Pi payload changes. The deploy's cross-build (`integration/cross-build.sh`, WSL Debian as root, a
copy with Unix line ends; `cargo build --locked -p strehl-capture --no-default-features --release --bin
strehl-capture-headless --bin strehl-sony-ptp --target aarch64-unknown-linux-gnu`) at 60434f181: exit 0,
"Compiling strehl-capture", no warning. The two binaries are kept, with their `SHA256SUMS.txt`, in
`C:\strehl-scratch\impl\wt\session-hold\target\pi-payload\` (the rest of `target` was deleted):

| Binary | This lane | Candidate 8's `c8\pi\` (installed) |
| --- | --- | --- |
| `strehl-capture-headless` | `0b199ed95371e4c5342b3cc917d564ee11bef32e40f9e520e3c82451906d4010` | `bc2bffff56ac52845ea972e5e9daf0bba8c5ae0b48667030b927d80e17f86daf` |
| `strehl-sony-ptp` | `fa00af42953cf4ee024e7fd434154712fb8ab5fa6056ea0b91b316a69b944501` | the same |

`deploy-pi.py`, `pi-install.py` and the watchdog units are unchanged. The host's Linux tests were not run
on Linux.

## 6. The rig session to run (for the rig lane, on the owner's word)

Not run by this lane. It needs this lane's host on the Pi and its desktop and receiver on the PC (the
root's install, on the owner's word), and the owner's `Heating` hold as it is (`on: desktop`, its `check`,
`settle_s` 900, `max_minutes` 90, `on_fail` stop). The safety order of `rig-handover.md` section 2 applies
unchanged: dead-man armed, `thermolog.py` and `d3log.py` running, plugs read. Use short product stacks (8
to 12 planes, a few minutes each) at the owner's exposure. "Row" is the host's `holds.active[]` entry for
Heating as `d3log.py` logs it; "journal" is the run's `events.jsonl`. It costs two settles (about 30
minutes) plus the stacks and a 16-minute pause.

| Step | Do | The host's log and the thermostat must show |
| --- | --- | --- |
| 1 | Start stack 1 (product Start) | journal: `hold_applied` (no `adopted`); `holds_settled` 900 s after it; at the end **`hold_kept`** (no `hold_released`) and `holds` with `held: true`. Row: state `held`, `standing: true`, **`kept_until_unix_ms`** = the stack's end + 900 000, not after `until_unix_ms`. Thermostat: Heat 15 throughout, the furnace idle. The desktop: "Heating held for the next stack until HH:MM (15 min left) ..." with Release now. |
| 2 | Within 5 minutes, Start stack 2 | journal: `hold_applied` with **`adopted: true`, `kept_from_stack: true`, `settle_left_s: 0`**; `holds_settled` within seconds of it. The hold program ran a `check` and no `hold` (no thermostat change). The first exposure follows without the 900 s wait. At its end, `hold_kept` again. `held_at_unix_ms` and `until_unix_ms` are still stack 1's. |
| 3 | Within 5 minutes, Start stack 3 | as step 2. Before Start, the plan shows a cap line only if the stack would run past 90 minutes from stack 1's hold-on ("it has been held N of its 90 minutes"). |
| 4 | Start nothing for 16 minutes | at stack 3's end + 900 s (within a few seconds): row state `released`, **`ended: between_stacks`**; the hold program's release ran (Heat 21, read back by its check and by `thermolog.py`). No alert. |
| 5 | Start stack 4 | journal: `hold_applied` without `adopted` (its `hold` ran: Heat 15); `holds_settled` 900 s after it: the full settle. At its end, `hold_kept`. |
| 6 | On the kept row, press **Release now** | within seconds: row `released`, `ended: by_hand`; Heat 21 (read it). No alert. |
| 7 | The cap, only if the root wants it on the rig | Either shoot stacks under one kept hold until 90 minutes after its first hold-on, or set the Pi's `holds.json` `max_minutes` to 30 for the session and restore it byte-equal at the end. Before the stack that crosses it, the plan says "Heating will be released after plane N of M: it has been held X of its 30 minutes". At the cap: row `released`, `ended: cap`; journal `hold_marked` with `reason: cap` from that plane; `holds` with `held: false`. |

To know on the rig: `deploy-pi.py` refuses while a hold may be on, and a kept hold is on for up to 15
minutes after each stack: release it by hand before a deploy. The rig lane's `desk.py helper hold
release-standing` still releases a kept hold. Leaving the Capture station of this lane's desktop does not
release it; the host's clock does, at its time.

**Added after the review (rounds two and three).** Steps 8 to 17 extend the session above. "Thermostat" is the
appliance read by `thermolog.py` itself, not the host's row. "Test desktop" is the rig lane's own
desktop instance (`desk.py`), never the owner's window.

| Step | Do | Must show |
| --- | --- | --- |
| 8 | Before the session: this round's host test binary (aarch64) on the Pi, in its own folder, by the linux lane's `linux/pi_tests.py` route, once serially and once in parallel | both exit 0, or each failure named and rerun alone |
| 9 | Stacks 2 and 3 as the owner shoots them, with managed power (camera and lamp off between stacks) | the time from Start to `hold_applied` logged; during the warm-ups the row has `taken_by_start: true` and stays `held` even past `kept_until_unix_ms`; `hold_applied` with `kept_from_stack: true`, `settle_left_s: 0`; the thermostat at Heat 15 throughout |
| 10 | A Start in the last minute of the kept time | taken (`taken_by_start`), no refusal, no settle |
| 11 | After the last stack, wait | `between_stacks` within a few seconds of the stack's end plus 900 s; Heat 21 read from the thermostat; the time logged |
| 12 | The test desktop closed during the kept time (`desk.py helper shutdown`) | the heating back within seconds, read from the thermostat |
| 13 | The test desktop killed during the kept time (its watchdog releases); then, on the root's call, the host restarted during the kept time (`systemctl restart strehl-capture`) | each released, read from the thermostat; the second shows the desktop's "the host restarted" path on the real link |
| 14 | The phone page's kept row; press its Release now once | its words (with "If the PC that runs it loses power or sleeps first...") and `ended: by_hand`; Heat 21 read |
| 15 | After every release in this session | the furnace's `state` logged (a release at Heat 21 can start it: expected, not a fault) |
| 16 | A sleep notice and a session-end notice, to the TEST desktop only, each with a kept hold: `e2e-round2.py`'s `deliver` to that desktop's own `StrehlHoldNotice` window (found by its process id and image path), never a broadcast, never a real sleep or shut-down | sleep: the notice returns within 2 s and Heat 21 is read within seconds; then the wake notice. Session end: `WM_QUERYENDSESSION` then `WM_ENDSESSION`(1); the time each held, against the release time read from the thermostat; then close the test desktop by hand, as Windows would |

| 17 | (Round three, the review's R1 case.) On the TEST desktop with a kept hold, press Release now, and 0.5 s later deliver a session-end notice (`WM_QUERYENDSESSION`, then `WM_ENDSESSION`(1)) to its own window as in step 16 | the query is held until the release is done (about the thermostat program's time, never more than its `timeout_s`); Heat 21 read from the thermostat before the notice returns; the times logged against the thermostat's |

**The owner's short acceptance** (round three; a real sleep and a real shut-down, once each, at the
end of an ordinary session, with this round's desktop and receiver installed on the PC and its host on
the Pi). Not a rig step: only the owner does this, on the owner's PC.

1. **Sleep.** After the last stack, with the desktop's row reading "Heating held for the next stack
   until ...", choose Start > Power > Sleep. After one minute read the thermostat on the phone.
   - It reads 21 °C (given back) or, if Windows froze the release before it finished, still 15 °C.
   - Wake the PC. Within 30 s the thermostat reads 21 °C and the desktop's row reads released.
   - If it does not: press Release now, or set 21 °C on the thermostat by hand, and tell the root
     which reading you saw at each step.
2. **Shut down.** Another evening, with the same row showing, choose Start > Power > Shut down.
   Windows may show "Strehl is giving back Heating before Windows ends the session" for a few
   seconds: let it finish; do not press "Shut down anyway". When the PC is off, read the thermostat.
   - It reads 21 °C.
   - If it reads 15 °C: set 21 °C by hand. Then start the PC and sign in without opening Strehl;
     within a minute of signing in the thermostat should read 21 °C again (the receiver's sweep).
     Tell the root what you saw.
3. **Release now, then switch off at once.** Another time, press Release now on the kept row and
   choose Shut down straight away. When the PC is off the thermostat reads 21 °C. If it reads
   15 °C, set it by hand and tell the root.

Leave out a pulled plug: the process tests show the receiver's sweep at the next start, and pulling
power risks the PC more than the test tells.

## 7. Not done, risks, and questions for the owner

**Not done**
- No rig run (not this lane's). Linux: the host's code was cross-built for the Pi (section 5); its tests were
  not run on Linux. The phone page's change was checked by `node --check` only, not rendered.
- A Start that comes inside the kept time but whose warm-ups (the lamp, the camera) outlast it: the hold
  is released at its time during the warm-ups, and the Start then holds it afresh with the full settle
  (DERIVED from the code; the demo host has no warm-up to show it). On the owner's rig the lamp's warm-up is
  at most 300 s, so a Start up to about 10 minutes after a stack gains the whole settle. *Changed in round
  two (section 8, decision 2): a Start takes the kept hold when it is pressed.*
- The plan's estimate of when the cap falls uses the planner's cycle time, which on the demo host was much
  longer than the demo's real pace (plane 30 said, plane 234 marked; the existing estimate, not changed).
- A calibration's standing hold still shows the full settle in the plan and the stack's report (old
  behaviour, unchanged here so that nothing without a kept hold changes).

**Risks**
- The house is held off between stacks for up to one settle after each stack (15 minutes on the rig) when
  no Start follows; never past the 90 minutes from the first hold-on. That is the owner's yes, bounded as
  the brief asks.
- An older desktop (candidates 7, 10, 14) still releases a kept hold when the Capture station is left,
  as it releases any standing hold: the safe side (their words and Release now MEASURED in 4.2; the
  release on leaving is their unchanged code, ARGUED, not driven).
- A desktop that hangs (alive, silent) while its hold is kept keeps the appliance quiet until its own
  record's deadline, as with any desktop hold today (the existing gap, `reviews/hold-state.md`); the host
  says "state unknown ... check it by hand" at the kept time.
- `deploy-pi.py` refuses while a kept hold is on, for up to a settle after each stack.

**Questions (each built with the safe default; the owner's to change)**
1. *Leaving the Capture station:* this lane's desktop no longer releases a hold kept for the next stack
   when the owner goes to Library, Stack or Develop between stacks; the host's clock does, at its time.
   Default built: not released (otherwise the usual "look at the result, then Start again" loses the
   gain). Keep that?
2. *The cap across a session:* 90 minutes from the first hold-on, never reset by a stack; after the cap
   the next Start holds it afresh at once. Should a hold released by its cap rest a while (let the house
   heat) before a Start may take it again? Not built: it would be a new value.
3. *A Start during the kept time whose warm-ups outlast it* (above): keep the hold through that Start's
   warm-ups? Default built: no (the time counts from the stack's end only). *Answered by the root after
   the review: yes, taken when the Start is pressed (section 8).*

## 8. Round two: the review's changes (2026-12-15, evening)

Review: [reviews/session-hold.md](reviews/session-hold.md) on `impl/review-hold2` (5603d9109), verdict
"fit after named changes". The root decided seven changes; this round builds them on top of 22f7445ca.
A second agent took the lane over for this round.

### 8.1 Who gives a desktop hold back today

A hold `on: desktop` is applied and released by the desktop's agent (`hold-desktop.rs`, `Agent`), a
thread of the desktop process started by its Capture client (`capture-client.rs`, `run`). The agent
keeps one record and one lock per hold in the Capture settings folder (`holds/`). The watchdog helper
(a detached copy of the same program, `--hold-watchdog`) only releases a record whose owner's lock is
gone, that is after the desktop process has died. Before this round nothing in the desktop, its agent
or its helper heard Windows say it was going to sleep or ending the session, and nothing swept the
desktop's records at log-on until Strehl was opened (only `Agent::start` sweeps).

### 8.2 What was built, by decision

**1a. Sleep and session end give a desktop's holds back.**

- `hold-notice.rs` (new, Windows only): a hidden top-level window of class `StrehlHoldNotice`, owned by
  the agent on a thread of its own. It is not a message-only window (those hear no broadcast). It lives
  as long as the agent, so it hears Windows whether the desktop's own window is open, minimised, hidden
  or the station shown is not Capture; when the desktop's window is closed the process ends and the
  existing helper releases, as before. The window is closed when the agent goes.
- `hold-desktop.rs`: `PowerNotice` (`Suspend`, `Resume`, `QueryEndSession`, `EndSession { ending }`),
  `Agent::notice` (the seam the window and the tests call), `NoticeOutcome`, `SLEEP_WAIT` (1.5 s),
  `QUERY_END_WAIT` (4 s). At a sleep or a session-end notice every hold the agent has applied (kept
  between stacks, a stand, or a capture's own) is marked `leave` and given back at once, each on a
  thread of its own, with the agent's own record and token; on success the record goes and the hold
  counts as put back in order. The host is told first, with `hold_release_now` for each name (a
  command every host since C8 knows): a capture in flight is marked from the shot under way, as Release
  now marks it, and the host's row reads released, `by_hand`. If the host cannot be told, the agent
  calls it no more for 30 s, so the host takes the desktop as lost and marks the capture from its last
  contact, as it does for a PC asleep.
- Sleep: the notice waits at most 1.5 s for the releases (Windows allows about two) and then lets the PC
  sleep. On the wake notice a release still running is waited out, one that failed is run again at once
  (not at its 24 s retry), and only then does the agent hold anything again. Until then a `hold` asked
  of it is refused: "Fan is not held now: this PC is going to sleep; press Start again when this PC is
  back (it then settles in full)". A hold whose `hold` was running when the notice came is given back
  as soon as it is on, and the host is told it failed.
- Session end: `WM_QUERYENDSESSION` registers a reason Windows shows (`ShutdownBlockReasonCreate`,
  "Strehl is giving back Fan before Windows ends the session"), starts the releases and waits at most 4
  s; `WM_ENDSESSION` waits the rest, never past the holds' own `timeout_s` from the notice, then destroys
  the reason. A session end called off (`WM_ENDSESSION` false) leaves what was given back given back. A
  release that fails or hangs leaves its record for the next start's sweep (1b).
- A release the host asks for of a hold being given back waits for that, then answers from what it
  found (released, in order), so nothing is run twice.

**1b. The receiver sweeps the desktop's records at log-on.** `receiver_service::run_sweeping` and
`sweep_desktop_holds`: once the receiver holds its port (a second receiver that cannot have it exits at
once and cuts no release short), a thread runs the desktop's start-up sweep (`hold::sweep`) of the
desktop's records folder: every record whose owner's lock is free, or whose deadline has passed, is
released by its own program and token, newest first. A release that fails (the appliance not reachable
yet at log-on) is tried again every 30 s, for at most 12 hours. It never releases a hold whose holder is
alive (its lock is held): the sweep's existing rule. Its log says names and outcomes only. `Strehl
--capture-receiver --config R` sweeps the records of the desktop's default Capture settings
(`%LOCALAPPDATA%\Strehl\holds`, as the desktop finds them); `--capture-settings C` names others, and the
desktop's own Start receiver passes its settings so. The standalone `strehl-capture-receiver` takes
`--hold-records DIR`. The owner's receiver starts at log-on as `Strehl.exe --capture-receiver --config
...` and needs no change to its start script.

**1c. The words.** The desktop's kept row for a hold run on a desktop adds: "Sleep or shut-down gives it
back first; if this PC loses power, or sleeps before that gets out, Heating stays held until the PC
starts again and Strehl or its receiver runs: press Release now before you switch it off". The phone
page's: "If the PC that runs it loses power or sleeps first, it stays held until that PC starts again:
Release now before you switch it off". `docs/pi-capture.md` says the same, generically.

**2. A Start takes the kept hold when it is pressed.** `Holds::claim_kept(shutter_s)` (new), called by
the worker as a stack's or the retakes' Start begins (`StartHolds::claim`, before the warm-ups): each
kept hold that Start would take (enabled, its `when` met) is `claimed`. Its kept time no longer releases
it; its cap (counted from the first hold-on) still does, and so does Stop (`end_complete(false)`). When
the Start's holds go on they read it back and take it over with no settle. `Holds::unclaim` (new) gives
back a hold the Start took and did not take over, when that Start ends: refused, stopped or failed
before its holds, by `StartHolds`'s drop, on every return path. The state's kept row says
`taken_by_start: true`; the desktop reads "Heating held for the Start under way: it goes into the stack
without its settle", the phone page the same. A kept hold the Start would not take keeps its own time.

**3. The settle raised while kept.** The review's patch, read again and applied in substance:
`Holds::settle_end` takes the later of the end a standing hold had and its hold-on plus the settle as the
settings say now; `apply_all` (the takeover) and `settle_now` (the plan, the worker's timing) both use it.
The neighbours: a settle lowered or set to 0 keeps the longer (a kept hold's has passed anyway, so it is
taken over with none); `Holds::take_kept_changed` (new, in the clock) releases at once (`by_hand`) a kept
hold switched off, taken off the list, whose settings cannot be read, or whose definition changed (route,
side, programs, check, time limit, outlet); a settle or cap change does not release it (the cap was fixed
when it went on).

**4. The last second.** `begin` now waits for a release under way (a kept hold's time, Release now, a
cap), Stop ending the wait, within the same minute it waits for a stand; then the hold goes on afresh
with its full settle. If a release still runs at the end of that wait the Start is refused: "Heating is
being given back now; press Start again in a few seconds (it then settles in full)". The same words
replace "A hold from an earlier capture or test is still applied or coming off" whenever a release is
what is under way. With decision 2, a Start pressed before the end of the kept time takes the hold; one
pressed while its release runs waits for it.

**5. Words.** The phone page's cap advice for a kept hold is the desktop's ("release it now and Start
holds it afresh after its settle, or split the stack"), not "raise its cap". The docs say "it reads
held", not "the appliance has not run since", and name what a read-back cannot see. A hold made in the UI
that is kept: "Fan is held for the next stack; press Release now to give it back, then change it" (and
"... then remove it").

**6. Tests the review found missing**, and the parallel flake: see 8.5.
`a_kept_hold_is_released_when_the_host_dies_or_restarts` now sweeps again every 200 ms for up to 10 s
until released.

**7. The record:** 8.6 and section 6.

### 8.3 Process level: decisions 1 to 4, failing first (MEASURED)

`python -I -B experiments/frontier-impl-2026-12-10/session-hold/e2e-round2.py --bin <bins> --exe
<desktop> --receiver-exe <desktop> --out <scratch>`: the real `strehl-capture-headless --demo`, the
hold fixture, the `hold-desktop-agent` example (or the desktop itself, launched through
`scripts/strehl-control.py` with scratch Capture settings and `LOCALAPPDATA`), and the receiver as the PC
starts it at log-on (`Strehl --capture-receiver --config <scratch receiver.json>`, `LOCALAPPDATA` in
scratch, its own port, LAN 192.168.250.0/24). Each notice went by window handle to the
`StrehlHoldNotice` window of the test's own agent or desktop process, its process id and image path
checked first; `SendMessageTimeoutW`, never a broadcast. Times from the fixture's log.

Branch: frozen binaries of fbedcc8e3 (`bins-r3`), one run, **10 of 10 pass, exit 0** (the same
scenarios also passed on b351fecaa's binaries, over two runs while the script's own faults were fixed).
Base: the host and agent of 60434f181 (the review's
frozen `bins-branch`), with this round's fixture (it adds only `.slow-release`); the desktop and
receiver of candidate 14's package, whose agent, receiver and Capture client code is that of 60434f181
(`git diff f80dbdd37 60434f181` on `hold-desktop.rs`, `receiver-service.rs`, `capture-client.rs`,
`main.rs`: empty).

| Scenario | Base | This branch |
| --- | --- | --- |
| Sleep notice, kept desktop hold (settle 30 s) | **fail**: no notice window; held 10 s later | pass: the notice returned in 137 ms; released 65 ms after it; host row `released`, `by_hand` |
| Sleep notice during a capture (300 planes) | fail: no window; held; no mark; `held: true` | pass: notice 129 ms; released; `hold_marked` `by_hand` from plane 4; `held: false`; no secret in the journals |
| Session end, kept hold, release takes 2 s (limit 10 s) | fail: no window; held | pass: `WM_QUERYENDSESSION` held 2147 ms and answered TRUE; the release ran 2002 ms and was done 2065 ms after the notice; `WM_ENDSESSION` 0 ms |
| Session end, release hanging (limit 3 s); then the PC goes and starts again | fail: no window; and at the next start the receiver released nothing | pass: the session end held 3003 ms, no more; held, one record left; helpers and agent killed (as at a session end); the receiver started released it 361 ms after its start, with its token; log "hold sweep: Fan (owner gone): released" |
| Wake after an unfinished release (fails at the sleep, the fault cleared while asleep) | fail: no window | pass: held after the sleep notice; the wake notice held 236 ms; released 104 ms after it (not at the 24 s retry) |
| Receiver at start: no record; a living holder (kept hold, agent alive); a left-over record (holder and helpers killed) | fail: the left-over record not released | pass: no record, nothing logged; the living holder's hold still held 8 s after the receiver started, nothing logged; the left-over released 77 ms after the receiver started, logged, no secret |
| A Start whose camera warm-up (14.5 s) outlasts the kept time (8 s) | fail: released mid warm-up, held again (`hold` ran twice), settle 8027 ms | pass: `hold_applied` 15.3 s after stack 1 with `kept_from_stack`, settle 2 ms, `hold` ran once, no release |
| A kept hold switched off (settle 20 s) | fail: released at its time, 20.1 s after, `between_stacks` | pass: released 250 ms after, `by_hand` |
| A Start while the kept release runs (3 s; settle 5 s) | fail: refused, "A hold from an earlier capture or test is still applied or coming off" | pass: waited, held afresh 175 ms after the release ended, settle 5017 ms |
| The desktop itself: kept desktop hold, its words, a sleep notice | fail: candidate 14's words ("Fan held until 20:08 (90 min left); the next capture keeps it...") and no notice window | pass: one notice window in the test desktop's process; words below; released 117 ms after the notice; host row released |

The desktop's words for the kept `Fan` (an `on: desktop` hold), from `strehl-control.py plan-view`: "Fan
held for the next stack until 19:48 (1 min left): a Start before then begins without its settle; after
that it is released. Sleep or shut-down gives it back first; if this PC loses power, or sleeps before
that gets out, Fan stays held until the PC starts again and Strehl or its receiver runs: press Release
now before you switch it off".

### 8.4 The earlier scenarios, the review's attacks, mixed versions (MEASURED)

On the frozen binaries of b351fecaa, scratch folders only. The last code commit (fbedcc8e3) changed
only the desktop agent's bookkeeping of a notice's give-back. On its binaries the lane's nine passed
again (9 of 9, exit 0: settles 8027, 2, 1 ms; host killed 4006 ms; restart 60 ms; desktop hold at its
time 6581 ms; desktop killed 4014 ms; host killed with a desktop hold 30729 ms; asleep 113 ms; lost 567
ms), and so did the attacks that use a desktop hold (last second, desktop: 12 Starts, none refused, none
unheld or unsettled; rollback: released 353 and 523 ms after the old host started; no secret), exit 0.

- **The lane's nine** (`e2e-session.py`): **9 of 9 pass**, exit 0. Three stacks: settles 8025, 2 and 1 ms,
  `hold` once; the cap released 60 s after the first hold-on, marked; the host killed: released 4055 ms
  after; the host's power cut: held while down, released 67 ms after its start; a desktop hold kept and
  released at its time 6584 ms after the stack; the desktop killed: released 3984 ms after (control:
  held without its watchdog, put back by a new desktop); the host killed with a desktop hold: released
  30713 ms after; the desktop asleep past the kept time: released 105 ms after it woke; the desktop lost
  at the kept time: told, released 570 ms after it woke, the notice cleared.
- **The review's attacks** (`reviews/session-hold/attacks.py` on `impl/review-hold2`, run read-only with
  `python -I -B`, `--base` candidate 14's host): 9 of 11 pass, exit 1, and no secret in any log,
  journal or state dump. Last second, host hold and desktop hold, 24 Starts from 1500 ms before to 500 ms
  after the kept time: **none refused** (the review's run at 60434f181: 11 of 24 refused), none
  unheld, none unsettled; each was either taken over (settle 1 to 2 ms) or held afresh with the full
  5 s settle. Settle raised from 6 s to 40 s while kept: the plan said 33 s, the first exposure came **40.1 s** after the hold went
  on (before: 8.0 s). Switched off while kept: released 0.3 s after (before: 20.3 s, at its time). Check
  cannot say: held afresh, settle in full. Release now racing a Start: Release now won every round, full
  settle. Cap inside the kept time: released 60.4 s after hold-on, `cap`. Host killed at the kept time
  (+0, +60, +150 ms): released 4016 to 4160 ms after, once each. Rollback to candidate 14's host: its
  start-up sweep released the host hold 511 ms after it started; the desktop hold 515 ms after, with the
  existing "this host restarted while a desktop held it" notice.
  The two that do not pass: *changed by hand and back* (taken over with no settle: the accepted case,
  8.6) and *the release fails at the kept time*, whose script reads the alerts 49 s after the failure,
  before the five retries (24 s apart) are spent; its result is the same as the review's own run at
  60434f181 (`attacks-60434f181-b.jsonl`): failing row, appliance held, the Start refused with "its
  earlier release has not succeeded yet; Retry it...", Retry released it.
- **Mixed versions** (`desk-session.py`, `e2e-round2.py`):

  | Desktop | Host | Result |
  | --- | --- | --- |
  | candidate 14, 10, 7 (packages) | this round | each pass: a kept host hold read "Heating held until 20:28 (90 min left); the next capture keeps it, and leaving Capture releases it" (held to its cap, as before: install together); Release now released it, `by_hand`, no alert |
  | this round | this round | pass: "Heating held for the next stack until 19:00 (1 min left): ..."; Release now released it |
  | this round's agent | candidate 14 (f80dbdd37, the same host code) | pass: a sleep notice during a capture released the hold; candidate 14's host took `hold_release_now` and marked the stack `by_hand` from plane 4, `held: false` |
  | (old host on the new host's state) | candidate 14 after this round's host died with a kept hold | pass: the rollback above |

  No saved file's format changed in this round: hold records, `holds.json`, `holds-ui.json`,
  `holds-state.json`, `holds-desktop.json` and the capture settings are written as before (rule 56). The
  receiver's new argument is optional; the owner's start script passes none and gets the default.

### 8.5 Unit tests, controls, suites, Linux, the Pi payload (MEASURED)

New host tests (`hold-session-tests.rs`, `hold::tests::session`): the review's
`a_settle_raised_while_kept_counts_from_the_hold_on`, extended to a settle lowered and set to 0;
`a_kept_hold_switched_off_removed_or_redefined_is_released_at_once` (switched off, removed, check
changed, time limit changed, settings unreadable); `a_start_pressed_takes_the_kept_hold_through_its_
warm_ups` (taken, not released by its time, taken over with no settle; given back when the Start ends
first; released by its cap; a hold the Start would not take is not taken);
`a_start_while_a_kept_hold_is_being_given_back_waits_then_settles_in_full` (and its refusal words when
the wait runs out); `a_kept_hold_made_here_says_release_now_is_the_way_to_change_it`; for the desktop's
agent `a_sleep_notice_gives_back_a_kept_desktop_hold`,
`a_sleep_notice_during_a_capture_gives_back_its_hold_and_marks_the_stack`,
`a_session_end_waits_for_the_release_no_longer_than_its_time_limit`,
`a_release_that_did_not_finish_before_the_sleep_is_finished_on_waking`,
`a_session_end_called_off_lets_holds_go_on_again`; for the receiver
`the_receivers_sweep_releases_a_left_hold_and_never_a_living_one`. Worker tests (`worker::hold_tests`):
`a_start_takes_a_kept_hold_when_pressed_and_keeps_it_through_its_warm_up` (a real camera warm-up, the
kept time ended during it), `a_start_that_fails_before_its_holds_gives_back_the_kept_hold_at_once`, and
the two the review found missing: `retakes_that_are_stopped_give_back_the_kept_hold` (the retakes' own
end) and `a_fault_after_a_completed_stack_gives_back_the_kept_hold_through_the_worker` (the RAWs cannot
be saved after a completed stack; `PcSim` gained `finish_fails`). Desktop:
`a_kept_desktop_hold_says_what_remains_and_one_taken_by_a_start_says_so`. Changed:
`a_kept_hold_is_released_when_the_host_dies_or_restarts` sweeps again every 200 ms, up to 10 s, until
released. The test helper `desktop_poster` passes `hold_release_now` to the host.

**Controls** (`python -I -B experiments/frontier-impl-2026-12-10/session-hold/mutations-round2.py`, on
fbedcc8e3; each mutation written, its test rebuilt and run, "Compiling" seen, the file restored byte for
byte): **17 of 17 caught** (exit 101 each, none by a compile error); the restored session, worker and
desktop hold tests pass (exit 0); the tree clean afterwards. The first three rows are the review's; its
first two are the paths no lane test caught.

| Broken | Caught by | Result |
| --- | --- | --- |
| retakes that were stopped keep the holds (followup end) | `retakes_that_are_stopped_give_back_the_kept_hold` | caught, exit 101 |
| a fault after the end keeps the holds (the worker gives nothing back) | `a_fault_after_a_completed_stack_gives_back_the_kept_hold_through_the_worker` | caught, exit 101 |
| the settle raised while kept is not waited (the review patch undone) | `a_settle_raised_while_kept_counts_from_the_hold_on` | caught, exit 101 |
| a Start pressed takes nothing | `a_start_pressed_takes_the_kept_hold_through_its_warm_ups` | caught, exit 101 |
| a Start pressed takes nothing (through the worker) | `a_start_takes_a_kept_hold_when_pressed_and_keeps_it_through_its_warm_up` | caught, exit 101 |
| the kept time releases a hold a Start has taken | `a_start_pressed_takes_the_kept_hold_through_its_warm_ups` | caught, exit 101 |
| a Start that ends before its holds keeps what it took | `a_start_pressed_takes_the_kept_hold_through_its_warm_ups` | caught, exit 101 |
| a kept hold switched off or redefined is kept to its time | `a_kept_hold_switched_off_removed_or_redefined_is_released_at_once` | caught, exit 101 |
| a Start does not wait for a release under way | `a_start_while_a_kept_hold_is_being_given_back_waits_then_settles_in_full` | caught, exit 101 |
| a sleep notice gives nothing back | `a_sleep_notice_gives_back_a_kept_desktop_hold` | caught, exit 101 |
| a sleep notice during a capture gives nothing back | `a_sleep_notice_during_a_capture_gives_back_its_hold_and_marks_the_stack` | caught, exit 101 |
| waking does not finish an unfinished release | `a_release_that_did_not_finish_before_the_sleep_is_finished_on_waking` | caught, exit 101 |
| a session end is not held for the release | `a_session_end_waits_for_the_release_no_longer_than_its_time_limit` | caught, exit 101 |
| a hold goes on during a notice | `a_session_end_called_off_lets_holds_go_on_again` | caught, exit 101 |
| the receiver sweeps nothing | `the_receivers_sweep_releases_a_left_hold_and_never_a_living_one` | caught, exit 101 |
| a kept hold made here says nothing of Release now | `a_kept_hold_made_here_says_release_now_is_the_way_to_change_it` | caught, exit 101 |
| the desktop says nothing of what a power cut leaves | `a_kept_desktop_hold_says_what_remains_and_one_taken_by_a_start_says_so` | caught, exit 101 |

**Suites, lint, format** at e1b356aad (Windows, debug, `CARGO_BUILD_JOBS=8`, line-tables debug info,
NASM on `PATH`; "Compiling" or "Checking" seen in each):

| Check | Result |
| --- | --- |
| `cargo test --locked -p strehl-capture` | **296 passed**, exit 0 (round one 281; 15 new) |
| the same, `--no-default-features` | **296 passed**, exit 0 |
| `cargo clippy --locked -p strehl-capture [--no-default-features] --all-targets --no-deps -- -D warnings` | exit 0, both |
| `cargo test --locked -p strehl-ui` | **1891 passed**, 61 ignored, exit 0 (one new) |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0 |
| `cargo fmt -p strehl-capture -p strehl-ui -- --check` | exit 0 |
| `node --check crates/strehl-capture/web/app.js` | exit 0 |

These ran at e1b356aad (fbedcc8e3 plus one test's wait), the machine otherwise running only `rule.py`.
An earlier run of the same suites at fbedcc8e3, beside two WSL builds, `rule.py` and the mutation
runs (32 threads busy), failed three timed tests: two existing ones,
`a_start_during_a_long_stand_is_refused_plainly_and_stop_ends_the_wait` (Stop's wait 4.6 s against 2 s)
and `worker::program_tests::a_lower_bound_age_is_not_held`, and this round's
`a_session_end_called_off_lets_holds_go_on_again` (the hold asked again while its give-back was still
reading the appliance back: refused "being given back now", which is true; the test now allows that for
up to 10 s). Each passed alone (the two hold tests 4 of 4).

**Linux** (WSL Debian x86_64, the Pi's feature set, `git archive` of fbedcc8e3 on WSL's own ext4 disk,
the existing toolchain, nothing installed; the review's script with this lane's folders,
`linux/linux-test.sh` in scratch):

- Serially (`--test-threads=1`) at fbedcc8e3: **296 passed, exit 0**, "Compiling strehl-capture" seen,
  725 s. (At b351fecaa: 296 passed, exit 0, 681 s.)
- In parallel, the whole suite, six runs at fbedcc8e3: each exit 101 with 2 to 8 failures, all in the
  class the linux lane traced to `flock` held across another test's fork (`hold::power_tests`, the
  sweep and start-up sweep tests, `camera_safe_tests`), plus `a_stalled_holder_is_told_truly` in 2 of
  6. The base (60434f181, the review's archive, its own build, 281 tests), six runs: 2 to 8 failures
  each, the same class, `a_stalled_holder_is_told_truly` in 1 of 6. No new test of this round failed in
  any parallel run, nor `a_kept_hold_is_released_when_the_host_dies_or_restarts` (the review: 2 of 3).
  At b351fecaa, the hold tests alone in parallel three times: 3 to 5 failures each, the same class.
- `a_stalled_holder_is_told_truly` alone, ten times: 10 of 10 pass. It is a race in the test (the host
  asks a desktop that comes back to release its unknown hold, `confirm_unknown`, while the test expects
  it still held), present on the base too.

**The Pi payload** changes (the host's code changed: `hold.rs`, `worker.rs`, and the phone page it
serves, `web/app.js`). The deploy's cross-build (`integration/cross-build.sh`, `cargo build --locked -p
strehl-capture --no-default-features --release --bin strehl-capture-headless --bin strehl-sony-ptp
--target aarch64-unknown-linux-gnu`) at fbedcc8e3: exit 0, "Compiling strehl-capture", no warning. The
headless binary is byte-identical to the one built at b351fecaa (the commit between changed only the
desktop agent, which the host binary does not use). The two binaries and their `SHA256SUMS.txt` are in
`C:\strehl-scratch\impl\wt\session-hold\target\pi-payload\`.

| Binary | This round (fbedcc8e3) | Round one (60434f181) | Candidate 8's `c8\pi\` (installed) |
| --- | --- | --- | --- |
| `strehl-capture-headless` | `2a979822d914dceb3dfdb1ed6fdb2909846606085d313ae4f329c8cb3472ba9c` | `0b199ed9...4010` | `bc2bffff...6daf` |
| `strehl-sony-ptp` | `fa00af42953cf4ee024e7fd434154712fb8ab5fa6056ea0b91b316a69b944501` (unchanged) | `fa00af42...4501` | the same |

`deploy-pi.py`, `pi-install.py` and the watchdog units are unchanged.

**The PC-side programs that change** (an install replaces them): the desktop, `Strehl.exe` (the agent
and its notice window, the kept row's words, the Capture client's Start receiver passing its settings);
the receiver, which is the same `Strehl.exe` started as `--capture-receiver` (its start-up sweep); and
the watchdog helper, which is also the same `Strehl.exe` started as `--hold-watchdog` (its code is
unchanged, its binary is the new one). The receiver's start script needs no change. The standalone
`strehl-capture-receiver` gains `--hold-records`. The phone page (`app.js`) is served by the host and
comes with the Pi payload.

### 8.6 Accepted and documented, not fixed

- **Put back by hand and held again by hand during the kept time.** A Start reads the appliance held and
  takes the hold over with no settle (the review's case B, MEASURED there). A read-back says what is,
  not what was; the product cannot tell. The docs say "it reads held" and name this case. Keep the
  appliance's own controls alone between stacks, or press Release now before touching them.
- **Install the PC and the Pi together.** Older desktops (candidates 7, 10, 14) show a kept hold as held
  to its cap ("90 min left"), and do not show a Start's taking of it. The host still releases it at its
  time; the words are not true at every instant.
- **A real sleep and a real shut-down, restart or log-off are not shown.** The notices were delivered
  to the test's own agent and desktop windows by handle; nothing was broadcast and this PC was never put
  to sleep, locked, logged off, restarted or shut down. Whether Windows lets a hidden window's reason
  hold a shut-down while the desktop's own window has answered, and how long a real sleep lets the
  release run before it freezes the process, belong to the owner's acceptance (section 6, after step
  16), on a test desktop.
- **What still leaves the heating held:** the PC losing power; a sleep that freezes the release before
  it got out, until the PC wakes (then it finishes first); a release that fails or hangs at a session
  end, until the PC starts again and the receiver (or Strehl) runs. The kept row and the docs say so and
  say to press Release now before switching off.

### 8.7 The hold rule, processes left, scratch kept

- **`rule.py`** (`experiments/frontier-impl-2026-12-10/hold-state/rule.py --bin <bins-r3> --out
  <scratch>`, 62 runs, the frozen binaries of fbedcc8e3): **62 of 62 pass, exit 0**,
  about 95 minutes beside other work. 60 end with the appliance back as found; `two-pcs-kill`, with and
  without a check, ends held and told, the accepted case. The token and arguments appear only in the
  fixture's own log and the holds settings (searched every run file).
- Every host, agent, desktop, receiver and fixture these runs started was stopped by its script, with
  one exception: a fixture `check` started by the base host (60434f181) in the base run's warm-up
  scenario was still present 1.5 hours later, with no image path shown (it looked suspended), after its
  host had been killed. It was stopped by its id. A guess, not traced: the host was killed between
  starting a program suspended and putting it in its job; that code is the same on the base and here.
  At the end none of this lane's processes was running (`Get-CimInstance Win32_Process`, by image path
  and command line under this lane's scratch). The owner's receiver and window were not touched; no
  test instance read the owner's settings, records or library.
- Scratch kept for the delta review: `C:\strehl-scratch\impl\session-hold\bins-r3` (the frozen debug
  binaries of fbedcc8e3: host, receiver, desktop, agent, fixture; 164 MB) and the small result files
  beside it. The worktree's `target` holds only `pi-payload`. The WSL copy is deleted (its disk image
  does not shrink by itself).

### 8.8 Not done

- A real sleep, shut-down, restart or log-off: not shown (8.6); the owner's acceptance.
- The rig session (section 6, steps 1 to 16): not this lane's.
- The phone page's changed words were checked by `node --check` and by reading, not rendered.
- Parallel runs of the host tests on Linux fail 2 to 8 tests each, on the base as on this branch
  (8.5): the `flock` class, and `a_stalled_holder_is_told_truly` (2 of 6 here, 1 of 6 on the base).
  Not this lane's; serial runs pass in full.

## 9. Round three: the review's two named changes (2026-12-15, night)

Review: "Round 2" in [reviews/session-hold.md](reviews/session-hold.md) on `impl/review-hold2`
(bb221a3b7), verdict "fit after two named changes", with its patch
`reviews/session-hold/round2/round2-fixes.patch`. This lane read the patch as its second reader.
Code: 5039c5f38 on 56fc8e157.

### 9.1 What was built

- **R1, a notice during a release already running: the reviewer's patch as it is** (`hold-desktop.rs`,
  `leave`; `hold-notice.rs`, the shut-down reason). A release the host asked for (the kept time's end,
  a cap, Release now) has already taken its hold out of the agent's list and was marked "not the
  notice's", so a sleep or session end did not wait for it. `leave` now marks every release under way
  as the notice's and takes its time limit from the desktop's holds file, so the notice waits for it
  as for one it starts, and the shut-down reason names it. Read critically: a release that fails is
  put back with `leave` set (round two's `h.leave |= notice_active`), so it is retried and the wake
  finishes it; one that succeeds removes its entry and wakes the wait; a release of a hold the desktop
  did not hold leaves its entry for a moment only. Nothing to change.
- **R2, which records a receiver sweeps: the reviewer's rule, changed in form only**, so that it can be
  tested: `capture_client::receiver_sweep_records(config, settings, default_config,
  default_settings)`, called by `main.rs`. Named `--capture-settings`: their records. Without: the
  default desktop's records only when `--config` resolves to the same file as the default receiver's
  (`%LOCALAPPDATA%\StrehlCaptureReceiver\receiver.json`); otherwise nothing, and the receiver says so in
  its log ("not the default receiver and no --capture-settings: no hold records swept").
- **Words.** The kept row: "...A shut-down waits until it is given back; a sleep starts giving it back
  and, if Windows does not leave it the time, finishes when the PC wakes; a power cut leaves Heating
  held until the PC starts again and Strehl or its receiver runs: press Release now and wait until it
  reads released before you switch off". The phone page says the same in short. `docs/pi-capture.md`
  and `docs/native-capture.md` follow.

### 9.2 The receivers, case by case

The owner's start: `Start receiver automatically.ps1` (read only) runs the executable named in
`native-desktop.json` as `--capture-receiver --config "<receiver folder>\receiver.json"`, the receiver
folder being `%LOCALAPPDATA%\StrehlCaptureReceiver`; the running receiver's command line is exactly
that. It needs no change.

| How a receiver is started | What it sweeps | Evidence |
| --- | --- | --- |
| The owner's start script or shortcut: `--config` the default file | the owner's records, `%LOCALAPPDATA%\Strehl\holds` (as intended) | the rule's unit test; by reading the script and the command line |
| A test's scratch config, no `--capture-settings` (with a real or a scratch `LOCALAPPDATA`) | **nothing** | RECV-A |
| The default config path under a scratch `LOCALAPPDATA` | that scratch folder's records only | RECV-B |
| A copy of the default config at another path | **nothing** | RECV-C |
| `--capture-settings PATH` with any config; the desktop's own Start receiver passes its settings so | the records beside `PATH` | RECV-F |
| `--capture-receiver` with no config | nothing: usage, exit 2 | RECV-D |
| A second receiver while one runs on the same port (the owner's included) | nothing: it exits on the port before its sweep | RECV-E |
| A packaged `Strehl.exe` from a candidate folder with no arguments at all | not a receiver: it opens the desktop, whose own start-up sweep (since C8) reads its Capture settings' records, the owner's unless `--capture-settings` is given; unchanged by this lane (ARGUED from the code). The contract already requires `--capture-settings` for every test desktop | n/a |
| A test or candidate executable started on the owner's own default config with the real `LOCALAPPDATA` while the owner's receiver is stopped | the owner's records: it is then this PC's receiver on the owner's own configuration, pointed at them as explicitly as the installed one; it only releases, and only records whose owner is gone or past its deadline | ARGUED |

Judged tight enough. A stricter rule was considered and not built: the only things that tell the
installed receiver apart are its executable's folder and the owner's own `native-desktop.json`, both
written by the owner's install scripts, not by the product. Tying the sweep to them would make the
product name one install location and stop a portable install elsewhere from sweeping at all, which
is the case this sweep exists for. The last row stays a rule for tests: never start any receiver on the
owner's configuration (the contract's "never the owner's settings").

### 9.3 Evidence (MEASURED)

Branch binaries: frozen debug builds of 5039c5f38 in `C:\strehl-scratch\impl\session-hold\bins-r4`
(67e416e3d after it changes one test's time limit only). "Head" is 56fc8e157 (frozen as `bins-r3`,
fbedcc8e3's binaries; the head's later commit touched a test only).

- **R1, unit test** `a_notice_waits_for_a_release_already_under_way` (a host release of a kept
  desktop hold, its program 3 s; a notice 0.5 s in): on the head **fails**, exit 101 (the query and
  the end held 25 us and 1 us); with the patch passes, in the session suite (25 passed, exit 0).
- **R1, the reviewer's process scenarios** (`reviews/session-hold/attacks2.py`, run read-only):
  session end 0.5 s into a release the host asked for: head, block **0 ms**, the release done 2,498 ms
  after the notice (outlasting the block); branch, `WM_QUERYENDSESSION` held **2,587 ms**, the release
  done 2,494 ms after the notice. Sleep 0.5 s into a Release now: head, the notice held 0 ms; branch,
  **1,502 ms**; released either way, once, host row `by_hand`.
- **R2, the receivers** (`e2e-round2.py --only receiver_cases`; each case its own scratch
  `LOCALAPPDATA` holding a planted left-over record): head **fails** (exit 1: a scratch config and a
  copied config each swept and released the record); branch **passes** (exit 0): scratch config,
  nothing ("not the default receiver and no --capture-settings: no hold records swept"); default config
  under its scratch `LOCALAPPDATA`, released; copied config, nothing; no config, usage, exit 2,
  nothing; `--capture-settings`, its own records released; a second receiver on a busy port, exit 1
  on the port, nothing. No secret in any receiver log. The reviewer's R2 scenario: head swept,
  branch "no hold records swept".
- The rule's unit test
  `capture_client::tests::a_receiver_sweeps_the_default_records_only_as_the_default_receiver`
  passes (default file, the same file by another spelling, scratch, copy, missing, named settings).
- **All eleven round-two-and-three scenarios** on the branch binaries: **11 of 11 pass, exit 0** (sleep
  notice: released 100 ms after it; session end 2,182 ms for a 2,001 ms release; hanging release
  capped at 3,016 ms, the receiver released it 94 ms after its start; wake 80 ms; receiver at start
  88 ms; warm-up 14.7 s taken over, settle 2 ms; switched off 110 ms; Start during a release, full 5,017
  ms; the desktop itself released 117 ms after its notice, its row with the new words; the receiver
  cases). **The lane's nine: 9 of 9, exit 0.**
- **Suites** at 67e416e3d: host tests **297 passed** with default features and 297 with
  `--no-default-features`, exit 0 each, "Compiling strehl-capture" seen; clippy `-D warnings` on the host (both feature sets) and the desktop,
  exit 0; the desktop suite **1892 passed**, 61 ignored, exit 0; `cargo fmt --check` and `node --check
  app.js`, exit 0. These ran with nothing else on the machine. Three earlier runs beside `rule.py`
  and the scenarios failed only timed tests: `the_desktop_releases_a_hold_its_host_no_longer_asks_for`
  (4.6 s against its 4 s bound; it passed 5 of 5 alone, and the review saw the same in round one)
  and once this round's 6 s session-end case, whose time limit is now 20 s (67e416e3d; 3 of 3 alone).
- **Linux** (WSL Debian, nothing installed, `git archive` of 5039c5f38 on its own disk), serially:
  **297 passed, exit 0** ("Compiling strehl-capture", 700 s). The WSL copy is deleted.
- **`rule.py`**: **62 of 62 pass, exit 0** (the frozen binaries of 5039c5f38). 60 end with the
  appliance back as found; `two-pcs-kill`, with and without a check, ends held and told, the accepted
  case. The token and arguments appear only in the fixture's own log and the holds settings.
- Two fixture `check` programs were left suspended by this round's process runs (the warm-up
  scenario's killed host and the lane's `desk-dies` control's killed agent), the open case in 9.4;
  stopped by their ids. Nothing else of this lane was left running.
- **The Pi payload** (the host crate changed: the agent's `leave` and the phone page's words), the
  deploy's cross-build at 5039c5f38, exit 0, "Compiling strehl-capture", no warning:
  `strehl-capture-headless` `06400428a423da1c8984bca313729eccbeb6f33ddf23f009cd1890777691f8c1`
  (round two `2a979822...ba9c`; candidate 8 installed `bc2bffff...6daf`), `strehl-sony-ptp`
  `fa00af42953cf4ee024e7fd434154712fb8ab5fa6056ea0b91b316a69b944501` (unchanged). In
  `target\pi-payload\` with `SHA256SUMS.txt`. The PC-side programs that change are as in 8.5
  (`Strehl.exe` as desktop, receiver and helper).
- Scratch kept for the reviewer: `C:\strehl-scratch\impl\session-hold\bins-r4` (the frozen debug
  binaries of 5039c5f38: host, receiver, desktop, agent, fixture). `bins-r3` is deleted, the
  worktree's `target` holds only `pi-payload`, and the WSL copy is deleted.

### 9.4 Open, not blocking

- **A program left suspended.** On Windows a hold program (`hold`, `release` or `check`) is started
  suspended, then put in its kill-on-close job, then resumed. If its owner (host, desktop agent, helper
  or receiver) is killed in between, the program stays suspended until the next reboot. It cannot leave
  the heating held: a suspended `release` or `check` never runs and the record stays for the next sweep;
  a suspended `hold` never applies, and the sweep releases after its time limit. The cure is to start it
  directly in its job (`PROC_THREAD_ATTRIBUTE_JOB_LIST`). Seen once in round two's base run.
- **A restart forced by Windows Update** does not wait for block reasons; a release longer than a few
  seconds may be cut. The record stays and the receiver releases at the next log-on (ARGUED).
- **The order in which the owner's real desktop windows get a session end**, and whether the main
  window ends the process before the notice window's release is done, is unshown: the test desktop
  launched by `strehl-control.py` has no main window. The owner's shut-down acceptance (section 6) shows
  it.
