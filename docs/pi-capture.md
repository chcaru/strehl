# Raspberry Pi capture and PC RAW receiver

Strehl Capture runs headlessly on a Pi 5 with phone/browser focus controls.
The A7C II uses the Sony SDK for single **Lossless Compressed RAW L** exposures.
The **A7CR uses the Rust Sony PTP 3 backend for four-shot pixel shift at each
focus position**, with original uncompressed ARWs delivered through exact lossless
transport compression. The Windows desktop app's default remains card saving.
For the state of the A7CR product as a whole, see [the A7CR status](a7cr-status.md).

The owner's A7CR installation now selects `/opt/strehl-capture/strehl-sony-ptp`
in `/etc/strehl-capture/headless.json`. The SDK bridge remains installed for the
A7C II. Only one backend owns USB. The PTP backend requires Linux and the system
`libusb-1.0.so.0`; it has no Sony SDK dependency.

Before connecting the A7CR, enable **Pixel Shift Multi Shoot. → 4 images →
Shortest interval** on the camera. This body reported the remote count as
read-only while the camera's mode was Off. After the owner enabled it, remote
count/interval selection and MF worked, and the mode survived disconnect and
reconnect. If disabled later, the app gives that setup instruction rather than
silently taking ordinary photographs. Sixteen shots can be selected where the
camera lists them (it took 16 over the tether on firmware 2.01, MEASURED
2026-11-28), but a capture at sixteen is refused before any lens move or
shutter: the engine cannot yet assemble a sixteen-shot group.

At connect the bridge sets drive mode (0x5013), file type (0xd253) and RAW
compression (0xd288) to the values capture requires when the body reads
otherwise, names them in the connect message and puts them back at disconnect;
a setting the camera will not take still fails the connect, by name. The
`aperture` command sets FNumber (0x5007) from the camera's list, with readback,
between captures; a capture still stops if the aperture changes during it.
`GET /api/camera-properties` (same pairing key as `/api/state`) returns every
property the camera reports, for diagnostics; it is refused while a sequence runs.
The `pixel_shift_interval` command sets the time between a group's shots
(0xd23b) from the camera's list (`exposure.pixel_shift_interval_options`: 65535 is
its shortest, otherwise seconds); every connect starts at the shortest. The
interval runs from one shot's start to the next, so at a 1 s shutter a 1 s interval
changes nothing, and on the rig a 3 s interval made each plane 64 % longer without
fewer failed groups (MEASURED 2026-11-28, 48 groups an arm,
[improvements log](../experiments/improvements-impl-2026-11-28/README.md) H26).
Leave it at the shortest.

