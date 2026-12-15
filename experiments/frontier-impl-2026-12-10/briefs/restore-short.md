# Lane restore-short: short stacks that come out unrestored

Allocated by the root on 2026-12-14. Read the contract in [the README](../README.md) ("The contract for
every lane") first; it binds this lane.

## The defect, already shown

A picture the restoration skips is visibly softer than one it restores. Three reviewed records show the
installed build (candidate 10) skipping it on short stacks, with nothing said to the owner:

- Rig night 5's D1, D3 and the product-path D1: 8 planes over half the subject's span. Their logs say no
  tile planned, or the depth map failed ([reviews/expose-long.md](../reviews/expose-long.md), the night 5
  pass; [reviews/screen-rest.md](../reviews/screen-rest.md), the entry on the refusal near clipping).
- A window of the owner's weevil stack thinned to 11 planes lost its restoration entirely
  ([reviews/step-thin.md](../reviews/step-thin.md)); the reviewer estimates about 18 planes are needed for
  the 8 tiles the fit wants.

The owner's stacks today are long, so they are not hit. But the measured step (`plan.step`, reviewed, off,
waiting for a rig night) plans stacks with fewer planes, down to a floor of 20, and the stored-fit rule
that was built for short stacks (`STREHL_RESTORE_STORED_WHEN_SHORT`, on by default) did not save these.

## Questions

1. For each failing case, exactly why the restoration was skipped, in the planner's own terms: which
   stage refused (tile planning, the depth map, the fit, the stored-fit rule), on what numbers, and why
   the stored-fit rule did not apply. Reproduce each from a fresh render and its log.
2. Where the line is: on the owner's own stacks, thinned or windowed as the step lane did, how many
   planes, and what else, does the restoration need before it works. Is the floor of 20 base planes the
   measured-step planner uses safe, and for which subjects is it not?
3. Whether an older build restored these (the build of 2026-12-09 restored a stack that the four-shot
   default later lost; see [restore-plan.md](../restore-plan.md)). If it did, this is a regression and a
   fix may be on by default with an off value. If it never did, a fix goes behind a switch that is off.
4. What the owner is told today when the restoration is skipped, and where.

## What to build

- First, the truth: when the restoration is skipped, the render's report says so in one plain line with
  the reason, where the owner already reads a stack's checks. No pixel changes. Say whether that line
  can ship on by default (it changes no picture).
- Then the cure the evidence supports, smallest first: a stored fit used when the stack's own tiles are
  too few (the nearest screened fit in focus, with the screen stated), or a fit from fewer tiles made
  safe. A short stack's restored picture must agree with its long sibling's: the weevil window against
  the whole weevil stack, night 5's D arms against its restored A arm of the same subject, with no ring
  beside edges or glints. The owner prefers today's restoration strength: match it, do not exceed it.
- Off (or, for a regression fix, the off value) is byte-identical to candidate 10 on the smoke masters
  (`dbbd6f27` default, `8a3fde3a` witness), E1 `dcc1f031` and B7 `58876af3`.

## Captures and tools

Kept and read-only: night 5's A1, D1, D3 and product D1 in `C:\strehl-scratch\impl\rig\caps\night5\`
(the manifest is in [rig-night5.md](../rig-night5.md)); the pair stack B7 and night 3's n1 under
`C:\strehl-scratch\impl\rig\caps\`; the owner's stacks in `D:\StrehlCaptures` (never written to, never
linked into; copy only the frames an arm needs, one stack at a time). Use a fresh scratch copy of the
owner's store for every render and never the product's cache: the store holds the owner's fits, and this
lane is about what is in it.

Base your branch on main. Lean cargo settings, never `-q`, exit codes before filters; `locks\gpu.lock`
and 35 GB of memory before a GPU render of a full stack; no CPU-fold render of a full product stack;
nothing started while `locks\quiet.flag` exists; no timings (the root schedules those); scratch at most
20 GB under `C:\strehl-scratch\impl\restore-short\`. Crops at most 400 px, native, one display transform.

## Wanted

`experiments/frontier-impl-2026-12-10/restore-short.md`: the cause per case, the line, the regression
answer, what was built behind which switch, the short-against-long comparisons with crops, and what is
left. Commit with `git add -- <paths>` and `git commit -F <file> -- <paths>`; do not push.

Reply to the root in at most 250 words, leading with the cause and what the owner would see change.
