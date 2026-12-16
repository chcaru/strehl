# Lane step-pair: does step 12 cost anything visible on the weevil (rig night 7)

Analysis lane, 2026-12-16 (morning). Worktree `C:\strehl-scratch\impl\wt\step-pair`, branch `impl/step-pair`,
from main d7f7d4daf. No product code changed; one evidence tool added (`crates/strehl-edit/examples/
step-pair-develop.rs`). Scripts, logs, results and crops are in [step-pair/](step-pair/). Not reviewed.

## Status: incomplete, blocked on memory

**None of this lane's own renders ran.** The brief's rule for a GPU render is 35 GB of memory free. Available
memory sat at 31.0 to 34.7 GB for 37 minutes (74 polls of 30 s by `render.py`, `logs/batch-product.log`), with no
process of this lane holding any; the largest process was not mine (`bun`, 11.6 GB private, running since 12-05).
By the brief I did not lower the floor and did not work round it. The batch was stopped by its process id.

So what follows rests on **the four masters the rig lane rendered on night 7** (F1, C1, F2, P, as the product
renders them, read only in `C:\strehl-scratch\impl\rig-night7\render\out\`). The parts of the question that need
new renders are **not shown**: the known-bad thinned arms (step 16, 24 and 32), every comparison with the
restoration made equal, C1 with groups on every second plane, and the restoration clip diagnostics. The arms are
built (hard links), the scripts are written and the render list is fixed (`step-pair/scripts/batch.py`); a lane
with memory can run them unchanged.

## The answer so far (the lane's opinion, unreviewed)

- **Nothing I can see separates C1 (step 12) from F1 or from the repeat F2**, at native size or at Web size, at
  the four places chosen by rule (crops below). ARGUED (my eye).
- **In numbers, C1 is inside the null on the median and slightly outside it in the tail.** The gain-free
  correlation in the mid band (rho2, below) reads 0.995 for C1 and for the null alike; its 10th percentile reads
  0.951 for C1 against 0.967 for the null, against either reference. The tail sits in tiles with bright samples
  (the brightest third: 0.888 to 0.900 against 0.944), not in tiles that lie between C1's planes. So it looks like
  how the highlight groups are fused (every plane in C1, every second in F1 and F2), not the step. MEASURED; the
  cause is ARGUED, because the render that would test it (C1 with groups on every second plane) did not run.
- **The detail transfer T, which a coarser step should lower, reads C1 at 0.975 of F1 and 0.98 of what the null
  reads against F2.** It does not depend on where a surface lies between C1's planes. Most of that difference is
  the restoration: each arm chose its own strength (target 0.61 px on F1, 0.69 on C1, 0.67 on F2), and F2 reads
  1.074 of F1. MEASURED (numbers); ARGUED (cause).
- **Can `plan.step` be offered?** Not on this record. The metric has passed a planted blur and a planted shift,
  but not the control the brief names (F1 thinned to step 24 must read lower and look softer), and the step has
  not been compared with the restoration held equal. Until those run I would not sign it. If they show what the
  above suggests, I would expect the answer to be yes.

## Inputs

| What | Identity |
| --- | --- |
| Captures (read only) | `C:\strehl-scratch\impl\rig\caps\night7\`: F1 `stack-1797418181422-52011`, C1 `...419796505...`, F2 `...422515933...`, P `...424137435...` ([rig-night7.md](rig-night7.md)) |
| Masters used | rig lane's renders of 05:57 to 05:59 (`renders.txt` there): F1 `24537c2e...`, C1 `ec2cb8a9...`, F2 `61d9663d...`, P `14100517...`; installed CLI then (candidate 15), caches seeded with a copy of the owner's store |
| Engine for this lane's renders (not run) | `C:\strehl-scratch\impl\integration\c16\package\strehl-cli.exe`, SHA-256 `1c788863...f94f`, "strehl 0.1.0-alpha.6 (desktop-273690463d57a228)"; the installed `strehl-cli.exe` has the same hash today |
| Development | the owner's weevil look, copied to scratch from run `strehl-1796502948836-8236-1` (`result.strehl-edits.json`, SHA-256 `ed0d1cf7...`); see Method |
| Tool | `step-pair-develop.exe` built from this branch, release, `--locked` ("Compiling strehl-edit", "Finished"); NASM from `%LOCALAPPDATA%\bin\NASM`; `cargo clippy --locked -p strehl-edit --example step-pair-develop --no-deps -- -D warnings` exit 0 ("Checking strehl-edit"), `cargo fmt -p strehl-edit -- --check` exit 0. An example only: no library or product code changed |

Exposure (MEASURED, the journals): every base group ISO 100 at 5 s (code 3276810) in all four arms, every highlight
group 0.5 s (327690); P also 1/40 s (65576) on every plane. F1 and F2: 61 planes, groups on planes 1, 3, ... (31).
C1 and P: 41 planes, groups on every plane.

## Method, with every choice

All in [step-pair/scripts/](step-pair/scripts/). Labels per claim in the results.

**Measure (`an.py`).** Green channel of the linear master. Tiles of 64 px on a 32 px grid, Hann window, mean
removed. The review of step-thin's small-tile transfer, `T_b = Re sum C(R, X) / sum P(R)` in a band, with R the
reference and X the arm: blur, a gap or misplacement lowers it; noise X does not share with R does not raise it;
R's own noise lowers it alike for every X, so arms are compared against one fixed R. Bands in cycles per master px:
B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.41. Added: the correlation `rho_b = Re sum C / sqrt(sum P(R) sum P(X))`.
How each can be fooled: T rises above 1 when X carries more gain in the band (a stronger restoration reads as
"more detail"); rho ignores a gain across the band, so it misses a plain blur (a planted 0.5 px Gaussian moves it by
0.3 %) and reads differences of any kind, not only losses; noise in either picture lowers rho. Gradient energy
is not used.

**Places (chosen on F1 alone, before any pair was read).** Focus from F1's depth map (fractional frame index into
F1's planes, over the tile's 16 px cells whose contrast page is not 0, at least half of them). Kept: B2 power over
100 times a level-dependent floor (20 log-level bins, the 10th percentile of B2 power in each; the review's floor),
focus at least 48 units inside the band (24 071 to 24 455; about 2 W, 4 coarse steps), and at least 75 % of the
tile above the look's dark key (master luminance 0.00159, below which the look develops black). **The last
condition was added after the first trial**: the worst tile it found lay in the keyed black at the frame's
bottom edge, where the owner sees nothing. That is the only rule changed after looking. Glint: the 5 % of kept
tiles with the brightest green sample (the review's rule); the rest "detail". Controls: every 7th ground tile
(no detail), and subject tiles focused past the band's far end (soft in every arm). Counts (`results/select.json`):
4 425 kept (4 202 detail, 223 glint), 5 372 ground, 490 past the end; kept focus 24 077 to 24 455, median 24 339.

**Registration (complication 6).** An affine field from 256 px phase correlation (step-thin's method) left 0.17 px
rms between C1 and F1, 0.46 between F2 and F1 and 0.77 between P and F1: the stands differ by more than an affine
map. So a local field was added: each tile's shift measured on its 128 px window (whole pixels by phase
correlation, the fraction by the phase slope in 0.02-0.15 cycles/px, below the bands read), then the median over the
7 x 7 neighbouring tiles; then each tile's own low-band residual. Scatter of the raw local shifts about the smoothed
field: C1 0.045 px, F2 0.086, P 0.137 (`results/pairs.log`). No resampling of pixels: fractions are applied as a
Fourier phase. The crops use the affine field rounded to whole pixels at the window's centre.

**Development and display.** The weevil look is a recipe for another stack (11-23, f/5.6). Kept: its global
controls (contrast 20, highlights -30, vibrance 50, saturation 10), its dark backdrop key and the spatial look's
parameters. Dropped: its two heals and the scale bar (another stack's framing). The spatial look was measured
afresh on F1 with the look's own parameters (`analyze_adaptive_with_parameters`, as a preset is applied) and
that one recipe was used for every arm (`results/look-fitted-on-F1.json`). Exports by the product's
`export_image`: SDR sRGB 16-bit TIFF at full size, and at the owner's Web size (2546 px, Mitchell, sharpening
0.5 / 0.8 px / 0.016). The ground is pure black: 67.6 % of F1's picture is code 0 in every channel (MEASURED).
**One finding about the display:** each master carries the engine's own display placement (`DisplayBaseline`).
F1, C1 and F2 have white 0.843, 0.840 and 0.847; **P has 1.077 with a shoulder**, so the product shows P about 14 %
darker on the subject (Web green mean 0.383 against 0.444, MEASURED), from its 1/40 s ladder, not its step. For an
identical display transform every arm was developed with F1's placement (`results/baseline-F1.json`); with it P's
level matches F1's.

**Web size (`web.py`).** The same measure on the Web pictures (green of the sRGB codes, tiles of 64 Web px, about
239 full-size px), on Web tiles at least half covered by kept detail tiles (273 tiles).

## Controls (MEASURED, `results/pairs.log`, `results/summary.txt`)

| Control | Expected | Read |
| --- | --- | --- |
| F1 against itself shifted by (0.37, -0.61) px | T2 1, rho2 1 | T2 0.999 (p10 0.979), rho2 0.999; field scatter 0.004 px |
| F1 blurred by a Gaussian of 0.3 px (Fourier domain) | T2 0.9305 (from the tiles' own spectra) | T2 0.9317 (p10 0.926), rho2 0.9996 |
| F1 blurred by 0.5 px | T2 0.8203 | T2 0.8231 (p10 0.810), B3 0.574, rho2 0.997 |
| Ground tiles, disjoint pairs | T2 near 0 | 0.004 (F2), 0.056 (C1), -0.025 (P) |
| **F1 thinned to step 24 (and 16, 32), rendered** | lower than the null, visibly softer | **not run (blocked)** |

So T reads a planted blur to within 0.3 % and placement removes a planted shift; rho is blind to blur, as stated.
The C1 ground reading of 0.056 is, I think, a small pattern the two captures of one stand share on the ground
(ARGUED; the ground is black in the picture). The arm-level failing input is missing.

## Results (product renders, the rig lane's masters)

**Full size, detail tiles (4 202), B2.** T against the reference [10th percentile]; rho2 [10th percentile].

| X against R | T2 | rho2 | T3 | T1 | Glint tiles (223) T2 / rho2 |
| --- | --- | --- | --- | --- | --- |
| F2 against F1 (null) | 1.074 [1.008] | 0.9948 [0.967] | 1.032 | 1.043 | 1.016 / 0.994 |
| C1 against F1 | 0.975 [0.915] | 0.9949 [0.951] | 0.943 | 0.993 | 0.972 / 0.992 |
| P against F1 | 0.998 [0.912] | 0.9903 [0.929] | 0.939 | 1.014 | 1.031 / 0.979 |
| F1 against F2 (null) | 0.917 [0.873] | 0.9948 [0.967] | 0.896 | 0.955 | 0.968 / 0.994 |
| C1 against F2 | 0.900 [0.847] | 0.9936 [0.951] | 0.880 | 0.949 | 0.951 / 0.991 |
| F1 against C1 | 1.007 [0.943] | 0.9949 [0.952] | 0.959 | 1.004 | 1.002 / - |
| P against C1 | 1.013 [0.918] | 0.9899 [0.925] | 0.940 | 1.019 | 1.042 / - |

- Against F2, C1 keeps 0.900 where F1 keeps 0.917: 1.8 % less in B2, 1.8 % in B3. Against F1, C1 keeps 0.975.
  The two references disagree because F2 is restored harder than F1 (F2 against F1 1.074). DERIVED.
- **By where a surface lies between C1's planes** (`phase.py`, bins of 1.5 units of distance to the nearest C1
  plane): C1 against F1 0.976, 0.974, 0.976, 0.976; the null 1.073 to 1.076; P 0.997 to 1.000. No dependence.
  A coarse step should cost most half a step out (6 units); none is seen. MEASURED. Caveat: the depth map's own
  focus error is not measured here, and without the step-24 arm I cannot show this binning would see such a loss.
- **The tail** (rho2 10th percentile by the tile's brightest sample, terciles): null 0.988 / 0.973 / 0.944; C1
  against F1 0.990 / 0.969 / 0.888; C1 against F2 0.985 / 0.965 / 0.900; P 0.972 / 0.945 / 0.881. By focus phase
  C1's tail is flat (0.946 to 0.957). MEASURED.

**Web size (fixed display placement, 273 Web tiles), T2 [10th percentile, minimum].**

| X against R | T2 | T1 | T3 |
| --- | --- | --- | --- |
| F2 against F1 (null) | 1.007 [0.993, 0.982] | 0.989 | 1.030 |
| C1 against F1 | 0.998 [0.988, 0.959] | 1.002 | 0.989 |
| P against F1 | 1.011 [0.996, 0.855] | 1.004 | 1.006 |
| F1 against F2 (null) | 0.988 [0.972, 0.938] | 1.009 | 0.955 |
| C1 against F2 | 0.992 [0.979, 0.946] | 1.013 | 0.954 |

At Web size C1 sits between the two null readings on the median and the 10th percentile. MEASURED.

## The worst place

The metric's worst detail tile for C1 against F1 (tile at x 8 368, y 1 776, focus 24 122): T2 0.224. It is a
tarsus edge with hairs against black, and **the null is nearly as bad there** (F2 against F1 0.331, F1 against F2
0.603; C1 against F2 0.671): a place where the reference itself is unstable, not a step loss. The crop shows
the four alike ([worst-full](step-pair/crops/worst-full-x8208-y1616-384px.png)).

The worst glint tile (x 4 336, y 1 136, focus 24 453, at the band's inner margin): **C1 0.556 against F1 and 0.619
against F2, the null 1.008 and 0.979, P 0.946.** This one is C1's own. At native size I see no difference in the
strip ([worst-glint-full](step-pair/crops/worst-glint-full-x4176-y976-384px.png)); enlarged three times
([3x](step-pair/crops/worst-glint-full-x4304-y1104-128px-3x.png), F1 | C1 | F2 | P) C1's small glint dots may be a
shade softer. P (step 12, groups on every plane and a 1/40 s ladder) does not share it, which points at C1's
highlight fusion or its capture rather than at step 12 as such. ARGUED; not separated (the C1-g2 render did not run).

## Crops for the owner

One display transform for every arm (the product's SDR export with the weevil look fitted once on F1 and F1's display
placement). 384 px, native, labels burnt in. Origins, shifts and sizes in
[crops.json](step-pair/crops/crops.json). **Each strip is F1 | C1 | F2 | P; the brief's fourth panel, F1 thinned to
step 24, is missing because it could not be rendered.**

| Place (rule) | Full size | Web size |
| --- | --- | --- |
| Scale texture (highest B2 power over floor among detail tiles, F1) | [texture-full](step-pair/crops/texture-full-x7952-y3408-384px.png) | [texture-web](step-pair/crops/texture-web-x1990-y772-384px.png) |
| Glint (brightest green sample among glint tiles, F1) | [glint-full](step-pair/crops/glint-full-x6288-y2192-384px.png) | [glint-web](step-pair/crops/glint-web-x1544-y447-384px.png) |
| Worst detail tile (lowest T2, C1 against F1) | [worst-full](step-pair/crops/worst-full-x8208-y1616-384px.png) | [worst-web](step-pair/crops/worst-web-x2058-y292-384px.png) |
| Worst glint tile (lowest T2, C1 against F1) | [worst-glint-full](step-pair/crops/worst-glint-full-x4176-y976-384px.png) | [worst-glint-web](step-pair/crops/worst-glint-web-x978-y121-384px.png) |

What I see (ARGUED): the four are alike in every strip at native size and at Web size. Two dark holes in the
glint strip's blue scales appear in all four arms alike; they are not a step effect.

## The complications, and how each was handled

1. **The null is not clean.** F2 is on stand 2, 72 minutes later in the lamp's life, and was restored with a
   different fit. I used both F1 and F2 as references and read C1 against each, and leaned on the gain-free rho
   and on Web-size readings, where restoration matters least. C1 sits with F1 against F2 on the median and below
   both nulls in the bright-tile tail. An inflated null would hide a loss; here the median of rho does not move at
   all (0.9948 null, 0.9949 C1), so the null's spread is not what hides anything on the median. The tail is
   outside the null. DERIVED.
2. **F2's restoration had 8 usable tiles, not 59.** Not the capture: same exposure codes on every group; RAW levels
   of the same planes F2 / F1 median 1.005 (p10 0.993, p90 1.028, `lamp-check`, member 1 of each base group,
   `results/lamp-*.json`); lit median 506 against 518 DN; glint layer cores 994 against 1 067; sites replaced by the
   highlight groups 3.47 M against 3.57 M. **The cause is the engine's rule** (`optical-restore.rs`, `ClipMode::Step`,
   `STREHL_RESTORE_CLIP` unset): tiles are tested for clipping first at 0.8 of the base exposure's range, and only
   if fewer than 8 stay cool at the next ceiling (the fused exposure, about 9.9 times higher). F2 had exactly 8 cool
   at the base range, so it stopped there and kept 8 (78 refused); F1, C1 and P had fewer than 8 there, moved to
   the fused ceiling and kept 56 to 59. Only F2's log lacks the line "near clipping = over 0.8 of a fused exposure's
   ceiling". So one or two fewer glint-touched tiles in F2 tipped a cliff: 8 tiles at the base beat 59 at the next
   level. DERIVED from the code and the four logs; **VERIFIED would need the diag renders** (F2 with the clip level
   forced to `fused`, F1 and C1 forced to `base`), which did not run. What restoration each arm got: F1 its own
   fit (cutoffs R/G/B 0.646/0.724/0.833, target 0.61 px), C1 its own (0.556/0.624/0.718, 0.69 px), P its own
   (0.564/0.632/0.727, 0.67 px), F2 its own unscreened 8-tile fit (0.599/0.672/0.773, 0.67 px; "not stored: it fails
   the screen", but applied). (b), the arms with restoration equal, **is not shown**. This is a product finding
   worth its own item: the step rule's cliff makes the restoration depend on whether 8 tiles happen to be cool at
   the base range.
3. **Groups every plane (C1) against every second (F1, F2).** The only C1-specific signal is in bright tiles and at
   one glint, which fits this cause better than the step (no dependence on focus phase). Not separated: C1-g2 (C1's
   own frames with groups on every second plane, built in `arms\C1g2`) did not render.
4. **Plan-form arms against the product path.** Structure (MEASURED): the plan-form C1 events carry the same fields
   as P's (`tier`, plane, member, exposure), plus the survey's own focus fields; both manifests say
   `capture_kind: plan` with `plan.highlight`. Differences P carries and the arms lack: the 1/40 s ladder, `react`,
   and **the subject outline** in `plan.subject`, which changes the engine's alignment survey (P: "cap 297 DN ...
   the outlined subject's median"; the arms: "cap 4 148 DN ... the lit samples' median"). Picture: P against C1
   T2 1.013, rho2 0.990 [p10 0.925], against F1 against C1 1.007, 0.995 [0.952]. P differs from C1 by more than F1
   does, but P also has another stand, the ladder and the outline, so the route itself is not isolated. The clean
   test (P's own frames rebuilt plan-form) needs a render. With F1's display placement P matches F1 at Web size.
5. **Band only.** Tiles focused at least 48 units inside 24 023 to 24 503, visible in the look, chosen on F1 by the
   rules above before any pair. Glints and controls split out.
6. **Registration.** Local field as above; scatter 0.045 to 0.137 px; the residual is applied as a phase. The
   affine-only and field-only readings are kept in every pair file.

## Side reading: F1 (lamp 22.9 min) against F2 (95.1 min)

- **Level:** same planes' RAW level (member 1 of each base group, whole frame) F2 / F1 median 1.005, mean 1.008,
  range 0.980 to 1.050. F1's first 10 planes (about the run's first 4 minutes, lamp lit 23 to 27 min) read 0 to
  4.4 % under F1's median and jump between planes (largest step 4.2 %, into F1's frame 11); later planes settle.
  Lamp rms over each run: F1 1.34 %, F2 0.72 %, C1 0.77 %.
  MEASURED (`lamp-check`, c16 CLI, exit 0 each).
- **Sharpness:** not separable on these renders: F2 was restored harder (T2 against F1 1.074, F1 against F2 0.917).
  The gain-free rho2 is 0.995 either way. The restoration-off renders that would answer it did not run.

## Isolation

- Listings of the five capture folders, the owner's `%LOCALAPPDATA%\strehl` (1 405 files) and `D:\StrehlCaptures`
  (17 658 files) by name, size and write time: unchanged from before any work to after the lane's last step
  (`listing.py diff`, "UNCHANGED", exit 0). VERIFIED.
- The owner's look was copied to scratch and read there. No desktop or receiver was started. `lamp-check` wrote
  its JSON to scratch only. The arms are hard links into `C:\strehl-scratch\impl\step-pair\arms\` (nothing written
  into a capture folder); they were deleted at the end.
- The render script gives each render an empty private `STREHL_CACHE_DIR` (no copy of the owner's store).
  `STREHL_WARPMAP` is not set: in `stack` it names an existing sidecar to load, so the empty cache is what
  isolates the map.
- No timings were taken.

## What is not shown

- The failing-input arms (F1 and F2 thinned to steps 16, 24, 32), so the metric is not shown to flag a
  too-coarse step on this subject, and the strips lack the step-24 panel.
- C1 against the null with restoration off or with one fit for all.
- C1 with groups on every second plane; the clip diagnostics of complication 2; a plan-form rebuild of P.
- Whether this lane's renders with an empty store reproduce the rig lane's masters byte for byte.
- HDR: the owner exports HDR AVIF; the crops and the Web measure are the SDR rendition.

## To finish (for whoever runs it)

With 35 GB free: `python -I step-pair/scripts/batch.py product`, then `off`, `diag`, `nofuse`, `fit` (rebuild the
arms first with `arm.py` as in the commands below); then `an.py select F1`, `an.py pair` against F1 and F2,
`phase.py` with grids 12, 16, 24, 32, the develop exports with `results/baseline-F1.json`, `web.py`, `crops.py`.
Arms: `arm.py <manifest> F1 arms\F1`, likewise C1, F2; `C1 arms\C1g2 groups=2`; `F1|F2 arms\<arm>k<K> keep=<K>`
for K = 2, 3, 4 (step 16, 24, 32; groups land on every arm plane for K = 2 and 4, every second for K = 3).

## Files

- [scripts/](step-pair/scripts/): `arm.py`, `render.py`, `batch.py`, `listing.py`, `an.py`, `phase.py`, `web.py`,
  `crops.py`; `crates/strehl-edit/examples/step-pair-develop.rs`.
- [results/](step-pair/results/): selection, every pair's summary (`pair-*.json`), `pairs.log`, `web.log`,
  `phase.log`, `summary.txt`, the lamp readings, the fitted look and F1's display placement.
- [crops/](step-pair/crops/): eight strips and one 3x enlargement.
