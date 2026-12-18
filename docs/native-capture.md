# Capture inside Strehl

Open **Capture** in the left rail. This is a native egui workspace, with the same
Pi camera owner and authenticated LAN protocol used by the phone controls.
There is no embedded browser. The Pi continues to own USB, focus sequencing,
pixel-shift groups and the bounded RAM upload queue.

## Connect and capture

1. Open **Connection settings** and enter the Pi's numeric LAN address and
   pairing key, or paste its full pairing link in the address field. Set your
   local subnet and choose **Save connection**. These settings remain local to
   this PC. The application does not create an internet relay.
2. Check **Receiver ready** and the destination under **Storage on this PC**.
   Choose a folder and save it. **Keep RAWs losslessly compressed** defaults to
   on in the receiver; Strehl reads `.ARW.straw` directly. Uncompressed RAWs
   are stored in archive format 2 (about 4 % smaller than format 1, which
   older captures keep; see `crates/strehl-raw-codec/README.md`). Folder and
   format changes apply to new stacks; registered stacks retain their choices.
3. Connect the camera if needed. Use the live preview, zoom, focus slider or jog buttons
   and **Mark Start / Mark End**. Each button reads the current position from
   the lens. Both values update even with an unapplied step or settle edit.
   Step **1** is the smallest normalized camera command unit; it is not
   a calibrated distance or a guarantee of lens encoder resolution.
4. Optionally select the subject region and survey a broad marked range.
   The survey suggests tighter bounds from live-view sharpness. A clipped survey
   cannot be applied; enlarge the initial range first. Camera magnification, when
   supported, centers on the selected region. Live view is a camera JPEG, not a
   full-resolution RAW quality assessment.
5. Choose **4-shot pixel shift** for four RAWs per focal plane, or turn it off for
   one RAW. This option requires the matched A7CR Pi controller/bridge; it is
   disabled for unsupported cameras. Apply changed sequence settings, then
   **Start stack**. Progress distinguishes
   focal planes from RAW members, shows elapsed/estimated remaining time, and
   reports uploads awaiting the PC. **Pause**, **Resume**, and **Stop** use the
   same sequence as the phone. Pixel-shift groups finish before pausing/stopping.
6. After every RAW and the final result receipt are durable, select the stack
   under **Completed captures** and choose **Open in Projects**. This rechecks
   completion receipts and file lengths. Archive decoding separately verifies
   the original RAW checksum. Processing remains an explicit Projects action.

If a camera operation fails, the recovery action stays available. An uncertain
exposure requires explicit acknowledgement before recovery. Mutations are never
automatically replayed after a lost reply. Another controller changing the focus
plan can reject an outdated request; inspect the refreshed state before retrying.

**Requests wait in line** (`STREHL_REQUEST_QUEUE`, on by default; `off` sends one
request at a time and refuses the next until the last is answered, as before). A
jog, mark or other control request made while the last one is still on its way
waits and is sent after it, in order. A request that waited is still refused if
another controller changed the plan meanwhile. Stop, Pause and Release now go
ahead of what waits and stay offered. When a calibration ends or is stopped, a
Stop, Pause or hold release still waiting is always sent; anything else still
waiting is not, and the workspace's line says "Not sent, as the calibration
ended: ...". A calibration whose hold request the camera host refuses now stops
when that hold says "if it fails: do not start", as a stack would; before, it went
on unheld. Its words end with what to do: "Put the hold right, or set on_fail to
continue (now stop, in the holds file on the camera host), then calibrate again"
for a hold from the camera host's holds file, or "Put the hold right, or tick “If
it fails, shoot and mark the stack” in its settings, then calibrate again" for a
hold made on a desktop (both, for one of each). The desktop logs each request and hold answer
in `%LOCALAPPDATA%\Strehl\logs\capture-requests.log`, turned over to
`capture-requests.1.log` at 1 MB (about 2 MB at most); with the switch off there
is no such file.