The bridge reports the body's firmware (0xd040, `BodyFirmware`) and the lens's
name (0xd07b, `LensName`, for example "FE 100mm F2.8 Macro GM OSS + 2X
Teleconverter") in every status, so each group's journal carries them. The lens's
travel ends (`lens-travel.json`) and the position the lens goes back to after a
camera power cycle (`lens-position.json`, in the state directory) record that
name; after a lens change they are not used, the ends are found again, and the
connect message says so. Files written before the name was kept are taken as the
connected lens's. No property for SteadyShot or the shutter type has been
identified in the camera's list (census 2026-11-28): keep SteadyShot off on the
camera.

The [physical A7CR qualification](../experiments/sony-a7cr-2026-11-13/results.md)
records complete group tags, original-file checksums, full RAW decodes, focus
alternation, pause/resume and browser stop. It is a short qualification, not an
hours-long soak or a demonstration of reconstructed image quality.

## Running the prepared installation

1. Power the Pi with its own supply. Connect the Sony camera to a blue USB-A port
   using the USB data cable. Power the camera separately with the selected
   SmallRig NP-FZ100 adapter. Select **Remote Shoot / PC Remote** on the camera;
   close other camera-control applications.
2. Keep the PC receiver running. Its **Receiver settings** shortcut opens the
   capture folder and **Keep RAWs losslessly compressed** option (on by default).
   The default folder for this installation is
   `D:\StrehlCaptures`. **Start receiver.cmd** and **Stop receiver.cmd** live in
   `%LOCALAPPDATA%\StrehlCaptureReceiver`. Stop the stack before stopping the
   receiver. Closing the settings browser does not stop the receiver.
3. Open the saved **Pi camera control** pairing link. The normal address is
   `http://10.0.0.178:8787/` on the preferred EDUP connection (`strehl.local` where local
   name resolution works). The persistent key in the saved link is required;
   the bare address shows a pairing form. Open the same pairing link on the
   phone using **Copy pairing link** in the controller. Android Chrome may
   require **Nearby devices** permission for LAN access.
4. Connect the camera, use fixed exposure/ISO/WB, inspect the live preview, jog
   focus and mark A/B. Focus step 1 remains the smallest command, with 500 ms
   settling by default. Start with three to five planes before a long stack.
5. Start, pause, resume and stop work through the shared sequence owner. Pause
   and stop finish the active exposure (the entire four-shot group on A7CR) and drain queued transfers. The display
   distinguishes **focus planes captured** from **RAWs saved on PC**, and shows upload speed and
   pending files. The initial time estimate is rough; measured cycles teach it
   the actual cadence, with a finishing phase for the final uploads.

The Pi service starts automatically at boot; it never starts exposures by itself.
The receiver keeps the PC awake while it runs, while allowing the display to
sleep. This installation now starts the receiver automatically at Windows
sign-in, as approved by its owner. The PC must be signed in and awake to receive.

The prepared installation accepts only `10.0.0.0/24` and loopback clients. It uses
no relay, VPN, cloud endpoint or router port forwarding. The receiver currently
uses this PC's LAN address, `10.0.0.109:8789`; reserve that address in the router
or update `/etc/strehl-capture/headless.json` if it changes. Settings and pairing
keys are private installation data, excluded from source packages and commits.

## Optional studio outlets

Join both Shelly Plug US Gen4 outlets to the trusted home Wi-Fi. The Pi's
optional `power` object in `/etc/strehl-capture/headless.json` has `light` and
`camera` entries, each with its factory `id` (such as
`shellyplugusg4-001122334455`) and optional numeric LAN `ip`. Choose a different
device for each role. A DHCP reservation makes the address stable. The Pi
can also resolve the device ID with `.local` where mDNS is available. Use
`warmup_seconds` in the power object to adjust the default five-second lamp
warmup (`power.rs`). Five seconds does not settle the KL 1500: from cold it read
+8.14 % at 6.9 s and stayed within 1.05 % only from 167 s (MEASURED,
[setup-page results](../experiments/setup-page-2026-11-27/results.md)), and the
desktop's calibration waits 150 s (`LIGHT_SETTLED`). This integration uses the plugs' local HTTP RPC on the trusted LAN
with plug authentication disabled. Strehl's pairing remains required for its
controller. Verify the role, switch readback and loaded watts in person before
using unattended capture. **Save warmup** on either controller overrides the
installation default. The one-time stack schedule and warmup preference live in
`studio-schedule.json` in the transfer state directory. The Pi writes its claim
to disk before handing the saved plan to the camera worker. At run time the
worker rechecks capture mode, exposure, aperture and receiver capacity. The
scheduled stack can wake a powered-down A7CR. See the
[Capture scheduling instructions](native-capture.md#schedule-one-stack).

## Optional holds during capture

A hold is something that shakes the stand (for example a heating system, a
fan, a pump), put into a quiet state before each stack and put back after it. Strehl ships
no driver for any appliance. Holds are defined only in a settings file on the
machine that runs them, never over the network: on the Pi,
`/etc/strehl-capture/holds.json` (beside `headless.json`, or the path in its
`holds` field), which the service can read but not write. The desktop and the
phone page can tick, order, test and release holds by name; they cannot change
what a hold runs. No file means no holds, and then nothing is shown or run.

```json
{"holds": [
  {"name": "Heating", "route": "command", "on": "host",
   "hold": ["/usr/local/lib/strehl-capture/holds/heating-hold", "hold"],
   "release": ["/usr/local/lib/strehl-capture/holds/heating-hold", "release"],
   "check": ["/usr/local/lib/strehl-capture/holds/heating-hold", "check"],
   "timeout_s": 20, "settle_s": 120, "max_minutes": 90,
   "when": "always", "on_fail": "stop"}
]}
```

- `route`: `command` (programs started directly, no shell; exit 0 is
  success), `outlet` (`"outlet": {"id": "shellyplugusg4-…", "ip": "…"}`,
  switched off for the hold and returned to how it was read; not for anything
  that minds losing power) or `ask` (`"line": "Heating off?"`: a tick box before
  Start and "you can put it back now" after).
- The first line `hold` prints (up to 256 bytes) is the token: `release` gets
  it as its last argument and in `STREHL_HOLD_TOKEN`, so it can put back
  exactly what it found. `check`: exit 0 held, 1 released, else unknown.
- `on: "desktop"` runs the command on the desktop; its programs are then in
  the desktop's own `%LOCALAPPDATA%\Strehl\holds.json`
  (`{"holds": [{"name": "Heating", "hold": [...], "release": [...]}]}`).
- `when`: `"always"` or `{"shutter_at_least_s": 1.0}`, judged over every
  shutter the stack uses (its own, a positions run's, its highlight groups');
  `on_fail`: `stop` (the stack does not start) or `continue` (it starts and is
  marked).
- Holds go with every frame that ends up in a stack: the stack, its retakes,
  and the retakes and exposure passes asked for after it (each applies the
  holds again: hold, settle, frames, release). Test shots and calibration
  surveys apply none of their own; holds a calibration keeps standing (below)
  stay applied through them.
- Release always happens: at the stack's end, stop or failure; at
  `max_minutes` (the stack carries on and is marked from that shot); when the
  process that applied it dies, through a record in the state folder's
  `holds/` and a watchdog outside it (the `strehl-hold-watchdog.timer` on the
  Pi, a detached helper on Windows and macOS) and at every start. A release
  that fails is retried five times over two minutes, then stays an alert with
  Retry; until it succeeds that hold is not applied again (a stack that needs
  it fails it by its `on_fail`). A machine that never starts again releases
  nothing, so a hold whose loss would matter should end by itself (a timed
  hold the appliance keeps itself), with Strehl's release as the early exit.
- `hold`, `release` and `check` die with the process that started them (on
  Windows a job object, on Linux the parent-death signal and the service's
  control group). If that process dies while `hold` runs, the watchdog waits
  until `hold` would have timed out before it releases, unless it sees that
  `hold` died with it (its record notes the program; on Windows the job killed
  what it started, on Unix nothing is left in its process group): then it
  releases at once.
- `release` can be run with an empty token. That happens when the process died
  before `hold` printed its line, or when "Release now" runs it from a desktop
  that did not apply the hold. A script should then put back a safe default.
- **Writing a hold program that stays safe.** Strehl may run `release` more
  than once, with no token, or long after `hold`. Two holds can also be on the
  same appliance at once: a desktop that was lost, and the one that applied the
  hold again after it. Strehl takes holds off in the reverse order they went
  on, each `release` getting its own `hold`'s token. A program is safe when:
  - its `release` with a token puts back exactly what the token says `hold`
    found, and nothing else, so running it twice does no harm;
  - its `release` with an empty token puts back the appliance's normal setting
    and does not do nothing: Strehl cannot tell "nothing to do" from "put
    back";
  - its `hold` writes into the token what it found, even when that is another
    hold's quiet state (the last `release` then puts back what the first
    `hold` found);
  - it has a `check` (exit 0 held, 1 released). Only then can "Release now"
    read released rather than "release run, not confirmed".

  The simplest safe program ignores the token. Its `release` always sets the
  normal setting (a fixed restore), and no order of releases can leave the
  appliance quiet. Two limits to know:
  - *When no process is alive to run a release* (the PC lost power, slept
    before its release got out, or its watchdog helper was killed), nothing
    puts the appliance back: it stays quiet until that PC starts again and
    Strehl's receiver (started at log-on) or Strehl runs there (each sweeps the
    hold records, newest first), or until the appliance ends the hold itself.
    That is why a hold whose loss would matter should be a timed hold in the
    appliance too. The host still shows the hold's state as unknown. Since
    2026-12-15 a desktop gives back every hold it has applied when Windows says
    the PC is going to sleep, shutting down, restarting or logging off: a
    shut-down waits for the release (at most the hold's own `timeout_s`, with a
    reason Windows shows), a sleep cannot wait, so the release starts at the
    notice and finishes on waking if it did not get out. A release already
    running at the notice (the kept time's end, a cap, Release now) is waited for
    the same way.
  - *A fixed restore sets your fixed setting, not what was there before.* If
    the appliance was on another setting when the hold went on (a schedule, or
    a change by hand), the release puts back the fixed one, and once a `check`
    reads that as released Strehl says nothing about the difference. Make the
    fixed setting one that is always right to return to, or use the token. Use the token only when the normal setting changes, for
  example a thermostat on a schedule. Let the appliance end the hold by itself
  too (a timed hold), as above. When Strehl cannot know the appliance is back
  as it was, it says so after the last hold ends, in a notice that it "may now
  be as that earlier hold left it" or "may not be as it was". That happens when
  a hold was applied over one whose desktop was lost and never reported back.
  Check the appliance, then dismiss the notice.
- On the Pi the watchdog runs as the service's user with its own private
  `/tmp`: keep any state a script needs in its token or under
  `/var/lib/strehl-capture`, not in `/tmp`.
- **Where hold programs live on the Pi:** `/usr/local/lib/strehl-capture/holds`
  (made by `deploy-pi.py` and `provision-pi.py`, owned by root, mode 0755; copy
  a script there with `sudo install -m 0755 heating-hold
  /usr/local/lib/strehl-capture/holds/`). Both services hide `/home`, `/root`
  and `/run/user` and have private `/tmp` and `/var/tmp`, so the host refuses a
  `command` hold whose program or any path argument (also `name=/path`) is
  under one of them, with a sentence naming this folder; such a hold could be
  applied and then never released after a crash. Files a program reads go
  beside it (or in `/etc/strehl-capture`); what it writes goes in
  `/var/lib/strehl-capture`.
- **A Linux host runs a hold's program only from that folder.** The program of
  each `hold`, `release` and `check` (the first word) must be a file in
  `/usr/local/lib/strehl-capture/holds`, by the path as written and by its
  real path (a link from elsewhere into the folder is refused), and neither the
  file nor any folder from it up to the holds folder may be writable by the
  service's user. Anything else (a program in the state folder, `sh` or
  `python3` with a script as an argument) is refused when the holds file is
  read, with a sentence naming the folder. Make the script executable and name
  it directly; install it as above (`sudo install -m 0755`, owned by root).
  Reason: whatever could make the host write a file must not thereby gain a
  way to run a program. Windows desktop holds are not affected.
