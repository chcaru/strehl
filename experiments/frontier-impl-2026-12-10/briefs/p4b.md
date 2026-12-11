# Lane p4b: P4 steps 3 to 5, the exact assembly of a four-shot group

Your item is P4 in `docs/proposals/2026-12-image-quality-frontier/before-the-fold.md`. Read it in full.
You build its specification steps 3 to 5: assembling a group from where its four shots actually landed,
behind `STREHL_PIXEL_SHIFT_ASSEMBLY = exact`. The default stays what it is today and off is
byte-identical, GPU fold and CPU fold.

Your branch `impl/p4b` starts at the head of `impl/p4a` (the group report, and member offsets measured
from the group's own frames) with `impl/p4-proto` merged in (the Python prototype and its review). Read,
in your worktree:

- `experiments/frontier-impl-2026-12-10/p4a.md`: the offsets measurement you consume and the per-group
  record you extend.
- `experiments/frontier-impl-2026-12-10/p4-proto.md` and `reviews/p4-proto.md`: the prototype that
  works, why the earlier one seemed to fail, and what the independent review established. Where the
  two disagree, the review wins.

## What the prototype and its review settled

- **The kernel.** A regulariser shaped like the image prior, not a flat one. `s2` between 0.01 and
  0.03: the error is the same across that range on scene, flat and steep spectra, and 0.03 is quieter.
  The specification's Wiener value (`s2 = 1`) softens to 0.94 and varies from group to group: do not
  use it. Support `R = 3.5`: at 2.5 the green noise is up to 40 % over the bound.
- **Noise.** The kernel's flat-tile noise matches its own prediction within 1 %. Carry that prediction
  into the injected noise model: an assembled plane's noise is the kernel's, not the nominal one's.
- **Positions.** One position per member per group holds inside the region the tiles covered (0.016 to
  0.056 photosite of range). A linear extrapolation reaches 0.06 to 0.17 photosite at the frame's
  corners, where there was no texture to check. So: take a position that may vary linearly across the
  field when the windows show that it does, and say in the report when it did.
- **Groups that landed where they should.** Assemble nominally only when every member is within 0.01
  photosite of nominal. At 0.03 the kernel and the nominal assembly differ by up to twice the sensor
  noise in green.
- **The pair score is a weak instrument.** Registration between two planes absorbs 90 to 96 % of a 0.1
  photosite error in one member, and matching plane sharpness hides most of a whole-photosite error.
  The planted control is the binding test; pair readings are a diagnostic.

## Fallbacks, all of them, each with a test

A failed measurement. A member measured with a large spread (the prototype's 0.05 gate refuses all
thirty groups of the still series, so derive the gate from the measurement's own error, do not copy
it). Two members nearly coincident, by the kernel's noise gain rather than by distance. A member more
than half a photosite off (a whole-photosite slip: reassign the lattice). Clipped samples: a clipped
value must not be spread into its neighbours. Motion inside the group that is not one shift: a guard
on the residual after assembly, by tile. Each falls back to what the engine does today for that group
(`refused` or `measured`, whichever is set), and the group report says which and why.

## The bars

1. **The plant.** A group built from one frame at known offsets is assembled with the numbers in the
   prototype's record, stated against the plant's floor of 0.92. Controls that must fail it: one
   member's position wrong by 0.1 photosite; two members swapped; the flat prior.
2. **Agreement with the prototype** on the still series (`C:\strehl-scratch\frontier\caps\stack-1796906514061-8919`,
   read only): the kernel weights and the assembled planes, within a tolerance you state, not only the
   pair readings.
3. **Noise** in flat tiles within 1 % of the kernel's prediction, and the worst case over the series
   stated.
4. **Continuity** at the 0.01 photosite threshold: kernel and nominal assembly agree to under a tenth
   of the sensor noise.
5. **GPU fold and CPU fold agree** with the switch on, to the tolerance the two folds agree at today.
6. **P4's own acceptance lines** on the kept stacks (`C:\strehl-scratch\frontier\caps`, and today's in
   `C:\strehl-scratch\impl\rig\caps`; each has a `captures.json`): what the gate now does with each
   group of the 1 s dense stack and of the product stacks, and what a master gains, measured with the
   flat-ROI controls first and native crops under one display transform.

## How it must be built (rule 51)

The kernel depends on the group's member offsets and the colour phase, not on the site: a small table
for each group, computed once on the decoder threads. Nothing listed, sorted or uploaded per site per
frame; no serial stage on the thread that feeds the device; the device does the per-pixel work where
the fold already runs there. Switched off, nothing is computed. No timings: the `accept` lane takes
them.

Compile with `--no-run` first and hold the GPU lock only while a render or a GPU test is actually
running; release it between runs. Disk is tight: set `CARGO_INCREMENTAL=0`,
`CARGO_PROFILE_DEV_DEBUG=line-tables-only` and `CARGO_PROFILE_TEST_DEBUG=line-tables-only` besides
`CARGO_BUILD_JOBS=8`.

Not yours: the `assemble` value of `STREHL_FILLED_SITES` (lane `p6`'s site map treated as missing sites
in this assembly). Leave a clean place for it and describe it in your record.

If the item cannot be finished, the order of value is: the kernel in `strehl-core` with bars 1 to 4 on
the CPU; the CPU fold; the GPU fold; bar 6. Stop at a state that builds and passes tests and say exactly
what is left.
