# Rig day 7: the lamp's first minutes and the Start's ring-down

Allocated on 2026-12-15 as `frontier-impl-rig-day7-2026-12-15`. The owner's word, 2026-12-15: "I'm at
work, so you can go ahead with any rig use as you normally would at night." The subject is the beetle as
loaded. Nothing on the stage is moved.

Read `rig-handover.md` first and in full. It is the procedure, the safety order and the traps. This brief
says only what to shoot and why.

## Why

Two things were found and not explained (`reviews/night6-analysis.md`, reviewed):

- **The lamp.** On night 6 the lamp was first lit 7 minutes after the furnace stopped. The two soft blocks
  ran with the lamp on for 0.3 to 3 minutes; the first still block ran at 4 to 5 minutes. Night 5's A1 read
  1.4 % low in its first minutes too. So the lamp's first minutes may soften frames, or it may be the camera's
  first minutes, or only the furnace. Unshown.
- **The Start.** On night 5 the first group of an ordinary product Start rang for a few seconds: member 1 read
  0.959 and member 2 0.983 against the retake at the same focus, members 3 and 4 were still, and the direction
  was the stand's own mode (103 to 107 degrees). The furnace had been off for 15 minutes. Cause unknown.

Both decide whether the first planes of every capture are as sharp as the rest.

## Session 1: the lamp (one hold)

Before the first frame the furnace must have been idle for at least 20 minutes (read the thermostat; take the
hold; wait if needed, inside the cap). The lamp has been off since 03:06, so it starts cold.

Fixed focus 62 739, 1 s, blocks of 8 four-shot groups, as on night 6. The smear checker on.

- **L1, lamp cold and camera cold.** Power the camera and light the lamp as a capture does. Blocks starting as
  soon as possible, then about 2, 4, 6, 8, 10 and 14 minutes after the lamp is lit. Record the instant the
  lamp is lit and the instant the camera is powered, from the host's log.
- **L2, lamp re-lit and camera warm.** Lamp off for 12 minutes with the camera left on (the dead-man armed).
  Then lamp on, and blocks at about 0, 2, 4 and 6 minutes. Still frames here after soft ones in L1 point at
  the camera's first minutes; soft frames again point at the lamp.
- **L3, camera cold and lamp warm, if the cap allows.** Camera off for 12 minutes with the lamp left on, then
  camera on, and blocks at about 0, 2 and 4 minutes.

The last block of L1 is the still null for the session. If it is not still by night 6's measure (P3 to P5),
say so: the day may not be as quiet as the night, and that is a finding too.

## Session 2: the Start (a second hold if the cap needs it; restore between)

A product Start as the owner makes one, each a 16-plane stack so that the report is on by default, the
checker's journal kept. Compare each first group with its own later groups and with a retake of the first
plane at the end.

- **S1, from rest.** Everything off, then Start. The product powers the camera and the lamp and takes its
  hold.
- **S2, warm.** The same Start as soon as S1 has ended.
- **S3, camera idle.** The camera left powered and idle for 15 minutes, as a settle leaves it, then Start.
- **S4 and S5, to separate the cause,** chosen from what S1 to S3 show. Candidates: the lamp already lit and
  warm before the Start; a standing hold already taken, so that no hold action falls at the Start; a small
  focus move by hand just before the Start; a first exposure that is not the first plane.

For every Start, line up from the host's log the times of each event (hold actions, the lamp's plug, the
camera's wake, the first focus move, the first exposure) against the checker's member scores.

## Limits

- The hand-over's safety order in full. The camera is never left on beyond a session: the dead-man is armed
  before the camera is powered and can cut its plug; the restore is a script on the machine. Lamp off at the
  end. Hold released and the heater back to as found, read from the thermostat itself. Read the indoor
  temperature at each hold; do not let the house cool past what the cap allows.
- Every frame kept, under `C:\strehl-scratch\impl\rig\caps\day7\`, listed with sizes. About 40 GB at most;
  C: must stay above 100 GB.
- No install, no Pi change, nothing of the owner's changed; the owner's desktop is not opened. Print no
  secret and none of the hold's commands.
- If anything faults, restore first, then report. If a tool or permission refuses a step, do not work round
  it: report it.
- No conclusions: a first look may be given, marked unreviewed. An analysis and its independent review
  follow.

## Hand-back

Restore evidence first (camera off, lamp off, hold released, heater as found, with times and how each was
read). Then what was shot (arm, times against the lamp and camera events, plane counts, folder, size), the
first look, and anything that went wrong. Record `experiments/frontier-impl-2026-12-10/rig-day7.md`,
committed with `git commit -F <msg> -- <paths>`.