- **The watchdog on the Pi is the timer.** Each pass of
  `strehl-hold-watchdog.timer` (every 20 s) leaves a heartbeat,
  `watchdog.heartbeat`, in the records folder. When the host's holds include
  one the watchdog would release (a host `command` or an `outlet`, ticked or
  applied) and no pass has been seen for 65 s, the host's state, the desktop
  and the phone page show the standing notice that release after a crash is
  not guaranteed (the timer is missing or stopped). It looks at start-up,
  every 5 s and before each hold is applied, and the notice goes as soon as a
  pass is seen.
- On Windows a `.bat` or `.cmd` program is run by `cmd.exe`; Rust refuses
  arguments it cannot pass to it safely, so a token it cannot escape may make
  `release` fail to start. Prefer an executable or a PowerShell host
  (`["powershell.exe", "-NoProfile", "-File", "release.ps1"]`).
- A hold run by a desktop: the desktop releases it by itself when its host no
  longer asks for it: the host restarted, its state stopped showing the hold
  for 10 s, or it could not be reached for 30 s. While the host shows the same
  hold applied by another desktop, it waits, and releases only after that hold
  has ended, unless it cannot reach the host for 30 s. A desktop that hung or
  slept releases nothing until it has read the host's state again. The host
  keeps the desktop holds it has applied in `holds-desktop.json` in its state
  folder, so after a restart it still asks those desktops to report them put
  back. A notice that a hold's state is unknown (its desktop was lost, or the
  host restarted) does not stop the hold being applied again; only a release
  that failed does, and Retry runs it. Dismiss an unknown-state notice once
  you have checked the appliance. A desktop hold with a `check` settles such a
  notice by itself at its next release. Records on one PC come off newest
  first: a watchdog or a desktop started again leaves an older record of a
  hold while a newer one of the same hold is on, and puts it back after it.
  When the last hold over an unsettled one ends, a desktop that runs the hold
  runs its `release` once more with an empty token (so its normal setting
  matters); if nothing can confirm the appliance is back, the phone page
  shows it at the top ("An appliance may not be as it was") and the desktop's
  Capture page lists it with Dismiss. The host marks the stack when
  that desktop has not called for 15 s. With two desktops whose files define
  the same hold, the one connected longest runs it; the other does nothing.
  A desktop that closes cleanly tells the host that it runs no holds now, so
  a desktop opened after it gets the next hold request (`STREHL_HOLD_LEAVING`
  on the desktop, on by default; `off` for the close before). A desktop that is
  killed, crashes or loses power cannot. Within 15 s of its last call the host
  may still send it a hold request, and that hold fails when the request times
  out. A later change to the camera host is needed for that case.
