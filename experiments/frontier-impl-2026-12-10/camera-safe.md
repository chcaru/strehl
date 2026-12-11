# Lane camera-safe: the camera's power is cut when the host dies or the camera stops answering

Brief: `briefs/camera-safe.md` (on `main` at c68953fdb; not in this worktree's base e74f4a401, so read from the main
checkout). Worktree `C:\strehl-scratch\impl\wt\camera-safe`, branch `impl/camera-safe`, base e74f4a401. Software
only: no rig, no Pi, no camera, no plug, no owner's install. Scripts and small results are in
[camera-safe/](camera-safe/).

## What was built

All of it lives inside "managed power" (the host's existing `manage power` switch, in memory, off at every
start), except the item 4 words and the clean reconnect below. No new setting. With managed power off, or no
plug configured, no plug is ever called by the new code.

| Item | What the host does now | Where |
| --- | --- | --- |
| 1. The host dies | While managed power is on, the host keeps one record in its hold records folder (`<state_directory>/holds`): name `Managed power`, kind `power_off`, the camera's plug then the light's, no deadline. It is locked while the host lives, like a hold's. When the host is gone the same watchdog that releases holds (the detached helper on Windows, `strehl-hold-watchdog.timer`'s `--once` pass on Linux) switches the camera's plug off, then the light's, and removes the record. Managed power switched off removes the record. | `hold.rs`: `Undo::PowerOff`, `POWER_RECORD`, `Lease::create_standing`, `Holds::{manage_power_plugs, guard_power, power_guarded, power_at_start}`; `worker.rs` (`Action::PowerPlan`); `bin/headless.rs` |
| 2. The camera stops answering | With managed power: a connect that fails (Connect, Reconnect, the camera's Power on, a schedule's or a retake's wake), or a fault after which the camera gives no status when asked once (a capture or transfer error, the idle status read). The host switches the camera's plug off, then lets go of the connection (the bridge is told to stop, waited for up to 10 s and ended if it has not left; with no power there is no exposure to protect), and the failure says so. The next connect request switches it on and connects afresh: Connect already sends Power on while the plug reads off; Reconnect now does the same. Nothing switches it on by itself, so one request costs at most one power cycle and nothing loops. | `worker.rs`: `camera_safe`, `supply_on`, `NotAnswering`, `Failed`; `session.rs` (`failure.not_answering`) |
| 3. The host starts | The start-up sweep (already run by every start for holds) finds the record a dead run left, switches the plugs off and the host's first message says so. | `hold.rs` (`open_switching`, `power_swept_words`, `restart_alert`); `worker.rs` (`attach_holds`) |
| 4. No managed plug | The host cannot or may not cut power. A connect that fails, or an idle status read that fails, now says: "The camera is not answering. Switch it off and on by hand, then reconnect." before the error. Nothing else changes: no camera call, no plug call. | `worker.rs` (`camera_safe`) |

**The clean reconnect (after the rig's day 2, case d2).** The rig found that a host death wedges the camera even
when idle, and that after the plug cut the restarted host still needed a second restart. What survived was in the
host, not the camera: the worker still held the faulted connection (`connected` true, phase `fault`), so the
session refused Connect and Power on ("Camera is already connected"). Recover would have tried to quit the old
bridge first. Now:

- **A faulted camera whose plug reads off is let go** (cut by hand, or by a host that has since lost managed power
  at a restart): the bridge is waited for and ended if it does not leave, the state reads disconnected with "The
  camera's plug reads off, so Strehl let go of the camera. Reconnect to switch it on and connect afresh."
  (`not_answering`: `plug_off`), and the next Connect switches the camera on (Connect already sends Power on while
  the plug reads off) and connects with a new bridge. No plug call: the reading is the status thread's (about
  every 4 s). This acts with managed power off too, but only in that stuck state, where today only a restart helps.
- **The host's own cut switches the plug first, then releases the old bridge** (`Camera::release_after_cut`), so no
  new connect meets it.
- What else survives a cut, unchanged: a RAW left in the host's memory by an interrupted download (the next
  connect is refused until it is preserved, as today), and managed power itself is lost at a restart (in memory).

With item 1 the d2 sequence no longer needs the hand: with managed power on, the dead host's record has the
camera's plug cut (the timer's pass, or the restarted host's start-up sweep about 5 s after a kill), and the first
Connect after the restart switches it on afresh. The demo's `d2` and `handcut` cases below show both paths with
one Connect and no second restart. **What I could not show:** that a power cycle clears the real camera's USB
fault (the rig found a cut plus a restart did; the restart is now replaced by letting go), and that the real bridge
leaves on EOF after its camera loses power (if not, it is ended after 10 s). UNVERIFIED until the rig re-test.

**The desktop (one change, `strehl-ui/src/capture-preflight.rs`).** The desktop shows one blocker: the first.
It pushed "Connect the camera" before the host's failure, so a failure while the camera is disconnected (the
power cut is always that) was hidden behind "Connect the camera" in the pre-flight strip and the Rig step
(MEASURED: the first render below). Now, when the host reports a failure, its words come first with Recover as
the fix, and "Connect the camera" follows. Without a failure the order is as before. This changes what the owner
sees in that one state; it is what item 2's "its state says so in plain words" needs on the desktop.

