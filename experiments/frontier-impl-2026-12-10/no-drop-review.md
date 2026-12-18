# Review of lane no-drop (2026-12-17)

Independent review of `impl/no-drop` at f0557029e (merge base with main 1f6300902), ledger row
`frontier-impl-review-no-drop-2026-12-17`; the lane's record is [no-drop.md](no-drop.md). Worktree
`C:\strehl-scratch\impl\wt\review-no-drop`, branch `impl/review-no-drop`. I did not write the change and changed no
product code. My drivers and results are in [no-drop-review/](no-drop-review/). No rig, no real host, no receiver:
the real `strehl-capture-headless --demo` as a scratch process, the hold fixture, and the review's loopback
stand-in host; every test desktop through `rig-night/launch.py` (scratch settings, library, LOCALAPPDATA).

Builds (debug, scratch targets, 4 jobs): the lane's desktop and `strehl-capture-headless` + `hold-fixture`
(f0557029e), and main's desktop (1f6300902, its own worktree and target). Timings are indicative only (debug
builds; host idle, cpu 0 to 20 % with my other runs beside them).

## Verdict

**Fit to integrate, after two small fixes (findings 1 and 2).** The fix does what it says: on its build no lens
move was lost in 100 passes where main loses the first move every time at once and at +10 s; switch off is
main, request for request. The two faults are in the queue's edges, not in the pass.

| # | Severity | Finding | Failing input | Where |
| --- | --- | --- | --- | --- |
| 1 | should fix | A queued request goes out with the revisions of the state as it is when it goes, so the host's stale-plan check ("State changed on another controller; review the current values and try again") can no longer refuse it: a plan change made meanwhile by another controller (a phone, a second desktop) is overwritten. Only Stop, Pause and Resume are checked by sequence; ordinary commands by revisions alone. | my unit test: `Mark start` sent with plan revision 3, `Mark end` queued behind it (made at 3); the host answers and another controller moves the plan to 7; the queued request goes out with plan revision **7** (VERIFIED, [review-tests.rs](no-drop-review/review-tests.rs), run included in `capture-client.rs` then removed). Suggested: replace a waiting request's revisions only by those this desktop's own request just caused, else keep its own and let the host refuse it. | `capture-client.rs` `take_waiting` |
| 2 | should fix | With the queue, `pending` stays true while anything waits, and the flight's Stop button is enabled only when `!s.pending` (`capture-flight.rs:2422`, `fresh = s.fresh() && !s.pending`). So Stop is greyed for as long as requests wait (up to 30 s each), although the queue would put a Stop ahead of them. On main a request was pending only for one round trip. | reading; not driven in the desktop | `capture-flight.rs` |
| 3 | note | The audit missed one silent drop on main: after a proof plane with a highlight group, the plan's base shutter is put back by `self.command(Exposure)` with no wait for idle (`capture-workspace.rs`, `Q::Highlight` `Sight::Complete`). Refused while another request is pending, the camera keeps the highlight shutter, which the next Start takes as the base. With the queue on it is queued, so fixed in passing; off, as main. | reading | as named |
| 4 | note | The new log lines go to standard error. A release desktop is a Windows-subsystem program (`main.rs`: `windows_subsystem = "windows"`), so started from the owner's shortcut its standard error goes nowhere: the lines exist only for desktops started by the control helper (which keeps them beside the session file). For the owner's own desktop, the next A2 will leave no line. | reading | `capture-outbox.rs` `log` |
| 5 | note | Requests a pass's tools send (the survey's switch to single shots, the test pair, the survey run) are not "owned" by the pass, so a Stop of the calibration does not take them out of the line if they are waiting then; they go out after the Stop. Only the sweep's, search's, light's and return's own requests are dropped. Window: while they wait (normally one round trip). | reading (ARGUED) | `capture-pass-requests.rs` `pass_command`; tools' `self.command` |
| 6 | note | A3a is the host's (`desktop_for`), reproduced 6 of 6 (lane 3, main 3). The desktop alone could avoid it on a clean close: the host already accepts `hold_desktop` with an empty list of names and replaces the desktop's names with it, so the closed desktop would no longer be chosen; the agent never sends it at close. A killed desktop still needs the host to change. | below | `hold.rs` `desktop_for`, `desktop_seen`; `hold-desktop.rs` heartbeat |

