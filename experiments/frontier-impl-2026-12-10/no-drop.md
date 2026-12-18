# Lane no-drop (2026-12-17): no control request lost without a word

Branch `impl/no-drop` from main 1f6300902 (candidate 18's second cut), worktree `C:\strehl-scratch\impl\wt\no-drop`.
Ledger row `frontier-impl-no-drop-2026-12-17`. Brief: the root's message of 2026-12-17 after the review's fourth pass
([closeup-cal-review.md](closeup-cal-review.md), "Fourth pass"). Scripts and results in [no-drop/](no-drop/). strehl-ui
only. No request to the real host, the receiver or the rig; the real `strehl-capture-headless --demo` only as a scratch
process; the hold fixture only. Every check here is author-run; an independent review follows.

Three commits: the queue (sections 1 to 8), the leaving heartbeat (section 9), the review's fixes (section 10). Where
section 10 changes what an earlier section says (the revisions a waiting request goes with; Stop and releases
while requests wait; the log's file), section 10 wins.

## 1. What was built

| File | What |
| --- | --- |
| `crates/strehl-ui/src/capture-outbox.rs` (new) | The switch, the line of waiting requests (`Outbox`), each answer kept by id, the log lines |
| `crates/strehl-ui/src/capture-client.rs` | `Connection::send_in_order`, `command_owned`, `drop_owned`; the client thread takes requests from the line (`take_waiting`); `Snapshot::outbox`, `Snapshot::outcome`, snapshot field `queued_requests`; the logged hold poster |
| `crates/strehl-ui/src/capture-pass-requests.rs` (new) | The calibration pass follows its hold request and its moves (`stand_for_pass`, `pass_command`, `pass_answers`, `pass_ended`) |
| `crates/strehl-ui/src/capture-workspace.rs` | Wiring only: `start_pass` asks through `stand_for_pass`; the sweep's, search's, light's and return's requests through `pass_command`; answers read once a frame; waiting requests dropped when the pass ends or is stopped |
| `crates/strehl-ui/src/capture-outbox-tests.rs`, `capture-pass-requests-tests.rs` (new) | Unit tests (section 6) |
| `scripts/check-defaults.py` | `STREHL_REQUEST_QUEUE` declared |

**Switch:** `STREHL_REQUEST_QUEUE`, on by default as a bug fix; only `off` (any case) turns it off. Off, every path
is main's: one request at a time, a second refused with "Wait for the previous control request", nothing followed,
no log lines (section 6 shows the request traces off equal to main's).

**New fields and functions** (for the next lanes): `Snapshot::outcome(id) -> Option<Option<&str>>` (none yet; accepted;
refused or not sent, with why); snapshot field `capture.queued_requests` (the waiting requests' words, only while some
wait); `Connection::command_owned(request, owner)` and `Connection::drop_owned(owner, why)`; `outbox::on()`.

## 2. The audit: every sender of a control request (task 1)

All requests from the desktop to the camera host go through one function, `Connection::send`
(`capture-client.rs`), by `Connection::command` (camera commands), `configure`, `start_receiver`, `storage` and
`handoff`. On main `send` refuses any request while one is pending ("Wait for the previous control request"), and
also when the client's channel (capacity 2, shared with cadence wakes) is full ("Capture connection is
unavailable"). `pending` is cleared only when the client thread has posted the request, so it lasts as long as the
client thread's current round: a state read, the live preview, the receiver's status, the stored-runs history every
5 s. VERIFIED from code.

The one path that is not `send`: the desktop's **answers to the host's hold requests** (`hold_result`) and its
heartbeat (`hold_desktop`) are posted by the holds agent on its own thread with its own HTTP client
(`strehl_capture::hold::desktop::http_poster`); they are never refused for a pending request. The agent learns of
requests only from the client thread's state reads (`holds.observe`), so a busy client thread delays them; the host
waits `timeout_s` x 2 + 15 s (41 s on the rig). VERIFIED from code.

What happens on main when a request is refused because one is pending (VERIFIED from code unless marked):

| Sender | Matters to | Waits for idle first? | Refused on main |
| --- | --- | --- | --- |
| Hold stand at a pass's start (`start_pass` -> `stand_for_calibration`) | heating | `start_pass` refuses to start while pending ("The camera is not ready"), so `send` cannot refuse it for a pending request; it can for a full channel | **dropped**: error line only, the pass runs unheld with no row |
| Hold stand / release of "Measure this hold" (`hold_measure_do`) | heating | yes (`poll_hold_measure` returns while pending) | error line (a same-frame race only) |
| Release standing on leaving Capture | heating | yes; the leaving flag is kept until idle | resent; then error line |
| Release now, Retry, Release lost, Dismiss (hold rows) | heating | buttons refused "Wait until the camera host answers" | reported (words on the row) |
| Releases at the cap, between stacks, at a close | heating | host-side, or the holds agent at a close (own HTTP) | not `send` |
| Host's hold requests answered (`hold_result`), heartbeat | heating | agent's own thread | not `send`; failures were logged nowhere |
| A capture's hold | heating | taken by the host at Start; answered by the agent | not `send` |
| Sweep's and search's focus moves (`poll_pass`) | picture | **no** | **dropped**: error line only, then 40 s, "The lens did not reach its position" (the review's finding; section 4) |
| Pass's light on (`P::Light`) | picture | no | **dropped**: the pass waits for a light that never comes on, with no time limit (ARGUED from code: no deadline in that stage) |
| Pass's return: exposure put back, lens back | picture | yes (`idle`) | exposure: dropped in a same-frame race, the pass then waits without end; lens: resent every 5 s |
| Aperture step (fill queue) | picture | yes (fill queue waits for `!pending`, X57) | not refused |
| Survey, test pair, aperture arms (`tools::Calibration`) | picture | yes | reported: the stage fails with the words |
| Step calibration's single-RAW switch (`start_calibration`) | picture | no | dropped: error line, then the switch's time limit |
| Test shot, proof picture, proof plane, guide frames, lamp check, stillness probe | picture | yes | reported: refused with words, or retried (proof plane, 10 times) |
| Stillness check's magnifier put back | picture | no | dropped: error line only |
| Proof plane's base shutter put back after its highlight group (`Q::Highlight`; missed here, raised by the review's first pass) | picture | no | dropped: error line only. **Claim withdrawn** (section 11): it was said that the camera then keeps the highlight shutter and the next stack takes it as its base. Wrong: the highlight run is a `test` run with its own shutter, and the host puts the camera back to the shutter it found (`capture_program`); measured on the demo host by the review's second pass. A refused put-back changes nothing. |
| Outline (`pending_subject`), highlight plan (`pending_highlight`) | picture | yes | error line (a same-frame race only) |
| Start (`start_capture`, preflight) | both | preflight blocks while pending ("A focus move is pending or in flight") | reported |
| Stop, Pause, Resume (flight buttons) | both | buttons off while pending | reported |
| Stop of a survey or probe the desktop stopped following | both | yes | resent until sent |
| Plan sends (step, settle, retakes, warm-up, power plan, sentinels), marks, jog, Go to marks, exposure, aperture, magnify, ROI | picture | buttons off while pending; marks and focus queue wait for `!pending` | reported (error line) |
| Control interface `capture_command`, rig menu commands | both | no | reported to the caller |
| Connection, receiver, storage, hand-off buttons | neither | buttons off while pending | reported |

So the requests main **drops in silence** are the automatic ones that do not wait for idle: the sweep's and
search's moves, the pass's light switch, the step calibration's switch, the magnifier put back, and (through a full
channel or a host refusal, below) the pass's hold stand. Everything a person presses is refused with words.

## 3. Rig day 10's three events (task 2)

- **C1a** ("The lens did not reach its position", no move): **VERIFIED** (the review's fourth pass) and reproduced
  here on main 2 of 2 at once and 2 of 2 at +10 s (section 4). The stand is pending until the client thread posts
  it; the sweep's first move comes the next frame, is refused, and is never sent again.
- **A3a** (the row `unknown`, `failed: the desktop did not answer in time` 41 s after the pass's start, the hold
  program running nothing): **DERIVED from code, reproduced on scratch 2 of 2 on main** (section 4, cell
  `handover`). The host sends a desktop hold request to one desktop: of those that called within the last 15 s
  (`desktop_fresh`) and run the hold, the one connected longest (`desktop_for`, `hold.rs`). A desktop that has just
  closed stays in that list for 15 s and, being older, is chosen over the new one: the request goes to a desktop
  that no longer reads it, and the host fails it after `timeout_s` x 2 + 15 s. On the rig A2's desktop ran from about
  12:01:0x to after 12:02:29 and A3a's desktop started about 12:02:39; A3a's stand at 12:02:48 failed at 12:03:30
  (42 s). On scratch: the first desktop shut down, the next launched and `calibrate` 2.7 s after the close: the
  request went to the closed desktop's id, row `unknown`, "the desktop did not answer in time" at +41.9 s, both runs.
  With this lane's build the log names both ids (section 4). **This is not a lost request of the desktop and this
  lane does not change it**: the choice is the host's (`strehl-capture` `hold.rs`), and the closing desktop does not
  tell the host it has gone. Both are outside strehl-ui; see section 8.
- **A2** (a pass that ran with no hold row at all): **UNVERIFIED**. The code allows four ways, each leaving only the
  workspace's error line (overwritten by the next request's success): the stand refused by a full channel
  ("Capture connection is unavailable"); refused by the host synchronously (`Holds::stand`: "Holds are being applied
  or tested", "A capture's holds are applied", "<hold> is being released", settings unreadable); accepted by the
  host with nothing to apply; or not asked for because the snapshot showed no enabled hold or no `hold_stand`
  capability. The rig's 77 s without a row excludes a request sent to a gone desktop (that fails at 41 s). Nothing
  recorded says which. With the fix on, the first two end the pass with the host's words (or keep it from
  starting), and the log has a timed line for the stand, its answer or its refusal, so a repeat will say which.
- **The refused `calibrate`** ("The camera is not ready" 4 of 4 when a lens move was sent 0.5 s before, first cut):
  **VERIFIED from code**. `start_pass` refuses while anything is pending, and the move stays pending while the client
  thread is busy (the first cut read the registry on that thread). It is reported to the caller, not silent. This
  lane keeps that refusal: the pass seeds its sweep from where the lens stands, and a pending move would change
  that.

## 4. Failing input first, then the fix (task 4)

Set-up as the review's fourth pass: the real `strehl-capture-headless --demo` (built here from main, scratch port),
one desktop hold, Heating, run by the test desktop through the hold fixture (a state file), the host's wait 41 s
(`timeout_s` 13), an empty registry, each test desktop through `rig-night/launch.py` (scratch settings, library,
LOCALAPPDATA). Driver: [no-drop/drive.py](no-drop/drive.py); every run's JSON in [no-drop/runs/](no-drop/runs/);
summary by [no-drop/summarize.py](no-drop/summarize.py) in [no-drop/summary.txt](no-drop/summary.txt). Main is the
candidate 18 second-cut package (`Strehl.exe` SHA-256 876946e8...74c9bc; `git diff a70961461 1f6300902 -- crates/`
is empty). The fix is this branch's release build (`Strehl.exe` 9FBD4683...B896D). Host load: other lanes and this
lane's builds ran beside some runs; timings indicative only.

Cells:
- `early`: `calibrate` as soon as the desktop takes it (0.7 to 1.4 s after the launch), the review's "at once".
- `10`: `calibrate` 10 s after the launch (the review's: the client thread's 5 s history round).
- `start` (this lane's): the plan marked, the desktop's `start_capture`, and straight after it a lens move through
  the desktop, so a request is pending when the host asks the desktop for the capture's hold.
- `handover` (A3a): a first desktop connects and is shut down; the next launches and calibrates at once.

| Cell | Main (2 runs each) | Fix, switch on (10 runs each) | Fix, switch off (3 runs; `start` 2) |
| --- | --- | --- | --- |
| `early` | **2 of 2 lost the first move**, failed "The lens did not reach its position" at +40 s; held 2 of 2 | **0 of 10 lost**: first move 1.6 to 1.8 s after `calibrate`, queued behind the stand in all 10; held 10 of 10 | 3 of 3 lost, as main |
| `10` | **2 of 2 lost** | **0 of 10 lost**: first move 1.0 to 1.9 s; held 10 of 10 | 3 of 3 lost, as main |
| `start` | held 2 of 2 within 1.0 s | held 10 of 10 (0.8 to 1.1 s) | held 2 of 2 |
| `handover` | hold failed 2 of 2 at +41.9 s, row `unknown`, "the desktop did not answer in time"; first move lost 2 of 2 | hold failed 2 of 2 the same way (section 3: not this lane's); first move not lost (28 and 29 moves); the log names the request's desktop (the closed one) against this desktop's own id | not run |

MEASURED ([no-drop/summary.txt](no-drop/summary.txt); one more `early` run with the fix, `fix-early-on-1`, also 0
lost). The off runs of the fixed build wrote no log lines (N5). In `start` with the fix, the log shows the order: the
move sent through the desktop at 16:59:58.164, the host's hold request logged at 16:59:58.777 as the move's refusal
came back, its answer `held` posted at 16:59:59.100 (`fix10-start-on-1`). In `handover` the log reads "this desktop
runs its holds as desktop eab32417", then "hold request 1 from the host: hold Heating (to desktop c22023bd)" (run 1;
run 2 alike): the request was addressed to the desktop that had closed 2.7 s before.

The drivers' `verdict.pass_error` field in the main runs reads the stage name (an indexing slip fixed before the
fixed runs); `summarize.py` reads the stages and is right for every run.

**The `start` cell on main** (the root's question: does a capture run unheld and silent when a request is pending as
its Start asks for its hold?): **no, 2 of 2 held** within 1.0 s, and it cannot by the code: the desktop's Start is
refused while a request is pending (preflight, reported), and the hold answer goes through the holds agent, which
`send` never refuses; a busy client thread delays it by at most its round, and the host waits 41 s. The move sent
straight after Start was refused by the host ("State changed on another controller") and that was reported in the
error line. MEASURED (runs) and VERIFIED (code).

## 5. The design (task 3) and why

**A line, not a refusal.** With the switch on every request goes into `Snapshot::outbox` and the client thread takes
them from there in order, as soon as the one before has its answer; the channel only wakes it. A request made while
another is pending waits instead of being refused (N1). This fixes every dropped row of the audit at once, the ones
not yet found too, and keeps each caller as it is: the callers that wait for idle still wait (`pending` stays true
while anything waits), and the buttons still grey out.

- **Order and N4.** Stop, Pause and the releases (`hold_release_standing`, `hold_release_now`, `hold_release_lost`,
  `hold_retry`) go ahead of ordinary requests waiting (never ahead of the one already sent: it cannot be called
  back). A Stop takes the ordinary requests waiting with it: they are not sent, each is answered "Not sent: Stop was
  asked for first", and logged. A calibration pass's own requests carry its number and are dropped when it ends or is
  stopped (`drop_owned`), so no move fires after its pass. A request that waited over 30 s is not sent, with the
  reason. The same request made twice in a row while it waits is kept once (a caller that asks every frame cannot
  flood the line); at most 16 wait, the 17th is refused with words.
- **Revisions.** The host refuses a request made at an older revision ("State changed on another controller"). A
  request that waited behind another goes with the camera and plan revisions of the state as it is when it goes (the
  answer to the one before has just updated them); its sequence is kept, so a Stop never reaches a later capture.
  This is what a caller that waited for idle and asked again would send. ARGUED: a request made behind another was
  made against the state before that one; the other is this desktop's own, so the host's guard against another
  controller's change is not what it would catch.
- **Answers.** Each request's answer (accepted, or why it was refused or not sent) is kept by id
  (`Snapshot::outcome`). The calibration pass reads its own: a refused or unsent move, light switch or return ends the
  pass at once with the reason (N3: never a 40 s wait). N2, the hold request: one that cannot be made keeps the pass
  from starting (`calibrate` refused with "<holds>: the hold request could not be made: <why>; the calibration did
  not start"). One the host refuses is treated as the host treats a hold that fails at a stack's start, by each
  enabled hold's own "if it fails" setting: any "do not start" stops the pass with "<holds>: the hold request was not
  taken: <host's words>. The calibration stopped, as a stack would not start (if it fails: do not start)"; all "shoot
  and mark" let it go on and say "... The calibration goes on unheld (if it fails: shoot and mark)" in the error
  line. One the host took is the host's from then on, as on main: its row shows held, failed or unknown, with the
  host's alert. Main's rule for which stages take the hold is unchanged: a stand at every pass's start, when the host
  can stand holds and one is enabled.
- **The log (N6).** One line on the desktop's standard error (which the control helper keeps beside its session
  file) per request sent, queued, accepted, refused or not sent, per hold request the host makes (with the desktop it
  is addressed to), per hold answer posted (or not), and once the desktop's own hold id, each with the local clock to
  the millisecond. The heartbeat is logged only when it fails.
- **Off.** `STREHL_REQUEST_QUEUE=off`: `send` is main's, line for line; the pass sends through `command` as before and
  reads no answers; the client thread reads its channel only; no log lines.

Rejected: making each automatic caller wait for idle or resend (the review's suggestion). It would fix the sweep but
leave the light, the switch, the magnifier and any caller added later, and resending needs each caller to know its
request failed, which main does not tell it.

**N7, nothing new blocks.** `send_in_order` takes the same snapshot lock as before, for a push into a line of at
most 16; the client thread takes the next request under that lock. The log lines are one `eprintln!` each, on the UI
thread for sends and on the client thread for answers (to a file when the control helper started the desktop; to no
console otherwise). No new waits, sleeps or reads on either thread. ARGUED from code; rule 51 is measured at
integration.

## 6. Tests and checks (task 5)

All on this branch's head before the commit, strehl-ui, `CARGO_BUILD_JOBS=4`, target in scratch; each line seen
(Compiling for test, Checking for clippy). MEASURED:

| Check | Exit | Result |
| --- | --- | --- |
| `cargo fmt -p strehl-ui -- --check` | 0 | clean |
| clippy `--all-targets --no-deps -D warnings`, default and `--features multi-stack` | 0, 0 | clean (the first run failed on a doc list's indentation, fixed) |
| `cargo test --locked -p strehl-ui`, switch on | 0 | 1980 passed, 63 ignored |
| the same, `STREHL_REQUEST_QUEUE=off` | 0 | 1980 passed |
| the same, `--features multi-stack` | 0 | 1986 passed |
| `closeup_review_tests` with `REVIEW_OUT`, switch on and off | 0, 0 | 6 passed each |
| `python scripts/check-defaults.py` | 1 | 14 undeclared (main's baseline), 364 found (main 363 + this switch, declared) |
| mutation check, 14 wrong fixes ([no-drop/mutate.py](no-drop/mutate.py)) | | all 14 caught ([no-drop/mutate.txt](no-drop/mutate.txt)) |

**Request traces, off against main** (the review's traces of main 740ddf815, `closeup-cal-review/results/traces/`,
which main 1f6300902 keeps): with the switch off, every trace equals main's line for line (ordinary seed 34
requests, ordinary search 88, one move 68, past end 68, and the `-on` traces of the grown sweep, both sides); with
the switch on, the same. MEASURED. The first suite run with the switch on failed one test
(`the_holds_buttons_work_through_the_interface_and_never_define_a_command`): it sent four requests through the
control interface in a row and expected the second to be refused for a pending request. With the queue it waits;
the test now answers the one before (one round of the simulated host) when the switch is on, and keeps main's
branch when it is off.

Unit tests of this lane (each runs in both suites; the off branch shows main):
- `capture-outbox-tests.rs` (10): the switch; order; Stop, Pause and releases first and Stop taking the ordinary
  ones; the same request twice kept once; the bound; the age limit; a pass's requests dropped; answers by id; each
  hold request logged once; command words.
- `capture-pass-requests-tests.rs` (6): the reviewer's defect (off: the first move is refused and never sent; on: it
  waits behind the hold request and goes after it); a stopped pass leaves nothing to fire; a refused hold request
  stops the pass with the host's reason ("do not start") or lets it go on with words ("shoot and mark"); a refused
  move ends the pass at once, not after 40 s; Stop goes ahead of a waiting move and takes it; a request behind
  another goes with the revisions of its time and its own sequence.

## 7. Acceptance

| Outcome | Result |
| --- | --- |
| N1 sent later, in order; none dropped in silence | pass: queue (unit tests, cells) |
| N2 never goes on as if its hold request were made | pass in unit tests (refused, not made); not run against a host that refuses a stand |
| N3 sweep, search, survey wait or resend; no 40 s wait | pass: 0 lost in the fixed cells; a refused move fails at once (unit test) |
| N4 Stop and releases first; nothing fires after its pass or capture | pass in unit tests (Stop takes waiting moves; a stopped pass's move is not sent) |
| N5 on by default, off equals main | pass: request traces off equal main's; suite off passes; declared in check-defaults |
| N6 timed log lines | pass (the cells' `desktop_log`) |
| N7 nothing new blocks | ARGUED; not measured (no timings allowed) |

## 8. Not done, risks, questions

- **A3a is the host's choice of desktop** (section 3). A closed desktop stays the host's choice for 15 s. The root
  chose the desktop-side fix; it is the second commit (section 9). The host-side fix waits for a Pi payload.
- The "shoot and mark" case says its words in the error line, which the next failed request replaces. The owner's
  Heating says "do not start", so the pass stops instead.
- Not checked on the rig. Not checked: a host that refuses a stand (no scratch host refuses one on demand); the
  rail's or other lanes' screens with requests waiting (the buttons still grey out while anything waits).
- Files touched (for `impl/cap-words`): `capture-client.rs`, `capture-workspace.rs`, `app-agent-capture-tests.rs`
  (one test's round), `scripts/check-defaults.py`, and the new `capture-outbox*.rs`, `capture-pass-requests*.rs`.
  None of the plan view's or the release's words.

The root confirmed the hold rule of section 5 on 2026-12-17: a hold request the host refuses follows that hold's
own "if it fails" setting; one the desktop could not make keeps the pass from starting.

## 9. Second commit: the desktop says it is leaving (rig day 10's A3a)

The root's brief of 2026-12-17, outcomes L1 to L6, after section 3's finding: the host sends a desktop hold request
to the longest-connected desktop that called in the last 15 s and lists the hold, so a desktop closed and opened again
within 15 s had its first pass's hold request sent to the closed one, failing after 41 s.

**What was built.** `crates/strehl-ui/src/capture-hold-link.rs` (new) wraps the holds agent's poster (it replaces the
first commit's logging wrapper, which it keeps). It records this desktop's hold id and the state of its last
`hold_desktop` heartbeat. At a clean close, after the hold-close give-back, `HoldLink::begin_leaving` posts, on a
thread of its own, one `hold_desktop {names: [], desktop: <its id>}`; from then on the agent's own heartbeats are not
posted, in order with it (one lock for both), so none lands after it. If the desktop is still running 10 s later (its
close was cancelled), its heartbeats go again and its holds are listed again. `app-editing.rs`: `HoldClose` gains the
leaving step and `leave_pending`; `app-headless.rs`: the headless shutdown takes the same step. `capture-client.rs`,
`capture-workspace.rs`: `begin_leaving`. Switch `STREHL_HOLD_LEAVING`, on by default as a bug fix, only `off` turns it
off (declared in `scripts/check-defaults.py`). With both this lane's switches off the agent gets main's poster.

- **L1, after the give-back.** `leave_pending` does nothing until the hold-close step is done (confirmed, unconfirmed
  or timed out), and starts only at the close's last check, once nothing else holds the close up. The fixed runs'
  logs show the order: the host's release request answered, then "leaving: desktop ... lists no holds now"
  (`leave-handover-on-1`: 17:39:53.680 then 17:39:53.914). The hold-close tests pass (section below). VERIFIED (code,
  unit test `the_leaving_step_follows_the_give_back_and_a_second_close_skips_it`), MEASURED (runs).
- **L2, bounded, off the UI thread.** The post runs on its own thread; the UI thread (or the headless loop) only reads
  a flag. The close waits for it at most `LEAVE_WAIT` = 3 s, then closes whatever became of it; a second close closes
  at once. **Worst case: the close takes 3 s longer** (plus the 100 ms repaint step); the post thread uses the agent's
  client (2 s to connect, 5 s in all) and ends with the process. It cannot hang the close. VERIFIED from code.
- **L3, the switch.** Off, `begin_leaving` posts nothing and the agent's heartbeats go as before (unit test
  `off_posts_nothing_at_a_close`; runs `leave-handover-leaveoff-*`: no leaving line, the request to the closed
  desktop, failed after 41 s, as main).
- **L5, every host path that reads a desktop's names** (`strehl-capture` `hold.rs`, read only), VERIFIED from code:
  - `desktop_seen` (2738) takes an empty list and keeps the desktop's first-seen time; it also sets its last call to
    now, so the closing desktop counts as "fresh" (called recently) up to 15 s after the leaving heartbeat instead
    of after its last ordinary one (at most 4 s later).
  - `desktop_for` (2805) and `desktop_connected` (2799): a desktop that lists no holds is never picked. Their
    callers: a new hold's apply (the fix); "Release now" for a hold whose state is unknown (`release_lost`, 5404) and
    the stacked restore (5632), which then go to another desktop that runs the hold, or say truly that none is
    connected; the state's `desktop_connected` per hold and a Start's admission ("no desktop that runs this hold is
    connected", 5929): true words once the desktop has gone, where before the Start's hold failed 41 s later.
  - `no_desktop_words` (2868) reads the names kept for a desktop set aside for not answering; a leaving desktop is
    not set aside, so it changes nothing.
  - Paths that read only the last call, never the names, so the empty list changes nothing for them: the release of
    a hold this desktop applied, by hand or at its cap (`desktop_fresh`, 3101); the lost-desktop check and its alert
    (3327); the standing hold's confirm (4547); the unsettled holds' asks (5475). A kept hold this desktop still
    holds after a failed give-back is therefore released or found lost exactly as before, at most 4 s later.
  So the empty list stops new requests to the closing desktop and makes the words about it true; it takes away no
  release and raises no alert.
- **L6, the host change** (for a later Pi payload): `desktop_for` should prefer the most recently first-seen fresh
  desktop, or better, move a desktop request unanswered for a few seconds to another fresh desktop that runs the
  hold. That covers what the desktop cannot: a desktop killed, crashed, asleep or switched off sends no leaving
  heartbeat, and the host still waits 41 s on it.
- **Second host item for the same payload** (the second review's note B): `remote.rs` `command_route` runs the
  dispatch and then reads the state separately, so another controller's change can land between them and appear in
  this desktop's reply as if this desktop had caused it; a request waiting behind then goes with revisions past that
  change. The window is microseconds; the fix is to read the reply's state under the dispatch, in `strehl-capture`.

**L4, failing input first, then the fix** (the `handover` cell: a first desktop connects and is shut down through
the control helper, the next launches and calibrates 2.7 s after the close; `killed`: the first is killed by its pid
instead). MEASURED ([no-drop/summary.txt](no-drop/summary.txt); runs `main-handover-*`, `leave*-*`):

| Cell | Main (c18 second cut) | Fix, both switches on | Fix, `STREHL_HOLD_LEAVING=off` |
| --- | --- | --- | --- |
| `handover` | **2 of 2 failed** after 41.9 s, "the desktop did not answer in time", row `unknown`, request to the closed desktop | **11 of 11 held** within 0.9 to 2.2 s, the request to the new desktop (its own id in the log) | 2 of 2 failed after 41.8 s, as main |
| `killed` | not run | **2 of 2 failed** after 41.8 s, request to the killed desktop: the case that waits for the host | |

The first commit's queue is on in all fixed runs, so their first move was not lost (28 or 29 moves each).

**Checks** (MEASURED; strehl-ui, `CARGO_BUILD_JOBS=4`, target in scratch):

| Check | Exit | Result |
| --- | --- | --- |
| `cargo fmt -p strehl-ui -- --check` | 0 | clean |
| clippy `-D warnings`, default and `--features multi-stack` | 0, 0 | clean (after collapsing one `if` and allowing `run`'s eighth argument; the suites below ran on the tree just before those two, which change no behaviour) |
| `cargo test --locked -p strehl-ui`, both switches on | 0 | 1986 passed (1980 + 5 hold-link tests + 1 hold-close test) |
| the same, `STREHL_REQUEST_QUEUE=off STREHL_HOLD_LEAVING=off` | 0 | 1986 passed |
| the same, `--features multi-stack` | 0 | 1992 passed |
| `cargo test --locked -p strehl-capture -- hold` (the hold-close and hold tests, unchanged code) | 0 | 142 passed |
| `python scripts/check-defaults.py` | 1 | 14 undeclared (main's), 365 found (this lane's two switches declared) |
| mutation check ([no-drop/mutate.py](no-drop/mutate.py)), 20 wrong fixes | | 20 caught. One of the six new ones first proposed (the leaving heartbeat set without the lock) was equivalent, not caught, and was replaced by "a heartbeat does not hold the order while it is posted", caught. |

## 10. After the review (third commit)

The review ([no-drop-review.md](no-drop-review.md), 5dcdb8721, merged into this branch first) found the fix sound
(its own cells: 100 of 100 passes moved and held; off and main lost 18 of 18) and listed findings 1 to 6. The root
asked for fixes 1, 2, 4 and 5, an answer to 3, and kept the hold rule. **Behaviour change, stated plainly: a
calibration pass whose hold request the host refuses no longer goes on unheld when that hold says "if it fails: do
not start"** (main went on); one whose holds all say "shoot and mark" goes on and says so. It is in
`docs/desktop-control.md` too.

**Failing inputs first** (MEASURED, on the merged head before any fix, switch on; each passed with the switch off):

| Test | Finding | Before the fix |
| --- | --- | --- |
| `a_waiting_request_does_not_take_another_controllers_plan_change` (the reviewer's input: Mark start sent at plan revision 3, Mark end waiting, another controller moves the plan to 7) | 1 | FAILED: the waiting request went with plan revision 7 |
| `stop_and_pause_work_while_a_request_waits` (flight view, a request pending, "Stop…", "Pause" and "Stop now" clicked) | 2 | FAILED: no intent, the buttons greyed |
| `a_release_is_offered_while_requests_wait` (hold rows and the control interface's `capture_hold`) | 2 | FAILED: "Wait until the camera host answers" |
| `a_tool_request_waiting_when_the_calibration_stops_is_not_sent` (the step calibration's switch waiting, the calibration stopped) | 5 | FAILED: sent after the Stop |
| `a_shutter_put_back_while_a_request_waits_is_sent` | 3 | passed: the queue already covers it (off: refused, as main) |

**1. Revisions.** A request that waited goes with its own revisions, so the host refuses it with main's words ("State
changed on another controller; review the current values and try again") if anyone else changed the state. It takes
new revisions only for a change this desktop's own request caused: the client thread keeps the revisions the
request it sent was made at and those the host's reply to it showed (`Outbox::own`); a request made at the first
goes with the second, and only while the host's state still shows them. A request a desktop made and sent with new
revisions passes its original ones on, so a chain made from one state (the hold request, then the first move) still
goes. Limit (ARGUED): another controller's change that lands between this desktop's request being sent and the
host's reply to it is in that reply and is taken as this desktop's; the window is one round trip.

**2. Stop, Pause and releases at all times.** `Snapshot::takes_first()`: fresh, and with the queue on nothing else
(off: nothing pending, as before). Every control gated on `pending`, and what was decided (VERIFIED by reading each):

| Control (file) | Gated on `pending` | Now |
| --- | --- | --- |
| Flight view: "Stop…", "Stop now", "Pause" (`capture-flight.rs`) | yes | `takes_first`: offered while requests wait |
| Flight view: "Resume", "Start now" (skip the warm-up) | yes | unchanged (ordinary requests; they wait for idle) |
| Space key: Pause or Resume (`capture-flight.rs`) | no | unchanged (Pause goes first in the line) |
| Hold rows: Release now, Retry, Release lost, Dismiss, Release standing, and the control interface's `capture_hold` for them (`capture-holds.rs` `refusal`) | yes | `takes_first` |
| Hold rows: enable, order, test, define, remove, ticks (`refusal`, `between`) | yes | unchanged: between captures, idle |
| "Measure this hold" (`measure_refusal`) and its steps (`poll_hold_measure`) | yes | unchanged (applies holds; waits for idle) |
| Release standing on leaving Capture (`poll_hold_measure`) | yes | unchanged: waits one round, then goes (a release, ahead of others) |
| Stop of a survey the desktop stopped following (`stop_sequence`) | yes | `takes_first` |
| Stop of a cancelled stillness probe's run (`poll_probe_cancelled`) | no | unchanged |
| Start (preflight blocker "A focus move is pending or in flight"), test shot, proof picture, proof plane, guide frames, lamp check, stillness probe, calibrate | yes | unchanged: they start only when idle |
| Plan column and rig settings edits, marks, jog keys, the rail's focus, live view (ROI, outline, magnifier), Connect, Disconnect, Recover, connection, receiver, storage and hand-off buttons, the measured step's Use | yes | unchanged: ordinary requests, offered when idle |
| Rig status menu (camera and light power, `rig-status.rs` `idle`) | yes | unchanged (no Stop or release there) |
| Control interface `capture_command` (any command, Stop included), `stop_calibration` | no | unchanged: never gated; Stop and releases go first |
| The phone page | no | it is the camera host's own page; it does not use this desktop's `pending` |

**3. The proof plane's shutter. Withdrawn** (the second review's note C; the mistake began in the review's first
pass and was taken over here). What this item said: the host takes a stack's base shutter from the camera at the
run's start, so on main a refused put-back would leave the camera at the highlight group's shutter and the next stack
would be shot at it. That reasoning read the stack's code path (`highlight_group`), not the proof plane's. The proof
plane's highlight run is a `capture_positions` run of kind `test` with its own shutters, and the host's
`capture_program` puts the camera back to the shutter it found ("Every run leaves the camera at the shutter it
found"). MEASURED by the review on the demo host: base 1/5 s (65541), a test run at 0.6 s (393226); the journal shows
0.6 s, then back to 1/5 s, and the state reads 1/5 s after it
([no-drop-review/runs2/proof.json](no-drop-review/runs2/proof.json)).
So on main a refused put-back changes nothing, and no stack is shot at the highlight shutter. Not measured on the
Pi's installed host. The desktop's put-back is redundant on this host. The code is kept: with the queue the
put-back is the same `Exposure` command main sends when nothing is pending, sent later in order; it cannot overwrite
a later change of this desktop's (that is queued behind it) or another controller's (the host refuses it on its
revisions). ARGUED from code. The test `a_shutter_put_back_while_a_request_waits_is_sent` stays as a test of the
queue only.

**4. The log's own file.** Each line goes to standard error as before and to
`%LOCALAPPDATA%\Strehl\logs\capture-requests.log` (date and time to the millisecond), written by a thread of its
own (`capture-request-log`) through a channel of 4,096 lines that never blocks the sender: a line that cannot wait
is counted and said with the next one. The file is flushed when nothing more waits, turned over to
`capture-requests.1.log` past 1 MB (at most about 2 MB kept), and flushed at the desktop's exit (`on_exit`, and the
headless shutdown; at most 0.5 s). It is started by the first line, so with the switch off there is no file; unit
tests never start it. A test desktop with a scratch LOCALAPPDATA writes into that (the guarded launcher's cells did:
`<run>\local\Strehl\logs\capture-requests.log`). A pass that asks for no stand says why: "pass started, no stand
asked: the camera host has no holds", "...: the camera host cannot keep holds standing" or "...: no hold is enabled".

**5. A calibration's tools.** While a calibration pass or its tools run, every request the workspace makes
(`submit`, and so `command`) carries the pass's number, so a Stop or the pass's end takes what still waits out of the
line (logged "not sent ...: the calibration ended"). Off, or no calibration running: as before. The hold request at
a pass's start is made before the pass runs and is not taken out (as main: a stand asked for is applied).

**Cells again** (the fixed build `Strehl.exe` AAE09A25...C609, the real headless demo host, scratch; MEASURED,
[no-drop/summary.txt](no-drop/summary.txt), runs `r2-*`; both switches on unless said):

| Cell | Runs | Result |
| --- | --- | --- |
| `early` (calibrate at once) | 10 | first move lost 0; held 10 |
| `10` (calibrate at +10 s) | 10 | lost 0; held 10 |
| `start` (a request pending as a capture's Start asks for its hold) | 10 | held 10 (within 1.1 s) |
| `handover` (close, reopen, calibrate within 3 s) | 10 | held 10: the request went to the new desktop |
| `stopq`, the Stop cell: `calibrate`, then `stop_calibration` at once, the first move waiting behind the hold request | 5 | in all 5 the move was queued and then "not sent ...: the calibration ended"; the lens never moved |
| the same, `STREHL_REQUEST_QUEUE=off` | 2 | the move refused by the desktop as on main; the lens never moved |
| `plan2`, the two-controller cell: `calibrate`, a Mark start through the desktop made at plan revision 2 (waiting behind the hold request and the first move), and this driver changing the plan straight on the host | 5 | in 3 the Mark went after the pass's move and the host refused it, "State changed on another controller"; in 2 the change landed before the pass's own move, which the host refused (the pass ended at once with those words), and the waiting Mark was not sent ("the calibration ended"). In none did a waiting request go out with the other controller's revisions. |
| the same, switch off | 2 | the Mark refused by the desktop, "Wait for the previous control request" (main); the first move lost (main) |

The request log's file was written in every fixed run (`<run>\local\Strehl\logs\capture-requests.log`, a few KB
each). In the Stop cell the Stop is a calibration's; the capture's Stop button with requests waiting is the unit
test above (the control interface makes one request at a time, so it cannot make requests wait during a capture).

**Checks of this round** (MEASURED; strehl-ui, `CARGO_BUILD_JOBS=4`, target in scratch; each build line seen):

| Check | Exit | Result |
| --- | --- | --- |
| `cargo fmt -p strehl-ui -- --check` | 0 | clean |
| clippy `-D warnings`, default and `--features multi-stack` | 0, 0 | clean |
| `cargo test --locked -p strehl-ui`, both switches on | 0 | 1993 passed, 63 ignored |
| the same, `STREHL_REQUEST_QUEUE=off STREHL_HOLD_LEAVING=off` | 0 | 1993 passed |
| the same, `STREHL_REQUEST_QUEUE=off` alone | 0 | 1992 passed (before the last unit test was added) |
| the same, `--features multi-stack` | 0 | 1999 passed |
| `closeup_review_tests` with `REVIEW_OUT`, on and both off | 0, 0 | 6 passed each; every trace equals main's line for line (ordinary seed 34, search 88, one move 68, past end 68, the grown-sweep traces, both sides), on and off |
| `python scripts/check-defaults.py` | 1 | 14 undeclared (main's), 365 found |
| mutation check, 24 wrong fixes | | 24 caught ([no-drop/mutate.txt](no-drop/mutate.txt)); the first commit's "stale revisions" mutation no longer applied to the new rule and was replaced by "a change seen since this desktop's reply is taken as its own", caught by a new direct test of the rule |

## 11. After the second review (fourth commit)

The second pass ([no-drop-review.md](no-drop-review.md), "Second pass", eee375b44, merged first) found the lane fit
after one fix (finding A), with notes B to E. B is on the Pi payload list (section 9, under L6). E (a stand in flight
when a pass is stopped still applies, as on main) is unchanged.

**A. A release is never the pass's.** While a calibration runs, `submit` gives every request the pass's number, and
the pass's end took out every waiting request with that number. A release the owner pressed during a pass and still
waiting then was not sent, and the hold stayed held. Now a request of the kinds `takes_first` offers at all times
(Stop, Pause, Release standing, Release now, Release lost, Retry) never carries a pass's number
(`send_in_order`), and `drop_owner` never takes one out: it goes. Anything else of the owner's (or of the
calibration's tools) taken out at a pass's end is said on the workspace's line: "Not sent, as the calibration
ended: <the requests>", as well as in the log. The pass's own moves and switches are not listed there (its own end
already says why).

Failing input first (MEASURED): `a_release_waiting_when_the_calibration_stops_is_sent`, with the two guards taken
out (`no-drop3/failfirst.py`, scratch, deleted after), FAILED: the line read "Not sent, as the calibration ended:
hold_release_standing; mark {"start":true}", the release dropped. With the fix: passed; the release went, the mark
did not.

Every request the owner can still make by hand while a pass runs, and what happens to it at the pass's end or Stop
if it is still waiting then (VERIFIED from code; "waiting" means behind a request in flight):

| Control live during a pass | Offered while requests wait? | If still waiting at the pass's end or Stop |
| --- | --- | --- |
| Hold rows: Release now, Release standing, Retry, Release lost (and the control interface's `capture_hold` for them) | yes | **sent** (never the pass's) |
| Hold rows: Dismiss | yes | not sent; said on the workspace's line |
| Hold rows: enable, order, test, define, remove, ticks | no (idle between captures) | they go at once; if one waits after all: not sent, said on the line |
| Plan column and rig settings edits (step, settle, approach, timeout, retakes, warm-up, power plan, sentinels, exposure, aperture, highlight groups) | no | the same |
| Marks, Go to marks, jog keys, the rail's focus and drags | no | the same; nothing that moves goes out after the Stop |
| Live view: ROI, outline, magnifier | no | the same |
| Connect, Disconnect, Recover; the rig menu's camera and light power | no | the same |
| Connection, receiver, storage and hand-off | no | not camera commands: never a pass's, they go |
| Control interface `capture_command` | not gated | Stop, Pause, releases: sent. Anything else: not sent, said on the line and in the log; the call itself had already returned "applied" |
| Stop of the calibration (`stop_calibration`, the column's Stop) | not gated | it is the end itself |
| Flight Stop…, Stop now, Pause, Resume | only during a capture | no capture runs during a pass |
| Start, test shot, proof picture, lamp check, stillness probe, calibrate | refused: "A calibration is running" | none made |

So nothing that shoots or moves goes out after a Stop or a pass's end, no release is held back, and what of the
owner's is not sent is said where the owner sees it.

**B. The words when the host refuses the pass's stand** and a hold says "do not start" (the second review's note D).
The line now ends with what to do, naming the setting as the hold's settings name it:
- a hold made on this desktop: "Heating: the hold request was not taken: <the host's reason>. The calibration
  stopped, as a stack would not start (if it fails: do not start). Put the hold right, or tick "If it fails, shoot
  and mark the stack" in its settings, then calibrate again"
- a hold from a settings file (as the owner's Heating is): "... Put the hold right, or let it shoot and mark in the
  settings file on the machine that runs it, then calibrate again"
- a hold request that could not be made: "<holds>: the hold request could not be made: <why>. The calibration did
  not start. Calibrate again once the camera host answers"

Tested: `a_refused_hold_request_says_what_to_do` (both forms, no em dash) and the existing refusal test now checks
the ending. The rig settings page shows a file's hold with "if it fails: do not start" on its row and says it is
changed in its settings file, never on the desktop; a hold made here has the option "If it fails, shoot and mark the
stack". No setting was added.

**C. The proof plane** (the second review's note C): section 10's item 3 and the audit row are withdrawn in place,
with the review's measurement. The code is kept as it was (see there).

**D. The wait after an answer** (the integration lane's observation, cause to find). A request that waits is taken by
the client thread at the top of its loop, after the round it was doing when the answer came: the host's state, the
live preview, and (after every request, and every 2 s) the receiver's status (`run`, `receiver_due`). That round asks
the receiver at `127.0.0.1:<port>` with the client's 1 s connect time limit. Measured from the desktop's own log
lines (time from the answer of the request before to the waiting request's own answer;
[no-drop/gaps.py](no-drop/gaps.py),
[no-drop/gaps.txt](no-drop/gaps.txt); fixed build, real demo host, scratch; MEASURED):

| Receiver | Runs | Requests that waited | Wait |
| --- | --- | --- | --- |
| a scratch receiver running and answering (`DRIVE_RECEIVER=run`) | 6 | **none**: the hold request answered in 1 ms, the pass's first move sent 29 ms after it, the next frame | none |
| its port refusing connections (the cells' set-up so far) | 6 here, 15 earlier | 9 here, 28 earlier | **median 1.017 s** (1.011 to 1.151), and 1.019 s earlier (1.007 to 1.031) |
| no receiver configured | 6 | none (as with a running one) | none |

So the second is the receiver round's connect time limit when nothing listens on the receiver's port (on Windows a
connection to a closed local port is not refused at once; the client gives up after 1 s). It is work in progress,
not a tick or a sleep, and only when the receiver cannot be reached. `run()` is not restructured. Main does the same
in that state (VERIFIED from code): after every request it sets the receiver round due at once and runs it before it
reads its channel again, so a request made after the answer sits in the channel through the same 1 s; and a request
made while the first was pending was refused outright on main. On the owner's PC the receiver is always running, so
no request waits there (the first row). cap-words' journal read in the same round (68 ms the first time, 4 ms after,
by its measurement) would add to it once; not measured here.

**Checks of this round** (MEASURED; strehl-ui, `CARGO_BUILD_JOBS=4`, target in scratch; each build line seen):

| Check | Exit | Result |
| --- | --- | --- |
| `cargo fmt -p strehl-ui -- --check` | 0 | clean |
| clippy `-D warnings`, default and `--features multi-stack` | 0, 0 | clean |
| `cargo test --locked -p strehl-ui`, both switches on | 0 | 1996 passed, 63 ignored |
| the same, `STREHL_REQUEST_QUEUE=off STREHL_HOLD_LEAVING=off` | 0 | 1996 passed |
| the same, `--features multi-stack` | 0 | 2002 passed |
| `closeup_review_tests` with `REVIEW_OUT`, both off | 0 | every trace equals main's line for line (34, 88, 68, 68 requests; the grown-sweep traces; both sides) |
| `python scripts/check-defaults.py` | 1 | 14 undeclared (main's), 365 found |
| mutation check for this round: M4, M5 (followed to the changed code), M25 to M27 (new) | | 5 of 5 caught |
| `calibrate` at once, fixed build (`Strehl.exe` from this head) | | 3 of 3 held, first move at 1.76 to 1.82 s, 28 or 29 moves |
| the Stop cell (`stopq`) | | 3 of 3: the waiting move "not sent ...: the calibration ended", the lens never moved |

One mutation that the review's fix allows is masked by design: taking out the filter in `send_in_order` alone is
not caught, because `drop_owner` also keeps every Stop, Pause and release (and the reverse); each guard alone keeps
the release, and both are kept.

Not checked: the rig; the capture's Stop button in the real desktop with requests waiting (a unit test only); a host
that refuses a stand; cap-words' journal read in the receiver round; frame times.

## 12. After the third look (fifth commit)

The third look ([no-drop-review.md](no-drop-review.md), "Third look", 7aef74085, merged first) found the lane fit to
integrate, with one wording fix (T1) and one test (T4). T2 (a `capture_command` answered "applied" can later be not
sent when a calibration ends) is a line for `docs/desktop-control.md`, written by the integration lane.

**T1. Where the setting really is.** Section 11's words for a hold from a settings file said "let it shoot and mark
in the settings file on the machine that runs it". For the owner's Heating that is wrong: the desktop runs its
programs, but its `on_fail` is in the camera host's holds file. VERIFIED from code: the host's holds file entry has
`on_fail`, `stop` or `continue` (`hold.rs` `HoldEntry`, `OnFail`, serde `snake_case`); the host marks each hold
`defined` `file` (its holds file) or `ui` (made on a desktop, kept by the host, edited on its row); the desktop's own
holds file (`hold-desktop.rs` `DesktopFile`) holds only programs and has no `on_fail`. So a hold's "if it fails"
setting is always on the camera host. The words now (section 11's second form is replaced; the others stand):
- a hold from the holds file, as the owner's Heating: "Heating: the hold request was not taken: <the host's reason>.
  The calibration stopped, as a stack would not start (if it fails: do not start). Put the hold right, or set
  on_fail to continue (now stop, in the holds file on the camera host), then calibrate again"
- a hold made on a desktop: "... Put the hold right, or tick "If it fails, shoot and mark the stack" in its
  settings, then calibrate again"
- one of each: "... Put the hold right, or for a hold made here tick "If it fails, shoot and mark the stack" in its
  settings, and for any other set on_fail to continue (now stop, in the holds file on the camera host), then
  calibrate again"

"now stop" is the hold's present value as the host's state reports it. Tested
(`a_refused_hold_request_says_what_to_do`: the three forms and no em dash).

**T4. The first guard.** A test now pins `send_in_order`'s guard alone: during a pass, a Release standing and a Mark
are made; the release waits first and carries no pass number, the mark carries the pass's
(`a_release_made_during_a_pass_carries_no_pass_number`, through a test-only view of the waiting requests' owners).
Both guards stay: each is now under its own test.

**T3. Not changed.** The workspace's line shows a dropped request in the same words as the log
(`hold_dismiss {"name":"Heating"}`). The log's `described` has no plainer names: it is built from the same
`outbox::words`. Plain names for every command would be a new table, not a few lines; left as noted.

**Checks** (MEASURED; strehl-ui, `CARGO_BUILD_JOBS=4`, target in scratch; "Compiling strehl-ui" seen in each):

| Check | Exit | Result |
| --- | --- | --- |
| `cargo fmt -p strehl-ui -- --check` | 0 | clean |
| clippy `-D warnings`, default and `--features multi-stack` | 0, 0 | clean |
| `cargo test --locked -p strehl-ui`, both switches on | 0 | 1997 passed, 63 ignored |
| the same, `STREHL_REQUEST_QUEUE=off STREHL_HOLD_LEAVING=off` | 0 | 1997 passed |
| mutation: M28 (`send_in_order`'s guard alone removed, new), M25 (the other guard), M27 (the words) | | 3 of 3 caught; M28 by the new test |

No cells: the words are built from the host's state already in the tests (the hold's `defined` and `on_fail`).
