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

## Round 2 (2026-12-15, night): the named changes, b351fecaa to e1b356aad

Delta review of `impl/session-hold` at 56fc8e157 (code b351fecaa, fbedcc8e3, e1b356aad), merged into
`impl/review-hold2`. Binaries of the head built here (`bins-r2`: host, receiver, agent example, fixture,
`Strehl.exe`). My fixes are
[session-hold/round2/round2-fixes.patch](session-hold/round2/round2-fixes.patch),
not committed to the lane's branch; `bins-r2fix` is the head with them. Scripts:
[session-hold/attacks2.py](session-hold/attacks2.py) (new) and the round-1
[session-hold/attacks.py](session-hold/attacks.py). Results in [session-hold/round2/](session-hold/round2/).
Every notice went by handle to the hidden window of a process this review started (class and image
checked); nothing was broadcast, and this PC was never put to sleep, locked, logged off or shut down.
Every host, agent, desktop and receiver used scratch folders and a scratch `LOCALAPPDATA`.

### In three sentences

**The heating can still be left held**, in three ways. First, a shut-down or sleep that comes while a
release is already running is not held for it: the notice returned in 0 ms with 2.5 s of the release
left (MEASURED). That release can be the kept time's own end, a cap, or Release now pressed just before
switching off, which is what the new words tell the owner to do. My patch fixes it. Second, a real
sleep allows about 2 s, and the owner's thermostat program takes about that long, so a sleep may freeze
the release until the PC wakes (ARGUED). Third, a power cut leaves it held until the receiver runs at
the next log-on (by design, and said). **A stack still cannot shoot unsettled through the new code**:
the taken-over hold, the wait for a release and `settle_end` all hold (MEASURED). The one way left is
the accepted case of an appliance changed by hand and put back. **A test could touch the owner's
heating**: `Strehl --capture-receiver --config <any file>` without `--capture-settings` sweeps the hold
records under the real `%LOCALAPPDATA%` and runs the owner's own release programs (MEASURED with a
scratch `LOCALAPPDATA` standing in). My patch limits the default sweep to the default receiver.

### Verdict

**Fit after named changes**, both in [round2-fixes.patch](session-hold/round2/round2-fixes.patch), and
both needing another reader:

1. **A notice waits for a release already under way** (`hold-desktop.rs`, `leave`; the shut-down reason
   names it, `hold-notice.rs`). Without it, Release now followed by a shut-down can leave the heating
   held until the next log-on.
2. **The receiver sweeps the default records only when it is the default receiver** (`main.rs`: its
   `--config` is the default `%LOCALAPPDATA%\StrehlCaptureReceiver\receiver.json`). Otherwise it sweeps
   only what `--capture-settings` names. The owner's start script passes exactly the default config
   (read from the running receiver's command line), so it needs no change. The lane's
   `e2e-round2.py` receiver helper now puts its scratch config at that default place under its scratch
   `LOCALAPPDATA` (in the patch).

With both: host 296 passed in both feature sets, exit 0; clippy `-D warnings` on the host and the
desktop, and fmt, clean. The three tests that failed under load passed 3 of 3 each, alone. My
failing cases pass, and the lane's ten round-2 scenarios pass (10 of 10, exit 0, with the receiver
config moved). After that, it is fit to package for an install on the PC and the Pi, with the rig
acceptance night and the owner's short acceptance below.

### The claims

