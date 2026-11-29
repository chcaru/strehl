# q2-rotation-2026-11-28: constraining the solve's rotation (survey Q2)

Allocation: `q2-rotation-2026-11-28` in the
[milestone ledger](../../docs/agents/milestone-ledger.md). Author-run; not
independently reviewed.

## Question

The survey ([Q2 and section 3.8](../../docs/proposals/2026-11-improvement-opportunities.md))
found that the global solve gives the 2026-11-26 dragonfly a rotation shaped like a V about
the reference plane (+4.1 mrad at plane 0, 0 at plane 75, +0.9 at plane 150). A lens that
only refocuses cannot produce that. The held-out corner error is 6.5 plane px, above the
engine's own 4.0 px "usable" line. The survey asked: constrain rotation to zero, or to a
slow drift, and see what the held-out error does. The same question was asked of the
2026-11-28 wing, which had no held-out figure.

Prior art: SYNTHESIS fact 17 (a 4-parameter similarity, rotation kept as a tripod-flex
guard); M110 and BUILD-SHARP (the second-difference track prior, `STREHL_SMOOTH`, on at
lambda 1, which already penalises the rotation track's curvature weakly); M10/M86 (the
held-out protocol: test on span >= 40 edges with >= 12 tiles); rule 6 and its M103
amendment (end-to-end and long-span numbers are not per-frame placement; short edges are
biased and load-bearing; plants must carry curvature); Q6 (the placement instrument,
`STREHL_PLACEMENT_CHECK`, needs a render).

## What was built (default off)

- `strehl-core` `align.rs`: `RotationModel {Free, Zero, Linear, Drift(w)}` and
  `solve_global_in_component_with_rotation`. `Free` returns
  `solve_global_in_component` unchanged. The other models solve the `A` block as a real
  least squares over `Re(A)` and a constrained `Im(A)`, which is `s sin(theta)`, the
  rotation to well under 1 % at these scales. `Zero` sets `Im(A) = 0`. `Linear` sets
  `Im(A_k) = beta (k - gauge)`. `Drift(w)` adds second-difference rows of weight `w` times
  the corner radius. The `B` block, the edge rows, the track prior and the IRLS weights
  are the ordinary ones. Unit tests (`rotation-model-tests.rs`, curved plants):
  - `Free` is bit-identical to the ordinary solve.
  - The real reformulation with `Im(A)` free reproduces the complex solve.
  - `Zero` recovers a rotation-free truth exactly.
  - Failing input: on the dragonfly-shaped V plant, `Free` fits to 5e-13 px, while
    `Zero` leaves 0.58 px and `Linear` 0.70 px of median edge residual (also 0.58 px
    under the production options).
  - `Linear` recovers a linear drift exactly.
  - A heavy `Drift` reaches `Linear`.
- `strehl-cli`:
  - `STREHL_ALIGN_ROTATION` (`free` | `zero` | `linear` | `drift=<w>`; anything else is
    an error). It is read by `strehl align` and by the merge's own solve. It is hashed
    into the solve key only when set, and the constrained arm's sidecar note names it.
  - `STREHL_ALIGN_EDGES_OUT=<path>` (`strehl align` only) writes the placements, every
    edge's residual and the held-out rows as JSON. The report also carries a second,
    report-only holdout (span >= 32, >= 12 tiles), labelled as not M10's protocol.
  - `strehl align` now aligns member 1 of each plane when `STREHL_PIXEL_SHIFT` is set:
    the frame set a four-shot render aligns. Before, it solved every RAW in the directory.
  - Both switches are declared in `scripts/check-defaults.py`.

Non-perturbation (VERIFIED, `nonperturb.ps1` in scratch, hashes below):
- On the dragonfly, three sidecars are byte-identical (SHA-256 `2443FB03...801A17B5`):
  the switch unset with no report, `STREHL_ALIGN_ROTATION=free` with the report, and the
  free arm.
- The free arm's sidecar is byte-identical to the map the installed build cached for the
  owner's render, on both stacks (`%LOCALAPPDATA%\strehl\warpmaps\stack-1795713444768-14989-5411e1dd28f6da04`
  and `...stack-1795860804269-14989-87b7c28bd2ef8f8f`).
