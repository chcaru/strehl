# Brief: lane `expose-long` (plan rank 3: C1, C2, with the restoration on bright stacks)

Read the contract in `../README.md` ("The contract for every lane") and `AGENTS.md` first. Base: main
`be54380fd` (candidate 7's code). Worktree `C:\strehl-scratch\impl\wt\expose-long`, branch
`impl/expose-long`. Record: `experiments/frontier-impl-2026-12-10/expose-long.md`.

## The question

For the same capture time, does a longer exposure with a wider step (3.2 s, step 20) give the owner a
better finished picture than today's capture (1 s, step 9)? If it does, what stops the owner from
getting it today, and what is the smallest change that removes the obstacle?

This is the largest measured gain left in the plan and nobody has checked it independently.

## What is known (read these records; challenge them, do not repeat them)

- The plan: `docs/proposals/2026-12-image-quality-frontier.md`, row 3 of "The items, ranked", sections
  14.1 and 14.2; the specification `docs/proposals/2026-12-image-quality-frontier/capture.md`.
- `pair.md`: one equal-time pair on the scarab. Noise power 0.32 to 0.36 of the 1 s arm. Detail 0.89 to
  0.91 as shipped, 1.02 to 1.03 with restoration off. Not independently reviewed.
- `restore-bright.md`: the restoration refuses the 3.2 s stack for lack of unclipped evidence (mass 4.5
  against a threshold of 12), so the long arm comes out softer. Its round 2 is not reviewed.
- `restore-gear.md`: since then a stored, screened fit is used when a stack's own evidence is short
  (`STREHL_RESTORE_STORED_WHEN_SHORT`, on by default in candidate 7). Whether this now restores the
  3.2 s stacks is not known. Find out first: it may already close the gap.
- `step-gap.md`: step 20 holds thin structures within 3.4 %. Not independently reviewed.
- `rig-night3.md`: a second pair on a harlequin beetle (f/8, 1 s and 3.2 s). `frame-blur.md` and
  `reviews/frame-blur.md`: many frames of those nights are smeared along one axis by the furnace. A
  pair whose arms differ in smear says nothing about exposure. Say for each stack whether it was still.
- `c1.md` and section 14.1: C1 as built never lengthens the shutter at base ISO (candidates are capped
  at 1.02 times today's full exposure).

## Work, in this order

1. Build a release CLI from your base. Re-render both pairs with a scratch cache, seeded with a copy of
   the store of fits in the way `restore-gear.md` describes. Never render against the product's default
   cache. State for each stack whether the restoration ran and on which fit.
2. Measure the finished pictures by the plan's section 7.2: the flat-ROI control first, an input that
   makes each measure fail, noise at matched transfer, detail by the cross-spectrum of independent
   halves, bands B1 to B3 read below the diffraction cutoff. You are the independent reader of
   `pair.md` and `step-gap.md`: challenge the estimator, the reference, the arms and the null.
3. If the long arm is still softer, find the cause and fix it behind a switch that is off by default
   (off byte-identical). The restoration's evidence on bright stacks is the known suspect; the
   specification is `restoration.md`.
4. Highlights. The long exposure clips glints. Count what clips, say what the ladder's short rungs
   recover on these stacks and what is lost, with crops.
5. Movement. A 3.2 s frame is exposed to the stand's movement for longer. From the kept records, say
   whether the long arm loses more to smear, and what that means for the choice.
6. Say what the planner would need in order to choose the long exposure (section 14.1). A design in the
   record; build it only if it is small and stays behind its existing switch `plan.exposure`.

## Hand back

- The record, with a plain answer at the top: shoot 3.2 s step 20, yes, no, or when.
- Three A/B pairs of native crops (at most 400 px, one display transform, origins recorded): dark
  texture, lit fine texture, glints. One line each saying what to look at. PNG files are git-ignored:
  `git add -f`.
- If new captures are needed, list them exactly for a night session. You do not touch the rig.

## Limits particular to this lane

- Lean builds: `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, `CARGO_PROFILE_DEV_DEBUG=line-tables-only`,
  `CARGO_PROFILE_TEST_DEBUG=line-tables-only`.
- A GPU render of a full stack needs the GPU lock and at least 35 GB of free memory, checked first. A
  CPU-fold render of a full stack holds about 40 GB: run one only with 45 GB free, under the GPU lock,
  and use a small stack for CPU-fold identity checks where one will do.
- No performance timings. Report rough wall times with the host load beside them; they are not rule 51.
- Keep every frame you measure until the review has re-measured it (rule 55).