- **A standing hold counts as on only on fresh evidence** (since 2026-12-12).
  Before a calibration's stand or a stack's Start skips or takes over a standing
  hold that a desktop runs, that desktop must answer within 3 s that it is
  alive, and the hold's `check`, if it has one, must not read released (a host
  `command` hold is judged by its `check`). A desktop that does not answer is
  taken as lost: its hold ends unknown, with its notice, and is put on again
  through a desktop that is there. A check that reads released (the appliance changed by
  hand) makes the start apply the hold afresh and settle. A check that does not
  answer leaves the hold taken over but not confirmed: the stack is marked from
  its first shot and a notice says to check the appliance by hand. When a desktop
  goes silent during a stack, the stack is marked from the first shot after its
  last contact.
- Deadlines in hold records are kept on a clock that counts from boot
  (Windows, Linux) and does not move when the wall clock is set; on macOS the
  wall clock is used. After a restart every record's owner is gone and the
  record is released for that alone.
- On Windows the helper is started out of the starting program's job; when
  that job forbids it, Windows' own process service (WMI) starts it. While
  hold records remain it keeps the desktop's `Strehl.exe` open (at most 48 h),
  so an install in place waits until they are released. When neither works the
  helper stays inside the job and dies with it: the host's state, the desktop
  and the phone page then show a standing notice that release after a crash is
  not guaranteed (in debug builds only, `STREHL_HOLD_TEST_REFUSE_WMI=1` makes
  the process service refuse, for that notice's test; a release build ignores
  it).
- By-hand (`ask`) and `outlet` holds can also be made, changed and removed from
  the desktop's rig settings. The host keeps them in `holds-ui.json` in its
  state folder, apart from `holds.json`, which it never writes; nothing made
  this way can run a program. An outlet must answer as itself on the capture
  LAN, and the rig's own light and camera outlets are refused.
- A calibration applies the enabled holds and keeps them through its review
  (its stillness probe waits for their settle); the stack started after it
  takes them over without applying them again; their caps still apply, and
  leaving the Capture station releases them. "Measure this hold" in the rig
  settings applies the hold and, after its settle wait, takes frames at the plan's shutter (the stillness
  probe's long and short groups) for five minutes; then releases it for five minutes (what the hold quiets
  should be running then) and applies it again for five. It compares the detail kept between the phases at
  the same shutter, against the settled held frames, and says what the hold is worth, whether the
  disturbance is fast or slow, and the smallest loss it could have seen.
