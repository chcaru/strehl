# Review of lane camera-safe (2026-12-11)

Reviewer: independent (also reviewed lane linux: the deploy, the units, the heartbeat). Worktree
`C:\strehl-scratch\impl\wt\review-camera`, branch `impl/review-camera`. Reviewed head **54105eb1a** (seven
commits on e74f4a401, plus "Shut down camera" cutting a camera that does not answer). My fix is b1130c958 on
top. Software only: demo host and Windows tests. Nothing was run on the rig, the Pi or the owner's install.

## Verdict

**REWORK, of one piece.** The rest stands, with one fix of mine that needs another reader.

- **The defect:** a dead run's managed-power record can cut the camera and the lamp of a later, live session,
  mid-capture. Measured below.
- **What stands:** the death cut, the clean reconnect, the words and the pre-flight change.

## Findings, by weight

### 1. REWORK: a stale record cuts a later session (MEASURED)

The case, step by step:
- Run A manages power and dies. Its record (`Managed power`, `Undo::PowerOff`) stays on disk.
- Run B starts while the camera's plug does not answer, so B's start-up sweep cannot cut. The record is
  kept "for the next pass", and the alert tells the owner to switch the camera off and on by hand.
- The owner carries on. B manages power, and the camera is switched on for a new session.
- The next watchdog pass finds A's record (its owner is gone) and switches the camera's plug off, then the
  lamp's, in the middle of B's session.

This retry repeats every 20 s until it succeeds, however much later that is.

- **Where it is likely:** after a power outage. The Pi boots and its host starts before the plugs have
  rejoined Wi-Fi.
- **What it hits:** the worst case the root named, a cut during an exposure or a RAW download on a healthy
  host.
- **Test** (written in this review, run, then removed: it fails by design and is not committed), at 938df521e;
  `hold.rs` is unchanged at 54105eb1a:

```rust
#[test]
fn review_a_stale_record_does_not_cut_a_later_session() {
    let dir = tempfile::tempdir().unwrap();
    let records = dir.path().join("records");
    let plugs = Plugs::start();
    let a = open(dir.path(), &plugs);
    a.guard_power(true).unwrap();
    drop(a);
    plugs.camera_unreachable.store(true, std::sync::atomic::Ordering::SeqCst);
    let b = open(dir.path(), &plugs);
    assert!(has_records(&records));
    plugs.camera_unreachable.store(false, std::sync::atomic::Ordering::SeqCst);
    b.guard_power(true).unwrap();
    plugs.rig.set(crate::power::Outlet::Camera, true).unwrap();
    plugs.clear();
    let swept = sweep_with(&records, Some(&switch(&plugs)));
    assert!(plugs.is_on(CAMERA_IP), "... {:?} {:?}", swept..., sets(&plugs));
}
```

`cargo test -p strehl-capture --lib -- review_a_stale_record` failed (exit 101):
`[("Managed power", true)] ["Switch.Set 10.42.17.22 {"id":0,"on":false}"]`.

The lane's own test `the_start_up_sweep_switches_off_what_a_dead_host_managed` asserts this behaviour as
intended ("The timer's pass gets it once the plug answers").

**What rework must decide:** when does a dead run's cut stop being wanted? One sound rule: the record is
superseded once the new host takes the camera back. That means a successful Connect or Power on, or managed
power switched on by the new host. At that point the record is removed and only its alert stays. Then the test
above passes, and its control still cuts: with nothing taken back, the pass cuts once the plug answers.

### 2. FIXED (b1130c958, needs another reader): a connect refused before the camera is asked cut the camera

The case: before `PcCamera::connect` asks the camera, it does several things on the host and the PC:
- delivers queued transfers to the PC (`deliver_pending`);
- finishes pending ones;
- replays the recovery journal.

If the PC is asleep or unreachable after an interrupted download (the d2 aftermath), that fails. The lane
treated it as "the camera is not answering": with managed power the camera's plug was cut, the words blamed the
camera, and every Connect cost a power cycle.

