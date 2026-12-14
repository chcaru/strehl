# Review: lane restore-plan (the member-1 fallback, d3fc5c885)

Reviewer's worktree `C:\strehl-scratch\impl\wt\review-plan`, branch `impl/review-plan`, at d3fc5c885 (code
741fca247). Scripts, results and the picture: [restore-plan/](restore-plan/). The lane's code was not changed.

## Verdict

**Fit to install tonight as part of candidate 9: yes.** Off is main byte for byte, every stack tried that is
restored today renders the same bytes with the fix on, and E1's restoration matches the 12-09 build's within
a few per cent, slightly gentler. One caveat to state: the branch is not limited to ladder stacks
(section 2).

## What was run

- Build `cargo build --release --locked -p strehl-cli --bin strehl` with `CARGO_TARGET_DIR` the lane's
  target folder (`restore-plan/cargo.sh`, lean settings), exit 0, "Compiling strehl-cli",
  `strehl 0.1.0-alpha.6 (d3fc5c88559a)` (`results/build.log`).
- Renders `restore-plan/renders.sh` through this review's copy of the renderer: a fresh private cache per
  render seeded with a copy of the store's two screened seeds (`C:\strehl-scratch\impl\restore-gear\
  seeds.json`, copied to scratch); never the product's default cache; the GPU lock per render; below-normal
  priority; the lane's `memwait.py` (35 GB free) before each; quiet flag absent, `Wow.exe` not running;
  every capture listing unchanged (`results/renders.txt`). Started 15:00, finished 15:12. No timings.
- Tests, clippy and fmt as below. Measures: this review's `measure.py` and `findglint.py` (copies from the
  restore-gear review, scratch path changed).

## 1. Off is main; on changes no stack restored today (VERIFIED)

| Stack | Fold | Fix on | Fix off | Note |
| --- | --- | --- | --- | --- |
| Butterfly `stack-1796648455445-2293` (not used by the lane) | GPU | `128a5203` | `128a5203` | 42 of 200 cool in member 1: no branch |
| Green scarab `stack-1796268703331-23913` (not used by the lane) | GPU | `964ea7c6` | `964ea7c6` | 21 cool: no branch |
| g `stack-1797014497191-1156` (small) | CPU on, GPU off | `433ac528` | `433ac528` | the fold does not matter |
| E1 `stack-1796817766087-6379` | GPU | `dcc1f031` | `8cb6bcf1` | the lane's both ways |
| E1 under the witness gate | GPU | `d53c9a0f` | | the lane's |

The three standing masters are gate-windows round 5's windows-first masters, so off is main for them.

## 2. The condition

