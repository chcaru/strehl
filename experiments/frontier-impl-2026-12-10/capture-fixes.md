# Lane capture-fixes (2026-12-11): two defects the rig found on day 2

Worktree `C:\strehl-scratch\impl\wt\capture-fixes`, branch `impl/capture-fixes` from main b488b85cd. Source of the
defects: [rig-day2.md](rig-day2.md), sections "Step 8's `error_correction_off`" and "Defect: with its desktop closed,
a desktop-run hold refuses the capture only after the warm-ups". Scripts and logs: [capture-fixes/](capture-fixes/).

Commits: defect 1 576834044, defect 2 89e561756, this record the commit after them. No new setting. Software only: no
rig, Pi, camera, thermostat or owner install was touched. The only processes started were the demo host of the
end-to-end check (section 2.5), on loopback with a scratch configuration, each stopped by its id, and the builds.

## 1. Defect 1: error correction went off when the desktop's checker was a second late

### 1.1 The mechanism (VERIFIED by reading the code; times MEASURED from the rig's journal)

- The host owes a check for every base group (`Retakes::taken`, `worker.rs`). Its clock starts when the host records
  the group, which for a plane with highlight groups is after those groups.
- It reads the checks once at the start of each plane, without waiting (`due_retakes(.., wait: false)`), and at the
  end of the stack every 150 ms. A check still missing 15 s (`VERDICT_WAIT`) after its group turned error correction
  off for the rest of the run (`collect_verdicts`). Nothing else changed the decision.
- The desktop's checker (`strehl follow`) checks every group, base, highlight and sentinel, one at a time, in the
  order they were taken (`follow-cmd.rs`, the loop over `fresh`).
- The rig's stack (`caps\day2\stack-1797027339439-3769`, `events.jsonl`, times from the first group): plane 1 at
  0.00 s, its highlight groups at 4.08 and 8.10, plane 2 at 15.39, plane 3 at 22.69 (highlights 26.86, 30.73).
  The host's next read after plane 2 was at the start of plane 4, 31.17 s: 15.8 s after plane 2's group. The check
  was not in, so `error_correction_off` was written at 31.17 s.