**Holds and closing** (both on by default). With `STREHL_CAP_WORDS` (`off` shows
the host's own line), a plan that runs past a hold's cap says when and at about
which plane, and at the cap the hold's line reads, for example, "Heating released
by its 90-minute cap at 13:55: planes from 54 on were shot after the release".
With `STREHL_HOLD_LEAVING` (`off` for the close before), a clean close tells the
camera host that this desktop runs no holds now, so a desktop opened again within
15 s gets the next hold request. A desktop that is killed, crashes or loses power
cannot say so: a hold asked for within 15 s of its last call can still go to it
and fail after about 41 s. That needs a later change to the camera host. See `crates/strehl-ui/README.md`.

**Phone control · QR code** opens a pairing QR for the same LAN controller.
Scan it with the phone camera. It includes the private pairing key; keep it out
of shared screenshots. Android Chrome may require **Nearby devices** permission.
Pairing has no timer and survives an hours-long stack.

**Studio power** appears on the paired desktop and phone when the Pi has two
configured Shelly Plug US Gen4 outlets. **Light on/off** switches the KL 1500 LCD.
Leave its own mains switch on at the desired brightness. **Power on & connect**
supplies the camera's dummy battery and waits for the A7CR to appear over USB.
**Shut down camera** restores the camera settings, requests Sony standby, checks
that the body has left USB, then switches off the camera outlet. The Pi and PC
receiver keep their independent supplies.
With **Manage power** on, a failure does not leave the camera powered: if the camera
host dies, the restarted host cuts the camera and lamp outlets (about 6 s after a kill),
or the Pi's watchdog timer does (about 19 s); and **Shut down camera** cuts the outlet of a
camera that no longer answers (MEASURED on the rig, 2026-12-11;
[record](../experiments/frontier-impl-2026-12-10/camera-safe.md)).

For an unattended stack, connect the camera, review the marks, then select
**Warm light at start, power both off after saving** before starting. The Pi
warms the lamp and checks its measured load before the first exposure. On
completion or an orderly stop, it waits for the last RAW and metadata receipts
before shutdown. Check **Studio power** for any outlet error. An uncertain
exposure leaves the camera powered for recovery. After a power cycle, inspect
the preview and mark the bounds for the next stack.

**Light warmup** is the minimum time between switching on the illuminator and
starting the focus sweep. It applies once per stack. The default is five seconds.
Choose **0–300 seconds** and **Save warmup** in Studio power to change the Pi's
default. Zero skips the timed delay. Strehl still checks for measured lamp power
before moving to the start and taking an exposure.

On the desktop, **Settings** in the plan's **Rig** step holds the approach,
settle, exposure timeout and light warm-up, with **Manage power** and **Error
correction**. Each says what it does and its default; a typed value is checked
against the camera host's own ranges before it is sent. **What changes** beside
the exposure and the step table compares ISO and exposure, step, settle and
warm-up by noise, detail kept, time and disk, from the rig's measurements
(`experiments/desktop-studio-2-impl/fb-plan.md`).

**Settings that are off and not offered.** Two files beside `capture.json` hold
planning settings that were built and reviewed but are off, and the desktop shows
no control for them; leave them off. `capture-plan.json`:
- `plan.step` (`as-today`; `coherent-width` plans the step from the calibration's
  measured through-focus width: 0.6 of the finest band's width, held so a sharp
  surface stays over 30 % of its peak for five frames, and only when Start to End
  spans at least 20 widths). It waits on one rig night that shoots a usual subject
  over its whole depth at today's step and at the planned one and shows the coarser
  stack restores, looks the same at 100 % and takes the shorter time. Do not switch
  it on before that.
- `plan.stillness_probe` (off): a finished calibration pass also takes a stillness
  probe, two one-position runs, which measures slow motion and the blur a short
  exposure escapes, not a fast disturbance such as a furnace.
- `plan.exposure` (`as-today`; `by-capture-time` applies an exposure rule that, on
  a calibration at base ISO, only keeps today's exposure or shortens it on measured
  motion).

`capture-lamp.json`: `check_in_calibration` (false; true adds a lamp steadiness
check of about twenty frames to every calibration) and `rung_rule` (false; true
puts highlight rungs on whole periods of the mains ripple, `ripple_hz` 120 or 100).
Records: `experiments/frontier-impl-2026-12-10/` (`c3c2.md`, `c1.md`, `c5.md`,
`step-thin.md` and their reviews).

### Schedule one stack

1. Connect and focus the camera, mark both ends, and apply your sequence edits.
   Select **Schedule…** on the desktop or **Schedule stack** on the phone. On
   the desktop choose **At a time** (a calendar and hour and minute wheels) or
   **In a while** (+15 m to +8 h, or hours and minutes from now); the dialog
   shows the local start with its UTC offset and the estimated end. A local time
   that daylight saving skips is refused, and a repeated one starts at the
   first. The selected time starts preparation.
2. Choose whether to power the camera and light on, the lamp warmup for this
   run, and which devices to switch off after the final files are saved.
   **Schedule this stack** saves the marks, step, approach, settle time, exposure,
   aperture check and pixel-shift mode on the Pi. Later edits to the live plan
   apply to future stacks. You can use Studio power to switch the rig off while
   it waits. Leave the physical switches on and keep the Pi and receiver PC awake.
3. The schedule stays visible on both controllers. Use **Cancel schedule**
   before it starts or **Stop scheduled stack** during the run. A future schedule
   survives a Pi service restart. If the Pi was offline at the start time, or
   the camera was busy or needed recovery, the status explains the missed run.
   A restart during capture records an interruption and requires a new schedule
   to capture again.

The focus slider offers **Fine** (128 command units either side), **Marked range**,
and **Full lens**. It sends one movement at a time and keeps only the latest drag
target while that movement completes. Capture locks the slider. Changing its
range alone does not move focus; lost acknowledgements clear pending movements.
Capture still approaches and settles each plane using the configured sequence
settings, independently of the quicker preview scrub.

**Focus peaking** overlays cyan high-frequency contrast from the live JPEG. Raise
**Threshold** for fewer highlights, or lower it for lower-contrast subjects. This
is a focusing aid: noise, texture and JPEG sharpening can also produce highlights.
It never alters a RAW. The subject rectangle appears only while selecting it;
the preview otherwise has no permanent yellow box. Phone controls also provide
focus scrubbing, peaking and the single/four-shot selector.

## Time and disk admission

Before capture, the estimate counts every exposure and a focus settle per plane.
Selecting four-shot capture updates time, total RAW count and disk requirements.
Once running, measured whole-plane cadence replaces the initial allowance.

Start is disabled when the current disk cannot fit the planned stack. The Pi also
checks fresh receiver capacity before any focus move or shutter, and rechecks the
registered destination before each following plane. This applies to phone/API
requests too. Unknown capacity fails closed. The budget uses the backend's RAW
size ceiling, codec/receipt overhead and 512 MiB headroom; it assumes no compression
savings. It can therefore reject a stack that would fit after compression. Other
programs can consume disk space later; the per-plane check stops further capture
if that happens. Already captured RAM files are preserved by the existing recovery
path. Receiver folder changes do not redirect an active stack.

Beside that worst case, the desktop shows the size the stack is expected to take
on disk. It counts every RAW the plan takes, the highlight groups' as well as the
base groups', and prices each by its exposure: a RAW's stored size falls as its
exposure falls (on rig night 9's tile, 38.0 MB at the 2.5 s base, 26.4 MB at
1/8 s, 21.9 MB at 1/80 s). Every RAW is priced from one run: the newest finished
capture stack of the connected camera model at the plan's ISO (its receipts
paired with its journal; never a test shot, proof plane, survey or aperture arm),
as stops below that stack's base; an exposure it never stored is counted at its
darkest stored one plus 5 %, so the figure then reads high rather than low. A
format-1 capture of uncompressed RAWs counts 4 % less once the receiver writes
format 2 (the measured difference). With no such stack no expected size is shown,
only the worst case. The expected size is never shown above the host's "needs up
to" figure: where it would be higher, it is cut to that figure, and nothing says
so. "Needs up to" is what decides whether a stack fits; the expected size does not.
Stored size depends on the subject as much as on the exposure. Each of the owner's
13 finished ISO 100 stacks was priced from the stack before it (a backtest,
2026-12-17, reviewed): the median was 1.04 times what the stack stored, 10 of the
12 with a figure came within 25 %, the range was -43 % to +73 %, and one stack got
no figure. The earlier rule read 12 % to 71 % low on the same stacks. The figure
misses in three ways. A plan whose base exposure is brighter or longer than the
sample's reads low: the 5 % margin covers only exposures the sample never stored,
not the base. A sample taken at one exposure prices a plan with a ladder high. A
plan stack that was stopped early but still wrote `result.json` can become the
sample. `STREHL_PLAN_BYTES=off` gives the earlier figure (the base groups' RAWs at
the newest capture's mean).

An older receiver already running at upgrade can be used while its default folder
still matches the registered stack. Changing it mid-stack requires restarting the
receiver or restoring its original folder. Updated receivers report capacity for
the pinned run directly, independently of the new-stack default.

## Receiver lifetime and settings

Strehl reuses the existing receiver configuration and per-run destination index:
`%LOCALAPPDATA%/StrehlCaptureReceiver/receiver.json` and `receiver.runs.json`.
An already-running receiver is attached without interrupting it. **Start receiver**
starts the same Strehl executable with `--capture-receiver --config PATH` in a
background process. Closing the editing window does not stop that process or the
Pi. On Windows, the receiver holds an idle-sleep prevention request; display
sleep is allowed. Power loss, explicit sleep and a disconnected network can still
interrupt delivery. Keep the destination PC available until all uploads finish.

Native pairing preferences are in `%LOCALAPPDATA%/Strehl/capture.json`.
Treat that file and the receiver configuration as private: they contain keys.
`--capture-settings PATH` selects an isolated configuration for testing or another
installation. The receiver configuration path is a field in that JSON. The app
does not overwrite the Pi configuration or change existing autostart scripts.

The executable also supports `--capture` to open this tab immediately. For
example, launch `Strehl.exe --capture`. The receiver can run at sign-in with
`Strehl.exe --capture-receiver --config <existing-receiver.json>`; retain the
adjacent source/relink kit when installing a portable desktop package.

Since 2026-12-15 the receiver, once it holds its port, also gives back any
hold this PC's desktop left applied (a power cut, or a release that did not
get out before a sleep or shut-down): it runs the desktop's start-up sweep of
the hold records beside its Capture settings. Started on the default
configuration (`%LOCALAPPDATA%/StrehlCaptureReceiver/receiver.json`, as at
sign-in), it sweeps those of `%LOCALAPPDATA%/Strehl/capture.json`;
`--capture-settings PATH` after the config names others. A receiver started
on any other configuration without `--capture-settings` sweeps nothing, so a
test receiver cannot run this PC's release programs. A hold whose desktop is
running is left alone. Its log names the hold and the outcome, never a program
or a token.