## A. Cells on the real headless demo host

Each run: a fresh scratch host with one desktop Heating hold (fixture; host wait 41 s), a fresh test desktop,
`calibrate` at the offset after the launch began, the host read for 14 s. Driver [cell.py](no-drop-review/cell.py).
"Moved" means a focus move reached the host; the lane's build moved within 1.0 to 2.8 s of the call in every run.

| Pass started | Slow registry (2 GB, 32 runs) | Empty registry |
| --- | --- | --- |
| at once (+1.0 to 1.5 s) | 10 of 10 moved (first move 1.89 to 2.10 s), held | 10 of 10 (1.82 to 2.12 s), held |
| +3 s | 10 of 10 (1.26 to 1.36 s), held | 10 of 10 (1.04 to 1.31 s), held |
| +6 s | 10 of 10 (1.24 to 1.52 s), held | 10 of 10 (1.24 to 1.51 s), held |
| +10 s | 10 of 10 (1.59 to 2.07 s), held | 10 of 10 (1.28 to 2.77 s), held |
| lens move through the desktop, then the pass 0.5 s later (+3 s) | 10 of 10 (1.25 to 1.55 s), held | 10 of 10 (1.24 to 1.32 s), held |

**100 of 100 passes moved and held; no move lost, no hold request lost, no pass refused** (MEASURED). Every log
shows the stand sent, the first move queued behind it, both accepted, and the host's hold request addressed to this
desktop.

