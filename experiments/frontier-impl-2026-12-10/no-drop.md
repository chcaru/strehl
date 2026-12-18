# Lane no-drop (2026-12-17): no control request lost without a word

Branch `impl/no-drop` from main 1f6300902 (candidate 18's second cut), worktree `C:\strehl-scratch\impl\wt\no-drop`.
Ledger row `frontier-impl-no-drop-2026-12-17`. Brief: the root's message of 2026-12-17 after the review's fourth pass
([closeup-cal-review.md](closeup-cal-review.md), "Fourth pass"). Scripts and results in [no-drop/](no-drop/). strehl-ui
only. No request to the real host, the receiver or the rig; the real `strehl-capture-headless --demo` only as a scratch
process; the hold fixture only. Every check here is author-run; an independent review follows.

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

- **A3a is the host's choice of desktop** (section 3). A closed desktop stays the host's choice for 15 s. Two fixes,
  neither in strehl-ui: the holds agent (`strehl-capture` `hold-desktop.rs`, which runs in the desktop) could tell
  the host it is leaving at a close (`hold_desktop` with no names), or the host could prefer the desktop that called
  last. Both are the root's decision; the second is a Pi payload.
- The "shoot and mark" case says its words in the error line, which the next failed request replaces. The owner's
  Heating says "do not start", so the pass stops instead.
- Not checked on the rig. Not checked: a host that refuses a stand (no scratch host refuses one on demand); the
  rail's or other lanes' screens with requests waiting (the buttons still grey out while anything waits).
- Files touched (for `impl/cap-words`): `capture-client.rs`, `capture-workspace.rs`, `app-agent-capture-tests.rs`
  (one test's round), `scripts/check-defaults.py`, and the new `capture-outbox*.rs`, `capture-pass-requests*.rs`.
  None of the plan view's or the release's words.