## Boundary for streaming processing

This integration retains the original focus plan, per-plane camera events,
pixel-shift member identities, durable transfer receipts and final result marker.
The completed-stack handoff admits only registered, complete receiver runs;
stopped or partially transferred groups remain available on disk for recovery.
The native UI lists the eight most recent complete runs among the last 32
registered runs. Older runs remain accessible through Projects' normal import.

Since 2026-11-14 the engine has three pieces of this, from the command line only:

- `strehl pixel-shift <run>` checks every recorded four-shot group: member offsets
  measured per group, exposure gains, the green witness (two green samples of each
  scene site from different members) and its noise statistics.
- `STREHL_PIXEL_SHIFT=remosaic strehl stack <run> ...` stacks one frame per focal
  plane and gathers each group's measured red, green and blue instead of estimating
  them by demosaic. A group that fails its checks folds as its first member and is
  named in the banner. Off by default; frame preparation runs on the CPU in this
  mode.
- `strehl follow <run> [--out photo.tif]` runs beside a capture: it admits each
  plane only after durable receipts, checks it, keeps its own journal outside the
  capture folder, prints failed planes as a controller `capture_positions` retake
  command, and at the end runs the ordinary stack, so the final photograph is the
  same as a later `strehl stack`.

Since then `follow` also measures each plane's alignment pairs as it arrives, and
one checker runs per run (it holds a lock beside its journal). The desktop's Capture
screen runs it on the capture being written (**Stack while capturing**, on by
default). When the capture completes, it opens it in Projects and stacks it there,
reusing every check and alignment pair; see the
[desktop README](../crates/strehl-ui/README.md). There is still no provisional
stacked photograph during the capture.

