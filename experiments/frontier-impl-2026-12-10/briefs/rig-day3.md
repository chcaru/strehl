# Brief: rig session 3 (the hold fix checked; what smears the frames)

Written by the root on 2026-12-12. Not dispatched until the owner gives the rig. Parts 1 and 2 need
no still house. Part 3 needs a still house (after about 02:30, or when the owner says so). The root
names at dispatch which parts run and which build is installed.

## Why

1. Night 3 found a defect in the hold code that is installed: a leftover hold notice blocked every
   later hold for ninety minutes. Lane hold-state fixed it; its reviewer passed it after four rounds
   (`reviews/hold-state.md`). It has never run on the rig.
2. Night 3's second-subject stacks are smeared along the image's y axis. The first stack is still.
   Against it, 358 of the 392 frames of the next three stacks are below the still range: a
   continuous vibration whose strength wanders, at 93 to 95 degrees, the same over the whole frame,
   as deep at 1 s as at 3.2 s (`reviews/frame-blur.md` on `impl/review-blur`; it corrects
   `frame-blur.md`, which read the worst 15 to 23 % as separate events). A smeared stack's picture
   keeps 0.69 to 0.79 of the still one's fine detail. Leaving frames out or retaking single frames
   would gain nothing, since every frame is soft. The records cannot name the cause, and cannot
   tell the stand from the pinned specimen. Only the rig can.
   The furnace is a candidate with thin support (`frame-blur.md`, rounds 3 and 4, and the review's
   second pass): the beetle's calibration survey and stacks 2 to 4 were shaken within 11 minutes of
   a furnace call, and stack 1, the only one that found the furnace idle for 16 minutes, was the
   least shaken. That is one still window against four shaken ones, about 1 in 5 by chance, and
   the furnace's times are inferred from the hold's set-point changes: the thermostat was not read
   during any hold or stack. Day 2's scarab stayed below its still floor for up to 30 minutes
   after a run, so a slow recovery is not special to the beetle. This session must read the
   thermostat (state and set-point) every 30 seconds throughout, and write it down with times.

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

The instrument is the reviewer's absolute measure (`impl/review-blur`, the scripts under
`reviews/frame-blur/`, unchanged): each frame's detail along y over its detail along x, against a
still reference of the same scene. The references are block A of this session and night 3's still
stack (`stack-1797077710177-12054`, the plane nearest the focus used), if the beetle has not been
touched. Lane frame-blur's in-group detector is a second column only: it cannot see a smear that
all members share. Its share of flagged members per block is a third column (round 4: 0.34 to 0.50
on shaken stacks, at most 0.028 on still ones). Score each block as soon as it is captured, before
the next one.

Before and after every block, run the lane's live-view recorder for 20 seconds
(`frame-blur/scripts/stillness_recorder.py live --url <host> --key-file <file> --seconds 20
--save <dir>` on `impl/frame-blur`; it has only run against a mock host, so check its first reading
by eye). The question it answers: can live view tell still from shaken before a RAW is shot?

Set-up: the beetle as on night 3 (its calibration of that night is saved at
`C:\strehl-scratch\impl\rig-night3\lens-memory-after-calibration.json`; focus 62 739, f/8, ISO 100,
1 s, four-shot), one focus position, 24 groups per block, the hold on throughout unless a block says
otherwise. If the owner has changed the subject, use what is on the stage and say so.

- **A, baseline.** PC idle (the root sets the quiet flag; no lane works), furnace held off.
- **R, something rigid.** By focus alone, if the stage or the mount under the specimen can be
  brought into focus within the lens's travel: the same baseline on that surface. If the beetle
  smears and the rigid surface does not, the specimen is rocking on its pin; if both smear, it is
  the stand or the camera. If no rigid surface can be reached, say so (see the last paragraph).
- **B, PC load.** A render loop on the CPU and the GPU, started and stopped by the session. The
  review would drop this block. It stays because it costs three minutes, the logs for part of
  night 3's window are lost, and lanes work on this PC during every rig session.
- **A2, baseline again**, straight after B.
- **C, furnace: the decay series.** This is the block that matters most. Let the furnace run as on
  day 2, then hold it off and shoot short blocks of 8 groups every two minutes for 20 minutes,
  the beetle and the rigid surface in turn. The result is two curves against minutes since the
  burner stopped. Note when the fan stops, if it can be told.
- **D, lamp and stage warm.** Baseline after the lamp has been on for the whole session.
- **E, baseline at the end**, at whatever age the camera then has.

Rules for the result: every block is scored against A and against night 3's still stack, in
absolute terms. A block whose frames fall below the still range while A's do not names its cause;
repeat it once (on, off, on) to confirm. If A is already below night 3's still stack, the cause is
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
