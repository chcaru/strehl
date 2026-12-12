# Brief: rig session 3 (the hold fix checked; what smears the frames)

Written by the root on 2026-12-12. Not dispatched until the owner gives the rig. Parts 1 and 2 need
no still house. Part 3 needs a still house (after about 02:30, or when the owner says so). The root
names at dispatch which parts run and which build is installed.

## Why

1. Night 3 found a defect in the hold code that is installed: a leftover hold notice blocked every
   later hold for ninety minutes. Lane hold-state fixed it; its reviewer passed it after four rounds
   (`reviews/hold-state.md`). It has never run on the rig.
2. Night 3's second-subject stacks carry frames smeared along the image's y axis: none in the first
   stack, 15 to 23 % in the next three, short independent events, 3 to 5 px deep, at a steady rate
   for 26 minutes. A smeared stack's picture keeps 0.69 to 0.79 of the clean one's fine detail. The
   records cannot name the cause (`frame-blur.md`, rounds 1 and 2; its review is in
   `reviews/frame-blur.md` when written). Only the rig can.

## Part 0: safety (in force for the whole session)

Everything in Part 0 of `briefs/rig-night3.md` holds, word for word. In short:

- A dead-man restore runs before anything is powered and can cut the camera's plug. The camera is
  never left on: off at every exit, on every failure path, and between parts if a wait is longer
  than five minutes. Lamp off when done. Thermostat as found (Heat, 21 °C), read back.
- The owner's settings, lens memory, `capture.json` and `holds.json` are saved first and put back
  byte-equal. Any test instance gets a scratch `--capture-settings`.
- Wait in the foreground with a polling script (timeout under ten minutes, called again). Never end
  the turn while the rig is powered.
- Captures go to `C:\strehl-scratch\impl\rig\caps\day3\`, never to the owner's library. Keep C:
  above 120 GB free (see Part 3 on deleting scored blocks).
- Stop only what the session started. The owner's receiver is restarted only for the install.

## Part 1: install

The build the root names at dispatch. For candidate 3: Pi host from
`C:\strehl-scratch\impl\integration\c3\pi\` (hash `2636d0d3`; the bridge is unchanged), desktop from
`C:\strehl-scratch\impl\integration\c3\package\` (`desktop-5f7425b3e16f974a`). Keep the rollbacks.
Smoke: the host answers, the desktop shows the version, one plane captured and received.

## Part 2: the hold fix (any hour, about 25 minutes)

Read the thermostat after every step and write it down.

1. **Night 3's defect.** Make the state that failed (a hold whose release has not settled, then a
   search that asks for its standing hold). The new hold must take. Write down the notice shown and
   what Dismiss and Retry do.
2. **A desktop lost mid-stack.** Close the test desktop during a held stack. The heater must come
   back within the rule's time, or at the next desktop start; the camera must not stay on. Then
   start again: no refusal.
3. **A hold over a hold.** Start stack B while stack A's release is unsettled. The heater's state at
   each step must be the rule's, and at the end the owner's (Heat, 21 °C).
4. **Night 3's skipped item.** A long stack with the PC loaded: error correction stays on, a late
   check retakes its own plane, and the seam at a late retake is clean in the picture.

A failure in 1 to 3 ends Part 2: roll back to the installed build and report.

## Part 3: what smears the frames (still house, about 30 minutes)

The instrument is lane frame-blur's detector (`impl/frame-blur`, its scripts and thresholds
unchanged). Score each block as soon as it is captured, before the next one.

Set-up: the beetle as on night 3 (its calibration of that night is saved at
`C:\strehl-scratch\impl\rig-night3\lens-memory-after-calibration.json`; focus 62 739, f/8, ISO 100,
1 s, four-shot), one focus position, 24 groups per block, the hold on throughout unless a block says
otherwise. If the owner has changed the subject, use what is on the stage and say so.

- **A, baseline.** PC idle (the root sets the quiet flag; no lane works), furnace held off.
- **B, PC load.** A render loop on the CPU and the GPU, started and stopped by the session.
- **A2, baseline again**, straight after B.
- **C, furnace.** Running, then the first minutes after it stops, as on day 2.
- **D, lamp and stage warm.** Baseline after the lamp has been on for the whole session.
- **E, baseline at the end**, at whatever age the camera then has.

Rules for the result: a block with more than 20 % of frames smeared near the sensor's y, with A
under 3 %, names its cause; repeat it once (on, off, on) to confirm. If A is smeared, the cause is
in the room or the rig at rest: then vary what can be varied without the owner (live view between
frames off, a longer delay before each exposure, the lamp's plug) one at a time. If nothing is
smeared anywhere, say so: then night 3's cause was absent, and the record of what differs today
(the hour, the weather, what ran in the house) is the result.

Also record per block: the share smeared, the direction, the depth in pixels, whether the smear is
the same over the whole frame, and whether the stage or background smears with the subject.

Disk: after a block is scored, keep its table and at most four crops, and delete its frames, except
one clean block and the most smeared block.

Needs the owner's hands, so only if the owner is present: the beetle swapped for the calibration
slide, to tell the specimen's own movement from the stand's.

## Part 4: restore and read back

As night 3's Part 4: plugs off, thermostat Heat 21 °C, no hold or alert left, settings and lens
memory byte-equal, timed restore stopped, only the owner's receiver running. Write the read-back
into the record with its time.

## Hand-back

Record `experiments/frontier-impl-2026-12-10/rig-day3.md`. Report to the root in at most 200 words:
what was installed, each Part 2 item pass or fail, the table of Part 3's blocks and the cause if
named, the read-back.