A connect refused because a RAW from an interrupted download is still in the host's memory is not taken for a
silent camera: that refusal comes before the camera is touched. It is now a typed error, `transfer::UnboundRaw`,
with the same words as before. The RAW is kept as today: nothing here touches the RAM folder or the pending
transfers.

### The words (VERIFIED in tests and on the demo host)

| `failure.not_answering` | `failure.message` |
| --- | --- |
| `power_cut` | The camera is not answering, so Strehl switched its power off. Reconnect to switch it on and connect afresh. *error* |
| `cut_failed` | The camera is not answering, and Strehl could not switch its power off (*why*). Switch the camera off and on by hand, then reconnect. *error* |
| `by_hand` | The camera is not answering. Switch it off and on by hand, then reconnect. *error* |
| `plug_off` | The camera's plug reads off, so Strehl let go of the camera. Reconnect to switch it on and connect afresh. *error* |

At a start after a dead run: "Strehl stopped while it managed the camera's power: at this start it switched the
camera and the light off. Connect to switch the camera on." If the plugs do not answer then, a standing alert:
"Strehl could not switch the camera's power off after a restart (*why*). Switch the camera off and on by hand."

The words come first and the error last, because the desktop's glance appends " at plane N." to the message.
"Reconnect", not "Connect": after a failed capture the exposure is uncertain, and then a plain Connect is refused
("Finish or recover the current exposure before switching power"); Reconnect with its acknowledgement is the
request both the phone page and the desktop offer.

### New fields, functions and switches (for the next wave)

- State: `failure.not_answering` (`power_cut`, `cut_failed`, `by_hand`, `plug_off`; absent otherwise). Additive.
- Hold record kind `power_off` (`{"kind":"power_off","plugs":[{id, ip}],"lan":...}`), name `Managed power`,
  `deadline_*` 0. An older watchdog cannot read it and skips it (it is the same binary on the Pi).
- `hold::{POWER_RECORD, sweep_with, Lease::create_standing}`, `Holds::{manage_power_plugs, guard_power,
  power_guarded, power_at_start}`; `worker::{NotAnswering (words), BRIDGE_AFTER_CUT}`;
  `backend::Camera::release_after_cut`;
  `transfer::UnboundRaw`;
  `power::{UsbCount, RigPower::with_usb, RigPower::camera_usb_count, RigPower::camera_on_since,
  RigPower::plugs, TEST_PLUG_PROXY_ENV}`.
- The camera's USB count is read through the rig (`UsbCount`; the host's is `ptp::a7cr_usb_count`, as before).
- Debug builds only, never read by a release build: `STREHL_TEST_PLUG_PROXY` (every plug request through a
  loopback proxy), and `demo_rig` with `STREHL_TEST_CAMERA_WEDGE` and `STREHL_TEST_CAPTURE_MS`, so `--demo` can run
  against a simulated plug. A release `--demo` is as before (VERIFIED by reading: `#[cfg(debug_assertions)]` on
  the module and both hooks).

## Item 3: what a start does to a by-hand session, and who relied on the camera staying on

The brief says "with managed power on and no capture running". Managed power is held in memory and is off at
every start (session 2 of the rig lane: "The restart lost the step, marks, error correction and managed power").
Read literally, the rule could never fire. I took the conservative reading that matches the brief's intent:
a start switches the plugs off when the **previous run** had managed power on and died, which is exactly when the
record is left. A capture cannot be running at a start.

- **By-hand session** (managed power off): no record is ever written, so a host death or a restart touches no
  plug. Turning managed power on and then off removes the record. ARGUED from the code; the `unmanaged` and
  `noplug` demo cases show no switch request after a kill (MEASURED).
- **Flows across a restart.**
  - The deploy (`pi-install.py`) stops the service with `systemctl stop` (SIGTERM; the host only handles
    Ctrl-C, so it simply ends) and refuses while the camera is connected. If managed power was on, the
    camera and the light go off at the deploy. Nothing relies on them staying on: after the restart managed
    power is off anyway, and Connect switches a camera whose plug reads off on (`Command::Connect` sends
    `Power` on; unchanged). The lens's position is restored at connect as before (H10).
  - **Cost: the camera's warm-up starts again** after any cut (the warm-up rule waits; session 2 waited
    11 minutes). That is the price of never leaving a faulted camera on.
  - A scheduled stack wakes the camera itself (`recipe.power.wake_camera`). The desktop's guide frames keep
    power on only within one host run. I found no flow that needs the camera on across a restart (ARGUED,
    from reading `session.rs`, `schedule.rs`, `pi-install.py`, `deploy-pi.py`).

## Proof

All cargo runs: `--locked`, never `-q`, `CARGO_BUILD_JOBS=8 CARGO_INCREMENTAL=0`, line-table debug info, exit
code captured before any filter, "Compiling" or "Checking strehl-capture" seen in each.

### Failing input first (MEASURED)

The new tests need new interfaces, so they cannot compile on e74f4a401. Instead each behaviour was put back to
what e74f4a401 does (or disabled), one at a time, by `camera-safe/mutations.py` (it restores each file from git
and runs a control before and after). 9 of 9 caught, each at the assertion that names the missing behaviour:

