# n3-guide-align-2026-11-29: guide frames as an alignment anchor (survey N3)

Allocation: `n3-guide-align-2026-11-29` in the
[milestone ledger](../../docs/agents/milestone-ledger.md). Author-run; not
independently reviewed. Survey item N3 ([section 5.1](../../docs/proposals/2026-11-improvement-opportunities.md),
first trial in section 3.10).

## Question

A guide frame is one stopped-down exposure (f/22, ISO 200, 20 s) of the stack's staging,
in focus over roughly +-600 focus units. Each plane registered directly to the guide
frames near it in focus, and the guide frames entered into the global solve as nodes,
should anchor the solve's long-range geometry without chaining. A sweep before the stack
and one after it should also measure the thermal walk independently. Does it place
planes better where the merge consumes them, and does it remove the V-shaped rotation?

## What was built (default off)

| Piece | Where |
| --- | --- |
| Discovery: `<stack>/guide/guide.json` (schema `strehl-guide-v1`), or `STREHL_GUIDE_FRAMES=<guide.json or folder>`; plane focus positions from the capture journal's targets (manifest `focus_positions` as fallback); guide frames decoded exactly as a capture's frames (`strehl_raw::decode`, the alignment plane) | `crates/strehl-cli/src/guide-frames.rs` (a child of `align_cmd`, so the examples that include `align_cmd.rs` by path still build) |
| Measurement, gate, solve, sidecar note, research report | `crates/strehl-cli/src/guide-align.rs`, tests in `guide-align-tests.rs` |
| Hook: the streaming ladder calls a per-frame hook with each frame it decodes (`measure_ladder_streaming_hooked`; `None` is the ordinary ladder) | `crates/strehl-cli/src/align_cmd.rs` |
| Switches, all declared in `scripts/check-defaults.py` (0 undeclared; the script still fails only on `STREHL_RESTORE`) | `STREHL_GUIDE_ALIGN` (off/on), `STREHL_GUIDE_SWEEP` (both/before/after), `STREHL_GUIDE_WINDOW` (600), `STREHL_GUIDE_SHARP` (0.5), `STREHL_GUIDE_GRID` (24x16), `STREHL_GUIDE_FRAMES`; research, `strehl align` only: `STREHL_GUIDE_REPORT`, `STREHL_GUIDE_PLACEBO=offset:<units>`, `STREHL_GUIDE_PLANT=ppm:mrad:dx:dy` |
| A fix to Q6's instrument: the placement check panicked (index out of bounds) on the new stack when a Gauss-Newton step left the search window or went non-finite; such a tile is now refused | `crates/strehl-cli/src/merge_cmd/placement-check.rs` (`outside`); its 7 tests pass |

How the guided solve works:

- **Edges.** Each plane within `STREHL_GUIDE_WINDOW` focus units of a guide frame gets a
  direct edge plane -> guide, measured by the engine's own pair estimator (`align_pair`,
  the ladder's `measure_pair`, `AlignConfig::deep`) on the guide grid's tiles (128 px,
  24 x 16; the ladder keeps its 12 x 8).
- **Gate.** Only the tiles where the plane is near its best focus count. A tile is
  admitted when the plane's band energy (difference of Gaussians, sigma 1 and 2 plane px,
  about 0.15 cycles/px, each frame normalised by its mean level) is at least
  `STREHL_GUIDE_SHARP` (0.5) of the most any plane of the stack has there.
- **Guide-to-guide edges.** Guide frames within the window of each other are registered
  to each other on every tile: before against after at one position (the walk), and
  neighbours 500 units apart.
- **Solve.** One least squares, `solve_global_in_tracks`, over ladder edges and guide
  edges. The plane track `0..n` keeps the ordinary smoothness prior; each guide frame is
  a node of its own that no prior touches. Nothing is chained. The reference's measured
  component decides what is placed, and unplaced guide frames are named on stderr. The
  sidecar is rebased to the ordinary middle reference, keeps the measured-component
  strategy, and carries a note. Its held-out figure is M10's test set of plane edges,
  with guide edges in training.