- **Fix:** those failures now carry `transfer::BeforeCamera`, with the words unchanged. `camera_safe` treats
  them like `UnboundRaw`.
- **Test:** `a_connect_refused_before_the_camera_is_asked_cuts_nothing`. It failed on 54105eb1a (`Switch.Set
  ... "on":false` seen) and passes after.
- **Suite:** host tests 199 passed in both configurations; clippy (both configurations) and fmt clean. MEASURED.

### 3. Protection is off after every host restart until managed power is switched on (ARGUED; the lane's own note)

Managed power is not kept across a restart, so after any restart (a deploy, a crash and systemd's restart, a
reboot) there is no record and no death cut. That holds until the owner or the desktop switches managed power
on again. The 05:38 sequence of rig day 2 can therefore recur. The rig must check `power.manage_stack` is
true before every test.

### 4. Low

- **A poisoned bridge counts as silent.** After a bridge reply timeout (the group's `timeout_s` + 20 s) or a
  dead bridge, `status()` refuses without asking the camera, and the plug is cut at once. Defensible: the
  bridge gave up after the timeout. A camera merely slower than the plan's capture timeout is cut. ARGUED.
- **"Plug reads off" is not "camera unpowered" for a camera with its own battery.**
  - The plug reading is trusted only when fresh: unreadable or older than 20 s reads as null, and nothing is
    let go (VERIFIED, `RigPower::status`). A switch by the host publishes its readback, so there is no stale
    "off" after the host's own power-on.
  - But a camera on a battery stays on after the cut, and the bridge is ended after 10 s while it may still be
    working.
  - Generic rigs could have this. Checking `camera_usb_count()` before ending the bridge would catch it.
    UNVERIFIED for the owner's rig (dummy battery assumed).
- **The new "Shut down camera" path** counts any failure with no connection as "does not answer" and cuts
  without standby. That includes a failure that was not the camera's, though after b1130c958 such a failure no
  longer says "not answering". It is an explicit owner action and standby needs a connection anyway, so it is
  acceptable.

## Answers to the questions

### Can anything cut the camera when it should not?

- **A healthy host during an exposure or download:** only through finding 1, or through a capture that ends
  in a fault after which the camera does not answer a status read (or the bridge is poisoned). The idle
  status loop does not run during a command. ARGUED by reading `run`, `camera_safe` and `Native::receive`.
- **A slow but living host:** no. The watchdog's "owner gone" is the record's file lock, released only when the
  process ends; time plays no part. VERIFIED by reading; the lane's control test covers a live owner.
- **A restart by the deploy:** the deploy refuses while capturing or connected. The death cut then switches
  the camera and lamp off by the timer (≤ about 21 s) or at the next start. Intended.
- **A restart by systemd:** `Restart=on-failure` restarts only after a crash or kill. A capture is lost then
  anyway.
- **Managed power off:**
  - no record, no cut;
  - the `unmanaged` demo: no switch request, only plug reads, as before;
  - with plugs configured, a faulted camera whose plug reads off is let go (the lane's departure), which
    switches nothing.

  MEASURED by the demo.

### Can the camera still be left on?

- **The host dies before the record:** the record is written before `manage_power` is set, so this is not
  possible while managed power is on. It is the normal case after a restart (finding 3).
- **The plug call fails or times out:** the record is kept and retried at every pass. That is right for the
  dead run, but it causes finding 1.
- **The Pi loses the network:** nothing can cut until it returns; the alert says so.
- **A stale record:** finding 1, the opposite way round.

### The timer path's arithmetic (21 s)

- **The timer:** a pass about every 20 s (`OnUnitActiveSec=20s`, `AccuracySec=1s`). The lock frees at death,
  so worst case 20 + 1 s, plus the plug calls: about 0.5 s normally, up to 3 s each with two plugs if one
  times out. About 21 s, at most about 27 s. Right.
- **Systemd's restart:** `RestartSec=5`, then the start-up sweep: about 5 s, only after a crash or kill, not a
  clean stop.
- **Units:** the lane changed no unit file (VERIFIED: no `tools/` change), and the watchdog unit already has
  the network it needs. The timer must be installed; the deploy reviewed under lane linux does it.
- **The death cut, MEASURED on the demo** (Windows helper): plugs off at +4.91 s after the kill (lane: 4.4 to
  5.0).

### The clean reconnect

The bridge is ended after 10 s only after a successful cut, or a fresh off reading. With no power, its USB work
cannot continue; it writes RAM files under their final name, and a partial one remains as today, refused by the
next Connect's RAM check.

The battery exception and the unreadable plug are under finding 4. The demo case `d2`: one Connect brings the
camera back after the death cut and a restart, with no second restart. MEASURED.

### With managed power off and no plug

- The demo `unmanaged` and the lane's `noplug` show no plug switched; `noplug` makes no request at all.
- Only the failure words change ("Switch it off and on by hand"), which item 4 asks for.
- Byte-for-byte otherwise. ARGUED.

### Pre-flight order

With a failure set and no connection, "Recover" (it opens the recovery card) now comes first and "Connect the
camera" second. Nothing new hides behind it:
- the Busy and guide-frames lines were already in the same else-chain behind a failure;
- a failure that Recover cannot fix (a RAW left in memory) was refused by Connect too.

ARGUED by reading.

### Conflict with lane hold-state (5e71da55a)

One hunk, in `hold.rs` `Holds::open_switching`: the start-up alert for a record not released.
- hold-state changed the alert's form (`Alert::failed`, with its new fields).
- camera-safe changed its words (`restart_alert`, with the managed-power sentence).

Both must win: `alerts.push(Alert::failed(s.name.clone(), restart_alert(&s.name, s.failure.as_deref())));`.
The other camera-safe edit (`al.message = restart_alert(..)`) merges cleanly.

MEASURED: a trial merge of 938df521e with hold-state, resolved this way, passed `cargo test -p strehl-capture`:
198 passed, exit 0. The trial was aborted afterwards. 54105eb1a does not touch `hold.rs`.

## What the rig must prove (15:30)

1. **Before every case:** managed power on (`power.manage_stack` true), the watchdog timer installed and its
   heartbeat fresh.
2. **d2 with managed power on, camera idle:** kill the host by signal 9. The camera's plug goes off within
   about 5 s (systemd's restart), then one Connect brings it back.
3. **The same with the restart prevented** (stop, then kill): the timer cuts within about 21 s.
4. **A full stack with managed power on:** no plug-off until the stack's own end. Check the plug log.
5. **Not on the rig unless decided:** finding 1, the plug unreachable at a start. It needs the rework first.

## What I ran

| Command | Exit | Result |
| --- | --- | --- |
| `cargo test -p strehl-capture --lib -- review_a_stale_record` (938df521e + the test) | 101 | the stale record cut the live camera |
| trial merge with `impl/hold-state`, `cargo test -p strehl-capture` | 0 | 198 passed |
| `... -- a_connect_refused_before` on 54105eb1a + test | 101 | plug switched off |
| `cargo test -p strehl-capture`, and `--no-default-features` (b1130c958) | 0, 0 | 199 passed each |
| clippy both configurations `-D warnings`; fmt | 0, 0; 0 | clean |
| `demo.py kill`, `unmanaged`, `d2` (debug host of b1130c958) | 0 each | +4.91 s / +4.92 s; no switch; one Connect |

Not run: the desktop tests (no desktop file changed by me), WSL or Linux builds, the units' verify (unchanged).
Every process started was stopped by its id by the lane's script; none left (`Win32_Process` by command line).
Scratch deleted.

## Second pass: 54105eb1a..29246395d (2026-12-11)

**Verdict: ACCEPT**, with one choice left to the root (item 3 below). Host tests at 29246395d: `cargo test -p
strehl-capture` exit 0, **205 passed** (MEASURED), including my stale-record case as the lane's
`review_a_stale_record_does_not_cut_a_later_session`.

1. **The adopted record (finding 1 reworked).**
   - **How it works:** after its start-up sweep fails, B takes the dead run's record and its file lock.
     While B lives, no watchdog can act on the record; if B dies too, the record has a dead owner again and is
     undone (test `a_debt_left_by_a_host_that_died_too_is_still_paid`).
   - **No gap and no double cut:** at every moment exactly one process holds the lock or none does, and a
     record with no holder is a dead owner's, which the watchdog undoes. A dead run's record and B's own
     record both cutting is idempotent (both say "off").
   - **A connect pauses the retry, bounded:** the pause lasts only while a Connect, Recover, scheduled stack,
     follow-up or Power on request runs. Each of those ends: bridge replies have timeouts and the USB wait is
     30 s. A retry under way finishes before a connect starts (one mutex), so the connect then switches the
     camera back on. ARGUED by reading.
   - **The debt is dropped** when a request leaves the camera connected, or managed power is switched on by a
     request. A restore at start does not drop it (right).
2. **The bridge.** `ptp.rs` gains only a function: it is the host's copy of the bridge's own RAM-folder check
   (`/run/strehl-raw`, tmpfs with noswap, no swap), run in the host before the bridge starts. The bridge's code
   and its protocol are unchanged.
   - `backend.rs` is the host's side. It changes only error classification: a missing bridge, a bridge that
     will not start, and a wrong protocol version are now marked `BeforeCamera`. VERIFIED from the diff.
   - The bridge binary's hash changes only because the shared library code changed.
   - The host's check runs in the same sandbox as the bridge it starts, so it sees the same mounts.
   - **The rig must prove:** after the deploy, one Connect, a four-shot group captured and downloaded, and a
     Disconnect, with the new bridge.
3. **Managed power restored at start (open, the root's choice).** It is now kept, so every host death or
   restart with it on cuts the camera and the lamp: at the next start, by systemd's restart, or by the timer
   within about 21 s. That includes clean stops: a deploy, `systemctl stop`, a reboot.
   - **What the host knows before it cuts:** only the record. Nothing about the camera, which may be in a
     by-hand use the host cannot see, such as a shot to the card or a firmware update from another computer,
     since the host's camera is disconnected then.
   - **Flows that cut:**
     - a deploy or restart while the owner uses the camera by hand under managed power;
     - a power outage, when the plugs stay on and the Pi reboots.
   - A cut during a firmware update is the dangerous one. ARGUED; not seen on any flow in the record.
   - **Options for the root:**
     - keep it (the owner's word: never leave the camera on);
     - or, on a clean stop with no camera connected to this host, remove the record (no cut), and cut only
       after a crash.
4. **Never managed, or no plug:** the state file is read at start and written only by a managed-power request,
   which needs the plugs configured. With managed power never switched on, or no plug, there is no file, no
   record, no plug switch: today's behaviour except item 4's words. VERIFIED by reading `keep_managed_power`
   and `PowerPlan`.

**Third pass (545366094): one case.**
- **The case:** Recover/Reconnect opens the camera through `factory()` directly (worker.rs ~1585), not through `connect_camera`. A camera connected that way, including a hand-powered one after a fault (the usual d2 recovery), is never marked `engaged`. If the host then dies, systemd's restart (5 s) reaches the start sweep before the timer's pass (up to 20 s). The sweep reads `engaged: false` and removes the record without a cut, so the camera is left on. ARGUED by reading.
- **Fix:** mark engaged where the host connects or powers on, before the act. `supply_on` and `connect_camera` mark it after (a millisecond-to-seconds crash window). The clean-stop marker cannot be forged: the record is removed only after a successful power-off, and its writes are atomic. VERIFIED by reading.
