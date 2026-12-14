# Lane restore-short: short stacks that come out unrestored

Worktree `C:\strehl-scratch\impl\wt\restore-short`, branch `impl/restore-short`, from main 58123f626 (the code of
candidate 10, the installed build). Brief: [briefs/restore-short.md](briefs/restore-short.md). Scripts and results:
[restore-short/](restore-short/). Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED.

## How every render here was made

- Engines: candidate 10's packaged CLI, copied to scratch (`strehl-c10.exe`, SHA-256 `8cb96750786e...`, "strehl
  0.1.0-alpha.6 (desktop-4d02a6766be6b4b2)", equal to `integration\c10\package\strehl-cli.exe`); the 2026-12-09
  build from the rollback folder `Strehl-backup-20261209-pre-handover`, copied (`strehl-1209.exe`, `c27a7c3b...`,
  "desktop-bb08ab2446905786").
- Script [render.py](restore-short/scripts/render.py): the desktop's default render settings, every caller
  `STREHL_*` removed, a fresh private cache per render, the GPU lock, 35 GB free first, the quiet flag and a running
  game waited on, below-normal priority, the capture listing compared before and after (unchanged in every row of
  [renders.txt](restore-short/results/renders.txt)).
- **The store:** every render's fresh cache got a copy of the owner's store and choices, copied once at 11:03 on
  2026-12-14 (`optical-cutoffs.json` SHA-256 `e5fb8436...`, `optical-restore-choices.json` `c67b6a05...`, the
  hashes night 5 found). It holds seven fits of the A7CR with the FE 100 mm and the 2x converter: f/5.6 at focus
  58 375 (0.852) and 22 667 (0.876, from `stack-1796590004308-2293`), unscreened; f/8 at 22 657 (0.632), 56 490
  (0.452 and 0.476), unscreened; and two screened f/8 fits, 56 270 (0.464, the product stack) and 59 814 (0.436).
  The choices hold one record (B7, 0.464).
- `STREHL_RESTORE_PLAN_LOG=1` on every cause render: it prints the planner's tile counts and changes no pixel.
- Arms: night 5's D1 and D3 rebuilt in product form by [arm.py](restore-short/scripts/arm.py) (lane expose-long's
  `n5_arm.py` with copies in place of hard links); the weevil windows by lane step-thin's `make_arm.py` (copies).
  One capture's frames in scratch at a time, deleted before the next.

## 1. Why each case is written unrestored (MEASURED, fresh renders, logs in [cause-lines.txt](restore-short/results/cause-lines.txt))

| Case | Planes, step, span | Candidate 10 | The 2026-12-09 build | Stage that refused, on what numbers |
| --- | --- | --- | --- | --- |
| P, night 5's product-path D1 (`caps\night5\stack-1797247677323-52011`, read in place) | 8, 20, 140 units (half the beetle) | not restored; master `99695a36` (as screen-rest's review) | not restored, the same reason | **the depth map**: "only 3 908 of 235 224 cells show a focus peak" (1.66 %; the map needs over 2 %, `depth-guide.rs` `analyse`). The fold's depth was unusable, the render ran again without the restoration. The 12-09 build read 4 186. |
| D1, night 5 (assembled) | 8, 20, 140 | not restored; `dbad011b` | not restored, the same | **tile planning**: "0 tiles at or over half their 256 cells confident ... tiles up to 4 cells short of half" (none). The depth map passed (4.7 % of cells with a peak), but only 18 of 235 224 cells reached the planner's confidence (contrast at least 5); median contrast 1.30 |
| D3, night 5 (assembled) | 8, 20, 140 | not restored; `1108134c` | not restored, the same | **tile planning**, as D1: 11 confident cells, median contrast 1.30 |
| Weevil window, every 2nd plane of planes 116 to 137 (`D:\StrehlCaptures\stack-1795460665629-8651`, f/5.6, 1/4 s, no rungs) | 11, 14, 140 | not restored; `fa1dd9e4` (step-thin's `wK2w-r`, equal) | not restored: "3 usable (27 planned, 24 near clipping)" | **near clipping, then the stored-fit rule**: 28 tiles planned, 23 refused near clipping in member 1, 5 cool (3 in the merged planes, so the member fallback keeps member 1's). The short path then needs a screened stored fit within 1 000 units: "none of 7 stored fits is a screened fit for ILCE-7CR / lens 33094 / f/5.6 (diffraction) within 1000 focus units of 25357". Its own fit, green 0.900, sits at the ceiling. |