- **Cache key.** Extended only when `STREHL_GUIDE_ALIGN` is on, by the tuning and the
  guide record's identity (paths, sizes, positions, sweeps). `STREHL_GUIDE_ALIGN` and
  `STREHL_ALIGN_ROTATION` other than free are refused together.

How the gate is applied without a second decode:

- The gate needs every plane's energies, which exist only after the ladder's pass.
- The deep estimator runs one fine pass (`fine_iters` 1, no tile warping). Each tile is
  correlated independently about the coarse seed's prediction, and the coarse seed does
  not depend on the fine grid.
- So each pair is measured once on every guide-grid tile, on the decoder thread, while
  the ladder holds the plane. After the pass, `fit_tiles` refits the admitted subset with
  the stage's own fit (least squares, one MAD pass, refit).
- This was VERIFIED bit for bit against `align_pair` on that subset:
  - The unit test `a_subset_refit_is_the_estimator_on_that_subset_bit_for_bit`: random
    subsets and subsets at, under and over `min_tiles`.
  - On real data, the report measures a fixed two-thirds subset directly for every pair:
    1016/1016 bit-identical on the new stack, 86/86 on the 2026-11-28 wing.
- `Session::open` refuses an iterating estimator, for which this would not hold.

Two gates were measured and dropped:

