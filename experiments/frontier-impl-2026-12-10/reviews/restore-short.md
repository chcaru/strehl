# Review: lane restore-short (short stacks that come out unrestored)

Reviewer's worktree `C:\strehl-scratch\impl\wt\review-short`, branch `impl/review-short`, made from the lane's head
4b3b9bdf8 (`impl/restore-short`; brief at main 58123f626). Scripts and results: [restore-short/](restore-short/). The
lane's code was not changed.

## Verdict

- **The step question (claim 4) is the important one, and on the owner's own subjects every second plane keeps the
  restoration.** Thinned to every second plane over their full span (steps 12 to 16: 0.66 to 0.76 of each stack's
  measured width, coarser than the planner's 0.6), the four recent stacks keep 15, 44, 91 and 117 usable tiles (wholes
  21, 42, 98, 118). Glints, not the step, set the count. The worst, the golden beetle, is 7 above 8. One more change
  the lane did not see: with fewer tiles the golden's own fit begins to stand (0.740, a fit the screen refuses on red),
  so the coarser step changes which cutoff it is restored on (0.876 whole).
- **Where the step does cost it** is the lane's beetle at closest focus (width about 45 units): 0.6 of the width
  plans 4 tiles on a 270-unit part. The cause is a rule counted in frames, not units (section 1). The guard should be
  the step against the width and the travel past the subject, not a plane count, and the planner knows both at plan
  time; the cleaner fix is in the engine's rule.
- **The plain line:** ship it on after one wording fix. It changes no pixel, but its weevil sentence hides the cause
  (23 of 28 areas too bright) and says no saved value matches, while the long sibling uses one.
