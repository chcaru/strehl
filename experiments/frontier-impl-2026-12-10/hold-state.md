# Lane hold-state: case d3 on the rig, a desktop hold whose desktop was killed (2026-12-11)

Worktree `C:\strehl-scratch\impl\wt\hold-state`, branch `impl/hold-state`, from e74f4a401 (the final build). The
rig lane's account is in `rig-day2.md` on `impl/rig-day2`, case d3:
- the desktop was killed with Heating (`on: desktop`) applied;
- its watchdog turned the heater back on 9.6 s later;
- the host and the relaunched desktop went on showing "Heating held until 12:08";
- "release standing" became "could not be released", an alert `dismiss` did not clear;
- only a host restart removed it.

Software only: no rig, no Pi, no owner's install.

## Cause

Two things the host did not handle when the desktop that holds an `on: desktop` hold stops calling.

1. **It kept calling the hold held.** It noticed the loss after 15 s (`desktops_lost`, from the c8a rework). It
   marked a capture's stack and set the hold's `lost` flag, but `lost` was never shown: the state still said
   `held`. A stack started then would believe the heater was off.
2. **It turned a release it could not ask for into a failed release.** `release_one` asked only the desktop
   that had applied the hold, by its agent id. A killed desktop never calls again, and a relaunched desktop has
   a new id. So the release failed ("the desktop that holds it is not connected"), was retried five times, and
   became a standing alert. Retry could never succeed and `dismiss` did not apply, so it stood until a restart.

## What the host can know (the choice)

- When the desktop stops calling, the host cannot know whether the appliance was put back. That desktop's agent
  does put it back on its own: its watchdog helper when the process dies, or the agent 30 s after it loses the
  host (R2 of c8a). The host only knows that the desktop is gone.
- So it says **"state unknown"**. It does not say "released": a network break or a hung desktop would make that
  a lie. It does not say "held" either: that is the defect.
- When a desktop that runs the hold calls again and answers a release (as a relaunched desktop does: it holds no
  record, because its watchdog or start-up sweep put the appliance back and removed it), the host takes that as
  the report and clears what it said.
- It does not claim that the watchdog did it. A desktop answering "released, I hold no record" says only that the
  record is gone on that machine.

## Fix (`crates/strehl-capture/src/hold.rs`, `crates/strehl-ui/src/capture-holds.rs`, `capture-hold-measure.rs`)

- **State.** A held `on: desktop` hold whose desktop was lost is published as `state: "unknown"`, with
  `desktop_lost: true`. The desktop shows "Heating: its desktop was lost, state unknown" instead of "held until".
  Plan rows, standing lines and "Measure this hold" no longer see it as held; a measure ends with that sentence.
- **Release.** `release_one` asks the desktop that holds the hold. Once that desktop is lost, it asks another
  connected desktop that runs the hold (the relaunched one). When none is connected, the result is
  `Freed::Unknown`, not a failure. The hold is then marked released with `ended: "desktop_lost"` (a new journal
  word) and no release time.
- **No retries, and no "could not be released".** Instead there is one standing notice with the new
  `unknown: true` field: "Heating: the desktop that applied it was lost, so its state is unknown. That desktop
  puts it back on its own (its watchdog, or 30 s after losing this host); check it by hand. This clears when a
  desktop that runs Heating reports, or when you dismiss it."
- **Clearing the notice.**
  - The host's clock (`confirm_unknown`, at most every 10 s, in the background) asks any desktop that runs the
    hold, once one is connected again. The notice clears when that desktop answers "released".
  - `dismiss(name)` now also clears an unknown notice. On the desktop the notice is amber and has **Dismiss**
    instead of Retry.
  - A Retry of a start-up alert sweeps the host's records again, and that sweep now keeps unknown notices.
- **A capture.**
  - The stack is marked from the shot after the loss (reason `desktop_lost`, as before).
  - The end journals `hold_released` with `ended: "desktop_lost"`, not `hold_release_failed`, and the run is not
    called shot held.
- **The watchdog path is not touched** (`sweep`, `watchdog_main`, `spawn_watchdog`, `ensure_watchdog*`), so the
  `camera-safe` lane's change merges apart from this one. The only other change in `hold.rs` near that code is
  one line in `sweep_again` (the retry's sweep of the host's records), which keeps unknown notices.

Interfaces (additive):
- state: `active[].state` may be `"unknown"`; `active[].desktop_lost`; `alerts[].unknown`.
- journal: `ended: "desktop_lost"`.
- code: `Ended::DesktopLost`, `View.unknown` on the desktop.

## Evidence

### Failing first, unit level (MEASURED)

Both new host tests were appended to `git archive e74f4a401` in scratch and run there with `cargo test --locked
-p strehl-capture --lib -- hold::tests::a_desktop` ("Compiling" seen). Exit 101, both failed:
- `a_desktop_hold_whose_desktop_died_is_not_shown_held_and_its_notice_clears`: the hold read `"state":"held"`
  after its desktop was gone.
