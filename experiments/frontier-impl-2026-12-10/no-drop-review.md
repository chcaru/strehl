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
