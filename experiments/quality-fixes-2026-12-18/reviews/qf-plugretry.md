# Review of qf-plugretry: the host retries a plug that does not answer

Independent review of lane `qf-plugretry` (branch `impl/qf-plugretry`, one commit fedf2683e on base
343247a60, record `experiments/quality-fixes-2026-12-18/qf-plugretry.md`). The aim was to break its
conclusions. Nothing was sent to a real plug, lamp, camera, thermostat or the Pi. Every test ran on
loopback stand-ins in scratch copies of the lane and of the base; the lane's own tree was not changed.
Scripts, tests and outputs are in [`qf-plugretry/`](qf-plugretry/).

**Newest verdict: section 16, head bc05f10e0, FIT WITH CHANGES (D1 to D3).** Sections 1 to 14 are the first
review, section 15 the delta on 2cb552a1a.

## 1. Verdict

**FIT WITH CHANGES.** The retry itself is sound: the identity is checked on every try, only requests with
no answer are retried, a switch is never sent twice in a way that could toggle, and the camera's cut owed
at a run's end is now made once the plug answers (the base leaves the camera on). Four faults must be
fixed before deployment, each shown by a failing test (section 3). Three claims of the lane's record are
wrong or unsupported as stated (sections 5, 9 and 10) and should be corrected in the record.

| # | Must fix | Failing test (in `qf-plugretry/review-worker-tests.rs`) |
| --- | --- | --- |
| F1 | A clean stop with an owed light switch-off that fails returns before the camera is tried: the engaged camera is left on | `review_a_clean_stop_cuts_the_camera_even_when_the_owed_light_fails` |
| F2 | An owed cut cuts a camera whose standby was acknowledged but not confirmed (it never left USB) on the next try, bypassing the base's rule | `review_an_owed_cut_never_cuts_a_camera_whose_standby_is_unconfirmed` |
| F3 | An owed cut whose plug then reads "off" stays owed for ever and keeps saying "The camera is still on" | `review_an_owed_cut_whose_plug_reads_off_is_settled` |
| F4 | A focus move (any camera-only command) drops an owed light switch-off: the lamp stays on with nothing left to try | `review_a_focus_move_does_not_drop_an_owed_light_off` |

F2 and F3 share one cause: `pay_owed_off` re-owes after any error, while `owe_off` owes only an
unanswered one. Re-owing only unanswered errors (and settling the cut when the plug reads off) fixes
both. F1: try the camera whatever the light did, as the run's end does. F4: drop an owed switch-off only
on a command that powers or claims that device.

Recommended, not blocking (pre-existing at the base, or wording):

| # | Point | Evidence |
| --- | --- | --- |
| R1 | A host restart with only the light's switch-off owed (camera cut) leaves the lamp on: the record says "not engaged", so the next start removes it and switches nothing | `review_a_restart_with_an_owed_light_off_switches_the_light_off` fails; the same at the base (ARGUED: `hold.rs` is unchanged by the lane, and the base owes nothing) |
| R2 | The owed words say "is still on" when the plug only did not answer (the switch may have been made, reply lost). "may still be on" is true | Section 7 |
| R3 | The desktop never shows `power.error`; the phone page shows it as small text under the warm-up form | Section 7 |
| R4 | Correct the record: the call bounds, the command wait behind an owed try, and the one-in-a-thousand line | Sections 9, 5 and 10 |

## 2. Method

- Scratch copies of the lane (fedf2683e) and the base (343247a60) under the review's scratch folder;
  builds into the lane's `target` (`CARGO_INCREMENTAL=0`, `--locked`, `--jobs 6`, `--test-threads 6`,
  "Compiling strehl-capture" seen on every run). Runner: `qf-plugretry/run-tests.sh`; the tests are
  copied in and their module lines added by `qf-plugretry/install-review.sh`.
- `review-power-tests.rs`: a raw HTTP stand-in on 127.0.0.1 reached through a proxy. Unlike the lane's
  fixture, it can hold a request with no reply at all, so the host's own 3 s wait and 1 s pause are
  measured, not scaled. It answers per address, so a second address and another device can be played.
- `review-worker-tests.rs`: the lane's loopback fixture and a test camera like the lane's, with a
  standby that can be acknowledged without leaving USB.
- `review-base-power-tests.rs`, `review-base-worker-tests.rs`: the same stand-in and inputs on the base.
  In the base copy only, the `.local` lookup is stubbed to fail at once under `cfg(test)` (one line), so
  no name query leaves the machine; at the base the lookup always failed in tests anyway.
- A trap met on the way (VERIFIED): `git worktree add` for this submodule makes a worktree whose
  working tree resolves to the submodule's git directory (`core.worktree` in the shared config). Set
  `git config --worktree core.worktree <path>` in each new worktree before any checkout.

## 3. The faults, with their failing tests

Command for all of section 3: `run-tests.sh lane review-2 review_ --nocapture` (lane copy), exit 101,
17 passed, 5 failed. F4: `run-tests.sh lane review-3 review_a_focus_move review_a_clean_stop
--nocapture`, exit 101, both failed (F1 again). Output:
[`logs/review-2.txt`](qf-plugretry/logs/review-2.txt), [`logs/review-3.txt`](qf-plugretry/logs/review-3.txt).

- **F1 (MEASURED).** Light switched on, then its plug silent, then the light button off: the off is owed.
  `Worker::clean_stop()` returns "the studio light could not be switched off (Light plug still does not
  answer (one try: ...)): the record is left for the watchdog". The camera, connected and engaged, gets no
  request (`camera sets []`) and stays on. At the base a clean stop always tries the engaged camera.
  The watchdog would cut it after the host has gone (ARGUED), so this delays the cut rather than losing
  it, but it breaks the lane's own principle of trying both plugs whatever the other did.