Its long siblings, the same store:

| Sibling | Planes | Restored on | Tiles | Target, designed rise |
| --- | --- | --- | --- | --- |
| The window's every plane (planes 116 to 137) | 22, 7 | the **unscreened** stored f/5.6 fit 0.876 of `stack-1796590004308-2293` (focus 22 667, this stack 25 360), because its own fit "ran to its ceiling: green 0.900" | 11 of 39 (28 near clipping) | 0.50 px, x1.67; blend transfer 1.02 |
| The whole weevil (199 planes, read in place) | 199, 7 | the same fit, 0.876 | 98 of 200 (102 near clipping) | 0.50 px, x1.70; blend transfer 1.02 |

Master of the whole: `b5f74401`, step-thin's `wWh-r`, equal (VERIFIED). Of the window: `ee4b9f74`, step-thin's
`wWw-r`, equal.

**The causes, in the planner's terms:**

- **D1, D3 and P: too little depth around each place to see a focus peak.** The depth measurement takes a cell as
  confident when the finest band's energy, smoothed over the frames, peaks at least 2 frames from the first and 3
  from the last, stays over 30 % of the peak for at least 4 frames, and the peak is at least 5 times the curve's
  lowest value (`axial-colour.rs` `peak`, `depth-guide.rs` `plan_restoration`). Eight planes at step 20 span 140
  units, about three through-focus widths at this focus (night 5 measured a width near 43 units). The lowest value
  over so short a span is still high, so the contrast stays near 1.3 (10th to 90th percentile 1.04 to 2.07) and
  almost no cell reaches 5. With no confident tile no tile is planned (D1, D3); with under 2 % of cells peaked in the
  second band the depth map fails altogether (P). MEASURED (depth map pages, [depth-cells.txt](restore-short/results/depth-cells.txt));
  ARGUED (why the contrast is low).
- **Control for that measure:** on the weevil window the same reading of the depth map gives 28 tiles at least half
  confident, the engine's own count (28). VERIFIED.
- **Why the stored-fit rule did not save D1, D3 and P:** it needs at least one usable tile, because the noise and
  object spectra that design the filter come from the stack's own tiles (`gear_rules::short_rule`). They have none.
  The member fallback needs 8 cool tiles in the merged planes. No stored fit can help a stack with no tile.
- **Not exposure, not clipping:** 0 tiles near clipping in D1 and D3 (reviews/expose-long.md said so; confirmed).
- **The weevil window: glints first, then the store.** Thinning to every second plane still plans 28 tiles (the
  22-plane window plans 39). Most of them hold a sample over 0.80 of the base's range in member 1 (the weevil's
  sparkling scales), so 5 stay usable, under the 8 a fit needs. The short path then asks for a **screened** stored
  fit within 1 000 units. The store's only fits at f/5.6 were written before the screen existed, so none qualifies.
  The long siblings take a different path: they have 8 or more tiles, their own fit runs to its ceiling (0.900), and
  the long path then reads the store without the screen and within 16 000 units. So the same set-up is restored when
  long and not when short, and the short window's own fit (0.900) says it could not have measured either.
- **Not a regression (question 3):** the 2026-12-09 build does not restore any of the four either (same stages;
  the weevil window 3 usable of 27 on the merged planes). A cure goes behind a switch that is off. MEASURED.

## 2. What the owner is told today (question 4; VERIFIED by reading the code and the logs above)

- The Stack station's checks (and the run record the library keeps, `run-record.rs`) show a row "Optical
  restoration" marked for a look, with "Not restored: " and the engine's reason, decoded from the `reason=` token of
  `event=optical-restore state=off` (`pipeline.rs` `OpticalRestore::fact`).
- That reason is the engine's error text cut at 160 characters (`ui-progress.rs` `reason_token`). For D1 and D3:
  "Not restored: optical restoration: 0 usable in-focus tiles (0 planned, 0 missing a reference frame, 0 near
  clipping); at least 8 are needed to measure the system". For P: "Not restored: its depth measurement failed:
  STREHL_FUSION=depth: only 3908 of 235224 cells show a focus peak; this stack has no usable depth". For the weevil
  window the cut falls before the reason: "Not restored: optical restoration: only 5 usable in-focus tiles, fewer
  than the 8 this stack needs to measure its own cutoff (STREHL_RESTORE_STORED_WHEN_SHORT is on; its own-" (the
  token as written in the log above). So something is said, in engine words, and in the short-stack case the reason
  is lost.
