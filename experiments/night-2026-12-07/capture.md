# Capture lane, night of 2026-12-07

The capture lane of [the night's build](README.md): the owner's 5.2 (V5 + A29, best focus moves
with the aperture), the product half of 5.3 (the camera's warm-up shown and waited for; sentinel
planes V3 as an option) and 5.4 (C1, one capture program the host runs). Owner, on 5.3:

> why is that an OR? warm up is fine if needed. should show in the UI/UX (does just being on
> actually warm it up -- does it need to be taking images?). nine sentinel frames is fine --
> should be an option, default on if results show it's worth it.

Commits: `2369444b6` (host), `20161eeec` (desktop), and the one carrying this record (the rig's
defaults, the footer and strip fixes, the rig scripts).

## C1: one capture program the host runs

`crates/strehl-capture/src/program.rs`. A stack's marked plan is translated into a program of
entries (`WarmUp`, `Plane`, `Sentinel`) that the worker takes in order. The retake, highlight
group, error-correction and follow-up machinery is unchanged: a `Plane` entry runs exactly the
code a plane ran before.

- An existing plan is exactly its planes when both new options are off: test
  `an_existing_plan_is_exactly_its_planes` (VERIFIED). The worker's existing tests pass through the
  program unchanged, and `a_plan_with_the_options_off_runs_as_before` compares the journal and the
  lens moves of a plan run with and without the program layer (VERIFIED,
  `cargo test --locked -p strehl-capture`, 118 passed; clippy `-D warnings` clean).
- The program's settings are host settings kept with the schedule on the Pi
  (`studio-schedule.json`, key `program`), so a scheduled stack runs the same program as one
  started from the desktop. Journal event `program` records the settings and entry counts.
- State: `program` {settings, sentinel_groups, sentinel_seconds, warm_up_wait_s};
  capabilities `program`, `camera_warm_up`, `sentinels`. The capacity check and the time
  estimate count the extra groups and the wait.

## 5.3: the camera's warm-up

**The law** is data (`WarmUpLaw`): the walk is `amplitude_px * exp(-t / tau_min)` px from where
it settles, so its rate is `amplitude_px / tau_min * exp(-t / tau_min)` px a minute, `t` in
minutes since the camera was switched on. The default is tonight's rig measurement (the rig
lane's arms, [rig.md](rig.md), on the butterfly from a cold camera): the capturing arm's walk,
down and across together, fitted as one law,

    |walk| = 10.4 exp(-t / 6.7 min) px      (+- 0.09 px, +- 0.35 min; residual 0.23 px; MEASURED)

`python capture-pi/fit-law.py C:\strehl-scratch\night\shared\rig-results.json` ([capture-pi/fit-law.py](capture-pi/fit-law.py),
fitting the probes' `hypot(ty, tx)`; the same script on the idle arm gives 8.2 px and 2.2 min).
Its rate is under 0.2 px a minute 13.7 minutes after switch-on; the two axes' own laws together
(down 9.66 px / 6.3 min, across 3.91 px / 13.9 min) give 13.9 (DERIVED). Survey 2 section 3.1's
law on the scarab (7.3 px, 5.5 min) gave 10.4 minutes; it was replaced.

The law is the capturing camera's on the switch-on clock, although the wait itself is spent
idle. While idle the camera finishes its own walk (about 8 px, done in about 6 minutes); once it
captures it walks further (down 8.4 px at 40 min against 5.0 idle). The arms were run
separately, so whether a camera warmed idle and then capturing walks the rest at the start of
the stack is UNVERIFIED (ARGUED from the first 7 minutes of the two arms, which agree within
0.4 px, and then part). Waiting longer idle would not remove that part; only shooting would
(left below).

**The rule** (`WarmUpRule`), before the first plane, inside the light's own warm-up:

| Mode | Waits until | Default |
| --- | --- | --- |
| Off | nothing (every stack before tonight) | |
| Drift | the law's predicted walk is under `max_rate_px_min` | **on**, 0.2 px/min (survey 15.2 item 3) |
| By hand | the camera has been on `minutes` | 15 min |

**On by default** (owner, 5.3: "warm up is fine if needed"; the rig shows it is needed after a
switch-on: about 10 px of walk, half of it in the first 4.5 minutes, as large as the survey's
power-cycle harm that V2 is about). A Pi updated from before keeps no program setting, so it
takes the defaults; `ProgramSettings::off()` is the old behaviour and the worker's own initial
value until the controller gives it the stored settings.

**Capture-time cost (DERIVED from the law):** a stack started within 13.7 minutes of the camera's
switch-on waits the rest (at most 20 minutes), overlapping the light's own warm-up; nothing once
the camera has been on 13.7 minutes. In the owner's usual session the camera is on from framing
and calibration, so the wait is what remains of 13.7 minutes; a scheduled or managed-power stack
from a cold camera waits about 13.5 minutes.

The threshold is the survey's (0.2 px a minute). At 13.7 minutes about 1.3 px of the law's walk is
still to come, most of it during the stack's first 20 minutes. The rig lane reads the walk as
settled at about 20 minutes (95 % of the capturing arm's at 19 minutes). The setting's ladder
gives 0.1 px/min (18.3 minutes, 0.7 px to come) and 0.05 px/min (23 minutes), all DERIVED from the
law. That is the owner's choice: the time against how much the engine's alignment must absorb.

The footer's "Ends about" now adds the program's wait and sentinel time to the planes' time
(found on the rig: at 05:30 it said 05:30 with ten minutes of wait to come; after the fix, 05:41
at 05:32, VERIFIED on the live host). Separately, on the live host the pre-flight strip's first
blocker ("Name the new subject this stack starts, or choose an existing one") was drawn over the
last chips at 1440 px. It is now cut to whole words within the space left, with the whole sentence
on hover. Test `a_long_blocker_keeps_off_the_chips` fails without the cut (exit 101, VERIFIED) and
passes with it.

Every mode is capped by `max_wait_min` (20 min). The camera's time on comes from its smart plug
(the automatic path); without a plug it is counted from the connect, which is a lower bound,
and the UI says so ("counted from the connect"). With no clock at all the rule does not wait
(journal outcome `no_clock`). Start now (`skip_warm_up`) ends the wait by hand; the journal's
`camera_warm_up` event records the rule, the warmth at the start and end, the outcome
(`warm`, `waited`, `skipped`, `stopped`, `no_clock`) and the seconds waited.

**Shown in Capture** (desktop, `20161eeec`):

- Pre-flight's Rig strip has a camera chip whenever the host reports warmth: "Camera on 4 min:
  predicted drift 0.64 px/min; under 0.2 px/min after about 11 min on", and with a rule on, how
  long a stack would wait. Older hosts keep the plug-age chip.
- In flight, before the first plane: "Warming the camera · drift 0.64 px/min · until drift under
  0.2 px/min · 6:25 left", with a progress bar, and **Start now** in place of Pause.
- Rig settings: Camera warm-up Off / Drift / By hand, a stepper for the threshold (0.05 to 1
  px/min) or the minutes (2 to 45), and the law's words and source.

Screenshots (offscreen, `scripts/strehl-control.py screenshot --route capture
--capture-fixture plan+program` and `flight+warming`, VERIFIED by inspection) showed the chip,
the settings rows and the in-flight line as described, square and ruled like the rest of the
column.

**Does being on warm the camera, or only taking pictures?** The rig lane's answer (MEASURED, one
night, one run of each arm): being on is most of it. A camera only on, with the host's live view
running at 6.2 frames a second, warmed its sensor to within about 10 % of a capturing camera's
dark current and its focus crept the same (+14.4 against +13.1 units in 40 minutes); taking
pictures adds to the walk (8.4 against 5.0 px down) and slows it (6.3 against 2.0 minutes). So the
clock is the camera's time switched on (`WarmClock::PowerOn`), not its time capturing, and the
wait can be spent idle. **The focus creep does not settle within 40 minutes in either arm**, so
no warm-up removes it; it has to be measured (the sentinels) or modelled.

## 5.3: sentinel planes (V3)

The first and middle planes are taken again halfway through the stack, and the first, middle and
last at its end: five extra groups. Each is reached through the approach (as a retake is), taken
at the base exposure, and journalled under the plane's own number with tier `sentinel`, so the
stack never uses it as the plane and the checker skips it (`capture-follow.rs` counts and skips
sentinel lines). Journal `sentinel_intent`, `sentinel_focus`, `sentinel_complete` (or
`sentinel_abandoned`: a focus failure leaves the sentinel out and the run goes on).

The rig settings row shows the cost of the marked plan ("This plan: 5 groups, about 51 s").
**Capture-time cost (DERIVED):** five groups at the measured 5.65 s a four-shot plane plus the
approach moves, about 50 s a stack; a stack under six planes takes none.

**Default: off**, as the rig lane recommends ([rig.md](rig.md), MEASURED on the warm f/8 butterfly
stack): its re-shot first, middle and last planes moved about 1 px and 23 to 30 ppm, no more than
the lens's own scatter (a re-shoot 36 s after its plane read -18 ppm and 0.6 px), and the end
planes cannot measure focus. The owner asked for "default on if results show it's worth it";
they do not yet, so the option ships off. When it is used, the middle plane is the useful one,
mostly within about 20 minutes of switch-on.

## 5.2: best focus moves with the aperture (V5 + A29)

`crates/strehl-capture/src/focus_offset.rs` holds the measured offsets (survey 2 section 3.4,
the scarab, MEASURED 2026-12-05) as data, relative to f/5.6 (the lens wide open with the 2x TC):

| f-number | 5.6 | 6.3 | 7.1 | 8 | 11 | 16, 22 |
| --- | --- | --- | --- | --- | --- | --- |
| units | 0 | -5.5 | -7.5 | -11.5 | -13.6 | -13.6 (carried, not measured) |

f/8 is the middle of the measured -10 to -13. Between table rows the offset is interpolated
linearly in stops (log2 of the f-number); past the last measured row it is carried.

The desktop applies it (on by default, "Focus follows the aperture" in Rig settings; the setting
and an optional table of the owner's own, by hand, are in `capture-focus-offsets.json` beside
`capture.json`):

- **The plan.** A new aperture moves marked Start and End by the offset between the two apertures
  (f/5.6 to f/8: 37,100 to 37,089), said once the values are sent: "Start and End moved -12
  focus units: best focus moves as the lens stops down". Moves under half a unit are not made.
- **Guide frames** (the f/22 alignment sweeps before and after the stack) are sent to each
  plane's position plus the offset from the stack's aperture to theirs (f/5.6 to f/22: -13.6
  units). `guide.json` keeps the plane as `position` (what the engine compares with) and adds
  `lens_position`, `focus_offset_units` and `stack_f_number`.
- **Calibration.** A calibration measured at another aperture has its bounds taken moved by the
  offset ("Use the survey's bounds" and the calibrated start), and its stale line names the
  shift.

Tests: `the_marks_follow_best_focus_to_a_new_aperture`, `the_frames_follow_best_focus_to_their_aperture`,
and the workspace test of an aperture change now checks the focus command sent (VERIFIED,
`cargo test --locked -p strehl-ui`, 1664 passed, 0 failed; clippy `-p strehl-ui --all-targets
-D warnings` clean; `cargo fmt -p strehl-ui --check` clean).

**Measuring the offset at calibration: not built (ARGUED).** It needs a second through-focus
survey at another aperture (a calibration survey is about 30 to 70 s wide open; stopped down
the exposure doubles per stop and the curve widens, so a second survey costs at least as much
again), and the estimator is not validated: the rig lane's dry checks tonight found single-frame
focus readings scatter by about 1.6 units from the commanded positions and a parabola-based
first version read -6 to +25 units on the same frames. Calibration would also have to choose
which aperture to measure. The table plus the by-hand override covers the owner's lens now;
a measured offset per lens belongs with the Setup page (other cameras and lenses).

## The rig

`rig.lock` was held from 05:25:08 (the rig lane's handover) to 05:38:11. Scripts and records are in
[capture-pi/](capture-pi/): `deploy.py` (install with backup and automatic rollback),
`e2e.py` (found, up, reload, test, program, restore), `series.jsonl` and `e2e-results.json`.

1. **Found** (05:25): camera plug off, not connected, lamp off, managed power on, plan
   22275..23055 step 8 with the owner's highlight groups and error correction. The owner's state at
   03:00 (the rig lane's `found.json`: four-shot, f/5.6, 0.5 s, ISO 100, subject box 0.8) was the
   restore target.
2. **Deploy** (05:27): `python deploy.py install <arm64>`. Controller sha256
   `17c1b9ce9ada85c6a307a1b33058485f5ca11377f8f593617c539c4a09d3e723`, bridge
   `adfa3d529ab92e69a7107149e9000762fc4f38de1bc8a1b91c5c0d4da2d8e898` (unchanged), built from this
   lane's host code (2369444b6 plus the new defaults in this commit). Backup
   `/root/strehl-before-night-capture-1796650044`; rollback
   `python deploy.py rollback /root/strehl-before-night-capture-1796650044`.
3. **The new host on the rig** (VERIFIED): after the camera plug came on, the state carried
   `program` with the defaults (warm-up `rate`, 0.2 px/min, the new law; sentinels off: the Pi's
   saved schedule had no program, so it took the defaults), and `camera_warmth` from the plug
   (age 9 s, known, predicted 1.52 px/min, wait 814 s). The restart had forgotten the plan, as
   expected; `e2e.py reload` put it back. The subject sets the box to its outline's bounds, so the
   box is set after it.
4. **Run A** (single shots, no highlight groups, error correction off, lamp on): 8 planes from the
   start mark with sentinels on and a by-hand warm-up of the camera's age plus one minute. The host
   showed `starting.stage` "camera" with the target and seconds left for 59.9 s, then the approach;
   journal `camera_warm_up` outcome `waited`, 59.9 s. Then planes 1 to 4, sentinels of planes 1
   and 4 (middle), planes 5 to 8, and sentinels of planes 1, 4 and 8 (end): 13 groups, tiers
   `base` x 8 and `sentinel` x 5, one reapproach after the middle visit. Complete, "RAWs saved on PC
   with matching SHA-256". 111 s wall with the wait.
5. **Run B**: 3 planes, sentinels off, by-hand warm-up of the age plus five minutes. Start now
   (`skip_warm_up`) at 5.1 s; journal outcome `skipped`, waited 5.0 s; 3 planes, no sentinels.
6. **Desktop on the live host** (this lane's debug build, offscreen, a scratch copy of the Capture
   settings, deleted after): pre-flight showed the amber "Camera warming" chip and the rig step
   "camera until drift under 0.2 px/min".
7. Both test captures (697 MB and 159 MB) were deleted after their manifests were checked
   (`capture_kind` plan, started after the test began).
8. **Restore** (05:37): the owner's aperture, shutter, shots (four), highlight groups, marks,
   error correction and subject box; managed power on (it had reset to off on the restart;
   set again before the camera went off); lamp off; camera plug off; disconnected. Read back: plan,
   error correction, lamp, camera and managed power as found. The marks are now *set* at the same
   22275 and 23055 (found unset; the host has no command to unset them). The host's program is
   left at the shipped defaults (warm-up on, sentinels off). The butterfly was not touched; the
   thermostat was not touched.

## Left, and why

- **Warm-up by shooting.** Being on removes most of the walk; taking pictures adds about 3 px more
  with its own time constant, which no idle wait removes. A warm-up that shoots (frames taken and
  dropped) would warm the camera as a stack does. It needs a host path for frames that are not
  kept, and the owner's view on shutter wear. Not built.
- **Measuring the focus offset at calibration**: not built, for the reasons above.
- **The focus creep** (about 0.3 units a minute, not settled at 40 minutes in either arm) is the
  drift lane's subject. Neither the warm-up nor the sentinels' end visits measure it.
- **Sentinels' use.** Nothing consumes the sentinel groups yet; the checker skips them. The
  engine could read the middle visit's walk and scale when the option is on.
- **Install.** The desktop half (`20161eeec` and this commit) is not installed. The Pi runs this
  lane's controller, so a desktop older than `20161eeec` shows no warm-up and cannot Start now
  during the wait. Until the root installs the desktop, a stack started from the owner's installed
  desktop within 13.7 minutes of switch-on waits silently, with the reason only in the host's
  message.
