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

## Third reading: the review's fix 76ed45c4a (2026-12-11)

`impl/review-day2` was merged into this branch (plain merge, 9a237d621). I read the fix as a critic.

### Questions and answers

- **How does the host know "the desktop that applied it"?**
  - By the id the desktop's agent gives itself, which is random at the agent's start (`Agent::start`). The host
    keeps it on the hold (`Active.desktop`) when that desktop answers "held".
  - The desktop starts the agent once, in its capture client's thread (`capture-client.rs`), and that thread
    lives as long as the Capture workspace's connection. Nothing drops or restarts the connection; there is no
    `connection = None`. ARGUED by reading.
  - So the id **survives** a network break and a host or receiver restart: the receiver is another program and
    does not carry the agent.
  - It **does not survive** a relaunch of the desktop, or a second instance (each has its own agent).
  - So a normal capture cannot end with a false `unknown` from a changed id. It ends `unknown` only when the
    desktop that applied the hold is not calling at the end. MEASURED in the plain case below: no notice.
- **Can a desktop keep a hold the host has given up on?**
  - The agent now keeps a hold while the host lists it as `unknown` for that desktop.
  - **During a capture:** a lost hold is listed until the capture ends. At the end, a desktop that is calling
    again is asked and releases it. If it is still away, the end records `desktop_lost`, drops the hold from the
    list, and the desktop releases it within 10 s of coming back (the hold is no longer wanted). The notice
    stays, and it asks that desktop again when it calls.
  - **A standing hold:**
    - Its `desktop_lost` entry stays listed until the next stand or start.
    - Without a dismiss, the host asks the returning desktop within 10 s and it releases.
    - **With the notice dismissed:** nothing asks that desktop any more. But the host still listed the hold as
      `unknown` for it, so a desktop that came back took it as wanted and kept the appliance in its quiet state
      until its own record deadline, the cap plus four minutes (up to 94 min by default).
    - **That is a defect (found here).**
  - Past the cap: a lost hold's cap gives `Freed::Unknown`, as at the end. The same reasoning holds.
- **A capture with no holds.** Every change is inside the `on: desktop` branches and in the published state of
  active holds, and with no holds there are none. ARGUED by reading the diff. The review's own `nohold.py`
  covers it with the base.

### The defect and its fix (own commit)

- **Failing case** (`hold::tests::a_dismissed_unknown_hold_is_not_listed_as_wanted_by_its_desktop`, MEASURED):
  - stand a desktop hold;
  - the desktop dies;
  - leaving Capture: notice;
  - Dismiss.
  - On 9a237d621 the host still published Heating `state: "unknown"` for `desktop-one`: exit 101.
- **Fix (`hold.rs`).**
  - Dismiss marks such a hold `dismissed`, meaning ended `desktop_lost`, unconfirmed and dismissed.
  - Its published state is then `"dismissed"`: not `unknown`, which a returning desktop takes as wanted, and not
    `released`, which nothing confirmed.
  - The desktop shows "Heating: state unknown, dismissed".
  - The test passes.

### Runs (MEASURED, this branch after the merge and the fix)

- **The plain case** (`hold-state/plain.py`, demo host): a desktop hold through the agent example and a host
  command hold. Each capture ran 20 planes to `complete`. The hold was released with `ended: capture_end`,
  `holds.held: true`, no alert, no `hold_marked`, the appliance `released`, no `unknown`. Exit 0.
- **d3** (`e2e-d3.py`, as amended by the review): standing and capture both pass. The notice stays when the
  relaunched desktop calls, and clears on Dismiss. Exit 0.
- Tests: `cargo test --locked -p strehl-capture` 187 passed and `--no-default-features` 187 passed, exit 0 each
  ("Compiling" seen). `cargo test --locked -p strehl-ui`: 1814 passed, 1 failed, exit 101. The failure is
  `frame_trace::tests::a_run_injects_due_events_at_their_targets_and_writes_once`, the same timing test as
  before, which passed alone 3 of 3. `cargo test ... -p strehl-ui --bin strehl-ui -- hold`: 55 passed. Clippy
  `-D warnings` on strehl-capture (both feature sets) and strehl-ui: exit 0. `cargo fmt --check` on both: exit
  0.

## Rig re-test: the owner could not clear a desktop-lost hold (2026-12-11)

`impl/integration` 696f7c774 was merged first. It already held this branch and the camera-safe lane, so the
merge was a fast-forward.

### What the rig saw (build 696f7c774)

- The heating hold stood (a standing desktop-side hold) and the desktop was killed.
- Its watchdog restored the heater after 7 s, and the host read "unknown" within about 12 s.
- A relaunched desktop did not clear it, as designed.
- From that desktop, Dismiss was refused ("That hold has no reminder to put it back") and Release standing was
  refused ("No hold is kept standing").

### Failing first (MEASURED on 696f7c774, the fix stashed, probes added)

- Host probe: stand, kill the desktop, `dismiss` → the hold still read `"state":"unknown"`, so `dismiss` cleared
  only reminders and notices (exit 101).
- Desktop probe: `shown(Dismiss)` for a standing hold shown "unknown" →
  `Err("That hold has no reminder to put it back")`, the rig's words (exit 101).
- There was no release to offer at all.

### The ruling, as built

- **Release now** (`hold_release_lost`, the control interface's `release_lost`, the phone page's button).
  - The host asks a connected desktop that runs the hold: the relaunched one, or a second instance beside a
    hung one. That desktop runs the hold's release program itself (new agent action `restore`): with its own
    record's token if it holds the hold, else with none. A release is a restore and is safe to run twice.
  - On success the hold reads `released` with `ended: by_hand` and a release time, because that desktop did
    release it. This is not a confirmation of another desktop's release, so the reviewer's rule stands.
  - On failure the notice says the desktop could not run its release and the state is still unknown.
  - With no such desktop connected, the action is refused and not offered.
- **Dismiss** (`hold_dismiss`, now also for a hold whose desktop was lost). It clears the notice and runs
  nothing.
  - A standing hold ends `desktop_lost` and reads `dismissed`: not held, not released.
  - A capture's hold stays the capture's. It reads `unknown` with `dismissed: true`; a desktop that comes back
    still keeps it; and the capture's end does not raise the notice again. So a living capture is not stripped
    of its hold.
  - The words in the hover and the notice say that its real state is not known.
- **What is shown.**
  - The inspector (plan rows when idle, flight rows during a capture) and the phone page list each lost hold
    once: the notice line, then Release now (only when a desktop that runs it is connected) and Dismiss.
  - A dismissed capture hold reads "…state unknown (dismissed)".
  - Buttons are drawn only where `shown`/`refusal` would take them, and the control interface reads the same
    test.
- **Interfaces (additive):**
  - command `hold_release_lost {name}`;
  - capability `hold_release_lost`;
  - state `active[].dismissed`;
  - agent request action `restore`;
  - control button `release_lost`;
  - helper `hold release-lost`.

### Evidence (MEASURED)

- **The rig's sequence with the real desktop** (`hold-state/rig-retest.py`):
  - demo host with a standing `on: desktop` Heating;
  - the agent example killed, and its watchdog restored the fixture;
  - the host read `unknown`;
  - the real desktop (`strehl-ui` headless, `--capture`, Capture settings and holds file in scratch) was launched
    and driven by `scripts/strehl-control.py hold dismiss|release-lost --name Heating`.

  | Case | Control exit | Host after | Release program runs by the desktop | Alerts |
  | --- | --- | --- | --- | --- |
  | dismiss | 0 (applied) | `dismissed`, ended `desktop_lost` | 0 | none |
  | release now | 0 (applied) | `released`, ended `by_hand` | 1 | none |

- **Host tests.**
  - `a_lost_standing_hold_is_released_or_dismissed_from_a_desktop`: both actions, the refusal with no desktop,
    then a new stand applies again.
  - `dismissing_a_lost_hold_during_a_capture_keeps_it_the_captures`: the hold stays the capture's, with no second
    notice; the control raises one.
- **Desktop test** `holds::tests::a_lost_hold_offers_release_now_and_dismiss`: offered when a desktop that runs it
  is connected; Release now not offered without one; neither offered for a held hold.
- **Neighbours.**
  - The plain case (`plain.py`): desktop and host holds released at the capture's end, no notice. Exit 0.
  - d3 (`e2e-d3.py`): exit 0.
  - A second instance beside a hung first: from the host's side this is the relaunched case (another id runs
    the restore). ARGUED, not run with a hung process. If the hung first desktop wakes, it sees the hold no
    longer wanted and releases it again, which is safe by the release's contract.
