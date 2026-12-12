# Review of lane capture-fixes (2026-12-11)

Reviewer: independent; I wrote none of the lane. Worktree `C:\strehl-scratch\impl\wt\review-capture`, branch
`impl/review-capture`, from the lane's head 1fd694554 (on main b488b85cd). Read: the lane's record, the rig's account
(`impl/rig-day2`, rig-day2.md, "Step 8's `error_correction_off`" and "Defect: with its desktop closed ..."), and the
diff `b488b85cd..1fd694554` of `worker.rs`, `hold.rs`, `session.rs`, `schedule.rs`, `follow-cmd.rs`. My scripts and
their output are in [capture-fixes/](capture-fixes/). Software only: the demo host, its configuration and holds file
in my scratch (the lane's `e2e-start.py` writes both there and passes them by `--config`; no instance read the
owner's settings). No rig, Pi, installed desktop or receiver.

## Verdict

**ACCEPT WITH FIXES.** Both defects are cured as the rig described them, and the change does nothing new with no
holds and a prompt checker. I fixed one defect in the tick change (f5183c0c7; a test failed first; it needs another
reader). Three findings go to the root: two weaknesses of the 60 s rule under sustained load, and a scheduled
stack that now fails on a desktop heartbeat gap at the due moment. Base groups first costs highlight reactions under
load; that is a trade-off for the root to know, not a defect.

## The fix I made

| Commit | What | Control |
| --- | --- | --- |
| f5183c0c7 | **Ticks kept for one start admitted a later one.** `admit_start` judged the ask holds' ticks with `NextStart::valid`, which also counts ticks kept for an earlier admitted start (`TICKS_KEPT_FOR_START`, an hour). The ordinary case: tick "Heating off?", Start (admitted), Stop during the camera's warm-up (`begin` never runs, so the ticks are never used up); forty minutes later, with no new tick, Start is admitted on the old tick and `begin` applies the holds on it. Before the lane, ticks older than ten minutes never counted. Now the admission reads ticks given within ten minutes (`TICKS_FRESH`) and sets the kept time anew each time (clears it when the ticks are stale); `begin` still counts the kept ticks for the start just admitted. `hold.rs` `admit_start`. | `ticks_kept_for_a_start_do_not_admit_a_later_one` failed before (`left: None`, the stale Start admitted), passes after; the lane's `a_start_is_admitted_on_its_ticks_and_keeps_them_through_the_warm_ups` still passes. Host suite 222 passed in both configurations; clippy both configurations and fmt clean. |

## Findings for the root

1. **The progress rule misses a working checker's progress in two ways (DERIVED, `capture-fixes/host-rule-sim.py`).**
   The lane judged base first against the 60 s bound only (its order test gives up at "a base check 60 s late");
   I applied the host's actual rule (`Retakes::late`, `read_progress`) to the lane's own checker model.
   - *Old highlight groups are not asked about.* `read_progress` asks only groups taken under 60 s ago. Base first
     makes highlight checks run hundreds of seconds late under load, so the checks the checker finishes between
     base checks are of groups the host never asks about. At 5 % more load than the lane's model (scale 1.05),
     error correction goes off at plane 94 with "no check from the PC within 15 s" while the checker is working
     and base checks are 22.7 s late. Removing the 60 s condition from the asks (a one-line change; still at most 8
     asks a reading, once a second) keeps it on through 100 planes at that load.
   - *Progress is timed when the host reads, not when the check finished.* The host reads once a plane. A plane
     with a ladder lasts 15.4 s on the rig, longer than the 15 s window, so a late base check is awaited only if a
     new check arrived since the previous read. At 10 % more load (base checks alone 89 % of the capture time,
     which base first still keeps bounded) error correction goes off at plane 20, the last new check 15.4 s before.
     With longer planes (longer shutters, four-shot ladders) this starts at lighter load. A remedy: count a new check
     seen at this read or the previous one, or widen the window to the interval since the previous read. The
     receiver does not keep finish times, so this is the host's to judge.
   Neither affects the rig's short case: the replay of the rig's stack stays on (the lane's test, which passes here).
2. **A scheduled stack now fails on the desktop's state at the due moment.** `schedule::tick` calls `admit_start`
   before waking the camera. A desktop-run hold whose desktop is not seen as connected at that instant (no heartbeat
   for `desktop_fresh`, 15 s: a network blip, a PC waking from sleep, the desktop restarting) fails the night's stack
   outright. Before, the camera's warm-up (up to 20 min) gave the desktop that long to come back, and `begin`
   decided after it. For a Start pressed by hand the earlier answer is better (the owner sees the 409 and can
   retry); for a schedule it trades a 13-minute wasted warm-up for a lost night. Options: let a schedule wait a
   few minutes for the desktop before failing, or keep the early check for manual starts only. The failure is said
   where the owner looks: the job ends `failed` with the reason, shown on the phone page's schedule line and the
   desktop's schedule panel (`capture-schedule.rs` shows the job's message) (VERIFIED by reading).
3. **The end-of-stack wait can be longer than the record says.** Per plane the rule adds no wait: reads between
   planes never wait (VERIFIED, `due_retakes(.., false)` at `worker.rs` 2791). At the end it waits up to 60 s after
   the last base group (was 15 s) and up to 60 s after the last reacting highlight group. Each retake taken at the
   end is a new group with its own 60 s, so the last plane retaken to its limit (`max_retakes`, up to 5) can add up
   to six such windows: about 6 min instead of 1.5 (DERIVED from the code; not run). The owner is told from 15 s on,
   with the bound of the current wait, not the whole.

## The root's questions

### The 60 s rule

- **Worst added wait:** none per plane; at the end as finding 3. A hung receiver costs one 2 s request timeout a
  read, as before (a failed ask ends the reading).
- **A checker alive but hopelessly behind cannot hold a capture up plane after plane**: the planes never wait on it.
  It turns error correction off at most 60 s after a group, said in `retakes.off`, the end message, the phone
  page's run line and the desktop's Checks line.
- **The rail moves on** while a check is awaited; a retake is taken later at its plane's recorded target with the
  approach the retakes use (`Owed::target`), so the position is right. What changes is time: a retake may now come
  up to 60 s (was 15 s) after the group it replaces, so the stand's slow drift between them is larger; alignment
  absorbs it, but it is not the "retake while the lens is still near" the code comments describe (ARGUED).

### Base groups first

- **Every group is still checked before the run finishes** (VERIFIED by reading `follow-cmd.rs`: `if more
  { continue }` before the finish test; each pass checks at least one group and records it, so there is no busy
  loop; verdicts are written and flushed per group, so the desktop's relay is not delayed).
- **A highlight group is never retaken**, so lateness costs no retake. **It does cost highlight reactions** (survey
  N16: a shorter group where the shortest is still pinned), which give up after 60 s. In the lane's model
  (`capture-fixes/react-lag.py`, DERIVED): at 80 % of its load the old order lost 12 of 50 reactions and base first
  34; at 90 %, 38 against 46. Under light load (70 % and below) neither loses any. The old order caught more
  reactions, at the price of error correction (which it lost at plane 54 even at 80 % load, by finding 1's second
  mechanism). Each lost reaction is journalled with its reason; none is said to the owner.
- **The end message tells the truth**: it names planes and RAWs, and now error correction's end; it claims nothing
  about checks. The checker's closing "checked" line comes after the last group.

### The model

The durations (7.26, 2.76, 8.88, 11.16 s) are the rig's own, logged on 2026-12-11 while three software lanes were
rendering; on the same rig in step 4, unloaded, the checker kept up. "377.5 s late at plane 14" sustains that load
for 100 planes: 25.1 s of checking per 22.7 s of capture, 10 % over capacity. That is a fair picture of a long stack
taken while this PC renders (several hours of renders tonight), a stress case rather than contrived. A game is
UNVERIFIED: a GPU-bound game may leave the CPU checks less slowed. The rig log implies only that the short stack
failed by about 1 s; the long-stack behaviour is DERIVED. My sweep (scale 0.8 to 1.1) shows where each order breaks.

### `admit_start`

- **Too early:** for a desktop about to connect, see finding 2 (manual Start: fine; schedule: a regression). A hold
  whose earlier release failed is refused only once it is in an alert (retries exhausted, waiting for the owner); a
  release still being retried is left to `begin`, rightly. An unticked ask hold: a scheduled stack passes its
  reminder, as before. A standing hold from a calibration is excluded (taken over). The holds file unreadable:
  `begin` refused the same, later. With no holds file nothing is refused (`HoldFile::load` reads a missing file as
  empty).
- **Demo host (MEASURED):** the lane's `e2e-start.py` on this branch's build (with my fix): Start with the
  desktop-run `Heating` and no desktop answered **409 in 0.026 s** with the reason, phase ready, no run folder; with
  the hold off, Start was taken and the camera's warm-up began; stopped. Host pid 70376 stopped by the script; no
  process of mine left.

### The ticks

Before: ticks counted ten minutes from when they were given, judged by `begin` after the warm-ups, so a start ticked
and then warmed for 13 minutes was refused "was not ticked" (a real bug, as the lane says). Now: ticks fresh at the
admission count for that start for up to an hour. The right lifetime is "this start", not a time; an hour stands in
for it. With my fix a later start is judged on fresh ticks only, and each admission sets or clears the kept time. A start admitted and then refused by the worker for another reason keeps its ticks only until the next admission (ARGUED).

### No holds, a prompt checker, no load

The same behaviour and requests (VERIFIED by reading and by the lane's control test, which passes here):
`Retakes::late` returns at its first line under 15 s, so no other group is asked about, no event is written and no
message changes; `admit_start` with an empty list returns nothing; the snapshot gains `retakes.off: null`. The only
additions are the in-memory list of groups taken and the set of checks seen.

## What only the rig can prove

- A real loaded checker: that its relay and the host's reads behave as the replay and the models, and in particular
  finding 1's two cases on a long stack while the PC renders (the models are DERIVED).
- Defect 2 with the owner's real hold: the phone page's Start with the desktop closed answers at once with the
  reason, before the camera's plug or the light is switched (MEASURED on the demo host only); and the desktop's own
  Start refused with its reason shown.
- A scheduled stack with the desktop closed: fails before the camera wakes, the reason on the phone page in the
  morning; and with the desktop restarting near the due time (finding 2).
- The end message and the phone page's line read well on the phone.

## What I ran

| Command | Result |
| --- | --- |
| `cargo test --locked -p strehl-capture --lib ticks_kept` (before my fix) | exit 101, the new test failed (`left: None`) |
| `cargo test --locked -p strehl-capture` (after) | exit 0, 222 passed |
| `cargo test --locked -p strehl-capture --no-default-features` | exit 0, 222 passed |
| `cargo clippy --locked -p strehl-capture [--no-default-features] --all-targets --no-deps -- -D warnings` | exit 0, both |
| `cargo fmt -p strehl-capture -- --check` | exit 0 |
| `python -I e2e-start.py --bin target/debug --out <scratch>` | exit 0, as above |
| `python -I host-rule-sim.py 3|50 <scale>`, `react-lag.py` | `capture-fixes/sim-output.txt` |
| `cargo test --locked -p strehl-cli --lib follow_cmd -- --nocapture` | exit 0, 2 passed; prints the lane's numbers (worst base 21.4 s, highlight 716.3 s, longest gap 11.2 s, given up never) |
| strehl-ui tests `the_checks_line capture_command_tests` | exit 0, 8 passed (the full desktop suite not run) |

Environment: `CARGO_BUILD_JOBS=4`, `CARGO_INCREMENTAL=0`, line-table debug info, `--locked`, never `-q`.
