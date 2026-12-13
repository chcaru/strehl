# Review of lane hold-state (the rig's d3)

Reviewer: the reviewer of c8a and c8b, 2026-12-11.

- Branch `impl/hold-state`, head 5e71da55a, merged into `impl/review-day2` (at e74f4a401) as 86881258f.
- My fix is 76ed45c4a and **needs a third reader**.
- Scripts: [hold-state/](hold-state/) (`cases.py`, `nohold.py`).
- Everything ran on the demo host and the `hold-desktop-agent` example, with the hold fixture, in my own folders.
- I never touched the rig, the Pi or the owner's install.

## Verdict

**ACCEPT WITH FIXES (76ed45c4a).**

- The fix does what d3 needs. The host stops calling a lost desktop's hold "held", the release no longer becomes an alert nobody can
  clear, and Dismiss clears the notice.
- One path made things worse than before, and it is the worst case for a heater. A desktop that never held the hold could tell the
  host it was released, and the host then said "released" while the heater was still held off. Fixed.
- A short stall of the desktop also dropped the hold for the rest of a stack. Fixed.

## Defects found (MEASURED; `cases.py`)

### D1: another desktop's "released" was taken as proof

**Case.**

- Desktop A applies the standing hold "Heating" and then hangs. Its process is suspended: alive, silent, still holding.
- Desktop B is connected and defines a hold with the same name. B is either a second PC, or a second instance on the same PC, which a
  user starts when the first one freezes.
- `hold_release_standing` asked B, because `desktop_for` picks any connected desktop that defines the hold.
- B holds no lease, so it answered "released" with the detail "watchdog".

**What the host said at 5e71da55a, with the appliance still `held` for 45 s and beyond:**

- `state: released`;
- `ended: watchdog`;
- `released_at` set;
- **no notice**.

Before the fix, the same case was the failed-release alert of d3. That was stuck, but honest.

**Fix.**

- Only the desktop that applied the hold (the same agent id) is asked to release it.
- With that desktop not calling, the release is `Unknown`: the notice is raised and the hold ends `desktop_lost`.
- The notice clears when that same desktop reports, or on Dismiss.
- A hold ended `desktop_lost` with nothing confirmed is shown `unknown`, not `released`.
- After the fix, the same case reads `state: unknown`, `ended: desktop_lost`, `released_at: null`, with the notice standing.

**Consequence for d3 on the rig.** A relaunched desktop has a new id, so it no longer clears the notice. The owner checks the heater
and presses Dismiss. The d3 harness is changed to expect exactly that, and it passes:

- standing: released 4.8 s after the kill by the desktop's watchdog; the host shows `unknown`; no failed-release alert; the notice
  is kept with a new desktop connected and cleared by Dismiss;
- capture: the same, plus the mark from plane 64 `desktop_lost`, ended `desktop_lost`, and the run not called shot held.

**Tests.** The author's unit test is updated:

- a second desktop (`desktop-two`) connects, and the notice stays with no release time;
- the desktop that applied it (`desktop-one`) returns, and the notice clears;
- after the release the state reads `unknown`.

Controls: with the old release rule the test fails (exit 101); with the old label it fails (exit 101).

### D2: a desktop that stalls longer than 15 s dropped the hold when it came back

**Case.** A capture is running and the desktop is suspended for 20 s, then resumed.

- The host shows the hold `unknown` after 15 s, which is right.
- The desktop's own rule keeps a hold only while the host shows it "held" or "releasing". On its first fresh reading after the stall
  it released the heater, **within 6 s of coming back**, and the stack went on unheld. The stack was marked `desktop_lost`, so the
  record was honest, but the heater was dropped for nothing.

**Fix.** The desktop also keeps a hold the host shows `unknown` for it.

- After the fix, the same 20 s stall: the appliance stayed held, and the capture's end released it once (one `release` run,
  `ended: capture_end`).