- **The boundary is as stated.** `refuse_hot_tiles_in` counts `cool` = planned tiles not hot in member 1 and
  takes the branch only when `cool < MIN_TILES` (8) and the merged planes, judged by `near_clip` at the
  `step` level, leave at least 8 (`optical-restore.rs`, the lane's diff). A stack with 8 or more cool tiles
  in member 1 never reaches it. The two new tests plant 7 cool (branch taken; off keeps member 1's verdicts)
  and 8 cool (no branch, either switch), and a stack short both ways (member 1's verdicts kept). Run here:
  `cargo test --locked -p strehl-cli --lib -- optical_restore`, exit 0, 41 passed, "Compiling strehl-cli"
  (`results/test.log`). Each test asserts both switch values, which differ, so it fails without the
  fallback. VERIFIED.
- **A stack with no rungs can reach it.** Nothing tests for rungs. On a stack without a ladder the merged
  planes are judged at the base's range, and they can be cooler than member 1, so a stack with at least 8
  planned tiles, 1 to 7 cool in member 1 and 8 or more cool in the merged planes takes the branch. The
  lane's own planted test is such a stack (range 1.0, no ladder). Today such a stack is restored on a stored
  fit (or not at all); with the fix it is restored on its own fit from the merged planes, as the 12-09 build
  did. That changes the bytes of a stack restored today, in that class only. None of the stacks tried is in
  it: B7 plans 7 tiles, so it can never reach 8; the 3.2 s scarab stacks plan 5 to 7; the beetle, butterfly,
  scarab, product and g have 21 or more cool in member 1. ARGUED (code) / MEASURED (counts in the logs).
  It is the safer of the two readings (a stack's own fit over a stored one), but the claim "every stack
  restored today is byte-identical" holds only outside that class.
- Other effects of taking the branch: `*fixed() = None` makes `restore()`'s own per-tile test read the
  merged planes too (`plan_fixed()` is its only other reader). Nothing else reads the member-1 plan.
  VERIFIED (reading).

## 3. Is E1's restoration right?

- **Cutoffs** (`results/lines.txt`): with the fix, green 0.436 joint, green's own fit 0.408, cube root
  0.403, 83 usable tiles, designed rise x5.18; under the witness gate 0.428 / 0.404 / 0.397, 75 tiles,
  x5.57. E1's focus (62 600 to 62 900) is the print sweep's own, where the physical green cutoff is 0.39 to
  0.40: green's own fit reads 1.02 to 1.05 of it on both. The base is clipped in every member-1 tile, but the
  tiles kept are judged against the fused ceiling (x4.00 the base's range), and the fit lands where the
  sweep says. MEASURED.
- **Against the unrestored render** (rv-e1-off, the same capture under the same gate; `results/measure-
  e1.txt`; controls first: noise plant 1.000 / 1.001 / 1.011 / 1.170 against 1.000 / 1.001 / 1.011 / 1.167
  predicted, blur plant as expected):

| Over unrestored | Textured, rings 1-4 | Smooth, rings 1-4 | Glint peak / 2 px / 3 px (median) | Glint 3 px, 10th pc | Outline 1 px outside, 1st pc | Darkened glint annulus |
| --- | --- | --- | --- | --- | --- | --- |
| Fix | 1.24 / 1.39 / 1.66 / 1.54 | 1.29 / 1.57 / 1.96 / 1.81 | 1.015 / 0.552 / 0.292 | +0.167 | -0.107 | 3.01 % |
| Witness (12-09) | 1.25 / 1.41 / 1.74 / 1.57 | 1.29 / 1.59 / 2.05 / 1.86 | 1.013 / 0.558 / 0.295 | +0.168 | -0.112 | 3.76 % |

  The fix lifts a little less than 12-09 everywhere and darkens a little less beside glints. On E1 the
  noise gate does not hold the smooth tiles (they lift more than texture: detail over noise 0.85 in ring
  3), the same in both: a property of this subject and of today's target, not of the fix. MEASURED.
- **Native crops** (`restore-plan/pictures/e1-worst-glints-off-fix-witness.png`, x 5431, y 1838, the
  window where the fix darkens the glint annulus most; A unrestored, B fix, C witness; one display
  transform): B and C are alike, crisper than A in the striated glints, no halo or false texture I can see
  at native size; B no worse than C. ARGUED (inspection).
- **So:** better than unrestored in the same way the 12-09 build was, and no worse than 12-09.

## 4. Tests, clippy, fmt

- Tests: above (41 passed). The lane reports 650 passed with the 13 known failures on the whole crate; not
  repeated here.
- `cargo clippy --locked -p strehl-cli --lib --tests --no-deps -- -D warnings`: exit 101 on lints in other
  files (`results/clippy-locations.txt`), none in `optical-restore.rs`. VERIFIED.
- `cargo fmt -p strehl-cli -- --check`: exit 1 on 327 diffs elsewhere, none in `optical-restore.rs`
  (`results/fmt-diffs.txt`). VERIFIED.

## Labels

| Claim | Label |
| --- | --- |
| Off equals main; on equals off on the butterfly, the green scarab and g (CPU) | VERIFIED |
| E1 hashes equal the lane's three | VERIFIED |
| The branch needs fewer than 8 member-1 cool tiles and 8 merged; tests assert both sides | VERIFIED |
| A no-rung stack with 1-7 member-cool and 8+ merged-cool takes it and changes from today | ARGUED |
| E1 lifts slightly less than 12-09, glints and outline no worse | MEASURED |
| E1's green fit 1.02-1.05 of the sweep's value at this focus | MEASURED |
| No new clippy or fmt findings in the changed file | VERIFIED |
| Fit to install as part of candidate 9 | ARGUED |
