# Lane restore-bright: restoration is refused on a well-exposed stack

Worktree `C:\strehl-scratch\impl\wt\restore-bright`, branch `impl/restore-bright`, from e74f4a401. The
contract in `../README.md` applies in full. Software only: no rig, no Pi, no owner's install. Kept
captures are read only; isolate alignment per arm.

## Why

The equal-time pair (`../pair.md`) is the plan's largest measured light gain: 3.2 s at step 20 carries
0.32 to 0.36 of the noise power of 1 s at step 9. But as shipped its detail is 0.89 to 0.91, because
the restoration was refused on every 3.2 s render ("near clipping": too few planned tiles clear of
clipping). With the restoration off on both arms the long arm is level or better (1.01 to 1.04). So
the longer exposure cannot be shown to the owner, or become a default, until a correctly exposed stack
gets its restoration.

## What to do

1. Reproduce the refusal on the pair's 3.2 s stacks (paths and commands in `../pair.md`).
2. Explain it with numbers: how many tiles are planned, how many are thrown out as near clipping, where
   they lie (body, glints, lit ground), what the test reads (one frame or the group, raw or developed,
   base rung or highlight rungs), and the threshold. Say whether the test is doing what it was written
   to do. The fix round of 2026-12-09 touched this gate; read its record before changing it.
3. Make the smallest correct change that lets a correctly exposed stack be restored: for example, plan
   from the tiles that are clear of clipping instead of refusing when the first plan has too few.
   A stack that truly clips its subject must still be handled safely: build that failing input first
   and show both the old and the new rule on it.
4. Put the change behind a default-off switch. Off is byte-identical: product stack master 8a3fde3a,
   butterfly 3b5c42fe, scarab 7b7dcaf4, GPU and CPU fold.
5. With the switch on: the pair measured exactly as `../pair.md` measured it (flat-ROI control first,
   same tiles, same bands); and the three standing stacks, saying where the switch changes them and
   why. Where restoration already ran, it should change nothing.
6. Pictures for the owner, who will look on a phone: three native crops of at most 400 px, at the same
   subject places on both arms, one display transform. For each crop one side-by-side PNG, "A" on the
   left (1 s arm as shipped) and "B" on the right (3.2 s arm with the switch on), the letters drawn in
   a corner, no other text. Also one small overview that marks the three places. Record origins and
   sizes. Choose the places before looking at the result: one fine-detail place, one dark place, one
   place with glints.

## Limits

- Rule 51 timings cannot be run today (the machine is busy). State the extra work the change does and
  leave the timing as owed.
- Take the GPU lock only while rendering (`C:\strehl-scratch\impl\locks`, tickets in `queue`).
- An independent reviewer will challenge the rule and the pictures; your checks do not close it.
- Record `../restore-bright.md` with evidence labels. Hand back in at most 200 words, with the paths of
  the side-by-side pictures.