- A stall of 30 s or more still makes the desktop release it on lost contact (c8a's R2). At 25 s this was measured before the fix:
  released 6 s after it came back, one `release` run in all, the end recorded `watchdog`.

## The root's questions

**A desktop alive but slow.**

- A long render does not stall the agent: it runs on the client thread, with heartbeats every 4 s. A sleeping laptop or a hung
  process does.
- After 15 s silent, the host shows the hold `unknown` and marks the stack from the next shot. It never releases on its own account.
- The capture carries on. It does not stop.
- Releases are not doubled. At the end the host asks the desktop that applied it; that desktop answers "released" with the detail
  "watchdog" if it already let go, without running the program again (`release_runs` = 1 in every case).
- `unknown` stays on the row even after the same desktop calls again: `lost` is never reset. That is honest but sticky. Low.

**The real hold applied while the host says nothing.**

- Before the fix: D1, with the host even saying "released".
- After the fix, one path is left: **Dismiss**. A user who dismisses the notice while the desktop is hung, not dead, leaves the heater
  held off until that desktop's own record deadline, `max_minutes` + 4 min.
- The desktop's watchdog acts only on its owner's death or that deadline. This predates the lane.
- The notice's words ("check it by hand") are the guard. ARGUED.

**The 15 s rule against the cap and "Measure this hold".**

- At its cap a lost hold's release takes the same `Unknown` path: a notice, not a failed release. The mark comes once, from
  `desktops_lost`. Read in the code; not run.
- "Measure this hold" sees `unknown` as "its desktop was lost, state unknown", ends, and releases what it stood, which becomes the
  same notice. That is the author's unit test; not run end to end.
- The 15 s rule (`desktop_fresh`) and the desktop's own 30 s (`lost_after`) are unchanged.

**The second PC.**

- It is real, and D1 shows it is worse than a stuck alert: a false "released".
- The same failure happens on a single PC when a second instance is started beside a hung one. Measured: the `relaunch` case, same
  outcome.
- Fixed by D1.

**Kill during the settle wait (run).**

- The hold had `settle_s` 60, and the desktop was killed in the wait.
- Its watchdog released the appliance 4.7 s later, and the host showed `unknown` 20 s later.
- The capture went on after the settle. `hold_marked desktop_lost` comes before the first shot (event 2, first shot event 3), the hold
  is ended `desktop_lost`, and the run is not called shot held. The notice was standing at Stop.

**Off by default (run).**

- No holds configured, a 12-plane demo stack, the base e74f4a401 against this branch:
  - the same 56 journal events with the same keys;
  - the same result files and keys;
  - the same final message;
  - an empty state folder in both.
- The host's `holds` state differs only in the per-start `boot` key and the folders' paths.

## Checks (with my fix)

- `cargo test --locked -p strehl-capture`: 186 passed, exit 0 ("Compiling" seen).
- `cargo clippy --locked -p strehl-capture --all-targets --no-deps -- -D warnings`: exit 0.
- `cargo fmt -p strehl-capture -- --check`: exit 0.
- `cargo test --locked -p strehl-ui --bin strehl-ui -- hold`: 55 passed, exit 0.
- The author's `e2e-d3.py`, as updated: both scenarios pass, exit 0.
- Build settings: `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables debug info.

## Not proven

- The rig. For d3 re-tested at 15:30, expect the following.
  - The host shows "unknown" once the desktop has been gone 15 s, and never "held" after that.
  - Leaving Capture raises the "state unknown" notice, not "could not be released".
  - **A relaunched desktop does not clear the notice**; Dismiss does.
- A real sleeping laptop, as opposed to a suspended process. Windows' monotonic clock during sleep is not checked.
- The cap and "Measure this hold" paths end to end.
- Linux: not compiled for it.
- The author's frame-trace timing test that failed once under load was not rerun in full.

## Processes

- Every host and agent I started was stopped by its own harness. Nothing from this review's binaries is running at hand-back (checked
  with `tasklist`).
- The rig lane's desktop and receiver were not touched.

Third reading (8d5305280, read only): agree. Dismiss marks only holds the host has already ended `desktop_lost`, so a capture's live hold (Held, `lost`, no notice yet) is never touched and its returning desktop keeps it; after Dismiss the desktop lets go of a hold the host no longer needs.
What it cannot cover remains as before: a desktop hung (alive, silent) holds until its own deadline, now listed "dismissed" rather than "unknown"; the test checks the listing, not the desktop's release (ARGUED from `wanted`).

## Fourth reading: Release now and Dismiss (faa993d55), and fix a6453a463

The fourth reading is merged here as d63470c7c. The fix is a6453a463 and **needs a third reader**. Its
process test is [hold-state/fight.py](hold-state/fight.py).

**Breaking case (MEASURED on faa993d55):**

1. Desktop A applies the standing heating hold.
2. A hangs (process suspended), and desktop B, a second instance, connects.
3. Release now runs B's release with an empty token.
4. The next capture applies the hold through B.
5. A wakes mid-capture. It counted the time it slept as lost contact and ran its own release with its
   old token. The appliance read released within 6 s, while the host showed it held and the stack ran
   on unmarked.

**The fix:**

- A desktop drops, without running its release, a hold that the host shows applied by another desktop.
- After a gap it slept through, a desktop releases nothing until it has read the host's state again (or
  `lost_after` passes without one).

**After the fix**, the same case kept the appliance held to the end, B released it at Stop, and A's
release never ran. Also checked:

- 213 host tests pass, clippy and fmt are clean;
- c8a's R2 (host killed) still releases, at 30.1 s;
- `e2e-d3.py` passes.

**Release now and the D1 rule.** The two agree: B acts, it does not vouch for A. But B reports
"released" whenever its release program exits 0. It ran with an empty token here
(`release arg=[]`). A script that does nothing without a token, and has no `check`, makes the host say
"released" while the heater is still off. **Before the owner makes the heating hold a standing
setting:**

- confirm that the thermostat script restores a safe mode when it gets an empty token;
- give it a `check`;
- keep one desktop instance;
- keep the thermostat's own timed hold as the backstop.

On those conditions I would do it.

**Dismiss on a capture's hold, by reading:**

- It changes only the notice. A returning desktop keeps the hold, and the heater does not come back
  mid-capture.
- If A is hung rather than dead, the heater stays off after the capture until A's own deadline. It is
  shown "dismissed", with no notice. This is the gap noted before.

## Fifth reading: 9fd29ca44, f68948693, 805144c58 (head 1784a0fd1)

### The restart case: closed for what it covers

**Run as processes on the demo host** with [hold-state/restart.py](hold-state/restart.py), built from 1784a0fd1:

1. Desktop A applies the standing hold.
2. A hangs, and the host restarts.
3. Desktop B, a second instance on the same folder, connects.
4. A capture applies the hold through B.
5. A wakes mid-capture.

The appliance stayed held through the capture, and A ran no release. MEASURED.

### Still open (MEASURED from the appliance log)

B's `hold` ran while A's hold was still applied, so B kept `was=held` as its token. At Stop, B's
release got `was=held`.

A dropped its record as superseded, so its true token (`was=running`) never runs.

The test fixture writes "released" whatever token it gets, so it read released here. A real script
that puts back what it found would leave the heater **off** after the stack, while the host shows it
released.

Fix direction: on a takeover A keeps its record, and runs its release only once the hold is no longer
held elsewhere, after B's release. Not done here.

### Smaller

- `held_elsewhere` reads only `active`, not a pending `desktop_requests` to another desktop.
- So if A wakes while B's `hold` is being asked for, a restart still lets A's old release race B's
  hold. The window is short, and this is ARGUED.

### The 30 s rule

A living desktop with a short network drop keeps the hold for drops under 30 s: `unknown` counts as
wanted.

At 30 s or more it releases. By then the host, still reachable for the capture, has marked the stack
`desktop_lost` at 15 s. So the 30 s rule never releases a hold that a capture still believes held and
unmarked. ARGUED from the code. The R2 run (30.1 s) and the stall runs above agree.

### The other two commits

- f68948693 (the cap test's race) and 805144c58 ("release run, not confirmed" without a check): read,
  and agreed.
- The second answers my empty-token concern in what is shown, not in what the script does.

## Sixth reading: holds come off in reverse order (e775511f2)

I ran three of `rule.py`'s six scenarios, each with and without a `check`, as processes, built from
e775511f2: `dismiss-kill`, `restart-kill` and `release-now`. All six runs pass the rule as written.
MEASURED.

### Is the test honest?

The fixture now honours restore tokens. A `release` with no token does nothing, which is the program
the docs warn against, so this is the harsher case and a good one.

Not tested: the fixture's failing `release` and slow `hold` exist, but `rule.py` never uses them while
two holds overlap.

### The case the rule does not check (MEASURED, dismiss-kill, both runs)

1. A hangs and is dismissed.
2. A capture holds through B. B's token is `was=held`.
3. A is killed mid-capture. Its watchdog puts back `running` straight away, because it knows nothing of
   the order.
4. For the rest of the stack the heater runs while the host shows it **held**, and the stack is **not
   marked**.
5. At Stop, B puts back `held`, with the notice.

So the safety half of the rule holds: the owner is told. The honesty half does not: the stack is shot
partly unheld while claiming to be held.

The missing rule line is: while the host shows a hold held, the appliance is held, or the stack is
marked.

Suggested fix: when the host applies a hold over one not confirmed put back (it already knows this; it
writes that notice), mark the stack from the first shot, `over_unconfirmed`. The run is then not
"shot held".

### Is "left held, with a notice" right?

Yes. Nothing on the host can know that A's watchdog already put the heater back, and a later blind
restore could undo a newer hold. The notice and the appliance's own timed hold are the right guards.

### Other cases to add to `rule.py`

- The failing release and the slow hold, while holds overlap.
- A second PC (two folders, so neither desktop sees the other's records).
- A host restart during B's capture.

### The hold-program rules, read as a stranger

They are followable. The token, the empty-token default, "hold records what it found even when it
finds another hold's quiet state", and `check` are all stated plainly.

One addition would help: a fixed-restore program is safe for the house, but a dead desktop's watchdog
can switch the appliance back on during another desktop's hold (the case above). Say that it may come
back on mid-stack.

### Verdict

The lane can be merged. The dismiss-kill stack-marking gap is recorded here for a later change. It is
rare (a hung desktop, dismissed, then killed during the next capture), and it costs picture honesty,
not the house's safety.

## Seventh reading: rig night 3, fix 65028dcc8

The fix is merged here as 2ebbb88a5. My addition is bf758514f, and **it needs a third reader**. The
rule with a no-restart case added is [hold-state/rule-review.py](hold-state/rule-review.py).

### 1. Is the cause right?

Yes. Every notice made `release_pending` and `admit_start` refuse, including the unknown-state ones.

Why the ordinary stack passed and the search two hours later did not:

- Dismiss cleared item 4's notice but left its unsettled record.
- Item 5's hold went on over that record.
- Item 5's own end raised the "may now be as that earlier hold left it" notice. That came after the
  rig read `alerts []` at 00:18 and before 02:31.
- That notice refused the 02:31 hold.

A restart is not needed. My no-restart variant (`night3n`) fails on 64f78fd68 the same way as `night3`,
with and without `check`, for the right reason: "its earlier release has not succeeded yet". MEASURED,
4 of 4.

### 2. Held twice, or a new hold over an unknown state, without telling the owner?

The owner is still told at the end, in the stacked notice.

But the dismiss-then-kill gap is now wider. It no longer needs a Dismiss: any lost desktop that is
killed during the next capture undoes the hold under it, and the stack is unmarked. Measured:

- `restart-kill` used to end `running` and now ends `held`, with a notice (pass by the rule).

Fix bf758514f: a capture whose hold went on, or was taken over, above an unsettled one is marked from
its first shot (`over_unsettled`) and is not called shot held. The test fails without it (exit 101).

### 3. Does every notice have one action that clears it?

Yes:

| Notice | Action |
| --- | --- |
| Unknown, stacked, restart | Dismiss (desktop and phone page) |
| Unknown, with a desktop connected that runs the hold | Release now |
| Failed release | Retry |
| Start-up sweep failure | Retry (sweeps again) |

The refused standing record now leaves the list. By reading the code, and `rule.py`'s final states.

### 4. Is the thirteenth case the rig's sequence?

Mostly. It adds a host restart that the rig never had. `night3n` covers the rig's sequence without it.

Whole rule, current script, 65028dcc8 build: **16 of 16 pass** (MEASURED).

### 5. Does capture-fixes' admission at Start let anything through?

It no longer refuses a start over an unknown state. That is right: the owner is told, and with
bf758514f the stack is marked. It still refuses failed releases, an ask hold not ticked, and no
desktop connected.

### Checks with bf758514f

- 236 host tests pass, in both feature sets.
- clippy and fmt are clean.

### Verdict

Mergeable together with bf758514f.

## Eighth reading: holds come off newest first (041f7dfc5)

The fix is merged here as a280f14b5. My addition is f26eb505f, and **it needs a third reader**.

### 4. The rule, run by me (MEASURED)

| Build | Result |
| --- | --- |
| 041f7dfc5, current script | **20 of 20 pass** |
| 65028dcc8, same script | 6 fail |

On 65028dcc8 the six failures are `dismiss-kill`, `restart-kill` and `two-pcs-kill-normal`, each with and
without `check`. All six end with the heater `held`, which is the stated reason.

`two-pcs-kill` passes on both builds by being told. That is the accepted remaining case.

### 1. The sweep

On one PC, an older record waits while a newer one of its name is on disk. Two sweeps are serialised by
the record's lock. A second release can only happen on the deadline path, and a restore is safe to run
twice.

**Defect, fixed in f26eb505f.** After the last hold over an unsettled one ends, the host asks a
desktop for a no-token `restore`.

- If that desktop has meanwhile applied the same hold for the next capture, `restore` releases it. The
  capture then runs on as held, unmarked.
- This is shown at agent level. The test's control: `restore` takes the appliance back to `running`
  while the hold is on.
- Fix: the host skips the restore while a hold of that name is on again, and asks `restore_idle`. A
  desktop holding the hold runs nothing for it. The appliance stays held.

**Still open, ARGUED.** If the watchdog helper is in the middle of an older record's release when B
replies "released", the next capture's `hold` can run before that release ends. The window is the
release program's run time.

### 2. When none of the three happens

Three cases:

- **Both desktops dead on one PC, with no helper running** (PC shut down, or the helper killed, for
  example by an install). The heater stays off until Strehl is started again, or until the
  appliance's own timed hold ends. The phone page shows the notice at the top.
- **B's release fails.** The older record waits behind it, and a failed-release alert tells the owner.
- **B is hung.** Nothing happens until B's own deadline, `max_minutes` + 4 min.

### 3. The no-token release across PCs

- **A fixed-restore program** (the owner's, Heat 21 °C) can put the appliance in a state that was not
  the owner's, for example Off, or a schedule's setback. If its `check` then reads released, the notice
  clears, so the owner is not told. The docs call that state the "normal setting". It is acceptable
  if the owner knows it.
- **A "what it found" program** run with no token does nothing, and the notice stays and says so.
  That is right.

### 5. Is the remaining case stated plainly?

Yes:

- at the top of the phone page, with Dismiss;
- in the Capture page's holds rows on the desktop;
- in `docs/pi-capture.md`.

### Checks with f26eb505f

- 239 host tests pass in both configurations.
- clippy and fmt are clean.

### Verdict

Mergeable with f26eb505f.

## Ninth reading: the apply mutex (892e2a1fc)

The fix is merged here as f4ec13086.

### 1. Deadlock, and a lock left by a killed process

- **A killed process leaves nothing that blocks.** `apply.mutex` is an OS file lock: the file stays on
  disk, but the lock goes with the process, and the sweep never removes the file.
- **No path takes it twice in one thread.** `restore_idle` holds it and calls `restore`. It reaches the
  no-token branch only, because `held` cannot gain the name while the mutex is held. `release` sweeps
  without holding it.
- **Waiters block without a time limit.** Each holder is bounded by its program's `timeout_s` (at most
  600 s).
- **A process suspended while it holds the mutex blocks the rest.** If a desktop hangs while putting a
  hold on, every other hold and every helper sweep in that folder waits until it resumes or dies. The
  host's call times out (`timeout_s`·2 + 15 s), and the hold fails by its `on_fail`, so the owner is
  told. ARGUED.
- **One path does not take the mutex:** the agent's own release when it cannot reach the host
  (`release_unwanted`) undoes without it. That is a narrow residual, ARGUED.

### 2. Shared folder

The records live in the per-user, local (not roaming) `%LOCALAPPDATA%\Strehl\holds`, so two PCs do not
share them. If someone pointed that folder at a network share, the locks would still work across PCs.
A PC that vanished could keep its lock until the server drops its session.

### 3. Do the new tests fail first, for the stated reason? (MEASURED)

I switched off only the sweep's use of the mutex and its re-check. My first control also broke the
test's own lock, which was unfair.

| Test | Without the mutex |
| --- | --- |
| `a_sweep_waits_for_a_hold_being_put_on` | Fails: "the sweep waits for the hold being put on" |
| `two_sweeps_at_once_put_a_hold_back_once` | Passes: the record's lock already serialised that |
| `a_skipped_idle_restore_runs_when_the_next_hold_ends` | Passes: it tests f26eb505f, not the mutex |

`two_sweeps_at_once_put_a_hold_back_once` is not the race I argued. Mine was a hold starting during a
helper's undo. The same mutex closes it, by reading the code.

### Runs at f4ec13086

- 242 host tests pass in both configurations.
- clippy and fmt are clean.
- The rule's kill cases (`dismiss-kill`, `restart-kill`, `two-pcs-kill`, `two-pcs-kill-normal`,
  `night3n`), each with and without `check`: 10 of 10 pass (MEASURED). `two-pcs-kill` ends held and the
  owner is told, which is the accepted case.

### 4. Verdict

**Yes: fit to merge and to go to the rig.** No change by me this time.

## Tenth reading: a stand over a lost standing hold (4599ecd6e)

The fix is merged here as c77acede6. The process script is [hold-state/window.py](hold-state/window.py).
Everything below is MEASURED as processes on the demo host, with the honour-tokens appliance starting
`running`, unless marked otherwise.

### 1. The rig's sequence: fixed

1. Desktop B stands Heating, and the appliance reads `held`.
2. B is killed. Its watchdog puts the appliance back to `running`. 20 s later the host shows `unknown`.
3. Desktop C sends `hold_stand`. C's `hold` runs and finds `running`, the appliance reads `held`, and
   the host shows it held by C. The notice for B's lost hold stays: "the desktop that applied it was
   lost …".
4. Release-standing puts it back to `running`, and the notice clears.

### 2. The same desktop comes back, with the same id (ARGUED)

The id stays the same only for a process that hung and resumed, so it still holds its own record.

- That desktop answers the new hold with the agent's refusal: "still held on this desktop from
  before; its release has not succeeded yet". The hold fails by its `on_fail`.
- It keeps refusing while the host lists the old hold `unknown` for it, because `unknown` counts as
  wanted.
- What clears it is Dismiss on the notice. Then the desktop lets go within about 10 s, and a capture
  can start. There is no 90-minute wait.
- The refusal's words point the owner at Retry, which answers "no failed release". They should say
  Dismiss.

### 3. The same shape: a record standing in for the appliance (MEASURED, defect)

`lost` is set only after the host has heard nothing for 15 s (`desktop_fresh`). Until then, `stand`,
`adopt` and `admit_start` still take a dead desktop's standing hold as held.

| Case | What happened |
| --- | --- |
| **window:** C sends `hold_stand` 3 s after B is killed | Accepted. Nothing ran: the log has one `hold`, B's. The appliance read `running` and the host `unknown`, with no notice until release-standing. This is the rig's defect again, inside the first 15 s. |
| **capture:** a capture is started 3 s after B is killed | It **adopted** B's dead hold (`hold_applied adopted: true, outcome: held`). Planes 1 to 46 were shot with the heater running and **unmarked**. `hold_marked desktop_lost` came only from plane 47. The run's summary says `held: false`, but the per-plane record claims planes 1 to 46 were held. |

Suggested fix, for the author:

- Before `stand` or `begin` treats another desktop's standing hold as on, ask that desktop
  (`desktop_call`, with a short time limit) whether it still holds it. If there is no answer, or it
  answers no, supersede the hold as lost.
- A desktop closing in an orderly way could also tell the host it is leaving.

### 4. Do the new rule cases fail first? (MEASURED)

On 892e2a1fc, `stand-over-lost` and `capture-over-lost`, each with and without `check`, fail 4 of 4.
The reason is the stated one: the hold is never put on through the new desktop.

On the fix, the whole rule: 24 of 24 pass (MEASURED). `two-pcs-kill` ends held and the owner is told,
which is the accepted case.

The rule does not contain the window case. Every one of its scenarios waits past the 15 s before
acting.

When I finished, two processes from the author's own rule run were running
(`C:\strehl-scratch\impl\hold-state\...`). They are not mine, and I left them alone.

### 5. Verdict

**No: not fit to go back to the rig tonight as it stands.** It fixes the measured sequence, but the
same "accepted, nothing ran" defect remains in the first 15 s after a desktop is lost. A capture
started in that window adopts a hold that is no longer on and shoots unmarked.

## Eleventh reading: a hold counts as on only if confirmed (afb290bbd)

Merged here as 291cc59b3.

- Attack script: [hold-state/attacks.py](hold-state/attacks.py), with the appliance
  [hold-state/slowhold.py](hold-state/slowhold.py). It restores what its token says, and its `check` takes
  a set time.
- Outputs: [hold-state/attacks-afb290bbd.jsonl](hold-state/attacks-afb290bbd.jsonl).
- Everything below is MEASURED as processes on the demo host, with my own folders, never the rig or
  the owner's settings.

### Verdict

**Not fit to integrate and install tonight.** It closes the window I reported, but the new
confirmation refuses healthy Starts in two cases (C1, C2).

### 1. Full suites

| Suite | Result |
| --- | --- |
| Host tests, default features | 248 / 248, exit 0 ("Compiling strehl-capture" seen) |
| Host tests, `--no-default-features` | 248 / 248, exit 0 |
| UI tests | 1823 / 1823, 58 ignored, exit 0 ("Compiling strehl-ui" seen) |
| `rule.py`, every case it runs | 40 / 40 pass, exit 0. The script runs 40, not 44: the window cases run with `check` only. |

### 2. My failing cases from the last pass: fixed

| Case | Now |
| --- | --- |
| A stand sent 3 s after the holder is killed | Re-applied through the new desktop (a second `hold was=running`). The appliance reads held, the host shows it held, and B's lost notice stands. |
| A capture started 3 s after the kill | A fresh hold, not adopted: `hold_applied outcome held`, marked `over_unsettled` from plane 1, released at capture end, `held: false`. No unheld planes. |

The window at 0, 1 and 10 s is covered by the rule's `*-window-*` cases (see the tally).

### New breaking cases

- **C1. A living holder whose `check` takes 2.8 s.**
  - Sequence: B stands Heating; with B alive and connected, Start.
  - `confirm` runs B's check. The answer comes after the 3 s `CONFIRM_WAIT`.
  - The host drops B from the connected desktops and supersedes its hold as lost. The re-apply then
    finds no desktop.
  - Start is refused: "Not started · Heating: no desktop that runs this hold is connected". A "the
    desktop that applied it was lost" notice appears.
  - The appliance **stays held**: B keeps its record, because "unknown" counts as wanted, until the
    owner dismisses the notice.
  - With a 2.0 s check the same sequence passes (3.3 s from Start to the first shot), and with 1.0 s
    (2.2 s).
  - A thermostat reached through a cloud service can take 2 to 3 s, and the owner's script ran its
    `check` within about 2 s of `hold` on night 3. This is a margin of well under a second for
    refusing a healthy Start.
  - Reproduce: `attacks.py <e2e-holds.py> <bin> <out> slow-2.8`.
- **C2. The heater put back by hand while a standing hold is on.**
  - Sequence: B stands, the appliance is set back to `running` by hand, then Start.
  - B's `check` reads released, so `confirm` answers released and the hold is superseded.
  - The re-apply goes to B, which still holds its record. B refuses: "Heating is still held on this
    desktop from before (the host lost this desktop): Dismiss its notice, and this desktop lets it
    go".
  - Start is refused, and **no notice is shown**: the instruction names a button that is not there.
  - B lets the record go shortly after, and nothing is left held.
  - Fix direction, small: an agent whose `check` reads released in `confirm` drops its record without
    running anything, and answers released. The re-apply then goes on.
  - Reproduce: `attacks.py … byhand`.

For C1 the fix direction is a design choice for the author. A confirm could answer at once that it is
checking, then give the check's result, so that a dead holder is told apart from a slow one. Or the
host could wait up to the hold's `timeout_s` for a holder that has called within the last few
seconds.

### 3. Wording

- The new R4 refusals name Retry for a failing release and Dismiss for a lost desktop. That is right
  when the notice exists.
- In C2 there is no notice. In C1 the words "no desktop that runs this hold is connected" are false:
  it is connected, only slow.

### 4. Cost: Start to first shot (demo host)

The rule run was going on beside this, so the host was under load. Three runs each, in seconds:

| Start | 892e2a1fc | afb290bbd |
| --- | --- | --- |
| No hold | 0.48 to 0.50 | 0.50 to 0.53 |
| A hold applied at Start | 0.81 to 1.23 | 0.84 to 1.25 |
| A standing hold taken over (check instant) | 0.54 to 0.58 | 0.60 to 1.14 |

An ordinary Start is not delayed. A standing hold costs up to about 0.6 s with an instant check. With
a real check, add the check's run time; past about 2.5 s the Start is refused (C1).

### Not run

- The cap after a re-apply: by reading, a re-applied hold is a new hold with its own cap from now,
  and a confirmed one keeps its original cap.
- Two desktops answering `confirm`, and a retake's begin during a re-apply: covered by the rule's cases
  only.

## Twelfth reading: "alive" now, the check in its own time (32d3885bb)

Merged here as a614ed501.

- Scripts: [hold-state/attacks.py](hold-state/attacks.py) and [hold-state/more.py](hold-state/more.py).
- Outputs: [hold-state/attacks-32d3885bb.jsonl](hold-state/attacks-32d3885bb.jsonl).
- Everything below is MEASURED as processes on the demo host, unless marked.

### Suites

| Suite | Result |
| --- | --- |
| Host tests, both feature sets | 250 / 250 each, exit 0 ("Compiling strehl-capture" seen) |
| UI tests | 1823 / 1823, 58 ignored, exit 0 |
| `rule.py`, all cases | 56 / 56 pass, exit 0 (28 scenarios, each with and without `check`) |

### 1. My two cases: fixed

| Case | Now |
| --- | --- |
| slow-2.8 | Start goes ahead, first shot after 4.3 s. The appliance is held and nothing is refused. |
| byhand | B's check reads released, so B puts back its own hold and the Start applies a new one. The appliance is held during the stack and back at the end. No refusal and no notice. |

### 2. The soft side of the new rule

- **A check that never answers, with the heater put back by hand.**
  - The holder is alive, but its `check` hangs until its 20 s limit. Start shows "Checking that Heating
    is still held" for 21.5 s, then takes the standing hold over.
  - The stack is shot with the appliance `running`, not held, while the host shows it held, with no
    notice.
  - The journal says `hold_applied adopted, outcome held` and the run's `holds` summary says
    `held: true`.
  - This is **not a regression**: before the confirmation a standing hold was always taken on its
    record. But the record is false.
  - For "do not start if it fails" and "definitely hold the heating during every capture", a confirm
    that cannot tell should be journalled `unknown`, so the run is not called shot held, and should
    arguably follow `on_fail`. For the owner and the author to decide; not blocking.
- **A holder stalled 2 s around Start** (a suspended process): Start goes ahead, first shot after 3.3 s.
- **A holder stalled 4 s:**
  - The first Start is refused after 3.3 s: "Heating: no desktop that runs this hold is connected".
    That is not true: it is connected, only stalled.
  - The holder then puts its hold back. No notice is shown.
  - A second Start 20 s later works, holding through the same desktop.
  - One wasted Start and a misleading reason; nothing left held.
- **An "alive" answer from a desktop other than the holder:** not possible. The request is addressed
  to the holder's id, and only that id's answer is taken (ARGUED, by reading).
- **A holder that is alive but has lost its record:** it answers released. The hold is ended (as by its
  watchdog) and put on again (ARGUED, by reading; the 4 s stall shows the same path).
- **The check reading released after the capture has begun:** nothing looks after the start. This
  predates the rework and is not in this item.

### 3. Measured costs, Start to first shot

The rule run was going on beside this, so the host was under load. Three runs each, in seconds:

| Start | 892e2a1fc | 32d3885bb |
| --- | --- | --- |
| No hold | 0.51 to 0.54 | 0.51 to 0.58 |
| Standing hold, instant check | 0.51 to 0.52 | **1.59 to 1.63** (+1.1 s) |
| Standing hold, 0.5 s check | — | 2.06 to 2.14 |
| Standing hold, 2.0 s check | — | 3.59 to 3.65 |
| The only holder killed | — | refused after 3.32 s: "no desktop that runs this hold is connected" (true) |

The author's derived costs are low by about 0.5 s: "alive" and "confirm" are two round trips of the
desktop's reads. An ordinary Start with no standing hold is not delayed.

### 4. Wording

- **"Heating is still held on this desktop by an earlier hold; this desktop lets it go once the host
  no longer lists that hold".**
  - It is shown as the reason a Start was not started, on the desktop and the phone page, when that
    desktop still keeps a record the host lists as `unknown`.
  - It is true, but the owner cannot act on "once the host no longer lists that hold".
  - What makes the host stop listing it is Dismiss on the "desktop … was lost" notice. The words
    should name Dismiss when that notice is shown.
- **"no desktop that runs this hold is connected"** after a stall: false (see above).
- **"Checking that Heating is still held"**: true and clear.

### 5. Earlier passes' cases

Kill cases, hold over hold, desktop lost mid-stack, and the restart: the rule's cases (tally above).
The cap after a re-apply is unchanged by reading.

### Verdict

**Fit to integrate and install tonight.**

My two failing cases are fixed, and the suites and the whole rule pass. No path I found leaves the
heater held with no holder and no alert.

Open, not blocking:

- The silent-check record says `held` when it cannot know. Not a regression.
- One refused Start with a false reason after a stall of more than 3 s.
- The new refusal's words do not name Dismiss.
- A standing hold adds about 1.1 s to Start, plus the check's own time.

## Thirteenth reading: the follow-ups (ef3d8a050)

Merged here as 8553774c8. Two defects were found, each with a failing test, and fixed here; see
"Changed here". A third reader is needed for those two changes.

- Scripts: [hold-state/attacks.py](hold-state/attacks.py), [hold-state/more.py](hold-state/more.py) and
  [hold-state/leak.py](hold-state/leak.py).
- Outputs: [hold-state/attacks-ef3d8a050.jsonl](hold-state/attacks-ef3d8a050.jsonl).
- Everything below is MEASURED as processes on the demo host, unless marked. The attack reruns
  and costs ran on ef3d8a050 itself; the suites and `rule.py` ran with the fixes.

### Suites

| Suite | Result |
| --- | --- |
| Host tests, no default features | 254 / 254 with both fixes (252 on ef3d8a050, plus the two new tests), exit 0 ("Compiling strehl-capture" seen) |
| Host tests, default features | 253 / 253 with fix 1. With both fixes: 253 / 254. The author's `a_stalled_holder_is_told_truly` failed once, see below |
| clippy `-D warnings`, fmt `--check` | exit 0 |
| UI tests | 1824 / 1824, 58 ignored, exit 0 ("Compiling strehl-ui" seen) |
| `rule.py`, all cases | 56 / 56 pass, exit 0, on the build with fix 1 |
| Reruns on the final build (both fixes) | silent-byhand, slow-2.8 and byhand: the same results as on ef3d8a050 |

- **`a_stalled_holder_is_told_truly` is timing-dependent.** It failed once, while the rule run and a
  build were loading the machine. Its second Start was refused (it took the test's own Dismiss
  branch). After Dismiss and 12 s, the third Start was refused: "Fan: its earlier release has not
  succeeded yet; Retry it, or release it by hand and Retry".
  - Afterwards it passed 3 times in a row and 30 times in parallel. None of those took that branch.
  - My two changes do not touch alerts (ARGUED).
  - The branch suggests a real but narrow case: after the agent's "Dismiss it" refusal, Dismiss
    can leave a failed alert that only Retry clears. That is two clicks, and the appliance is not
    affected. For the author.

### a. Earlier cases, rerun on ef3d8a050

| Case | Now |
| --- | --- |
| slow-2.8 | Start goes ahead, first shot after 3.9 s. Held through the stack; no notice. |
| byhand | B lets its hold go, the Start applies a new one; held during the stack, back at the end; no notice. |
| window-stand-1, window-capture-1 (holder killed) | As in the eleventh reading: "desktop lost" notice; the capture is marked `over_unsettled` from plane 1 and is not shot held. |
| silent-byhand | First shot after 20.6 s; appliance `running` during the stack. Now: `hold_applied` has `"confirmed": false`, `hold_marked unconfirmed` from plane 1, `holds held: false`, and one notice with Dismiss. **Fixed.** |
| stall-2.0 | Start goes ahead, first shot after 2.4 s. |
| stall-4.0 | First Start refused after 3.2 s: "the desktop that runs this hold did not answer in time; try again". True. A second Start 20 s later works (1.05 s). |

### b. The combined request

By reading, then checked with the two tests below.

- **Order.** The agent answers each request in its own thread (`hold-desktop.rs`, one thread per
  request). Answers are kept by id, so `confirm` may arrive before `alive`; the host waits for
  `alive` first and then picks up `confirm`. Either order works.
- **`alive` without `confirm`** (the holder dies after answering, or its check hangs): the host
  waits for `confirm` for up to `timeout_s × 2 + 15` (55 s with a 20 s check). It then takes the hold
  over as **unconfirmed**: marked from plane 1 and not called held. A dead holder's hold is never
  counted as confirmed on. This wait existed before.
- **`confirm` without `alive`** (the holder stalls for more than 3 s): the holder is set aside and
  the `confirm` is withdrawn. A living but stalled holder is treated as lost, as designed. MEASURED
  in stall-4.0: the Start is refused, and the holder puts the heater back.
- **Desktops set aside.** The silent list affects only the refusal's wording. It never stops a
  desktop being chosen. A set-aside desktop counts as connected again at its next heartbeat: 4 s
  at most, or about 1 s on average. MEASURED: the second Start after stall-4.0 works.
  - A desktop that comes back loses its "connected longest" place (`first` is reset). This matters
    only when two desktops define the same hold.
  - The entry stays for 120 s even after the desktop comes back. So a later true "no desktop
    connected" can read "did not answer in time; try again" for up to 2 minutes.
- **Defect 1: a withdrawn request is not withdrawn on every path.** When `alive` answers
  `released` (the holder is alive and holds nothing), the `confirm` stays in `desktop_requests` for
  the life of the host.
  - The agent counts any request naming a hold as "wanted" (`wanted()` in hold-desktop.rs). So that
    desktop would keep any later hold of that name that the host has lost and the owner has
    dismissed, until that hold's `max_minutes` watchdog (90 min by default). The agent's refusal
    would also claim "shown as lost" when it is not. The consequence is DERIVED; the left-over request
    is MEASURED by the test.
  - Test `a_start_leaves_no_request_listed_after_a_released_alive`: it failed on ef3d8a050, with the
    `confirm` still listed 0.5 s after the start.
  - With the real agent I could not reach this path. The host's own cap ends the hold first
    (`leak-watchdog-1min`), and an agent restarted with a new id does not answer for the old one
    (`leak`). So it is narrow, but the code path is real.
- **Defect 2: `unconfirmed` was set, never cleared.** A standing hold whose check did not answer
  once (for example the stand pressed again while the check was silent) stayed unconfirmed after a
  later Start confirmed it held. That stack was marked `unconfirmed`, and the owner was told "its
  check did not answer when this capture started", which was false.
  - This fails in the safe direction: a held stack is called not held.
  - Test `a_standing_hold_confirmed_at_the_start_is_not_marked_unconfirmed`: it failed on
    ef3d8a050, with `"confirmed":false` in the journal.
- **Not fixed, minor (ARGUED).** When the holder has not called within `desktop_fresh`, the host
  asks `alive` alone. If that desktop answers held with a check, the hold is marked unconfirmed
  without its check ever being asked, so "its check did not answer" is not quite so. This fails
  in the safe direction.
- **Not fixed, minor (ARGUED).** A withdrawn `confirm` that the agent answers anyway is refused by
  the host ("That hold request is no longer waiting"). The agent shows that as its error until its
  next poll, which clears it.

### c. "Not confirmed" everywhere "held" was

| Place | Unconfirmed takeover (silent-byhand) |
| --- | --- |
| Journal `hold_applied` | `"confirmed": false` added; `outcome` stays `held` |
| Stack mark | `hold_marked reason unconfirmed, from_plane 1` |
| Run summary (`holds`) | `held: false`, so the library record reads "not shot held" with "Heating marked from plane 1 (unconfirmed)" |
| Host and desktop hold rows | "Heating held, its check did not answer" (the desktop drops the "until" time on that row) |
| Desktop event list | the mark line reads "Heating not confirmed: its check did not answer at the start: the stack is not held from plane 1". **But** the `hold_applied` line above it still reads "Heating held (desktop), kept from the calibration": it does not read `confirmed`. Wording, not blocking. |

A confirmed takeover (cost-0 run) writes `hold_applied` with exactly the old key set: `adopted`,
`held_at_unix_ms`, `name`, `on`, `on_fail`, `outcome`, `route`. There is no mark and no notice; the
new key and mark are written only when unconfirmed. This is DERIVED from the diff and the measured
key set; I did not byte-compare the two journals. The host's state now always lists
`"unconfirmed": false` on active holds; that is state, not the journal.

### d. The new words, each in its state

- **"Heating: its check did not answer when this capture started, so the stack is not called held
  by it. Check Heating by hand."** True in silent-byhand. Dismiss exists on the web page (per
  notice) and on the desktop. On the desktop, Dismiss/Retry is chosen per **name**: a failed-release
  alert for the same hold also shows Dismiss, and Retry is refused until the notice is dismissed.
  Two clicks; not blocking.
- **"the desktop that runs this hold did not answer in time; try again"**
  - True for a stall, and a second Start works.
  - For a **dead** holder (cost-dead) it is also what the owner reads, and trying again gives the
    same words for 120 s, then "no desktop that runs this hold is connected". "Try again" does not
    help a closed desktop. Suggest "…did not answer in time; if it is running, try again".
- **Agent, listed: "…shown as lost: Dismiss it, and this desktop lets it go within about 10 s".**
  MEASURED in `control` and `control-1min`: after Dismiss on a lost standing hold, the appliance is
  back within 5 s. True, except with defect 1 (fixed here).
- **Agent, not listed: "…lets it go within about 10 s, then try again".** This matches the agent's
  `unwanted_after` (10 s) (ARGUED).

### e. Start to first shot

| Start | 892e2a1fc | 32d3885bb | ef3d8a050 |
| --- | --- | --- | --- |
| No hold | 0.51 to 0.54 | 0.51 to 0.58 | 0.53 to 0.58 |
| Standing hold, instant check | 0.51 to 0.52 | 1.59 to 1.63 | **1.12 to 1.17** |
| Standing hold, 0.5 s check | — | 2.06 to 2.14 | 1.16 to 1.64 |
| Standing hold, 2.0 s check | — | 3.59 to 3.65 | 3.08 to 3.14 |
| Holder killed | — | refused at 3.32 | refused at 3.28 to 3.33 |

Three runs each. The ef3d8a050 runs had no rule run beside them, but the integration lane was
building, so the host was under load. A standing hold still adds about 0.6 s over no hold; this is
one agent poll (500 ms) plus its answer. The author's `begin()` times leave out the worker and
the first exposure.

### Changed here

79205455e: two lines in `confirm_standing` (hold.rs) and the two tests above (hold-tests.rs).

1. In the `released` arm, the `confirm` is withdrawn, as it already is in the other arms.
2. `unconfirmed` is set from this answer (`r.outcome != "held"`), not only ever set to true.

### Verdict

**Fit to replace 32d3885bb tonight**, preferably with 79205455e on top. Without it, ef3d8a050 is still
safe: defect 1 is narrow and not reproduced with the real agent, and defect 2 fails in the safe
direction.

All four of my points are answered. The silent check is now marked and not called held. The stall's
words are true. The agent's refusal names Dismiss. A standing hold with an instant check costs 0.6 s,
not 1.1 s.

Still open, not blocking:

- "Try again" is shown for a dead holder too.
- The desktop's event line still reads "held" for an unconfirmed takeover.
- The desktop chooses Dismiss or Retry per name.
- The timing-dependent test.

## Fourteenth reading: held again on a silent check (bb1378353)

Merged here as fcec2951b. Nothing was changed here.

- Scripts: [hold-state/reapply.py](hold-state/reapply.py) is new. The appliance
  [hold-state/slowhold.py](hold-state/slowhold.py) can now fail its `hold` or `release` and be silent
  for one check. Earlier scripts were rerun as before.
- Outputs: [hold-state/attacks-bb1378353.jsonl](hold-state/attacks-bb1378353.jsonl).
- Everything below is MEASURED as processes on the demo host, unless marked. The desktop `check`
  limit is 10 s in `reapply.py` and 20 s in the older scripts.

### Suites

| Suite | Result |
| --- | --- |
| Host tests, both feature sets | 255 / 255 each, exit 0 ("Compiling strehl-capture" seen) |
| clippy `-D warnings`, fmt `--check` | exit 0 |
| UI tests | 1826 / 1826, 58 ignored, exit 0 ("Compiling strehl-ui" seen) |
| `rule.py`, all cases | 61 / 62. `plain` without a check failed: "`hold` could not be started (NotFound)". My run started before my build had made `examples/hold-fixture.exe` (my first `--lib` run did not build examples). This was my setup's fault, not the code's. Rerun owed: `rule.py --only plain --check no` |

### A. Released, then put on again

| Case | What happened |
| --- | --- |
| once (silent for one check) | First shot after 12.4 s. The hold is released and put on again (`hold_applied held`, not adopted), held through the stack, `held: true`, no notice. |
| silent-byhand (check silent throughout, heater put back by hand) | First shot after **81.9 s**: the confirm, the release's check, the hold's pre-check and its post-check each run out at 20 s. The appliance is held during the stack. `hold_applied unknown` ("`check` did not finish in 20 s"), `held: false`, no notice. Honest, but slow. `held_at_unix_ms` is when the host asked, 20.5 s before the hold program ran (pre-existing). |
| dead-mid (B killed just after its release ran) | Refused after 65.4 s: "no desktop that runs this hold is connected" (true by then). The appliance is `running`; B's watchdog ran its release again (harmless). Two notices: "the desktop that applied it was lost…" and "…holding it again failed…". Nothing is left held, and the owner is told. |
| stop-settle (settle 30 s; Stop 3 s into it) | It stops within the settle; the release runs; the appliance is `running`; no notice. |
| second-start (3 s into the first) | Refused: "Wait for the active camera operation". The first one goes on normally (first shot after 12.3 s). |
| holdfail-stop | Refused after 12.0 s: "Heating: `hold` exited with 1". The appliance is `running`. One notice: "…holding it again failed, so the stack is not called held by it…". There is no stack: the wording fits "go on", not "stop". |
| holdfail-go | The capture goes on, marked `failed` from plane 1, `held: false`, one notice. The appliance is `running`. |
| relfail (its release fails for 40 s) | Refused after 11.9 s with the agent's words "…shown as lost: Dismiss it, and this desktop lets it go within about 10 s". The appliance stays **held** (old record) and the host shows the "desktop lost" notice. The agent retried; when the release worked (40 s), the appliance was back and the lost notice cleared itself. See the open points. |
| cap (max 1 min; Start 25 s after the stand) | Released by the cap 97.3 s after the stand and 72.3 s after Start. `hold_released` comes 61.2 s after the new `held_at`. The cap counts from the hold put on again, not from the stand. The stack is marked `cap` from plane 265. |

The heater was never left held with no holder and no alert. It was never released while a capture
was running, except by the cap, which marks the stack. The release-then-apply window falls inside
Start, before any shot.

### B. The four open points

1. **"refused".** The agent sends it only on its R4 path, before running anything. The host then
   records the hold as failed with no desktop, so nothing is asked at the end. It cannot hide a failed
   apply: any program that ran answers "held", "unknown" or "failed", as before (ARGUED, by reading).
   The relfail case reaches that path every time: refused, nothing asked at the end, and the old
   record came off by the agent's own retries.
   - The author's test still exercises the fix only when timing reaches its `if refused` branch.
     A test that forces the R4 state would make it deterministic; relfail shows how
     (`reapply.py relfail`).
2. **The wording.** MEASURED with stall-4.0 and a killed holder: both read "…did not answer and has
   not called since; if Strehl is still running on it, try again; if not, start it again". The
   desktop calls every 4 s, so a 3 s wait rarely sees a call. Both branches are true and give
   both actions.
3. **The event line.** "Heating taken over, not confirmed: its check did not answer" is now **dead
   code**. Since A, nothing sets `unconfirmed` (only `= false` remains), so `"confirmed": false`, the
   `unconfirmed` mark, the takeover notice and the "its check did not answer" rows never appear.
   Harmless; for the author to keep or remove.
4. **Per-notice buttons.** By reading: `alert_kinds` is built from the same name filter as `alerts`,
   so the indexes match. With two notices for one hold, each gets its own button (Dismiss for "info",
   Retry for "failed"). Dismiss clears only "unknown" and "info"; Retry clears "failed". The web page
   does the same per notice.

My test from 79205455e, as adapted: a silent check on a stand is now held again, so `unconfirmed`
is never set. The test still checks that a Start after a silent stand takes over cleanly. It no
longer reaches the stale-flag path, because that path no longer exists. Fix 1's test is unchanged
and still tests what I meant.

### Open, not blocking

- **A failed release in the window reads as a lost desktop (relfail).** In `end_changed` a release
  answered "failed" is treated as a lost hold. The notice says "the desktop that applied it was
  lost", but it is connected and its release failed. The agent's refusal promises "Dismiss it…
  within about 10 s", but a host-asked release that fails does not set `retry_at`, so the agent does
  not choose its "Retry it" words. A silent check and a failing release often go together (a dead
  controller). The owner is told and the appliance comes back when the release works, but the words
  are wrong. Suggest a failed release in `end_changed` become an ordinary failed release (its alert,
  Retry). Reproduce: `CASES=relfail python -I reapply.py <e2e-holds.py> <bin> <out>`.
- **Slow with a dead check.** A check silent throughout costs about 4 × its limit before the first
  shot (81.9 s at 20 s). The progress message says why.
- **The holdfail-stop notice** speaks of "the stack" when no capture started.
- **The release happens before refusals that come later (ARGUED).** `begin` confirms standing holds,
  and may now release them, before it checks "a hold is being tested" and the "still applied" guard.
  If either refuses, the standing hold has been released and is not put on again. The heater is back
  and the calibration's hold has ended, with only the progress message. `reapplying` also keeps the
  name, so a later fresh hold that fails would read "its check did not answer…" wrongly. Narrow.

### Earlier passes, rerun

All as in the thirteenth reading:

- slow-2.8: first shot after 4.0 s.
- byhand: held again.
- window-stand-1 and window-capture-1: the "desktop lost" notice and `over_unsettled` from plane 1.
- stall-2.0: first shot after 2.4 s.
- stall-4.0: refused after 3.7 s with the new "has not called since" words; the next Start works.
- Leak control: let go within 5 s of Dismiss.

Start to first shot, three runs each:

- No hold: 0.55 s each time.
- Instant check: 0.61 to 1.05 s.
- 0.5 s check: 1.15 to 1.65 s.
- 2.0 s check: 3.11 to 3.16 s.
- Holder killed: refused at 3.24 to 3.63 s.

### Verdict

**Fit for a later candidate**, pending the one `rule.py` rerun owed above. No blocking defect. The
open points are wording, speed with a dead check, dead code and one narrow refusal path.

## Fifteenth reading: point 7, the stand wait and the unchecked hold (91f58e80c, 20d07c5a3)

Merged here: 91f58e80c, then 20d07c5a3 as 542854f66. One defect was found and fixed here with a
failing test (2f8951cea); a third reader is needed for it.

- Script: [hold-state/reapply.py](hold-state/reapply.py) has new cases: `noop-silent`,
  `relfail-forever`, `stand-wait-S`, `stand-stop` and `stand-fail`. The stand cases set the check
  limit to 60 s on both the host and the desktop, and try one more Start at the end. The appliance
  [slowhold.py](hold-state/slowhold.py) can now run a `hold` that exits 0 without switching.
- Outputs: [hold-state/attacks-91f58e80c.jsonl](hold-state/attacks-91f58e80c.jsonl) (91f58e80c) and
  [hold-state/attacks-final.jsonl](hold-state/attacks-final.jsonl) (542854f66 with the fix).
- Everything below is MEASURED as processes on the demo host, unless marked.

### Suites

| Suite | Result |
| --- | --- |
| Host tests at 542854f66 with the fix, both feature sets | 259 / 259 each, exit 0 ("Compiling strehl-capture" seen) |
| clippy `-D warnings`, fmt `--check` | exit 0 |
| UI tests | 1825 / 1825, 58 ignored, exit 0 ("Compiling strehl-ui" seen) |
| `test-pi-install-holds.py` | 4 / 4 |
| `rule.py`, all cases, at 91f58e80c | 62 / 62, exit 0. This also covers the case owed from the fourteenth reading |
| `rule.py` at 542854f66 with the fix: `silent-live`, `silent-dead`, `silent-fail`, `plain` | 8 / 8, exit 0 (the fix touches only the hold put on again after a silent check) |

### The defect: an unchecked hold was called held (fixed here)

After a silent confirm, `hold_unchecked` skipped the check **after** the hold as well as the one
before it. So the hold was journalled `held`, and the run called shot held, on the hold program's
exit code alone.

- With the check silent throughout and a `hold` that exits 0 without switching (`noop-silent`), on
  91f58e80c: `hold_applied outcome held`, `holds held: true`, the host row "held", the appliance
  **running** during the stack, no notice.
- This is the original "the record says held when it cannot know", which the confirmation work set
  out to remove.
- Fix 2f8951cea: one line in hold-desktop.rs. `hold_unchecked` skips only the check before the
  hold. The check after it still runs, and a silent one makes the hold `unknown`.
- Test `a_hold_put_on_again_is_not_called_held_when_no_check_answered` failed on 91f58e80c. The
  author's "held again" timing bound goes from 5 s to 8 s, because the 2 s limit is now waited twice.

| Case (10 s limit) | 91f58e80c | With the fix |
| --- | --- | --- |
| noop-silent | first shot 11.7 s; **held: true**, appliance running | first shot 22.0 s; `unknown` ("`check` did not finish in 10 s"), held: false |
| once (silent for one check) | 12.2 s; held, with no check after the hold | 12.3 s; the check after the hold reads held; held: true |
| silent-byhand (20 s limit, silent throughout) | — | 41.3 s; `unknown`, held: false, appliance held |
| rule `silent-live` / `silent-dead` (check) | — | pass; held again at 11.7 s and 21.9 s, first planes at 22.3 s and 32.5 s |

`release_unchecked` can only be reached after a silent confirm, because `reapplying` is set only
there and cleared at every Start. It skips only the check after the release, so a release that did
not run still fails.

### The 60 s wait for a stand being applied

| Case | Result |
| --- | --- |
| stand-wait-25 (stand takes about 50 s) | Start waits, then takes the stand over; first shot after 76.0 s. The next Start takes 0.02 s. |
| stand-wait-40 (stand takes about 80 s) | After **60.6 s**: "A hold from an earlier capture or test is still applied; release it first". False: it is a stand still being applied. The worker goes to **fault**; the next Start reads "Connect a ready camera first". The stand then completes and is listed. |
| stand-fail (the stand's hold fails after a 20 s pre-check) | After 40.5 s: the same false refusal and **fault**. The appliance is `running`. |
| stand-stop (Stop 5 s into the wait) | Stop is accepted in 0.03 s, but the Start runs on: it waits, takes the stand over, then ends at **101.2 s** with 0 planes. The heater is released at the end. The next Start works (1.0 s). |
| second Start during a start | Refused: "Wait for the active camera operation". |

- None of these leaves a heater held unlisted or a stack called held wrongly.
- The fault and its words already happened before 91f58e80c, at once; now they come after the
  wait. The wait's exits should be a plain refusal ("the stand is still being applied" / "the stand
  failed"), not the "still applied" `ensure!`.
- After a failed stand its own record still blocks the guard. And Stop does not cut the wait or the
  confirmation.
- Not blocking. Reproduce: `CASES="stand-wait-40 stand-fail stand-stop" python -I reapply.py <e2e-holds.py> <bin> <out>`.

### Point 3: refusals first (by reading)

The test and still-applied refusals now come before any confirmation. Neither depends on the
confirmation: it changes only standing records, which the guard leaves out. They are checked again
under the lock afterwards. No refusal moved before a check it depended on.

### "Unconfirmed" removed: the silent check, put-on fails, "go on" stack

`holdfail-go`, on 91f58e80c and unchanged by the fix:

- Journal: `hold_applied failed` ("`hold` exited with 1"), `hold_marked failed` from plane 1,
  `holds held: false`.
- One notice: "…its check did not answer when this capture started, and holding it again failed, so
  the stack is not called held by it. Check Heating by hand."
- The desktop reads these as "Heating could not be applied: `hold` exited with 1" and "Heating not
  applied: the stack is not held from plane 1"; the library reads "not shot held".
- All true; the appliance is running.
- With "do not start" (`holdfail-stop`), the Start is refused with no notice (point 2).

### Point 1: the release failing

- `relfail`: refused with "its earlier release has not succeeded yet; Retry it…". The host row reads
  "failing", with no lost-desktop notice. The appliance is held by the old record and is back once
  its release works.
- `relfail-forever` (max 1 min): the Start is refused the same way, as is a second Start 30 s
  later. Through the cap and 70 s after, the host row stays "failing" and the appliance **held**;
  there is no alert yet (the retries are still counting).
- The owner sees the failing row and the refusal. Nothing more can be done for a release that
  never works.

### Point 7 (20d07c5a3)

- **The fix commit changes only what its tests cover.**
  - `pi-install.py`: the same state list, now as `holds_on(state)`.
  - Host: the drop gains an injected clock, and "more than" 10 minutes becomes "at" 10 minutes.
  - `hold-desktop.rs`: a `#[cfg(test)]` wrapper for `wanted`. It sits between `wanted`'s doc
    comment and `wanted`, so that comment now documents the wrapper (cosmetic).
  - `test-pi-install-holds.py`: 4 / 4 pass.
- **A deploy is still refused whenever the host's own hold may be on.**
  - The host shows a hold as one of `held`, `releasing`, `failing`, `unknown`, `dismissed`,
    `release_run` or `released`. The first four refuse.
  - `dismissed` and `unknown` arise only for desktop holds, whose appliance a Pi deploy does not
    touch.
  - A capture's dismissed hold is covered by the "host is busy" refusal.
  - Gap, unchanged (ARGUED): a hold being put on (a stand applying, before its record is listed)
    does not refuse a deploy, under the old rule or the new one. Suggest also refusing on
    `standing_applying` or a test in progress.
- **Dropping a record loses no notice.**
  - Notices, unsettled holds and the failing state are kept apart from the records. Only standing
    records already `released` are dropped.
  - A standing record lost then dismissed (desktop lost, no release confirmed) is never dropped, so
    it stays listed as "dismissed" for good. That is clutter only, and it does not block a deploy.

### Earlier passes, rerun

At 542854f66 with the fix, all as before:

- slow-2.8: first shot after 4.0 s.
- byhand: held again.
- window-stand-1 and window-capture-1: the "desktop lost" notice and `over_unsettled` from plane 1.
- stall-2.0: first shot after 2.4 s.
- stall-4.0: refused after 3.3 s; the next Start works.
- Leak control: let go within 5 s of Dismiss.
- On 91f58e80c also: dead-mid refused after 65.9 s with a notice; stop-settle stops cleanly; a
  second Start is refused; the cap counts from the hold put on again (61 s).

Start to first shot, three runs each, host load 4 % after the run:

| Start | ef3d8a050 | 542854f66 |
| --- | --- | --- |
| No hold | 0.53 to 0.58 | 0.50 to 0.56 |
| Instant check | 1.12 to 1.17 | 0.64 to 1.16 |
| 0.5 s check | 1.16 to 1.64 | 1.09 to 1.64 |
| 2.0 s check | 3.08 to 3.14 | 2.60 to 2.68 |
| Holder killed | refused at 3.28 to 3.33 | refused at 3.27 to 3.30 |

### Verdict

**Fit to integrate as candidate 8 with 2f8951cea** (in this branch at 542854f66). **Not fit
without it:**

- After a silent check, a hold that did not switch the appliance is journalled held, and the stack
  is called shot held.
- Reproduce: `CASES=noop-silent python -I reapply.py <e2e-holds.py> <bin> <out>`, or the test
  `a_hold_put_on_again_is_not_called_held_when_no_check_answered`.

Open, not blocking:

- A Start that outwaits a stand, or follows a failed stand, reads "still applied" and faults the
  worker.
- Stop does not cut the stand wait.
- A deploy is not refused during a stand.
- A dismissed lost standing record stays listed.

## Sixteenth reading: the delta to b14a5c479 (code head 0eb8f937c)

Merged here as 054e33252. Nothing was changed here.

- Script: [hold-state/reapply.py](hold-state/reapply.py) has new cases `relnoop-once`, `settle-adopt`
  and `settle-stop`. The appliance [slowhold.py](hold-state/slowhold.py) can now run a release that
  exits 0 without switching anything.
- Outputs: [hold-state/attacks-b14a5c479.jsonl](hold-state/attacks-b14a5c479.jsonl).
- Everything is MEASURED on the demo host, unless marked. The integration lane was building
  throughout, so every timing here is under load.

### Suites

| Suite | Result |
| --- | --- |
| Host tests, no default features | 264 / 264, exit 0 ("Compiling strehl-capture" seen) |
| UI tests | 1827 / 1827, 58 ignored, exit 0 ("Compiling strehl-ui" seen) |
| `test-pi-install-holds.py` | OK |
| `rule.py` | not run (asked to keep it short). The rule fixture paths changed only where `unknown` and `release_run` are now told; the reruns above cover the cases the delta touches |

### a. The "held again" time bound (10 s)

It **cannot fail on the old four waits**.

- I put the four waits back in a probe build: the agent ran the check before the hold and the
  release's check again. The test then took **9.19, 9.25 and 9.27 s**, under the 10 s bound.
- The test comment says the old four took "over 11 s"; measured, they take about 9.2 s.
- The probe still failed, but on `hold_marked`, because the release was then checked and nothing
  stayed unsettled. Timing did not catch it.
- A bound in seconds cannot tell two waits of a 2 s limit (about 7 s) from four (about 9.2 s) under
  load. Count the check runs instead: the fixture does not log its checks yet; log them and assert
  the count. Not blocking.

### b and c. Unknown reads unknown; an unchecked release is a release run

| Case (10 s limit) | Result |
| --- | --- |
| noop-silent (silent throughout, `hold` switches nothing) | First shot after 22.3 s. `unknown`, `hold_marked over_unsettled` from plane 1, `held: false`. Notices: "…could not say whether it held…" at once; "…applied while an earlier hold on it had not been confirmed put back…" at the end. True. |
| **once** (silent for one check, then healthy) | First shot after 11.8 s. `hold_applied held` (the check after the hold read held), **but `hold_marked over_unsettled` from plane 1 and `held: false`**. No notice. |
| relnoop-once (silent once; the release exits 0 and switches nothing) | `held`, marked `over_unsettled` from plane 1, `held: false`. The hold put on again found `held`, so at the end its release put back `held`. The check after it reads held, so the release is **failing** (`hold_release_failed`). The appliance is left held, and the host shows "failing". Told (the failing row, then its alert). |

The open point is **`once`**, which is the common case.

- Its stack is called not held although the hold put on again was **confirmed held** by its own
  check, and the old record was removed by its own desktop.
- `over_unsettled` exists because the old desktop's watchdog could undo the new hold. That cannot
  happen here.
- The broken-release case does not need the mark either: the check after the end release catches
  it (relnoop-once).
- So the mark is false in the safe direction. It comes with no notice, which leaves the owner with
  "not shot held" and nothing to check.
- Suggest: no stack mark for an `any` unsettled record when the hold put on over it reads `held`.
  Keep the end-of-hold settle or notice.

The test edits do not weaken their tests.

- `a_living_holder_with_a_slow_check_is_not_taken_as_lost` still requires no notice when the check
  answers in time. It now requires the "could not say" notice when the check never answers.
- `a_hold_whose_check_did_not_answer_is_held_again` changes "held again" from "no mark, no notice"
  to "marked, `unknown`, notice". That is right for a check silent **throughout**.
- But **no test covers silent once**: a confirmed hold put on again with no mark and no notice. That
  is the case above.

### d. The stand wait, plain refusals, Stop, `applying`

| Case | Result |
| --- | --- |
| stand-wait-40 (stand about 80 s, 60 s limits) | Refused after 60.3 s: "A stand is still being applied: its holds are going on; start again when they are on". Phase `stopped`, not fault. The next Start works (6.6 s; it waited for the stand, then took it over). |
| stand-fail | Refused after 40.6 s: "A hold from an earlier capture or test is still applied or coming off; start again when it has come off". True: the failed stand's hold was coming off. Phase `stopped`; the next Start works (0.96 s). |
| stand-stop (Stop 5 s into the wait) | Ended at 5.13 s: "Stopped while a stand's holds were still going on; nothing was started". The next Start works. |
| `applying` / deploy | The host state has `holds.applying` (by reading). `test-pi-install-holds.py` passes. |

### The long settle (author's argument, run)

Standing settle 90 s; Start 5 s after the stand was held.

- **settle-adopt:** the Start takes the stand over (`adopted`) and shows "settling 84 s" at 20 s,
  never meeting the 60 s limit. Pause at 20 s for 10 s: the phase is `paused` and the heater held.
  After Resume, the first shot comes 94.9 s after Start: the remaining 84.5 s plus the 10 s paused.
  `held: true`.
- **settle-stop:** Stop at 20 s stops in 0.42 s with 0 planes; released.
- The 60 s wait covers only applying the stand. The settle runs in `settle_holds` and counts down
  correctly.

### Verdict

**Yes: fit to build as candidate 8.** Nothing leaves a heater held untold or calls an unheld
stack held. 2f8951cea is unchanged.

Open, the first recommended before install:

- **silent once:** a hold put on again and confirmed held is marked `over_unsettled` from plane 1
  and called not held, with no notice. It is false in the safe direction. Reproduce:
  `CASES=once python -I reapply.py <e2e-holds.py> <bin> <out>`.
- The 10 s bound cannot catch the old four waits (9.2 s measured).
- No test covers silent once.

## Seventeenth reading: silent once settled (ba9b7af95)

Merged here as e970db120. Nothing was changed here.

- Cases [hold-state/reapply.py](hold-state/reapply.py) `relnoop-twice` and `relnoop-end` are new.
- Outputs: [hold-state/attacks-ba9b7af95.jsonl](hold-state/attacks-ba9b7af95.jsonl).
- Everything is MEASURED on the demo host, under the integration lane's load.

| Case (10 s limit) | Result |
| --- | --- |
| once | First shot after 12.3 s. `held`, no mark, no notice, `held: true`, appliance restored. **Fixed.** |
| noop-silent | `unknown`, marked `over_unsettled`, two notices, `held: false`. Unchanged and true. |
| silent-byhand (20 s limit, silent throughout) | 41.7 s; `unknown`, marked, notice, `held: false`, appliance held during the stack. |
| relnoop-once (silent once, a release that does nothing) | `held`, not marked; at the end `hold_release_failed`, the row reads failing, appliance held. Told. |
| relnoop-twice (the same, plus a silent check at the end) | **Appliance left held**; the host lists nothing, no alert; the journal says released at `capture_end`. |
| relnoop-end (no silence at the start; a release that does nothing plus a silent check at the end) | **The same: appliance left held, nothing said.** |

- **Settling (576b37ee2) opens no new way.** It settles only when the hold put on again reads held
  by its own check after the hold (`reapplied && outcome == "held"`). A dead holder, a hold that
  switches nothing or a silent check never settles it.
- The one bad order is relnoop-twice: a release that does nothing, with the check silent at the
  end. It is the same as relnoop-end, which has no reapply.
- That is a **pre-existing** gap in every candidate so far. A release whose own check cannot say
  is recorded as released, with nothing told.
- Before 576b37ee2, relnoop-twice happened to keep the "not confirmed put back" notice. Now it
  falls into that gap.
- Suggest, for a later candidate: a release whose check could not say ends `release_run`, with a
  plain notice ("its check could not say whether it came off; check it by hand"). This matches the
  start-side notice. It needs two faults at once.
- **Counted test (8844c0ca2): shown.** With a probe build that puts the old four waits back (the
  check before the hold and the release's check), the test fails with `checks 4` at 9.6 s.

### Verdict

**Yes: fit to install as candidate 8.** Listed, not blocking: the pre-existing gap above (a release
that does nothing plus a silent check at the end leaves the heater held, unsaid).
