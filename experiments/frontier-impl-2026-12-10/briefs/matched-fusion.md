# Lane matched-fusion: plan steps 3 and 4, first round (P1, F1, F2 on green)

Worktree `C:\strehl-scratch\impl\wt\matched-fusion`, branch `impl/matched-fusion`, from 696f7c774. The
contract in `../README.md` applies in full. Software only: no rig, no Pi, no owner's install. Kept
captures are read only; isolate alignment per arm.

## Why

The plan ranks matched fusion as the largest gain left in the finest detail: about half the election's
sensor-noise power above 0.30 cycles a pixel, measured from four directions, but in Python only. The
owner asked on 2026-12-11 what the next substantial image-quality step is. This is it, and this lane
finds out whether the engine delivers what the Python promised.

## Read first

- The plan, `docs/proposals/2026-12-image-quality-frontier.md`: section 4 (the fold), section 7 (build
  order, the common acceptance protocol, the speed budget), section 9 (what was refuted, so that it is
  not built again), section 13 and 14 (what the review and the implementation corrected).
- The specification, `docs/proposals/2026-12-image-quality-frontier/fold.md`: F1 and F2 in full, and
  `before-the-fold.md` for P1.
- The research records under `experiments/frontier-2026-12-10/` that F1 and F2 cite (`fusion.md` and
  its scripts). Reuse their measuring code where it is sound.
- `docs/research/SYNTHESIS.md` on the fold, and the engineering invariants in `AGENTS.md`: a regularised
  selector is still a selector; keep the noise-gated averaging requirement; never materialise an
  aligned-frame volume; one injected noise model.

## What to build, in this order

1. **P1, one level per plane.** The plan calls it free at render time and wanted under any fold that
   sums planes. Behind a switch, off byte-identical. The engine diagnostic patch the plan mentions may
   exist; find it before writing a new one.
2. **The cheapest arm of F2 first:** the softer exponent on the fine levels only, which the plan says
   the engine can already express. Measure it before building anything larger. If it gives most of the
   gain, say so plainly.
3. **F1, the depth product,** as the specification defines it (one definition shared by F2, F4 and
   F5), as far as F2 on green needs it.
4. **F2 on green,** behind a default-off switch, GPU fold and CPU fold alike.

## How to measure

- The dense stack captured on the rig on 2026-12-11 (151 planes, f/8, a quarter of the calibrated
  step; path in `C:\strehl-scratch\impl\wt\rig-day2\experiments\frontier-impl-2026-12-10\rig-day2.md`,
  read only), plus the standing stacks of the protocol. Decimate the dense stack to the product step
  for the product-like arm.
- The protocol of section 7.2 in full: off is today's master (8a3fde3a on the product stack, 3b5c42fe
  butterfly, 7b7dcaf4 scarab, both folds); controls first (flat ROI, a planted failing input, one
  causal placebo such as a wrong-plane arm); the audit's units; noise at matched transfer; native
  crops of at most 400 px with one display transform.
- State the direction in which each measure can be fooled. A matched filter blends planes at unrelated
  sub-pixel phases: show what that does to detail, not only to noise.
- Rule 51 timings cannot be run today (the machine is busy). State the extra work and leave the timing
  as owed. Nothing here becomes a default in this lane.

## What to hand in

Stop at the first of these and hand back: the cheapest arm measured (step 2), or four hours of work.
Then continue only on the root's word. Record `../matched-fusion.md` with evidence labels. Side-by-side
crops for the owner ("A" today, "B" the arm, letters in a corner, same places, native pixels). Hand
back in at most 200 words.