- **A hold is kept between the stacks of a session** (since 2026-12-15). When
  a stack (or its retakes after it) completes, each hold that has a settle and
  that the next Start can read back (a `command` with a `check`, an `outlet`,
  or a desktop command whose desktop file gives it a `check`) is not released.
  It is kept for its own `settle_s`, never past its `max_minutes` from when it
  first went on. A Start pressed in that time takes it at once, so it stays
  through the Start's warm-ups (still bounded by the cap and by Stop; a Start
  refused, stopped or failing before its holds go on gives it back). When the
  Start's holds go on it is read back; if it reads held, it is taken over and
  the first exposure follows without the settle. A read-back says what is now,
  not what was: an appliance put back by hand and held again by hand in that
  time also reads held. A settle raised meanwhile still counts from the hold-on;
  a hold switched off, removed or redefined meanwhile is released at once. A
  Start pressed while its release is under way waits for it, then holds afresh
  with the full settle. If no Start comes, the host releases it at that time, by its own
  release, and the appliance goes back as found. Keeping it that long holds
  the appliance off no longer than releasing it and holding it again would,
  so `settle_s` 0 keeps nothing. A stack that is stopped, fails or is refused
  keeps nothing, and also gives back a hold kept from an earlier stack. A hold
  by hand (`ask`), one without a read-back, or one marked during the stack is
  released at the end as before. If the read-back at the next Start says it
  was changed by hand, or cannot say, it is released and held afresh with its
  full settle. The cap still counts from the first hold-on: the plan says
  when a stack would run past it ("it has been held 38 of its 90 minutes"),
  and Release now (on the desktop and the phone page) gives it back at once.
  The desktop's line also says at about which plane, and at the cap the hold's
  line names the first plane shot after the release ("planes from 54 on were
  shot after the release"); `STREHL_CAP_WORDS=off` on the desktop shows the
  host's own line instead. The phone page's words are unchanged.
  The host's clock owns the time: closing the desktop or leaving the Capture
  station does not release a kept host hold, and a kept desktop hold is put
  back by its desktop as any desktop hold is when the desktop closes, dies or
  loses the host, and when the PC goes to sleep or ends its session (above).
  What remains: a PC that loses power leaves a kept desktop hold on until it
  starts again and Strehl's receiver or Strehl runs, and a sleep may finish
  the release only when the PC wakes; press Release now and wait until it
  reads released before switching the PC off. Install the PC and the Pi
  together: an older desktop shows a kept hold as held to its cap.
  The journal says `hold_kept` instead of `hold_released`,
  and the next stack's `hold_applied` says `kept_from_stack`.
- The journal records each hold's name, route, times and outcome, never its
  arguments or its token. A hold released while the stack runs (its cap,
  "Release now", its desktop lost) has a `hold_marked` event before the record
  of the first shot it no longer held; the stack's `holds` event says
  `held: true` only when no shot came after such a mark.

## File handling and failure behavior

New stacks save `.ARW.straw` files by default. They retain the same CFA/Zstd bytes
sent over Wi-Fi, with a self-contained original-length and SHA-256 header. The
receiver reconstructs and checks every original byte while receiving, but does
not write an expanded ARW. Turning compression off in **Receiver settings** on
the PC saves ordinary `.ARW` files. Folder and storage format are pinned when a
stack registers; changing settings or restarting cannot change an existing run.
Stacks registered before this upgrade keep ordinary ARW storage.

Strehl builds with `strehl-raw-codec` read these archives directly, expanding
one file in memory before RAW decode and metadata inspection. Existing older
Strehl builds and other photo applications need restored ARWs. Double-click
**Restore RAWs.cmd** in `%LOCALAPPDATA%\StrehlCaptureReceiver`, select a stack
and a separate destination folder. The tool verifies the original checksum,
keeps the compressed source, and refuses to overwrite existing files. For CLI use:

```powershell
& "$env:LOCALAPPDATA\StrehlCaptureReceiver\strehl-raw-archive.exe" verify "D:\StrehlCaptures\stack-example"
& "$env:LOCALAPPDATA\StrehlCaptureReceiver\strehl-raw-archive.exe" restore "D:\StrehlCaptures\stack-example" --output-dir "D:\RestoredRaw\stack-example"
```

JSON manifests, events and receipts stay readable beside the images. Receipts
distinguish original `bytes`/`sha256`, `wire_bytes`, and actual `storage_bytes`;
`logical_name` maps the original ARW name to the saved archive path. No existing
capture is converted or removed. The format is lossless original-file storage,
not a merged pixel-shift image, and all Sony group/member metadata is retained.

The [storage qualification](../experiments/sony-raw-storage-2026-11-13/results.md)
records exact restoration, corrupt/interrupted/retry controls, direct RAW import,
and the installed receiver/browser checks.

The SDK finishes one `.ARW` in `/run/strehl-raw`. The A7CR PTP backend downloads
each ready member separately and immediately queues it for PC delivery while the
camera continues the group. Once a group's last exposure is in the camera, the lens
is sent on to the next plane while that member is still being fetched; the settle
counts from the camera's focus-result event (MEASURED 2026-11-20: 7.3 s a four-shot
plane at 0.6 s became 5.65 s). Two uploads run at once, each RAW is hashed once on
the Pi and checked by the receiver, and the journal is sent as appends. With error
correction the controller does not wait for the PC's check: a plane the PC asks to
retake is visited again later, from the capture side. The dedicated tmpfs is
**2 GiB** in the A7CR installation (so the next group can be taken while one uploads;
512 MiB suffices for the A7C II configuration), mounted with `noswap`. The bridge refuses a disk-backed destination. Swap
generators are disabled, service swap and core dumps are disabled, and service
temporary directories also use unswappable RAM. The Pi microSD holds software
and small journals, never the intended RAW spool.