- **"Plane at least as sharp as the guide frame"** (a ratio to the guide's band energy).
  On the 2026-11-28 wing it admitted 1 to 5 tiles a plane near the guide's focus, where
  the guide is sharp too, and 16 of 86 edges were accepted.
- **The ladder's 12 x 8 grid with the stack-relative gate.** A plane has a median of 5
  subject tiles within half its best energy there (70 of 96 tiles are subject, each
  about 12 planes wide at half energy), and 8 are needed. On the new stack 87 of 1016
  edges were accepted (below).

## Method

- Inputs (read only; maps, caches and reports under `C:\strehl-scratch\n3-out`):
  - **New stack** `D:\StrehlCaptures\stack-1795947971615-23060`: 216 four-shot planes,
    56,870-59,880 step 14, captured 02:27-03:23, digest `3db1c579829a45c8`, reference
    plane 108. It has 14 guide frames in `<stack>/guide/guide.json`: before-56900 ...
    before-59850 (saved 02:23-02:25) and after-56900 ... after-59850 (saved 03:22-03:24, as the stack ended), at
    positions 56900, 57400, 57900, 58400, 58900, 59400 and 59850.
  - **2026-11-28 wing** `D:\StrehlCaptures\stack-1795860804269-14989`: 216 planes, digest
    `00f0dd76ed7ca394`, with its one f/22 frame
    `D:\StrehlCaptures\opportunities-2026-11-28\b-9.ARW` at 58,000, about ten minutes
    before. It has no guide record, so one was written outside the corpus
    ([old-stack-guide.json](old-stack-guide.json)) and named by `STREHL_GUIDE_FRAMES`.
- Build: worktree `impl-n3` from `cc05cc708` plus this change, `cargo build --locked
  --release -p strehl-cli`, Rust 1.98.0. The final binary's SHA-256 is
  `D647FD32...1AA66D98`. The baseline is `cc05cc708` built the same way, SHA-256
  `CBCC67C2...1EAF33F6`.
- Commands:
  - Alignment arms: [n3-align.ps1](n3-align.ps1) (`strehl align <stack> --out <arm>\warpmap.txt`
    with every `STREHL_*` cleared, `STREHL_PIXEL_SHIFT=remosaic`,
    `STREHL_CACHE_DIR=<arm>\cache`, plus the arm's variables).
  - Renders: [n3-render.ps1](n3-render.ps1) (`strehl stack <stack> --srgb --out
    <arm>\render.tif`, same clearing, holding the shared render lock).
  - Analysis: [analyse.py](analyse.py) (summary of a report), [closure.py](closure.py)
    (guide-edge triangles), [cross-score.py](cross-score.py) (scoring one report's arms
    on another's guide edges), [placement-summary.py](placement-summary.py) (Q6 reports)
    and [crops.py](crops.py).
- Defaults: ladder spans `1,2,4,8,16,32,64,96,128`, middle reference, unit weights, track
  prior lambda 1 / huber 1 px, threads 0 (32 logical), window 600, sharp 0.5, guide grid
  24 x 16.
- Each report run ([guide-report summaries](summaries/)) measures the guide edges once
  and solves every arm in process from the same measurements:
  - `none`: the ordinary solve, bit-identical to the default placements in every run.
  - `before`, `after`, `all`: the guided solve over those guide frames.
  - `placebo-relabel`: every plane edge of a guide reattached to another plane that guide
    also sees, a seeded permutation. The measurements are real; the correspondence is
    wrong.
  - Gate variants (sharp 0, 0.25, 0.75) and a window of 300, refitted from the same
    tiles.
- No timings are claimed (shared machine).

### The metrics, and what can fool each

- **M10 held-out** (span >= 40 plane edges on >= 12 tiles) and **span >= 32 held-out**
  (Q2's second): the solve is trained without those ladder edges (guide edges stay in
  training) and predicts them.
  - The new stack has one M10 test edge, so that figure is meaningless there; the wing
    has none.
  - What fools them: a long ladder edge is measured on content defocused in at least one
    of its planes. So the holdout rewards a solve that agrees with all-tile, mostly
    defocused geometry. On a tilted subject, where no single similarity describes a
    plane, that is not the geometry at a plane's sharp tiles.
- **Guide consistency.**
  - Definition: for a guide frame g, each plane edge p -> g says g sits at "P_p then
    t_pg". The fitted g is their mean, refit once without residuals above three times
    the median. A plane's score is the worst-corner distance from the fit.
  - So it scores how well the planes a guide sees are placed relative to one another,
    through that guide, on each plane's sharp tiles.
  - Independence: for an arm that does not contain g, the score is fully independent
    (before-trained arms scored on the after sweep, an hour later). For an arm that
    contains g, it is scored leaving g out.
  - What fools it: the neighbouring guides measure the same sharp tiles of the same
    planes with the same estimator. A bias shared by all guide edges is not seen, and a
    solve trained on guide edges is rewarded for following it. The relabel placebo shows
    this: it also slightly improves leave-one-out consistency on the before-only run
    (-0.10 px).
- **Q6 placement check in a real render** (`STREHL_PLACEMENT_CHECK=on`): each frame is
  gathered through the render's own map and registered against the merged result.
  - Near-focus tiles read the frame against the frames the merge took there, which is
    what ghosts and doubles edges.
  - In-focus tiles mostly read the frame against itself (self-inclusion, Q6).
  - It is relative, not absolute, and it is the only metric here that is measured where
    the merge consumes placement.
- **Matched native crops** of the two renders where they differ most.

## Non-perturbation (VERIFIED)

| Check | Stack | Result |
| --- | --- | --- |
| `strehl align` default sidecar, new build against baseline | 2026-11-28 wing | byte-identical, SHA-256 `22B28632...5BA9358F` |
| Same | new stack | byte-identical, `EADB9FD7...8EA99981` |
| Sidecar with `STREHL_GUIDE_REPORT` set (guide edges measured, switch off) | wing | byte-identical to the default (`22B28632...`) |
| Default render (`stack --srgb`), new build against baseline, merge solving its own map | wing | output TIFF byte-identical, SHA-256 `9904ADC6...B6CE57E7`; the cached map is the `align --out` map byte for byte |
| The `none` arm's placements against the ordinary solve | every run | bit-identical (`planes_bit_identical_to_ordinary`) |

## Controls (MEASURED unless marked)

- **Unit tests**: `cargo test --locked -p strehl-cli --lib guide`, 13 tests, all pass.
  - The sharpness gate admits every wholly sharp tile and no wholly defocused tile.
  - The gate is blind to a 4x exposure difference.
  - A planted 2000 ppm, 1.0 mrad, (3.3, -2.1) px similarity is read back through the
    production path (observe, then subset refit) within 60 ppm, 0.06 mrad and 0.05 px.
  - Failing input: a guide of independent texture gives no edge.
  - The subset refit is bit-identical to the estimator on that subset.
  - The guided solve with no guide edges is the ordinary solve bit for bit.
  - Exact guide edges place planes and guides at the truth (1e-6 px).
  - Consistency is 0 on the truth, and a plane misplaced by 2 px reads 2.0 px and is
    flagged; the other planes stay under 0.1 px.
  - The relabel placebo is a permutation within each guide.
  - The record parser refuses a wrong schema, a missing file and a missing position.
- **Plant on real data** (`STREHL_GUIDE_PLANT=2000:1.0:3.3:-2.1`, every guide frame
  warped by the plant, Catmull-Rom, exact inverse; each pair measured again):

  | Stack | Edges | Median read back: ppm, mrad, dx, dy | Planes moved by the plant, max |
  | --- | --- | --- | --- |
  | New, both sweeps | 736 | 1989.9, 0.998, 3.298, -2.109 | 1.46 px |
  | New, before sweep | 367 | 1988.8, 0.997, 3.299, -2.107 | 1.63 px |
  | Wing (12 x 8 grid) | 14 | 1998.6, 0.982, 3.298, -2.104 | 0.41 px |

  Scale reads 0.5 % short on the 24 x 16 grid. The guide nodes should absorb the plant
  whole, but planes still moved by up to 1.5 px. That is per-edge scatter in the plant's
  read-back acting through the solve, and it is a measure of how far one guide sweep's
  measurement noise moves planes (ARGUED).
- **Placebos** (must not help):
  - `placebo-relabel` is much worse on every metric that sees it. New stack: span-32
    +14.1 px, consistency +0.57 px. Wing: span-32 +0.50 px.
  - Guide frames recorded 1500 units off (`STREHL_GUIDE_PLACEBO=offset:1500`): 132 of 594
    plane edges were accepted. Scored on the true guide edges (`cross-score.py`), its
    guided arm is no better than none: 3.04 against 3.07 px, paired -0.03 px. Span-32 is
    unchanged (+0.004 px).
- **Guide-edge closure** ([closure.py](closure.py)): plane -> guide a and plane ->
  guide b against the direct guide a -> b edge, over 840 triangles, 24 guide pairs (new
  stack).
  - The median corner disagreement is 1.29-1.38 px, flat across where the plane sits
    between the two guides.
  - The scale disagreement is -170 to -70 ppm.
  - The ladder's own cycle floor is 0.46 px.
  - So the guide edges show no bias that grows with the plane's focus distance from the
    guide, inside the window.

## Results

### The walk between the sweeps, measured directly (MEASURED)

Before against after at one focus position: direct f/22 edges on about 290 tiles each.

| Position | Scale, ppm | Rotation, mrad | Shift, px | Corner, px |
| --- | --- | --- | --- | --- |
| 56,900 | +346 | +0.851 | (-2.19, -0.17) | 4.66 |
| 57,400 | +339 | +0.864 | (-2.60, +0.06) | 4.99 |
| 57,900 | +264 | +0.816 | (-2.73, +0.88) | 4.70 |
| 58,400 | +235 | +0.826 | (-2.76, +0.79) | 4.71 |
| 58,900 | +275 | +0.854 | (-2.86, +1.03) | 4.99 |
| 59,400 | +238 | +0.833 | (-2.73, +1.14) | 4.94 |
| 59,850 | +213 | +0.829 | (-2.67, +1.53) | 5.18 |

- Over the hour of the capture the staging walked by about 5 plane px at the corner: a
  uniform +0.83 mrad rotation, about 250 ppm of scale and a (-2.7, +1) px shift.
- It is the same at every focus position to within 0.05 mrad, so it is a rigid walk of
  the image, not a lens effect.
- The 12 x 8 grid reads the same walk within 0.03 mrad and 0.1 px.
- The guide nodes against the plane track at their own focus (guided solve, all guides):
  - Before guides go from (+0.6, -0.8) px at plane 2 (captured first) to (+7.6, +5.6) px
    at plane 213 (captured last).
  - After guides go from (-2.2, -0.1) px at plane 2 to (+5.7, +7.1) px at plane 213.
  - Scale goes from +900 ppm at the near end to -1500 ppm at the far end.
  - The before/after difference follows the walk. The common part is the f/22 frame's
    similarity against a plane's similarity at one focus position: on a tilted subject
    these summarise different content (the whole subject sharp, against one sharp band),
    so they need not agree (ARGUED).

### Held-out error and guide consistency (MEASURED)

New stack (`R-both-24x16`). Paired differences are per test row against `none`, with
bootstrap 95 % intervals.

| Arm | Span >= 32 held-out (n 148) | Paired | Consistency on before guides | On after guides | All (n 768) | Paired | Sharp tiles moved vs none, median / p90 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| none (default) | 3.626 | - | 3.091 | 2.953 | 3.071 | - | - |
| before | 4.664 | +0.83 [+0.62, +1.25] | 2.637 (left out) | **1.838 (independent)** | 2.212 | -0.62 [-0.67, -0.57] | 1.54 / 2.81 px |
| after | 4.795 | +0.91 [+0.75, +1.09] | **2.157 (independent)** | 2.519 (left out) | 2.302 | -0.63 [-0.70, -0.58] | 1.74 / 2.97 px |
| all | 5.353 | +1.44 [+1.15, +1.74] | 1.779 (left out) | 1.631 (left out) | 1.688 | -1.23 [-1.30, -1.17] | 2.40 / 4.30 px |
| placebo-relabel | 17.612 | +14.15 [+12.86, +14.75] | 4.019 | 4.175 | 4.096 | +0.57 [+0.40, +0.76] | 7.99 / 18.52 px |
| all, sharp 0 (every tile) | 4.330 | +0.83 [+0.51, +0.98] | 2.703 | 2.500 | 2.635 | -0.36 | 1.24 / 1.95 px |
| all, sharp 0.25 | 5.301 | +1.44 | 2.085 | 1.868 | 1.960 | -1.05 | 1.89 / 3.69 px |
| all, sharp 0.75 | 4.392 | +0.91 | 2.018 | 1.858 | 1.927 | -0.76 | 1.98 / 4.22 px |
| all, window 300 | 4.017 | +0.35 [+0.04, +0.54] | 2.750 | 2.559 | 2.653 | -0.35 | 0.80 / 1.41 px |

- M10's held-out cannot be read on either stack: one span >= 40 test edge on the new
  stack, none on the wing (Q2 found the same on the wing).
- Accepted edges: 768 of 1016 plane edges (gate median 108 tiles, estimator used a
  median of 21) and 31 of 31 guide-to-guide edges. On the ladder's 12 x 8 grid, 87 of
  1016 were accepted, and the solve barely moved (span-32 unchanged, consistency on the
  12 x 8 report's own edges -0.29 px).
- The rotation track (Q2's V), first plane / reference / last, with the rms about its
  own straight line:

  | Arm | Rotation, mrad | Line rms, mrad | Scale law, ppm a unit |
  | --- | --- | --- | --- |
  | none | -1.65 / 0 / +0.55 (range -2.23 .. +0.69) | 0.459 | 19.23 |
  | all | -1.35 / 0 / +0.85 (range -1.75 .. +1.11) | 0.369 | 18.55 |
  | before | -1.27 / 0 / +0.66 | 0.383 | 18.90 |
  | after | -1.55 / 0 / +0.89 | 0.378 | 18.87 |

  The guided solves straighten the rotation track by about 20 % (line rms 0.46 to 0.37
  mrad) but do not remove its bend. About 0.83 mrad of the 2.2 mrad end-to-end rotation
  is the walk measured above (time, not focus). The rest stays in the guided solve, so it
  is in the guide edges as well as the ladder (ARGUED: not a solve artefact, as Q2
  concluded).

2026-11-28 wing, one guide frame at 58,000 (`R-24x16`; window 600 gives 86 pairs):

| Arm | Span >= 32 held-out (n 141) | Paired | Sharp tiles moved, median / p90 |
| --- | --- | --- | --- |
| none | 4.640 | - | - |
| all (the one guide) | 4.326 | -0.03 [-0.10, -0.00] | 0.72 / 2.32 px |
| placebo-relabel | 6.083 | +0.50 [+0.07, +1.12] | 0.50 / 4.35 px |
| sharp 0.75 | 4.369 | -0.06 [-0.16, -0.01] | 0.57 / 2.13 px |

With one guide frame there is no independent guide to score consistency on (leaving it
out is the ordinary solve). All 86 edges were accepted, on a median of 25 tiles.
Rotation: none +1.03 / 0 / -0.50 mrad, guided +1.05 / 0 / -0.45 mrad (line rms 0.175
against 0.172): unchanged. On the ladder's 12 x 8 grid, 16 of 86 edges were accepted.

### Reading the two holdouts (ARGUED)

- The two holdouts disagree in sign, and each is fooled in the direction that favours
  its own kind of data.
- Span >= 32 ladder edges are measured mostly on content defocused in one plane or both.
  They agree with the ordinary solve because the ordinary solve is built from the same
  kind of edge.
- Guide consistency is measured on each plane's sharp tiles. It agrees with guided solves
  because they are built from the same kind of edge. The relabel placebo shows that the
  left-out consistency gains a little from guide-type data alone (-0.10 px on the
  before-only run).
- The cross-sweep scores are the strongest evidence for the guided solve. They come
  from different frames an hour later, never seen by the solve: before-trained scored on
  the after sweep 2.95 -> 1.84 px, after-trained on the before sweep 3.09 -> 2.16 px.
  They still share the estimator and the sharp-tile gate with the training edges.
- On a tilted subject one similarity per plane cannot satisfy both kinds of content.
- The merge takes each plane's fine detail from its sharp tiles, and the guided solve
  moves planes there by a median 2.4 px (p90 4.3). Only a render can say which
  placement the merge prefers: the Q6 check and the crops below.

### Where the merge consumes placement: Q6 check and crops (MEASURED)

Two renders of the new stack (`stack --srgb`, `STREHL_PIXEL_SHIFT=remosaic`,
`STREHL_PLACEMENT_CHECK=on`), each with the merge solving its own map into its own cache:

- **none:** nothing else set. Its cached map is the default sidecar byte for byte
  (`EADB9FD7...`).
- **guided:** `STREHL_GUIDE_ALIGN=on`. Its cached map is the `strehl align` guided sidecar
  byte for byte (`6A1CFADD...`), so the merge's own path and `align` agree.

| Placement check, plane px | none | guided | Paired guided - none, 95 % interval |
| --- | --- | --- | --- |
| Near-focus tiles: median / p90 \|d\| (n 51,257 / 51,135) | 0.577 / 2.120 | 0.519 / 1.990 | -0.037 [-0.039, -0.035] (n 46,465) |
| In-focus tiles: median / p95 (n 2,526 / 2,524) | 0.157 / 0.768 | 0.147 / 0.737 | -0.013 [-0.017, -0.009] (n 1,760) |
| Near-focus rms | 1.660 | 1.656 | - |
| Frames scored, in focus | 197 | 187 | - |

[placement-summary.json](summaries/placement-summary.json) holds the numbers.

- Near-focus readings are a frame against the frames the merge took there: the local
  incoherence that ghosts and doubles edges. The guided map lowers it a little, and
  consistently: 10 % at the median, 6 % at p90.
- The gauge is each render's own merged result, so the two arms are measured against
  different references. Q6 records that this instrument reads relative disagreement,
  not absolute placement. Ten fewer frames reached the in-focus acceptance in the guided
  render (187 against 197).

Matched native crops ([crops/](crops/), [crops.json](crops/crops.json)):

- Four 400 px windows of the full-resolution sRGB renders.
- Chosen where the renders differ most after content registration (phase correlation
  within +-96 px; the guided map moves the output frame itself by a median (2, 2) px
  and up to about 10 px).
- One display transform for both (16 to 8 bit, /257), with the difference x8.
- Origins: none (6904, 1504) / guided (6896, 1514); (6104, 1504) / (6100, 1514);
  (5104, 1704) / (5104, 1712); (7304, 1904) / (7294, 1912).
- The windows are on the glinting upper wing, where the guided solve moves planes most.
  Viewed side by side, no doubling, ghost or seam appears or disappears.
- The differences are a residual sub-pixel shift and scale of the whole window: edges
  light up in the x8 difference uniformly, not at depth boundaries. So at native scale
  the change is the output frame's own placement, not a visible sharpening (ARGUED from
  the crops; no acutance metric was run).

| Crop | none | guided | difference x8 |
| --- | --- | --- | --- |
| 0 | ![](crops/crop0-none.png) | ![](crops/crop0-guided.png) | ![](crops/crop0-diff-x8.png) |
| 1 | ![](crops/crop1-none.png) | ![](crops/crop1-guided.png) | ![](crops/crop1-diff-x8.png) |
| 2 | ![](crops/crop2-none.png) | ![](crops/crop2-guided.png) | ![](crops/crop2-diff-x8.png) |
| 3 | ![](crops/crop3-none.png) | ![](crops/crop3-guided.png) | ![](crops/crop3-diff-x8.png) |

## Conclusions

- **MEASURED:** Guide frames register to the planes with the engine's own estimator once
  the guide edges use a denser grid and a stack-relative sharpness gate: 768 of 1016
  plane edges on 21 tiles, 31 of 31 guide-to-guide edges. A planted transform is read
  back to 0.5 % of scale and 0.01 px. The relabel and wrong-position placebos do not
  help.
- **MEASURED:** The before and after sweeps measure the hour's thermal walk directly and
  consistently: 0.83 mrad of rotation, about 250 ppm and (-2.7, +1) px, 5 px at the
  corner, the same at every focus position. It is the first independent measurement of
  the walk on record, and it needs only seven guide-to-guide edges.
- **MEASURED:** The guided solve places planes differently where the merge takes their
  detail: median 2.4 px at their sharp tiles (all guides).
  - It is far more consistent with independent guide frames: before-trained, scored on
    the after sweep, 2.95 -> 1.84 px.
  - It is less consistent with the ladder's long edges: span-32 3.63 -> 5.35 px.
  - In the render, frames agree slightly better with what the merge took near focus
    (median 0.577 -> 0.519 px).
  - The crops show no visible change.
- **MEASURED:** The rotation track straightens by about 20 % (line rms 0.46 -> 0.37
  mrad), but its bend stays. 0.83 mrad of the 2.2 mrad end to end is the time walk.
- **ARGUED:** On a tilted subject the two holdouts favour their own content. The sharp
  content, which the merge consumes, favours the guided solve; the render's near-focus
  coherence agrees, but by 0.04 px, under any visible threshold here.
- **Not shown:** that the render improves visibly; a second subject; the CPU fold; any
  timing.

## Recommendation for the desktop: (b), an optional per-stack toggle, not a default

- **Wire now:** read the walk. When a stack has before and after sweeps, the seven
  same-position guide-to-guide edges give the capture's walk (rotation, scale, shift,
  corner px), consistent to 0.05 mrad across positions. That is cheap (seven pairs of
  f/22 frames) and a direct capture-quality readout.
- **Wire as an off-by-default per-stack toggle:** "Align to guide frames"
  (`STREHL_GUIDE_ALIGN=on`), shown only when `<stack>/guide/guide.json` exists.
  - For: it is the better placement on the content the merge consumes, by the
    independent cross-sweep score, and marginally by the render's own coherence.
  - Against: the visible gain is not shown, and it disagrees with the ladder's long
    edges by about 1.4 px at the span-32 holdout.
  - Cost: about 2.5 times the ladder's correlation work (below), untimed.
- **Default-on candidate:** no, not until a render shows a visible difference on a
  subject where alignment errors show (a deep, untilted subject, or the dragonfly with
  its 6.5 px held-out), and rule 51 timings exist.

## Timing protocol for the orchestrator (rule 51)

The cost is all in alignment. With the switch off, no guide code runs: the default path
is byte-identical, and the hook is a `None` branch per decoded frame.

With it on:

- 14 guide frames are decoded and their pyramids built: 14 decodes.
- Each plane's tile energies are computed on the decoder thread: 384 tiles of 128 px, a
  separable difference of Gaussians.
- 1016 plane-guide pairs are measured on 384 tiles each, about 390,000 tile
  correlations. The ladder is 1593 pairs on 96 tiles, about 153,000. So expect about
  2.5 times the ladder's correlation work, on the decoder threads, overlapped with the
  ladder.
- 31 guide-to-guide pairs.
- The refits and the solve are negligible.
- A capture whose ladder came from the edge journal (`strehl follow`) has every plane
  decoded once more for the guide edges ("decoding N planes the ladder did not" on
  stderr). That is the extra-files-read case the owner must accept. A later round could
  measure guide edges in `strehl follow` during capture, against the before sweep.

Commands, on an idle machine, with the same binary for each arm:

```powershell
# arm off, then on; first render (no cached map), both folds
foreach ($fold in 'on','off') {
  foreach ($guide in 'off','on') {
    Get-ChildItem env: | ? Name -like 'STREHL_*' | % { Remove-Item "env:$($_.Name)" }
    $env:STREHL_PIXEL_SHIFT='remosaic'; $env:STREHL_FOLD_TRACE='1'
    $env:STREHL_CACHE_DIR="C:\strehl-scratch\n3-time\$fold-$guide\cache"; $env:STREHL_EDGE_JOURNAL='off'
    if ($fold -eq 'off') { $env:STREHL_GPU_FOLD='off' }
    if ($guide -eq 'on') { $env:STREHL_GUIDE_ALIGN='on' }
    Measure-Command { target\release\strehl.exe stack D:\StrehlCaptures\stack-1795947971615-23060 --srgb --out C:\strehl-scratch\n3-time\$fold-$guide\render.tif }
  }
}
```

- Also time `strehl align <stack> --out <x>` with and without `STREHL_GUIDE_ALIGN=on`:
  the alignment phase alone.
- Repeat once with the edge journal on, after `strehl follow` has journalled the ladder
  (the decode-again case).
- A typical stack without guide frames costs nothing: the switch is on but no record
  exists, and the stderr line says so. Check that its wall time equals the off arm's.

## Files

- Code: `crates/strehl-cli/src/guide-frames.rs`, `guide-align.rs`,
  `guide-align-tests.rs`, `align_cmd.rs` (module declarations, the frame hook, the
  `align` and merge-side wiring, the key), `merge_cmd/placement-check.rs` (the guard);
  `scripts/check-defaults.py` (nine rows).
- Scripts: `n3-align.ps1`, `n3-render.ps1`, `analyse.py`, `closure.py`,
  `cross-score.py`, `placement-summary.py`, `crops.py`.
- Records:
  - `summaries/` holds `analyse.py`'s summaries of every report: new stack
    `both-24x16`, `before-24x16` (before sweep only, run before the after sweep existed,
    from a copy of the record), `both-12x8`, `placebo-offset1500`; wing `24x16`,
    `12x8`.
  - `summaries/closure-both-24x16.json` and `placement-summary.json`.
  - `old-stack-guide.json` is the wing's guide record.
- Cleanup: the reports themselves (1-3 MB each, with every plane's tile energies), maps,
  caches and renders under `C:\strehl-scratch\n3-out` were deleted after the summaries
  were written, and so was `target`. Nothing under `D:\StrehlCaptures` was written.

## Builds used

- First N3 build, SHA-256 `E86199F3...343BD8DBF5`: the wing's default sidecar byte
  identity, and the first report (the dropped guide-ratio gate).
- Interim build with `STREHL_GUIDE_GRID` (default still 12 x 8): the wing's default
  render byte identity, and the wing's 12 x 8 and 24 x 16 reports.
- Evidence build `D647FD32...1AA66D98`: the new stack's reports, maps, renders and default
  byte identity.
  - The before-sweep report (`R-before-24x16`) came from the build just before it, which
    differs only in the placement-check guard.
  - After it, only rustfmt and two doc links changed. That final tree builds to SHA-256
    `19313AEC...7A2115B2`; its guide, placement-check and align tests pass (42).
- Every build between them changed only guide code behind the switch, and the default
  map was byte-identical to the baseline's at each check.