Error correction (2026-11-19) closes the loop to the camera:
- The desktop posts each checked group's verdict to the PC receiver
  (`POST /api/runs/{run}/verdicts`, loopback only; memory only, last four runs).
- The controller, with `error_correction` on, holds focus after each group and
  reads `GET /api/runs/{run}/verdicts/{group}`.
- A group that failed for a fault of its exposures is captured again at the same
  position (`retake_intent` in `events.jsonl`; the files carry the same `plane`),
  up to twice (`retake_exhausted`). That means witness misregistration,
  disagreeing witness tiles or level disagreement (`retake_helps`).
- Without an answer in 15 s, or from a receiver without the store, it records
  `error_correction_off` and continues. (2026-12-11, lane capture-fixes: lateness
  alone no longer turns it off. A check that arrives late is still acted on while
  the capture runs; `error_correction_off` is recorded only when no new check has
  come for 60 s while checks are due, with the reason "the PC stopped checking".)
- The engine uses each plane's last complete group (`recorded_groups`), and
  `follow` checks every group, retakes included.

The controller also accepts `exposure {iso, shutter}` (camera property values,
manual mode only, restored when the camera is released) and
`capture_positions {positions}` (a fixed-focus burst or retakes, approached in the
plan's direction). The manifest schema is `strehl-capture-v2`: its top level
reports the run's real pixel-shift count, RAW format and planned planes; per-file
bindings in `events.jsonl` remain authoritative.

Additions for Strehl Studio 2 (2026-11-21), all optional and announced in the
state's `capabilities`; a controller without `capabilities` has none of them, and
a desktop sends a new field only after reading its flag:
- `capabilities.exposure_check`: `exposure.mode` (`M`, `P`, `A`, `S` or `other`)
  and `exposure.problem`, the sentence the check before every capture would stop
  with (M mode, a fixed ISO, a timed shutter), so it can be shown before Start.
- `capabilities.test_shot`: `capture_positions {positions: [p], kind: "test"}`
  takes one exposure whose manifest says `capture_kind` `test`. Error correction
  does not hold it, and the desktop does not follow it, list it as a stack or hand
  it to Projects; it reads the RAW's clipped share and shadow level instead. A
  burst or retake omits `kind`, so older controllers accept it as before.
- `capabilities.lens_travel` (2026-11-24): `lens_travel {near, far}`, the ends
  the lens stopped at when a manual move (jog, focus, a mark visited) was sent
  past them; null where an end has not been met. The camera's focus property
  admits 0 to 65535 whatever the lens; the owner's lens travels 1509 to 63487
  (MEASURED, `experiments/capture-fixes-2026-11-24/focus-limits.md`). A move that
  stops short now reports where the lens stopped after 1.5 s of a still readback
  and leaves the controller ready (it used to wait 10 s and fault). The ends are
  kept in `lens-travel.json` in the state directory; a jog or focus from inside
  the travel stops at a known end, one from the end itself goes to the lens as
  asked (another lens may travel further: landing beyond moves the end out), and
  `start`/`capture_positions` with a position or approach past a known end are
  refused. In a capture, a plane the lens does not reach is tried once more
  through the approach move (`focus_retry`); a retake that cannot reach focus
  keeps the plane's last group and the run goes on (`retake_abandoned`).

The desktop lists stopped captures (`result.json` outcome `stopped` or
`uncertain`, at least one RAW saved on this PC) beside the completed ones as
"stopped · N planes"; they open in Projects like any folder and are never
promoted to complete.