The receiver writes a temporary file on the selected PC disk, validates byte
length and SHA-256, flushes it, and commits it without overwriting an existing
RAW. An identical retry is acknowledged without creating a duplicate. The Pi
persists the PC receipt before deleting its RAM copy. Background uploaders
overlap PC delivery with the next focus move and exposure. At most eight
completed RAWs await acknowledgement (`MAX_PENDING_FRAMES` in `transfer.rs`);
before a single-RAW exposure the controller reserves 256 MiB plus headroom. A
four-shot A7CR group requires four free queue slots and reserves four 160 MiB
member bounds (`MEMBER_LIMIT` in `ptp.rs`) plus headroom before its single
shutter release. Uploads can drain slots during that group. Once the group's
last exposure is in the camera the lens leaves for the next plane, as above;
since `beb1009df` a highlight group pre-moves the same way. A full queue or a
reported connection failure prevents the next exposure. Unexpected unbound
files in that directory stop capture for inspection.

Both backends finish each complete RAW in RAM before that file is uploaded.
One camera operation and two uploads (`UPLOAD_WORKERS` in `transfer.rs`) run at
once. Each uploader reads its RAW's original bytes into RAM, plus bounded
compression buffers.
Four workers encode independent chunks while HTTP delivers earlier chunks. A
Linux available-memory check reserves encoder workspace and headroom before
another exposure, in addition to checking the RAW tmpfs capacity.
Journal snapshots are coalesced in memory; original capture intents and
per-file pending bindings remain durable on the Pi microSD. Completion is
reported only after every queued RAW and the final metadata are acknowledged.

The A7CR journal records each focus plane, group ID and member index (1–4),
requested/current focus, camera settings, member arrival times, and individual
file bindings. Sony's original PixelShiftInfo MakerNote remains intact in each
ARW. Plane ordinals in capture events are zero-based; file bindings use one-based
`plane` and `member_index`. A partial group is never reported as a complete plane.
No ARQ/composite is made by this capture app; the four original CFA files and
provenance remain available for a group-aware reconstruction consumer.

Focus completion requires the actual `0xE043` position at the target. The
settling duration counts from the camera's `0xC218` focus-result event; when no
event arrives, from a readback held at the target (at least 200 ms; `ptp.rs`).
The `0xE042` target property alone is insufficient. Step 1 is a normalized camera
command, not proof of a distinct optical movement at every step.

Each stack has its own folder containing `frame-000001.ARW`, subsequent frames,
`manifest.json`, `events.jsonl`, `result.json` and `transfer-receipts.jsonl`.
`capture_buffered` events bind focus commands to filenames, lengths and
checksums; they confirm RAM acquisition, not durable PC delivery. PC receipts
confirm the latter. Exposure
metadata stays in the original ARW. Automatic lossless **transport compression**
reduces bytes sent over Wi-Fi; the receiver reconstructs and hashes the entire
original file before acknowledging it. No pixels, metadata or original camera
compression are changed. By default the PC stores each RAW as a lossless
`.ARW.straw` archive (see above); with compression turned off it holds
original-size ARWs. There
is no demosaicing on the Pi. Changing the destination folder applies to future stacks; an active
stack retains its original folder across receiver restarts.

The sender uses CFA-aware prediction plus Zstd for supported uncompressed RAW
layouts and generic Zstd for camera-compressed or unfamiliar layouts. Chunks
that would grow are sent as original bytes. The receiver advertises support;
older receivers continue using the existing identity transfer. Chunk dimensions,
decoded/wire lengths, checksums and trailing bytes are checked before commit.
Interrupted uploads rebuild a complete stream on retry, including duplicate
validation after a lost acknowledgement. Original Pi RAM copies remain until
the verified durable receipt has been recorded.

The camera page shows **RAW MB/s**: original file bytes divided by the successful
upload attempt's encoding/transfer/receiver time. This is an effective RAW rate,
not Wi-Fi link speed or exposure cadence. **Fewer bytes** reports transport
savings, which vary with scene, noise and the camera's original compression.
Refresh an already-open camera page after installing this update to see the new
labels. Existing pairing links and capture-folder settings remain valid.

Wi-Fi/receiver failures retry delivery, never the shutter. A transfer that cannot
finish enters recovery with its queued RAWs retained in RAM. Restore the receiver
and use **Reconnect camera**; delivery of recorded pending files is retried
before another camera session starts. Review the focus marks before explicitly
starting a new stack. A pending file without a matching receipt is not silently
discarded. An interrupted SDK download without a completion record requires
inspection before reconnecting.

Because RAWs have no persistent Pi/card backup, loss of Pi power before the PC
acknowledges a file can lose that exposure. A checksum verifies transport bytes;
it is not a photographic-quality or complete-RAW decode test. Real-camera
qualification must include an independent decode, dimensions/compression check,
matching counts, a network interruption and a longer run.

## Build and provisioning

The headless binaries avoid the desktop GPU dependencies:

```powershell
cargo build --locked -p strehl-capture --no-default-features --release --bins
cargo test --locked -p strehl-capture --no-default-features
cargo clippy --locked -p strehl-capture --all-targets --no-deps -- -D warnings
cargo fmt -p strehl-capture -- --check
```

