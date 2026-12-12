# Lane rig-day2: recover the rig, finish the on-rig acceptance, then capture what the next steps need

Worktree `C:\strehl-scratch\impl\wt\rig-day2`, branch `impl/rig-day2`, from e74f4a401. The contract in
`../README.md` applies. This lane is assigned the rig by the root for 2026-12-11, 10:30 to 18:00.

## Authority

The owner, 2026-12-11 about 10:00: "you'll have the rig/camera/light/pc/heater all to yourself until
probably 6pm or 7pm." On the camera: "yes -- never leave the camera on like that. i cycled the Pi. i
also turned off the camera's plug manually." Earlier: full permission to update what is installed on
the PC and the rig.

## Standing rules

- **Hard end 18:00.** By then: camera off at its plug, lamp off, thermostat on Heat at 21 °C, the
  host's settings as listed below, no hold left on the Pi. A dead-man script on the machine does this
  at 18:00 without an agent. It must be able to cut the camera's plug directly; the owner has approved
  that. If the permission system refuses a plug cut, tell the root at once and say exactly what was
  refused.
- **The camera is never left on idle or faulted.** Between blocks it is off. If it faults, cut its
  power first, then diagnose.
- Never kill the host while an exposure or a RAW download may be running.
- No shutter-wear features. Captures of mine go under `C:\strehl-scratch\impl\rig\caps\day2\`; the
  owner's library and corpora are read only. Keep C: above 120 GB free.
- Thermostat pairing data, keys and addresses are never printed, copied or committed.
- The desktop is driven by `scripts/strehl-control.py`, never by Computer Use.

## Part 1: recover and put the final build on

1. Read the state: the Pi (the owner cycled its power), the host's build and settings, the camera's
   plug (the owner switched it off by hand), the desktop and receiver.
2. Build the final payload from e74f4a401 the way the accept lane did (`../accept.md`): desktop and
   receiver, and the host for the Pi. Deploy the host with `tools/sony-control/deploy-pi.py` (it keeps
   a backup and can roll back). Install the desktop in place with a backup and the rollback script of
   last night (`../rig-night/desktop-rollback.ps1`).
3. Restore the host's settings: marks 55760 and 56780, step 8, error correction on (at most 2),
   managed power on, subject reference 22642.
4. Power the camera through managed power, confirm it connects and takes one frame, power it off.

## Part 2: the rest of the acceptance

Cases c2, c3, d3, d4, e, f, g and g2 of last night's checklist (`../rig-session2.md`). Case d2 again,
redesigned: kill the host while a hold is applied and the camera is idle; the holds must be released
by the watchdog, and the camera must work after the restart. Case e: first make the calibration's
sweep cover the subject (it was deeper than the sweep last night). If calibration still fails, that is
a finding: say so and stop part 2 there.

Then hand back to the root with one line per case and leave the camera off. If every case passes, the
build stays installed. If a case fails for a reason that is not the test's design, do not roll back on
your own: report, and the root decides.

## Part 3: data for the next image-quality steps (only after the root's go)

a. **How long the stand needs after the furnace stops.** A fixed-shutter series from before a furnace
   run to 30 minutes after it stops, twice, with the still control first. Output: the time to come
   back within 2 % of still. This sets the settle wait of a heating hold from evidence.
b. **The hold's worth in a finished picture.** Two stacks back to back at the calibrated settings: one
   while the furnace runs, one with the heater held off and the stand settled.
c. **A dense stack** for the gather and matched-fusion items: f/8, a quarter of the calibrated step,
   heater held off. State its size before taking it; ask the root if it exceeds 80 GB.

Record `../rig-day2.md` with evidence labels, written as you go. Hand back in at most 200 words.