| Mutation | Fails (exit 101) | First failing assertion |
| --- | --- | --- |
| m1: nothing done when the camera is silent (e74f4a401's behaviour) | 5 worker tests | plug still on; `not_answering` None; `failure.not_answering` Null |
| m2: no record kept | both record tests | `power_guarded()` false; no `Switch.Set` at the start |
| m3: the record switches nothing | both record tests | no `Switch.Set` for camera and light |
| m4: the start says nothing | the start-up test | message "Connect the camera by USB in Remote Shoot mode." |
| m5: Reconnect leaves the power off | the connect test | no `on` switch at Reconnect |
| m6: a RAW in memory taken for silence | the RAM test | the camera's plug was switched off |
| m7: a faulted camera kept when its plug reads off (e74f4a401's behaviour) | the hand-cut test | "Timeout (let go): Fault ..." |
| m8: the old bridge not released after the host's cut | the order test | no `release_after_cut` |
| m9: a stuck bridge not ended | the backend test | "the stuck bridge was ended" |

m9 was missed at first (the test checked only the return value); the test now checks the process itself, and m9
was caught with the tightened test (run by hand, then in the full run). Control before and after: exit 0.
The final run, on c91aab38b: 9 of 9 caught, the controls before and after exit 0. Sources restored: yes. Logs
were in scratch; the table is the record.

**A trap I fell into, for the next lane.** `mutations.py` restores each file with `git checkout`. Run while
`worker.rs` had uncommitted edits, it wiped them (they were re-applied from the conversation and committed before
the next run). Commit before running it.

### The tests (all on the loopback plug fixture; no network)

`worker-camera-safe-tests.rs` (8), `hold-power-tests.rs` (3) and one in `backend.rs`:

- `a_connect_that_fails_with_managed_power_cuts_the_camera_once`: one `off`, the light untouched, the words; the
  next request (Power on) gives one `on` and Ready; a request that fails again gives exactly `on, off` and nothing
  in the next 0.6 s (never loops); Reconnect switches the plug on first.
- `a_fault_after_which_the_camera_does_not_answer_cuts_its_power`: control first (the camera still answers: no
  switch, the fault's own words); silent: one `off`, journal and count kept.
- `without_managed_power_no_plug_is_called_and_only_words_change`: plug configured and not; the failed connect
  gets the by-hand words; the capture fault keeps today's words, stays connected, and the fixture saw no request
  at all.
- `a_raw_left_in_memory_is_not_a_silent_camera`, `a_cut_that_fails_says_so_and_asks_for_the_hand`,
  `the_state_says_what_was_done_with_the_power`.
- `the_managed_power_record_switches_the_plugs_off_when_its_owner_dies`: no record while off; one while on; a live
  owner's left alone; removed when switched off; owner gone: camera `off` then light `off`, record removed.
- `the_start_up_sweep_switches_off_what_a_dead_host_managed`: plugs off and the words; the worker's first
  message; an unreachable plug keeps the record and raises the alert; the timer's pass gets it later.
- `the_power_record_round_trips`.
- After the rig's day 2: `the_cut_comes_before_the_old_connection_is_let_go`,
  `a_faulted_camera_whose_plug_reads_off_is_let_go_and_reconnects` (control first: plug on, kept; the rig's
  refusal reproduced; one Connect after the cut), and in `backend.rs`
  `after_a_cut_the_bridge_is_waited_for_then_ended` (a process that ignores EOF is ended after the wait; one that
  leaves by itself is not).

### The demo host (MEASURED; `camera-safe/demo.py`, debug `strehl-capture-headless.exe` of 0ad3daf5a)

The host ran with `--demo`, a scratch configuration and state folder, `STREHL_TEST_PLUG_PROXY` pointing at
`camera-safe/plug_fixture.py` (made-up plugs at 10.42.17.22 and .23, both on at the start), and its own watchdog
helper (Windows: helper mode, 5 s pass). The demo rig's camera answers nothing while the planted wedge file exists
(only a cut of its plug clears it) and while its plug is off. All seven cases were run on 0ad3daf5a; the first
five had also been run on 87a19f24f with the same results (the kill then: 4.99 s).

| Case | Result |
| --- | --- |
| `kill`: managed on, stack running, 6 s simulated capture (the RAW's download), host killed by its id 2.5 s into a capture | camera `off` and light `off` **4.42 s** after the kill, by the helper; record gone; the helper then left by itself |
| `d2` (rig day 2): managed on, camera idle and connected, host killed and the camera left wedged | camera `off` at +4.91 s, light `off` at +4.93 s (helper), wedge cleared; host started again at +5 s as systemd would; **one Connect**: camera `on`, `ready`. One restart (the systemd one), none by hand |
| `handcut` (d2 without managed power): camera stops answering while idle, then its plug cut at the plug | `fault` with the `by_hand` words; Connect refused "Camera is already connected" (the rig's state); after the cut the host **let go 2.0 s later** (`plug_off` words); **one Connect**: camera `on`, `ready`; no restart |
| `fault`: managed on, the camera planted silent during a capture | `disconnected`, `power_cut`, the words above; one camera `off`; the fixture's wedge cleared by the cut; Reconnect (acknowledged): camera `on`, `ready` |
| `unmanaged`: the same with managed power off | `fault`, today's words, no switch; Reconnect: `by_hand` words; host killed: no switch in 12 s; the fixture saw only the status thread's reads (today's) |
| `noplug`: no `power` section | as `unmanaged`; the fixture saw **no request at all** |
| `restart`: managed on, the helper slowed to 10 min, host killed, started again | no switch in 3 s; the new host's start-up sweep: camera `off` and light `off` at +0.05 s; first message as above; record gone |

**The delay (item 1).** MEASURED on Windows: 4.42 to 4.99 s, the helper's 5 s pass. On the Pi the watchdog is the timer
(`OnUnitActiveSec=20s`, `AccuracySec=1s`): up to about 21 s plus the pass (DERIVED, not measured: no rig). On the
Pi a killed host is also restarted by systemd (`Restart=on-failure`, `RestartSec=5`) and its start-up sweep
switches the plugs off at once (+0.05 s here), so about 5 s after a kill whichever comes first (DERIVED; session 2
measured the restarted host's sweep releasing a hold 5 s after its kill). A clean `systemctl stop` is not
restarted: the timer's pass, up to about 21 s.

**A kill during a planted RAW transfer.** The demo has no RAW transfer; the `kill` case kills the host inside a
simulated 6 s capture, which stands for the download. What a real kill leaves in the Pi's memory is unchanged
(ARGUED: no line here touches the RAM folder; the next connect's refusal is the same words).

### Linux (MEASURED, WSL Debian as root; nothing touched the Pi)

`camera-safe/linux-checks.sh` and `camera-safe/units-verify.sh`, at c91aab38b (the code of the head; the same
results at 87a19f24f):

| Check | Exit | Result |
| --- | --- | --- |
| The deploy's cross-build (`--no-default-features --release`, headless and sony-ptp, aarch64) | 0 | "Compiling strehl-capture", no warning; `strehl-capture-headless` `85a4d694...`, `strehl-sony-ptp` `cdafa908...` (unchanged from the integration's) |
| clippy `-D warnings`, `--no-default-features --all-targets`, aarch64 and x86_64 Linux | 0, 0 | "Checking strehl-capture", clean |
| `systemd-analyze verify` (systemd 257.7) of the two watchdog units as they are | 1 | only "Command /opt/strehl-capture/strehl-capture-headless is not executable": the program is not installed in WSL |
| the same units with only the program's path pointed at the cross-built host in the temporary folder | 0 | clean |
| control: missing program and a misspelt key | 1 | "Unknown key 'ProtectSystm'", "... is not executable" |

The units are unchanged by this lane (`git diff e74f4a401 HEAD -- tools/` is empty). The linux lane ran verify on
the Pi itself, where the program exists; I may not touch the Pi, so the second row stands in for that. A first try
with `--root` failed every unit on `sysinit.target` (the option hides the system's own targets) and is not used.

### Builds and tests (MEASURED; host rows at c91aab38b, the code of the head)

| Check | Exit | Result |
| --- | --- | --- |
| `cargo test -p strehl-capture` | 0 | 196 passed (184 at e74f4a401, same tree, same flags; +12 new) |
| `cargo test -p strehl-capture --no-default-features` | 0 | 196 passed |
| clippy `-D warnings --all-targets --no-deps`, both feature sets | 0, 0 | clean |
| `cargo fmt -p strehl-capture -- --check` | 0 | clean |
| the Pi configuration (`build --no-default-features --bins`, Windows) | 0 | no warning |
| release `strehl-capture-headless`, `--no-default-features` (Windows) | 0 | no warning |
| `cargo test -p strehl-ui` (under the GPU lock), before the pre-flight change | 101, then 0 | 1812 passed and 1 failed: `frame_trace::...a_run_injects_due_events_at_their_targets_and_writes_once` (a 20 ms sleep against a 30 ms settle, under load; no `strehl-ui` file changed then); it passed alone 3 of 3, and the whole suite again: 1813 passed, 58 ignored |
| `cargo test -p strehl-ui` (under the GPU lock), at fbf7e5d16 and again at c91aab38b | 0, 0 | **1814 passed**, 58 ignored, each (1813 at the base line; +1 new) |
| `a_failure_is_said_before_connect_the_camera` with `capture-preflight.rs` put back to e74f4a401's | 101 | `[Camera, Failure]` against `[Failure, Camera]`; with the change: passes |
| clippy `strehl-ui --all-targets -D warnings`; `cargo fmt -p strehl-ui -- --check`; `build -p strehl-ui` | 0, 0, 0 | clean |

## Acceptance lines

| Brief's line | Result |
| --- | --- |
| Item 1: the watchdog switches the managed camera plug off, and the lamp's, after the host's death; the delay stated | **pass** (demo, helper: 4.42 to 4.99 s; Pi: about 5 s by the restarted host's sweep, or up to about 21 s by the timer, DERIVED; tests) |
| Item 2: a failed connect or a fault that does not clear cuts the camera's power, the state says so, the next connect powers it on, one cycle a request, never loops, partial RAW kept | **pass** (tests, demo `fault`); "partial RAW kept" ARGUED (the RAM folder is not touched) |
| The root's addition (rig day 2, d2): power cut, then connect, without restarting the host; what state survives | **pass** on the demo host and in tests (`d2`, `handcut`); the surviving state was the host's faulted connection (above). On the real camera and bridge: UNVERIFIED until the rig re-test |
| Item 3: the host's start switches off a camera plug left on by a run that managed it; by-hand sessions and restart flows stated | **pass** (tests, demo `restart`); read as "the previous run had managed power on" (above) |
| Item 4: without a managed plug the desktop and the phone page say the camera is not answering and must be switched off and on by hand | **pass**: words added; phone page VERIFIED by reading (`web/app.js` shows `failure.message` in "CAMERA NEEDS ATTENTION"); desktop VERIFIED in the real UI: offscreen renders of Capture against the demo host (`camera-safe/desk/`, PNGs force-added) show the `by_hand` words in the pre-flight strip and the Rig step; the `power_cut` words were hidden behind "Connect the camera" until the pre-flight change, and show after it |
| Managed power off or no plug: behaviour as today and no plug called, proven by a test | **pass** (`without_managed_power_...`; demo `unmanaged`, `noplug`); the failed connect's words are the one change, as item 4 asks |
| Failing input first | **pass** (9 of 9 mutations caught; the desktop test failed on the old order) |
| Demo with the plug fixture: kill, planted fault, managed off | **pass** (and no plug configured, restart, d2, hand cut) |
| A kill during a planted RAW transfer (demo) | **pass**, as a simulated 6 s capture (the demo has no transfer) |
| Linux: units verify, Pi-config build and cross-build without warnings | **pass** (units in WSL, not on the Pi; see above) |
| Host tests both configurations, desktop tests at the base line or better | host **pass** (196 and 196 against 184 and 184); desktop **pass** (1814 against 1813, at c91aab38b) |
| Clippy and fmt clean on the crates touched (`strehl-capture`, `strehl-ui`) | **pass** |

## Departures from the brief, and why

- **The brief is not in this worktree.** `briefs/camera-safe.md` is on `main` at c68953fdb, after this lane's base.
  I read it from the main checkout and changed nothing there.
- **Item 3 reads the dead run's record, not "managed power on" at the start.** Why: managed power was in memory
  and off at every start, so the literal rule could never fire; the record is left exactly when the dead run
  had managed power on. The root has since asked for managed power to be kept across restarts, and it is
  (see "After the review").
- **The clean reconnect also acts without managed power.** Why: the stuck state it clears (a faulted camera
  whose plug reads off, refusing Connect until a restart) arises precisely when managed power is off (after a
  restart, or a hand cut), and it switches nothing: it only lets go of a connection to an unpowered camera.
- **"After the retries the host already makes."** The host makes no retry of a camera transfer (it never
  retries a shutter). The check that a fault "does not clear" is one status read after it: a camera that answers is
  left as today. A bridge already poisoned answers nothing, so it counts as silent.
- **"A connect that fails" excludes the RAM refusal** (a RAW left in memory): it comes before the camera is touched.
- **Contract item 3 (a switch, off by default).** The brief asks for no new setting; everything new except the
  item 4 words sits behind managed power, which is off at every start. The words are not behind a switch because
  item 4 asks for them. No engine crate is touched, so no render hash applies (ARGUED).

## Not done, and risks

- **Not proven on the rig.** Everything here is on the loopback fixture and the demo host. On the Pi: the timer's
  pass, a real bridge's behaviour after a USB fault and a cut, and the camera after a power cut mid-download
  (UNVERIFIED). The next rig session should repeat line d2 with managed power on.
- **A cut restarts the camera's warm-up.** Any cut, also after a fault that a plain reconnect might have cleared
  (a poisoned bridge), costs the warm-up wait again.
- **A fault's probe can take up to 20 s** (the bridge's status timeout) before the cut, while the host reads busy.
- **The light after a capture fault**, as today: switched off when the exposure is known (MEASURED in a render
  run's plug log), left on when it is uncertain; the host's death switches it off. Not in the brief.
- **A plug that reads off is trusted.** A faulted camera is let go when its plug's last reading (under 20 s old)
  says off. A plug that misreported would make the host drop a faulted connection it could still use; Reconnect
  would then be needed, nothing worse (ARGUED).
- **Managed power is needed for item 1.** A host death with managed power off leaves no record, so nothing
  cuts the camera; the hand cut then works with one Connect. Since the rework managed power is kept across
  restarts, so it is off only when someone switched it off.
- **A clean stop with managed power on** (`systemctl stop`, the deploy) also switches the camera and the light
  off, by the timer or the next start. Intended, but the deploy's restart now resets the camera's warm-up.
- **On a Windows host** a watchdog helper process lives as long as managed power is on (the Pi uses the timer).
- **The watchdog's log line** says `hold watchdog: Managed power (owner gone): released`: hold wording.

## After the review (`reviews/camera-safe.md`, REWORK of one piece)

`impl/review-camera` was merged (plain merge, 7a898e6cc: git's own message, without this lane's trailer lines;
not rewritten). Three changes on top, each with a failing test first.

### 1. A dead run's record never cuts a later live session (the review's finding 1; the root's ruling)

The defect (MEASURED by the reviewer, and again here: the reviewer's test failed at 54105eb1a's code, "the
live session was cut: [("Managed power", true)] [Switch.Set ... off]"): run A dies managing power; run B starts
while the camera's plug does not answer, so B's start-up sweep cannot cut; the owner takes the camera back under
B; the next watchdog pass undoes A's record and cuts B's live camera and lamp.

The ruling, as built (`hold.rs`: `PowerDebt`, `adopt_power_records`, `Holds::{power_debt, pay_power_debt,
camera_claim, camera_claim_end, drop_power_debt}`; `worker.rs` hooks):
- What B's start-up sweep cannot undo, B adopts: it holds the record's lock, so a watchdog (which acts only on a
  dead owner's record) leaves it alone while B lives. If B dies too, the record is a dead owner's again and is
  undone at the next pass.
- B retries the cut it owes on its clock (every retry interval; 24 s on the host), and never while a Connect,
  Reconnect, camera Power on, scheduled stack or retakes request is under way (one in flight is waited for).
- The debt is dropped when such a request ends with the camera connected, or when a request switches managed
  power on. Its alert goes with it, and from then only B's own record stands. A restored managed power (below)
  is not a request and does not drop it.
- Tests: `review_a_stale_record_does_not_cut_a_later_session` (the reviewer's exact case: failed first, passes);
  `a_debt_left_by_a_host_that_died_too_is_still_paid` (B dies too: the cut still happens; passes before and
  after, the control); `the_owed_cut_is_paid_once_the_plug_answers_unless_the_camera_is_taken_back`;
  `a_connect_takes_the_camera_back_and_drops_the_debt` (through the worker). My own start-up test had asserted
  the defect ("the timer's pass gets it") and now asserts the ruling.

### 2. b1130c958, read as a critic

**I agree with it**, and the line it draws is right as far as it goes: a connect's own steps on the host and the
PC (folders, queued transfers, the recovery journal) never ask the camera, so their failure must not cut it or
blame it. Reading the real bridge's start (`backend.rs` `Native::connect_mode` and `configure`, `ptp.rs`
`serve`), three more failures come before the camera and were still on the camera's side of the line:
- **The bridge missing, unresolvable or not started.** Now `BeforeCamera` (test
  `a_missing_bridge_is_a_failure_before_the_camera`: failed by mutation first, passes).
- **A bridge of the wrong version** (its hello's protocol checks). Now `BeforeCamera` (ARGUED; no fake bridge).
- **The bridge's own RAM-folder check** (`/run/strehl-raw` on tmpfs, no swap). The bridge runs it before USB and
  exits without a word (its stderr is discarded), which the host read as "Sony bridge exited; inspect USB
  connection": a cut and the words blaming the camera. The host now runs the same check first
  (`ptp::check_host_ram`, Linux only), inside the steps marked `BeforeCamera`. ARGUED; not run on Linux.

What stays on the camera's side, rightly: no camera on USB ("found 0"), the USB interface busy (an old bridge
holding it; a power cycle frees it), the PTP session not opening, and every reply after the hello. One
remains ambiguous and is left there: "Open A7CR USB failed; check udev permissions" can be the host's
permissions or a camera still enumerating; the host sees only "Sony bridge exited" for both (UNVERIFIED).

### 3. Managed power survives a host restart (the root's addition)

Kept in `<state_directory>/managed-power.json` (`{"manage_power": true|false}`) whenever a request switches it,
and restored at the next start with its record (`Worker::keep_managed_power`, called by the host after its holds
are attached; a record that cannot be kept leaves it off and says so). Then item 3 holds at every start:
the previous run's record is swept (the plugs switched off) or adopted as a debt, and B's own record stands.
Test `managed_power_survives_a_restart` (control first: no file, off; on, kept and restored with its record;
off, kept off). It failed with the restore disabled (mutation), passes.

**What a restart still loses** (kept in memory only; not persisted in this lane): error correction (on, and
its retakes a plane); the plan held by the host (both marks, step, settle, approach, capture timeout, the
highlight ladder, the subject outline and its box); the preview survey and its suggested bounds; the sequence
counter (run folders are named by time). Kept already: holds' ticks and order, holds made in the UI, the
lens's travel ends, the warm-up seconds, the warm-up rule and sentinels, an armed schedule, pending transfers.
The camera's own settings (exposure, aperture, pixel shift) stay in the camera.

### Proof of the rework (MEASURED, at b0fddeab8, the code of the head)

| Check | Exit | Result |
| --- | --- | --- |
| `cargo test -p strehl-capture`, and `--no-default-features` | 0, 0 | **205 passed** each (199 at the review's b1130c958; +6) |
| clippy `-D warnings`, both feature sets; fmt `strehl-capture`, `strehl-ui` | 0, 0; 0, 0 | clean |
| the Pi configuration (`--no-default-features --bins`); release host | 0, 0 | no warning |
| Linux in WSL: the deploy's cross-build; clippy aarch64 and x86_64 | 0; 0, 0 | no warning; `strehl-capture-headless` `9700df6d...`, **`strehl-sony-ptp` `fa00af42...` (changed: `ptp.rs` gained `check_host_ram`, so a deploy now swaps the bridge too)** |
| units in WSL: as they are; program path at the cross-built host; broken control | 1, 0, 1 | as before (only the missing `/opt` program; clean; the control fails) |
| `cargo test -p strehl-ui` (GPU lock) | 101, then 0 | 1813 + the load-sensitive `frame_trace` timing test failed once; the whole suite again: **1814 passed**, 58 ignored |
| demo `kill`, `d2`, `handcut`, `restart`, `unmanaged` (debug host of the head) | 0 each | kill: both plugs off +0.30 s (the helper's 5 s pass); d2: off at +4.89 s, one Connect after the restart; handcut: let go 1.9 s after the cut, one Connect; restart: start-up sweep +0.01 s, and the restarted host's own record stands (managed power restored); unmanaged: no switch request |
| failing first, by test or mutation on the committed tree | 101 each | the reviewer's case (cut seen); restore disabled ("restored"); bridge error not marked (`BeforeCamera` missing) |

## The ruling of the second review: the host cuts only what it is answerable for (545366094)

The second review accepted 29246395d and raised one point: with managed power restored at start, every
restart, deploy or outage cut the camera on the record alone, even one the owner had switched on by hand
(a firmware update is the harmful case). The ruling, as built:

- **The record says whether the host is answerable.** `Undo::PowerOff` gained `engaged` (default false): set
  when this host switches the camera's plug on or connects it, cleared when it powers it off (standby and
  cut, any of its cuts) or lets go of a camera whose plug was cut by someone else.
- **At start**, a dead run's record is undone only when `engaged`; otherwise it is removed and nothing is
  switched. **The watchdog's cut at death is unchanged**: its passes undo the record either way.
- **A clean stop** (Ctrl-C, and now SIGTERM, which `systemctl stop` and the deploy send; before, SIGTERM ended
  the process at once): with managed power on, nothing running and the camera powered or connected by this
  host, the camera is put in standby (when connected) and its plug switched off, and the record is released.
  The lamp is left as it is. A power-off that fails leaves the record for the watchdog.
- **A clean stop during a capture** (or any command): nothing is done; the process ends at once (the worker
  is told to stop but not waited for), the capture is cut short with its RAWs and journal as after any
  interruption, and the record stays, so the watchdog cuts the camera and the lamp after the host has gone
  (about 5 s on the Pi by the restarted host only after a crash; after a stop, the timer's pass, up to about
  21 s). That is today's behaviour: before, SIGTERM ended the process at once with the same result.
- **A plug found on at a start** with managed power restored, which no dead run was answerable for, is left on,
  and the state says: "The camera's plug is on and was not switched on by Strehl: it is left on."

Tests (MEASURED): `a_clean_stop_powers_the_camera_off_and_a_later_hand_on_is_not_cut` (off at the stop, in
standby first, record released; then on by hand, restart: no switch, the words) and
`an_unclean_death_then_a_start_cuts_only_what_the_host_powered` (died having powered the camera: cut at the
start; control: died having powered nothing, plug on by hand: left on, the words). Failing first by mutation
on the committed tree: the clean stop doing nothing (the first test fails: no `off`); the start cutting
regardless (the control fails: the hand-on plug cut); no words (both fail). The start-sweep tests now mark
their dead run answerable.

Checks at that commit (MEASURED): `cargo test -p strehl-capture` and `--no-default-features`: **207 passed**
each, exit 0; clippy `-D warnings` both configurations and fmt: clean; the Pi build and `cargo check -p
strehl-ui --all-targets`: no warning; in WSL the deploy's cross-build (`strehl-capture-headless` `e427124d...`,
`strehl-sony-ptp` `fa00af42...`), clippy aarch64 and x86_64: exit 0, no warning; the units as before. The desktop
suite was not rerun (no desktop file changed; 1814 at 29246395d).

## Review note d0878d38d: every path that opens or powers the camera marks the host first (d52aa046d)

The reviewer argued that Reconnect opened the camera unmarked. **Confirmed** by a failing test
(`a_camera_opened_by_reconnect_is_cut_after_a_death`: managed power on, the camera stops answering and the host
cuts it; the owner switches the plug on again by hand; Reconnect opens it through its own factory call; death;
restart before the timer: no cut at the start). The cause was narrower than "never marked": Recover set the
flag in the state only, never in the record the start reads. Now `set_engaged` (state and record) runs
**before** the camera is touched on every path that can open or power it. MEASURED: the test fails with
Recover marking the state only (the old code: "left: []", no cut) and with the mark removed; it passes 3 of 3
with the fix. A first version of the test raced (with managed power on the host cuts a silent camera at once,
so its fault state could pass unseen) and was rewritten along the host's cut.

Paths checked (`worker.rs`, every `factory()` call and every switch of the camera's plug on; VERIFIED by
reading, `grep` of `factory()` and `Outlet::Camera` in the crate):

| Path | How it reaches the camera | Marked |
| --- | --- | --- |
| Connect | `connect_camera` (the factory) | before the factory |
| Power on, and Connect while the plug reads off | `wake_camera`: `supply_on`, then `connect_camera` | before the plug, and before the factory |
| Reconnect (Recover) | its own factory call; `supply_on` first when the plug reads off | before the factory (was: state only, after) |
| A scheduled stack's start | `wake_camera` or `connect_camera` | as above |
| Retakes and passes after a capture | `wake_camera` when the camera was switched off | as above |
| The automatic power cycle after a fault | the cut marks it not answerable; the next Connect or Reconnect above marks it again | as above |
| A capture's own start, the stillness probe, the lamp check, the calibration (sweep, test pairs, survey) | the desktop sends `start`, `capture_positions`, `survey` and focus commands; the host refuses each without a connected camera, so each uses the camera one of the paths above opened | already marked |
| The light | `Power` light: its own plug only, never the camera's | not the camera |

Checks (MEASURED, the final tree): `cargo test -p strehl-capture` and `--no-default-features`: **208 passed**
each, exit 0; clippy both configurations and fmt clean; the Pi build and, in WSL, the deploy's cross-build and
clippy aarch64 and x86_64: exit 0, no warning (run on the fix before the test was rewritten; no product code
changed after). One run of the whole suite failed c8b's `hold::tests::standing_holds_are_kept_taken_over_by_
the_capture_and_released_on_leaving` once, under load, in one configuration; it passed in both on the rerun.

The tests' host deaths now wait until the old worker thread has ended (a snapshot or a bench still holding
the holds kept the record's lock, so a "dead" host could look alive).

## On the real rig (build 696f7c774, 2026-12-11 afternoon)

MEASURED on the rig by lane rig-day2, as the root relayed them to this lane. **Source:** the rig lane's record
`experiments/frontier-impl-2026-12-10/rig-day2.md` (branch `impl/rig-day2`); when this was written (its copy in
`C:\strehl-scratch\impl\wt\rig-day2`, last changed 13:59) it did not yet hold this re-test, so these figures are
cited from the root's message and should be checked against that record once it is written.

| Case | Result on the rig |
| --- | --- |
| Host killed (managed power on) | camera's plug cut after **5.6 s**, the lamp's after **6.2 s** (systemd's restart and its start-up sweep) |
| The restart | managed power survived it; **one Connect** brought the camera back |
| systemd's restart blocked | the watchdog timer cut both plugs after **19.1 s** |
| A 20-plane stack | ran with **no cut** |
| A clean stop, the plug switched on by hand, a host start | **no cut**; the state read "The camera's plug is on and was not switched on by Strehl: it is left on." |

**One defect from the last case:** the line stayed after the plug was switched off at the plug. Fixed in
7264bca04 (one commit, fix and test): the state keeps it as a flag (`plug_on_by_hand`) and drops it, with the
message while it is still that line, when the plug reads off (the status thread's reading; no request), when the
host itself powers or connects the camera, and when managed power is switched off. Test
`the_by_hand_line_follows_the_plug`: failed first ("Timeout (the line cleared): ... it is left on."), passes 3 of
3. The merge of `impl/integration` (696f7c774) is 50785b41e.

Checks at 7264bca04 (MEASURED): `cargo test -p strehl-capture` and `--no-default-features`: **212 passed** each,
exit 0; clippy `-D warnings` both configurations and fmt: clean; the Pi build: no warning; in WSL the deploy's
cross-build (`strehl-capture-headless` `6955ecfd...`, `strehl-sony-ptp` `fa00af42...`) and clippy aarch64 and
x86_64: exit 0, no warning; the units as before.

## The root's ruling: "Shut down camera" on a camera that does not answer

My question (should "Shut down camera" cut a camera that is not answering without standby?) was answered yes.
Built in its own commit on top of 938df521e, failing tests first:

- A shut-down request (`power` camera off) on a camera known not to answer (phase `fault`, words that say so,
  or a failure with no connection left; a faulted camera is asked for its status once) cuts the plug without
  standby, lets go of the bridge as after any cut, and says: "The camera did not answer, so Strehl cut its power
  without standby. Reconnect to switch it on and connect afresh." (`not_answering`: `cut_without_standby`). A
  camera that answers is shut down as before; if its standby fails and it then gives no status, it is cut too.
- It is accepted with the last exposure uncertain (there is nothing left to finish), with managed power on or
  off, and `power.can_stop_camera` offers it. With no plug configured the request is refused with "No camera
  plug is configured: switch the camera off by hand".
- Reconnect switches the camera's plug on first whenever the state says the camera was not answering (it did so
  only with managed power before), so the words' "Reconnect to switch it on" holds.
- Tests: `shut_down_cuts_a_camera_that_does_not_answer` (control first: an answering camera whose standby fails
  is not cut; then idle fault, then a capture fault with the exposure uncertain, then no plug) and
  `the_session_offers_shut_down_for_a_camera_that_does_not_answer`. On 938df521e's code both failed (no `off`
  switch; `can_stop_camera` false); with the change both pass (MEASURED).

## Processes and scratch

Every host, fixture and watchdog helper I started was stopped by its id (the scripts print each); helpers that
had nothing left to do exited by themselves. Three helpers left by the first render runs (their hosts were stopped
after the fixture, so their records could not be undone and they kept retrying) were found by command line and
stopped by their ids, and the render script now stops its helpers. Test stand-ins (60 s sleeps) left by
mutated runs were stopped by their ids or had already ended. At the end no process of mine was running (a
`Win32_Process` query by command line). Scratch `C:\strehl-scratch\impl\camera-safe\` was deleted at the end;
the worktree's `target` is left for the root.

## Merging beside lane `hold-state`

My changes in `hold.rs` are the record kind (`Undo::PowerOff`), `Lease::create_standing`, `sweep_with`, the
start-up alert's words for the power record (`restart_alert`, used in `Holds::open_switching` and
`sweep_again`), four `Inner` fields and the `Holds` power methods. I did not touch how a hold's state is
reported (`public`, the desktop link, `desktops_lost`). Possible textual overlap: `Holds::open` (renamed body
`open_switching`) and `sweep_again`'s alert message.