| Claim | Verdict |
| --- | --- |
| 1. Sleep and session end give back every hold the agent applied; the host is told first; a hold asked during a notice is refused | **Corrected**: true for holds the agent holds, MEASURED (sleep: released, host row `by_hand`; a capture marked from plane 4; a hold going on during the notice given back as soon as it is on, the Start refused in plain words; a call-off leaves holds given back, and the next Start holds afresh with its settle). **But a release already running is not waited for** (defect R1) |
| Sleep waits at most 1.5 s; the wake finishes the rest | **Stands** as built (MEASURED: notice 1,507 ms; with agent and release frozen 25 s past the kept time, released 3.1 s after the wake notice, host row `released`, no alert). In a real sleep, 1.5 s is less than the owner's program needs (ARGUED) |
| Session end: block reason; up to 4 s in the query, the rest in the end, never past `timeout_s` | **Stands** for holds the agent holds (MEASURED on the real test desktop, release 3 s: the query held 3.2 s and the release ended 0.09 s before it returned). Whether Windows waits that long on a real shut-down is unshown |
| The receiver sweeps at start, never a living holder's hold, retries every 30 s for up to 12 h | **Stands** (MEASURED: left-over record released; with a desktop starting at the same moment, one release; two receivers, the second exits on the port and sweeps nothing; a failing release logged three passes in 70 s as "not released: `release` exited with 4", no secret, released once the fault cleared) |
| The receiver's default records | **Overturned as safe for tests** (defect R2, blocking by the root's rule) |
| The kept row and the docs say what remains | **Corrected**: "Sleep or shut-down gives it back first" is not true for a sleep whose release outlasts about 2 s, nor (before my patch) for a release already running |
| 2. A Start takes the kept hold when pressed; cap and Stop release it; a Start that ends first gives it back | **Stands** (the lane's process run: warm-up 14.5 s, kept time 8 s, taken over, settle 2 ms; its worker tests; by reading, `StartHolds`'s drop runs on every return and on a panic's unwind; surveys and test shots take no holds and claim nothing) |
| 3. `settle_end`; a kept hold switched off, removed, redefined or unreadable released at once | **Stands** (MEASURED on the head: settle raised from 6 s to 40 s, first exposure 40.1 s after hold-on; switched off, released within a tick) |
| 4. A Start waits for a release under way, then settles in full; refused with plain words if the wait runs out | **Stands** (the lane's run: 5,017 ms settle; my last-second runs on the head, below) |
| 5. Words | **Stand**, except the kept row's sleep clause (above) |
| 6. Tests for the retakes' end, the worker's give-back, the host-dies sweep | **Stand** (the lane's mutations 17 of 17; my two surviving mutations of round 1 are now caught) |
| 7. Results | **Stand** where rerun: host 296 and 296 (with my patch), the three load-failed tests 3 of 3 each alone, the lane's ten scenarios 10 of 10 (on my fixed build). Not rerun: the UI suite (1,891), Linux, `rule.py` |
| 8. Pi payload `2a979822...ba9c` | Not rebuilt here. My patch changes `hold-desktop.rs`, which is in the host's crate though the host never runs that code: rebuild the payload with it and record the new hash |
| 9. The suspended `check` left behind | **Traced** (E below): pre-existing, harmless to the heating, a leaked process |

### Failing cases

**R1. A notice during a release already running (MEASURED, fixed by my patch).** A kept desktop hold
whose release takes 3 s; its kept time ends and the host asks the release; 0.5 s in, a session end.

| Build | `WM_QUERYENDSESSION` held | `WM_ENDSESSION` held | Release done after the notice |
| --- | --- | --- | --- |
| head (56fc8e157) | **0 ms** | 0 ms | 2,489 ms, outlasting the block by **2,489 ms** |
| with my patch | 2,572 ms | 0 ms | 2,491 ms (81 ms before the block ended) |

The same for a sleep 0.5 s into a Release now: the notice held 0 ms on the head and 1,502 ms with the
patch. The cause is in `leave`: it gives back only what is still in `held`, and a release the host asked
for has already taken its hold out of `held`, marked "not the notice's" in `leaving`, so the wait sees
nothing to wait for. On a real shut-down Windows would end the desktop, and the release program with
it, which runs in the agent's kill-on-close job. The record stays, and the receiver releases it at the
next log-on, so the heating is held overnight. The new words tell the owner to "press Release now before
you switch it off", which is exactly this sequence.

**R2. A test's receiver can run the owner's programs (MEASURED, blocking, fixed by my patch).**
`Strehl.exe --capture-receiver --config <scratch>\receiver.json`, with no `--capture-settings`, swept
`<LOCALAPPDATA>\Strehl\holds` and released a left-over record there ("hold sweep: Fan (owner gone):
released"). The scratch `LOCALAPPDATA` stood in for the real one. Run without that override, by any
test, script or rig lane that wants a receiver on scratch settings, it would release the owner's
records with the owner's thermostat program. It only ever releases (puts the heating back), and only
records whose owner is gone or past its deadline. Even so, it is a test process switching the house
heating. With the patch, the same run swept nothing, and the default receiver (its config at the default
place) still swept (MEASURED: one release with a desktop starting at the same moment).

### A. Does the notice reach the code on this PC?

`powercfg /a` (read only): **Standby (S3), Hibernate and Fast Startup** are available. Modern Standby
(S0 Low Power Idle), S1, S2 and Hybrid Sleep are not. So the Modern Standby problem (no
`PBT_APMSUSPEND` to windows) does not arise here. The code registers only for window messages, on a
hidden top-level window of its own thread (no `RegisterSuspendResumeNotification` or
`PowerRegisterSuspendResumeNotification`).

| Case | What the code gets | Label |
| --- | --- | --- |
| Sleep from the Start menu, the power or sleep button, or a sleep timer (S3) | `WM_POWERBROADCAST` / `PBT_APMSUSPEND` to every top-level window, hidden ones included; Windows allows about 2 s (Microsoft's documentation) | ARGUED; the handling MEASURED with a delivered message |
| Hibernate | the same notice | ARGUED |
| Shut-down with Fast Startup, restart, sign-out | the session ends first: `WM_QUERYENDSESSION`, then `WM_ENDSESSION`, to every top-level window; the reason is shown if the program holds the end beyond a few seconds, and the user can "Shut down anyway" | ARGUED; the handling MEASURED with delivered messages |
| A restart forced by Windows Update | the same messages, but a forced end does not wait for block reasons; a program still busy is ended after a few seconds | ARGUED: a release longer than that is cut, and the receiver releases at the next log-on |
| A lid or a low battery | not on this desktop PC | n/a |
| Modern Standby | not available here | n/a |
| The desktop's window closed | the process ends, and its close releases (the earlier rounds) | MEASURED earlier |
| Only the receiver running | no live desktop holds exist then, only records, which the receiver sweeps at its start | by design |
| The desktop's main window answering the session end first, and the process ending before the notice window's release | **unshown**: the test desktop launched by `strehl-control.py` has no main top-level window (its windows were `StrehlHoldNotice` and `IME`), so only a real shut-down with the owner's window open shows it | UNSHOWN |

The facts that settle the owner's acceptance are the second, third and last rows, and the 2 s for a
sleep.

### B. Leave it on, again, through the new code (MEASURED unless marked)

| Case | Result |
| --- | --- |
| A notice while a release runs | **R1** above |
| A sleep notice while a hold is going on (3 s `hold`) | the notice held 0 ms (nothing held yet); the hold was given back as soon as it was on; the Start refused, "Fan was given back: this PC is going to sleep; the capture did not start"; after the wake a new Start held afresh, settle 4.0 s |
| A session end asked, then called off, mid capture | given back; the stack marked `by_hand` from plane 4, `held: false`, no alert; the next Start held afresh, settle 3.0 s |
| A sleep longer than the kept time, the release frozen mid-run (agent and program suspended 25 s) | host row `releasing` while asleep, appliance held; released 3.1 s after the wake notice; host row `released`, `by_hand`; no alert; `hold` ran once |
| A sleep notice with no wake after it | the next Start refused at once ("Fan is not held now: this PC is going to sleep; press Start again when this PC is back..."); after 125 s a Start held again, settle 2.0 s. The refusal clears by itself after 120 s |
| The receiver and a desktop starting together over a left-over record | one release |
| Two receivers | the second could not open the port and exited; one release |
| The receiver with a failing release | three passes in 70 s, each "not released: `release` exited with 4", no secret; released once the fault cleared |
| The receiver with the pairing gone or the network down for 12 h | retries every 30 s for 12 h, about 1,440 log lines, then stops with the record left (ARGUED from the code). Its log names the hold and the failure's words only |
| The receiver and a hold on a second PC | records are per PC (local `%LOCALAPPDATA%`), so it cannot see it (ARGUED) |
| A wake with the host unreachable | the release is local; the host is told when the agent next reaches it; `quiet_until` silences the agent for 30 s if the host could not be told (by reading; not run separately) |

### C. A test's receiver and the owner's records

See **R2**. The default path was chosen from `LOCALAPPDATA` alone. A test receiver with scratch settings
was safe only if it also set `LOCALAPPDATA` or passed `--capture-settings`, and nothing enforced that.
The installed receiver runs as `Strehl.exe --capture-receiver --config
%LOCALAPPDATA%\StrehlCaptureReceiver\receiver.json` (its command line, read only), so with the patch it
keeps sweeping the owner's records, and its start script needs nothing.

### D. Shoot unsettled, again

- The claim and the timer: both under the holds' lock. A claimed hold is never taken by the kept time,
  and one the timer took first is not claimed. The Start then waits for the release and holds afresh
  with its full settle (MEASURED, last second on the head: 24 Starts from 1,500 ms before to 500 ms
  after the kept time, host and desktop hold; none refused, 15 taken over, 9 held afresh with 5.01 to
  5.02 s settles, none unheld, none unsettled. Release now racing a Start, 8 rounds: Release now won
  each, full 4.0 s settle. Check cannot say: afresh, 8.0 s. Rollback to the old host: released 374
  and 524 ms after it started. No
  secret in any file).
- A claimed hold whose check then reads released or cannot say: the existing re-apply with the full
  settle (MEASURED in round 1, unchanged code).
- A claim never unclaimed: `StartHolds` is made before the warm-ups and its drop unclaims on every
  return, a `?` and a panic's unwind included. A crash ends the host, and the records are swept. My
  attempt to force a refusal after a claim (a hold test during it) was refused itself ("A hold is
  applied; test between captures"), so that path rests on the lane's worker test and on reading.
- `settle_end` raised, lowered or set to 0: the later end is waited (the lane's test). Raised from 6 s
  to 40 s on the head: first exposure 40.1 s after hold-on.

### E. The suspended program left behind

On Windows, `spawn_contained` starts the program suspended, then creates a kill-on-close job, assigns
the program to it, and resumes it. If the owner (host, desktop agent, helper or receiver) is killed
between the start and the assignment (microseconds), the program stays suspended for good: it is in no
job that dies with the owner, and nothing resumes it. That is what the lane found (a `check`). Any of
`hold`, `release` or `check` can be caught so:

- a suspended `check` or `release` never runs; the record stays and the next sweep runs the release
  itself;
- a suspended `hold` never applies the hold. The sweep waits out its time limit (the program is not
  gone) and then runs the release, so the appliance ends released.

So it cannot leave the heating held or a release never run. It leaks a suspended process until the
next reboot (by reading; pre-existing, the same on the base). The fix is to start the program directly
in its job (`PROC_THREAD_ATTRIBUTE_JOB_LIST`). Not blocking.

### F. "The release fails at its time"

Confirmed: my round-1 script reads the alerts 49 s after the failure, before the five retries (24 s
apart) are spent. Its result (failing row, appliance held, Start refused with "Retry it", Retry released
it) is the same as on 60434f181. The script's criterion was too early, not the code.

### G. Words

| State | Words | Verdict |
| --- | --- | --- |
| Taken by a Start | "Heating held for the Start under way: it goes into the stack without its settle" | true, unless its read-back then fails (then it settles in full) |
| A release under way at a Start | "Heating is being given back now; press Start again in a few seconds (it then settles in full)" | true |
| A hold asked during a notice | "Fan is not held now: this PC is going to sleep; press Start again when this PC is back (it then settles in full)" | true |
| A hold given back while it went on | "Not started · Fan: Fan was given back: this PC is going to sleep; the capture did not start" | true |
| The shut-down reason | "Strehl is giving back Heating before Windows ends the session" | plain and true; with my patch also shown for a release already running |
| The kept row (desktop) | "...Sleep or shut-down gives it back first; if this PC loses power, or sleeps before that gets out, Heating stays held until the PC starts again..." | "before that gets out" is unclear, and a sleep will often be "before that gets out" with a 2 s program. Suggest: "Shut-down gives it back first. A sleep starts giving it back and may finish only when the PC wakes. A power cut leaves it held until the PC starts again. Press Release now, and wait until it reads released, before you switch off" |
| The phone page's kept row | "If the PC that runs it loses power or sleeps first, it stays held until that PC starts again: Release now before you switch it off" | the same point: add "wait until it reads released" |

### H. Tests

- The lane's 17 mutations stand as its control (not rerun). My two surviving round-1 mutations now have
  tests.
- The three that failed under load, alone, three times each (with my patch, which touches only the
  agent's `leave`): `a_start_during_a_long_stand_is_refused_plainly_and_stop_ends_the_wait`,
  `worker::program_tests::a_lower_bound_age_is_not_held` and
  `a_session_end_called_off_lets_holds_go_on_again`: 9 of 9 pass, exit 0. All three are wall-clock
  bound (a stand's wait, a warm-up age, a give-back's read-back time).
- No unit test covers R1. My process scenario fails on the head and passes with the patch; a unit test
  in `hold-session-tests.rs` (a host release with a slow fixture, then `Agent::notice`) is owed with
  the patch.

### I. The rig acceptance and the owner's own

Section 6, steps 8 to 16, is safe as written (notices only to the test desktop's own window, never a
broadcast) and covers the rig's part. Add to step 16: a session-end notice **0.5 s into a Release now**
(the R1 case), with the patch, timed against the thermostat.

**The owner's short acceptance** (a real sleep and a real shut-down; once each, at the end of a normal
session, with the new desktop and receiver installed):

1. **Sleep.** After the last stack, with the desktop's row reading "Heating held for the next stack
   until ...", choose Start > Power > Sleep. After one minute, read the thermostat on the phone.
   - Expected: it reads 21 °C (given back), or still 15 °C if the release was frozen.
   - Wake the PC: within 30 s the thermostat reads 21 °C and the desktop row reads released.
   - If it does not: press Release now, or set 21 °C on the thermostat by hand, and tell the root which
     reading you saw.
2. **Shut-down.** Next time, with the same row showing, choose Start > Power > Shut down. Windows may show
   "Strehl is giving back Heating before Windows ends the session" for a few seconds; let it finish (do
   not press "Shut down anyway"). When the PC is off, read the thermostat.
   - Expected: 21 °C.
   - If 15 °C: set 21 °C by hand. At the next start, after signing in, check that it reads 21 °C again
     without Strehl being opened (the receiver's sweep).
3. **Release now, then switch off** (only with my patch): press Release now and choose Shut down at once.
   Expected: 21 °C when the PC is off.

Leave out a pulled-plug power cut: the process tests show the receiver's sweep, and pulling power risks
the PC more than the test tells.

### Not shown

- A real sleep, hibernate, shut-down, restart, sign-out or forced update restart (owner's acceptance).
- How long a real S3 sleep lets the release run, against the owner's program's 2 s.
- The order in which the owner's real desktop windows receive the session end, and whether its main
  window ends the process first (the test desktop has no main window).
- The UI suite, Linux and `rule.py` on the head: not rerun here (the lane's runs stand unreviewed).
- The Pi payload's hash with my patch (expected unchanged; to be rebuilt and compared).

## Round 3 (2026-12-15, late night): R1 and R2 as built, 56fc8e157 to bbb8a4645

A confirmation by diff and by my R1 and R2 scenarios, against the lane's frozen binaries of 5039c5f38
(`bins-r4`, read only) and its head bbb8a4645, merged into `impl/review-hold2`. Results:
[session-hold/round3/attacks2-bins-r4.jsonl](session-hold/round3/attacks2-bins-r4.jsonl). Scratch
folders, a scratch `LOCALAPPDATA` and scratch ports only. Notices went only to this review's own test
processes' windows. No build or test of mine ran in this round.

### Verdict

**Fit to merge and package** for an install on the PC and the Pi, with the rig acceptance night
(section 6, steps 1 to 16, with the R1 case added to step 16) and the owner's short acceptance (round
2, I). Nothing found in this round blocks it.

### By diff

- **R1** (`hold-desktop.rs` `leave`, `hold-notice.rs`): the added lines are mine, line for line (34 and
  7 added lines, compared mechanically). The effect is unchanged. The new unit test
  `a_notice_waits_for_a_release_already_under_way` covers both a session end (held at least 1.5 s, under
  10.5 s, released once) and a sleep (waits at least 1.2 s). By reading, it fails on 56fc8e157, where
  both notices returned at once (my round-2 measurement: 0 ms). I did not run it.
- **R2** (`capture_client::receiver_sweep_records`, `main.rs`): the same rule in a testable form.
  Named `--capture-settings`: their records. Without them: the default records only when `--config`
  resolves to the same file as the default receiver config; otherwise nothing, with the log line
  "Receiver: not the default receiver and no --capture-settings: no hold records swept". Its unit test
  checks the default config, another spelling of it, a scratch config, a copy of the default config at
  another path, a missing config, and named settings with either config. A wrong rule (always the
  default records, a name-only compare, or sweeping when the config is missing) fails one of those
  assertions (by reading; not run as a mutation).
- **The lane's table of nine ways to start a receiver**: none sweeps records it should not, read
  against the root's rule. Two rows need care, and neither is new or a test hazard by itself:
  - (a) The packaged `Strehl.exe` with no arguments opens the desktop, whose own start-up sweep (since
    C8) reads the owner's records. A test that opens a desktop without `--capture-settings` and a
    scratch `LOCALAPPDATA` is already the owner's desktop. The standing rule (scratch settings for every
    test instance) covers it.
  - (b) Any receiver started on the owner's real default config sweeps the owner's records. That is the
    owner's receiver by definition: a test that uses the owner's receiver config already breaks the
    standing rule, and it would also contend for the owner's port.
- **The raised limit** (67e416e3d, 10 s to 20 s for a 6 s release): it does not hide anything. The case
  it changes checks that the end holds the session for a release longer than the query's 4 s. The same
  test's first case, a hanging release, still checks that the hold on a session end never passes the
  time limit.

### R1 and R2 against bins-r4 (MEASURED)

| Case | Result |
| --- | --- |
| A session end 0.5 s into a 3 s release the host asked for | query held 2,605 ms; the release done 2,486 ms after the notice, 119 ms before the block ended (head of round 2: 0 ms) |
| A sleep notice 0.5 s into a Release now | held 1,514 ms (head of round 2: 0 ms); released once, host row `by_hand` |
| The real test desktop, a session end to all its windows, release 3 s | query held 3,159 ms; the release done 82 ms before the last end returned |
| A receiver with a scratch `--config`, no `--capture-settings`, over a left-over record | swept nothing; logged "not the default receiver and no --capture-settings: no hold records swept"; the record stayed held |
| The default receiver (config at the default place in the scratch `LOCALAPPDATA`) and a desktop starting together over a left-over record | one release |
| Two receivers on one scratch config | the second exited on the port; neither swept, as the rule now says (my script still expected a sweep from a scratch config, so it counted this as a failure; the rule, not the code, changed) |

### The new words, against round 2's measurements

- Desktop kept row: "A shut-down waits until it is given back; a sleep starts giving it back and, if
  Windows does not leave it the time, finishes when the PC wakes; a power cut leaves Heating held until
  the PC starts again and Strehl or its receiver runs: press Release now and wait until it reads
  released before you switch off". True to what I measured, with one limit: a shut-down waits at most
  the hold's own time limit, and a forced update restart or "Shut down anyway" does not wait. Suggest
  "waits (up to its time limit) until it is given back". Not blocking.
- Phone page: "...a shut-down of the PC that runs it waits until it is given back; a sleep may finish
  that only when the PC wakes; a power cut leaves it held until that PC starts again: press Release now
  and wait until it reads released before you switch off". The same point. The page was not rendered,
  by the lane or by me.
- `docs/pi-capture.md` and `docs/native-capture.md`: they now say a release already running is waited
  for, and a sleep may finish only on waking. True.

### What remains

- **The owner's acceptance** (round 2, I): a real sleep, a real shut-down, and Release now followed at
  once by a shut-down, each with a kept hold, read from the thermostat. These show what no test here
  can: how long a real S3 sleep lets the 2 s program run, and whether the owner's real main window ends
  the process before the hidden window's release.
- **The rig acceptance**: section 6, steps 1 to 16, plus a session-end notice 0.5 s into a Release now
  at step 16, timed against the thermostat. Before it: the host test binary on the Pi (step 8) and the
  Pi payload's hash recorded for this head.
- **Not rerun by me in this round**: the suites, `rule.py`, Linux and the lane's scenarios (its figures:
  host 297 in both feature sets, UI 1,892, `rule.py` 62 of 62, Linux serial 297, its scenarios 11 of 11
  and 9 of 9).
- The suspended-program leak (round 2, E): pre-existing, harmless to the heating, a later change.