- **F2 (MEASURED).** The camera's plug silent at the run's end: the cut is owed, the camera connected.
  The plug answers again. First owed try: read on, standby acknowledged, but the camera stays on USB, so
  `switch_camera_off` refuses ("Connect the camera first so Strehl can confirm standby before cutting
  power"). `pay_owed_off` re-owes this answered error. Next try: the camera is no longer held, so the plug
  is cut with no confirmation (`standbys 1`, `camera sets ["off"]`). The base never cuts a camera that
  answers until its standby is confirmed; the lane's own record says only an unanswered failure is owed.
- **F3 (MEASURED).** Same start; the plug then answers "off" (switched at the plug, or back from a power
  loss off). Every owed try fails with "Camera outlet is already off; check its power source", is
  re-owed, and the state keeps saying "The camera is still on: its plug did not switch off; trying again
  every 2 s (Camera outlet is already off; check its power source)". The words contradict themselves and
  the retry never ends.
- **F4 (MEASURED).** `settles_owed` drops owed switch-offs on every command but four. A focus
  move after an owed light off drops it ("owed light false" after the move); the plug answers again; the
  lamp stays on. A lamp left lit
  unattended is a heat risk; the move says nothing about it.

## 4. Every path that ends a run or a session (a)

From the code at fedf2683e (`worker.rs`, `hold.rs`); MEASURED where a test is named.

| Path | Camera | Lamp | Can an owed cut be lost? |
| --- | --- | --- | --- |
| Normal end, managed power | Standby and cut, or owed (lane test `the_runs_end_...`) | Off, or owed | Yes, by any acting command (F4); by a restart (below) |
| Normal end, power kept on | Left on (asked for) | Left on (asked for) | Nothing owed |
| Fault, exposure known | Cut if it does not answer, else left as the fault left it (ruling); a failed cut owed | Off, or owed | As above |
| Fault, exposure uncertain | As above | Kept on (base design) | Lamp not owed: left lit until someone acts (as at the base) |
| Fault at the light's switch-on | `camera_safe` as above | The fault path's off gets one try (plug marked), owed if unanswered | As above |
| Run's end power error ("Capture saved; studio power needs attention") | Owed if unanswered; camera still connected when its read failed | Owed if unanswered | F2, F3 |
| Clean stop, idle | Standby and cut; skipped if an owed light off fails (F1) | One more try; record left on failure | Owed state dropped; record left for the watchdog |
| Clean stop during a run or command | Nothing; record left (base) | Nothing | Record kept; watchdog after exit |
| Power button off | `shut_down_camera`; owed if unanswered | Owed if unanswered | By acting commands |
| Host restart, camera owed | Next start cuts it: `review_a_restart_with_an_owed_camera_cut_cuts_the_camera` passes (MEASURED) | Cut with it | No: the record stays engaged |
| Host restart, lamp only owed | Already cut | Left on: `review_a_restart_with_an_owed_light_off_switches_the_light_off` fails (MEASURED) | Yes (R1, also at the base) |
| Worker thread panic | Left as it was; the release profile unwinds, the host lives, the record's lock is held so no watchdog acts (ARGUED) | Same | Yes, until the process ends (base too) |
| Desktop or phone goes away | No effect: the host's idle loop keeps trying (ARGUED; the desktop is a client) | Same | No |

The restart tests hold the managed-power record in a holds object of their own and mirror the engaged
flag the worker writes (`set_engaged`). Attached to the worker, the holds outlived the dropped worker (a
clone kept them), so the death could not be played that way (UNVERIFIED which clone).

## 5. Can an owed cut fire when it must not? (b)

- **During a run, or between a run's command and its first plug call (VERIFIED, code).** Owed
  switch-offs are only tried from the idle branch of the worker's receive loop. A command is taken from
  the queue and `drop_owed` runs before it acts, on the same thread. Every reader and writer of
  `owed_off` is on the worker thread, so there is no race with the status thread or the HTTP threads. The
  lane's test `an_owed_switch_off_is_dropped_by_a_new_run_and_never_fires_in_one` passes 20 of 20.
- **A command sent while an owed try is under way (ARGUED).** The try finishes first; then the command
  runs. A "camera on" after an owed cut thus cuts, then switches on: not unsafe, but slow.
- **How long a command waits behind an owed try (MEASURED, a correction).** The record says one try (3 s
  + L). When a status read has answered since (the plug's "silent" mark cleared), the owed try is a whole
  call. `review_a_command_can_wait_a_whole_call_behind_an_owed_try`: 6.38 s on the fixture (1 s wait,
  0.1 s pause), so about 23 s + 6L at the host's timings.
- **After the owner switched the camera on again through the host (VERIFIED, code).** Connect, Power and
  Followup are acting commands: the owed cut is dropped. At the plug itself, an owed cut would switch the
  camera off once the plug answers (ARGUED; the same as the base's power debt).
- **Twice (VERIFIED, code).** A paid switch-off is cleared under the state lock in the same update.
- **Another device at the address (MEASURED).** Never switched (lane test passes); stays owed with the
  mismatch in the words.
- **A half-finished set on another thread (VERIFIED, code).** Only the worker switches through
  `RigPower`; the status thread only reads, one try, between tries.
- **Revision churn (UNVERIFIED).** Each owed try bumps the state's revision every 15 s; a command built
  on the state just before is refused with "Camera state changed; refresh before trying again".

## 6. Identity, transport and the switch (c, d)

All MEASURED with `review-power-tests.rs` (exit and counts in `logs/review-2.txt`).

- **A device replaces the plug between tries.** The plug answers its identity, its read is lost, and
  another device holds the address on the next try: refused, no switch
  (`review_a_device_that_replaces_the_plug_between_tries_is_never_switched` passes). The mutant that keeps
  the first try's address (section 8) fails it. Of the lane's tests only
  `a_lost_reply_and_a_lost_readback_send_the_switch_once` fails that mutant, and only by its count of
  identity requests, not by a wrong device being switched.
- **A `.local` name that resolves elsewhere.** Addresses off the capture LAN and public ones are never
  asked; another device on the LAN is refused at once with one try
  (`review_a_name_that_resolves_elsewhere_is_never_trusted` passes).
- **A name that resolves to nothing is transport (ARGUED, agreed).** No device answered, so nothing was
  refused. A failed lookup kept behind a configured address's mismatch keeps the mismatch (code).
- **What counts as an answer.** A protection fault (`errors` non-empty, the maker lists `overtemp`,
  `overpower`, `overvoltage`, `undervoltage`) ends the call at once with no switch; an RPC error object is
  final; a switch-off is not refused by a fault (as at the base). HTTP 503 is retried six times
  (`REVIEW-503 identity requests: 6`). The maker's RPC page gives no HTTP status meaning, so 502 to 504
  from the plug itself is undocumented; retrying them is harmless because every try reads first.
- **A switch sent twice.** `Switch.Set` takes an explicit `on`; the maker's separate `Switch.Toggle` is
  never used, so a repeated set cannot toggle. A switch made with every reply lost is sent once
  (`review_a_switch_made_with_every_reply_lost_is_sent_once` passes). A later try reads before it sets.

## 7. Words a person sees (j)

- Phone page: `power.error` is shown in a small paragraph under the light warm-up form
  (`web/index.html`, `web/app.js` line 152). Desktop: no reader of `power.error` in `crates/strehl-ui`
  (VERIFIED by search), so an owed cut is invisible there; the paid message reaches `message`.
- New words, as they appear (MEASURED from the tests): "The camera is still on: its plug did not switch
  off; trying again every 15 s (Camera plug did not answer: 6 tries over 23 s: Could not verify the
  configured Camera Shelly on the LAN: error sending request for url (...): operation timed out)". The
  parenthesis carries the full error chain, including the plug's address, on the owner's page.
- "is still on" is not known: a switch-off whose reply was lost may have been made. "may still be on:
  its plug did not answer" is true and not alarming. In F3 the same words wrap "Camera outlet is already
  off", which contradicts them.
- "Light plug still does not answer (one try: its last call ran out of tries)" is plain and true.

## 8. The tests themselves (h)

- **20 repeats (MEASURED).** `repeat20.sh`: the lane's 15 tests 20 times in the lane copy. Result in
  [`logs/repeat20-tally.txt`](qf-plugretry/logs/repeat20-tally.txt): 20 of 20 runs passed all 15, exit 0
  each, 44.06 to 44.18 s a run; no test failed in any run. Another lane's render lock was held during the
  runs, so the host was loaded (UNVERIFIED how much).
- **Mutants (MEASURED).** `python -I mutants.py <lane copy> <out>`, sources restored byte for byte:
  [`logs/mutants.txt`](qf-plugretry/logs/mutants.txt).
  - 'cache-address' (a set skips the identity check after its first try): 2 failed, the review's
    replaced-device test and the lane's lost-reply test (by its request count only).
  - 'retry-everything' (every error retried): 6 failed, the lane's wrong-identity and answer-is-final
    tests and four review tests (name elsewhere, replaced device, protection fault, refusal).
  - The lane's own mutant claims (single try: 9 of 10 power tests; no owed pay: 3 of 5 worker tests) were
    not re-run.
- **Faithful stand-ins (ARGUED).** The lane's fixture makes a lost request a 504 from its proxy after
  1.5 s; on the rig a lost request is a timeout. Both count as unanswered, so the logic is exercised, but
  the timeout branch is reached only by the slow-answer test and a closed port. The review's stand-in
  holds requests with no reply and confirms the timeout path (section 9).

## 9. Time bounds, measured (f)

Host timings: 3 s client wait, six tries 1 s apart. `REVIEW-TIMING` lines in `logs/review-2.txt`.

| Plug | Measured | Lane's statement |
| --- | --- | --- |
| Silent, no name | 23.04 s | 23 s + 6L: agreed |
| Silent, lookup of 1 s that finds nothing | 29.11 s | 23 s + 6L: agreed |
| Silent, and the name gives another silent LAN address | 41.15 s | not covered: 41 s + 6L |
| Slowest read: identity answered in 2.8 s, read lost, six times | 40.00 s | not stated |
| Slowest set: three answers in 2.8 s, switch lost before the plug, read-back lost, six times | 74.91 s | "one try 12 s" stated; the call's 6 x that was not |
| Base, silent, one try | 3.01 s | |
| Base, slowest set, one try | 11.62 s | |

- **The camera's cut against today (DERIVED from the measured parts).** At a run's end the light's
  switch-off comes first. A silent light plug delays the cut by 23.04 - 3.01 = 20 s (the lane's figure).
  The slowest light plug delays it by 74.91 - 11.62 = 63 s, and by more with a second address and slow
  lookups. On the fault path both plugs dead: about 23 + 23 = 46 s + 12L before the fault is reported.
- **What is shown meanwhile (VERIFIED, code).** The worker is busy (`busy` on the page); the status
  thread's reading of a silent plug ages and after 20 s reads "Waiting for outlet status". The phone page
  and the desktop read cached state and the plugs' cached readings; neither takes the operation lock, so
  neither stalls.

## 10. The independent bound (e)

Command: `python -I qf-plugretry/bound.py <r>/lamplog.jsonl <r>/readlog-lamp-off.jsonl bound.json`,
with `<r>` the folder `qf-rigsessions/session2b/results`. Output: [`bound.json`](qf-plugretry/bound.json).

- **Sliding the six-try pattern over the logs (MEASURED).** Tries at 0, 4, 8, 12, 16 and 20 s, each on
  the first sample at or after its time: 0 failed windows in 905 starts (lit) and 227 (off). Two tries
  already fail in 5 and 1 windows; three tries in none.
- **What zero supports (DERIVED).** The windows overlap; a six-try window is about 22 s, so the logs
  hold about 84 independent windows lit and 22 off. With none failed, the 95 % upper limit is 3.5 % per
  call lit and 14 % off. Even counting every start as independent it is 0.33 %. The data alone cannot
  show "under one in a thousand" per capture of five calls.
- **The lane's figure rests on memory of about one try (DERIVED).** The miss rate 4 s after a miss is
  5 of 79 lit (upper limit 12.9 %) and 1 of 11 off (36 %). Chained over five tries at the upper limits:
  3.6e-6 per call lit and 4.9e-4 off. This agrees with the lane's model, but only under the assumption
  that a miss remembers no more than the try before; the logs cannot test that.
- **Longer gaps (DERIVED).** None over 6.1 s in 39 minutes. The 95 % upper limit on the rate of longer
  gaps is 0.077 a minute. At that rate a call meets a 25 s gap with probability up to 0.6 %, a 30 s gap
  1.3 % and a 60 s gap 5.1 %. A gap longer than a call fails it. At a run's start that ends the run with
  the lamp switched off; at a run's end the cut is owed. Safety rests on the owed path, not on the rate.
- **The 1.5 s log at the host's 3 s wait (ARGUED).** 104 lit answers came between 1.0 and 1.5 s and 24
  after 1.5 s (the logger's wait is per socket step, so a total can exceed 1.5 s); the tail is not
  falling off by 1.5 s, so some misses would be answered within 3 s. The overstatement is likely but the
  quantities differ (per step against total), so "upper bound" is not proven. The logs were taken from
  the PC, not the Pi: the Pi's radio path may differ either way (UNVERIFIED).

## 11. The base fails the stand-ins (g)

Command: `run-tests.sh base base-review-1 review_base --nocapture` (base copy), exit 101. Output:
[`logs/base-review-1.txt`](qf-plugretry/logs/base-review-1.txt). MEASURED:

- **Dropping stand-in, same input as on the lane** (25 % lost, half after the plug acts, seeds 7 and
  11): base 19 of 30 calls failed and 1 read returned the wrong state; lane 0 of 30 and 0.
- **One miss at the run's end leaves the camera on:** the camera's plug does not answer at the end.
  Base: one request to the camera's plug, "Capture saved; studio power needs attention: Could not verify
  the configured Camera Shelly on the LAN", light off, camera plug on; after the plug answers again, no
  switch request in 5 s. The lane's `the_runs_end_tries_both_plugs_whatever_the_other_did` makes the cut
  once the plug answers.

## 12. By hand and optional (i)

- No plug configured: the worker has no `RigPower`; `pay_owed_off` and `owe_off` are only reached with
  one (VERIFIED, code). Managed power off: a run makes no plug call (existing tests
  `without_managed_power_no_plug_is_called_and_only_words_change` and
  `plug_requests_are_unchanged_and_groups_carry_the_lamp`). MEASURED: both pass in the full host suite on
  the lane copy (`run-tests.sh lane full-lane --skip review_`: 319 passed, exit 0; the filter also skips
  five older tests whose names start with `review_`) and on the base copy (`run-tests.sh base full-base
  --skip review_base`: 309 passed, exit 0, as in the lane's record).
- One plug only: the settings need both plugs. A configured plug that is physically absent costs a
  whole call (23 s + 6L) wherever it is called, against 3 s + L at the base, including the start-up read
  with managed power on (ARGUED). The status thread's polls are unchanged (one try).

## 13. Deployment to the Pi (k)

- A build of the host crate from this branch by the root's procedure, with F1 to F4 fixed. The branch
  carries every host change since the build the Pi runs now, not only this one (ARGUED from the record of
  installed candidates); the deployment check must cover them.
- What the stand-ins cannot show (UNVERIFIED): the `.local` lookup time on the Pi when a plug is gone
  (it enters every try, so a 5 s lookup adds 30 s to a call); the Pi's own radio path and power saving,
  which may give a different miss pattern from the PC's; whether a real plug answers a second request
  after a lost reply within the 1 s pause; the camera's real standby and USB confirmation when an owed
  cut is paid from the idle loop.
- A clean stop waits 90 s for the worker; with slow plugs and slow lookups it can exceed that and leave
  the record for the watchdog (ARGUED; the service's stop timeout is 240 s).

## 14. Not verified

- Nothing on the Pi or a real plug. The worker-panic and desktop paths are argued. The restart tests
  mirror the record rather than attach it to the worker. The revision churn is not measured. Which clone
  keeps the holds alive after a worker is dropped is not found.

## 15. Delta review of head 2cb552a1a (the fix round)

The lane fixed F1 to F4 in one commit, 2cb552a1a on `impl/qf-plugretry` (previous fedf2683e). This
section checks the fixes with the review's own runs, not the lane's files. The scratch copy of the lane
was moved to 2cb552a1a; the delta tests are `qf-plugretry/review2-power-tests.rs` and
`qf-plugretry/review2-worker-tests.rs`, added as modules in the scratch copy only. Command:
`run-tests.sh lane delta-1 review --nocapture`, exit 101, 25 passed, 3 failed. Output:
[`logs/delta-1.txt`](qf-plugretry/logs/delta-1.txt). The figures below are that run's unless `delta-3` is named.

**Retaken on 2026-12-21.** The review built into the lane's target folder. On that day the lane also built
there, and both checkouts give the test program the same file name, so a run could have used the lane's
uncommitted code. Every run of that day in the shared folder is void: the first run of the N3 test and the
second part of the 20 suite runs. They were repeated in a target of the review's own. The first part of
the 20 runs was from the day before and is not used either. `delta-1` is from the day before, compiled
from the review's checkout, and was repeated as well, with the N3 test added:
`run-tests.sh lane delta-3 review --nocapture`, exit 101, 22 passed, 7 failed. Four failures are N1, N2,
N3 and the restart test (R1). The other three are hold tests of the crate whose helper program
(`hold-fixture`) was not built in the new folder; they pass in the 20 runs of 15.8. Every result of
`delta-1` came out the same, timings within 0.02 s. Output: [`logs/delta-3.txt`](qf-plugretry/logs/delta-3.txt).

### 15.1 Verdict on the delta

**FIT WITH CHANGES.** F1 to F4 are fixed (MEASURED). Two new faults leave the camera powered with no
further try, against the owner's rule, and one weaker point drops a lamp's debt:

| # | Fault | Failing test (`qf-plugretry/review2-worker-tests.rs`) |
| --- | --- | --- |
| N1 | A camera put in standby (confirmed: off USB) whose plug is silent for more than 90 s is never cut: the debt ends on the 90 s check | `review2_a_camera_in_confirmed_standby_is_cut_after_a_long_silence` |
| N2 | Another device on the plug's old address ends the camera's debt for good, though the plug may answer later | `review2_a_wrong_identity_while_the_plug_is_away_does_not_end_the_debt` |
| N3 | A run command drops the light's debt before it acts; a run that fails before touching a plug leaves the lamp on | `review2_a_run_that_fails_before_the_plugs_keeps_the_light_debt` |

The restart test (R1) should be marked ignored with its reason (section 15.7). The suite
then passes, but for three older tests that fail now and then (section 15.8).

### 15.2 F1 to F4 (MEASURED, `logs/delta-1.txt`)

- **F1.** The clean stop now cuts the engaged camera whatever the light did: "the camera was powered off;
  the studio light could not be switched off (...): the record is left for the watchdog". Test passes.
- **F2.** The unconfirmed standby is not cut: `camera sets []`. The debt ends with "The camera was not
  switched off: Connect the camera first so Strehl can confirm standby before cutting power". Passes.
- **F3.** A plug that reads off settles the debt; no words remain. Passes. My test checks only that the
  debt ends, so it would pass even if the debt ended on the "already off" refusal with false words; the
  lane's mutant `no-settle` shows that, and the lane's own test catches it (agreed, from the code).
- **F4.** A focus move keeps the light's debt ("owed light true"). Passes.
- **Command wait.** 0.77 s on the fixture behind an owed attempt (was 6.38 s): every owed attempt is one
  try of each call (`Retry::ONCE`, code).

### 15.3 N1: a confirmed standby lapses after 90 s (item 2)

- **The run (MEASURED).** The camera's plug answers the run's end read, the camera goes to standby and
  leaves USB, then the plug is silent: the cut is owed. Five minutes are played by moving the state's
  `standby_at` back by 300 s (the only thing the 90 s check reads); the camera stays off USB. The plug
  answers again. The owed attempt reads the plug on, then `switch_camera_off_with` refuses ("Connect the
  camera first so Strehl can confirm standby before cutting power"), an answered refusal, so the debt
  ends. Result: camera plug on, nothing owed, `camera_engaged` true, the words above.
- **What happens next (VERIFIED, code `hold.rs`).** The managed-power record stays engaged. The watchdog
  acts only once the host process has gone (the record's lock is held while it lives). The next start's
  sweep cuts both plugs. While the host runs, nothing cuts the camera: it stays powered in standby until
  someone acts, a restart, or a command that powers it.
- **Can a confirmed standby stay confirmed while the camera stays off USB? (ARGUED.)** The 90 s window
  guards a cut made at once against a camera that was woken meanwhile. A camera that confirmed standby
  and is still off USB at the moment of the cut has not been woken through its cable; cutting it then is
  what the run's end would have done. The fix's shape: record with the debt that standby was confirmed,
  and at each attempt cut if the camera is still off USB (`camera_usb_count() == 0`), whatever the age.
  A connect already clears the standby's mark (VERIFIED, `worker.rs` line 1295), so it cannot outlive one.
  A camera switched on by hand with its cable unplugged cannot be seen; that case is as at the base.

### 15.4 N2: a wrong identity ends the debt (item 3)

- **The run (MEASURED).** The camera's cut is owed; another device answers on the plug's address (the
  name lookup finds nothing at that moment); then the plug answers again. The debt ended at the first
  wrong answer: "The camera was not switched off: Could not verify the configured Camera Shelly on the
  LAN: Outlet identity mismatch". The camera stays on, no further try.
- **Why it matters (ARGUED).** A plug silent long enough to lose its address lease is exactly the case
  where another device takes the address. Within a try, `address` asks the `.local` name after a
  mismatch, so a moved plug is found when the lookup answers; but one wrong answer with the lookup missing
  ends the debt for ever. Never switching the wrong device is right; ending the search is not. Shape:
  owe again on a mismatch, with words that say another device answers at the plug's address.

### 15.5 The drop table (item 4)

From `drops_owed` (VERIFIED, code), with MEASURED cases:

- Rows that are right: the light button and managed power off drop the light's debt; the camera's button,
  connect, reconnect and disconnect drop the camera's; reads, the error-correction setting, export and
  managed power on drop nothing; camera-only commands drop the camera's debt only with a camera connected.
  No path reconnects a camera by itself except a scheduled run, which drops both by design (code).
- Disconnect while a cut is owed (MEASURED, `review2_disconnect_drops_an_owed_cut`): the debt goes, the
  camera stays powered, no words remain. The owner chose to disconnect, and the base never cut on a
  disconnect; acceptable, but the words should say the camera is left on.
- **N3 (MEASURED for a capture, `logs/delta-3.txt`).** A run, a scheduled run or a follow-up drops both
  debts before it acts. A capture refused for its shutter list ("One shutter for each focus position")
  with a light debt standing: nothing owed afterwards, and the lamp still on once its plug answered. A
  scheduled run refused for a wrong model or aperture does the same by the code (DERIVED, not run). Shape: drop a debt when the run switches that
  plug, or owe it again when the run ends without having done so.
- No row cuts a camera under the owner's hand: every command that uses a connected camera drops its debt
  first, and owed attempts run only when idle (code).

### 15.6 The deadline (item 5)

MEASURED with the raw stand-in at the host's 3 s wait and 1 s pause (`REVIEW-TIMING` lines):

| Plug | fedf2683e | 2cb552a1a | Lane's figure |
| --- | --- | --- | --- |
| Silent, no name | 23.04 s | 23.04 s | 23 s |
| Silent, 1 s lookup | 29.11 s | 29.06 s | |
| Silent, second silent address | 41.15 s | 34.07 s (5 tries) | about 34 s |
| Slowest read | 40.00 s | 33.06 s | about 33 s |
| Slowest set, the regular pattern | 74.91 s | 36.87 s | about 37 s |
| Slowest set, timed so the last try starts just under 30 s | | 40.86 s (4 tries) | not stated |

- The bound is the deadline plus one whole try (about 30 s + 11.8 s), not 37 s: a try that fails at
  28.6 s still lets one more start at 29.6 s. Base: 11.62 s.
- **A switch made on the last try (MEASURED).** The switch acted, every reply after it was lost: the call
  fails "Light plug did not answer: 3 tries over 36 s: ..." and the plug reads on. "Did not answer" is
  true; the warm-up is not started (`light_on_for` stays empty). For a switch-off the debt then settles
  when the plug reads off. No property found broken by the deadline.

### 15.7 The restart test (item 6)

The lane's reasoning holds (VERIFIED, code `hold.rs`): the record has one engaged flag and its undo
switches both plugs. Marking it engaged for a light-only debt would make a restart cut a camera the host
had already cut and the owner may have switched on by hand, against the ruling. A light-only mark needs a
change of the record's format with a tolerant loader. The test mirrors today's flag on purpose, so it
cannot pass without that change. Ruling: mark it
`#[ignore = "R1: a light-only debt is not kept across a restart; needs a light mark in the power record"]`
and keep R1 in the open items. The crate's suite then passes, but for the older tests of 15.8, and `cargo test -- --ignored` shows the gap.

### 15.8 What else the round could have broken (item 7)

- **The whole suite 20 times (MEASURED).** [`full20.sh`](qf-plugretry/full20.sh): a clean scratch copy of
  2cb552a1a, the review's own target, one build, the test program's hash the same before and after every
  run. 335 tests a run. 15 runs: 334 passed, 1 failed. 5 runs: 333 passed, 2 failed. The one failure in
  every run is the restart test (15.7). **All the lane's tests and the review's other tests of its head
  passed 20 of 20.** Tally:
  [`logs/full20-tally.txt`](qf-plugretry/logs/full20-tally.txt).
- **The second failure in 5 runs is not the lane's.** Three tests, none about plugs. Their messages are in
  [`logs/full20-second-failures.txt`](qf-plugretry/logs/full20-second-failures.txt):

  | Test | Failed of 20 | Failed of 72, base | Failed of 72, lane |
  | --- | --- | --- | --- |
  | `hold::tests::a_stalled_holder_is_told_truly` | 3 | 4 | 7 |
  | `hold::tests::session::a_close_whose_host_refused_and_is_not_read_again_is_not_confirmed` | 1 | 0 | 0 |
  | `worker::checker_tests::a_prompt_checker_is_asked_as_before` | 1 | 0 | 0 |

  The 72 runs are [`flakes.sh`](qf-plugretry/flakes.sh): the three tests alone, six copies at once, base
  and lane in turns, while another program was rendering
  ([`logs/flakes-tally.txt`](qf-plugretry/logs/flakes-tally.txt)). The first test fails on the base at the
  same two lines, so it is older than the lane (MEASURED); 4 against 7 is no evidence of a difference. The
  other two did not fail again on either build, so for them the ground is the code (VERIFIED): the lane
  changed neither `hold.rs` nor its tests, and the checker test calls `capture` with no plug
  controller, where every line the lane changed is skipped. All three wait on real time. They
  deserve an item of their own; whether the first shows a real fault of the holds was not examined.
- **A trap in `run-tests.sh`.** With `--lib` in a new target folder the hold tests fail, because their
  helper program is an example and is not built. A first set of 20 runs was lost to that (95 hold tests
  failed in every run). Build with `cargo build -p strehl-capture --examples` first.
- **No plug, one plug, managed power off (VERIFIED, code; MEASURED by the suite).** The owed paths are
  reached only with a `RigPower`; the controls `without_managed_power_no_plug_is_called_and_only_words_change`
  and `plug_requests_are_unchanged_and_groups_carry_the_lamp` pass in all 20 runs.
- **Words.** "may still be on: its plug did not answer the switch-off" is true. Two refusal texts end a
  debt with the camera left powered and give the owner nothing to do: "The camera was not switched off:
  Connect the camera first ..." (N1: the camera is in standby, off USB; "connect" is the wrong advice) and
  "... Outlet identity mismatch" (N2). The desktop still shows no `power.error` (R3).

### 15.9 Not verified in the delta

- The lane's eight mutants were not re-run. No fix's shape above was built or tested. N3 is shown for a capture refused early; the scheduled-run
  case is argued from the code. The five minutes of N1 are played by moving the standby's time, not
  waited. Nothing ran on the Pi or a real plug.

## 16. Second delta review, head bc05f10e0 (2026-12-21)

Everything after 2cb552a1a: b4eecbb42 (the host's waits on the PC), 4138736b1 (the timed camera
switch-off), bc05f10e0 (N2, N3, words, phone page). Clean checkout of bc05f10e0 for the 20 suite runs; a
scratch copy of the same commit for the review's own tests and the variants; each with the review's own
target folder. Loopback stand-ins only.

New here: [`review3-worker-tests.rs`](qf-plugretry/review3-worker-tests.rs), installed by
[`review3.patch.py`](qf-plugretry/review3.patch.py). That script also puts a gate in front of the
stand-in PC, so that its port can be **closed** (connections refused), or accept and drop, or come back
as a new receiver on the same folder. The lane's stand-in can only be silent.

### 16.1 Verdict

**FIT WITH CHANGES.** The two large pieces are sound: no path was found that cuts a camera under a run
or a command, no RAW already on the Pi is lost by the switch-off, and a PC that refuses, drops or
restarts is waited for like a silent one. Three faults remain, all in what follows the switch-off's
edges. Each has a failing test, and each fix is a few lines.

| # | Must fix | Failing test |
| --- | --- | --- |
| D1 | **"Shut down camera" on a healthy camera whose plug is silent.** The cut is owed. If the camera comes back on USB first, or the plug answers once without switching, the debt ends, no failure stands and no time runs: the camera stays on for good | `review3_a_camera_that_wakes_after_the_button_is_not_left_on`, `review3_a_plug_that_refuses_an_owed_cut_after_the_button_is_asked_again` |
| D2 | **Disconnect after a fault takes the promised switch-off back without a word.** The page has just said "then Strehl switches it off". After Disconnect the message is "Disconnected", no time runs, the camera stays on, and "do not switch the Pi off" is gone although RAWs are held | `review3_a_disconnect_after_a_fault_does_not_leave_the_camera_on`, `review3_held_raws_are_said_after_a_disconnect` |
| D3 | **Words that stay after they stopped being true.** (a) "The camera was not switched off: ..." stays in `power.error` after the camera is off. (b) "The camera is left on: ..." stays after a new Connect. (c) With no failure standing, the message stays "Switching the camera off…" for ever, and no words say that the camera went off | `review3_no_stale_power_words_once_the_camera_is_off`, `review3_words_after_a_given_up_cut_and_a_connect`, `review3_the_message_after_a_switch_off_without_a_failure` |

**The fix shape was tried** ([`review3-suggested-fix.py`](qf-plugretry/review3-suggested-fix.py),
scratch copy only): five edits in `worker.rs`, one in `session.rs`. Without them 7 of the review's 23
tests fail; with them all 23 pass, in a run of the whole suite: 414 passed, 2 failed, 2 ignored
(MEASURED, `logs/review3-r3-lane.txt`, `logs/review3-r3-fixed.txt`). The two are the checker tests of
16.8. The lane may choose other fixes; the tests are what counts.

D2 is the one that matters most. It needs one press of a button that stands beside the warning, in the
very case the timer was built for. It does not arise after an unfinished group: there the failure
survives a Disconnect, so a new time begins (VERIFIED, code).

### 16.2 The paths to the cut (a)

| Path | Result | Ruling |
| --- | --- | --- |
| Under a run or a command | One worker thread; the timer is looked at only when idle, and returns while a command is waiting | Sound (VERIFIED) |
| A run started while the time runs | Not cut into (lane's test, 20 planes longer than the time) | Sound (MEASURED) |
| Reconnect as the time runs out | 24 tries, 20 ms apart round the moment: 9 reconnected first, 15 were switched off first. All 24 ended connected, powered and without a failure, and stayed so | Sound (MEASURED) |
| A group or frame still in the bridge | An uncertain exposure has the capture timeout as its floor. The new session is accepted only with an idle, empty camera; else one more capture timeout | Sound with the stand-in; the real bridge is unproven |
| A camera that answers nothing after a fault | Cut at once, without the floor | As at the base: the ruling of 2026-12-11 |
| **"Shut down camera"** after an unfinished group | Asks at once, without the floor (21 ms in the stand-in) | Acceptable: a person's act, and a refusal is not cut |
| **A new session that cannot be opened** | The bridge reads as silent, so the camera is cut at once, also from the button (MEASURED for the bridge, `review3_a_bridge_that_cannot_be_opened_again_reads_as_silent`; the cut itself DERIVED) | Acceptable, but `docs/native-capture.md` says the button "never cuts a camera that answers and refuses standby". Add this exception |
| Frames on the Pi | Kept through standby, cut and clean stop; delivered by the next Reconnect | Sound (MEASURED) |

**The opposite: on, and nothing decides.**

| State | Ruling |
| --- | --- |
| Lane's first: the camera wakes while its cut is owed | **The lane's text is wrong about when.** After a completed run a failure does stand ("Capture saved; studio power needs attention"), and the time begins again (MEASURED, passes). It is the button on a healthy camera that leaves none: **fault, D1** |
| Lane's second: the worker held about 160 s, a clean stop gives up at 90 s | Acceptable. The engaged record stays, and the watchdog cuts after the host has gone |
| Disconnect after a fault | **Fault, D2** |
| A clean stop while the PC is away, or after an unfinished group | It never switches the camera off itself: it still takes the old path ("PC transfer stopped", "Recover the camera before shutdown"). MEASURED: camera on, lamp off, engaged, record left. Acceptable, as at the base, **only because the watchdog cuts it**. That makes the watchdog part of the rig list |
| A healthy camera left connected, or after a healthy Disconnect | No limit, as at the base. Against the owner's rule ("not idle"). An item for the owner, not a fault of this lane |
| An unrelated failure after a healthy Disconnect (a refused export) | Starts the time, and the camera goes off (MEASURED). Acceptable: it is in the direction of the rule |

### 16.3 The standby memory (b)

Cleared by Connect, Reconnect, the on button, a run's first exposure, a USB sighting (looked for on
every idle tick) and the cut; the USB count is read again at the cut itself (VERIFIED). A camera that is
awake **and** on USB in the usual mode cannot be cut by it. The blind spot is a camera awake but not
seen: its cable out, or its USB mode changed. At the base that was limited to 90 s; now it has no limit.
Acceptable: such a camera is not doing work for the host, and the owner's rule asks for it to be off.
The record should say so.

### 16.4 N1 to N3 (c)

- **N1 closed** by the memory above; **N2** as asked: the debt stands, the other device is never
  switched, and the plug is cut when it is found; **N3** as asked, for all three kinds of run.
- **The camera's side of N3 is sound.** A run refused before its first exposure leaves the debt; one
  that fails after it has a failure, and so the time (VERIFIED, with the lane's tests).
- **The two rewritten tests lost nothing.** The first still asserts that another device is never
  switched, and now also the later cut. The drop table's three rows changed with the rule; that a debt
  never fires inside a run is still held by
  `an_owed_switch_off_is_dropped_by_a_new_run_and_never_fires_in_one`.

### 16.5 The PC's absence (d)

MEASURED at a twentieth of the host's times (60 s are 3 s):

| The PC | Result |
| --- | --- |
| **Refuses** connections for 60 s, from inside a group | Complete, 5 planes whole, nothing taken twice, one absence in the journal; longest gap inside a group 0.15 s |
| Accepts and drops them for 60 s | The same; 0.08 s |
| Refuses, then comes back as a **new receiver** on the same folder | The same; 0.09 s |
| Refuses for good | Fault at the limit, lamp off, camera off at its time, RAWs kept; Reconnect delivers all |
| Refuses at the last checks | Complete. Planes named unchecked: 2, 4, 6; planes whose check never came: 2, 4, 6. The journal's end is kept and said to be |
| Comes and goes at the last checks | The same planes, correct; journal delivered |
| Comes and goes all run (1 s in 9 there) | 16 planes complete, **about 1,270 s at the host's scale, 960 to 1,130 s of it absence (two runs)** |

- **A bound in sum?** There is none (the last row), and the lamp is on throughout. Ruling: acceptable.
  Planes are taken and saved, every wait is on the page and in the journal, Stop works, and a person's
  stack is worth more than the lamp's minutes. A bound in sum would throw away a run that is getting
  there. Tell the owner.
- **What the 60 s bound loses:** retakes of planes whose check comes later. The checks themselves reach
  the PC's journal if the receiver lives. The planes are named truly, at most 20 of them; the journal
  has all.
- **The changed assertion (1.31 s against 0.6 s).** It guards that no exposure inside a group waits for
  the PC. A request that held one up would do so for at least 3 s, so the new limit (3 s at real times)
  still finds what the test is about, and `held-lock` still fails it. The change is right. But 1.31 s
  was **not explained**, and a stall under 3 s at real times is now only printed. Three runs of the
  lane's real-limits test here: longest gap in any group 0.099 s, all pass. The 1.31 s did not come back
  (MEASURED, `logs/review3-real-limits.txt`).
- **Repeats, on main's receiver (VERIFIED, code; `receiver.rs` is the same in the lane and on main).** A
  registration repeated returns the registered run. A RAW repeated is hashed and answered
  `already_saved`. A journal append whose offset is not the file's length is answered `appended: false`
  and changes nothing; a whole journal must keep every line already there. The lane's lost-answer tests
  run against this receiver and pass.

### 16.6 Old against new (e)

- **The desktop on main reads the new state.** Main's own `capture-host.rs` was compiled into the test
  build and given two states this host produced: both parse, and `failure.message` and `power.error`
  arrive whole (MEASURED, `review3_states_for_the_desktop`). New fields are ignored.
- **It reads badly in one place.** The glance line is "{failure.message} at plane N. The M planes taken
  are kept." With the new message that puts "... do not switch the Pi off. at plane 5." into one line.
  Not a danger; fix it on the desktop with `failure.reason`. After a switch-off `failure.reason` holds
  the switch-off's words too, so it is not "the failure alone" as the lane's record says.
- **The desktop shows neither `power.error` nor the clock time.** A refused switch-off without a failure
  is seen on the phone page only (as R3 before).
- **An older receiver** is asked for nothing new (VERIFIED). The page is served by the host, so the two
  always match.

### 16.7 The words (f)

Every new sentence of the diff was listed and held against the states that can show it.

| Sentence | Ruling |
| --- | --- |
| "The camera stays on for 10 minutes so that you can reconnect; then Strehl switches it off." | True at the fault, and does not count down: after nine minutes it still says ten. The page adds the clock time; the desktop does not. After D2 it is broken by Disconnect |
| "A reconnect does not fetch frames that are still in the camera." | True; nothing anywhere promises otherwise |
| "N RAWs ... are kept on the Pi: do not switch the Pi off." | Present with every standing failure, before and after the switch-off. **Missing after a Disconnect (D2)** |
| "Strehl switched the camera off after 10 minutes without a reconnect. ..." | True. With no failure standing it is not said at all (D3 c) |
| "It was not connected, so its power was cut without standby." | Slightly untrue in one case: the camera was put in standby, and its plug then refused once |
| "The camera was not switched off: ...", "The camera is left on: ..." | True when set, not cleared (D3 a, b) |
| "The camera may still be on: another device answers ...", "... did not go to standby ...", "Manage power is off ...", "Strehl has no plug ...", the light's words, the PC's words, "the journal's end is kept on the host ..." | True in the states that show them |

### 16.8 Stability (g)

**The whole suite 20 times (MEASURED).** [`full20c.sh`](qf-plugretry/full20c.sh): clean checkout of
bc05f10e0, own target, one build, the test programs' hash the same before and after every run, tally in
[`logs/review3-full20-tally.txt`](qf-plugretry/logs/review3-full20-tally.txt). 395 tests a run. **17
runs: 393 passed, 0 failed, 2 ignored. 3 runs had failures.** Every test of the lane's own work and of
the review's earlier sets passed 20 of 20. While it went, the review's other builds and tests ran beside
it.

| Run | Failed | Whose |
| --- | --- | --- |
| 9 | `a_late_verdict_retakes_its_own_plane_and_late_ones_at_the_end_are_recorded`, `a_checker_killed_in_a_long_stack_is_still_given_up_on` | Older |
| 11 | `a_close_as_the_kept_time_ends_waits_for_the_hosts_own_release` | `hold.rs` and its tests are not in the lane's diff (VERIFIED) |
| 13 | `a_stalled_holder_is_told_truly` | Older: fails on the base (15.8) |

The two of run 9 needed a check, because the lane changed how a late check is counted. Compared with
2cb552a1a, in turns:

| Load | Runs of each | 2cb552a1a | bc05f10e0 |
| --- | --- | --- | --- |
| Six copies at once ([`flakes3.sh`](qf-plugretry/flakes3.sh)) | 72 | 0 failures | 0 failures |
| Eighteen copies and a disk load ([`flakes4.sh`](qf-plugretry/flakes4.sh)) | 108 | late verdict 84, killed checker 3 | late verdict 66, killed checker 0 |

Both fail on the older build, so neither is new (MEASURED). One reserve: the late-verdict test failed at
its line 427 in run 9 and at lines 431 and 436 under this load, so that exact assertion was not seen to
fail on the older build. A third, `ten_percent_more_load_never_turns_error_correction_off`, failed once,
beside the fix shape, and in none of these 360 runs. The ground there is the code: that stand-in never
reports an absence nor an error, so the lane's new lines change nothing for it (VERIFIED). These tests
wait on real time and deserve an item of their own.

**Variants (MEASURED).** A sample of the lane's, chosen here: `no-floor`, `never-cut`,
`memory-for-ever`, `refused-end`, `loss-unsaid`, `other-ends`, `run-never-drops`; `own-clock`,
`refusal-waits`, `no-limit`, `journal-is-fault`, `light-anyway`, `held-lock`. **13 of 13 caught**, by
the tests one would expect. Three of the review's own
([`review3-variants.py`](qf-plugretry/review3-variants.py)), on the whole suite:

| Variant | Caught |
| --- | --- |
| `usb-not-reread`: the USB count is not read again at the cut | Yes, by the first review's test |
| `first-exposure`: a run does not take the **camera's** debt | **Not by the lane's suite.** The code is right; without it an old debt cuts a camera that a later run was told to keep on. `review3_a_run_that_uses_the_camera_takes_its_debt` catches it: take it in |
| `under-a-command`: the timer does not look whether a command is waiting | No, by nothing. Low: a Reconnect that is waiting would switch the camera on again |

### 16.9 What to run on the rig, in this order (h)

After D1 to D3, with a test receiver and scratch settings, the lamp's new bulb in, somebody near.

| # | Do | It proves |
| --- | --- | --- |
| 1 | Host stopped by its service with the camera on and a fault standing (receiver stopped in mid-stack) | The watchdog cuts camera and lamp. Everything below leans on it, so it comes first |
| 2 | Read `0xd23c` and `0xd215` during a long single exposure, and during and after a four-shot group | Whether "busy" guards a single exposure, or only the capture timeout does |
| 3 | Receiver stopped in mid-stack and left stopped until the time is up; then started, Reconnect | Standby without the PC, plug off, RAWs kept on the Pi, then all on the PC, the lens back |
| 4 | The same with the network of the PC cut, not the receiver: no answer against refused | Both kinds of absence over the real link, and that the page says why it waits |
| 5 | A group broken on purpose (cable or bridge), left until the time is up | The real bridge opens anew after a broken group and takes standby, or the second time and the cut |
| 6 | After a standby the plug's network off for five minutes, then on; watch whether the body returns to USB by itself | An owed cut is made late and correctly; whether D1's case happens in nature |
| 7 | A stack of 20 planes or more with the PC away for 60 s twice, files compared afterwards | The common case: complete, whole, nothing taken twice |

**Still unproven after that:** a PC lost during the last checks at real times; a plug's address taken by
another device; the 40.9 s call bound on a real plug; a body that hangs in standby; days of idle
running.

### 16.10 Not verified

- Nothing ran on the Pi, with a real camera, bridge or plug, or against the installed receiver.
- The fix shape ran once in the whole suite, and is not a reviewed change.
- The headless page check was not repeated; the page's changes were read.
- The cause of the 1.31 s is unknown.