`tools/sony-control/build-pi.sh` cross-compiles the original SDK bridge and Rust
service for `aarch64-unknown-linux-gnu`. It takes the repository root, extracted
Sony ARM64 SimpleCli SDK directory, output directory and optional mounted Pi OS
root for the linker's runtime-library search. It requires the AArch64 GNU C++
toolchain, CMake, Rust 1.98 and the ARM64 Rust target. The Sony SDK is supplied
separately by its owner; its runtime layout and notices are preserved.

`tools/sony-control/deploy-pi.py` updates a running Pi from a build folder holding
`strehl-capture-headless` and `strehl-sony-ptp`:

```powershell
python tools/sony-control/deploy-pi.py <pi> install <build folder> --dry-run --identity <key> --known-hosts <file>
python tools/sony-control/deploy-pi.py <pi> install <build folder> --identity <key> --known-hosts <file>
python tools/sony-control/deploy-pi.py <pi> rollback --latest --identity <key> --known-hosts <file>
```

It refuses while the host captures, has RAWs waiting, has a stack scheduled or
has the camera connected. It keeps the previous binaries and units in
`/root/strehl-before-deploy-<time>`, checks the hold watchdog's units
(`tools/sony-control/systemd/`, the files `provision-pi.py` also writes) with
`systemd-analyze verify`, installs or updates them, creates the hold programs'
folder, enables `strehl-hold-watchdog.timer`, restarts the host only when a
binary changed, waits for its answer and for the watchdog's first heartbeat, and
puts everything back if a step fails. With the same build it changes nothing.
`--dry-run` prints every action and changes nothing (it runs as the SSH user,
without sudo). `rollback --latest` (or `rollback <backup folder>`) puts back the
binaries and units of that backup and removes what that deploy added; an older
backup folder holding only binaries puts back the binaries. `local install
<build folder> --root <folder>` places the files under another root on a Linux
machine, as root, for a test; it touches no service.

`provision-pi.py` only configures an already mounted image on a Linux loop device.
It installs Wi-Fi settings supplied through the local password form, SSH public
key access, USB permissions, RAM mounts and systemd services. It does not write
physical disks. `write-pi-card.ps1` is the separate Windows administrator helper:
it rechecks the specifically authorized F: disk identity/size/USB/non-system
status and image checksum, locks the volume, writes it and verifies a full image
readback. Its manifest and result identify the exact target and bytes written.

## Verification for the initial port

**VERIFIED:** 26 Rust tests passed, including real HTTP transfer, wrong-checksum
and short-upload rejection, overwrite refusal, retry idempotence, and recovery
between RAM deletion and intent deletion. Desktop and headless static checks
passed. Both Windows and ARM64 bridges passed 19 card-completion and 9 preview
assertions. QEMU using the actual Pi OS libraries loaded the ARM64 SDK and USB
adapter and completed enumeration without an attached camera.

**VERIFIED:** `tools/sony-control/verify-pi-ui.py` exercised the actual HTTP
servers and phone-sized browser: JPEG preview, focus marks, start/pause/resume/
stop, persistent pairing across controller restart, receiver folder changes and
a 64 MiB transfer fixture with PC-disk hash readback. A fixture is not a camera
RAW. Evidence is under `outputs/pi-capture-2026-11-11/`, including
`ui-check-01/verification.json`, screenshots, ARM64 loader results and the card
write receipt. The installed receiver endpoint and visible interface were also
checked. The customized image passed ext4/FAT checks and card readback SHA-256.

**VERIFIED on the physical Pi 5 and A7C II:** Wi-Fi reconnected after reboot;
Ethernet was disconnected for camera qualification. The RAW mount reports
`tmpfs,noswap`, system swap is absent, and power diagnostics reported
`throttled=0x0`. A 64 MiB synthetic transport fixture bound explicitly to
`wlan0` reached the installed PC receiver in 3.857 seconds (16.59 MiB/s), with
PC-disk readback SHA-256 matching. This measures that one transfer, not camera
capture cadence or guaranteed Wi-Fi performance.

Two three-plane stacks at focus commands 34970–34972, step 1, completed over
Wi-Fi. Live JPEG preview decoded at 1024×680. Pause/resume held the first run at
one confirmed RAW. During the final run, stopping the receiver prevented the
first exposure; restarting it allowed the same run to finish with three RAWs
and a cleared recovery status. The second run took 14.10 seconds of measured
active time, excluding its initial receiver wait. Six files passed independent
`rawpy 0.27.0` decode and receipt/hash/length checks, with a 7028×4688 visible RAW
array. Camera settings read back RAW type 2, Lossless L compression 5, host-only
destination 1, ISO 100, f/5.6 and 1.6-second exposures. These were dark-frame
transport tests, not image-quality or focus-resolution evidence. The SDK did not
report camera-card remaining count in host mode; no card filesystem inspection
is claimed. The Pi RAM buffer was empty after delivery.

Physical evidence includes `physical-raw-verification.json`,
`pi-receiver-recovery-result.json`, `final-raw-verification.json`,
`pi-wifi-transfer.json`, and `pi-after-reboot.jsonl` under the dated output folder.
The test stack folders are `D:\StrehlCaptures\stack-1794459224880-641` and
`D:\StrehlCaptures\stack-1794459734209-822`.

