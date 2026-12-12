# Brief: lane frame-blur (frames smeared by vibration, found and dealt with)

Written by the root on 2026-12-12. Software only. Round 1 is a measurement round and ends with a
hand-back for an independent review. No product behaviour is built in round 1.

## Why this lane exists

On the night of 2026-12-11 the rig captured four stacks of a second subject (a harlequin beetle,
f/8, 1 s and 3.2 s). A reviewer measured all 520 RAW frames (`reviews/restore-gear.md`, the fifth
pass, on `impl/review-gear` at 327727684):

- In three of the four stacks, 15 to 23 % of the frames are smeared along the image's y axis during
  their own exposure. Detail along x is unchanged. The first stack has none. The smear is as deep at
  1 s as at 3.2 s, so it is a vibration, not drift and not focus.
- The finished picture of a vibrating stack keeps 0.69 to 0.79 of the clean stack's fine detail.
  That is more than most items of this implementation round recover.
- Nothing in the product noticed. Error correction and the four-shot gate check where the members
  of a group lie, not whether they are sharp.
- The argued cause: each of those stacks began just after the previous stack's heating hold released
  and let the furnace run. Day 2 measured that the furnace costs most of a frame's mid-band detail
  and that its disturbance takes many minutes to die away (`rig-day2.md`, `hold-picture.md`); the
  hold's settle is 120 s.

So frames can be spoiled while every check says the capture is good. The owner's stacks may carry
such frames whenever something in the house shakes the stand.

## Read first

- `AGENTS.md` (the licence table before anything else; "Evidence and verification") and "The
  contract for every lane" in `experiments/frontier-impl-2026-12-10/README.md`.
- The reviewer's fifth pass and its scripts under `reviews/restore-gear/` (the per-frame measure is
  there; reuse it, do not rewrite it).
- `rig-night3.md` (the night's record), `rig-day2.md` and `hold-picture.md` (the furnace and the
  held stack against the furnace stack), and the earlier investigation of sway from RAW frames
  (search `docs/` and `experiments/` for it; it measured the stand's stillness and what live view
  reads).
- Read records at their newest versions: on `main` in the main checkout
  (`C:\dev\blog\death-of-software\projects\strehl`, read only), or with `git show` from the lane
  branches named above.

## Round 1: measure

1. **A detector that needs no reference picture.** A per-frame measure of one-axis smear, built on
   what a capture always has: the members of a group show the same scene at the same focus. State
   the measure. Judge it where the truth is known: the clean beetle stack against the three
   vibrating ones; day 2's held stack against its furnace stack; the dense stack; the standing
   stacks. Add planted smears of known length on clean frames, and say what the plant cannot show (a
   plant cannot validate its own calibration). Report: the threshold, the share of smeared frames
   caught, false alarms per thousand clean frames, the smallest smear caught in pixels, and the work
   per frame. Controls first: a plane where nothing is in focus, a glinty subject, a highlight
   frame. Name an input that fools it.
2. **What a smeared frame does to the picture today.** Follow one through the four-shot assembly and
   the fold. Then, with an experiment switch only, render the vibrating stacks with the flagged
   frames or groups left out (the group rebuilt from its sharp members, or the plane dropped) and
   compare with the clean stack of the same subject and exposure. How much of the lost detail comes
   back? Do the same for day 2's furnace stack against its held stack. Flat-ROI control first, and
   detail scored against a blind unsharp mask matched in noise, so that sharpening alone scores
   nothing.
3. **Capture side, as a design with its feasibility shown on the demo host.** Where the group checks
   would compute the measure, what a "smeared" verdict does (the existing retake of that group),
   what happens when the vibration lasts (a retake smeared again, the cap on retries), and what the
   owner is told. No frame is shot only to be thrown away: a retake replaces a frame that would
   spoil the stack; state the counts a vibrating stack would have cost.
4. **The cause.** Test the argued cause against the records: each frame's time against the hold's
   apply and release and the thermostat's readings; the share of smeared frames over the minutes of
   each stack; day 2's settle series. Then state, without building: what would keep a furnace from
   running between stacks that follow each other (the hold lingering, and whether an existing
   setting already allows it), and whether a settle could end on measured stillness rather than on
   a fixed time.
5. **A recommendation:** what to build first, the gain to expect in the picture, and what a rig
   session must prove (written as a request the root can pass on in three lines).

Pictures: native crops of at most 400 px, one display transform, lettered panels, origins recorded.
No timings. Experiment switches are not product switches, and with none set every master is
byte-identical to the base.

## Not in this lane

The rig. Any default. The heating hold's code (lane hold-state owns it). The restoration.

## Hand-back

Record `experiments/frontier-impl-2026-12-10/frame-blur.md` with its folder.
