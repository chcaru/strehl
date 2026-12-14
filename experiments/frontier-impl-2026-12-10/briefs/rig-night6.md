# Lane rig-night6: the settle probe and the step pair

Allocated by the root on 2026-12-14. This session runs only on the owner's word, which the root's
dispatch message quotes. The contract in [the README](../README.md) binds it, and so do the standing rules
of [rig-night5.md](rig-night5.md): the camera is never left on; the timed restore that can cut the
camera's plug is armed before the first power-on and stays armed; every failure path ends with camera
off, lamp off, the heater as found (Heat 21 °C), no hold standing and no alert; the hold's commands, the
pairing file and every key stay unprinted; the owner's desktop is closed and its receiver restarted only
as an install needs; no photograph of the owner's library is opened. Be done with the house heating by
05:00.

## Install

Only if the root's message names a candidate. Then by candidate 10's steps
([rig-night5.md](../rig-night5.md)), keeping the installed build as the rollback; first connect, one
smoke plane received and deleted by id. If it fails, roll back, restore and stop.

## Before anything is shot

- Set the camera to ISO 100 and confirm it by reading it back. The calibration plans at whatever ISO the
  camera holds (a lane left ISO 800 on day 3 and its plans were read as the product's).
- Note every setting you change, on the camera and in the desktop, and put each back as found at the end.
  `plan.step` may be switched on to read the planner's step and must be off again at the end.
- The lamp check of the capture list.
- Tell the root at once if the subject on the stage is not the one its message names. A scarab's
  calibrated base is about 2 s, the harlequin beetle's about 8 s.

## Part 1: the settle probe (about 25 minutes)

The question: after the furnace stops, how long until frames are still. Two nights say soft up to about
9 minutes and still from about 11, on three blocks; the hold's settle stays at 15 minutes until this
probe is read. The design is the frame-blur lane's (round 14 of its record, on `impl/frame-blur`:
`git show impl/frame-blur:experiments/frontier-impl-2026-12-10/frame-blur.md`), with its review's notes
(`impl/review-blur`, tenth pass).

- Force the furnace on for about 5 minutes, as on night 5. From the moment it stops, shoot short blocks of
  8 four-shot groups starting at about 7, 9, 11, 13 and 15 minutes, at one focus position, same exposure.
- The furnace must stay off through the blocks. Use the heating hold for that if blocks can be shot while
  a hold settles; if they cannot, shoot them with no hold and discard any block during which the
  thermostat's log shows the furnace running. Do not change the hold's definition or its settle.
- Log the thermostat through the whole probe. Record the time of the furnace's stop to the second, and of
  the blower's stop if the log tells them apart.
- Replay each block with `STREHL_FOLLOW_SMEAR=on` and keep the lines.

## Part 2: the step pair (up to 75 minutes under one standing hold)

Amended on 2026-12-14 after two reviews (`reviews/restore-short.md`, `reviews/restore-short-2.md` and
the later passes of `reviews/step-thin.md`). Part 2 runs only if the root's dispatch names it, and only
on a subject staged as the owner stages one:

- Start to End must span at least 20 measured widths, and run past the subject at each end by the larger
  of 3 coarse steps and 1.5 widths. Night 5's arms were slabs about 6 widths deep inside the beetle; a
  stack that shallow loses the restoration at a coarser step whatever the planner does, and shooting
  one again shows nothing new. If the subject on the stage cannot give 20 widths (the harlequin at
  closest focus has too little lens travel left), do part 1 only and say so.
- The coarse step C is the one the planner plans with `plan.step` on in the build the root names. If
  that build is not installed, C = floor(0.559 W), not 0.6 W: the engine's own focus curve is narrower
  than the estimator's tile fits.
- The record must give, for F1, C1 and the product Start, the usable tiles the engine counted for the
  restoration (at least twice the 8 it needs is the pass mark) and the line the render printed.

The capture list is the step reviewer's, section "Capture list for rig night 6" of
`reviews/step-thin.md` (`impl/review-step` 27ff30392, and on main once merged). Follow it for the subject
on the stage. In short: Calibrate, read the measured width W and its band, compute the coarse step
C = floor(0.6 W) (if only a step is shown with `plan.step` on, W = (step + 0.5) / 0.45); then F1 at the
owner's step, C1 at step C with highlight groups on every plane, F2 repeating F1, and last one ordinary
product Start at step C, which takes the stand over and releases it at its end. The arms before it are
survey-kind runs on the same bounds, as on night 5, every frame kept, with a manifest row per group (arm,
plane, exposure, base or highlight group). Its drop order and minimum are in the list.

If part 1 used the hold, release it and start part 2 on a fresh stand with its full settle, unless the
list's first capture can begin exactly as the first stand's settle ends.

## Where and how much

Captures in `C:\strehl-scratch\impl\rig\caps\night6\`, every frame kept. C: has about 140 GB free; stop
capturing below 110 GB and say what was not shot.

## Wanted

`experiments/frontier-impl-2026-12-10/rig-night6.md` on the rig lane's branch: what was installed; the
camera's ISO read back; the calibration's readout (base, step, W and its band, C); each block and arm
with its stack folder, times and the furnace's state; the smear lines; the manifest; the read-back at the
end (plugs, camera, lamp, thermostat, hold, alert, the settings put back). Commit with
`git commit -F <file> -- <paths>`; do not push.

Reply to the root in at most 200 words.