- `a_desktop_killed_during_a_capture_ends_its_hold_as_desktop_lost`: the hold never read unknown.

On this branch both pass.

### Failing first, process level (MEASURED)

`python -I hold-state/e2e-d3.py`:
- c8a's harness: the real `strehl-capture-headless --demo`, with the `hold-desktop-agent` example as the desktop
  and its own watchdog helper, and the hold fixture as the appliance;
- the desktop is killed with TerminateProcess while Heating is applied.

| Scenario | e74f4a401 (built in scratch) | This branch |
| --- | --- | --- |
| Standing (as for a calibration's review) | appliance put back 4.9 s after the kill; host shows `held` 20 s later; leaving Capture leaves it `failing` (retries, then the alert) | appliance put back 4.9 s after; host shows `unknown`; leaving Capture: released, one unknown notice, no "could not be released"; the notice clears when the desktop is relaunched |
| During a capture | host shows `held`; at Stop the journal has `hold_release_failed` ("the desktop that holds it is not connected", retrying) | host shows `unknown`; at Stop the journal has `hold_marked` reason `desktop_lost` from plane 68, `hold_released` with `ended: desktop_lost`, `holds.held: false`; the notice clears when the desktop returns |

The base exits 1; this branch exits 0.

### Neighbours

- **During "Measure this hold".** The measure uses a standing hold, the case above. Its `HoldSeen` now reports
  "its desktop was lost, state unknown" and the measure ends with what it measured. Unit test
  `hold_measure::tests::a_measure_whose_desktop_was_lost_says_its_state_is_unknown`. Not run end to end against
  a desktop.
- **During a capture.** Covered above (unit and process).
- **During the settle wait.** It is the same applied hold and the same code: `desktops_lost`, then the end. It
  is covered by the capture test, which kills the desktop after `begin` and `settled`, before any shot. ARGUED
  for the wait itself: the worker's settle loop does not read hold state.
- **A host-side hold with the host killed.** Unchanged path. c8a's harness on this build, `--only kill_host`:
  released 3.6 s after the kill by the detached helper; the R2 desktop case released at 30.0 s. `--only
  during_hold`: released 4.5 s, with no late apply. `--only kill_desktop`: released 3.7 s. All pass (MEASURED).
  The `kill_host` line listed the record file as still present when it was sampled right after the release; that
  path is not changed here and the release was confirmed by the fixture.

### Tests, lint, format

Build settings: `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables debug info. "Compiling" was seen for
each build. MEASURED:

| Check | Result |
| --- | --- |
| `cargo test --locked -p strehl-capture` | 186 passed, exit 0 (base 184; the 2 new tests) |
| `cargo test --locked -p strehl-capture --no-default-features` | 186 passed, exit 0 |
| `cargo test --locked -p strehl-ui` | 1814 passed, 1 failed, 58 ignored, exit 101 (base 1813; 2 new tests) |
| The failing test, rerun alone 3 times | `frame_trace::tests::a_run_injects_due_events_at_their_targets_and_writes_once` passed each time, exit 0 |
| `cargo clippy --locked -p strehl-capture [--no-default-features] --all-targets --no-deps -- -D warnings` | exit 0, both feature sets |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0 |
| `cargo fmt -p strehl-capture -p strehl-ui -- --check` | exit 0 |

The one desktop failure:
- The test asserts "the scrub is not due yet" in frame timing. It failed under load ([0, 2] against [0, 0]).
- It is not in a file of this lane.
- It is timing-sensitive under the parallel suite. Whether it also fails on the base under load is UNVERIFIED.

New tests:
- host: `a_desktop_hold_whose_desktop_died_is_not_shown_held_and_its_notice_clears` (two ways to clear: the
  desktop returns; dismissed), `a_desktop_killed_during_a_capture_ends_its_hold_as_desktop_lost` (with an
  alive-desktop control);
- desktop: `holds::tests::a_hold_whose_desktop_was_lost_reads_unknown_and_its_notice_is_dismissed` (with a
  failed-release control), `hold_measure::tests::a_measure_whose_desktop_was_lost_says_its_state_is_unknown`.

The process logs are kept in [hold-state/](hold-state/) (`e2e-d3-base.txt`, `e2e-d3-fixed.txt`).

## Not proven

- **Not on the rig.** Not with the real thermostat script, the real desktop window (the agent example stands in),
  or the Pi (Linux not compiled here).
- **A desktop that is only unreachable for a while.** It shows "unknown" while it may still hold the appliance.
  Its agent then releases within 10 s, because the hold is no longer shown held for it. That is c8a's R2
  behaviour, now reached sooner.
- **A second PC whose holds file defines the same name** would answer "released" for a hold it never held. The
  notice would then clear without the first desktop's word. The host cannot tell the two apart (ARGUED).
