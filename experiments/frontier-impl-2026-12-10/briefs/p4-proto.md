# Lane p4-proto: why the exact-assembly prototype fails on some real groups

Python and analysis only: no Rust, no GPU. Read:

- `docs/proposals/2026-12-image-quality-frontier/before-the-fold.md`, item "### P4." (mechanism, evidence items 5 to 8, specification
  steps 3 and 8).
- `experiments/frontier-2026-12-10/exact-assembly.md` (what was run and how it reads) and
  `experiments/frontier-2026-12-10/exposure.md` section 5.
- The scripts: `experiments/frontier-2026-12-10/rig/exactassembly.py` (the prototype; written by one
  agent, run once by another, unattended; its real-data path is not debugged), `rig/memberstack.py`,
  `rig/memberbound.py`; results `rig/results-exact-plant.json`, `rig/results-exact-assembly.json`,
  `rig/results-exact-run.log`, `rig/results-memberstack-stillD.json`; tiles in
  `experiments/frontier-2026-12-10/fusion/results/member-tiles.json`.

The question (P4's specification step 8, to be answered before any engine work). An exact assembly of a
four-shot group from its members' measured positions passes on planted data: no excess, an error of a
millionth of the signal. On the thirty real groups of one still scene it reads as predicted on the 19
pairs whose groups both have their worst member 0.25 to 0.5 photosite off (1.04 to 1.13 times sensor
noise in green against 1.06 to 1.24 for a nominal assembly). On the other pairs both arms that use the
member positions (the exact arm and a first-order emulation) read tens of times the noise where the
nominal arm reads 1.1 to 2.7. Why?

Data: the thirty 3.2 s groups are kept, read only, at `C:\strehl-scratch\frontier\caps\stack-1796906514061-8919` (a
furnace started after group 9; groups 0 to 9 also follow a long focus move and are still settling).

Hypotheses to test, none of them a conclusion: the per-tile refinement of member positions returns wrong
values for some groups (compare, group by group and tile by tile, with `memberstack.py`'s whole-frame
positions); a sign, axis or whole-photosite convention that only shows when a member is near nominal or
past half a photosite; phase correlation locking on fixed pattern in a tile; a member that rounds to
another whole offset; the registration between the two groups of a pair after assembly; real non-rigid
motion inside a group. Find the cause with evidence, not the first plausible one: for each candidate,
state what a healthy run would show and what this one shows.

Deliver, in `experiments/frontier-impl-2026-12-10/p4-proto.md`, with scripts and small results under
`experiments/frontier-impl-2026-12-10/p4-proto/`:

1. The cause or causes, each with the measurement that shows it and a control that rules out the
   alternatives.
2. A corrected prototype. The bar: on every pair of the series the exact arm reads no worse than the
   nominal arm, and on planted data it still passes. If the estimator itself fails somewhere (not its
   inputs), say exactly where and what bound applies.
3. What the engine lane (`p4b`, the exact assembly in Rust) needs from you: the kernel form that worked
   (support, regulariser, how positions are obtained and how good they must be), the planted control it
   must pass, with numbers, and the cases where it must fall back, and to what.

Do not edit the research round's record files; add new files under the implementation folder. If the
question cannot be closed, say what was ruled out and what the next measurement is.