- **The stand-in:** keep it off. It reproduces the long path on the weevil (bytes as the lane's), but it reads
  unscreened records with nothing to check them against; a planted wrong record is used without a word by default
  (section 3). Re-measuring the owner's f/5.6 source stack, so its fit carries a screen, is the better cure.

## What was run

- Build `cargo build --release --locked -p strehl-cli --bin strehl` in this worktree (`restore-short/cargo.sh`: lean
  settings, `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line tables only), exit 0, "Compiling strehl-cli",
  `strehl 0.1.0-alpha.6 (4b3b9bdf81e2)` (`results/build.log`). Tests: `cargo test --locked -p strehl-cli --lib --
  short_rules ui_progress optical_restore`, exit 0, 73 passed, "Compiling strehl-cli" (`results/test.log`). The
  `target` folder was deleted after the tests.
- Renders `restore-short/arms.sh` through a copy of the lane's renderer: a fresh private cache per render with a copy
  of the owner's store and choices (the lane's kept copy, `optical-cutoffs.json` SHA-256 `e5fb8436...`), never the
  product's cache; the GPU lock and 35 GB free first; quiet flag absent and no game running; every capture listing
  unchanged (`results/renders.txt`). Arms were copied from the captures one at a time by the step-thin review's
  `make_arm.py` (copies, never links; a 12.5 GB cap added for this review's budget) and deleted after their render.
  No timings.

## 1. Tiles against step on the owner's four recent stacks (claim 4)

Every second plane, full span, no highlight groups (the plan and member 1's near-clip verdicts do not read them),
the installed behaviour (switches unset), the plan log on (`results/lines.txt`):

| Stack (width, the step-thin record) | Whole: step, usable / planned (near clipping) | Every 2nd: step (of width), usable / planned | Cutoff used, whole / every 2nd |
| --- | --- | --- | --- |
| Butterfly, f/8 (21.1) | 8, 42 / 200 (158) [restore-plan review] | 16 (0.76), **44** / 200 (156) | own fit, both (0.620 every 2nd) |
| Striped scarab, f/5.6 (18.2) | 6, 118 / 200 (82) | 12 (0.66), **117** / 200 (83) | stored 0.876, both |
| Golden beetle, f/5.6 (21.0) | 7, 21 / 200 (179) | 14 (0.67), **15** / 200 (185) | stored 0.876 / **own 0.740** (screen: red 1.15 x green) |
| Weevil, f/5.6 (20.4) | 7, 98 / 200 (102) [lane] | 14 (0.69), **91** / 200 (109) | stored 0.876, both |

MEASURED. Every arm still fills the planner's cap of 200 tiles; what thins the usable count is the share near
clipping. The worst is the golden beetle at 15, 7 above the 8 the fit needs; it is the glossiest subject, and its
whole stack already rests on 21. These are coarser steps than 0.6 of the width; the beetle line (79, 19, 4, 0 tiles at
steps 9 to 36) says tiles fall with the step, so 0.6 should do at least as well. ARGUED.

**What the golden adds.** With 15 usable tiles its own fit stands (0.740, residual 0.0022) and is used, though the
screen refuses to store it (red's own fit 1.15 x green's, 9.2 effective tiles). The whole stack's own fit runs to its
ceiling and it is restored on the stored 0.876. So a coarser step can move a stack from a stored value to its own
weaker fit: here a cutoff 16 % lower. The noise budget held the strength (designed rise x1.61 against x1.69, target
0.50 against 0.47 px), but the fit it rests on is one the screen calls unreliable. MEASURED (logs) / ARGUED (reading).

**A subject that loses it:** the lane's own, the beetle at closest focus (width about 45): step 27 (0.6) plans 4
tiles over a 270-unit part. Not tested at full span (the lane's UNVERIFIED stands). None of the owner's four recent
stacks loses it at every second plane.

**What the planner should guard on.** The tile plan needs cells with a confident peak, and the rule that decides it
counts frames (`axial-colour.rs` `peak`): two smoothing passes of [1 2 1] over frames, the peak at least 2 frames from
the first plane and 3 from the last, at least 4 consecutive frames above 30 % of the peak, and the peak at least as
high above the floor as the floor itself. With the step a fixed share of the width, the number of frames above 30 %
is fixed too (about the 30 % width over the step); at 0.6 of the width it sits near the rule's 4, and the smoothing,
also in frames, widens and lowers the peak more at a coarse step. So the guards are: the step small enough that a
peak spans 5 or more frames above 30 % of itself, and travel of at least 3 steps and a few widths past the subject at
each end. The planner knows the width (from the calibration that sets `plan.step`) and the subject's span, so it can
check both at plan time; it cannot know the share of tiles near clipping, which the calibration survey could count.
The cleaner fix is in the engine: count the peak rule in units of the measured width, not in frames, so the plane
count stops mattering. ARGUED (code, and the lane's beetle line).

## 2. The plain line (claims 3 and 5)

- **Off is candidate 10:** the product's default master with both switches unset and with both on: `dbbd6f27` twice;
  the weevil window with only the plain line on: `fa1dd9e4` (the lane's, candidate 10's). VERIFIED.
- **What the owner would read** (MEASURED for the weevil window here; the others from the lane's logs and the code):
  - D1 and D3: "no area of the subject came sharply into focus and went out of it again within the stack's planes, so
    the lens could not be measured. Fine detail is softer than in a restored picture. More planes, from before the
    subject's nearest point to past its farthest, would let it restore." True and plain.
  - P: "too little of the subject came into focus and went out of it again within the stack's planes to map its
    depth." and the same two sentences. True here. But the same words go to every depth failure, including the one
    the code names "too few placed frames", where they would be wrong.
  - The weevil window: "only 5 clean, sharp areas could measure the lens, fewer than the 8 it needs, and no saved lens
    value matches this lens, aperture and focus. Fine detail is softer than in a restored picture." Two faults: it
    drops the real cause (23 of 28 areas too bright, which `too_few_tiles` would have said), and "no saved lens value
    matches" is untrue as the owner would read it: the store holds the f/5.6 value its long sibling uses, it is only
    unchecked and 2 700 units away. Suggested: "only 5 clean, sharp areas could measure the lens (23 of 28 too
    bright), fewer than the 8 it needs, and no checked lens value is saved near this focus."
- **Not every skipping branch gets words:** only errors raised as `Skipped` carry them. Any other failure of a
  defaulted restoration (a channel that cannot be modelled, a device error) falls back to today's engine text, cut
  at 160 characters. Acceptable, but the record's "every branch" should say so.
- **Ship it on?** Yes, after the weevil wording and the depth wording are made true for their cases: it changes no
  pixel and replaces engine text the owner cannot use.

## 3. The stand-in (claims 5 and 6)

- **The cure reproduces the lane:** the weevil window with the stand-in on and the owner's store gives `5bce05fb`,
  the lane's, on the record 0.876 (target 0.49 px, designed rise x1.61, against the 22-plane window's 0.50 px, x1.67).
  The off render gives `0aca035f`, the lane's. VERIFIED.
- **Why the f/5.6 record was never screened:** it was written on 2026-12-06 by a desktop build older than the
  screen (2026-12-11), and the screen is attached only when a fit is measured and stored again. Its value is
  plausible (the butterfly's f/8 fit at the same focus, 0.632, times the aperture ratio 1.41 gives about 0.89), but its
  joint fit sits 0.004 under the long path's own ceiling (0.88), where every other f/5.6 stack here runs to the
  ceiling (0.900): it is a near-ceiling value the screen exists to doubt. DERIVED / ARGUED.
- **What the screen protects against:** fits from a contaminated reference (red over green), from few effective
  tiles, at a grid end, or with signal past the cutoff (first-pass review sections 2, 5 and 7). The stand-in reads
  records without any of that, and in its own case the short stack cannot check the value either (its own fit cannot
  measure; check B has no bin above 0.47).
- **The failing input, made** (`restore-short/plant.py`): the owner's store plus one planted, unscreened f/5.6 record
  at focus 25 300 with green 0.55, as an older build could have written. The stand-in takes it, the nearest, and
  says only "not screened" in the log: target forced to the widest 0.70 px at designed rise x2.07 (x1.61 on the true
  record); against the restoration off, textured rings 1.115 / 1.175 / 1.157 (1.080 / 1.141 / 1.122 on the true
  record), the outline's darkest pixel 1 px outside -0.058 of the local level (-0.040), the 99th percentile 2 px
  inside +0.284 (+0.194) (`results/measure-planted.txt`; controls first: noise plant 1.276 / 2.123 / 2.929 / 3.471
  against 1.282 / 2.113 / 2.931 / 3.479). Only the diagnostic check A, off by default, flags it ("1.59 x the stored
  cutoff"). MEASURED.
- **Strength on the true record:** not above today's. The stored value does not fall with the step; the stand-in's
  blend transfer of 1 against the long sibling's measured 1.02 and the target 0.49 against 0.50 px give the lane's 1
  to 2 % more lift in rings 1 and 2, within the step-thin null. ARGUED from the lane's MEASURED.
- **Claim 6's second comparison (0.933 / 0.771 against the whole):** the 22-plane window restored as installed reads
  0.924 / 0.773 on the same tiles, so the loss against the whole belongs to the short window (its span, and its
  placement, 0.19 px rms against 0.11 for the window-to-window comparison), not to the restoration and not to the
  thinning. As a loss of a short stack against a long one it is real at native size in the finest band; it is the
  span question of section 1, not the stand-in's. ARGUED from the lane's MEASURED; not re-rendered.

## 4. Off identity, the store and tests

- Off identity: above. The lane's B7 and E1 rows were not repeated.
- No test reads the owner's store: the only reader of the default store path in the restoration is `restore()`
  (`cutoffs::store_path()`, `optical-restore.rs`), which no unit test calls; the stored-fit tests use temporary
  stores. VERIFIED (reading). The lane ran the desktop's tests with `LOCALAPPDATA` and `STREHL_CACHE_DIR` pointed at
  an empty folder; not repeated.
- Claim 2 (the 2026-12-09 build restores none of the four) was not re-checked.

## Labels

| Claim | Label |
| --- | --- |
| Off equals candidate 10 (product unset and both on; weevil window, plain line only) | VERIFIED |
| The stand-in and off weevil masters equal the lane's | VERIFIED |
| Every second plane keeps 15 to 117 usable tiles on the owner's four stacks; glints, not step, set the count | MEASURED |
| The golden moves from the stored 0.876 to its own 0.740 at every second plane | MEASURED |
| The peak rule counts frames; guard on step against width and travel past the subject | ARGUED (code) |
| The weevil's plain sentence hides its cause and misstates the store | MEASURED (log) / ARGUED |
| A planted unscreened record is used by the stand-in without a word by default | MEASURED |
| No test reads the owner's store | VERIFIED (reading) |