- Why it was not in (DERIVED from the checker's logged durations in rig-day2.md, 7.26, 2.76, 8.88 and 11.16 s): the
  checker reached plane 2's group only after plane 1's group and its two highlight groups. With RAWs on the PC 1.2 s
  after their group and a 0.5 s relay, plane 2's check arrives at 31.9 s, 16.4 s after its group.
- So the cause is the fixed 15 s from the group, applied to a checker that is working but queued. Nothing told the
  owner: the host's state had no field for it, its per-plane message overwrote nothing, and the end message said
  "Complete" (VERIFIED, `worker.rs` and `session.rs` at b488b85cd). Only the desktop's report of the finished stack
  read the journal event.

### 1.2 The candidates, judged (DERIVED, `capture-fixes/lag-model.py`)

The model replays the rig's pattern (a plane with a two-group ladder and a plain plane every 22.69 s) with the four
logged durations in turn. Output of `python -I lag-model.py 3` and `50`:

| Checker order | Plane 2's check after its group | Worst over 6 planes | Over 100 planes | First plane past 60 s |
| --- | --- | --- | --- | --- |
| In order taken (today) | 16.4 s | 31.1 s | 377.5 s | 14 |
| Base groups first | 16.4 s | 19.5 s | 21.4 s | none |

- **Base groups first, alone, does not cure the rig's case**: plane 2's check still arrives after 16.4 s, because
  the checker was already inside a highlight check when plane 2's RAWs arrived. It does keep base checks bounded
  (about 21 s) under sustained load, since the base checks alone take 18.42 s of every 22.69 s.
- **The clock from when the checker takes the group** needs the checker to report what it has taken. The receiver
  only stores finished verdicts, so this needs a new message from the desktop and a new receiver route: a change to
  three programs, and an older desktop would still fail.
- **Extending the limit while the checker reports progress** needs nothing new from the desktop. Every check the
  checker finishes is relayed to the receiver, highlight and sentinel groups too, and the host can ask for any group
  it took. This is the cure chosen. It cures the rig's case and short stacks. Under load as heavy as the rig's for a
  long stack, the checker falls further behind with every plane (today's order). The host then gives up when the lag
  passes 60 s: at plane 14 in the model, with the reason said. Keeping it on through such a stack also needs base
  groups first in the checker (section 4, a question for the root).

### 1.3 The cure (`crates/strehl-capture/src/worker.rs`)

- **The rule** (`Retakes::late`): a check missing 15 s after its group is still awaited while the PC is seen
  checking this run: a check of any of its groups that the host had not seen before was seen within the last 15 s.
  It is never awaited past 60 s after its group (`VERDICT_BEHIND`). Otherwise error correction goes off as before.
  So the deadline is the later of the group and the newest new check, plus 15 s, at most 60 s.
- **How progress is seen** (`Retakes::read_progress`): only when a check is already past 15 s, the host asks the
  receiver about the run's other groups whose checks it has not seen, oldest first, at most 8, at most once a second.
  `Run::taken` lists every group taken (any tier) for this. A failed request ends the reading; nothing waits on it.
  Checks of owed groups and of awaited highlight reactions count too (`Retakes::checked`).
- **The highlight reactions** (survey N16) use the same rule (`due_reactions`); before, they were let go after 15 s.
- **A dead checker is still given up on.** If it stops, no new check is seen, and the host gives up 15 s after the
  last new check it saw, plus at most one read interval (a plane, or 1 s at the end). It is never later than 60 s
  after the group. In the replay of a checker that stops after plane 1's groups, the host gave up 39.0 rig-seconds
  after plane 2's group (MEASURED, test output below); before the cure it was 15.8 s. The extra time is one
  extension: the host first saw the dead checker's last two checks only when plane 2's check was overdue.
- **The capture never waits on the checker during the planes**, as before: reads between planes do not wait. At the
  end of the stack the host waited for the last checks up to 15 s after their groups; now up to 60 s when the PC is
  seen checking, and the message says so: "Checking the last planes on the PC… · the PC is checking slowly: 2 checks
  to come, waiting at most N s more" (MEASURED in the replay; N in real seconds).
- **With a prompt checker nothing changes**: no check reaches 15 s, so `late` returns at its first line; no other
  group is asked about, no event is written and no message changes. The control test checks the asks (section 1.5).

### 1.4 What the owner is told

| Where | Before | Now |
| --- | --- | --- |
| Host state | nothing | `retakes.off`: `{"plane": 2, "reason": "no check from the PC within 15 s"}` while the capture runs and after it ends, until the next starts; null otherwise |
| End message (phone page and desktop read it) | "Complete · 5 planes / 20 RAWs on PC; metadata saved" | the same, then " · error correction went off at plane 2: no check from the PC within 15 s; bad groups after it were not retaken" |
| Phone page, run line during the capture | "Plane 3 of 5 · focus 56340" | the same, then " · error correction off since plane 2: no check from the PC within 15 s; bad groups are no longer retaken" (not repeated when the end message says it) |
| Desktop, in-flight view, Checks line (and the glance mode's planes mark) | as before, mark from the checks | "Error correction off since plane 2: …; bad groups are no longer retaken · " before the line, mark Warn |
| Desktop, the stack's capture events afterwards | "Error correction switched off for the rest of the capture: …" | unchanged |
| Journal | `error_correction_off` with `ordinal`, `group`, `reason` | the same, and `plane`, `waited_s`; a `check_awaited` event the first time each check is awaited past 15 s |

The phone page's words were run through its own function with node (`capture-fixes/js-off.js`, MEASURED): an older
host and `off: null` leave the line unchanged; `off` set adds the sentence; the end message is not repeated.

### 1.5 Tests (`crates/strehl-capture/src/worker-checker-tests.rs`; the simulated PC camera gains `SlowChecker`)

`SlowChecker` (`backend.rs`, tests only) takes each group at the rig's time from the first and checks every group one
at a time in order, from 1.2 units after its group, for the rig's durations in turn, its verdict relayed 0.5 units
after. One unit is 80 ms; error correction's waits are set to 15 and 60 units for the test's thread only
(`TEST_VERDICT_WAITS`). The stack is the rig's: five planes, a two-group ladder on planes 1, 3 and 5, reactions on.
Plane 4's first group asks for a retake.

- `a_checker_slowed_as_on_the_rig_keeps_error_correction_on`. **Failing first** (MEASURED): run against the code
  before the cure, with only the test hook added, it failed 5 of 5 runs alone (50 ms units then), each with
  `error_correction_off` at ordinal 1, group 4, "no check from the PC within 15 s": the rig's event. The full suite
  then showed the 50 ms margin too thin under parallel load (plane 2's check arrived before the host's ask in one
  run), so the unit became 80 ms; with the old rule put back by a local edit (not committed) it failed 5 of 5 again.
  With the cure it passes 5 of 5 and in every full run: error correction stays on, plane 2's check is awaited at
  15.7 rig-seconds (the rig gave up at 15.8), plane 4 is retaken 25.5 rig-seconds after its group, each check awaited
  past 15 s is journalled once, and the end wait says "the PC is checking slowly".
- `a_checker_that_stops_is_still_given_up_on`: the checker stops after three groups. Error correction goes off once,
  at plane 2, 39.0 rig-seconds after its group (bound: under 75), no retake after it, `retakes.off` is set and the
  end message says "error correction went off at plane 2". Before the cure it failed on the missing state field.
- `a_prompt_checker_is_asked_as_before` (the control): 0.1 units a check. No event, no off, no "checking slowly"
  message, and the host never asks about a ladder's first highlight group, which only the new reading would ask.
- Desktop: `the_checks_line_says_when_error_correction_went_off` (`capture-flight-tests.rs`): `retakes.off` null or
  absent leaves the line exactly as before; set, the line starts with the sentence and its mark is Warn.

## 2. Defect 2: a refusal known at Start came after the warm-ups

### 2.1 The mechanism (VERIFIED by reading the code)

`Command::Start` (`session.rs`) admits a stack on its plan, lens travel and storage, then the worker runs
`capture_program`: the camera's warm-up, the light's, then `Holds::begin`, which asks a connected desktop to run each
`on: desktop` hold. With none, `desktop_call` fails the hold, `on_fail: stop` refuses the capture, and the run ends
"Not started". Everything `begin` needed for that answer was known at Start. The rig waited 12 min 50 s and lit the
lamp first (rig-day2.md).

### 2.2 The cure

- `Holds::admit_start(shutter_s, scheduled)` (`hold.rs`): what `begin` would refuse, judged now, in `begin`'s words
  ("Heating: no desktop that runs this hold is connected; the capture did not start"). For each enabled hold the stack
  takes (`when` over all its shutters), `on_fail: stop`, not standing since a calibration (taken over without its
  desktop or tick): run by a desktop with none connected; `ask` and not ticked (a scheduled stack passes its
  reminder); its earlier release failed and is in an alert, which waits for the owner. Or the holds file cannot be
  read.
- `Session::holds_admit` calls it after the storage admission in `start` and `capture_positions` (bursts; test shots
  and surveys take no holds), and in `queue_retakes` and `queue_pass` after a capture (those woke the camera and
  warmed the light before their holds). A refusal is the command's error: HTTP 409 with the reason, like "Stack needs
  up to … GB". No run folder, no warm-up, no light, nothing switched.
- `schedule::tick` calls it when a scheduled stack is due, before the camera is woken: the job ends `failed` with the
  reason.
- `begin` still decides after the warm-ups: a desktop that leaves during them fails the hold there, as before.
- **A second defect of the same kind, found by reading** (DERIVED, not seen on the rig): ticks of `ask` holds are
  forgotten ten minutes after they are given, and `begin` judged that after the warm-ups. A start ticked and then
  warmed for 13 minutes was refused "was not ticked before the start". Now ticks fresh when a start is admitted are
  kept for that start for up to an hour (`NextStart::admitted`, `TICKS_KEPT_FOR_START`), and shown as ticked. A
  capture started without the admission keeps today's ten minutes.

### 2.3 Every precondition checked after the warm-ups or the settle, and where it is now

| Check | Where it was | Moved to Start? | Why |
| --- | --- | --- | --- |
| A `stop` hold run by a desktop, none connected | `begin` | **yes** | known at Start; the defect |
| The holds file cannot be read | `begin` | **yes** | known at Start; needs the owner |
| A `stop` `ask` hold not ticked | `begin` | **yes**, and ticks kept through the warm-ups | known at Start; see 2.2 |
| A `stop` hold whose earlier release failed, in an alert | `begin` | **yes** | waits for the owner's Retry |
| The same while its release is still being retried | `begin` | no | a retry can succeed during the wait |
| A hold is being tested | `begin` | no | a test ends by itself within its timeout |
| A hold from an earlier capture still applied | `begin` | no | a release in progress ends by itself |
| A host command, outlet or desktop hold that fails when run | `begin` | no | known only by running it |
| The light draws no load | `warm_light`, after the light's wait | no | needs the light on; lighting it at Start would add the camera's warm-up to the lamp's time |
| The approach to the first plane past the lens's end | the approach after the settle | already at Start | `plan.validate`, `within_travel` (sentinels and retakes approach from planes beyond the first: DERIVED, covered) |
| Scheduled stack: camera model, aperture, exposure | after waking the camera | no | needs the camera awake; the holds check moved before the wake |
| Retakes or a pass after the capture: their holds | after waking the camera and the light's wait | **yes** | known at the command |

### 2.4 Tests (demo host)

- `session::a_start_its_desktop_hold_cannot_take_is_refused_before_the_warm_up`: the demo host's session with the
  owner's kind of hold, the camera's warm-up on and asked for. Start is refused with the sentence; no run folder;
  ready, nothing starting. Control: with its desktop connected (`desktop_seen`) the same Start is taken and the
  camera's warm-up begins; stopped there, no hold was applied.
- `schedule::a_scheduled_stack_its_desktop_hold_cannot_take_fails_at_once`: the job ends `failed` with the sentence,
  no run folder, the camera not woken.
- `hold::a_start_is_admitted_on_its_ticks_and_keeps_them_through_the_warm_ups`: not ticked is refused in `begin`'s
  words; a scheduled stack passes; ticks admitted then aged 700 s still hold at `begin`; aged without the admission,
  `begin` refuses as before; ticks already stale are not admitted.
- `hold::a_hold_whose_release_is_failing_is_not_applied_again` gains: once the alert stands, `admit_start` refuses in
  `begin`'s words.
- **Failing first** (MEASURED): with `admit_start` made to answer `None` (a local edit, not committed), the session
  test failed (Start accepted: "called `Result::unwrap_err()` on an `Ok` value") and the schedule test failed (the job
  "stopped" after running into `begin`). With the check both pass.

### 2.5 On the real demo host process (MEASURED)

`capture-fixes/e2e-start.py` starts `strehl-capture-headless --demo` from this worktree's debug build with a scratch
configuration (`--config` in `C:\strehl-scratch\impl\capture-fixes\e2e`, holds file there, loopback only), sends the
commands as the phone page does, and stops the process by its id. Run once, exit 0 (output in
[capture-fixes/results.txt](capture-fixes/results.txt)):

- The host lists the hold with `desktop_connected: false` and its warning.
- Start: **HTTP 409 in 3 ms**, "Heating: no desktop that runs this hold is connected; the capture did not start";
  phase ready, nothing starting, no run folder, the message still "End marked at 60631".
- Control, the hold switched off: Start answers 200 and the host is "Warming the camera · … · about 14 min"; Stop
  ends it "Stopped · 0 planes".
- Host pid 80340 stopped by the script. (A first try exited at once because its scratch configuration named a
  loopback LAN, which the host refuses; nothing ran.)
- Not run: the same script on the base build, to show the old 200. The rig showed it, and the unit tests' red runs
  show it on the demo host's session.

## 3. Interfaces added (all additive)

- Host state: `retakes.off`, `{"plane", "reason"}` or null.
- Journal: `error_correction_off` gains `plane` and `waited_s`; new event `check_awaited` with `ordinal`, `group`,
  `waited_s`, `last_check_s` (seconds since the newest new check) and `for` ("error correction" or "highlight
  reaction").
- `Snapshot::error_correction_off: Option<CorrectionOff>` and `pub struct CorrectionOff { plane, reason }`
  (`worker.rs`).
- `Holds::admit_start(shutter_s, scheduled) -> Option<String>` (`hold.rs`).
- Desktop: `host::Retakes::off`, `host::CorrectionOff`, `HostState::correction_off()`.
- Phone page: `correctionOff(s)`.
- A refused Start, burst, retake or pass now answers 409 for the holds' reasons above, as it did for storage.

## 4. Questions for the root

1. **Base groups first in the checker.** Asked here; the root ruled yes. Built in 115fd191c: section 8.
2. **The 60 s bound** is a choice: long enough for the rig's case (about 24 s at its worst in the replay), short
   enough that the end-of-stack wait stays under a minute. It is a constant, not a setting.

## 5. Commands and results

Environment: `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, `CARGO_PROFILE_DEV_DEBUG` and `CARGO_PROFILE_TEST_DEBUG`
`line-tables-only`, `NASM` set to the installed assembler for the desktop crate. Every cargo command `--locked`, no
`-q`, exit codes captured before any filter, "Compiling" or "Checking" seen for the changed crate (lines in
[capture-fixes/results.txt](capture-fixes/results.txt)). Other lanes' builds ran beside these on the same PC.

| Command | State | Result (MEASURED) |
| --- | --- | --- |
| `cargo test -p strehl-capture --no-default-features` | b488b85cd | exit 0, 214 passed |
| the same | defect 1 (576834044) | exit 0, **217** passed |
| `cargo test -p strehl-capture` | defect 1 | exit 101, 216 passed, 1 failed: `standing_holds_are_kept_taken_over_…` ("A hold from an earlier capture or test is still applied"), a wall-clock wait in a test this lane did not touch; alone exit 0; the suite again exit 0, **217** passed |
| `cargo test -p strehl-ui` | defect 1 | exit 0, **1818** passed (1817 + 1), 58 ignored |
| `cargo test -p strehl-capture --no-default-features` | defect 2 (89e561756) | exit 0, **220** passed |
| `cargo test -p strehl-capture` | defect 2 | exit 0, **220** passed |
| `cargo test -p strehl-ui` | defect 2 | exit 101, 1817 passed, 1 failed: `frame_trace::…a_run_injects_due_events…` ("the scrub is not due yet"), a wall-clock test; alone exit 0; the suite again exit 0, **1818** passed |
| `cargo clippy -p strehl-capture --all-targets --no-deps -- -D warnings`, both configurations | each state | exit 0 each, "Checking strehl-capture" |
| `cargo clippy -p strehl-ui --all-targets --no-deps -- -D warnings` | final | exit 0 |
| `cargo fmt -p strehl-capture -p strehl-ui -- --check` | each state | exit 0 |
| Pi cross-build (`linux/cross-build.sh`, the deploy's command, WSL) | final | exit 0, "Compiling strehl-capture", no warning |
| Linux clippy (`linux/clippy-linux.sh`), aarch64 and x86_64 | final | exit 0 each, "Checking strehl-capture", no warning |
| `node --check web/app.js`; `js-off.js` | final | exit 0; the four cases of section 1.4 |

Counts: 214 + 3 (`checker_tests`) = 217; + 1 session, 1 schedule, 1 hold test = 220 (an existing hold test gained
the alert check). Desktop: + 1 (`the_checks_line_…`); `app-agent-capture-tests.rs` changed, not added (section 6).

The scripts the record cites are in [capture-fixes/](capture-fixes/) with their output in `scripts-output.txt`:
`rig-events.py` (the rig journal's times), `lag-model.py`, `js-off.js`, `e2e-start.py`.

## 6. Changes to behaviour beyond the two defects, and risks

- **A Start whose `stop` `ask` hold is not ticked is now refused at once (409)**, where before a run folder was made
  and the run ended "Not started" after the warm-ups. One desktop test relied on the old order: its final Start of
  `a_hold_measure_is_started_followed_and_stopped_through_the_interface` sent no tick and counted the run folder as
  "Start began". It now ticks the hold first, as the owner does (`app-agent-capture-tests.rs`). ARGUED: the refusal
  was certain either way; only its time changed.
- An older receiver without the verdict store (404) turns error correction off at the first plane, as before; the
  owner is now told so, where before nothing was said.
- Ticks kept for an admitted start: a Start admitted and then not run (the worker refused it for another reason)
  leaves its ticks counting for up to an hour, for the next start. ARGUED rare: the admission is the last check before
  the command is sent.
- The host asks the receiver about more groups only while a check is overdue: at most 8 requests a second at the end
  of a stack, at most 8 a plane during it, each answered from memory on the PC. Not timed (no timings in this round).
- Timing tests: the replay depends on wall-clock sleeps of 80 ms units. Its margin is about 1.1 units (88 ms) for
  the red case; the cure's passes do not depend on it.

## 7. What only the rig can prove

- That a real busy checker's relay and the host's reads behave as the replay does, and the end message and the
  phone page's line read well on the phone (UNVERIFIED on the rig).
- Defect 2 on the rig: the phone page's Start with the desktop closed now answers at once with the reason, before
  the camera's plug is switched on or the warm-up begins (MEASURED on the demo host only).
- That the desktop shows the 409 reason when its own Start is refused (for an unticked `ask` hold, say).

## 8. Base groups first in the checker (the root's ruling; commit 115fd191c)

**What changed.** `strehl follow` (`crates/strehl-cli/src/follow-cmd.rs`, `this_pass`): each pass checks every base
group waiting, in the order taken; with none, only the oldest other group (highlight, sentinel), then it reads the
run again at once, so a base group that arrives is next. A run is finished only when no group is left unchecked
(`if more { continue }` before the finish test): every highlight group is still checked. The host says a long wait
for the highlight reactions' checks at the end of the stack, as it does for base checks.

**Failing first** (MEASURED, `follow_cmd::order_tests`, the rig's load of step 8 sustained over 100 planes, inputs
DERIVED from the rig as in section 1.2, with the real `this_pass`):

| Order | Worst base check after its group | Error correction given up | Worst highlight check | Every check done after the last group |
| --- | --- | --- | --- | --- |
| In order taken (before) | 377.5 s | at plane 14 (a base check 60 s late) | 373.6 s | 377.5 s |
| Base groups first | 21.4 s | never | 716.3 s | 377.5 s |

The longest gap between two checks ending is 11.2 s in both: under 15 s, so the host keeps seeing progress. The
host's replay of the rig's own stack with base groups first (`base_groups_first_on_the_rig_…`): error correction stays
on, plane 4 is retaken, the reactions' checks are awaited 22.8 and 19.0 rig-seconds, and the end message reads
"Checking the last highlight groups on the PC… · the PC is checking slowly: 2 to come, waiting at most N s more".

**Highlight groups under that load.**
- *How late*: they get only the checker's spare time (4.27 s a pair against 11.64 s of their work), so they fall
  behind for the whole stack: up to 716 s in the model. All checks still end 377.5 s after the last group, as before:
  the work is the same, only its order changed.
- *A late highlight check never leads to a retake*: the checker never asks a retake for a non-base group (VERIFIED,
  `follow-cmd.rs` sets `retake` false for them). The host reads one only for its highlight reaction (survey N16),
  awaited up to 60 s while checks keep coming; a reaction not answered by then is given up with a
  `highlight_reaction` journal entry and its reason, and its shorter group is not taken. Recorded only.
- *Nothing is lost if they are not checked before the stack ends*, except those reactions: the checker goes on after
  the stack until every group is checked; the desktop's highlight lines and its offer of passes after the capture
  appear as the checks arrive. The host's end message names planes and RAWs only and claims nothing about checks; the
  checker prints its closing "checked" line only after the last group. No desktop text claims all were checked
  (searched).

**Worst added wait of the 60 s rule:**
- Per plane: none; reads between planes never wait (a hung receiver costs one request timeout of 2 s, as before).
- Per stack: at the end, up to 60 s after the last base group (was 15 s), and up to 60 s after the last reacting
  highlight group; the owner is told from 15 s on, on the phone page and the desktop, with the bound.

**Checks for this commit** (MEASURED; lines in `capture-fixes/results.txt` are from the earlier commits):
- Host tests, no default features: exit 0, 221 passed. Default features: exit 101, 220 passed, 1 failed, the same
  `standing_holds_are_kept_…` wall-clock test as in section 5; run again exit 0, 221 passed.
- `cargo test -p strehl-cli --lib follow_cmd`: exit 0, 2 passed (before the change: exit 101, 2 failed, the
  numbers above); `--lib pixel_shift_cmd`: exit 0, 40 passed, 6 ignored. The whole strehl-cli suite was not run.
- Desktop tests: exit 0, 1818 passed. Clippy `-D warnings`: host both configurations and desktop exit 0.
- Clippy of strehl-cli is not clean at b488b85cd (8 lib findings in `image_out.rs`, `merge_cmd.rs`,
  `focus-step-cmd.rs`; the example `native-cfa-develop` does not compile). None is in `follow-cmd.rs` or
  `follow-order-tests.rs` (VERIFIED, the warnings run). `cargo fmt -p strehl-cli` would rewrite nine files this lane
  did not touch, so it was not applied; `rustfmt --check --edition 2024` on the two changed files: exit 0.
- Pi cross-build and Linux clippy (aarch64, x86_64): exit 0 each, "Compiling" / "Checking strehl-capture".

## 9. After the review (impl/review-capture merged, 7631f5559)

### 9.1 The reviewer's fix f5183c0c7, read as a critic

- **What it does.** The admission judges an `ask` hold's ticks only if they were given within ten minutes
  (`TICKS_FRESH`), and sets or clears the time they are kept for that start at every admission; `begin` still counts
  the kept ticks. Before it, ticks kept for a start stopped in its warm-up admitted a Start forty minutes later.
- **Is ten minutes right?** Yes, for what it now measures: from the tick to the Start. The warm-ups are no longer
  inside it: the camera's (at most `max_wait_min`, which validation holds to 60 min), the light's (at most 300 s),
  are covered by the kept time, and the holds' settle comes after `begin`, which is where the ticks are used, so it
  never needs them. Before the lane the same ten minutes had to cover tick, Start and the warm-ups together.
- **Can a legitimate Start be refused?** Three cases (VERIFIED by reading, the second MEASURED):
  - A tick given more than ten minutes before Start: refused at once. That is the rule before the lane too, which
    refused the same start after its warm-ups.
  - **A real disagreement, now fixed.** After a start stopped in its warm-up, the page kept showing the ticks as
    ticked for up to an hour (`public().confirmed` used `NextStart::valid`, which counts kept ticks), while the next
    Start was refused "not ticked". `Holds::end` now clears the kept time: a start's ticks end with the start.
    `a_stopped_start_gives_its_ticks_back_to_the_ten_minutes` failed before (the page read `["Fan"]` after the end),
    passes after. `TICKS_KEPT_FOR_START` is now two hours, a bound only for a start that never runs.
  - A start paused for more than two hours inside its warm-up loses its ticks and is refused by `begin`, said as
    before the lane (ARGUED rare).
- **View:** the fix is right and needed; with the page fixed I see no legitimate Start it refuses.

### 9.2 Lateness never turns error correction off (the root's ruling)

**How deferred retakes work** (VERIFIED, `worker.rs`): each base group is owed a check (`Retakes::taken`). At the
start of every plane the host collects the checks in (`due_retakes(.., wait: false)`, no waiting); one that asks for
a retake, for a plane with tries left (`o.retakes < r.max`, not a manual retake), is taken there: the lens goes below
the plane by the approach, focuses on the plane's recorded target (`Owed::target`), and a group is taken under the
plane's own number (`retake`), owed a check in turn. After the last plane the host waits for the remaining checks
the same way (`wait: true`).

**"Still useful", in the code now:** a check that asks for a retake is acted on whenever it arrives while the
capture runs, however late, because the retake goes back to the plane's recorded target through the approach and
the stack uses the newest group of a plane. At the end of the stack a check is awaited at most `VERDICT_BEHIND`
(60 s) after its group (`Late::Unanswered`); a plane whose check has not come by then keeps the group it has and is
recorded as not checked in time. The stand's drift between a group and its late retake grows with the delay; that
cost is ARGUED small (alignment takes it), not measured.

**The rule** (`Retakes::late`): within 15 s nothing is read. Past it the run's other groups are asked about (now
however old: the review's first mechanism), and the check is awaited unless the PC has stopped checking: no new
check seen for 60 s while checks were pending, counted from the later of the newest new check and the oldest pending
group (so an idle spell, a long pause, does not count). Only that turns error correction off, with the reason "the PC
stopped checking: no check came for 60 s". Highlight reactions keep their own 60 s bound.

**Bound for a dead checker:** error correction goes off at the first read at least 60 s after the later of the last
new check seen and the oldest pending group. The host reads once a plane and once a second at the end, so at most
60 s plus two read intervals after the last check reached the PC. MEASURED: 67.6 rig-seconds in the rig's stack, 82.9
in the long stack below (bound 60 + 2 x 22.7). Before the review's change it was 15 s, and a working checker could
trip it.

**Failing first, then green** (`worker-checker-tests.rs`; the rig's pattern sustained, base groups first, one rig
second 25 ms):

| Test | Before (MEASURED) | After (MEASURED) |
| --- | --- | --- |
| 100 planes, 5 % more load | off at plane 8, "no check from the PC within 15 s" | on through 100 planes, 63 checks awaited past 15 s |
| 100 planes, 10 % more load | off at plane 10, the same | on through 100 planes, 67 awaited |
| the 10 % stack, checker killed after 60 checks | off at plane 10 while it still worked | off once, 82.9 rig-s after its last check, "stopped checking" |
| 30 planes in the order taken, plane 20 fails | off at plane 14 (60 s behind), plane 20 never retaken | plane 20 retaken 85.0 rig-s after its group; 8 planes at the end not checked in time, error correction not off |

My replay trips earlier than the reviewer's model (plane 8 and 10 against 94 and 20) because both of the review's
mechanisms act there: the 15.4 s ladder plane outlasts the 15 s window, and old highlight groups were not asked.

**What the owner is told:** each plane not checked in time is a `check_unanswered` journal event with its reason, a
"Not checked in time: …" line worth a look on its plane in the desktop's capture events, and the end message ends
" · N planes were not checked in time". A stopped checker is said as before (`retakes.off`, end message, phone page,
desktop Checks line).

### 9.3 A scheduled stack asks its holds again for two minutes (the root's ruling)

`schedule::tick`: a due stack whose holds refuse it (`admit_start`) stays armed and asks again at every tick for up
to `ADMISSION_WAIT_S` (120 s) after its due time, touching nothing (no camera, no plug, no folder); the job's message
says "Waiting up to 2 min for the holds: <reason>". If the holds admit it within that time it starts, even past the
minute a due stack otherwise has; if not, it ends `failed`, "Not started after waiting 2 min for the holds ·
<reason>". The job's stage and message are what the phone page's schedule line and the desktop's schedule panel show
(VERIFIED by the review's reading), so the owner finds it there in the morning, and the desktop shows it when it
returns. A manual Start still refuses at once. Tests: `a_scheduled_stack_waits_two_minutes_for_its_desktop_then_fails`
(armed and waiting at 0, 40, 65 and 119 s, the camera untouched, no folder; failed at 120 s) and
`a_scheduled_stack_starts_when_its_desktop_returns_within_the_wait` (desktop back at 90 s: the stack runs). Before:
the job failed at its due second (the lane's previous test asserted exactly that).

### 9.4 Known costs, stated, not changed

- **The end wait can reach about six minutes.** A last plane retaken to its limit (`max_retakes`, up to 5) waits for
  each try's check, up to 60 s after each group, plus each retake (about 10 s). The state says it throughout: "Checking
  the last planes on the PC… · N checks to come" (the count is new), past 15 s "the PC is checking slowly: N checks
  to come, waiting at most S s more", and during a retake "Plane P of T · retaking: <reason>". The planes never wait.
- **Base groups first loses more highlight reactions under load.** In the review's model at 80 % of the load, 34 of
  50 reactions against 12 of 50 in the order taken (at 90 %, 46 against 38; none lost at 70 % and below). Base frames
  come first because error correction retakes the frame the stack uses for that plane; a reaction is an extra,
  shorter highlight group for a plane whose shortest group was still pinned, and each lost one is journalled with its
  reason. In the order taken, error correction itself was lost (at plane 54 at 80 % load in the review's model).

### 9.5 Checks (MEASURED, at the head of these commits)

| Command | Result |
| --- | --- |
| `cargo test -p strehl-capture --no-default-features` | exit 0, 228 passed (222 after the review + 2 schedule - 1 replaced + 1 ticks + 4 long-stack) |
| `cargo test -p strehl-capture` | exit 101, 227 passed, 1 failed: `standing_holds_are_kept_…`, the wall-clock test of section 5 (third time seen, also before these changes); run again exit 0, 228 passed |
| `cargo test -p strehl-ui` | exit 0, 1819 passed (1818 + `a_plane_not_checked_in_time_is_said_on_its_plane`) |
| clippy `-D warnings`: host both configurations, desktop | exit 0 each (a first run failed on `enum_variant_names`, `Late::TooLate`; renamed `Unanswered`) |
| `cargo fmt -p strehl-capture -p strehl-ui -- --check` | exit 0 |
| Pi cross-build; Linux clippy aarch64 and x86_64 | exit 0 each |
| red runs | the four long-stack and late-verdict tests on the old rule: 4 failed as in 9.2; the ticks test with the clear disabled: failed (`["Fan"]`) |
