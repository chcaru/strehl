# Strehl: the four-shot zipper and the site-lift fold (fix spec)

**Status:** Implemented, default on (W1-W7, 2026-12-06: `ebdacfa16`, `7be711ded`, `9dc07aa0f`
and the W7 commit). Every W5 acceptance row holds and W6 stays under its stop line; results,
timings and the deviations from this text are in
[the experiment record](../../experiments/opportunities-impl-2026-12-05/README.md#the-site-lift-implemented-2026-12-06).
The text below is the spec as handed over.
**Date:** 2026-12-06.
**Origin:** the owner's report of a green/yellow column zipper on the dark side of bright edges in
exposure-ladder renders ("please fix"), then: plan the proper fix, do not implement it.
**Written against:** `main` at `f0f6f8eca`.
**Evidence:** [the experiment record](../../experiments/opportunities-impl-2026-12-05/README.md#the-ladder-zipper-what-it-is-and-what-it-is-not)
and the scripts under `experiments/opportunities-impl-2026-12-05/analysis/` named in section 9.
**Corrects:** commit `f0f6f8eca`, which recorded that every single frame carries the alternation.
That reading was an artefact of the metric (section 1.1).

Claims are labelled MEASURED / DERIVED / ARGUED / UNVERIFIED as the repository requires.

## 1. What is wrong

Four-shot (pixel shift) stacks fold twelve planes per frame: each colour at each of the four
photosites of a quad. A period-2 pattern, one photosite wide, appears in the merged picture where
the fold hands over between frames across a steep brightness ramp. The clearest case is the dark
side of a bright edge, where a defocused frame's glow falls away over a sharp frame's dark
surface. At a vertical edge it is a column alternation, at a horizontal edge a row alternation.

MEASURED on the ladder scarab (`D:/StrehlCaptures/stack-1796555766941-2293`, 135 planes, 1/15 s
and 1/125 s highlight groups), restoration off, box "site 3 dark side" (master x 4955-4995,
y 4590-4670), column alternation as a fraction of the local level, R / G / B:

| Render | Column alternation | Note |
| --- | --- | --- |
| One frame alone (`STREHL_ONLY_FRAME=86`) | -0.1 % | the frames are clean |
| Merge, ladder off | -0.35 / -0.30 / -0.34 % | |
| Merge, ladder on (the default) | -2.31 / -2.02 / -2.50 % | the visible zipper |
| Merge, ladder on, `STREHL_HULL=unclamped` | -22.7 / -17.1 / -34.0 % | what the fold really makes |

The frames do not carry it and the merge does, so the fold creates it. The input-range hull clamp
hides most of it. ARGUED: the ladder shows more of it because its fused frames carry an unclipped,
steeper glow and a wider input range, so the clamp removes less.

### 1.1 The earlier reading was a metric artefact

`mean((-1)^x v)` reads half the slope of any ramp as "alternation". MEASURED control: a clean
exponential falloff of 16 % per photosite reads +8.0 % with it. The single-frame figures in
`f0f6f8eca` (3 %, 8-10 %) were ramps. The replacement, `analysis/period2.py`, is the demodulated
second difference `(-1)^x * ([-1/4, 1/2, -1/4] along x) v`: a planted 5 % alternation reads 0.0501
and every straight ramp or exponential reads 0.0000 (`python period2.py control`). Its blind spot:
on a sharp real edge or a thin line the second difference is the structure itself, so blocks on
glints read high in every arm. Decide those with crops.

### 1.2 Cause

DERIVED, then confirmed by the prototype and its placebo. The four site planes of one colour are
the same image sampled half a photosite either side of the quad centre. The fold weighs all twelve
planes of a frame with one weight map per band, computed from the luma at the quad centre. Write
the merged value at a site as `sum over frames of w_f * v_f`. The difference between two
neighbouring sites of the merge is then `sum of w_f * (difference of v_f)`. The true difference of
a weighted blend also contains `sum of (difference of w_f) * v_f`, the change of the weights over
that half photosite, and the fold has no such term: both sites got the same weight. The missing
term is large where the weights change quickly and the frames disagree by a lot, which is the
hand-over between a glow and a dark surface. The error has opposite sign on the two sites of each
pair, so it alternates with period 2.

Ruled out (MEASURED on this stack with `strehl pixel-shift <capture> --json <path>` and a direct
RAW fit of plane 87's members): member misregistration (residual median 0.062 px, p90 0.117;
green witness pair shift median 0.068 px, max 0.183), member gain mismatch (at most 0.2 % after
the gains the pipeline already divides out), black offsets (at most 0.4 DN), row banding. The
earlier arms that left the zipper in place (assembly, residual compensation, GPU against CPU,
variance, log folds, per-level hull) are in the experiment record.

## 2. The fix in one paragraph

Fold each colour's four site planes in a different basis ("site lift") and undo it after the
fold. Per quad, replace the four site values by their mean `LL` and three details `LH` (x), `HL`
(y), `HH` (diagonal). Subtract from the details the part that the smooth mean image itself
predicts: its gradient, and its mixed second difference for `HH`. Fold those twelve planes exactly
as today, with the same weights. After the collapse, add the prediction back **from the merged
`LL`** and invert the change of basis. The merged `LL` is itself a weighted blend, so its gradient
contains the missing weight-change term, and the site differences come out consistent with the
merged picture. Weights, election, noise model and hull bounds do not change.

## 3. Evidence for the fix

CPU prototype `analysis/site-lift-prototype.py` (env `STREHL_TMP_SITE_LIFT`), CPU fold
(`STREHL_GPU_FOLD=off`), ladder on, restoration off, the scarab stack above. All MEASURED
2026-12-06. Column alternation of the box, fraction of level.

| Arm | Site 3 dark side, column, R / G / B | Same box, green row and checker |
| --- | --- | --- |
| Baseline | -2.31 / -2.02 / -2.50 % | row +0.22 %, checker -0.02 % |
| Placebo `haar` (change of basis, no prediction) | -2.31 / -2.02 / -2.50 % | master equals baseline, max difference 0.0000 |
| `on` (gradient prediction) | -0.02 / -0.02 / -0.00 % | row +0.07 %, checker +0.03 % |
| **`on-hh` (the specified variant)** | -0.02 / -0.02 / -0.01 % | row +0.12 %, checker 0.00 % |
| `on5` (5-tap gradient) | +0.11 / +0.09 / +0.14 % | row +0.07 % |
| `on-mc` (limited slope) | -0.60 / -0.53 / -0.64 % | |
| Baseline, unclamped | -22.7 / -17.1 / -34.0 % | |
| `on`, unclamped | -1.7 / -1.3 / -2.5 % | |
| `on5`, unclamped | -0.5 / -0.35 / -0.7 % | |
| `on-mc`, unclamped | -3.6 / -2.7 / -5.3 % | |

The placebo is the causal control: a change of basis alone changes nothing (the fold is linear in
the planes for given weights), so the whole effect belongs to the prediction step.

Other boxes, green column, baseline to `on-hh`:

| Box (x0, y0, x1, y1) | Level | Baseline | `on-hh` |
| --- | --- | --- | --- |
| dark C (1872, 3488, 1888, 3520) | 0.0008 | -23.6 % | -2.6 % |
| dark D (5552, 1248, 5568, 1280) | 0.0009 | +25.6 % | -0.2 % |
| line site (4836, 2174, 4852, 2186) | 1.43 | +1.5 % (checker +2.2 %) | +1.3 % (checker +2.1 %): real line texture, kept |
| glint A (3856, 1168, 3872, 1184) | 0.0012 | +7.4 % | +28.7 %: see section 8 |
| glint B (6000, 3312, 6016, 3328) | 0.031 | +16.1 % | +22.9 %: see section 8 |

Whole frame, `on-hh` against baseline: 1.6 % of green photosites change by more than 1 %, 0.2 % by
more than 5 %. Census of 16-photosite blocks whose green alternation exceeds 3 / 6 / 12 % of level
(`period2.py map`): column 894 / 171 / 19 becomes 698 / 113 / 8, row 445 / 69 / 6 becomes
320 / 48 / 4; the remainder is real texture. One frame alone
(`STREHL_ONLY_FRAME=100`) is identical with the lift on, max difference 0. Crops at 6x: site 3
shows column stripes beside the edge in the baseline and none with the lift; the three 64 px
blocks that differ most over the frame show no new pattern.

Does it cost real detail? Power spectrum of four texture crops, `on-hh` against baseline: bands up
to 0.35 cycles per photosite agree within 2 % in three crops and 4 % in the darkest; above that
the power falls in two crops (0.35-0.42: 7 and 13 %; 0.47-0.50: 24 and 40 %), is unchanged in the
brightest and mixed in the darkest (level 0.003). MEASURED. A spectrum cannot tell a removed
alternation from removed detail, so this was settled with a known truth: two synthetic frames at
one brightness, each sharp on one half, with texture of period 2.9 photosites (above the quad
Nyquist, so it lives in the differences between sites). The merge's rms distance from the sharper
frame across the hand-over, as a fraction of the texture's rms, is 0.0010 without the lift and
0.0013 to 0.0015 with it; for a 6-photosite texture 0.0054 and 0.0043 to 0.0045. The fitted detail
gain in the hand-over is 0.8492 and 0.8491. MEASURED on the prototype. DERIVED: the lift adds a
term proportional to the weights' gradient times the frames' disagreement in `LL`; where one
frame wins, or the frames agree, it changes nothing.

Synthetic known truth (`analysis/site-lift-known-truth-test.rs`; two analytic frames, a smooth
glow handing over to a textured dark frame, both free of any period-2 pattern): the merge reads
0.0052 (one octave of texture) and 0.0088 (four octaves) without the lift, and 0.0001 to 0.0006
with it. The test fails on `main` (exit 101, "0.0052267658"), passes with the prototype `on-hh`
(exit 0), and fails again with the placebo `haar` (exit 101, "0.0052267457"). The detail test in
the same file passes on `main` and with the prototype. MEASURED.

## 4. Design

### 4.1 Slots

A twelve-plane merge holds, per quad, the planes in this order (`merge_cmd::BAND_PLANE_OFFSETS`
then `align_cmd::CARRIED_SITES`):

| Slot | Site (dx, dy) | Colour | | Slot | Site | Colour |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | (0, 0) | red | | 6 | (1, 0) | red |
| 1 | (1, 0) | green | | 7 | (1, 0) | blue |
| 2 | (0, 1) | green | | 8 | (0, 1) | red |
| 3 | (1, 1) | blue | | 9 | (0, 1) | blue |
| 4 | (0, 0) | green | | 10 | (1, 1) | red |
| 5 | (0, 0) | blue | | 11 | (1, 1) | green |

Per colour, the slots of sites (0,0), (1,0), (0,1), (1,1), in that order:

```rust
/// Slots of one colour's four sites, in site order (0,0), (1,0), (0,1), (1,1).
pub const SITE_LIFT_SLOTS: [[usize; 4]; 3] = [[0, 6, 8, 10], [4, 1, 2, 11], [5, 7, 9, 3]];
```

The constant lives in `strehl-core` beside the fold. A test in `strehl-cli` must derive the same
table from `BAND_PLANE_OFFSETS`, `align_cmd::rggb_channel_index` and `CARRIED_SITES` and compare,
so a change of plane order cannot silently break the lift. While lifted, a colour's slots hold
`LL, LH, HL, HH` in that same order: green's `LL` is in slot 4, `LH` in 1, `HL` in 2, `HH` in 11.

### 4.2 Forward (per frame, before the planes are decomposed)

For each colour, with `a, b, c, d` the values of its four slots at one quad, all in `f32`, the
operations in exactly this order:

```text
ll = 0.25 * (((a + b) + c) + d)
lh = 0.25 * (((b + d) - a) - c)
hl = 0.25 * (((c + d) - a) - b)
hh = 0.25 * (((a + d) - b) - c)
```

Then, once `ll` exists for the whole plane, with `xm = max(x-1, 0)`, `xp = min(x+1, w-1)`,
`ym`, `yp` likewise (quad indices of the level-0 plane, edges replicated):

```text
gx  = 0.5 * (ll[xp, y] - ll[xm, y])
gy  = 0.5 * (ll[x, yp] - ll[x, ym])
gxy = ((ll[xp, yp] - ll[xm, yp]) - ll[xp, ym]) + ll[xm, ym]
lh  = lh - 0.25 * gx
hl  = hl - 0.25 * gy
hh  = hh - gxy / 64.0
```

Why these constants (DERIVED): neighbouring sites are half a quad apart, so a smooth image with
gradient `gx` per quad gives `lh = gx / 4`, and a mixed second difference over plus and minus one
quad gives `hh = gxy / 64`. Every constant is a power of two, so each product is exact and the
result depends only on the order of the additions above. That is what makes the CPU and GPU agree
bit for bit; keep the order.

### 4.3 Inverse (once, after the collapse, on the merged planes)

With `ll, lh, hl, hh` the collapsed slots of one colour, before any hull clamp:

```text
lh = lh + 0.25 * gx          (gx, gy, gxy from the MERGED ll, same expressions as 4.2)
hl = hl + 0.25 * gy
hh = hh + gxy / 64.0
a  = ((ll - lh) - hl) + hh
b  = ((ll + lh) - hl) - hh
c  = ((ll - lh) + hl) - hh
d  = ((ll + lh) + hl) + hh
```

`a, b, c, d` go back into the colour's four slots. Everything downstream of the finish sees site
planes exactly as today.

### 4.4 The hull stays a statement about the site planes

- The bounds `lo`, `hi` are taken from the planes **as supplied**, before the lift, as today.
- The clamp is applied **after the inverse**, per slot, against those bounds.

Clamping in the lifted basis is wrong: the prototype's first version did it and produced a
two-photosite staircase at site 3 (-3.1 %). The clamp is strongly active there.

### 4.5 What does not change

The luma, the variance, the election and every weight (computed from the supplied planes, before
the lift); `frame_beta`; the hull bounds; the accumulators' shapes and how chunks are absorbed
(sums of lifted coefficients add like any others); the finish plan and blend maps; the planes
returned by the finish. No new buffers are needed on either fold.

### 4.6 When it applies

`site_lift = planes == 12 && BandMerge::config_refusal(cfg).is_none() && switch`.

- Twelve planes only. Four-plane (Bayer) and other merges are untouched and must stay bit
  identical.
- `config_refusal` is the default-route predicate the GPU fold already uses. It excludes the
  per-level hull (its bounds are per slot and per level, which the lift cannot honour) and the
  research features that read the planes' pyramids. On a refused twelve-plane configuration the
  lift is off; say so once on stderr.
- Hold the decision in the `BandMerge` (a field set at construction, an accessor
  `pub fn site_lift(&self) -> bool`, and `pub fn with_site_lift(self, on: bool) -> Self` for tests,
  which asserts twelve planes and no frames folded). Both executors read it from the merge, so a
  stack folded partly on the device and partly on the host cannot disagree. Do not add a field to
  `MergeConfig`: it has about a hundred literals.
- Switch: `STREHL_SITE_LIFT` = `on` | `off`, read once (the `hull_default()` / `OnceLock`
  pattern), anything else an error. It starts **off** and is flipped to on in the last work item.
  Declare it in `scripts/check-defaults.py`.

## 5. Work items, in order

Each item ends with its checks passing. Commit per item with `git commit -- <paths>`.

### W1. Core: the transform and the CPU fold

`crates/strehl-core/src/pyramid.rs`.

1. `site_lift_forward` / `site_lift_inverse` as functions over four `&mut [f32]` level-0 planes of
   one colour plus `(w, h)`, in place, rows in parallel. The prediction pass reads `ll` only and
   writes the other three, so it is safe in place after the change of basis.
2. `Pyramid::build_in_place(&mut self, ws)`: `build` for a source that already sits in
   `self.data[0]`. Reduce `data[0]` into `data[1]`, then run the same difference loop with
   `base: None` at level 0 (`expand_subtract` already does `dst -= expand(src)`). It must give the
   bits `build(src)` gives.
3. `PlaneCache::ensure` (line 4727): when the merge lifts, write each colour's lifted planes
   straight into `pyramids[slot].data[0]` (change of basis, then prediction), then
   `build_in_place` all twelve in parallel with their workspaces. No allocation per frame and no
   extra plane storage: the prototype's twelve `Vec`s per frame are not acceptable. The caller's
   planes stay untouched, so the hull section ("4.", line 3652) keeps reading the supplied planes.
4. `finish_with_report` (line 4291): when lifting, resolve and collapse every plane without the
   final per-plane clamp, run the inverse per colour, then clamp each plane against
   `self.lo[c]` / `self.hi[c]`. Any clamp count in the report is counted at that final clamp.
5. Every other reader of the accumulators: grep `resolve_soft_numerator`, `.num[`, `.usum[` in
   `strehl-core`. A reader that turns one slot into a picture needs W4's treatment.

Checks: tests T1 to T5 and T10 (section 6); `cargo test --locked -p strehl-core`; clippy with
`-D warnings`. Do not run `cargo fmt -p strehl-core` (the crate is not fmt-clean): format only the
lines you touch.

### W2. GPU fold and finish

`crates/strehl-gpu/src/fold.wgsl`, `crates/strehl-gpu/src/lib.rs`.

1. Two kernels. `SiteHaar`: four plane offsets and a direction flag, per quad, in place (4.2's
   first block or 4.3's last block). `SitePredict`: the `ll` offset (read), three plane offsets
   (read and written), `w`, `h` and a sign; 4.2's second block with the sign applied as `+` or `-`.
   Model them on `luma` and `clamp_hull`; use `clampi` for the edges; follow the file's existing
   rules against contraction even though the constants make contraction harmless here.
2. `GpuFold::record_fold` (line 2026): after the `Kernel::Hull` loop and before the planes'
   `rec.laplacian(...)`, per colour: `SiteHaar` forward, then `SitePredict` with sign minus, on
   `plane_lv[slot][0]`. `Luma`, `Pack`, `Variance`, `HlVariance` and `Hull` have all run by then.
   Six small dispatches per frame, none on the host thread.
3. `GpuFold::finish_planes` (line 3674): split the per-plane loop. First resolve and collapse
   every plane (as now, without `ClampHull`); then per colour `SitePredict` with sign plus and
   `SiteHaar` inverse on `plane_lv[slot][0]`; then `ClampHull` per plane.
4. The device reads the flag from the merge it folds for (`merge.site_lift()`), at the same place
   it reads the hull.

Checks: T6 and T7; `STREHL_FINISH_CHECK` on a real twelve-plane render with the lift on; a
four-plane stack renders bit identically to `main`.

### W3. Accumulator views

`crates/strehl-core/src/pyramid-observer.rs` (`AccumulatorObservation::coefficient`, line 70) and
`BandMerge::green_view_planes` (pyramid.rs line 2827) show green as the mean of slots 1 and 2.
While lifted those slots hold `LH` and `HL`. The green view of a lifted merge is slot 4 alone
(green's `LL`, the mean of the four green sites). Follow `new_device_finish(..., green_view)` and
`finish_chunk_partial` on the device so the same slot is read back. Check: the desktop's in-flight
view of a four-shot stack still shows a picture (drive it with `scripts/strehl-control.py` and its
`screenshot` command), and T8.

### W4. Switch, caches, register

1. `STREHL_SITE_LIFT` as in 4.6; `scripts/check-defaults.py` declares it.
2. Find every cache or journal key that covers a fold result (search how `STREHL_HULL` or the
   ladder switch enters render or journal identity in `strehl-cli`, and the desktop's shared
   cache). The lift state must be part of it. Check: render off, then on, with one
   `STREHL_CACHE_DIR`; the two masters differ, and each equals a render from an empty cache.

### W5. Proof on real stacks (switch still off by default)

Stacks (read-only; outputs go to `C:/strehl-scratch`, never beside the captures):

| Tag | Capture | Why |
| --- | --- | --- |
| A | `D:/StrehlCaptures/stack-1796555766941-2293` | the ladder scarab, where the zipper was reported |
| B | `D:/StrehlCaptures/stack-1796516720085-650` | same subject, 1/15 s highlight groups, no 1/125 s rung |
| C | `D:/StrehlCaptures/stack-1796268703331-23913` | the green scarab, 182 planes, another subject |

For each: off and on, GPU fold, restoration off and restoration on (four renders), and for A also
off and on with `STREHL_HULL=unclamped` (restoration off). `analysis/zipper-arms.py` runs arms of
A and prints the boxes; `analysis/render.py` is the general harness.

Acceptance, A, restoration off, GPU fold:

| Check | Baseline | Prototype | Accept |
| --- | --- | --- | --- |
| Site 3 dark side, column, each colour | 2.0-2.5 % | 0.02 % | at most 0.3 % |
| Dark C, green column | 23.6 % | 2.6 % | at most 5 % |
| Dark D, green column | 25.6 % | 0.2 % | at most 2 % |
| Line site, green column and checker | 1.5 %, 2.2 % | 1.3 %, 2.1 % | within 0.3 % of baseline |
| Census, green column over 3 / 6 / 12 % | 894 / 171 / 19 | 698 / 113 / 8 | each at most the baseline's |
| Census, green row over 3 / 6 / 12 % | 445 / 69 / 6 | 320 / 48 / 4 | each at most the baseline's |
| Unclamped, site 3 green column | 17.1 % | 1.3 % | at most 3 % |
| One frame alone, on against off | | max difference 0 | max difference 0 |
| CPU fold against GPU fold, lift on | | | bit identical |

Then, on all three stacks and both restoration settings: `analysis/zipper-compare.py off on
--top 8` and 6x crops (`analysis/zipper-crops.py`) of the eight blocks that differ most, of site 3
(A), and of glint A and glint B (A). Look at them at a normal white (`pct` 99.5 or the off arm's
p98) as well as stretched. Report anything the lift adds. For B and C, run `period2.py map` off
and on and report the census; there are no known sites there, so the census and the crops are the
evidence. State in the report which direction each number can be fooled (section 1.1).

### W6. Time (rule 51)

Not while the owner is using the machine for games. Same build, switch off against on, stacks A
and C, GPU fold and CPU fold (`STREHL_GPU_FOLD=off`), `STREHL_FOLD_TRACE=1`, both render passes,
host load recorded. Expected (UNVERIFIED): two extra passes over the level-0 planes per frame and
at the finish, a few percent of the fold at most on either executor. Off must cost nothing. If on
costs more than 5 % of a render pass, stop and report before the next item.

### W7. Default on

When W5 and W6 hold: flip the default to on, update `scripts/check-defaults.py`, re-baseline the
twelve-plane frozen outputs the change moves (and only those; four-plane baselines must not
move), update the experiment record and this document's status line, and report with crops. If
any acceptance number fails, leave the switch off and report the numbers. Installing the desktop
build is a separate step the owner asks for (update in place under
`%LOCALAPPDATA%\Programs\Strehl`).

## 6. Tests

| | Where | What |
| --- | --- | --- |
| T1 | core | `build_in_place` gives the bits of `build` on a random plane, odd and even sizes |
| T2 | core | Inverse after forward returns the planes within 2 ulp of the largest input, on random planes and on a plane with a one-quad spike at each edge and corner |
| T3 | core | Linear-field exactness: twelve planes sampled from `p + q*x + r*y + s*x*y` at their sites give `lh = hl = hh = 0` (to rounding) away from the edges after the forward step |
| T4 | core | `site_planes_fold_without_a_period_two_pattern` from `analysis/site-lift-known-truth-test.rs`, with one change: loop `for lift in [false, true]`, build with `.with_site_lift(lift)`, and assert the merge reads more than 0.003 with the lift off (the control: the defect is there to be found) and less than 0.001 with it on. Inputs under 0.0002 as written |
| T10 | core | `site_planes_keep_fine_detail` from the same file, with the same `for lift in [false, true]` loop and the limits as written for both arms. It passes on `main` today: it is the guard against a fix that smooths |
| T5 | core | Placebo: a twelve-plane merge of random frames with the lift on and its prediction disabled (a test-only flag) equals the lift-off merge within rounding, both hulls. And a four-plane merge is bit identical whatever the switch says |
| T6 | gpu | `crates/strehl-gpu/tests/fold.rs`: `twelve_planes_fold_bit_identically` and `the_gpu_fold_is_bit_identical_to_the_cpu_fold` gain a lift-on arm (accumulators and finished planes) |
| T7 | gpu | Device finish equals `finish_with_report` with the lift on, hull on and off |
| T8 | core | The green view of a lifted merge resolves slot 4, and of an unlifted merge slots 1 and 2 as before |
| T9 | cli | `SITE_LIFT_SLOTS` equals the table derived from the plane-order constants |

Exercise each gate once before trusting it: with the inverse's add-back of the prediction
removed, T2 and T10 must fail; with the forward prediction removed (the placebo), T4 must fail.
Put the code back and say in the report that you saw them fail.

`cargo test` takes one name filter. Never pass `-q`. Log to a file and read the exit code before
filtering output. Look for "Compiling" on the crate you edited.

## 7. Rejected, with the measurement

- Per-site weights (each band's weights evaluated at every photosite's own position): a checker
  pattern beside edges, either sign. The weights are not smooth at that scale.
- A wider variance for the fused glow: removes the zipper and the detail the ladder was for.
- A notch at the photosite Nyquist frequency on the master: no setting removes the stripes
  without taking 28 % of the next band.
- Limited-slope prediction (`on-mc`): site 3 keeps -0.5 % and the unclamped arm -2.7 %.
- 5-tap gradient (`on5`): better unclamped (-0.35 % against -1.3 %), no better under the shipping
  hull, wider reach. Not part of this work; build the specified 3-tap form.
- Clamping the hull in the lifted basis: a two-photosite staircase (4.4).

## 8. Known residual, to look at in W5

Beside very bright point glints sitting in near-black, the 3-tap gradient mispredicts the first
quad at the glint's foot, and that quad's site values come out less smooth than the baseline's.
MEASURED: glint A reads +28.7 % against +7.4 % of a level of 0.0012 (an amplitude of 0.0003 where
white is about 1); glint B +22.9 % against +16.1 % at level 0.031, most of which is the real edge
of a 3-photosite glint in both arms (read from photosite profiles, not yet from crops). At
glint A, at 6x and extreme gain, the lift shows a faint grid where the baseline shows stripes;
neither is visible at a normal white. Over the frame the count
of blocks over 12 % falls (19 to 8). If W5's crops show it at a normal white on any stack, report
it rather than tune the predictor: the limiter that fixes glint A (`on-mc`, +15.6 %) costs the
main defect.

Not in scope: four-plane Bayer stacks share one weight map between two green sites in the same
way (UNVERIFIED that it shows); record it as a follow-up, do not build it here. (It shows; built
afterwards as the green-pair lift, `STREHL_GREEN_PAIR_LIFT`: see the record's section "The
green pair".)

## 9. Reproducing the measurements

All under `experiments/opportunities-impl-2026-12-05/analysis/`:

| File | Use |
| --- | --- |
| `period2.py` | the metric: `control`, `box <tag> x0 y0 x1 y1`, `map <tag> [--block 16]` |
| `site-lift-prototype.py`, `patch-revert.py` | apply and remove the CPU prototype on `f0f6f8eca` (measurement only) |
| `site-lift-known-truth-test.rs` | the two synthetic tests (T4, T10) |
| `zipper-arms.py` | render arms of stack A, restoration off, and print the boxes |
| `zipper-compare.py`, `zipper-crops.py`, `zipper-rows.py`, `zipper-spectrum.py` | whole-frame comparison, 6x crops side by side, photosite profiles, band power of four texture crops |
| `render.py` | the render harness (masters under `C:/strehl-scratch/impl-2026-12-05/out/<tag>/`) |

Traps met on the way:

- `render.py` fails at once (exit 1, 0 s) when the tag's folder already holds a master. Delete it
  or use a new tag, or you will read stale numbers.
- Planes in `events.jsonl` count from 1; `STREHL_ONLY_FRAME` counts from 0.
- The master is not a linear image of the planes (clip at zero, gamut knee, hull), so comparing
  quad means of two masters is not a linearity test. The placebo is.
- A master is about 720 MB. Delete each arm when its numbers and crops are taken.
- `pyramid.rs`, `fold.wgsl` and `strehl-gpu/src/lib.rs` are CRLF files. Write scripts with a file
  tool, not shell heredocs.