- So the default solve is unchanged, and `align` now solves the render's frame set.

## Method

- Binary: `target/release/strehl.exe`, SHA-256 `1f74ed7c...6fff8603`. Built from HEAD
  `5869d0961` plus this change. The working tree also held other agents' uncommitted tone
  and develop edits, which are not on the `align` path.
- Command per arm, from `run-arms.ps1` with every `STREHL_*` variable cleared first:
  - `strehl align D:\StrehlCaptures\<stack> --out <arm>\warpmap.txt`
  - Environment: `STREHL_PIXEL_SHIFT=remosaic`, `STREHL_CACHE_DIR=<arm>\cache`,
    `STREHL_ALIGN_EDGES_OUT=<arm>\edges.json` and the arm's `STREHL_ALIGN_ROTATION`.
  - `STREHL_WARPMAP` was set to the arm's own sidecar for a later render; `align` does
    not read it.
  - Defaults: spans `1,2,4,8,16,32,64,96,128`, reference = middle plane, unit weights,
    track prior lambda 1 / huber 1 px, threads 0 (32 logical cores).
- Inputs (read only):
  - Dragonfly: `stack-1795713444768-14989`, 151 planes, digest `f713af58e58cbfa5`,
    reference 75, 926 of 1008 pairs measured.
  - Wing: `stack-1795860804269-14989`, 216 planes, digest `00f0dd76ed7ca394`,
    reference 108, 1238 of 1593 pairs measured.
- The measured edges were identical in every arm on both stacks (`analyse.py`).
- No timings are claimed.
- Outputs:
  - `summary.json` (every number below), produced by `analyse.py` from the edge reports.
  - `per-plane.csv`: every arm's rebased rotation, scale and shift per plane.
  - `measured-edges.csv`: the pair fits, so a later solve needs no re-measurement.
  - `subject-disagreement-wing.json`.

## Results (MEASURED)

**Dragonfly, 151 planes.** Held-out is the median worst-corner error of held-out edges
against the solve trained without them. "Paired" is the arm's per-test-edge difference
from free, with a paired bootstrap 95 % interval (seed fixed).

| Arm | M10 held-out (n 44) | Paired vs free | Span >= 32 holdout (n 133) | Paired vs free |
| --- | --- | --- | --- | --- |
| free (default) | 6.517 | - | 3.622 | - |
| zero | 7.100 | +0.25 [-0.06, +0.60] | 4.115 | +0.60 [+0.31, +0.79] |
| linear | 6.214 | -0.36 [-0.59, +0.10] | 4.868 | +1.11 [+0.66, +1.54] |
| drift=30 | 6.468 | +0.02 [-0.02, +0.05] | 3.558 | +0.00 [-0.02, +0.02] |
| drift=1000 | 6.358 | -0.25 [-0.55, -0.13] | 3.875 | +0.21 [+0.07, +0.40] |
| drift=100000 | 6.214 | -0.36 (equals linear) | 4.868 | +1.11 (equals linear) |

Columns below:
- Rotation is per plane, rebased to the reference: plane 0 / reference / plane 150.
- "Line rms" is the rotation track's rms departure from its own best straight line.
- "Edge residual" is the median and p90 of all component edges against the full solve,
  with its sum of squares.

| Arm | Rotation, mrad | Line rms, mrad | Scale, ppm, first/last | Edge residual, px: median / p90 / sum sq | Median residual, span 1 / 8 / 32 / 64 |
| --- | --- | --- | --- | --- | --- |
| free | +4.10 / 0 / +0.89 | 0.786 | -8295 / +7896 | 0.919 / 4.21 / 7000 | 0.256 / 1.30 / 2.55 / 5.28 |
| zero | 0 / 0 / 0 | 0 | -8334 / +7870 | 0.719 / 5.54 / 12556 | 0.196 / 0.95 / 3.41 / 7.33 |
| linear | +0.92 / 0 / -0.90 | 0.002 | -8314 / +7811 | 0.768 / 5.36 / 10616 | 0.213 / 1.07 / 3.95 / 6.29 |
| drift=30 | +4.12 / 0 / +0.96 | 0.784 | -8303 / +7896 | 0.892 / 4.32 / 7139 | 0.221 / 1.33 / 2.59 / 5.33 |
| drift=1000 | +2.92 / 0 / +0.33 | 0.510 | -8315 / +7884 | 0.827 / 4.35 / 7770 | 0.204 / 1.18 / 2.80 / 5.87 |

