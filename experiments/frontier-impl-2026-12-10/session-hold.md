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

## 7. Not done, risks, and questions for the owner

**Not done**
- No rig run (not this lane's). Linux: the host's code was cross-built for the Pi (section 5); its tests were
  not run on Linux. The phone page's change was checked by `node --check` only, not rendered.
- A Start that comes inside the kept time but whose warm-ups (the lamp, the camera) outlast it: the hold
  is released at its time during the warm-ups, and the Start then holds it afresh with the full settle
  (DERIVED from the code; the demo host has no warm-up to show it). On the owner's rig the lamp's warm-up is
  at most 300 s, so a Start up to about 10 minutes after a stack gains the whole settle.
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
   warm-ups? Default built: no (the time counts from the stack's end only).
