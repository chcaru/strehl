# Brief: lane `f3-focus` (plan rank 7: F3, red and blue at their own focus)

Read the contract in `../README.md` ("The contract for every lane") and `AGENTS.md` first. Base: main
`be54380fd` (candidate 7's code). Worktree `C:\strehl-scratch\impl\wt\f3-focus`, branch
`impl/f3-focus`. Record: `experiments/frontier-impl-2026-12-10/f3-focus.md`.

## The goal

At close focus the lens brings red and blue to focus at a different depth from green. The fold elects
planes on one focus measure, so red and blue are taken from planes where they are not at their sharpest.
Build F3: red and blue taken at their own focus, with the end rule, behind a switch that is off by
default, on the GPU fold and the CPU fold.

What the owner should see: sharper red and blue detail on neutral subjects at closest focus, a little on
the scarab, no colour fringes added at depth edges, the ground still pure black.

## What is known

- The plan: `docs/proposals/2026-12-image-quality-frontier.md`, row 7 of "The items, ranked", the F3
  section in "4. The fold", build-order step 5, and the open point in row 35 of section 14.4.
- The specification: `docs/proposals/2026-12-image-quality-frontier/fold.md` (F3) and `open-points.md`.
- Emulations only so far: the shift with an end rule returns 1.11 to 1.27 times the red amplitude on
  neutral crops and 1.03 to 1.06 on the scarab after the finish.
- F1 and F2 (the depth product, matched fusion) were stopped "not now" (`matched-fusion.md`). F3 was
  written to be accepted with F2. Here it goes under today's election. If F3 needs a part of F1 that is
  not in the tree, name the smallest part, build only that, and say so.
- The colour shift is a property of the lens state, to be measured from the stack at run time, not
  baked into a profile (AGENTS: fit geometry at runtime).

## Work

1. Read the specification and state in the record, before coding, how F3 works under the election and
   how the shift is measured per stack. If the specification cannot be met as written, say where and
   take the conservative reading.
2. Build it behind one switch. Off is byte-identical on at least one stack, GPU fold and CPU fold.
3. Controls before any headline: the flat-ROI control; a reversed shift (the wrong sign must make red
   worse); a wrong-plane arm; a planted depth edge to count fringes.
4. Acceptance on the standing stacks of the plan's section 7.2 (the close weevil and M1 at closest
   focus, the butterfly, the ladder scarab): per-channel detail by the cross-spectrum of independent
   halves at matched noise, fringe counts at depth edges, the ground's level.
5. Cost: the fold trace and rough wall times with the switch on and off, with the host load beside
   them. These are not rule 51 timings; those wait for the root's word and an idle machine.

## Hand back

- The record with the acceptance lines: passed, failed, not run.
- Three A/B pairs of native crops (at most 400 px, one display transform, origins recorded) where the
  owner can see red or blue detail change, and one at a depth edge. One line each saying what to look
  at. PNG files are git-ignored: `git add -f`.
- Whether you would make it a default, and what stands in the way.

## Limits particular to this lane

- Lean builds: `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, `CARGO_PROFILE_DEV_DEBUG=line-tables-only`,
  `CARGO_PROFILE_TEST_DEBUG=line-tables-only`.
- Nothing per site listed, sorted or uploaded per frame; no serial per-frame CPU stage on the thread
  that feeds the device (AGENTS, "Shipping performance").
- A GPU render of a full stack needs the GPU lock and at least 35 GB of free memory, checked first. A
  CPU-fold render of a full stack holds about 40 GB: run one only with 45 GB free, under the GPU lock,
  and use a small stack for CPU-fold identity checks where one will do.
- Never render against the product's default cache: use a scratch cache.
- Keep every frame and render you measure until the review has re-measured it (rule 55).