Free reproduces the survey: +4.10 / 0 / +0.89 mrad, held-out 6.517 px, cycle floor
0.461 px.

**Wing, 216 planes.**
- M10's held-out cannot be computed in any arm. Only 7 span >= 40 edges were measured,
  all at span 64 and all on fewer than 12 tiles. Beyond span 32 the planes share almost
  nothing to correlate (median tiles per edge: 14 at span 32, 8 at span 64).
- The span >= 32 holdout:

| Arm | Span >= 32 holdout (n 141) | Paired vs free | Rotation first / ref / last, mrad | Line rms | Edge residual median / p90 / sum sq |
| --- | --- | --- | --- | --- | --- |
| free | 4.640 | - | +1.03 / 0 / -0.50 | 0.175 | 1.114 / 2.86 / 5418 |
| zero | 4.167 | -0.35 [-0.50, -0.23] | 0 | 0 | 1.119 / 3.06 / 6025 |
| linear | 4.380 | -0.14 [-0.30, -0.00] | +0.45 / 0 / -0.42 | 0.004 | 1.136 / 2.97 / 5913 |
| drift=30 | 4.643 | +0.00 [-0.01, +0.02] | +0.89 / 0 / -0.42 | 0.165 | 1.103 / 2.96 / 5527 |
| drift=1000 | 4.416 | -0.14 [-0.28, -0.00] | +0.65 / 0 / -0.18 | 0.074 | 1.121 / 2.98 / 5830 |

The wing's free rotation is not a V: it falls to -0.71 mrad at plane 163 and turns back.

## Independent checks

1. **The V is in the pair measurements, not made by the solve** (MEASURED,
   `summary.json` `measured_rotation_rate_profile`).
   - The direct, unsolved rotation rate of span 1-4 edges, binned along the dragonfly,
     changes sign between planes 60-74 (-0.006 mrad/plane) and 75-89 (+0.024). Before
     that it runs -0.010 to -0.022; after, +0.046 falling to +0.010.
   - These edges know nothing of the reference or the solve's gauge. The vertex sits at
     the reference because the reference is the middle plane and the measured rate turns
     there.
   - Long direct edges (span >= 64) also rotate: -0.080 mrad/plane left of the reference
     (n 3), -0.018 across it (n 87), +0.004 right of it (n 10).
   - On the wing the direct rate changes sign twice (negative to plane 30, positive to
     about 175, negative after).
   - So the survey's "a drift in time would not turn round at the reference plane" is
     answered: the turn is in the image content of the pairs. Its physical cause
     (image rotation, or a non-similarity change such as a tilted subject or off-axis
     vignetting fitted as rotation) is not established.
2. **Re-choosing the holdout reverses the verdict** (MEASURED).
   - On the dragonfly, the linear arm is better than free on M10's span >= 40 test set
     (-0.36 px, interval crossing 0) and much worse on the span >= 32 test set
     (+1.11 px, interval clear of 0). drift=1000 is better on one and worse on the other,
     both intervals clear of 0.
   - Only `zero` is consistently worse.
   - Short-span residuals fall under every constraint (span 1: 0.256 to 0.196 px for
     zero), but rule 6 forbids reading that as better placement. Short edges look best
     by residual while being worst by truth, and the constraint lets Huber down-weight
     the edges that carry the rotation.
