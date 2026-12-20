# Lane qf-rigsessions, stage zero (2026-12-20): the rig in unattended sessions, read and planned

Ledger row `quality-fixes-qf-rigsessions-2026-12-20`. Worktree `C:\strehl-scratch\impl\wt\qf-rigsessions`
(`impl/qf-rigsessions`, from main of 2026-12-20). Stage zero only: records and code read. No program that talks
to the thermostat, the plugs, the Pi, the camera or the lamp was run, and no capture was taken. The only
look at the owner's files was a listing of names, sizes and times under `%LOCALAPPDATA%\Strehl`
(PowerShell `Get-ChildItem`, 2026-12-20). Nothing key-bearing was opened.

Labels: MEASURED (read from a device or file this stage), VERIFIED (read in code), DERIVED (follows from
read facts), ARGUED, UNVERIFIED.

## 1. The answer first: the heating restore does not return the setting found

**Every release path ends at Heat 21 °C, whatever the thermostat read when the hold went on.** The product
carries what the hold found but nothing uses it.

- The product ships no thermostat driver. A hold is two programs the user supplies (`hold.rs` 1-16). The
  first line `hold` prints is kept as the token (`hold.rs` 1175-1181, 995-996), and every release runs the
  user's `release` with that token as an extra argument and in `STREHL_HOLD_TOKEN` (`hold.rs` 43, 770-776,
  1206, 1236). The product's hold code contains no temperature (VERIFIED: no match for a temperature or
  "thermostat" in `hold.rs`, `hold-desktop.rs`, `hold-sys.rs`, `hold-notice.rs`, `receiver-service.rs`).