- **Checks:** `cargo test --locked -p strehl-capture` 213 passed, `--no-default-features` 213 passed (exit 0 each,
  "Compiling" seen); `cargo test --locked -p strehl-ui` 1817 passed, 58 ignored, exit 0; clippy `-D warnings` on
  strehl-capture (both feature sets) and strehl-ui: exit 0; `cargo fmt --check` on both: exit 0; `node --check`
  on the phone page: exit 0.

## Fourth reading: a woken desktop, and "release run" (2026-12-11)

The review broke the ARGUED neighbour above: a hung desktop that woke during the next capture undid the hold
another desktop had applied for it (fix a6453a463, reviewer's `reviews/hold-state/fight.py`). Its third reading
found the same failure when the host had also restarted (fix 9fd29ca44).

### The fail-safe rule, as it now stands

A desktop that wakes releases nothing until it has read the host's state again. It counts as woken when its
loop stalled for 10 s or more (hung, or the PC slept). If it reaches the host, it acts on what that state shows:

- a hold applied by another desktop is dropped without its release being run (superseded by the fifth
  reading below: the record is kept, and its release runs after that hold has ended);
- a hold the host still lists as its own (held, releasing or unknown) is kept;
- a hold no longer listed is released after `unwanted_after` (10 s).

If it cannot reach the host within `lost_after` (30 s from waking), it runs its release with its old token. That
is safe for the house: the appliance is put back, as it would be for a dead host. It is not safe for the picture:
if another desktop has taken the hold over for a capture still running, that capture's appliance is released and
the stack is not marked. The host cannot see it, and no desktop checks the appliance again during a capture.
That is the right side to fail. The desktop cannot tell a dead host from one it merely cannot reach, and an
appliance left off with nobody to put it back is the harm a hold must never cause; a stack wrongly unmarked
costs a re-shoot. If the host restarted while the desktop slept, the takeover is tested before the restart
(9fd29ca44): a hold the restarted host shows applied by another desktop is dropped without a release; any other
hold is released at once, as R2 requires.

### "Release now" reads released only when a check confirms it

A release run with no token, exiting 0, says nothing of the appliance; a script that does nothing without a
token would pass. The desktop now answers the host's `restore` with:

- `released` only when its `check` reads the appliance released after the release program;
- otherwise `release_run`, which the host shows as state `release_run`.

The desktop's capture page and the control interface both use `held_line`, and the phone page uses `holdWord`.
All three read it "Heating: release run, not confirmed".

- **Failing first (MEASURED).**
  - Host test `release_now_reads_released_only_when_a_check_confirms_it`, with the agent's change stashed:
    "checked false: ... state released" (exit 101).
  - Desktop test `a_release_run_without_a_check_does_not_read_released`, before the words were added:
    "Heating" against "Heating: release run, not confirmed" (exit 101).
- **The takeover after a restart (MEASURED).** On a6453a463,
  `a_desktop_does_not_undo_a_hold_another_desktop_took_over` passed without the restart and failed with it ("the
  other desktop's hold was undone"); it passes after 9fd29ca44.
- **Process runs, before and again after the wording change (MEASURED).**
  - `reviews/hold-state/fight.py`: the appliance stayed held through A's waking, 45 s of samples. B released it
    at Stop; A's release (`was=running`) never ran.
  - `plain.py`: exit 0.
  - `rig-retest.py` with the real desktop, after the change only (its holds file has a `check`): exit 0. Dismiss
    read `dismissed`; Release now read `released`, ended `by_hand`, one release run.
- **Checks.**
  - `cargo test --locked -p strehl-capture`: 215 passed, and 215 with `--no-default-features`.
  - `cargo test --locked -p strehl-ui`: 1818 passed, 58 ignored.
  - Each run exited 0 and showed "Compiling".
  - clippy `-D warnings` (both capture feature sets, ui), `cargo fmt --check` and `node --check`: exit 0.
- **Not run.** The restart case at process level (a hung instance, a second instance and a host restart at
  once); it is covered at agent level only.

## Fifth reading: holds come off in reverse order (2026-12-11)

The fifth reading (review f57e2cab0) found the case that matters for a house:

1. Desktop A applied the hold; it hung.
2. Desktop B applied the same hold while A's was still on, so B's token recorded `was=held`.
3. A, seeing the hold taken over, dropped its record, and with it the only token that knew the state from
   before (`was=running`).
4. A program that puts back what it found would leave the heater off after Stop, while the host shows it
   released.

The fixture had ignored tokens, so no test caught it.

### The rule, and its test

After every hold on an appliance has ended, by whatever mix of desktops, takeovers, hangs, kills and
restarts, one of two things is true. Either the appliance is in the state it had before the first of those
holds applied, or the owner is told plainly that it may not be.

The test is `hold-state/rule.py`, run as real processes on the demo host:

- The fixture honours tokens (`<state>.honour-tokens`): `release` puts back the `was=` its token names, and
  with no token it changes nothing.
- The appliance starts `running`.
- A and B are two agents on one folder. Hang means process suspend; kill means TerminateProcess, after
  which A's watchdog puts back its hold.
- Each scenario runs with the desktop's `check` and without one.

The scenarios:

| Scenario | What happens |
| --- | --- |
| plain | One capture through A. |
| release-now | A stands and hangs; Release now through B (no token); a capture; A wakes; Stop. |
| dismiss | A stands and hangs; Dismiss; a capture through B; A wakes mid-capture; Stop. |
| dismiss-kill | As dismiss, but A is killed mid-capture: its watchdog puts back `running` under B's hold. |
| restart | A stands and hangs; the host restarts; a capture through B; A wakes; Stop. |
| restart-kill | As restart, but A is killed mid-capture. |

A scenario passes when the appliance reads `running` 60 s after every hold has ended, or a notice for it
says it "may now be as that earlier hold left it" or "may not be as it was".

### How it is kept

- **Desktop** (`hold-desktop.rs`).
  - A desktop whose hold the host shows applied by another desktop keeps its record, and runs nothing. This
    includes another desktop's `hold` still being asked for (the review's smaller point).
  - It puts its hold back with its own token once that other hold has ended.
  - A host request to release it meanwhile is answered "failed: another desktop holds it now".
  - With the host unreachable for 30 s it still releases, the house before the picture.
  - A release with its own token at a time no other desktop held the hold is remembered. A later
    confirmation request is answered "released" (in order) rather than "watchdog".
  - A hold applied while `check` already reads held (another hold on it) keeps no `check` in its record.
    Its release puts back held, which is right, and is then done rather than failed. Retried, it would put
    the earlier hold's state back again after that hold's own release.
- **Host** (`hold.rs`).
  - It keeps a list of unsettled desktop holds: ones whose own desktop has not reported them put back. A
    hold is unsettled when its desktop was lost, it was dismissed, or Release now ran without a check.
  - It asks that desktop, by its id, until it answers.
  - A hold applied over an unsettled one is remembered by id. When it has ended, the owner gets a notice
    that the appliance may now be as the earlier hold left it, with Release now and Dismiss.
  - The notice clears when the earlier desktop reports it put the appliance back in order. If that desktop
    reports it was put back at a time the host cannot place (its watchdog), the notice is reworded "may not
    be as it was" and stays. Dismissing a "may not be" notice settles it.
  - A checked Release now settles the hold.
  - The applied and unsettled desktop holds are written to `holds-desktop.json` beside the network's order.
    The folder is made if missing. A restarted host reads them back: they show unknown, and a hold applied
    over them is treated as above.

### What a hold program must do to be safe

This also goes in `docs/pi-capture.md` § Optional holds, "Writing a hold program that stays safe".

- `release` with a token puts back exactly what the token says `hold` found, and nothing else, so running
  it twice is harmless.
- `release` with an empty token puts back the normal setting. It must not do nothing: Strehl cannot tell
  "nothing to do" from "put back".
- `hold` writes into its token what it found, even another hold's quiet state.
- Give it a `check` (0 held, 1 released).

The simplest safe program ignores the token and always restores the normal setting (a fixed restore). No
order of releases can leave that one quiet. A timed hold in the appliance itself stays the backstop.

### Evidence

- **Failing first (MEASURED).** `rule.py` ran with binaries built from 1784a0fd1 plus the fixture change only.
  9 of 12 broke the rule: the appliance was left `held` and nobody was told. Those were release-now without
  a check, and dismiss, dismiss-kill, restart and restart-kill both ways. Plain passed both ways, and so did
  release-now with a check: there the Release now failed its check, so the capture kept A's own hold.
- **Unit tests.** Each failed first (MEASURED), against the code before the fix or with the part disabled:
  - `a_desktop_puts_its_hold_back_after_the_desktop_that_took_it_over`, with and without a restart:
    "the record that knows the state before was dropped";
  - `a_hold_over_an_unsettled_one_tells_the_owner_at_its_end`: control, in order and watchdog;
  - `a_restarted_host_still_knows_a_desktop_hold_it_had_applied`: the folder made, and a control;
  - `a_hold_applied_over_a_held_appliance_releases_to_held_without_failing`: without it, `failing`,
    "`check` still reads held after `release`";
  - `a_capture_over_a_dismissed_hold_tells_the_owner_at_its_end`, against the first form of this fix (it
    looked for the hold in `active`, which the capture's end empties): no notice.
- **Process runs found two defects in that first form (MEASURED).**
  - dismiss-kill gave no notice; this is the test above.
  - restart-kill gave no notice: `holds-desktop.json` was never written, because the state folder did not
    exist. `a_restarted_host_still_knows...` now uses a folder not yet made.
  - A capture whose hold a restart's notice refused got "applied over" wording. Only applied holds count now,
    and the restart test checks a refused capture.
- **The rule on the final code (MEASURED).** `rule.py`: 12 of 12 pass, exit 0.
  - The appliance is back to `running` in 10.
  - In dismiss-kill, with and without a check, the appliance is left `held` and the notice says it "may now
    be as that earlier hold left it". A was killed under B's hold, its watchdog put back `running`, and B's
    release then put back what it found.
  - In restart-kill the restart's unknown notice refused B's hold, so nothing was stacked.
- **Neighbours (MEASURED, final binaries).** `plain.py`, `e2e-d3.py` and `reviews/hold-state/fight.py` exit 0.
  In fight, A's release with `was=running` ran after B's at Stop.
- **Checks.**
  - `cargo test --locked -p strehl-capture`: 219 passed, and 219 with `--no-default-features`.
  - `cargo test --locked -p strehl-ui`: 1818 passed, 58 ignored.
  - clippy `-D warnings` on capture (both feature sets) and `cargo fmt --check`: exit 0.
- **Not covered.**
  - A desktop's lease reaches its deadline while another desktop's hold is on: its watchdog then puts back
    out of order. The host tells the owner when that desktop next answers "watchdog", or by the notice that
    stays.
  - Two desktops on different PCs with no `check`: the earlier desktop's id is the only link.

## Rig night 3: a standing hold refused after a lost desktop and a restart (2026-12-12)

What the rig saw on `impl/integration` 64f78fd68 (lane rig-night3's record):

1. A stack's desktop hold, and the desktop closed mid-stack. The closing desktop put the heater back itself.
2. The lost-desktop notice was dismissed, and one ordinary stack passed.
3. Later the next step's standing Heating hold was refused at once, "its earlier release has not succeeded yet".
4. Its program never ran. Retry answered "no failed release", and the refused record stayed listed to its cap.

### Cause (MEASURED at unit level and as processes)

- The lost desktop's hold stayed unsettled (fifth reading) after the Dismiss.
- The ordinary stack's hold was applied over it. At its end that hold raised a notice that the appliance "may
  now be as that earlier hold left it", and `holds-desktop.json` kept the unsettled hold.
- A host restart then showed it again as "this host restarted while a desktop held it".
- Every notice for a hold made `release_pending` true, and `Holds::admit_start` used the same test. So a notice
  that the state is unknown refused the next hold with the words for a failed release.
- Retry only runs failed releases, and there was none. Dismiss did clear the notice, but the refused standing
  record (never applied) stayed listed with a cap.
- The ordinary stack passed because the Dismiss had just cleared the lost-desktop notice.
- With a `check`, nothing was settled either: the host could not tell that the ordinary stack's release had been
  read back released.

### Fix

- Only a release that truly has not succeeded refuses a hold: a failing release, or a failed-release alert,
  which Retry runs.
- A notice that the state is unknown does not refuse. A hold applied over it is told at its end, as before.
- A desktop's release whose `check` read the appliance back answers `released`, `checked`. The host then
  settles the name: no unsettled hold, no unknown-state notice.
- A standing hold refused before anything ran shows no cap, and release-standing clears it.

### `admit_start` and the cap

- `admit_start` (lane capture-fixes) refused on the same test, so a start with "do not start if it fails" was
  refused. It now uses `release_pending`.
- At the cap, nothing is run: the refused record was never applied, and only applied holds are capped. The
  appliance stays as the hold program last left it. The record stays listed until the next capture's start
  drops it, or until release-standing now.

### The owner's way out on 64f78fd68 (MEASURED at unit level on that code)

1. Dismiss the Heating notice on the phone or the desktop, after checking the thermostat is at its normal
   setting. The next start applies the hold.
2. When that stack ends it raises "may now be as that earlier hold left it". Dismiss that once more.
3. After that the hold applies normally. The refused line in the hold list is harmless and goes at the next
   start.

### Evidence (MEASURED)

- `rule.py` night3, as processes: a stack through A, A killed mid-stack, Dismiss from B, an ordinary stack
  through B, a host restart, then a standing hold.
  - On 64f78fd68, with and without a check, it was refused: "its earlier release has not succeeded yet".
  - On the fix both pass. The standing hold applied and the appliance came back `running`.
  - With a check nothing is left to show. Without one, it ends with the notice that the appliance may not be
    as it was.
- Unit tests, each failing first on 64f78fd68:
  - `a_hold_after_a_lost_desktop_and_a_restart_is_applied_not_refused`, with and without `checked`: the
    capture was refused;
  - `a_refused_standing_hold_is_cleared_and_a_failed_release_still_refuses`: the refused record showed a cap.
- `a_restarted_host_still_knows...` now checks the refused-hold guard with no desktop connected; it fails
  with the guard removed.
- `cargo test --locked -p strehl-capture`: 236 passed, and 236 with `--no-default-features`. clippy
  `-D warnings` on both and `cargo fmt --check`: exit 0.

### The whole rule rerun with the current `rule.py` (MEASURED, 2026-12-12)

The suite run quoted above for the fix used a copy of `rule.py` loaded before night3's second start was fixed.
Both runs below use the committed script. The binaries are debug builds of `strehl-capture-headless` and the
`hold-fixture` and `hold-desktop-agent` examples, built from this tree. They run in parallel on the demo host;
the scratch is deleted afterwards.

**On 65028dcc8, all thirteen cases, each with a `check` and without:**

```
python -I experiments/frontier-impl-2026-12-10/hold-state/rule.py --bin <target of 65028dcc8>/debug --out <scratch>
```

| Scenario | Check | Result | Appliance at the end | Told |
| --- | --- | --- | --- | --- |
| plain | no | pass | running | |
| plain | yes | pass | running | |
| release-now | no | pass | running | |
| release-now | yes | pass | running | |
| dismiss | no | pass | running | |
| dismiss | yes | pass | running | |
| dismiss-kill | no | pass | held | "Heating was applied while an earlier hold on it had not been confirmed put back …" |
| dismiss-kill | yes | pass | held | the same |
| restart | no | pass | running | |
| restart | yes | pass | running | |
| restart-kill | no | pass | held | the same |
| restart-kill | yes | pass | held | the same |
| night3 | no | pass | running | the same (no check, so nothing settles it) |
| night3 | yes | pass | running | |

Exit 0. In restart-kill the hold is no longer refused by the restart's notice (the night-3 fix), so B's hold
now goes on over the unsettled one, and the owner is told at its end.

**On 64f78fd68, the thirteenth alone:** the same command with `--only night3` and binaries built from this tree
with `hold.rs` and `hold-desktop.rs` taken from 64f78fd68.

| Scenario | Check | Result | Error |
| --- | --- | --- | --- |
| night3 | no | FAIL | the standing hold was refused: its earlier release has not succeeded yet; Retry it, or release it by hand and Retry |
| night3 | yes | FAIL | the same |

Exit 1.

## Eighth reading: the heater comes back by itself (2026-12-12)

### bf758514f, read as a critic

- **When the mark is set.** At the end of `begin`, for each hold of the capture whose id is in `inner.over`.
  That list holds every hold put on over an unsettled one (`mark_over_last`), including a standing hold the
  capture took over.
  - Refused holds are not in it. Neither is a hold put on by the same desktop that made the earlier hold
    unsettled, since that desktop answers for itself.
  - I found no case where a capture over an unconfirmed state goes unmarked.
- **When it marks too much** (the safe side):
  - A capture begun within one tick (200 ms) of an earlier over-hold's end, before the list drops that
    entry.
  - Since this reading, on one PC the earlier desktop's helper no longer puts the appliance back under the
    capture, so there the mark is conservative.
- **Where the owner sees it.**
  - The journal has `hold_marked` from plane 1, and the stack's `holds` event says `held: false`.
  - The desktop's run events list it. It fell through to "released" there; it now reads "Heating put on over
    an earlier hold not confirmed put back: the stack is not held from plane 1" (`run-events.rs`, with a
    test).
  - The phone page shows no per-stack mark; it shows the end notice.

### The widened gap: the exact sequence (restart-kill; dismiss-kill is the same without the restart)

1. Desktop A applies the standing Heating hold; its token says `was=running`.
2. A hangs (suspended), and the host restarts. In dismiss-kill, the owner dismisses the lost-desktop notice
   instead.
3. Desktop B connects. B is a second desktop on the same PC, so it uses the same records folder and the same
   watchdog helper.
4. A capture applies Heating through B. B's hold finds the appliance held, so its token says `was=held`.
5. A is killed mid-capture. A's watchdog helper, a separate process that stays alive, sees A's owner gone and
   puts back A's token (`running`) under B's hold.
6. At Stop, B's release puts back what it found: held. The heater is left off.

### What brings the appliance back now (MEASURED)

**One PC (one records folder): holds come off newest first.**

- In `sweep_impl`, a record whose owner is gone waits while a newer record of the same hold is on disk.
- B's agent sweeps its folder right after its own release. A's record then comes off: `running`.
- B answers `released`, `checked`, so the host settles the hold and there is no notice.
- Bound:
  - in the same call as B's release;
  - otherwise at the next helper pass, at most 5 s;
  - or at the start of any desktop on that folder.

**Different PCs.**

- A's helper cannot see B's record, so it still puts A's state back under B.
- When the last hold over an unsettled one ends, the host asks a desktop that runs the hold to run its
  `release` once more with an empty token. A program that puts back its normal setting then, as the docs
  require, brings the appliance back.
- With a `check` the hold is then settled and the notice goes. Without one the notice stays and says what was
  run.
- Bound: within a host tick (200 ms) of that hold's end, plus the release program's own time.

### What remains

- **Nothing alive can put it back.** On two PCs, with a program that does nothing without a token
  (`two-pcs-kill`):
  - A's token was spent under B's hold, B's token says `held`, and the run with no token changes nothing.
  - The heater stays as B left it until someone acts. No record remains, so no cap applies.
  - The owner is told:
    - at the top of the phone page ("AN APPLIANCE MAY NOT BE AS IT WAS", with Dismiss);
    - on the desktop's Capture page at its next start (the lost rows, with Release now and Dismiss);
    - after a host restart (`holds-desktop.json`).
- **A PC turned off with records left.** The records stay held until a desktop is started on that folder. It
  sweeps them at start, newest first: after a restart every owner is gone, and the deadline is not needed.
- The thermostat's own timed hold stays the backstop.

### Evidence (MEASURED)

- **Failing first.** `the_sweep_puts_holds_back_newest_first` and
  `after_a_stacked_hold_a_desktop_runs_the_release_again` both fail with `hold.rs` and `hold-desktop.rs` from
  8bbc45830.
- **The rule on 8bbc45830** (65028dcc8 with bf758514f), the kill cases with today's stricter rule: back
  wherever a runner is alive.
  - dismiss-kill, restart-kill and two-pcs-kill-normal fail, with and without a check: left `held`, told.
  - two-pcs-kill passes, being told: nothing can put it back.
- **The whole rule on this change:** `rule.py --bin <this build>/debug --out <scratch>`, all 10 scenarios
  twice. 20 of 20 pass, exit 0.

  | Scenario | No check | Check |
  | --- | --- | --- |
  | plain, release-now, dismiss, restart | running | running |
  | dismiss-kill, restart-kill | running | running |
  | night3, night3n | running, told | running |
  | two-pcs-kill | held, told | held, told |
  | two-pcs-kill-normal | running, told | running |

- **Checks.**
  - `cargo test --locked -p strehl-capture`: 238 passed, and 238 with `--no-default-features`.
  - `cargo test --locked -p strehl-ui`: 1821 passed, 58 ignored.
  - clippy `-D warnings` (capture both ways, ui), `cargo fmt --check` and `node --check`: exit 0.

## Ninth reading: the stacked restore and the open race (2026-12-12)

### f26eb505f, read as a critic

- **Can `restore_idle` be skipped when it should run?** The host skips it while a hold of the same name is on.
  That hold was put on over the same unsettled one, so it is in `over`, and its end runs the restore again.
  New test `a_skipped_idle_restore_runs_when_the_next_hold_ends` (MEASURED):
  - with the next hold on, the hold stays unsettled;
  - when that hold ends, the restore runs and the hold is settled.

  The skip is lost only when the owner dismisses the notice meanwhile, which settles the hold by the owner's
  choice.
- **A defect in the reasoning: a hold being put on is not yet held.** The agent's `restore_idle` looked at
  `held`, and a `hold` still running is not in it. A restore could therefore run beside a `hold` being put on
  and undo it.
  - Fixed: a folder-wide apply mutex (`apply.mutex` in the records folder). It is held while a hold is put
    on, until the hold is in `held`, by `restore_idle`, and by every sweep's undo.
  - The sweep now also checks for a newer record at the moment it undoes, not only at its listing.
  - The same mutex closes a second race: a helper listing the folder just before a newer hold's record was
    written, then undoing the older record while that hold went on.
  - Test `a_sweep_waits_for_a_hold_being_put_on`: with the mutex removed it fails (MEASURED). The sweep
    undid the older record around the new hold.

### The open race, tested

The reviewer's open race: the helper is mid-release when B replies, so two sweeps take the same record.
Each record's lock and the read after the lock let only one of them put it back.

- Test `two_sweeps_at_once_put_a_hold_back_once`: five repeats, one release, the appliance `running`
  (MEASURED).
- If B's sweep loses, B answers without `checked`. The host then runs the no-token restore. Its notice may
  show, but the appliance is already back.

### Two residuals, now in the docs for people who write hold programs

`docs/pi-capture.md`, "Writing a hold program that stays safe".

- **No process alive to run a release** (the PC off or asleep, or the helper killed). The appliance stays
  quiet until Strehl starts again on that PC, whose desktop sweeps the records newest first, or until the
  appliance's own timer ends the hold. The host shows the state as unknown.
- **A fixed-state program sets its fixed state, not what was there before.** Once a `check` reads that as
  released, Strehl says nothing about the difference.

### Runs (MEASURED, this tree after the merge of 08575bfe9)

- `rule.py --bin <this build> --out <scratch>`: 20 of 20 pass, exit 0. The final states are as in the eighth
  reading's table: two-pcs-kill ends held and told; every other case ends running.
- `cargo test --locked -p strehl-capture`: 242 passed, and 242 with `--no-default-features`.
- `cargo test --locked -p strehl-ui`: 1821 passed, 58 ignored.
- clippy `-D warnings` on capture (both feature sets) and `cargo fmt --check`: exit 0.

## Rig, candidate 3: a stand over a lost standing hold ran nothing (2026-12-12)

What the rig saw on `impl/integration` 91344ff1d:

1. Desktop B stood the Heating hold, then B was closed. Its helper put the heater back (Heat 21), and the
   host showed the hold `unknown`, `desktop_lost`.
2. A new desktop C sent `hold_stand`. It was accepted and ran nothing: the heater stayed at Heat 21 and the
   host still read "unknown".
3. Retry answered "no failed release". Only a Dismiss let the stand take.

### Cause

- `stand()` leaves out names that already have a Held record ("not applied twice"), and a lost standing hold
  is still Held.
- The capture's start would have done the same: `adopt()` takes over any standing Held record. So would
  `admit_start`, which counted it as on.

### Behaviour now

- `stand()` and `begin()` first end a lost standing hold of the names asked for as `desktop_lost`. It becomes
  unsettled and its notice is shown: "the desktop that applied it was lost, so its state is unknown".
- Then they put the hold on through a desktop that is there, by the rule for a hold over an unsettled one:
  - its release puts back what it found;
  - a lost desktop still holding it puts back after it;
  - a `check`, or the host's no-token restore, settles it.

  On the rig that is Heat 21 on release, which the hold found.
- `adopt()` and `admit_start` never count a lost standing hold as on.
- If the lost desktop comes back under the same id still holding the hold and is the one asked, its agent
  refuses ("still held on this desktop from before"). The hold then fails loudly by its `on_fail`, and
  admission stops a "do not start" capture. It is never accepted and silent.

### Other paths checked (by reading)

These were checked for a hold "accepted" with nothing run because a record counts as Held:

| Path | What it does with a lost record |
| --- | --- |
| `test()` | refuses while any hold is applied ("test between captures") |
| `release_standing`, capture end | ask the lost desktop, then give "unknown" (`note_unknown`) |
| a stand during a capture | refused ("A capture's holds are applied") |
| the desktop's `hold` with a record still held | refused (R4) |
| "Measure this hold" | goes through `stand()` |

### Evidence (MEASURED)

- `a_stand_or_a_capture_over_a_lost_standing_hold_puts_the_hold_on` (stand, capture).
  - It was committed first, as 7f1e9ca22, and fails on 91344ff1d: the stand never reaches desktop two.
  - It passes on e546d1c92.
- `rule.py` gains `stand-over-lost` and `capture-over-lost`, both as real processes. A is killed; its helper
  puts back `running`; B asks for the hold. It must go on through B, and the end must be `running`.
- **The whole rule on e546d1c92:** 12 scenarios, each with a `check` and without: 24 of 24 pass, exit 0.
  - stand-over-lost and capture-over-lost end `running`; without a check the notice stays until it is settled.
  - The earlier 20 are unchanged.
  - The two new cases were not run on 91344ff1d. Their failing first is the unit test's.
- **Checks.**
  - `cargo test --locked -p strehl-capture`: 243 passed, and 243 with `--no-default-features`.
  - `cargo test --locked -p strehl-ui`: 1823 passed, 58 ignored.
  - clippy `-D warnings` (capture both ways, ui) and `cargo fmt --check`: exit 0.

## Tenth reading: a hold counts as on only on evidence fresh at that moment (2026-12-12)

Three defects came from one shape: the host took a hold record's state for the appliance's state. The last
was the review's window. A stand, or a capture's start, came 0 to 3 s after a standing hold's desktop died,
before the host's 15 s had noticed. The stand ran nothing, and the capture adopted the dead hold and shot
planes 1 to 46 unheld and unmarked.

### The evidence rule

A hold counts as on, so that work is skipped or a capture admitted on it, only on fresh evidence. Either its
holder confirms it within 3 s, or a read-back of the appliance (`check`) reads held. With neither, the hold
is lost. It ends `desktop_lost`, unsettled and with its notice, and is put on again over it (4599ecd6e's
path). The silent desktop is no longer taken as connected until it calls again.

### Where it applies now

| Where | What it does now |
| --- | --- |
| `stand` (a standing hold of the same name) | Confirmed before it is skipped. A capture's or test's held hold is still not applied twice. |
| `begin`, also for retakes and passes after the stack | Each standing hold is confirmed before it is taken over. |
| `admit_start` | No longer counts a standing hold as on. It is admitted like any other, and `begin` confirms it. |

How a hold is confirmed:

- **A desktop hold:** the desktop answers `confirm`, which runs its `check` when its record has one.
- **A host `command` with a `check`:** the check reads held.
- **Other routes:** the host's own record.

Other places checked:

| Place | What happens |
| --- | --- |
| A stand during a capture | Refused ("A capture's holds are applied"). |
| Release-standing while standing holds are still being applied | Was accepted and released nothing, so the hold being applied stayed on (MEASURED in the rule). Now refused. |
| A desktop whose hold went on over an older desktop's lost hold | Refused its own release, "another desktop holds it now", so neither came off (MEASURED in the rule). It now counts only holds listed after its own entry in the host's list, the order they went on. Clocks are not used. |

### A holder that goes silent during a capture

- The host notices after `desktop_fresh` (15 s).
- It marks the stack `desktop_lost` from the first shot after that desktop's last contact, no longer from
  when it noticed.
- The owner reads, in the run's events: "Heating its desktop was lost: the stack is not held from plane N".
  The stack's summary says not shot held.
- The capture goes on, marked, as for a cap or a release by hand. `on_fail` governs only whether a stack
  starts.

### Wording

The desktop's refusal for a hold it still holds names the action that clears it:

- Retry, when its release is failing;
- Dismiss, when it was kept after the host lost this desktop.

### Cost

| Holder | Added to a stand or a capture start |
| --- | --- |
| Alive | About one read of the host's state by the desktop. The example agent reads every 0.5 s; under 1 s measured in `a_confirmed_standing_hold_is_taken_over_quickly`. |
| Dead | The 3 s wait, then the hold is put on through another desktop. MEASURED in the rule: the hold was on again 3.5 s after the kill for a stand asked at once, and 4.2 s for a capture start. |

Both are small against a settle of 120 s.

### Rule cases inside the 15 s

These act 0, 1, 3 and 10 s after the loss, with the desktop's `check`:

- a stand;
- a capture start;
- release-standing;
- the lost desktop coming back (suspended, then resumed while the other desktop holds).

A retake pass is covered at unit level (`begin_followup`, in the window test).

### Evidence, and what was stopped (MEASURED)

- **Failing first.** Each test below failed on the code before its fix, which was committed separately after
  it:
  - `a_stand_or_a_capture_just_after_the_holder_died_puts_the_hold_on` (stand, capture, retakes, at 0, 1 and
    3 s after the death);
  - `a_silent_holder_marks_the_stack_from_its_last_contact`;
  - `release_standing_while_holds_are_applied_is_refused`;
  - `a_hold_over_an_older_lost_one_is_released`.

  `a_confirmed_standing_hold_is_taken_over_quickly` is the control: a living holder is taken over in under 1 s.
- **The rule on 50b3e82c7**, the code before the release-order fix (968995072):
  - stand-window and back-window at 0, 1, 3 and 10 s ended `held`. That is the release-order defect above.
  - capture-window and release-window at 0, 1, 3 and 10 s passed: the hold was on again 4.2 s after the kill
    for a capture asked at once, and 3.5 s for a stand.
- **On 968995072:** the hold tests (82) pass.
- **Stopped.** The whole rule on 968995072 was stopped by the harness for low memory on this PC, after its
  first 20 of 44 runs (all passing). The window and over-lost cases on this code are not run.
- **The host and desktop suites.** Their last complete runs are 247 and 247, and 1823, on 30da1ce84. The
  run on 968995072 was stopped for the same reason.
- **Not restarted,** as the harness requires.

## Eleventh reading: alive is answered at once, the check in its own time (2026-12-12)

The review measured two failures on afb290bbd:

1. A living desktop whose check took 2.8 s was taken as lost at Start. The owner read "no desktop that runs
   this hold is connected" and a desktop-lost notice, and the heater stayed held until Dismiss.
2. With the heater put back by hand while standing, Start was refused with "Dismiss its notice", and no
   notice was shown.

### The rule now

A standing hold counts as on only when its holder answers that it is alive within 3 s, from its own records
with no program run, and then, if it has a `check`, that check does not read released within the check's
own time limit.

- **Dead holder.** No answer in 3 s: the hold is lost, and goes on again through another desktop.
- **Living holder, slow check.** Never lost. A check that cannot tell (it times out, or reads "unknown")
  leaves the record standing.
- **Check reads released** (changed by hand). That desktop releases its record, and the start puts the hold
  on again: apply, settle, capture. Nothing is refused. Between starts nothing re-applies by itself.
- While a start confirms a standing hold, its message reads "Checking that Heating is still held".

### Strings, swept against the state each is shown in

| String | Where it is shown | What it names, and whether that is there |
| --- | --- | --- |
| The agent's refusal for a hold it still holds, not failing (new) | A hold's failure | "Heating is still held on this desktop by an earlier hold; this desktop lets it go once the host no longer lists that hold". Names no button. |
| The same refusal while its release is failing | A hold's failure | "…its release has not succeeded yet: Retry it". The failed-release alert with Retry is shown then. |
| "its earlier release has not succeeded yet; Retry it, or release it by hand and Retry" | A refused hold or start | Only when a failed-release alert exists, which has Retry. |
| The lost-desktop, restarted, stacked and unplaced notices: "dismiss this" or "dismiss it" | Each notice | Each is a notice with Dismiss, on the phone and the desktop. |
| "No desktop that runs Heating is connected; release it by hand and dismiss the notice" | Release now | Release now is offered only on a lost row, which has Dismiss. |
| "Holds are being applied; release them when that is done" | Release-standing while applying | Names no button. |
| "Checking that Heating is still held" (new) | The capture's message during a start | Names no button. |

### Cost of a Start (DERIVED; the agent reads the host's state every 0.5 s)

| Start | Added time |
| --- | --- |
| No standing hold | Nothing |
| Standing hold without a check | One "alive" answer, at most about 0.5 s |
| Standing hold with a check | About 0.5 s more for the "confirm" answer, plus the check's own time |
| Dead holder | 3 s, then the hold is put on through another desktop |

The review measured +0.5 s for a standing Start with an instant check, on the one-step confirmation.

### Evidence (MEASURED)

- **`a_living_holder_with_a_slow_check_is_not_taken_as_lost`.** Real agents reading the host's state every
  0.5 s. The check takes 0.5, 2.0, 2.8 or 5 s, or never answers (cut at its 2 s limit). Each case runs with
  the holder alive (taken over, no notice) and with it dead (found lost, the hold on through desktop two,
  within 5 s).
  - It failed on 2aa653bf4's parent: alive with a 2.8 s check, it was not taken over.
- **`a_standing_hold_changed_by_hand_is_held_again_at_the_start`.**
  - Nothing re-applies in 2 s idle. At Start the hold is on again, with no notice, and it comes off to
    `running`.
  - It failed on the parent.
- **Suites.**
  - `cargo test --locked -p strehl-capture`: 250 passed, and 250 with `--no-default-features`.
  - `cargo test --locked -p strehl-ui`: 1823 passed, 58 ignored.
  - clippy `-D warnings` (capture both ways, ui) and `cargo fmt --check`: exit 0.
- **The rule on 2aa653bf4's code, complete.** 28 scenarios, each with a `check` and without one: 56 runs,
  all passing.
  - The first run (`--check both` as committed then) made 40 runs, because the 16 window cases ran with a
    check only.
  - The 16 window cases were then run without a check (`--check no`): 16 of 16, exit 0.
  - The count I gave earlier ("44") was wrong. It was 40, for that reason. Since 1ff55b973 every case runs
    both ways by default: 56.
  - The window cases act 0, 1, 3 and 10 s after the loss, through the stand, capture, release-standing and
    back cases. In the stand and capture cases the hold was on again 3.6 to 14.3 s after the kill, which is
    the wait plus about 3.5 s.
- No process of mine is left running. The scratch is deleted.

## Twelfth reading: unconfirmed holds, true words, one round trip (2026-12-12)

The review found three open points on 32d3885bb (MEASURED there):

1. A silent check and the heater changed by hand: the Start waited, took the hold over, shot unheld, and the
   journal said held.
2. A holder stalled for more than 3 s: one Start was refused with "no desktop that runs this hold is
   connected", which was false.
3. The agent's refusal named no action.

### What changed

**A check that did not answer.**

- The living holder's record stands: the hold is taken over, and nothing is refused. It is not confirmed:
  - `hold_applied` carries `"confirmed": false`;
  - the stack is marked `unconfirmed` from its first shot, so it is not called held;
  - the hold rows read "Heating held, its check did not answer" (desktop and phone);
  - the desktop's run events read "Heating not confirmed: its check did not answer at the start: the stack
    is not held from plane 1".
- One plain notice: "Heating: its check did not answer when this capture started, so the stack is not called
  held by it. Check Heating by hand." It is a new `info` kind, with Dismiss on the phone and the desktop and
  no Retry or Release now. It refuses nothing.

**A holder that did not answer in time.** The desktop is set aside, and remembered for 2 minutes. A hold that
then finds no desktop says "the desktop that runs this hold did not answer in time; try again" instead of "no
desktop that runs this hold is connected".

**The agent's refusal names what clears it.**

| State | The refusal says |
| --- | --- |
| The host still lists its earlier hold, so it shows that hold as lost, with Dismiss | "Heating is still held on this desktop by an earlier hold, shown as lost: Dismiss it, and this desktop lets it go within about 10 s" |
| The host no longer lists it | "…this desktop lets it go within about 10 s, then try again" |
| Its release is failing | "…: Retry it" |

**One round trip.** "alive" and "confirm" are asked at once, so a quick check costs one read of the host's
state by the desktop, not two.

### Proposed, not built: applying the hold again when the check did not answer

Applying the hold again in that state is cheap and safe only if the hold program's `hold` is idempotent, and
the token contract asks for that: `hold` records what it found, and a second `hold` over its own quiet state
finds it held.

The settle could then be skipped only if nothing changed, and with a check that does not answer the host
cannot know that. Waiting the full settle again is the safe form. It costs one settle, 120 s on the rig, for
each Start in that rare state.

I propose: in that state, release the old record through its desktop and apply afresh, as for a hold changed
by hand, with the full settle. Not built, pending the architect's answer.

### Cost of a Start with a standing hold (MEASURED, unit level)

A real agent reads the host's state every 0.5 s, and the time of `begin()` was taken three times each:

| Standing hold | Time of `begin()` |
| --- | --- |
| No check | 0.02 to 0.39 s |
| Instant check | 0.27 to 0.38 s |
| 0.5 s check | 0.78 to 0.92 s |
| 2.0 s check | 2.26 to 2.41 s |

The review measured +1.1, +1.6 and +3.1 s for a whole Start at 892e2a1fc, against a Start with no standing
hold. Asking both questions at once removes one of the two reads.

### Evidence (MEASURED)

- **Failing first.** On 809baa9c4, the tests before the fix, both failed:
  - `a_hold_whose_check_did_not_answer_is_not_called_held`;
  - `a_stalled_holder_is_told_truly`.

  The desktop test `a_plain_notice_is_dismissed_not_retried` covers the new notice.
- **Suites at b689451d8 / 8602a4573.**
  - `cargo test --locked -p strehl-capture`: 252 passed, and 252 with `--no-default-features`.
  - `cargo test --locked -p strehl-ui`: 1824 passed, 58 ignored.
  - clippy `-D warnings` (capture both ways, ui), `cargo fmt --check` and `node --check`: exit 0.
- **The rule at 8602a4573's code:** `rule.py --bin <this build> --out <scratch>`. Its 28 scenarios run with
  and without a check: 56 of 56 pass, exit 0.
- No process of mine is left running. The scratch is deleted.

## Thirteenth reading: a hold whose check did not answer is held again (2026-12-12)

The architect answered yes to the twelfth reading's proposal. It is built as separate commits on top of
ef3d8a050, whose history is unchanged.

### Behaviour

This applies when a standing hold's holder answers that it is alive, but its check gives no answer within the
check's own limit.

1. The Start says "Heating: its check did not answer; holding it again". This is the capture's message,
   through `Holds::set_progress`, which the worker attaches. The sink holds the worker's state weakly: a
   strong one made a cycle, and a dead host's worker never ended (MEASURED in two camera-safe tests; fixed in
   86a085b68).
2. The holder's desktop releases the old record. If it cannot, the hold is lost, and the new hold goes on over
   it, with its notice.
3. The hold goes on again with its full settle, by its own failure setting:
   - **Applied:** held and confirmed in the ordinary way. The cap and the release at the end are those of a
     hold applied at that Start.
   - **Failed, "do not start":** the Start is refused with the ordinary failed-hold words.
   - **Failed, "go on":** the capture goes on marked as a failed hold, with one plain notice: "Heating: its
     check did not answer when this capture started, and holding it again failed, so the stack is not called
     held by it. Check Heating by hand."

A check that answers "held" changes nothing. A hold without a check is trusted from its holder's record, as
before.

### Evidence (MEASURED)

- **The unit test** `a_hold_whose_check_did_not_answer_is_held_again` covers held again, fails with stop, and
  fails and goes on.
  - It was committed first as d7284c5b1. On ef3d8a050's code it does not build: it uses `set_progress`, which
    the fix adds.
  - It passes on 9ae0ebfdf.
  - The slow-check test now expects a check that never answers to be held again rather than taken over.
- **The rule's silent cases**, with a check, on the demo host. The check limit is 10 s and its check never
  answers. Times are from the Start command.

  | Case | Hold on again | First planes |
  | --- | --- | --- |
  | silent-live: held again through A | 31.8 s | 42.4 s |
  | silent-dead: A killed, held again through B | 22.0 s | 32.5 s |
  | silent-fail: holding again failed | — | went on at 32.3 s, marked, the notice shown, the appliance `running` |

  The time includes the camera's start and the 10 s check limit.

### Merged: the review's 79205455e

- Fix 1, withdrawing `confirm` when `alive` reads released, is taken as it is.
- Fix 2 is resolved against the re-apply block. A "held" answer clears `unconfirmed`. A silence no longer sets
  it, because the hold is held again.
- The review's test `a_standing_hold_confirmed_at_the_start_is_not_marked_unconfirmed` is adapted. A silent
  stand is now held again: its fake desktop answers the release, and the wait looks for the new record.

### The review's four open points on ef3d8a050

1. **Dismiss could leave a failed alert that only Retry cleared.** It was in the product, not only in the
   test.
   - A desktop that still held an earlier hold refused the new one with "failed". The host kept that
     desktop as the holder, counted the hold applied, and at the end asked it to release. Such a release
     could fail into a release alert.
   - The refusal is now "refused". The host counts nothing applied and asks nothing at the end.
   - `a_stalled_holder_is_told_truly` now waits for the desktop to let go instead of sleeping 12 s. It checks
     that only notices remain, and that the desktop still holds its earlier hold until Dismiss.
   - On the code before the fix that branch was not reached in one run: the path is narrow, so this part is
     ARGUED, not shown failing.
2. **"try again" for a dead holder.** The host now notes whether a holder that did not answer still called
   while it was asked.
   - Still calling: "the desktop that runs this hold is connected but did not answer in time; try again".
   - Not calling since: "the desktop that runs this hold did not answer and has not called since; if Strehl
     is still running on it, try again; if not, start it again".
   - New test `a_dead_holder_is_not_told_to_try_again`; it failed on the code before.
3. **The desktop's event line for an unconfirmed take-over** reads "Heating taken over, not confirmed: its
   check did not answer". Test `an_unconfirmed_take_over_is_not_worded_held`.
4. **Buttons per notice.** The desktop keeps each notice's kind (`alert_kinds`) and offers Retry for a
   failed release and Dismiss for a plain notice, even when both are for one hold. The phone lists each
   notice by its own kind. Test `two_notices_for_one_hold_keep_their_own_buttons`.

### Runs at bacb37f30 (MEASURED)

- `cargo test --locked -p strehl-capture`: 255 passed, and 255 with `--no-default-features`.
- `cargo test --locked -p strehl-ui`: 1826 passed, 58 ignored.
- clippy `-D warnings` (capture both ways, ui), `cargo fmt --check` and `node --check`: exit 0.
- The default host suite failed 2 of 252 once before, at 99e98c974: a 4.0 s bound in the unreachable case
  and a checker timing. Both are timing tests, and a rerun passed 252 of 252. The host load was then 15 % on
  the rerun; the first run had the integration lane building.
- `rule.py`, 31 scenarios with and without a check: 62 of 62 pass, exit 0. The silent cases with a check,
  timed from the Start command:

  | Case | Hold on again | First planes |
  | --- | --- | --- |
  | silent-live | 31.7 s | 42.3 s |
  | silent-dead | 22.0 s | 32.8 s |
  | silent-fail | — | went on, marked, the notice shown |

  The check limit is 10 s. Without a check the hold is taken over at once, and the first planes come at
  1.2 s.

## Fifteenth reading: the fourteenth review's open points (2026-12-13)

The review read bb1378353 and found it fit for a later candidate. Its record is at 3249d2adb (merged here),
with scripts `reviews/hold-state/reapply.py` and `slowhold.py`.

1. **A release that fails at a Start** read as a lost desktop.
   - It is now an ordinary failing release: retried, then a notice with Retry, and the hold is not put on
     again over it.
   - The agent counts a host-asked release that failed as failing, so its refusal says Retry.
   - Test `a_release_that_fails_at_the_start_is_an_ordinary_failed_release`; it failed before.
   - The review's `reapply.py relfail` on this head (MEASURED):
     - the Start was refused, "Heating: its earlier release has not succeeded yet; Retry it…";
     - no notice spoke of a lost desktop;
     - the release went through once allowed, and the appliance ended `running`.
2. **The "holding it again failed" notice** speaks of the stack only when the capture goes on, not when the
   Start was refused. The `fails, stop` case asserts it.
3. **A refused Start leaves standing holds as they were.** The test and still-applied refusals are checked
   before standing holds are confirmed, and the re-apply list is cleared at each Start.
   - Test `a_refused_start_leaves_standing_holds_as_they_were`: a hold test is running. It failed on the
     code before.
   - A stand still being applied is now waited for, up to a minute, instead of refusing the Start. Since the
     tenth reading a stand confirms its holds itself, so a Start just after one could be refused. MEASURED:
     `standing_holds_are_kept…` failed once under load.
4. **Dead code removed.** Nothing set `unconfirmed` since the re-apply. Removed with it:
   - the `"confirmed": false` journal entry;
   - the `unconfirmed` mark;
   - its notice;
   - the hold-row and event-line words, on the desktop and the phone;
   - their tests.

   The "go on" failure path marks the stack as a failed hold (reason `failed`) and shows the plain notice; it
   never used `unconfirmed`.
5. **The silent check's limit was waited four times**:
   - the confirmation;
   - the release's check;
   - the check before `hold`;
   - the check after `hold`.

   After a silent confirmation, the release and the hold put on again now run without the check
   (`release_unchecked`, `hold_unchecked`), so the limit is waited once. That one stays: it is how silence is
   found.
   - The unit test asserts `begin()` under 5 s with a 2 s limit.
   - `reapply.py once` (10 s limit): the first shot came 26.0 s after Start, including the camera's start.
     The fixture log has one silent check, then a release and a hold with no check.
7. **Deploy (rig trap).**
   - `pi-install.py` refuses a deploy only for holds that may be on: held, releasing, failing or unknown. A
     released or dismissed record does not block it.
   - The host drops a released standing record 10 minutes after it ended. The screen still shows the release
     for a while; nothing else reads it. Records whose state is unknown are kept, since they carry the lost
     notice.
   - Neither is tested here (ARGUED). The deploy check is three lines, and the 10-minute drop is a `retain`
     in the tick.

### Runs at 39beaadde (MEASURED)

- `cargo test --locked -p strehl-capture`: 257 passed, and 257 with `--no-default-features`.
- `cargo test --locked -p strehl-ui`: 1825 passed, 58 ignored. One test was removed with the dead
  `unconfirmed` code.
- clippy `-D warnings` on capture (both feature sets) and ui, `cargo fmt --check` and `node --check`: exit 0.
- `rule.py`, 31 scenarios with and without a check: 62 of 62 pass, exit 0. This includes the case the review
  owed, `plain` without a check.
- The silent cases with a check (10 s limit), timed from Start:

  | Case | Hold on again | First planes | Before (bb1378353) |
  | --- | --- | --- | --- |
  | silent-live | 11.8 s | 12.4 s | 31.7 s and 42.3 s |
  | silent-fail | — | went on at 12.2 s | — |
  | silent-dead | 21.8 s | 32.4 s | unchanged |

- **What remains in silent-dead.**
  - A dead holder is found in 3 s, and its hold is lost, not silent.
  - The new hold through B is an ordinary `hold`. B's check reads the same fixture, which is slow, so the
    hold waits its limit before and after `hold`.
  - That is the rule's read-back of a fresh hold. It is not cut.

### Point 7 tested (394253e70)

The tests were committed first as 1dbafbe51. On 91f58e80c's code neither builds nor runs: there is no
`holds_on`, no clock-given drop, and no `wanted_for_test`.

**`tools/sony-control/test-pi-install-holds.py`**, offline with `fcntl` stubbed, 4 tests, all pass:

- held, releasing, failing and unknown refuse a deploy;
- released, dismissed and release-run do not;
- an empty or missing list does not;
- only the holds that may be on are named.

**`a_released_standing_record_leaves_the_list_after_ten_minutes`**, with an injected clock:

- kept at 9 min 59 s, gone at 10 min;
- an unknown record and a failing record stay;
- a hold released and then held again is not dropped by the old timer;
- the screen lists the rest, and `wanted()` never reads a released record as wanted, before or after;
- the hold held again is wanted.

The drop now happens at 10 minutes; before it took more than 10 minutes.

**Runs (MEASURED).**

- `cargo test --locked -p strehl-capture`: 258 passed, and 258 with `--no-default-features`.
- clippy and fmt clean.
- `test-pi-install-holds.py` and `test-sony-control.py`: OK.
- The desktop and `rule.py` code paths are unchanged since 39beaadde: 1825 tests and 62/62 there.

## Sixteenth reading: after the review's 2f8951cea (2026-12-13)

**a. The review's fix.** 2f8951cea is taken unchanged, by merging `impl/review-day2` at 542854f66: a
fast-forward, since 542854f66 merged 20d07c5a3.

- The held-again bound was tightened to 7 s, as suggested. It held for 30 of 30 runs beside a second full
  suite (MEASURED).
- Under a full suite's own load it took 8.0 s and failed, so the bound is now 10 s. That still tells the two
  waits of the 2 s limit (about 6 s) from the old four (over 11 s).

**b. A hold whose check could not say** (outcome "unknown") reads so everywhere:

- the hold row, on the desktop and the phone: "Heating: its check could not say whether it held", not "held
  until";
- one plain notice (Dismiss) when a capture goes on with it: "Heating: its check could not say whether it
  held when this capture started, so the stack is not called held by it. Check Heating by hand.";
- the event line is a Look, not a Note;
- the journal and the run summary are as before: outcome "unknown", `held: false`.

Its release still runs at the end.

**c. The unchecked release is a "release run".** After a silent check the agent releases without the check.
It now answers `release_run`, not `released`, and does not count the release as in order. The host keeps
that hold unsettled for any later hold of the name, its own desktop's too, and does not ask that desktop. The
hold put on again is put on over it, and the owner is told at its end.

The same test found a second fault. "checked" was sent whenever the record had a check, even when the check
could not say, so a release that did nothing settled the hold. It is now sent only when the check read
released (`undo_read`).

The end notice no longer says "(its desktop was lost)"; it fits every case.

**Evidence.**

- **Failing first.** On 542854f66, before the fixes, both failed:
  - `a_hold_whose_check_could_not_say_reads_unknown`;
  - `an_unchecked_release_that_did_nothing_is_told`, the broken release: it exits 0 and switches nothing.
    The appliance is left held, and the notice "may now be as that earlier hold left it" now comes.

  The desktop tests `a_hold_whose_check_could_not_say_reads_so` and
  `a_hold_whose_check_could_not_say_is_looked_at` cover the row and the event line.
- **The held-again test.** It now expects the hold put on again with its check silent throughout to be
  outcome "unknown" and marked, with a notice.
- **A build defect.** 60c4a6c01 did not build the desktop: it added a second `outcome` field to the row.
  53d73b912 uses the existing one.

**d. The three open points from the review's final reading of 20d07c5a3.**

1. **A start that cannot begin no longer faults the worker.** This covers a start whose minute's wait for a
   stand runs out, and a start that meets a hold still on or coming off (an earlier capture's hold, or a failed
   stand still being released). Before, it was an error, and the owner had to reconnect. It is now a refusal
   in plain words, and the next start works once the holds are on:
   - "A stand is still being applied: its holds are going on; start again when they are on";
   - "A hold from an earlier capture or test is still applied or coming off; start again when it has come
     off".
2. **Stop ends the wait for a stand at once.** The message is "Stopped while a stand's holds were still going
   on; nothing was started". This applies to the capture's start only; a follow-up pass still waits up to a
   minute.
3. **The deploy is refused while a stand is being applied.** The host's state says `applying`, and
   `pi-install.py` refuses then as for an applied hold.

Commits: 0e0295909 (tests, written first), 732a36a04 (d1 and d2) and 0eb8f937c (d3).

**The settle is not part of "a stand being applied"** (ARGUED, from the code):

- `apply_standing` clears `standing_applying` as soon as each hold has been run and checked. That takes
  seconds, and at most the hold's timeout (default 20 s) per command.
- It records `settle_until = held_at + settle_s`, and nothing waits on it there.
- A start two minutes after a stand with a 15-minute settle therefore does not wait at the stand, and meets
  no 60 s limit. `begin` confirms the standing hold (alive and check) and adopts it.
- `begun.settle` is then the settle left, about 13 minutes. The worker's `settle_holds` waits it out under
  "Holding Heating · settling 780 s before the first exposure", with Pause and Stop honoured.

The 60 s limit is met only when applying the stand itself takes over a minute: a slow hold or check, or a
stand of several holds.

**Checks at 0eb8f937c** (MEASURED; demo host and scratch settings):

| Check | Result |
| --- | --- |
| Host tests, default features | 264/264 |
| Host tests, `--no-default-features` | 264/264 |
| Desktop tests | 1827 passed, 58 ignored |
| clippy: capture (both feature sets) and ui | clean |
| `cargo fmt --check`, `node --check` | clean |
| `test-pi-install-holds.py` | OK |
| `rule.py` | 62/62 |

Start times (MEASURED):

| Case | Time |
| --- | --- |
| Silent once (`reapply.py`, case `once`) | first shot 11.8 s; ends "held", with no notice |
| Silent throughout, live holder (`rule.py`, with check) | held again 11.7 s; first planes 22.3 s; two notices: "could not say", and put on over an unsettled hold |
| Silent throughout, dead holder | held again 21.9 s; first planes 32.5 s |
| Silent fail | went on after 12.3 s |

## Seventeenth reading: the review of b14a5c479 (2026-12-13)

**1. A check silent only once** (MEASURED with the reviewer's `reapply.py`, case `once`). The hold was put on
again and its check confirmed it held. But the release run without its check (fix c) stayed unsettled, so the
stack was marked from plane 1, with no notice.

The fix: when a hold put on again has its check read it held, that release counts as settled (`settle_release_run`).
- The hold reads held, the stack is not marked, and nothing is said.
- The stand's path does the same.
- With the check silent throughout, nothing changes: the stack is marked and the owner is told.

Test: `a_hold_whose_check_was_silent_once_reads_held_and_is_not_marked` (8844c0ca2). It failed on b14a5c479 at
`!hold_marked` and passes at 576b37ee2.

The fixture's `<state>.check-once` makes the next check silent (30 s). `reapply.py once` at 576b37ee2 (MEASURED):
- first shot 12.25 s;
- journal: `hold_applied` "held", no `hold_marked`, and `holds` `held: true`;
- no notices; the appliance was restored to running.

**2. The held-again test counts check runs, not time.** The fixture now appends one line to `<state>.checks` for
each check run. The test asserts exactly two runs during `begin`: the confirm, and the check after the hold.

The old behaviour ran it four times: confirm, the release's check, and the checks before and after the hold. So
the test fails on that behaviour whatever the load (ARGUED from the code paths; the old code was not rebuilt to
show it). A time bound could not catch it: the old four waits took 9.2 s under load.

**Seen, left (not in scope).** A check silent once, together with a broken release (exits 0, switches nothing),
is a double fault:
- the hold put on again finds the appliance still held, and records "was held";
- its check confirms held, so with point 1 the release run is settled and nothing is said;
- at the end its release restores "held", so the appliance is left off, silently.

A fix would need the release's own check to run after the unchecked release, which costs one more wait of the
check's limit.

**Checks at 576b37ee2** (MEASURED; demo host and scratch settings; the integration lane was building at the
same time):

| Check | Result |
| --- | --- |
| Host tests, default features | 265/265 |
| Host tests, `--no-default-features` | 265/265 |
| Desktop tests | 1827 passed, 58 ignored |
| clippy: capture (both feature sets) | clean |
| `cargo fmt --check` | clean |
| `rule.py` | 62/62 |

Silent cases in `rule.py`, with check:

| Case | Times |
| --- | --- |
| Silent throughout, live holder | held again 11.7 s; first planes 22.3 s |
| Silent throughout, dead holder | held again 22.3 s; first planes 33.0 s |
| Silent fail | went on after 12.4 s |

## Eighteenth reading: the double fault, decided by a test (2026-12-13)

**The question.** A check silent once, together with a release that exits 0 and switches nothing. Is the
appliance left held at the end with nothing said?

**The test:** `a_silent_check_once_and_a_release_that_did_nothing_are_told_at_the_end`. It ran against the code
at 576b37ee2 and passes, with no code changed (MEASURED). It covers a release broken once (the noop is removed
after the start) and a release broken throughout. In both cases the owner is told.

What happens, from the fixture log:

1. The stand: `hold was=running`.
2. The start's confirm check is silent; the unchecked release does nothing.
3. The hold is put on again: `hold was=held`. Its check reads held, so the hold reads held and the stack is not
   marked.
4. At the end the release puts back "held" (broken once) or does nothing (throughout). Its check then reads
   held.

Journal: `hold_released` has `"outcome":"held"`, `"release_failure":"`check` still reads held after
`release`"`, `"retrying":true` and `"released_at_unix_ms":null`.

The row reads failing with that reason, and the host retries it. The appliance is left held, but not silently.

So the review's reading holds: the check after the end release catches it. The "left alone" case in the
seventeenth reading is not a silent fault; there is no fix and no extra wait.

**A release that sets a fixed state** (like the owner's, which sets Heat 21 rather than putting back a recorded
state). ARGUED from the code: in step 4 the release ignores the token's "was=held" and sets 21. Its check reads
released, so the heater is back on, and the end is in order.

Only a release broken throughout leaves the heater off, and then the check reads held, so the row reads failing
as above.

**Checks at dad1ba9c9** (MEASURED; other lanes were running on the host at the time):

| Check | Result |
| --- | --- |
| Host tests, default features | 265/266, twice |
| Host tests, `--no-default-features` | 265/266 |
| Desktop tests | 1827 passed, 58 ignored |
| clippy: capture (both feature sets) | clean |
| `cargo fmt --check` | clean |

`rule.py` was not re-run: hold.rs and the fixture are unchanged since 576b37ee2, where it passed 62/62.

**Seen, left.** The one failure in each host run is the timing bound of
`the_desktop_releases_a_hold_its_host_no_longer_asks_for` (case "unreachable", limit 4 s):
- under the full suite it took 4.21 s, 4.31 s and 5.12 s;
- with the new test skipped it still took 4.16 s;
- alone it passes.

So it is load on the host, not this change: the code it tests is unchanged since 576b37ee2, where both suites
passed. It needs a count or a wider bound, but that is out of scope here.