3. **How much the choice moves pixels where the subject is** (MEASURED placement
   difference, not error).
   - Dragonfly, zero against free: median 0.08 px at the centre (max 0.42), 1.06 px at
     half the corner radius (max 6.19, plane 0) and 2.02 px at the corners (max 11.97).
     No full-frame overview of this stack was available, so subject tiles there are not
     located.
   - Wing, at 666 subject tiles (128 px plane tiles; mask from the resized overview
     `../improvement-opportunities-2026-11-28/outputs/stack-2026-11-28-product-tone.png`,
     orientation level; the wing reaches both bottom corners):
     - zero moves the subject by median 0.28 px, p90 0.87, max 2.8, and moves at least
       one subject tile by more than 1 px in 54 of 216 planes.
     - linear moves it by median 0.13 px, max 1.6 (18 planes).
     - drift=30 moves it by at most 0.38 px.
   - These are differences between two placements. Which arm is right at the subject
     cannot be read from them.

## Conclusions

- **MEASURED:**
  - Fixing rotation at zero does not lower the dragonfly's held-out error. M10's figure
    goes 6.517 to 7.100 px (paired +0.25, n.s.) and the span-32 holdout 3.62 to 4.12
    (paired +0.60, significant).
  - A linear drift lowers M10's figure to 6.214 px but raises the span-32 holdout to
    4.87 px.
  - No arm brings the dragonfly under the 4.0 px line on M10's protocol.
- **MEASURED:** On the wing every constraint lowers the span-32 holdout (zero by 0.35 px,
  interval clear of 0). M10's held-out is unmeasurable there in every arm.
- **ARGUED:** The held-out corner error is a long-span-edge statistic. It reads the
  corners of long edges, and the arm that wins depends on which long edges are held out.
  A lower held-out error is not by itself evidence of better placement where the merge
  consumes it (rule 6, M103). Nothing here measures per-frame placement at the subject.
- **ARGUED:** The V is not an artefact of the solve or its gauge. The pair measurements
  carry a rotation rate that changes sign mid-stack, which the solve integrates. So
  "a lens cannot do this" says the measurements contain something the 4-parameter model
  calls rotation. It does not say the solve is wrong to follow them.
- **Not recommended:** changing the default. No arm improves both holdouts on the
  dragonfly, and the default stays free (`STREHL_ALIGN_ROTATION` unset).

## Left open

- Score per-frame placement where the merge consumes it.
  - Render the wing (and the dragonfly) twice with Q6's `STREHL_PLACEMENT_CHECK=on`: once
    with the free map and once with the zero (or linear) map, each through its own
    `STREHL_WARPMAP` and `STREHL_CACHE_DIR`.
  - The maps were written to scratch and deleted. Re-create them with `run-arms.ps1`'s
    command.
  - Not run here: the task was alignment only, and renders were refused for Q6.
- Find what makes the measured rotation rate turn.
  - Tile-level fits on a few span 1-4 pairs either side of plane 75 would show whether
    the rotation is uniform (a real image rotation) or the fit absorbing a non-similarity
    field.
  - A non-similarity field could come from a tilted subject, or from the off-axis
    pupil's vignetting moving the sharp region (survey Q7, Q12).
- Give the wing a long-span held-out figure: the capture would need more planes sharing
  content beyond span 32, or the protocol a shorter test span (span-32 figures above).

## Files

- `analyse.py`: summary, per-plane and edge CSVs from the edge reports
  (`python analyse.py <runs-root> .`); its stdout is `analyse-stdout.txt`.
- `subject-disagreement.py`: arm placement differences at subject tiles
  (`python subject-disagreement.py <runs-root> stack-1795860804269-14989 <overview.png> subject-disagreement-wing.json`).
- `run-arms.ps1` and `nonperturb.ps1`: the exact run scripts (they write under `C:\strehl-scratch\q2\`).
- Code: `crates/strehl-core/src/align.rs` (`RotationModel`, `solve_a_rotation`),
  `crates/strehl-core/src/rotation-model-tests.rs`, `crates/strehl-cli/src/align-rotation.rs`,
  `crates/strehl-cli/src/align_cmd.rs`, `crates/strehl-cli/src/lib.rs`
  (`four_shot_align_frames`).

Cleanup: the scratch maps, edge reports, caches and logs under `C:\strehl-scratch\q2\`
were deleted after the summaries were written, and so was `target\release`. Nothing
under `D:\StrehlCaptures` was written.