A third three-plane stack used an illuminated subject at focus commands
37335–37337. Its three Lossless RAW L files were about 35.8 MB each; all passed
independent full-resolution decode, byte-count and receipt SHA-256 checks. The
run took 16.85 seconds of active time. The actual camera preview and a complete
decoded RAW overview showed the same subject, and the phone-sized browser
displayed the live JPEG correctly. This verifies usable image transport, not
optical quality. The output is
`D:\StrehlCaptures\stack-1794460247102-822`; evidence is
`illuminated-stack-verification.json` and `physical-illuminated-phone.png`.

An SDK property-read error (`0x8402`) occurred during the subsequent reconnect.
The browser's **Reconnect camera** button recovered the session without a
service restart or additional exposure. The camera was left ready with a fresh
preview, its starting focus restored, and test marks cleared. This intermittent
connection error remains a known qualification finding, not a resolved cause.

Qualification caught and fixed two issues: NetworkManager's saved radio-off
state overriding an early `rfkill` command, and a recovered transfer leaving a
stale waiting message. Provisioning now enables Wi-Fi after NetworkManager;
duplicate uploads consume and validate their request body before acknowledging
it, and successful retries clear the waiting state. The running Pi was updated
over SSH. The original card-write receipt remains a record of the initial
flash; `updated-image-receipt.json` describes the refreshed recovery image.

**UNVERIFIED:** multi-hour stability and sustained performance with larger,
more detailed scenes. No improvement in optical resolution or image quality is
claimed by these transport tests.

## Wi-Fi diagnosis and capture overlap, 2026-11-11

**MEASURED:** the studio Pi reported 5 GHz, a 433.3 Mbit/s link, about -53 dBm
signal, power saving off and a DDR50 SDIO connection. The PC used 1 Gbit/s
Ethernet; its Qualcomm Wi-Fi 7 adapter was disconnected. Camera USB negotiated
5 Gbit/s. CPU load was low in the diagnostic snapshot and no power throttling
was reported. These link rates are not application transfer rates.

`python outputs/pi-capture-performance-2026-11-11/bench-network.py` ran iperf3
3.18 with 12-second measurement windows and two warm-up seconds. Pi-to-PC TCP
achieved 235.7 Mbit/s with one stream and 238.5 Mbit/s with four; PC-to-Pi was
222.6 Mbit/s. The client ran in WSL on the wired PC. A separate 35.8 MB HTTP
retry of an unchanged existing RAW achieved 23.2–24.5 MB/s, excluding a new
disk write. Receiver loopback tests with a 64 MiB fixture, SHA-256 and durable
disk acknowledgement achieved 736–1013 MB/s on this PC's C: workspace drive. That
separates the receiver from the radio limit; it is not a claim of camera speed.

`python -X faulthandler outputs/pi-capture-performance-2026-11-11/qualify-stack.py baseline`
and the same command with `overlap` captured six planes each, with matching
2-second exposures, ISO 100, f/5.6, step 1 and 500 ms settling. Baseline active
time was 30.97 seconds, with a 5.00-second mean interval. Overlap active time
was 24.03 seconds, with a 3.62-second mean interval. The final upload measured
24.77 MB/s. Each of the twelve RAWs passed independent full-resolution decode
and PC receipt/hash checks. **DERIVED:** 27.7% shorter steady intervals, or
38.2% more frames per unit time, in this short comparison. Whole-run improvement
is smaller because setup and final delivery still take time. This was an
engineering qualification, not a multi-hour or broadly controlled benchmark.

`qualify-queue-recovery.py` then suspended the owned receiver process during a
physical run. The queue held at four files (five captured, one saved), with no
additional exposures while full. The actual phone-sized browser's Stop control
stopped capture; restoring the receiver delivered all five files. A subsequent
three-frame run paused with all pending uploads drained, resumed, and completed.
All eight files independently decoded and matched their receipts. The camera
was reconnected and the test marks cleared. `queue-recovery.json` and
`phone-buffer-full.png` record the result. No synthetic upload fixture is counted
as a camera RAW.

The overlap build passed 27 Rust tests, including a real stalled HTTP receiver,
four-file capacity, metadata coalescing, per-file crash recovery and corrupted
RAW retention. The matching native bridges passed their 19 card-gate and 9
preview assertions. Initialization now waits for required SDK properties to be
readable before configuring the camera; subsequent physical reconnects passed.

## Production compression, 2026-11-12

**VERIFIED / DEPLOYED:** the Pi service and Windows receiver now use the exact
streaming codec automatically. Both build configurations passed 31 Rust tests;
the installed HTTP receiver rejected nine malformed/interrupted controls. Three
new real camera RAWs passed full-file hash receipts and independent decoding;
focus and unset bounds were restored. Browser checks verified preview, controls
and displayed compression savings. Receiver sign-in startup was preserved.

**MEASURED:** a 123 MB A7R IV reference RAW took 1.18-1.51 seconds through the
production transfer call with compression, versus 1.99-2.25 seconds with identity;
wire bytes fell to 54.5 MB. The tested dark A7C II RAW fell from 33.2 MB to 18.5 MB
on the wire. These are short tests of specific files, not universal ratios or an
A7CR hardware result. See the [integration report](../experiments/sony-transport-2026-11-12/results.md)
for commands, bounds, negative controls, environment, rollback copies and limits.