Switch off (lane's build, `STREHL_REQUEST_QUEUE=off`) and main, with the 2 GB slow registry, 3 runs each: at once,
+10 s and with a lens move first, **every run lost the first move** on both (18 of 18), held, and was accepted:
off behaves as main. Without holds (the stand-in host, night 9's input), the request traces of the lane on, the lane
off and main are byte-identical: 68 commands, same SHA-256, 2 runs each ([trace.py](no-drop-review/trace.py)).
The desktop log has the timed lines on and none off (VERIFIED in the runs' logs).

## B. The queue's dangers

- Stop or a release kept behind moves: Stop and the releases go ahead of every ordinary request waiting, never ahead
  of the one already sent; a Stop takes the waiting ordinary requests with it (code, `Outbox::push`). But see
  finding 2: the Stop button itself is off while anything waits.
- A queued request after its pass stopped: the pass's own are dropped (`drop_owned` on `pass_ended`); its tools'
  are not (finding 5). After a capture started: an ordinary request is refused by the host while the capture runs
  (`!command_pending && !phase.active()`), and Stop/Pause/Resume carry their old sequence, which the host checks:
  the lane's "a Stop never reaches a later capture" holds (VERIFIED, `session.rs`). After the plan changed: it acts
  on the new plan (finding 1).
- A request that waits out 30 s: not sent; its caller gets "Not sent: it waited over 30 s behind earlier
  requests" and the command error line says so (code).
- 17 requests: the 17th is refused with "16 control requests are waiting for the camera host already; wait for it
  to answer" (code; the lane's unit test).
- The host going away: requests wait up to 30 s and then are not sent; one made during a short outage goes out
  when the host returns (a mark at a lens position the owner no longer sees). Note.
- Coalescing and jog keys: the same command twice in a row while it waits is kept once. Jog keys and the rail's
  focus are off while anything is pending (`capture-rail.rs` `keys` needs `editable`, which includes `!s.pending`;
  `flush_focus` returns while pending), and a frame's key repeats are the same `Jog` command, kept once: at most one
  more jog after the key is released. No run-on (VERIFIED from code; not timed in the desktop).

## C. The pass's new rules on ordinary passes

Twenty passes on the lane's build and twenty on main against a stand-in host that needs the aperture step first
(no lens name, so the owner's preferred f/8 applies; f/5.6 at start; [fakehost_ap.py](no-drop-review/fakehost_ap.py)):
**all 40 went aperture, 67 moves, the test pair's switch, and the same stage; the request sequence is identical, one
SHA-256 for all 40.** A move refused for a passing reason now ends the pass at once; on main the same refusal ended it
after 40 s ("The lens did not reach its position"), since the sweep never resent, so no pass main would have
completed now fails (ARGUED from code). The change of behaviour is elsewhere: a stand the host refuses now stops a
pass when a hold says "if it fails: do not start"; on main the pass ran unheld. That is a choice for the owner.

## D. A3a

- The host's rule (`hold.rs` `desktop_for`): of the desktops that called within 15 s (`desktop_fresh`) and run the
  hold, the one first seen. A closed desktop stays eligible for 15 s and, being older, is chosen.
- Reproduced with my driver (two desktops in turn on the same settings, the first shut down through the control
  helper, the pass 3 s after the second's launch): **"the desktop did not answer in time" 3 of 3 on the lane's
  build and 3 of 3 on main**; the pass went on unheld and swept. The lane's log names the request "to desktop
  3bc63879" while "this desktop runs its holds as desktop 1af6598d": the cause is readable from the log.
- The desktop alone (finding 6): `desktop_seen` replaces a desktop's names with what it sends, and `desktop_for`
  skips a desktop with none; the agent's heartbeat sends `hold_desktop` with its names, but nothing is sent at a
  close. A clean close sending an empty list would avoid it; a killed desktop needs the host (shorter freshness for
  a desktop that has stopped calling, or the newest instead of the oldest).

## E. The audit, checked against the code

Listed as safe, VERIFIED: jog keys (`editable` includes `!pending`); the rail's focus and drags (`flush_focus`
returns while pending); the Stop/Pause buttons (off while pending; finding 2); the aperture step (waits for `idle`);
Start (preflight "A focus move is pending or in flight", `capture-preflight.rs:42`). Listed as dropped, VERIFIED on
main's code: the sweep's move, the search's move, the light's switch (`P::Light` sends once, then `sent: true`), the
return's exposure in a same-frame race. Not settled: the step calibration's switch (`calibrate()` refuses while
pending before it, so only a full channel or a send in the same frame could drop it). Missed: finding 3.

## F. N7, indicative

Gaps between the capture client's state reads during the sweep (stand-in host's log, 23.5 s sweeps, 130 to 133
reads): longest 0.303 / 0.297 s on, 0.297 / 0.296 s off, 0.296 / 0.297 s main. No difference. UI frame times and
jog-key bursts were not measured (no input-script run); the owner's return stopped timings at 19:00.

## G. The log lines

Each line has a local clock time to the millisecond and the request's short id: sent, queued, accepted, refused,
not sent, each host hold request with the desktop it was addressed to, each answer posted. Of the lane's four ways
to a pass with no hold row, the log tells three apart (a refusal at the send, a refusal by the host, an accepted
stand with no host request after it); the fourth (no stand asked, no enabled hold or no capability) shows only as
the absence of a `hold_stand` line, which a line of its own would make plain. And finding 4: the owner's own
desktop does not keep these lines.

## Tests

| Command | Exit | Result |
| --- | --- | --- |
| `cargo test --locked -p strehl-ui` | 0 | 1,980 passed, 0 failed, 63 ignored |
| the same, `STREHL_REQUEST_QUEUE=off` (my test included, returns at once off) | 0 | 1,981 passed |
| `cargo test --locked -p strehl-ui no_drop_review_tests -- --nocapture` (finding 1) | 0 | 1 passed: plan revision 3 -> 7 |

Not checked: the rig; release builds; UI frame times; jog bursts in the desktop; the lane's mutation check; clippy
and fmt (no product code changed here); multi-stack features.

## Second pass (lane head d5138c1c6, 2026-12-17, 19:20 to 20:00)

The lane answered the first pass (d5138c1c6, its record sections 9 and 10) and added the leaving message
(7d1237b5f, `STREHL_HOLD_LEAVING`). This worktree was brought to its head (`git merge --ff-only impl/no-drop`). Built
here (debug, scratch target, 4 jobs): the lane's desktop, `strehl-capture-headless` and `hold-fixture`. Main's
behaviour is candidate 18's package (`impl\integration\c18\package2\Strehl.exe`, SHA-256 876946e8...74c9bc, checked
before use; a release build, so its close times are not comparable to the debug lane's). Drivers:
[leave.py](no-drop-review/leave.py), [cell.py](no-drop-review/cell.py) (`two`, `leaveoff`),
[trace.py](no-drop-review/trace.py), [proof_shutter.py](no-drop-review/proof_shutter.py),
[review-tests-2.rs](no-drop-review/review-tests-2.rs) (included in `capture-client.rs` for the run only); records in
[runs2/](no-drop-review/runs2/). No rig, no real host, no receiver, no installed Strehl; host idle (idle_s over
32,000).

**Verdict: fit to integrate after one fix (finding A).** The queue, the revisions rule, Stop at all times, the log
file and the leaving message do what the lane says in every case I ran. Finding A can drop an owner's release; B is
a narrow race on the host's side; C corrects this review's own first-pass finding 3, which the lane took over.

| # | Severity | Finding | Failing input | Where |
| --- | --- | --- | --- | --- |
| A | should fix | While a calibration pass or its tools run, `submit` tags **every** request with the pass's number (`pass_requests::owner`), not only the pass's own, and `drop_owner` drops every waiting request with that number, of any kind. A release the owner presses during a pass (Release now, Release standing, Retry, Release lost), waiting behind the request in flight when the pass ends or is stopped, is therefore not sent ("not sent: the calibration ended"): the hold stays held. Nothing that shoots or moves is affected. | reading (VERIFIED): `capture-pass-requests.rs:43` `owner`, `capture-workspace.rs:4031` `submit`, `capture-outbox.rs:247` `drop_owner`. Fix: tag only `Kind::Ordinary`, or never drop `First`/`Stop`. | as named |
| B | note (host) | The revisions rule can still be fooled, but only through the host: `remote.rs` `command_route` runs `dispatch(request)` and then reads `state()` separately, so another controller's change can land between them and appear in this desktop's reply as if this desktop had caused it. A request queued behind then goes out stamped past that change and the host accepts it. | my unit test `review2_reply_already_past_another_change`: A made at plan 3, its reply shows plan 5 (another controller's change folded in), C made at 3 goes out at **5** (VERIFIED). The two orders asked for hold: A then B seen on a poll, C goes at 3; B first, A refused, C goes at 3 (VERIFIED). Window: microseconds between the host's dispatch and its state read. Fix belongs in `strehl-capture` (the reply's state read under the dispatch). | `strehl-capture/src/remote.rs` `command_route`; `capture-client.rs:1058` `take_waiting` |
| C | correction | **The proof plane claim is wrong, mine included.** After a test run with its own shutter (the proof plane's highlight run is `capture_positions` kind `test` with `shutters: [highlight]`), the host itself sets the camera back to the shutter it found (`worker.rs` `capture_program`: "Every run leaves the camera at the shutter it found"). So a refused put-back by the desktop changes nothing; the next Start takes the base shutter. The desktop's put-back and its comment ("The camera keeps the highlight group's shutter") are redundant on this host. | MEASURED on the demo host built here: base 1/5 s (65541), a one-position test run at 0.6 s (393226): the journal shows `exposure_intent` 393226 then 65541, and the state reads 65541 after ([proof.json](no-drop-review/runs2/proof.json)). Not measured on the Pi's installed host or candidate 18's host build. The owner need not be told the installed build shoots stacks at the highlight shutter. | `capture-workspace.rs:2889`; `strehl-capture/src/worker.rs` `capture_program` |
| D | note | The refused-stand words say why but not what to do: "Heating: the hold request was not taken: {host's reason}. The calibration stopped, as a stack would not start (if it fails: do not start)", and "...: the hold request could not be made: {why}; the calibration did not start". Some host reasons carry advice ("try again when that is done"); "The holds settings cannot be read" does not. A last clause naming the way out (retry the hold in Holds, or set it to shoot and mark) would close it. | reading | `capture-pass-requests.rs:94`, `:159` |
| E | note | After a Stop of the calibration, its stand already in flight still applies: the hold is held with the pass stopped (as on main: the stand is the host's from then on). | [stopq runs](no-drop-review/runs2/): stand accepted at +3.5 s after the Stop, Heating held | host's stand |

### Against what the lane said

| Item | Result | Label |
| --- | --- | --- |
| 1 Revisions | holds for both orders; fooled only by the host's non-atomic reply (B) | VERIFIED (unit tests) |
| 2 Stop, Pause, releases while requests wait | `takes_first()` is used only by Stop now, Stop..., Pause, the five hold-row releases (Release standing, Release now, Retry, Dismiss, Release lost) and the desktop's own Stop of its run (`capture-workspace.rs:1093`); Resume and everything that shoots or moves still need nothing pending. Retry re-applies a hold (an appliance, not the camera). Not run in a real capture: only the lane's unit test stands for Stop during a capture with requests waiting. | VERIFIED (code); real desktop not shown |
| 3 Proof plane shutter | the claim is false on this host (C) | MEASURED |
| 4 Log file | own thread, `sync_channel(4096)` with `try_send` (a full line is counted, never waits); a folder that cannot be written drops lines and retries the open each batch; turned over past 1 MiB to `capture-requests.1.log` (replaced), so about 2 MiB at most; flushed at a headless close and in the window's `on_exit` (`app.rs:3211`, 0.5 s at most); no file off (every caller of `log` runs only with the queue on). Lines: commands in at most 120 characters; the desktop's hold definitions are only by-hand or outlet holds (`ui_hold`), so no program and no key can appear; the connection is "configure the connection". The owner's `%LOCALAPPDATA%\Strehl\logs` **does not exist** (checked 19:22: no file written there by any lane or review run). | VERIFIED (code, folder) |
| 5 Nothing waiting goes out after a Stop or the pass's end | host suspended, pass started (stand in flight, first move queued), `stop_calibration`, host resumed: "not sent focus {target:57499}: the calibration ended", **no move reached the host** in 12 s, 2 of 2 | MEASURED |
| 6 Leaving message | below | MEASURED |
| 7 Off = main | both switches off against candidate 18, night 9's input on the stand-in host: 68 commands, one SHA-256 for all four runs, the same as the first pass's main and lane traces | MEASURED |
| 8 Suites and checks | `cargo test -p strehl-ui`: 1,993 passed, 0 failed, 63 ignored, exit 0, on and with both switches off; clippy `--all-targets -D warnings` exit 0; fmt exit 0; `check-defaults.py` exit 1 with 14 undeclared as on main, 365 found, both new switches declared | MEASURED |
| 9 The words | they say why (the host's reason); what to do is left to that reason (D) | VERIFIED (code) |
| 10 Merge with cap-words | `git merge-tree --write-tree --name-only`: main + `impl/no-drop` clean; main + `impl/cap-words` (1412ead6e) clean; the two together: **one conflict, `crates/strehl-ui/src/capture-client.rs`** (content); `capture-holds.rs` and `scripts/check-defaults.py` auto-merge. Nothing resolved; `wt\integration` not touched. | VERIFIED |

### The leaving message (item 6)

All on the real headless demo host, one desktop Heating hold through the fixture, host wait 41 s, desktops only
through the launcher. Close times are indicative (debug lane against release candidate 18).

| Case | Lane, on | Lane, `STREHL_HOLD_LEAVING=off` | Candidate 18 |
| --- | --- | --- | --- |
| close, reopen, calibrate 3 s later (3 runs each) | **held 3 of 3** | "the desktop did not answer in time" 3 of 3 | the same 3 of 3 |
| (a) kept hold, clean close, reopen, next Start | close 2.22 s; no alert; next stack takes a fresh hold, no marks | 2.40 s; the same | 0.95 s; the same |
| (b) give-back refused at close | lost-desktop alert at +18.3 s | +18.4 s | +18.7 s |
| (c) A and B open, A closes, B calibrates 3 s later | host asks B, **held** | host asks A (closed): failed after 41 s | the same failure |
| (d) A closes during a capture with its hold | row unknown at +14.6 s, capture runs on, no alert in 60 s | +11.5 s, the same | +12.2 s, the same |
| close with the host unreachable (suspended) | **11.69 s** ("leaving heartbeat not confirmed in time") | 8.82 s | 8.79 s |

- The leaving step adds about 2.9 s to a close with the host unreachable, within its 3 s; nothing measurable when
  the host answers. A second close skips it (`closed_again` sets `left`; code).
- Kept holds: on every build the clean close gives the hold back and the next Start holds again with no alert, so
  "adopted" does not happen on candidate 18 either; the leaving message changes nothing there.
- The host (read): `desktop_seen` replaces a desktop's names and its last call time; `desktop_for` takes, among
  desktops that called within `desktop_fresh` (15 s) and list the hold, the one first seen; `desktop_fresh` reads
  only the last call time, so a desktop that has left (names empty) is still "fresh" for releases addressed to it
  (`to: Some(d)`), which is right for a release of a hold it held. The leaving heartbeat refreshes the last call
  time once more; nothing else reads the names.
- (e) Session end, read only: log-off, shut-down and sleep are handled by the holds agent's notice window
  (`hold-notice.rs`: `WM_QUERYENDSESSION`, `WM_ENDSESSION`, `PBT_APMSUSPEND`), which gives holds back; the leaving
  post is started only from the window's close and the headless shutdown (`leave_pending`), so it does not run at a
  session end and cannot delay it. After a restart the host's 15 s have long passed. ARGUED from code, not run.

Not checked: the rig; frame times and smoothness (the integration lane's part); a real capture with requests
waiting when Stop is pressed (unit test only); the Pi's installed host for finding C; release builds of the lane;
the lane's mutation check; the capture fixtures with both switches off (traces only).

## Third look (lane head 945f2580b, 2026-12-17, 20:36 to 21:05)

The fix for the second pass's finding A, the new words, the corrected record (sections 2, 9, 10, 11), and the trial
merge's hand-resolved hunk. Worktree fast-forwarded to 945f2580b. Built in scratch (debug, 4 jobs; no quiet flag
seen); the trial merge read with git only (`impl/integration` 8c2a06f30, merge 96f3ad656); `wt\integration` not
touched. Files: [stoprel runs](no-drop-review/runs3/), [registry_stat.py](no-drop-review/registry_stat.py).

**Verdict: fit to integrate.** Finding A is fixed and shown on the real headless desktop. What remains are notes;
one of them (T1) is a wrong pointer in the new words for the owner's own heating hold.

| # | Severity | Finding | Failing input or fact | Where |
| --- | --- | --- | --- | --- |
| T1 | should fix (words) | For a hold whose program the **desktop** runs but whose definition is in the camera host's file (the owner's Heating: `on: desktop`, `on_fail` in the host's `holds.json` on the Pi, its programs in the PC's `holds.json`), the next step reads "let it shoot and mark in the settings file on the machine that runs it". The machine that runs it is the PC; the setting is in the host's file. The owner would open the wrong file. Say "in the camera host's holds file" (or name the key, `on_fail`). | reading: `stand_next_step` tests only `defined == "ui"`; for `defined == "file"` the text names "the machine that runs it" | `capture-pass-requests.rs:66` |
| T2 | note | The control interface's `capture_command` returns "applied" when the request is put in line; if it is ordinary and still waiting when a calibration ends, it is then not sent (the line and the log say so, the caller does not). On main the same call was refused synchronously. A driver (the rig's) must read the log or the state, not the call's answer. | the lane's own table, section 11; code | `capture-client.rs` `send_in_order` |
| T3 | note | "Not sent, as the calibration ended: hold_dismiss {...}" shows the command's raw words. Dismiss dropped is harmless (the alert stays, Dismiss again), but the words are a log's, not the owner's. | the lane's table and test | `capture-pass-requests.rs` `pass_ended` |
| T4 | note | Of the two guards for A, only the second (`drop_owner` skips Stop, Pause and releases) is under test (`a_pass_end_never_takes_out_a_release_or_a_stop` builds owned release items directly); the first (`send_in_order` leaves them without the pass's number) can be removed without a test failing. Not a weakness of behaviour (either keeps the release), only of the test net: a test that a release made during a pass carries no owner would pin it. | reading | `capture-client.rs` `send_in_order`; `capture-outbox-tests.rs` |

### The items

1. **A fixed.** MEASURED on the real headless demo host with the hold fixture, lane build, 2 of 2: host suspended,
   `calibrate` (stand in flight, first move queued), the owner's `hold_release_standing` through the control
   interface (queued ahead of the move), `stop_calibration`, host resumed. Log: "not sent focus {target:57499}: the
   calibration ended", then "accepted hold_release_standing"; **no move reached the host** in 15 s. By code, Stop
   (`Kind::Stop`), Pause, Release standing, Release now, Release lost and Retry (`Kind::First`) are never tagged and
   never dropped; Dismiss and every other owner control (`Kind::Ordinary`) are dropped at a pass's end and named on
   the workspace's line. Nothing that shoots or moves goes out after a Stop: the pass's moves, light and exposure
   are ordinary and owned (VERIFIED, code and the two runs). Both guards: T4.
2. **The words** (`capture-pass-requests.rs`), as shown:
   - hold request refused, a hold says "if it fails: do not start", made on this desktop: "{names}: the hold
     request was not taken: {host's reason}. The calibration stopped, as a stack would not start (if it fails: do
     not start). Put the hold right, or tick “If it fails, shoot and mark the stack” in its settings, then calibrate
     again". The quoted label is the hold editor's own checkbox (`capture-holds.rs:801`): true.
   - the same, the hold from a settings file: "... Put the hold right, or let it shoot and mark in the settings file
     on the machine that runs it, then calibrate again": T1.
   - the request could not be made: "{names}: the hold request could not be made: {why}. The calibration did not
     start. Calibrate again once the camera host answers": true for the queue full or the connection closed.
   - every hold "shoot and mark": "... The calibration goes on unheld (if it fails: shoot and mark)": true.
   No em dash in any (the lane's test checks it).
3. **The proof plane.** Withdrawn in the audit row (section 2) and section 10 with this review's measurement. The
   queued put-back is main's `Exposure` command, sent later instead of refused: it carries its own revisions, so a
   change of exposure made since by another controller makes the host refuse it as main's would; an exposure change
   the owner makes after it is queued behind it and wins; a capture started meanwhile refuses it (ordinary commands
   need the host idle). It can do nothing main's could not. ARGUED from code.
4. **The wait between queued requests.** VERIFIED from `run()` on main (fc01d44fc) and the lane: after every
   request main clears `pending`, sets `receiver_due` to now, then polls the state, fetches the preview if new, runs
   the receiver round and the history round, and only then reads its channel again; the lane takes the next waiting
   request at the same point. So a queued request waits one loop round, which main's next request waited too:
   **nothing is added by the lane**. With the receiver running, the round's own cost is its status call (loopback)
   plus the registry's stat pass; on the owner's registry (1,497 entries, 4,491 stats) that pass took 22 to 29 ms
   (MEASURED with Python's `os.stat`, read only; indicative of the Rust call). On the owner's PC the round also holds
   the state poll and the preview fetch from the Pi over the network, also as on main. So: no added wait; the wait
   that exists is main's and is tens of milliseconds plus the Pi's round trip.
5. **The merge** (read only). The hand-resolved hunk puts no-drop's `outbox` after cap-words' `cap_marks` in
   `struct Snapshot`: independent fields, order immaterial. In the merged `run()`: the request is taken (`got`),
   posted, its answer recorded (`described`, `caused`, the log line) and `receiver_due` set; then the state poll,
   the preview, the receiver round with cap-words' journal read before the status call, the history round; then the
   next request. The order is right (VERIFIED). Cap-words' read runs only while the host shows a hold ended by its
   cap and not every mark is found; it reads only a journal's new bytes, up to 64 MiB each, from at most seven runs
   (the one being written, three completed, three stopped). A case beyond 68 ms can be built: the first round after
   a cap with seven large journals on a cold disk reads up to 448 MB once, which takes seconds on a spinning disk
   and delays a waiting request (and the state poll) by as much, once (DERIVED). With journals of the owner's size
   (1.7 MB for night 9's 960-RAW tile) it is about 12 MB, tens of milliseconds. ARGUED; not run.
6. **Checks** (MEASURED, each "Compiling strehl-ui" seen): `cargo test --locked -p strehl-ui` 1,996 passed, 0
   failed, 63 ignored, exit 0; the same with both switches `off` 1,996 passed, exit 0; clippy `--all-targets -D
   warnings` exit 0; fmt exit 0.

Not checked: the rig; smoothness and frame times; a real capture with a Stop waiting; the merged suites (the
integration lane runs them); the cap-words read timed on a cold disk.
