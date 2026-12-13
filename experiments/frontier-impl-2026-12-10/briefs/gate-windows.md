# Lane gate-windows: should the default four-shot gate read its offsets from the windows estimator?

Worktree `C:\strehl-scratch\impl\wt\gate-windows`, branch `impl/gate-windows`, from e74f4a401. The
contract in `../README.md` applies in full. Software only: no rig, no Pi, no owner's install. Kept
captures are read only; isolate alignment per arm.

## Why

Lanes p4a and p4b showed that today's witness reads a group's offsets 1.28 to 1.32 times too high, by
a factor that depends on content, and that the engine refuses good groups for that alone: 15 to 36 of
52 groups on product stacks and 107 of 121 on a 1 s stack were folded as one shot or rebuilt. The
windows estimator is within 0.016 photosite. It is built (`STREHL_PIXEL_SHIFT_OFFSETS=windows`) and
off. The exact assembly stays off for other reasons. This lane asks only about the default assembly:
what does the picture gain, and what does it risk, if the default gate reads the windows estimator?

## What to measure

Default assembly throughout, witness against windows, GPU fold and CPU fold.

1. **Counts.** On the product stack, the butterfly, the ladder scarab and the pair's two stacks: groups
   assembled, rebuilt and folded as one shot under each estimator, and which groups change fate.
2. **Is the new verdict right?** The planted control first: a member shifted by 0.3, 0.5 and 1
   photosite must still be refused. Then, for the real groups that change fate, the residual each one
   leaves after assembly, against groups both estimators accept.
3. **What the picture gains.** In the audit's units (256 px tiles; bands 0.06 to 0.15, 0.15 to 0.30,
   0.30 to 0.50 cycles a pixel; noise at matched transfer): noise and detail where groups change fate,
   flat-ROI control first. Colour: the red fringe that rebuilt groups leave.
4. **What it risks.** Find the worst group that windows accepts and the witness refuses, and show its
   picture. State the direction in which each measure can be fooled.
5. **Pictures for the owner**, who will look on a phone: three native crops of at most 400 px where
   the difference is largest, places fixed from the counts before looking. For each crop one
   side-by-side PNG, "A" on the left (witness, today) and "B" on the right (windows), the letters drawn
   in a corner, no other text. One small overview that marks the places.
6. **Cost.** The extra work per group, and wall time for orientation only (the machine is busy, so a
   rule 51 timing is owed, not done).

## What to hand in

A recommendation: default or not, with what would change it, for an independent reviewer. No default
is changed in this lane.

- Take the GPU lock only while rendering (`C:\strehl-scratch\impl\locks`, tickets in `queue`).
- Record `../gate-windows.md` with evidence labels. Hand back in at most 200 words, with the paths of
  the side-by-side pictures.
