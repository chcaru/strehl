# Review of lane session-hold (the heating hold kept between the stacks of a session)

Reviewer: an independent reader, 2026-12-15, for the root.
Brief: [../briefs/session-hold.md](../briefs/session-hold.md).

- Reviewed: branch `impl/session-hold`, code 60434f181, record and scripts 22f7445ca, on main f80dbdd37.
- My worktree `C:\strehl-scratch\impl\wt\review-hold2`, branch `impl/review-hold2` (from 22f7445ca).
- Base for rollback: a detached worktree of f80dbdd37 in `C:\strehl-scratch\impl\review-hold2\base`.
- My scripts: [session-hold/attacks.py](session-hold/attacks.py) (process attacks, on the lane's harness),
  [session-hold/mutations-review.py](session-hold/mutations-review.py),
  [session-hold/linux-test.sh](session-hold/linux-test.sh). My fix is
  [session-hold/settle-fix.patch](session-hold/settle-fix.patch), not committed to the lane's branch.
- Every host and desktop agent I started used scratch folders, a scratch holds file and the hold fixture.
  Nothing touched the rig, the Pi, the thermostat, the owner's settings or the installed receiver.
- The machine was loaded throughout (another reviewer's build, my builds, `rule.py`). No timing here is a
  performance claim; the delays below are release delays read from the fixture's log.

## In two sentences

**The heating can be left held**: with the owner's hold, which runs on the desktop, a PC put to sleep,
shut down or restarted in the 15 minutes after a stack leaves the heating held until Strehl runs again on
that PC, because no process is left to release it and the thermostat has no timed hold of its own
(ARGUED from the code; every other path I tried released it on time, MEASURED). **A stack can shoot
unsettled** in two ways: a settle raised in the settings while a hold is kept is not waited (MEASURED:
raised from 6 s to 40 s, the next stack's first exposure came 8.0 s after the hold went on; my patch
fixes it), and an appliance put back by hand and held again by hand during the kept time is taken over
with no settle (MEASURED; the read-back sees only the present state, so the product cannot tell).

## Verdict

**Fit after named changes.** The mechanism is sound: the kept time is on the host's monotonic clock, the
race between a Start and the end of the kept time is closed, a killed or restarted host releases a kept
hold, and the old host releases what the new host kept. Before the owner is asked to install:

1. **The raised settle** (MEASURED defect): apply
   [session-hold/settle-fix.patch](session-hold/settle-fix.patch) or an equivalent.
   It needs another reader.
2. **The PC asleep or shut down with a kept desktop hold** (ARGUED, the owner's own route): either the
   desktop gives back a kept hold when Windows is about to sleep, shut down or restart, or the owner
   accepts the residual in words and the kept row says so ("Release now before you put this PC to sleep
   or shut it down"). The owner decides; I would not install without one of the two.
3. **Question 3** (a Start whose warm-ups outlast the kept time): take the kept hold over when the Start
   is pressed, not when its holds begin (see "The three questions"). At the least make the words true:
   they promise "a Start before then begins without its settle", which is false whenever the warm-ups
   run past the kept time, and the owner's rig makes that likely.
4. **Two wordings**: the refusal a Start gets when the kept time ends while it begins (case C), and the
   phone page's cap advice "raise its cap" on a kept hold.

## Claims, each against what I found

| Claim | Verdict |
| --- | --- |
| A completed stack keeps the hold for its own `settle_s`; `settle_s` 0 is today's behaviour | **Stands** (lane's test; my runs keep for 5 to 40 s as set) |
| A Start in that time reads it back and takes it over with no settle | **Corrected**: a settle raised while kept is not waited (defect 1); a read-back of "held" does not mean the appliance stayed held (case B) |
| Otherwise the host's clock releases it (`between_stacks`) | **Stands** for a host hold (MEASURED). For a desktop hold the host asks the desktop; with the PC asleep or off nothing runs it (case A) |
| A stopped, faulted or refused stack keeps nothing and gives back an earlier kept hold | **Stands** (lane's tests and runs). My mutation of the worker's fault path: see "The tests" |
| A hold is kept only if applied, unmarked, enabled, not by hand, and readable back | **Stands**. The "unmarked" guard is redundant with the others: removing it fails no lane test, and I found no path that marks a hold that stays held |
| The cap counts from the first hold-on; the plan warns before a Start that would cross it; during a stack the cap releases and marks | **Stands** (MEASURED: a cap inside the kept time released 60.4 s after hold-on, `ended: cap`). The phone page's advice on the warning is wrong for a kept hold |
| "Release now" for the kept hold on the desktop and the phone page | **Stands** at the host (MEASURED; it won every race with a Start). The two pages' buttons were read, not driven, by me |
| At a Start a kept hold whose check reads released, cannot say, or is missing is released and held afresh | **Stands** (MEASURED for "cannot say": held afresh, settle 8.03 s, no notice) |
| Release paths as processes, 9 of 9 on the branch, failing on the base | Not rerun; my own process scenarios cover the same paths and more |
| No saved file changed; new fields additive; older desktops read the kept hold and can release it | **Stands** by reading (no record, settings or state file format changed; `kept_until` lives in memory; rollback MEASURED). Older desktops show it held to its cap ("90 min left"), not true at every instant |
| Host tests 281 in both feature sets | **Stands** (MEASURED: 281 passed, exit 0, both; "Compiling strehl-capture" seen) |
| 14 of 14 mutations caught | Not rerun. My three more: see "The tests" |
| The Pi payload changes | Not rebuilt here; the lane's hashes stand in its record |
| A Start inside the kept time whose warm-ups outlast it pays the full settle | **Stands**, and it can also be refused (case C) |

## Cases found

MEASURED as processes on the demo host with the fixture, unless marked.

### A. The PC asleep or shut down while a desktop hold is kept (ARGUED, not run)

- The owner's `Heating` hold is `on: desktop`: at the kept time the host asks the desktop, and the
  desktop's program releases it. With the PC asleep, shut down or restarting, no process runs: the
  desktop, its agent and its watchdog helper are all frozen or gone.
- The receiver keeps the PC from sleeping when idle (`receiver-service.rs`, `SetThreadExecutionState`),
  but not from a sleep or shutdown the owner chooses, nor a Windows restart.
- Nothing in the desktop reacts to a coming sleep or shutdown (no `WM_QUERYENDSESSION` or
  `PBT_APMSUSPEND` handling; searched). The receiver does not sweep hold records at log-on; only the
  desktop's start-up sweep does, when Strehl is opened.
- The rig hand-over says the thermostat has no timed hold, so the backstop that earlier reviews relied
  on ("the appliance's own timer") does not exist for the owner.
- So: the last stack of the night, the PC shut down within 15 minutes, and the heating is held at its hold
  set-point until Strehl is next opened. The host shows the hold `unknown` with "check it by hand" on the
  phone page after 15 s, which nobody may read.
- The residual existed before (a stand, or a stack's own hold, during a sleep), and `hold-state.md` lists
  it. The lane adds no mechanism, but it adds a 15-minute window after every stack, at the moment the
  owner is most likely to leave. The lane's "desktop asleep" scenario suspends the agent for 30 s and
  shows it releases on waking; it does not show a PC that stays asleep or is turned off.
- What would close it, by value: the desktop, on a sleep or shutdown notice, releases the holds the host
  shows as kept (best effort; a shutdown can be held a few seconds with `ShutdownBlockReasonCreate`); the
  receiver, started at log-on, runs the desktop's start-up sweep; the kept row says to release before
  sleeping or shutting down.

### B. Changed by hand and put back: shot with no settle

The fixture's appliance was set released 1 s after the stack and held again 3 s later; then Start. The
kept hold read back held and was taken over: `adopted`, `kept_from_stack`, settle 1 ms, though it had been
released in between. This is the limit of a read-back: it says what is, not what was. The docs' "the
appliance has not run since" overclaims; "it reads held" is true.

### 1. A settle raised while the hold is kept (defect; my patch fixes it)

| Build | Plan before Start | First exposure after the hold went on |
| --- | --- | --- |
| 60434f181 | settle 0 s | **8.0 s** (settle raised from 6 s to 40 s during the kept time) |
| with my patch | settle 33 s | 40.1 s |

- Cause: `apply_all` and `settle_now` use the kept hold's own `settle_until` (its hold-on plus the settle
  it had then), not the settle the settings say now.
- The patch takes the later of the two in both places (seven lines in `hold.rs`) and adds the test
  `a_settle_raised_while_kept_counts_from_the_hold_on`. Without the `hold.rs` change the test fails (exit
  101, "the plan says the settle left: 0"). With it: 282 host tests pass (default features, exit 0);
  with `--no-default-features` 281 of 282 passed in one loaded run, the one failure being the existing
  `the_desktop_releases_a_hold_its_host_no_longer_asks_for` ("unreachable: 4.59 s", a time bound), which
  passed 3 of 3 alone; clippy `-D warnings` and fmt clean. The same rule also covers a calibration's
  stand whose settle is raised. The patch applies to 60434f181 (`git apply --check`).
- The owner's settle lives in the Pi's `holds.json`, edited by hand. Raising it is what the night-6 review
  may ask for, which is when this would bite.

### C. Last second: a Start pressed around the end of the kept time

Settle 5 s; twelve Starts from -1500 to +500 ms around `kept_until`, each after a stack that kept.

| Start relative to the kept time | Host hold | Desktop hold |
| --- | --- | --- |
| -1500 and -400 ms | taken over, settle 2 to 3 ms | taken over, settle 1 ms |
| -150 to -20 ms | **refused** | refused at -150 ms; held afresh, full settle at -20 ms |
| 0 to +300 ms | held afresh, full settle (5.01 to 5.02 s) | **refused** at every offset |
| +500 ms | held afresh, full settle | held afresh, full settle |

- Never shot with the appliance released, never taken over after a release, never held afresh without
  its full settle. The timer and the Start do not race: the `beginning` flag and the lock see to it.
- The demo's Start reaches its holds about 150 ms after it is pressed, so a Start pressed before the kept
  time can find it gone. On the rig the warm-ups make that minutes (question 3).
- **Words**: the refusal reads "A hold from an earlier capture or test is still applied or coming off;
  start again when it has come off". To an owner who pressed Start at 22:14 under "until 22:15" that is
  untrue. Suggest: "Heating's time kept for the next stack ended as this Start began and it is being put
  back; start again (it settles in full)". With the owner's thermostat program (about 2 s) the refusal
  window is about that long.

### D. Release now racing a Start (eight rounds, 0 to 80 ms apart)

Release now won every round: the Start held afresh with the full 4.0 s settle and no mark. Nothing was
taken over and then released under a stack. Released at the end.

### E. Other paths, all safe

| Case | Result |
| --- | --- |
| The hold switched off (`hold_enable` false) while kept | Not released then; released at its time (20.3 s, `between_stacks`). Safe; but an owner who switches a hold off may expect the heating back. Suggest releasing a kept hold whose hold is switched off or removed |
| The check cannot say at the next Start | Released and held afresh, settle 8.03 s, no notice |
| The release fails at the kept time | Row `failing`, appliance held, retrying; a Start is refused "its earlier release has not succeeded yet; Retry it..."; Retry after the fault cleared released it. Told, as for any failed release |
| The cap inside the kept time (cap 1 min, settle 40 s) | `kept_until` equal to the cap; released 60.4 s after hold-on, `ended: cap`, no alert |
| The host killed at the kept time (+0, +60, +150 ms) | Released by the helper 4.1 to 4.2 s after the kill, or already released (+150 ms); one release each |
| Rollback: the new host keeps a host hold and dies (no watchdog); the OLD host (f80dbdd37) starts | Its start-up sweep released it 0.36 s after start, no alert |
| Rollback, desktop hold | The desktop saw the new boot and released it 0.54 s after the old host started; the old host says "this host restarted while a desktop held it ... check it by hand" (true, pre-existing) |

### Mixed versions

- New desktop, old host: the desktop's changes only read `kept_until_unix_ms`, which the old host never
  sends, so its rows and its leaving-Capture release are as before (by reading: `View::stood` equals
  `View::standing` without it).
- Old desktops, new host: the lane measured their words, "Heating held until 15:54 (90 min left); the next
  capture keeps it, and leaving Capture releases it". It is in fact released at the kept time. Safe, not
  true at every instant: install the PC and the Pi together.
- The hold agent (`hold-desktop.rs`) is unchanged by this lane. A desktop old enough not to answer `alive`
  keeps nothing (a 3 s wait at the stack's end, then released): the safe side (ARGUED).
- Rollback to the old host: measured above. No record format changed, so the old host reads what the new
  one left.

## Clocks

- The kept time is an `Instant` (`kept_until`), monotonic on the Pi (`CLOCK_MONOTONIC`). A wall-clock step
  or NTP correction does not move the release (by reading).
- The words use wall-clock times: `kept_until_unix_ms`, `held_at`, the cap's minutes. A Pi that
  starts before its clock is set (it has no battery clock) shows wrong "until" times and a wrong
  "held N of its 90 minutes" until the clock is set. The desktop computes "min left" against the PC's
  clock.
- `settle_until` is wall-clock (pre-existing). A forward step of the Pi's clock shortens a calibration
  stand's remaining settle. A kept hold has none left, so the lane is not exposed; my patch keeps the
  same clock. Moving `settle_until` to the monotonic clock is a later change.

## The three questions, from the owner's side

1. **Leaving Capture does not release a kept hold; the host's clock does.** Agree. The release no longer
   depends on where the owner is in the desktop, which keeps polling the host at 1 Hz outside Capture,
   and the time is bounded by the settle. The cost: in Develop nothing says the heating is held, for at
   most 15 minutes.
2. **A hold released by its cap can be taken again at once.** Agree for now. Before this lane a Start
   right after a cap also held again at once, so nothing changes. A rest would be a new value, which the
   owner's rule discourages, and the owner's hold is a lower set-point, not off.
3. **A Start inside the kept time whose warm-ups outlast it pays the full settle.** Disagree: take the
   hold over when the Start is pressed. On the owner's rig the warm-ups are long: the lamp up to 300 s,
   and with managed power the camera is off between stacks, so the next Start also waits its warm-up
   rule. A Start ten minutes after a stack then loses the kept hold mid warm-up, the furnace may run,
   and the Start holds again with the full 15 minutes: the owner waits 15 minutes more than holding
   through would, and the house is held off longer in total (kept, released, held again). It may also be
   refused (case C). Holding from the press costs at most the warm-ups' length, is bounded by the cap,
   and Stop or a fault still gives it back. The risk: a Start that hangs in its warm-ups holds the heating
   until the cap or Stop. The rig session must measure a second Start's warm-ups (the lamp's 300 s is in
   the lane's record; the camera's part is UNVERIFIED).

## The cap across a session

- The warning is in the plan before Start: "Heating will be released after plane N of M: it has been held
  X of its Y minutes", and on the desktop "release it now and Start holds it afresh after its settle, or
  split the stack" (the lane's render). It does not stop a Start: an owner who presses Start without
  reading the plan misses it. The frames are never cut: the cap releases and marks from its plane.
- **Phone page**: the same warning is followed by ": raise its cap or split the stack" (`app.js`,
  `caps`). For a kept hold that is wrong: raising `max_minutes` does not move a cap fixed when the hold
  went on. It should carry the desktop's words.
- The warning's "Y minutes" is the current setting; the cap that applies is the one set at hold-on.
- The estimate uses the planner's cycle time (the lane saw plane 30 said and plane 234 marked on the
  demo); the rig must check it against the real cycle.

## Words

- Desktop kept row: "Heating held for the next stack until 22:15 (12 min left): a Start before then
  begins without its settle; after that it is released". Plain and generic. Not true when the warm-ups
  outlast the time or the read-back fails; with question 3 changed it becomes true.
- Phone page row: "...; a Start before then waits no settle": the same.
- The refusal near the end of the kept time: case C.
- A hold made in the UI cannot be changed for up to 15 minutes after each stack ("... is applied; change
  it when it is released"); the owner may not think of Release now. Minor.
- `docs/pi-capture.md`: "the appliance has not run since" should be "it reads held", and the docs should
  name the PC asleep or off as the case where a kept desktop hold stays on.
- Unknown state: a kept desktop hold whose desktop is silent at the kept time reads `unknown` with "check
  it by hand" (lane, MEASURED). True.
- No product word names a furnace or a thermostat (searched the diff).

## Secrets

No journal, host log, agent log or host state dump from my runs carries the fixture's argument or token
(`attacks.py` checks every file except the holds settings and the lease records, which carry the commands
by design). The new journal fields carry names, times and outcomes only (by reading).

## The tests

- Host at 60434f181: 281 passed with default features and 281 with `--no-default-features`, exit 0 each,
  "Compiling strehl-capture" seen (MEASURED, under load).
- The session tests run the holds without their clock and pass the kept time in, so the kept time is not
  wall-clock sensitive. The settle is a real 1 s sleep, safe under load. My own new test first used a
  fixed bound and failed once under full load; it now compares with the hold's own time.
- **Fail on the base?** They do not compile on the base (`end_complete` is new), so the lane's mutations
  are the real control. My three more
  ([session-hold/mutations-review.py](session-hold/mutations-review.py), each with the whole library
  suite, "Compiling" seen, the file restored after), none caught by a lane test:

  | Broken | Failed tests |
  | --- | --- |
  | a hold marked during the stack is kept | none of the lane's (only my own test, by its first, load-bound version) |
  | retakes that were stopped keep the holds (`followup`'s end) | none of the lane's (the same) |
  | a capture that faults after its end keeps its holds (the worker's `give_back_kept` removed) | none of the hold tests; one unrelated checker test tripped by load (it passed 3 of 3 alone) |

  The first is harmless (the guard is redundant, see the claims). The second and third are real paths
  with no test: the lane's mutation list covers the capture's end, not the retakes' end, and its "fault
  after the end" test calls `give_back_kept` directly rather than through the worker. Suggest a worker
  test for each.
- **R3's changed test** now runs on a hold with no `check`. Nothing now covers retakes putting on again,
  after a capture that released it, a hold that has a check (the check after the hold, in a followup).
  The new kept test covers the takeover only. Suggest an R3 variant whose capture ends stopped, so the
  checked hold is released and the retakes hold it again.
- **`rule.py`** (the hold rule the lane stopped at 16 runs; MEASURED on my frozen build of 60434f181,
  under load): **62 of 62 pass, exit 0**. 60 end with the appliance back as found; `two-pcs-kill`, with
  and without a check, ends held and told, the accepted case. No secret in its run files. Its holds have
  no settle, so it covers that the existing release paths are unchanged, not the kept hold itself.
- **Linux** (WSL Debian, x86_64, the Pi's feature set, `git archive` of 60434f181 on WSL's ext4;
  MEASURED): serially, **281 passed, exit 0** ("Compiling strehl-capture" seen, 620 s). In parallel,
  the `hold::` tests three times: 4 to 5 failures each run (exit 101), in the class the linux lane
  traced to the fork-to-exec window of `flock` (power tests, sweep tests), and the lane's new
  `a_kept_hold_is_released_when_the_host_dies_or_restarts` failed in 2 of 3 runs (its sweep straight
  after dropping the lease). The other 12 or 13 session tests passed each time. The product is not wrong
  here (the timer's next pass releases it), but this test may flake on the Pi in parallel; it should
  sweep until released within a few seconds, as a later pass of the timer would.

## The platform (point 4)

What the kept hold relies on, on the Pi, by reading:

- The kept time: `Instant` and the clock thread (`tick`, every 200 ms). Nothing platform-specific.
- A desktop hold (the owner's route): the release runs on the PC; the Pi only asks. Linux adds nothing.
- A host `command` or `outlet` hold: the kept record is an ordinary standing record whose lock the host
  keeps (`flock`). If the host dies, the systemd timer (`strehl-hold-watchdog.timer`) sweeps it, and the
  start-up sweep on restart. The lane ran the helper and the start-up sweep on Windows only; the Pi's
  default is the timer. The linux lane found that `flock` held across a fork can make a sweep see a
  dropped lease as alive for one more pass.
- A clean stop of the host (`systemctl stop`, a deploy) is no release path of its own: the desktop
  releases on losing the host (30 s), the timer a host hold. `deploy-pi.py` refuses while a hold is on,
  and a kept hold is on for up to a settle after each stack.
- Running the host tests on Linux here: WSL Debian already has the toolchain (nothing installed). Copy
  `Cargo.*`, `rust-toolchain.toml`, `crates`, `third-party` and the 36 `experiments` paths the manifests
  name into WSL's own disk (`/tmp`, ext4, so `flock` behaves as on the Pi), and run
  [session-hold/linux-test.sh](session-hold/linux-test.sh). The build grows WSL's disk image on C:, and
  the image does not shrink by itself.

## The rig acceptance (record section 6): is it enough?

It is safe as written (the hand-over's safety order, dead-man armed, loggers, plugs read), and steps 1 to
7 are the right core. It must add:

1. **The warm-ups.** Shoot stacks 2 and 3 as the owner does, with managed power (camera and lamp off
   between stacks), and log Start to `hold_applied`. If that outlasts the time left, the stack pays the
   full settle (question 3); record which happened.
2. **A Start in the last minute of the kept time**, to see case C's refusal with the real program.
3. **The kept time against the thermostat**: `between_stacks` within a few seconds of the stack's end
   plus 900 s, and Heat 21 read from the thermostat itself, not only the host's row.
4. **The test desktop closed during the kept time** (`desk.py helper shutdown`): the heating back within
   seconds, read from the thermostat.
5. **The test desktop killed during the kept time** (its watchdog), and **the host restarted during the
   kept time** (`systemctl restart strehl-capture`, the root's call): each releases, read from the
   thermostat; the second exercises the desktop's "the host restarted" path on the real link.
6. **Not** the PC asleep or off: it cannot be shown safely on the owner's PC; it is change 2's decision.
7. The phone page's kept row and its Release now, pressed once from the phone page.
8. After every release, the furnace's `state`: a release at Heat 21 can start it. That is expected and
   should be logged, not taken as a fault.
9. Before the session, the host's aarch64 test binary on the Pi in its own folder (the linux lane's
   `linux/pi_tests.py` route), serial and parallel, since nothing of this lane has run on the Pi.

## Not shown

- The PC asleep, shut down or restarted with a kept desktop hold (case A): ARGUED only.
- The desktop's and the phone page's rows and buttons: not driven by me (the lane drove the desktop's
  words and Release now through `strehl-control.py`; the phone page was only syntax-checked).
- The UI tests (1890): not rerun. The UI change is display and the leaving-Capture rule; read.
- The real thermostat program's timing in case C's refusal window.
- Windows' monotonic clock across a real sleep (the desktop agent's 10 s "woke" rule).

## Processes and clean-up

- Every host, agent and fixture I started was stopped by its own script. At the end no
  `strehl-capture-headless` or `hold-desktop-agent` process was running (`tasklist`).
- My two build folders (the branch's and the base's `target`) are deleted. The frozen test binaries,
  logs and run folders stay in `C:\strehl-scratch\impl\review-hold2\` until the root no longer needs
  them; the base worktree there is detached and can be removed with `git worktree remove`.
- The WSL copy (`/tmp/review-hold2-linux`) is deleted. That deletion also took the three parallel runs'
  logs by my mistake; their tallies above are from the runs' output. The serial run's log is kept.
- The lane's worktree was not touched.