- The owner's Heating hold is `on: desktop`: the PC's desktop runs `heating-hold.py` from the folder
  beside its Capture settings (`capture-client.rs` 67-72, `hold-desktop.rs` 118-130). The repository copy
  of that program, [owner-heating-hold.py](../frontier-impl-2026-12-10/rig-night/owner-heating-hold.py),
  says it in so many words: `HOLD_C, RELEASE_C = 15, 21` (line 43); `hold` prints the found
  `mode/target` as the token, then writes Heat 15 (lines 62-71); `release` writes Heat 21 "whatever the
  token (the owner's rule)" (lines 8-9, 72-76). VERIFIED in the copy.
- The installed copy is the 16:21 version of 2026-12-11 by size and time: `heating-hold.py` 3,986 bytes,
  written 2026-12-11 16:21:20, the same size as the repository copy; the change to "Heat 15 / Heat 21" is
  recorded at 16:21 that day ([rig-day2.md](../frontier-impl-2026-12-10/rig-day2.md) 523-537). MEASURED
  (listing); byte identity UNVERIFIED (the file may not be opened or hashed). `t6-heat-target.py` is 3,747
  bytes installed against 3,814 in the repository: they differ, cause unknown (UNVERIFIED).
- The weak point was recorded before: "the owner's script releases to Heat 21 °C whatever the token"
  ([frontier README](../frontier-impl-2026-12-10/README.md) 1107-1109), and the product's own guide warns
  that a fixed restore "sets your fixed setting, not what was there before" (`docs/pi-capture.md`
  214-218).

**What the hold records before it holds.** The desktop first runs `check` with an empty token: exit 0
means "found held", and then the record keeps no `check` (`hold-desktop.rs` 1356-1370). It writes the
record and its lock (`hold-desktop.rs` 1359-1376; `hold.rs` 1117-1159), makes sure the watchdog helper runs
(1377-1383), runs `hold`, keeps its first line as the token (1384) and runs `check` again (1393-1399). The
owner's token is the found mode and set point (`owner-heating-hold.py` 67); the program also logs the
found pair to its own log beside it (line 70). VERIFIED.

**Fixed targets written anywhere.** In code: none (above). In the owner's program: 21 for release, 15 for
hold (line 43); `check` calls 20.5 or more "released" and 15.5 or less "held" (lines 77-85); the write
helper refuses targets outside 10 to 23 (`owner-t6-heat-target.py` 64-66). In lane scripts: `n6probe.py`
66-67 writes 21 as its put-back; `d8acc.py`, `d8notice.py`, `d8step4.py`, `d8end.py`, `d9close.py`,
`d9restart.py` wait for 21 as "released"; `n7restand.py` calls 21 the owner's set point. In records: Heat
21 as "as found" throughout (`rig-handover.md` 44, 91, 156, 177, 405; `briefs/rig-night5.md` 9; rig day 12
as found and as left). Scripts that never write a target: `deadman2.py` writes the mode Heat only (10,
62-65), so after a stuck hold it would leave Heat 15; `night.py` `restore` writes the found mode and checks
the target (96-103); rig day 12's dead-man has no thermostat step (`rig-day12.md` 69). VERIFIED by reading.

### Where the thermostat ends, case by case

Release paths. Each runs the same `release` program, so each ends at **Heat 21** (DERIVED from the code
cited and `owner-heating-hold.py` 72-76):

| Case | Path in code |
| --- | --- |
| Stack complete, stopped or failed | `Holds::end_run`, `release_one` asks the desktop (`hold.rs` 3082-3124); desktop `release` (`hold-desktop.rs` 1430-1521) |
| The 90-minute cap, mid-capture (the stack goes on, marked) | host `tick` (`hold.rs` 3269-3278); `cap_at` = hold time + `max_minutes` (3769-3773; standing 4851) |
| A kept hold's time up after a completed stack | `take_kept_due` (`hold.rs` 3280-3285); never past its cap (4221) |
| Release now, Retry, the host's no-token restore | `restore` / `restore_idle` run `release` with an empty token (`hold-desktop.rs` 1568-1614) |
| The desktop closed or killed | its detached watchdog sweeps "owner gone" every 5 s (`hold.rs` 1394-1413, 1567-1579); 7 to 12 s MEASURED on day 2 |
| The Pi host dies, or the PC and the Pi lose each other | the desktop releases after 30 s without contact (`hold-desktop.rs` 127, 691-719) |
| The host restarted | released on the changed boot (`hold-desktop.rs` 639-641, 708-709) |
| Windows sleep, shut-down, restart or log-off notice | given back at the notice (`docs/pi-capture.md` 206-213) |
| `hold` itself failed (thermostat unreadable): the start is refused | the record is kept whatever `hold` did (`hold-desktop.rs` 1401-1413) and the row stays held (`hold.rs` 3776, 3810-3813), so the end still runs `release` |
| The record past its deadline (cap + 4 min) with the desktop alive | watchdog "deadline" sweep (`hold-desktop.rs` 1346; `hold.rs` 1414) |
| The PC starts again after a crash | the default receiver sweeps at log-on, every 30 s for up to 12 h (`receiver-service.rs` 22-46, 67-92) |

Paths that end somewhere else:

1. **The release program fails** (the thermostat or the PC's own network unreachable, a HomeKit error, a
   time-out): the thermostat keeps the hold's **Heat 15**. The desktop retries every 24 s
   (`hold-desktop.rs` 128, 746-750); the host retries five times over two minutes, then shows an alert
   (`docs/pi-capture.md` 166-168); the watchdog retries every 5 s once the deadline has passed, for at
   most 48 h (`hold.rs` 1571). DERIVED.
2. **The PC loses power, crashes or restarts mid-hold**: Heat 15 until the owner's account logs on and
   the default receiver sweeps (above). With no log-on, Heat 15 stays. Whether this PC logs on by itself
   is UNVERIFIED. The thermostat has no timed hold (`rig-day2.md` 501-515).
3. **A test desktop on scratch Capture settings** (how every rig night ran it): its records sit in the
   scratch `holds\`, and the receiver sweeps only the default desktop's records (`main.rs` 303-330). After
   a PC crash nothing gives that hold back until the same test desktop is started again. **Heat 15**
   indefinitely. DERIVED.
4. **A sleep whose release did not get out**: Heat 15 until the PC wakes (`docs/pi-capture.md` 210-211).
   The receiver asks Windows to keep the system awake while it runs (`receiver-service.rs` 96-120), which
   argues against an idle sleep (ARGUED).
5. **The setting found is at or under 15.5 °C**: `check` reads it as "held" before the hold, so the
   record keeps no check and no release is verified (`hold-desktop.rs` 1356-1370). Release still writes
   21. **If it is under 15 °C, `hold` raises it to 15** and the furnace can run during the capture.
   If the mode found is Off or Cool, `hold` turns heating on at 15. DERIVED from `owner-heating-hold.py`.
6. **A lane dead-man**: `deadman2.py` writes the mode only and leaves the target where it is (Heat 15
   after a stuck hold); rig day 12's has no thermostat step. A dead-man on this PC dies with the PC.
   VERIFIED (reading).

No path writes Off: since 2026-12-11 16:21 a stuck hold leaves Heat 15, not an unheated house (ARGUED from
`rig-day2.md` 523-542 and the installed file's time).

## 2. How a rig session has been run from this PC

Source: [rig-handover.md](../frontier-impl-2026-12-10/rig-handover.md) sections 1 to 3, as used up to rig
day 12, with the scripts in `experiments/frontier-impl-2026-12-10/rig-night/` and the helpers in
`experiments/frontier-2026-12-10/rig/` (VERIFIED by reading).

1. Scratch and capture folders; `STREHL_RIG_SCR` and `STREHL_RIG_KEEP` set (handover 94-98).
2. As found, reads only: `session.py found` (the host's state to `found.json` and the thermostat to
   `heater-found.json`), `day2.py read` (host settings and plugs), `pi.py look` (unit, PID, binary
   hashes); list Strehl processes and note the receiver's pid; locks and free space (handover 99-107).
3. Back up and hash the owner's files (handover 108-110). Under today's sheet only three may be hashed.
4. Arm the dead-man before anything is powered: `detach.py deadman deadman2.py watch 360 HH:MM`. It fires
   on a heartbeat older than 360 s or at a deadline, waits for the host to be idle, sets Heat (mode
   only), puts the host settings back, turns lamp and camera off through the host and then cuts both
   plugs directly, releases any standing hold, and reads back (handover 111-131; `deadman2.py`).
5. Loggers: `thermolog.py` (thermostat reads every 30 s) and `d3log.py` (handover 134).
6. The Pi host (`strehl-capture` unit: `strehl-capture-headless` and `strehl-sony-ptp`) as installed;
   `deploy-pi.py install` only when a payload changes. It reads its own settings and
   `/etc/strehl-capture/holds.json` (the Heating entry: settle 900 s, cap 90 min, stop on failure, run by
   a desktop; handover 38-44).
7. Camera on and connected through the host, lamp on (`rigx.cmd('power' ...)`, `connect`,
   `rigx.set_light(True)`; `d12.py` 264-286).
8. A headless **test desktop**: a scratch copy of the candidate's `Strehl.exe` (SHA-256 equal to the
   installed one), started by `launch.py` through `scripts/strehl-control.py launch --capture
   --capture-settings <scratch capture.json>` with a scratch `LOCALAPPDATA`, library and output
   (`launch.py` 1-60). It reads `holds.json` and the lens memory beside its Capture settings, and the
   receiver's config and registry. Driven by `desk.py` (`hold_stand`, `start_capture`, `release-standing`,
   `release-now`, `dismiss`, `shutdown`) and by host commands through `rigx.cmd`. **The owner's installed
   window was never opened or driven**; the installed folder served only CLI replays (handover 49-50,
   230-232). The owner's receiver stays running.
9. Restore: release the stand, `shutdown` the test desktop, plan and exposure back as found, lamp and
   camera off through the host, then direct plug cuts and read-backs, thermostat and holds read, loggers
   stopped by file, the dead-man stopped by pid (handover 152-158; `d12.py` 758-808).

Which settings each part reads by itself: the test desktop, its `capture.json` and whatever sits beside it
(`holds.json`, lens memory) and the receiver config it names; the receiver, its `receiver.json`; the host,
its own files and the Pi's `holds.json`; `heating-hold.py`, `t6-heat-target.py` beside it and the owner's
thermostat script and pairing in the owner's folder; the lane scripts, `capture.json` for the host's
address and key (rig day 12 read it at run time and never printed it, `rig-day12.md` 36-39).

**Where it reached the thermostat in earlier sessions**: a held test desktop had copies of the owner's
`holds.json` beside its scratch `capture.json` (`launch.py` 8); night 11's test desktop ran the owner's
`hold` and `release` that way (`rig-night11.md` 55-56). Under today's sheet a lane may not copy that file,
so a held session needs the root to choose how the desktop gets it (section 5).

**Where earlier sessions went wrong** (from the records): a dead-man that fired on a truncated heartbeat
and on an already past deadline (`rig-day2.md` 150-167; `rig-night3.md` 21-24, 148-151); a wrapper `check`
that read Off as held and set the heater Off again (`rig-day2.md` 309-314); the camera left wedged and on
when a direct cut was refused (`rig-session2.md` 9-15); plugs left on 15 s by a wrong argument (handover
139-140); test desktops writing into the owner's cache and store (handover 316-338); a hold request sent
to an offscreen instance that had just exited (`rig-night11.md` 55-65; rule: no new instance within 15 s
of another's last call); managed power lighting the "darks" and a lamp left cut (`rig-night11.md` 69-90);
a stand request sent on every calibration pass whatever the desktop's holds (`rig-day12.md` 54-59); the
camera waking at its last capture's exposure (`rig-day12.md` 346-348).

## 3. A read-only state check, for the root's word (not run)

- **The host**: `GET /api/state` (`remote.rs` 120, 308-310). It returns `session.state()`, which builds a
  snapshot and syncs an in-memory connection flag (`session.rs` 78-81); it sends nothing to a device
  (VERIFIED for the route, ARGUED for the whole snapshot). Commands are a separate `POST /api/command`
  (`remote.rs` 311-327). The lane helper `rigx.state()` calls the owner's `bench.state()`, a single GET
  (`outputs/shelly-power-2026-11-18/bench.py` 22-23, main checkout), with the key read from the owner's
  settings. It gives the phase, connection, plan, `power.camera` and `power.light` (the host's own plug
  reads), and `holds` (`entries`, `active`, `alerts`). The key-bearing file must be opened by the root
  or read at run time without printing, as rig day 12 did.
- **The plugs**: `day2.py plug camera` and `day2.py plug light` with no third word, or `read`. That makes
  `Shelly.GetDeviceInfo` and `Switch.GetStatus` only; `Switch.Set` is sent only for `on` or `off`
  (`day2.py` 50-60). It prints the output state and watts. Trap: in Python, `plug(x, False)` reads and
  does not cut (handover 139-140).
- **The thermostat**: the owner's script `t6_local.py read`, as `night.t6('read')` and `nl.tread()` run it
  (`night.py` 70-81; `nl.py` 111-119). It prints mode, set point, equipment state and indoor reading.
  **That it writes nothing is not shown by any code in the repository**: the script lives in the owner's
  folder, outside it. The records call it read-only (`rig-day2.md` 503-504; `nl.py` 9-10). UNVERIFIED. Do
  not use `heating-hold.py check` as the probe: it reads the same way but also appends to the log in
  `hold-programs` (`owner-heating-hold.py` 77-79).
- **The Pi host's unit**: `pi.py look` (unit state, PID, timer, heartbeat, binary hashes) over SSH. Not
  read this stage.

## 4. How the rig was left (rig day 12, 2026-12-18, and the candidate 20 install at about 01:48 on 12-19)

From [rig-day12.md](rig-day12.md) and the install record on `impl/rig-day12` (`10fcea730`):

- **Stage**: the weevil, framed as on day 10 (antenna and club above, the scaled body below;
  `rig-day12.md` 48-50).
- **Close-up**: every pass ran "at the close-up" (`rig-day12.md` 13), the subject's in-focus span about
  56,200 to 62,100 on the focus motor. Whether the lens sits at the end of its focus travel is not stated.
- **Lens focus position**: 59,523, restored and read back before every power-off (`rig-day12.md` 186,
  209, 411, 494; install record 72-73). `lens_restored.from` read 44,562 once (416-417).
- **Camera**: ISO 100, 1 s, f/8, four-shot. f/8 remains the standing aperture.
- **Lamp and camera**: off through the host, both plugs read 0 W (`rig-day12.md` 494-496). The install of
  candidate 20 never lit the lamp.
- **Thermostat**: only read on day 12, never written; no hold was used (no `holds.json` beside the test
  desktop; the host failed each stand request at once, `rig-day12.md` 52-62). It read the owner's then
  setting throughout.
- **Host plan** (not the staged range): Start 23,850, End 25,206, marks unset, step 8, the ladder, subject
  22,642, error correction 2, managed power on (`rig-day12.md` 184, 305; `rig-night11.md` 31-33).
- **Pi**: candidate 16's programs; the key renewal on 12-19 restarted the service (new PID, same
  binaries) and the host forgot its run counter. The phone must pair again.
- **PC**: candidate 22 installed (`desktop-524da95a7efa3939`); the owner's receiver runs from it.
- **Files left**: about 63 GB of day 12 surveys and the aperture series under
  `C:\strehl-scratch\impl\rig\caps\day12\`; the renewal's backups holding the old key, kept until the
  root's word. `%LOCALAPPDATA%\Strehl\holds` was empty on 2026-12-15 22:08 by its time and has no record
  in it now (MEASURED, listing). The heating log was last written 2026-12-18 04:57 (night 11).

## 5. Session plans (none started; each waits for the root's word)

### Gate G0, before any held session: a restore that returns the setting found

Nothing in the product or the owner's program does this today (section 1). Three ways, for the root:

- **R1 (recommended)**: the owner's `heating-hold.py` changed by the root, on the owner's yes, so that
  `release` writes back the mode and set point its token carries; `hold` writes the lower of 15 and the
  found set point and keeps the found mode if that is not Heat; `check` reads held and released against
  the token (it gets the token in `STREHL_HOLD_TOKEN`); an empty token (Release now, the host's restore,
  a crash between record and token) writes a saved copy of the session's found reading, never 21. The
  product needs no change (`hold.rs` 1206, 1236 already pass the token).
- **R2**: the owner states the setting to restore and `RELEASE_C` is set to it for the unattended
  sessions. Simple, but wrong if the owner changes it remotely.
- **R3**: no product hold; the lane holds by script (found read, write the lower of 15 and the found set
  point, restore the found mode and set point with read-back, as `night.py` 96-103 does for the mode). It
  cannot accept the product's hold path, and its dead-man dies with the PC.

Under any of them the found set point must lie in 10 to 23 °C, the write helper's range
(`owner-t6-heat-target.py` 64-66), or the restore cannot write it: abort if not.

**The desktop that runs the hold.** A held stack needs a desktop whose Capture settings folder holds the
owner's `holds.json`. Either the root places it beside a scratch `capture.json` (a crash then leaves the
hold to that test desktop alone, case 3 of section 1), or the test desktop is pointed at the owner's own
`%LOCALAPPDATA%\Strehl\capture.json` (its records then sit where the receiver sweeps them at log-on, but
the desktop also writes the owner's lens memory there). The root's choice; this lane may do neither.

### Common to every session

Pre-conditions: the root's written assignment of the rig; G0 done; `idle.ps1` shows `wow=0`; no quiet flag;
C: and D: above the sheet's floors; only the owner's receiver among Strehl processes; no desktop connected
to the host; holds `active` and `alerts` empty.

1. **Found** (reads only, section 3): host state, both plugs, thermostat (mode, set point, equipment
   state, indoor), Pi unit. Save to scratch. Abort if the thermostat cannot be read twice in a row, if
   its mode is not the expected one, or if any plug reads on.
2. **Prove the restore before any capture**: with the thermostat as found, run the new `release` once
   with the token built from the found pair (R1) or the session's restore (R3). It must exit 0 and read
   back mode and set point equal to found, and `check` must read released. It writes the value already
   there. Abort on any difference.
3. **Dead-man armed before any plug**: heartbeat 360 s and a deadline 30 min after the planned end. Its
   end state, each step independent: wait for idle (at most 10 min), release any hold through the host,
   then write the found mode and set point and read them back (never "Heat" alone, never 21), lamp and
   camera off through the host, then both plugs cut directly and read 0 W, final reads to its log.
4. **If this PC dies**: the hold stays at its hold value (Heat at the lower of 15 and the found point
   under R1), which is safe for the house (ARGUED), until the receiver's sweep after log-on. For the
   plugs: with managed power on, a host that dies has camera and lamp cut by the Pi's watchdog timer in
   about 19 s (frontier README 752-754); a host that lives but loses the PC has no plug dead-man of its
   own (not found). Proposed, UNVERIFIED: arm each plug's own off timer when the session lights it
   (Shelly `Switch.Set` with `toggle_after`), set to the session's length plus a margin, read back; to be
   tried on the lamp's plug first. Abort the plan if it cannot be shown to fire.
5. **Cap**: the Pi's `max_minutes` 90 stands; each hold is planned to end by 75 min of shooting after
   its 900 s settle; a stack that would cross the cap is split. The lane reads the host's `until` for
   every hold.
6. **End**: release, then read the thermostat twice 60 s apart: mode and set point equal to found; plugs
   0 W; holds and alerts empty; host settings and exposure as found; dead-man stopped by pid.
7. **The owner's line** goes to the root, not into this public record: "Heater left at <mode> <set
   point>, the setting found at <time>; read back at <time>." For the owner's check.

Evidence kept for every session: found and as-left reads, the thermostat log with unix times, the host's
hold rows and journal events (`hold_applied`, `holds_settled`, `hold_released`, `hold_marked`), the
dead-man log, plug reads, the stack's manifest.

### Session 1: candidates 21 and 22, the short rig acceptance

The integrator found that 21 and 22 changed no capture code and no Pi payload
([integration.md](integration.md) 811-815, 1054-1057, 1167-1169), so what the rig owes is candidate 20's
"has not met the rig" (663-672): the gain term on by default and the package as a whole, with the hold.
**Accepted** means: one short stack (about 8 planes at the owner's settings, ISO 100, 1 s, f/8, four-shot,
inside 56,200 to 62,100) started with Start from a desktop running a scratch copy of candidate 22's
`Strehl.exe` whose hash equals the installed one; Heating `held`, `holds_settled` at 900 s, released at
`capture_end`, the thermostat back to found and `check` released, no alert; the frames stored by the
owner's receiver; the stack rendered in that desktop (GPU fold) with the Checks sentence and the
highlights line as candidate 22 states them; camera and lamp off. Held time about 15 + 6 min. The owner's
short acceptance (a real sleep, a real shut-down and a real window close, `session-hold.md` 399-418) is
the owner's own and stays owed. Steps that can reach the thermostat: Start, the stack's
end, a Stop, a calibration pass (it asks for a stand, `rig-day12.md` 54-59: none planned), Release now,
closing or killing the desktop, a sleep or shut-down notice, the dead-man.

### Session 2: lamp steadiness, without hands

The hunt log's S1 needs the owner's hands (the lamp's step, the guides' distances, a survey at 0.7 of
the distance; [hunt log](../../docs/proposals/2026-12-quality-hunt-log.md) 1331-1332): it waits for the
owner. What can run now is Q9's measurement (hunt log 380-408): the lamp lit once and never cut; the
calibration's lamp check (about 20 frames, "not steady" over 0.5 % rms) at the start and the end; a
repeat set at one plane (59,523) every 60 s for about 70 min, four-shot at the owner's settings, the
lamp plug's watts read before and after each group. It decides whether the light moves more than 2 %
between members or planes after a cold start with no re-light, and whether it follows the plug's power.
No darks (no lens cap without hands; managed power lit the darks on night 11). Under one standing hold
(survey runs take no holds of their own; handover 171-173): 15 min settle plus about 70 min, under the
cap. Steps that can reach the thermostat: the stand, its release, the cap, the dead-man.

### Session 3 (outline): the whole subject at the close-up

Needs from `qf-step34`: the step (17 or 34), the restoration and cutoff setting it was judged at, the
whole subject's marks and plane count, whether rungs run, and the plane time. Prices from the records
(qh-capture 530-556, 914-919; hunt log 419-442): step 34 is 175 to 235 planes, 141 to 189 min at 48.2 s
a plane (122 to 164 with rungs on every second plane): **3 holds, up to 270 min held** at 90 min each,
about 225 min of it shooting; step 17 is 350 to 470 planes, 245 to 330 min: 4 to 5 holds, about 360 min
held, more than one night. Between holds the release restores the found setting and the furnace may run;
each new hold settles 15 min again. A stack across holds is undecided (the seam test, hunt log
1334-1335), so either the seam test runs first or each hold is its own stack.

## 6. What could not be established

1. Whether the installed `heating-hold.py` and `t6-heat-target.py` equal the repository copies byte for
   byte (not to be opened or hashed); the second differs in size.
2. The setting found itself: mode, and whether the set point is above 15.5, between 15 and 15.5, under
   15, or under 10 (each changes what the hold and `check` do).
3. That `t6_local.py read` writes nothing to the thermostat (its source is outside the repository).
4. Whether the PC logs on by itself after a power cut (the receiver's sweep needs it).
5. The Pi's `holds.json` today (records say settle 900 s, cap 90 min; not read this stage).
6. Whether a host whose PC vanished mid-stack ends the stack and lets managed power cut the camera, and
   whether a plug's own off timer survives the host's later switching.
7. Whether the lens is at the end of its focus travel at "the close-up".
8. Whether the PC reaches the thermostat by the same network path as the Pi; a failure of one but not
   the other changes which release runs.

## 7. Stage one (row `quality-fixes-qf-holdrestore-2026-12-20`): a hold program that restores what it found

On the owner's word of 2026-12-20 ("you can change the heating program as you need per your suggestion"),
relayed by the root. Code and tests only: nothing installed, no thermostat, plug, Pi, camera or lamp
touched. Files in [qf-rigsessions/](qf-rigsessions/): `heating-hold.py` (the new program), `test_heating_hold.py`
(the tests), `old_failures.py` (why each scenario fails on the old program).

### 7.1 What the program does now

It starts from the repository's old copy and keeps its command line (`hold`, `release`, `check`), its exit
codes' meaning, its log line per call and its two outside calls (the read through the owner's script, the
write through the helper beside it). A state file beside the program, `heating-hold.state.json`, is the
single record of a hold. `hold` reads the thermostat (unreadable: nothing written, no file, exit 3). With
no file it writes the found mode and target to the file first (temporary file, then rename), prints them
as the token, and then lowers the target to the hold target (15 °C) only when the mode is Heat and the
found target is above it and inside the range the helper can write back (10 to 23 °C). Otherwise it writes
nothing and records that. It never raises a target and never changes the mode. With a file already there,
the file is kept as it is. If the thermostat then reads neither what that file found nor what its hold
left, it was changed by hand, and `hold` writes nothing and exits 4. `release` follows the file alone. With
no file it writes nothing and exits 0. With one it reads the thermostat and takes one of three courses:
- it reads the found setting: the file goes;
- it reads what the hold left: the found target is written back, read back, and only then the file goes;
- it reads anything else (a hand change): nothing is written and the file goes.

A failed read or write keeps the file and exits 4. `check`: unreadable thermostat or state file, 2; no
file, 1; a file, and the thermostat reads what the hold left, 0; a file and anything else, 1. The token is
logged and never used. One lock file serialises the program's calls (the operating system frees it if a
call dies). An unreadable or empty state file makes every call write nothing. It is copied aside once as
`heating-hold.state.json.bad`, and the call exits 5 (`check` 2). The file stays in place, so every retry
keeps failing loudly until a person looks. Moving it aside would make the next release find no file and
answer "released" with the thermostat still held. No release temperature remains in the program (VERIFIED:
`HOLD_C` 15 is the only temperature constant besides the helper's range).

### 7.2 Every call of the three commands in the product, and what each code does

The owner's hold is `on: desktop`; host-run sites (`hold.rs` 3010-3033, 4516-4524, 4650-4657) serve `on:
host` holds and are not reached by it. VERIFIED by reading.

| # | Site | Command, token | 0 | 1 | other |
| --- | --- | --- | --- | --- | --- |
| 1 | `hold-desktop.rs` 1356-1358, before `hold` (not for `hold_unchecked`) | `check`, empty | "found held": the record keeps no check | the record keeps its check | as 1 |
| 2 | `hold-desktop.rs` 1384-1386 | `hold`, none | go on to site 3 | "failed"; the record is kept and released later | "failed" |
| 3 | `hold-desktop.rs` 1393-1399, after `hold` | `check`, the hold's token | "held" | "failed: check reads released after hold" | "unknown" |
| 4 | desktop `release` through `undo_read` (`hold.rs` 1198-1221; `hold-desktop.rs` 1479-1516) | `release` then `check`, the token | release must exit 0, else failing and retried every 24 s; then check 0: failing ("still reads held") | "released", "checked": settled | "released" unchecked |
| 5 | desktop `release_unchecked` (`hold-desktop.rs` 1471-1487) | `release`, the token | "release_run" | | failing |
| 6 | desktop `confirm` (`hold-desktop.rs` 1537-1561), asked by `confirm_standing` (`hold.rs` 4547-4593) | `check`, the token | "held": the stand is taken over | "released": changed by hand; release, then hold again | "unknown": `release_unchecked`, then hold again unchecked |
| 7 | desktop `restore`, from Release now on a lost hold (`hold.rs` 5411) and the stacked restore (`hold.rs` 5642) (`hold-desktop.rs` 1585-1614) | `release` empty (or site 4 if held here), then `check` empty | "failed: still reads held" | "released": settled | "release_run" |
| 8 | `undo` (`hold.rs` 1228-1247): the desktop losing its host (`hold-desktop.rs` 727), a notice's give-back (1159), the watchdog and the receiver's sweep (`hold.rs` 1437) | `release` then `check`, the token (empty if the process died before `hold` printed) | release must exit 0, else the record stays and is retried; check 0: kept, retried | record removed | record removed |

**Verdict: the product works with the new program unchanged** (DERIVED from the table and the tests).
Site 1 reads 1 before a fresh hold, so the record keeps its check. Site 3 reads 0 after a hold that
lowered the target and after one that wrote nothing. Sites 4 and 8 read 1 after a release, because the
file is gone. At site 6 a hand change reads 1, and the product's own answer is to release (the program
writes nothing over the hand) and to hold again, which records the hand's setting as the new found one.
At site 7 an empty-token release with no file writes nothing and `check` then reads 1. That departs from
the product's guide, which asks an empty-token release to put back "the appliance's normal setting"
(`docs/pi-capture.md` 186-190). Its reason is that "Strehl cannot tell nothing to do from put back", and
here `check` tells it truthfully. No call site needs a product change. One gap stays: if the state file is
deleted while a hold is on, `check` reads 1 and the product calls the hold released while the thermostat
sits at the hold target (7.4).

### 7.3 Tests (MEASURED)

`python -I test_heating_hold.py` with `HOLD_TEST_TMP=C:\strehl-scratch\impl\qf-rigsessions\tmp`: **Ran 46
tests, OK (skipped=3, expected failures=18)**, exit 0. The new program passes all 23 of its tests: 22
scenarios and a lock test, none skipped. The old program runs the same 22 scenarios plus the lock test. It
passes 2 (found 21, the guard) and fails 18 as expected. The corrupt-file, empty-file and lock tests are
skipped for it, since it has no state file and takes no lock. In every test the two outside calls are a
stand-in, and the loaded module's `subprocess` is a guard that raises. A test of the guard calls the
unreplaced read and write and sees it raise (`test_real_path_fails_loudly`, both programs).
`python -I old_failures.py` runs the scenarios on the old program with no expected-failure marks. It
reports each failure's first assertion, all on the thermostat's final state or a write:

| Scenario | New program: final state | Old program: first assertion that fails |
| --- | --- | --- |
| found Heat 21 | Heat 21, found | passes (Heat 21) |
| found 18 (between hold and 21) | Heat 18, found | Heat 21 instead of 18 |
| found 15 (at the hold target) | Heat 15, untouched, no write | Heat 21 |
| found 12 (under it) | Heat 12, untouched, never raised | raised to Heat 15 |
| mode Off, target 18 | Off 18, untouched | Heat 15 (the mode changed) |
| found 24 (outside the writable range) | Heat 24, untouched | Heat 15 |
| unreadable at hold | Heat 18, untouched, no file | Heat 21 after the product's release |
| write fails at hold | Heat 18, untouched | Heat 21 |
| second hold before release | Heat 18; one write only | a second write of the held state |
| release twice | Heat 18; the second writes nothing | Heat 21 |
| release with no hold | Heat 18, untouched | Heat 21 |
| write fails at release, later succeeds | Heat 15 between, then 18 | Heat 21 |
| unreadable at release, later readable | Heat 18 | Heat 21 |
| hand change during the hold (to 19.5) | Heat 19.5, the hand's, untouched | Heat 21 |
| hold never released, hand change to 20, new hold | Heat 20, the hand's, untouched | Heat 15 |
| a release given the token "1/21" | Heat 18 | Heat 21 |
| crash after the state file, before the write | Heat 18, untouched | Heat 21 |
| crash after the hold's write | Heat 18 after the watchdog's release | Heat 21 |
| crash after the restore, before the file's deletion | Heat 18; the next release writes nothing | Heat 21 |
| corrupt or empty state file | Heat 15 kept, exit 5 on every call, the file kept and copied aside | not applicable |
| a check during another call | waits for the lock, then reads 0 | not applicable |

The temperatures are the tests' own stand-in values, not the owner's.

### 7.4 How a hold ends, with the new program

| How it ends | Thermostat afterwards |
| --- | --- |
| Stack complete, stopped or failed; the cap; a kept hold's time up; Release now; Retry; the desktop closed or killed (its watchdog); the Pi lost for 30 s; the host restarted; a sleep or shut-down notice given back; a `hold` that failed; the record's deadline | the found setting; or the hand's setting if it was changed during the hold (DERIVED, tests above) |
| The release cannot read or write (thermostat or network down) | held at the hold target, or untouched when the hold wrote nothing, until a later release gets through: desktop every 24 s, host five times then an alert with Retry, watchdog every 5 s after the deadline for up to 48 h, receiver every 30 s for 12 h from log-on |
| **The PC loses power or crashes mid-hold** | **held at the hold target until the owner's account logs on**, the default receiver's sweep then restores the found setting; with no log-on it stays held (whether this PC logs on by itself is not known) |
| The same, with a test desktop on scratch Capture settings | held until that test desktop starts again: the receiver does not sweep its records (`main.rs` 303-330) |
| A sleep whose release did not get out | held until the PC wakes |
| The state file corrupt or empty | held, every call exits 5 and the product shows a failing release; a person restores by hand |
| The state file deleted by hand while held | held, and the product says released (the gap above) |
| A hand change to exactly the hold target during the hold | the found setting (the program cannot tell it from its own hold) |
| A lane script that writes the thermostat itself (`deadman2.py`, `n6probe.py`) | whatever it writes: a dead-man should run `heating-hold.py release` instead |

What remains is plain. A hold whose PC dies stays at the hold target until someone logs on. The
thermostat has no timed hold. The hold target, 15 °C or the found setting when that is lower, is the
state the house sits in until then, and it is never Off.

### 7.5 Install and proof: a written procedure for the root's go (not run)

Pre-conditions: no Strehl desktop open; the host's holds `active` empty (the root's read); the listing of
`%LOCALAPPDATA%\Strehl\holds` empty; no other program of this lane running. The owner's word covers
opening and replacing `hold-programs\heating-hold.py` only. The helper, the pairing, `holds.json`,
`capture.json` and the receiver's folder stay closed.

(a) **Compare.** A short Python (`-I`) reads the installed `heating-hold.py` and the repository's old copy
in two forms, the working file and `git show faa1d7232:experiments/frontier-impl-2026-12-10/rig-night/owner-heating-hold.py`
(line endings may differ). It prints only the sizes, the SHA-256 of each and "equal" or "differ". If the
installed file equals neither form, stop and report.

(b) **Replace.** Copy the new `heating-hold.py` over the installed one (a plain copy onto the same name,
no other file made by hand). Read back its SHA-256, which must equal the repository's new file. The old
version is the repository's old copy, so it needs no backup. At run time the new program makes its own
files beside itself: `heating-hold.state.json` while a hold is on, `heating-hold.lock`, and a
`.state.json.tmp` for an instant. It makes `.state.json.bad` only after a fault.

(c) **Prove**, with nothing else running, each step timed and its exit code noted, run with a Python 3 as
`python -I <installed path> <command>`. Every read goes through the owner's script `read` and prints the
mode and target only, to the root's console, never into the repository.
1. read (R0);
2. `check`, expect 1;
3. `hold`, expect 0, the token equal to R0;
4. `check`, expect 0;
5. read (R1), expect Heat 15 if R0 was Heat above 15, else R1 equal to R0;
6. `release`, expect 0;
7. `check`, expect 1;
8. read (R2), expect R2 equal to R0, and no `heating-hold.state.json` in the listing.

If `release` fails, run it again up to three times. If it still fails, the root writes R0's target with
the helper as the program does, and reads back. Each call must finish well inside the hold's own
`timeout_s` (60 s by the records). If a call takes more than 30 s, report it before any capture.

(d) **What the owner sees afterwards**: the thermostat at the same mode and target as before. If their
setting was Heat above 15 °C, it showed Heat 15 for about a minute during the proof. The furnace may have
started once at the restore if the room had cooled below their setting. Four new lines are in the
heating log.

### 7.6 Paths least sure of, for the reviewer

1. The hand change to a value equal to the hold target, and a schedule on the thermostat itself, if it
   has one, changing the target during a hold (both read as "what the hold left" or as a hand change).
2. The product's timeout killing `release` between the helper's write and the deletion. The tests cover
   the crash point, but not the helper's own read-back failing after a write that took.
3. The lock on Windows with `msvcrt.locking` when the product runs `check` and `release` at once from two
   processes (watchdog and desktop). It is tested in one process, with two handles.
4. Whether the installed `t6-heat-target.py` (3,747 bytes against the repository's 3,814) still accepts
   one target argument and prints one JSON line as the new program expects (the old one relied on the
   same).
5. The thermostat reporting a target while in Off mode, and how HomeKit rounds targets: `same` compares
   targets within 0.3 °C.

### 7.7 The review's changes, the install and the proof (2026-12-20, under the owner's word of 11:35)

The review (`reviews/qf-holdrestore.md`, branch `impl/qf-review-holdrestore` at 0997dbcfc) found the
program safe to install and prove. It proposed three changes and five tests. Each was read before it was
taken, and none is disputed:

- **A lock time-out.** A call that cannot get the lock in 30 s now exits 6, and `check` exits 2. Before,
  Python's own exit 1 made a slow `check` read as "released", so the product would release and hold again.
  The lock raises `OSError` on Windows, and the new code catches exactly that. The product reads a non-zero
  `hold` or `release` as failed, and a `check` exit 2 as unknown.
- **Only records the program could have written.** A state record must have no lowering, or Heat found
  inside 10 to 23 °C above the hold target, lowered to exactly 15 °C. That is the rule `hold` uses. Any
  other record is a bad record: exit 5, nothing written, the file kept.
- **A second flush after the rename.** Python cannot open a folder on Windows, so the file is flushed
  again through its own handle. That this makes the rename durable on NTFS is ARGUED, not measured.

The five tests join the lane's scenarios as `test_r1` to `test_r5`. They run on the new program and are
skipped on the old one, which keeps no record and takes no lock. Commit 47e85e854.

**Gate (MEASURED, from the scratch folder):**

| Check | Result |
| --- | --- |
| `test_heating_hold.py` | 56 run, OK, 18 expected failures, 8 skipped, exit 0; the new program passes 28 of 28 |
| `old_failures.py` | the old program fails its 18 scenarios |
| the review's `test_review_additions.py` | 56 run, OK |
| the review's `model.py` | R1, the program alone: 21 states, no violation; R2 to R5 only the classes the review names (a person or something outside acts); output equal to the review's own run on its patch |
| the review's `mutate.py` | no survivors; M14, M15 and M17 now caught by `test_r1`, `test_r2` and `test_r3` |
| the guard | the loader replaces `subprocess` and every outside path; `mutate.py` asserts it before each run |

**Install** at 12:13:41. The installed program equalled the repository's old copy in its CRLF form, the
form a Windows checkout gives (sha256 `f455c662`). The new program was written in the same form (sha256
`3d678189`), whose LF form is the committed blob (`f309eeca`). Python reads either form alike. The copy went
to a temporary name in the folder, its hash was checked, then it was renamed over the old program. No
backup was left there: the old program is the repository's copy at faa1d7232.

**Proof** on the real thermostat, one call at a time, each under 4 s:

| Time | Step | Result |
| --- | --- | --- |
| 12:14:08 | read (R0) | Heat, at the setting found, above the hold target |
| 12:14:15 | `check` | 1 |
| 12:14:29 | `hold` | 0, the token printed, state file made |
| 12:14:34 | `check` | 0 |
| 12:14:37 | read (R1) | Heat 15, the hold target |
| 12:14:42 | `release` | 0, state file gone |
| 12:14:48 | `check` | 1 |
| 12:14:51 | read (R2) | Heat, equal to R0 in mode and target |

Since R0 was above the hold target, the proof exercised both the hold's write and the restore. Five calls
added five lines to the heating log. The program left its empty lock file, as designed.

**What stays, in the owner's terms.** The review found three cases the program cannot handle:

- If someone sets the thermostat by hand to exactly the hold target during a hold, the release puts
  back the setting found. The program cannot tell that setting from its own.
- If the power is cut in the middle of a hold, the thermostat stays at the hold target until the
  owner's account logs on again. The receiver then puts back the setting found.
- If the state file is deleted while a hold is on, the thermostat stays at the hold target. No record of
  the setting found is left, and the product reads the hold as released.

## 8. Session 1 on the rig (2026-12-20, 12:22 to 13:16): the short acceptance of candidates 21 and 22

The root assigned the rig in writing for this session only. Driver:
[`qf-rigsessions/session1/s1.py`](qf-rigsessions/session1/s1.py). Scratch `C:\strehl-scratch\impl\qf-rigsessions\s1\`.
The thermostat was written by one route only, the installed `heating-hold.py`: by the product's hold
and release, and by the driver's `release` and `check`. Nothing else wrote it. All times are local.
Labels: MEASURED unless said otherwise.

**As found (12:22:30 to 12:22:36), reads only.**
- The thermostat read Heat at the setting found, twice. `check` read 1 and there was no state file.
- Both plugs were off at 0 W. The host was disconnected, with no hold and no alert.
- The marks were unset (`start_set` and `end_set` false).
- No Strehl desktop was open; the owner's receiver was running.
- Free space: C: 181 GB, D: 59 GB. `wow=0`.

**The plug's own off timer** (Shelly `Switch.Set` with `toggle_after`), tried on the lamp's plug alone:
- On at 12:23:05 with a 60 s timer: it read on (about 195 W) until 57 s and off at 0 W at 62 s.
- On with a 30 s timer and then switched off at once, as the host would: the timer cleared, and it still
  read off 40 s later. So the timer never turns a plug on.
- In the session both plugs carried a 45 min timer from when they were lit. The camera's was re-armed
  when the hold went on, at 12:57:48. Both timers were clear at the end.

**The PC-side dead-man** was armed at 12:22:51, before the first plug. It fires on a heartbeat older than
360 s or at 16:30. Its end state:
1. stop the capture;
2. close the test desktop;
3. `release` through the program until it exits 0 and `check` reads 1;
4. lamp and camera off through the host, then both plugs cut directly and read back.
It never fired, and it was stopped by its pid at 13:16:04.

**The stack.** The test desktop ran a scratch copy of candidate 22 (`Strehl.exe` sha256 `79af90e0`,
equal to the installed one), on the owner's own Capture settings, which it reads itself. Its
LOCALAPPDATA, library, catalogue and output were scratch. The camera woke at ISO 100, 1 s, f/8,
four-shot, and the host returned the lens to the rest position. The marks were set at 59,495 and
59,551: 8 planes at the plan's step of 8. Start was pressed through the desktop's `start_capture`.

| Time | Event |
| --- | --- |
| 12:42:06 | render lock taken (52 GB available, `wow=0`) |
| 12:43:00 | Start applied; the camera warm-up rule runs (drift under 0.2 px/min, about 13 min) |
| 12:55:58 | lamp lit by managed power |
| 12:56:07 | Heating held; the thermostat read Heat 15, `check` 0, state file present (12:57:51) |
| 13:11:14 | settled (900 s) |
| 13:11:25 to 13:12:58 | 8 planes, 32 RAWs plus 32 highlight companions; "Complete"; camera and lamp off by managed power |
| 13:12:58 | the hold kept standing (see below) |
| 13:13:30 | released by the product's Release (`release-standing`), ended `by_hand` |
| about 13:13 | the desktop's render done, GPU fold (RTX 5090) |
| 13:14:40 | the driver's `release` exit 0 (nothing to do), `check` 1 |
| 13:14:42, 13:15:44 | thermostat Heat at the setting found, both reads |
| 13:15:45 | both plugs 0 W, no timer; the host shows the released record and no alert |
| 13:16:05 | test desktop closed by its own shutdown; the owner's receiver still running |
| 13:16:07 | render lock given back |

**Against section 5's definition of accepted:**
- Met: one short stack at the owner's settings inside the safe range, started with Start from the
  byte-equal desktop. The hold went on, settled at 900 s and was released. The thermostat returned to
  the setting found (read twice, 60 s apart), `check` reads released, and there was no alert. The
  frames were stored by the owner's receiver. The desktop rendered the stack on the GPU fold. Camera
  and lamp are off.
- Not as written: "released at `capture_end`". Since 2026-12-15 the product keeps a hold that has a
  settle and a check after a completed stack. It is kept for its own settle (900 s), then the host
  releases it (`docs/pi-capture.md` 329-347). The definition predates that. Here the hold was
  released by hand 32 s after the stack, so the host's own timed release of a kept hold was not
  exercised.
- Not checked: the Checks sentence as the desktop words it. The checker's record judged 8 planes and
  flagged 1 member. The render's highlights line reads "8 of 8 four-shot planes have a highlight
  companion"; the ladder's second rung was refused, since its ratio could not be measured.

**The owner's files**, by name, size and time:
- The capture drive gained this session's `stack-1797799379786-150415`: a plan capture started at
  12:42:59. It was moved to the lane's scratch (`s1\caps\`) by rig day 12's method: only a folder new
  since the found listing and started after it; 68 files and 1,805,753,269 bytes equal on both sides.
- The library gained nothing; the photograph is in the scratch output.
- In `%LOCALAPPDATA%\Strehl`:
  - `capture-lens-memory.json` was rewritten by the test desktop at 13:12:51, with the same size. Its
    content was not opened (the sheet), so whether it changed is not known.
  - The hold records folder gained two empty lock files, `apply.mutex` and `watchdog.lock`.
  - The heating log grew.
  - The warp-map count was unchanged (804).
- The host's marks now read 59,495 and 59,551, set, where they were unset. Restoring the old values
  would move the lens about 35,000 units to each; that waits for the root's word.

**Not checked.** Whether the camera's own last exposure is a highlight rung's shorter shutter: the host
reads the base exposure, but the camera was off. The camera keeps its last capture's exposure (rig
day 12). The render lock was held 34 min, over the sheet's 15, because the hold's settle and the
warm-up came first; the root was told at 12:45.

Answered in session 2: the camera woke at 13:20 at ISO 100, 1 s, f/8, four-shot. Session 1 left the base
exposure.

## 9. Session 2 on the rig (2026-12-20, 13:20 to 13:50): the lamp's steadiness, stopped at a second lamp cut

The root assigned the rig in writing for this session only. Driver:
[`session2/s2.py`](qf-rigsessions/session2/s2.py), on session 1's functions. Analysis:
[`session2/analyse.py`](qf-rigsessions/session2/analyse.py). Results:
[`session2/results/`](qf-rigsessions/session2/results/). Scratch `C:\strehl-scratch\impl\qf-rigsessions\s2\`.
The 16 groups' frames (20 folders, 2.1 GB) are kept there for a reviewer.

**The line, stated before looking:** the plan's 2 % between the members of a group or between groups.

**The answer (MEASURED): the light moves far more than 2 %, in steps, and it follows the lamp plug's
power.**

Warm relight series (12 groups at 59,523, one a minute, 89 to 824 s after the lamp was lit), in the
pooled lit region:

| Measure | Value |
| --- | --- |
| Level range over the series | 29 % of the median |
| Change, first group to last | -19 % |
| Steps between consecutive groups | median 5.7 %, largest 19.5 %; 8 of 11 over 2 % |
| Range between a group's four members | median 1.5 %, largest 24 %; 5 of 12 groups over 2 % |
| Correlation of group level with the plug's watts | r = 0.98 (watts 188 to 200) |

- The level is not a drift with a time constant. It switches between about 1.10 and 0.82 to 0.95 of the
  median, the bright state at about 199 W and the dim one at 188 to 191 W. Over 14 minutes it does not
  settle (the exponential fit is degenerate).
- A switch can fall inside a group: at 580 s two members read 1.11 to 1.12 and two read 0.88 to 0.89.
- The whole frame, the pooled lit region, the brightest block and the flat block show the same steps.
  So this is the light itself, not the one-photosite four-shot shift.
- The desktop's lamp check agrees: not steady, 3.37 % rms (13:22, about 1 min after lighting) and
  3.74 % rms (13:34, after the relight). Its line is 0.5 %.

The first 8 minutes of the cold start (4 groups at 104 to 355 s, lamp lit 13:21:14) are reported
separately. They show steps of 3.8 % median and 17.5 % largest, and a 12 % split inside one group.
Correlation with watts is 0.82. The lamp was then cut at about 13:29 (below).

**Regions.** The rule was fixed before any session 2 value was read. It was revised once on a session 1
frame, because the first rule found no flat lit block on the black ground. Blocks are 256 x 256
photosites inside `raw_image_visible`, less a 128-photosite margin. "Flat" is the smoothest of the
brightest tenth of blocks (it is not truly flat here: std over mean 0.45). "Lit" pools the brightest
quarter (206 blocks). RAWs were restored by this lane's own build of `strehl-raw-archive` and decoded
with rawpy, copied inside the context.

**Why the series is short: the host faulted on the lamp's plug and cut the lamp twice.**

| Time | Fault (the host's) | The lane's nearest direct request to the lamp plug |
| --- | --- | --- |
| 13:23:51 | its plug status read timed out (its client waits 3 s, `power.rs` 60) | 13:23:53, a read: plausibly the cause |
| 13:28:05 | "Could not verify the configured Light Shelly on the LAN"; then the lamp switched off by an HTTP request | 13:24:16, 4 min before |
| about 13:33 | (the PC's own connect to the lamp plug timed out; no timer armed then) | the request itself |
| 13:44:04 | the same "could not verify"; recovered, lamp still on | 13:34:51, 9 min before |
| 13:48:07 | the same; recovered, the lamp off again; the run stopped | 13:34:51, 13 min before |

- After the first fault the driver took the watts from the host's own plug reads, and made no direct
  request during the series.
- The plug had not rebooted (up about 31 days), and its switch source read `HTTP_in`.
- The host's check compares only the device id, model and generation from `Shelly.GetDeviceInfo`
  (`power.rs` 265-276). An armed off timer changes none of them, and the plug was also unreachable with
  no timer armed. So the timer did not cause the faults (ARGUED from the code and that one event).
- The plug drops off the network by itself for seconds at a time, and the host turns the lamp off after
  some of those failures. Whether the lamp's power steps and the dropouts share a cause is not known.

**The hold.**
- A standing hold was taken from the test desktop (`hold_stand`) at 13:21:17. Its settle ran to 13:36:17,
  and the host's cap (`until`) was 14:51:17.
- It was ended by the product's Release (`release-standing`) at 13:48:38, 63 min before the cap.
- No plan stack ran, so no hold was kept, and the host's timed release of a kept hold stays untested.
- Thermostat: Heat at the setting found at 13:20:14 and 13:20:17; Heat 15 while held; Heat at the
  setting found at 13:48:52 and 13:49:54. `check` 1, no state file.

**End state.**
- The camera was put back to ISO 100, 1 s, f/8, four-shot, lens 59,523, then turned off through the host.
- The lamp was off. Both plugs read 0 W with no timer at 13:49:56.
- The dead-man was stopped by its pid at 13:50:04; it never fired. The test desktop closed at 13:50:05.
- The owner's receiver is still running.

**The owner's files.**
- `capture-lens-memory.json` was rewritten by the test desktop at 13:48:11, with the same size (1,115
  bytes); its content was not opened. `holds\watchdog.lock` was re-touched at 13:21:19. The heating log
  grew.
- The capture drive gained 20 folders: 16 groups and 4 empty runs of faulted groups. All 20 were moved
  to the lane's scratch by rig day 12's method, files and bytes equal. The library gained nothing.

**Not verified.**
- What the lamp is, and why its power steps.
- Whether the host's own plug polling or the lamp's switching disturbs the plug's network.
- The 70-minute series and the end lamp check were not reached.

## 10. Session 2B (2026-12-20, 13:55 to 14:36): the lamp's power, lamp only

The root assigned this test in writing. There was no camera, no capture, no host session, no desktop
and no hold, and the thermostat was not touched. The camera's plug was read only, once a minute, and
it read 0 W throughout. Logger: [`session2b/lamplog.py`](qf-rigsessions/session2b/lamplog.py). Analyses:
[`analyse_log.py`](qf-rigsessions/session2b/analyse_log.py),
[`compare_off.py`](qf-rigsessions/session2b/compare_off.py) and
[`frames.py`](qf-rigsessions/session2b/frames.py). Raw logs and results:
[`session2b/results/`](qf-rigsessions/session2b/results/).

**The answer: the lamp, not the mains and not this PC. The lamp then stopped giving light at 14:23:23.**

- The lamp was lit at 13:55:49 by one request to its own plug, which also armed the plug's off timer
  (2,100 s). The plug's `Shelly.GetStatus` was read every 2 s for 31 minutes, together with the PC's CPU
  load and the graphics card's load and power (`nvidia-smi`).
- **Mains or lamp (MEASURED).** There were 19 steps of 4 W or more between consecutive answers while
  the lamp was lit (4.0 to 12.5 W). The voltage moved by a median 0.1 V across them, at most 0.4 V.
  The current moved with the watts (0.011 A per W, as 1/V predicts). The plug's voltage over current
  was 45.3 ohm in the bright state (198 W or more) and 47.3 ohm in the dim state (192 W or less,
  27 samples) at the same voltage. So the lamp's own load changed. The supply did not.
- **This PC (MEASURED).** The line, stated before looking, was the root's: 1 V or more within 4 s of a
  switch of the PC's load, in at least 3 of 4 switches.
  - The controlled arm ran under the lock and a ticket (13:58:47 to 14:10:01, `wow=0`, 50 GB
    available). It ran candidate 22's CLI stack of session 1's capture in a loop, with its own cache.
    Each render stopped after about 5 s with "the in-focus solve is singular". So the load was the
    CPU (10 % to 76 to 83 %), not the graphics card. 0 of 4 switches were counted: -0.36, +0.45, -0.06
    and +0.39 V. A first window failed at once, on a wrong `STREHL_WARPMAP`, and is excluded.
  - Three of the graphics card's own switches, made by other lanes (110 to 121 W), moved the voltage by
    0.37 to 0.50 V, each with the sagging sign; 0 counted. The voltage does follow the PC a little
    (correlation with the card's power -0.45 lit, -0.72 with the lamp off). It is a few tenths of a volt,
    and no lamp step coincided with a load change (the card was idle at about 11 W for every step).
  - A controlled load of the graphics card itself was not made (below).
- **The lamp's end (MEASURED).** At 14:23:21 the plug read 206.7 W at 114.5 V. At 14:23:23 it read 17.2 W
  at 118.6 V. It stayed at 16.8 to 17.2 W, with the plug on, until the log turned it off at 14:26:57.
  Relit at 14:35:20 for 30 s under a 120 s timer, after 12 minutes off, it drew 16.8 to 17.3 W again.
  The draw, a brief rise then a fall to about 17 W, fits a halogen filament failing, with the lamp's fan
  and electronics left running. A thermal cut-out that has not reset cannot be ruled out (ARGUED; no one
  saw the lamp, and no frame was taken).
- **What this means for the steps (ARGUED).** The load stepped about 4 % in resistance at a steady
  supply, the light about 20 %, and the bright state is bluer (below). A filament whose turns touch now
  and then would do all three, and such a filament is near its end. That is consistent with the failure.
  It is not shown.

**Drop-outs (MEASURED).** A drop-out is a 2 s sample with no answer within 1.5 s (the host waits 3 s).

| Lamp state | Samples | Unanswered | Answers over 1 s | Median answer |
| --- | --- | --- | --- | --- |
| Lit, about 199 W (27 min) | 806 | 72 (8.9 %) | 113 | 154 ms |
| Lit, about 17 W (3.5 min) | 104 | 7 (6.7 %) | 15 | 153 ms |
| Off (8 min, reads only) | 237 | 11 (4.6 %) | 21 | 88 ms |

- Most gaps were one sample; the longest was 6.1 s (three samples). None came near 60 s.
- The signal before every gap read -39 to -45 dBm, the same as between gaps. A weak or falling signal does
  not precede the drop-outs.
- The camera's plug, read once a minute, missed 2 of 39 (-46 to -47 dBm).
- The rate halves with the lamp off but does not stop. So the plug's network is unreliable by itself,
  at a 2 s cadence. The lamp may add to it.

**Session 2's frames: colour and steps inside a frame (MEASURED, no new capture).** The warm series' 48
frames were measured per CFA channel over the pooled lit region (`frames.py`).
- The bright frames (10, level 1.05 or more) over the dim ones (23, level 0.97 or less): R 1.246, G 1.274
  (both greens), B 1.308.
- Blue over red runs with the level, from 1.074 at level 0.78 to 1.151 at 1.07. So the colour shifts with
  the step, bluer when brighter. A filament running hotter does that. A sag of 0.1 V would move the light
  by well under 1 %.
- One frame of 48 shows a level slope from top to bottom: group 0, frame 4 (89 s after lighting, level
  0.985, between its neighbours). Its 16 bands span 1.45 % with a slope of -1.6 %; the median frame spans
  0.8 % with a slope of -0.3 %. That fits a change inside its 1 s exposure, as rows are read in turn.
  The 580 s group's split (two members at 1.02, two at 0.80) has no slope inside its frames. So that
  step fell between exposures.
- From the 2 s log, 15 of the 19 steps were complete within one sample and 4 spread over two. So a step
  takes under 2 s. That is comparable with the 1 s exposure: a frame can catch one (the one frame above).

**Final state.**
- The lamp's plug was off, 0 W, no timer at 14:26:57, 14:35:49 and 14:35:58. The camera's plug was off,
  0 W, no timer at 14:35:58, and it was never switched.
- The lock was given back at 14:10:01. The owner's receiver is still running.
- No process of this lane remains.

**The owner's files.** One slip. A probe of the CLI, run by hand without the isolated cache at 14:00:30,
wrote two files for session 1's stack into the owner's warp-map cache (9,106 and 114,231 bytes, created
14:00:34). Both were moved out within a minute and deleted with the scratch; no other file there changed
in the session. Nothing else of the owner's was touched: no library, capture drive, thermostat or hold
file.

**Not verified.**
- Whether the lamp's filament has failed or its cut-out has tripped. A look at the lamp, or a frame
  with it lit, decides. Until then the rig has no light.
- A controlled load of the graphics card. Session 1's stack is too short and fails in the bare CLI. A
  longer stack under the lock would make the test; it no longer bears on the lamp's steps.
- Whether drop-outs at the host's 3 s wait match those at 1.5 s.

## 11. For the owner: the lamp, the plug, and what is left open

The root closed the rig sessions after section 10: with no light there is nothing to capture. Session 3
is off for now.

### 11.1 The lamp, in plain words

The lamp is the Schott KL 1500 LCD halogen (`docs/a7cr-status.md` 22). What the evidence says:

- **Two states at the same supply (MEASURED).** While lit, the lamp's plug saw two loads: about 45.3 ohm
  (about 199 W, the bright state) and about 47.3 ohm (188 to 192 W, the dim state). The supply voltage
  stayed level across the switches (median 0.1 V, at most 0.4 V). So the change is inside the lamp.
- **The light follows (MEASURED).** In session 2 the light in the frames moved with the plug's watts
  (r = 0.98), by up to about 20 % between states, far more than the 5 % in power.
- **Bluer when brighter (MEASURED).** The bright frames over the dim ones: red 1.246, green 1.274, blue
  1.308. Blue over red ran with the level. A filament running hotter does this.
- **Quick switches (MEASURED).** 15 of 19 power steps were complete within one 2 s sample; the other 4
  took two. One frame of 48 caught a change inside its 1 s exposure.
- **The end (MEASURED).** At 14:23:21 the plug read 206.7 W, then 17.2 W at 14:23:23 with the plug still
  on. It stayed at about 17 W. Relit after 12 minutes off, it drew 17 W again.
- **What it points to (ARGUED, the lamp was not seen).** A filament whose turns touch now and then
  changes its resistance, its brightness and its colour together, and such a filament is near its end.
  The draw left after 14:23 (about 17 W) is what a fan and control electronics would take with no bulb
  lit. A tripped over-temperature cut-out would look the same at the plug. A later check (one 30 s relight
  at 17:30, three hours after the failure) was planned to tell them apart. It was cancelled at 15:07,
  before it ran: the owner chose to replace the bulb by hand, and a remote relight while a person
  works on the lamp would be dangerous.

**Every time the lamp was lit on 2026-12-20:**

| Lit | Off | Length | By | Note |
| --- | --- | --- | --- | --- |
| 12:23:05 | 12:24:07 | 62 s | the lane, plug timer test | off by the plug's 60 s timer |
| about 12:24 | at once | a few s | the lane, plug timer test | 30 s timer, switched off at once |
| 12:55:58 | 13:12:58 | 17 min | the host, session 1 | off by managed power after the stack |
| 13:21:14 | 13:28:05 | about 7 min | the host, session 2, cold | cut by the host: a missed check |
| 13:33:29 | 13:48:07 | about 15 min | the host, session 2, relit | cut by the host: a missed check |
| 13:55:49 | 14:26:57 | 31 min | the lane, session 2B | light until 14:23:23, then about 17 W |
| 14:35:20 | 14:35:49 | 29 s | the lane, session 2B | about 17 W: no light |

Lit time with light today: about 67 minutes.

**What to look at on the lamp (ARGUED).**
- Does light come out of the light-guide port when the lamp is switched on? If not, the bulb is the first
  suspect. This model usually takes a 150 W halogen reflector bulb (UNVERIFIED for this unit).
- Does the fan run? A running fan with no light fits the 17 W draw.
- The bulb, once the lamp is cold and unplugged: a broken or sagging filament, or a darkened envelope.
- The front panel: whether it shows a fault or over-temperature sign, and that the brightness setting
  and any shutter are where they were.
- If a new bulb is fitted, a lamp check (the desktop's) should read under its 0.5 % line before any
  long capture. The steps seen today were 4 to 24 % in light.

### 11.2 The plug's drop-outs and how they cut the lamp (an open product point)

- **The figures (MEASURED, section 10).** At a 2 s cadence with a 1.5 s wait, the lamp's plug left
  8.9 % of reads unanswered while lit and 4.6 % with the lamp off. Gaps were mostly one read, the longest
  6.1 s. Its signal stayed at -39 to -45 dBm. The camera's plug missed 2 of 39 reads a minute apart.
- **How a missed check cut the lamp (from the code, ARGUED for the two events).** In a run with managed
  power, the host switches the lamp on through `warm_light` (`crates/strehl-capture/src/worker.rs`
  2681-2685 for a capture, 4652-4656 for a follow-up), which calls `rig.set(Outlet::Light, true)`
  (4225) and then `rig.read(Outlet::Light)` (4236), both with `?`.
  - Every `set` and `read` first finds the plug through `address` (`power.rs` 277-299). It makes one
    `Shelly.GetDeviceInfo` request to the configured address, with a 3 s wait (`power.rs` 60), then one
    try by `.local` name. There is no retry. If both miss, it fails with "Could not verify the
    configured Light Shelly on the LAN" (298).
  - That error ends the run. The run's fault path then switches the lamp off (`worker.rs` 3094-3103
    for a capture, 4848-4856 for a follow-up), by a request that by then is answered.
  - So two missed requests, a fraction of a second apart, end the run and cut the lamp. With the miss
    rates above, a long series of runs meets one often.
- **Open point.** Whether the host should retry the identity check (and the status read) a few times
  before it fails a run, or tolerate a short gap while the lamp is already known to be on. Not changed
  here.

### 11.3 Other open items

- **The kept hold's timed release is still untested.** In session 1 the hold was released by hand 32 s
  after the stack; in session 2 no plan stack ran (sections 8 and 9).
- **The host's marks are left set** at 59,495 and 59,551, where they were unset before session 1.
  Restoring them would move the lens about 35,000 units to each; that waits for a word (section 8).
- **The command line stops on session 1's stack.** The installed candidate 22 CLI (build
  `desktop-524da95a7efa3939`) was run as
  `strehl-cli.exe stack <scratch>\s1\caps\stack-1797799379786-150415 --merge pyramid --srgb --out
  <scratch>\s2b\probe.tiff`, with every `STREHL_*` variable removed and then `STREHL_CACHE_DIR` (a scratch
  folder), `STREHL_DECODE_THREADS=4`, `STREHL_READ_AHEAD_MB=2048` and `STREHL_PYRAMID_WORKERS=2` set. It
  exits 1 after about 5 s. Its last lines are:

  ```text
  alignment      : in-focus survey: 0 of 64 planes from the follower's journal, 64 surveyed here
  alignment      : in-focus content floor 4.0 x the band's noise energy 0.0566 (STREHL_ALIGN_INFOCUS_FLOOR); the reference plane's quietest 5 % of cells read 0.0424; 25.2 % of cells are content
  Error: the in-focus solve is singular
  ```

  The desktop rendered the same stack in session 1 with `STREHL_PIXEL_SHIFT=remosaic` set, which it
  sets for four-shot captures, and aligned 8 frames. The command line saw 64 planes (32 RAWs and 32
  highlight companions). A likely cause is the missing pixel-shift setting (UNVERIFIED; not run with it).
  Even so, a bare command line should not end in a singular solve on a real capture. A software lane may
  pick this up; the stack stays in the lane's scratch.

### 11.4 The slip in session 2B: two files in the owner's warp-map cache

- **What.** Two files, created and last written at 14:00:34:
  - `warpmaps\stack-1797799379786-150415-6c3259fc5ebd8afe.warpmap.txt`, 9,106 bytes;
  - `warpmaps\edges\stack-1797799379786-150415-5df5b91c82160f7d.jsonl`, 114,231 bytes.
- **What wrote them.** The installed candidate 22 `strehl-cli.exe stack` on session 1's stack (in the
  lane's scratch), run by hand at about 14:00:30 to read why the load loop's renders exited. It was
  piped to `head`, which ended it after five lines.
- **Why the isolation failed.** The isolation (`STREHL_CACHE_DIR` to a scratch folder) was set only
  inside the logger's load function. The probe was typed straight into the shell with no `STREHL_*`
  set, so the command line used its default cache, the owner's.
- **Put right.** Both were moved out at about 14:01, then deleted with the lane's scratch at about
  14:36.
- **Checked by a listing (names, sizes and times only), at about 14:40.** The owner's cache holds 804
  files, the same count as before session 1. None is named for session 1's stack. The newest file was
  written at 08:10:27 today, before this lane's first session at 12:22. 8 files were written or created
  today, all before 08:11. The `warpmaps` and `edges` folders' own times read 14:01:12: the move-out.
  Nothing else of the owner's was opened or changed.

### 11.5 The rig handed back (15:07)

The root ended this lane's assignment of the rig at about 15:05: the owner will change the bulb by
hand. Nothing physical is touched until a new written assignment.

- The planned 17:30 check was stopped at 15:07, before it ran. Its waiting script and two watchers were
  stopped by their ids. A process search (the logger, the check, the session 1 and 2 drivers, the
  dead-man, anything naming this lane) found nothing running. The check's script and a final-state
  reader that was never run were deleted, not committed.
- Both plugs read off, 0 W, no timer, at 15:07:19 (one status read each, no switch request). The camera's
  plug was never switched in session 2B.
- The thermostat was not read or written after session 2. The lane's notes show no hold on record:
  session 2's hold was released at 13:48:38, `check` read 1 with no state file at 13:49:54, and nothing
  in session 2B took a hold.
- Scratch kept on the root's word: `s1` (2.6 GB) and `s2` (2.1 GB), session 1's and 2's frames, for
  another lane and a reviewer. `s2b` holds 0.3 MB of logs.
