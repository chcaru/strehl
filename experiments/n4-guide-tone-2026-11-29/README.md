# N4: low-frequency truth from stopped-down guide frames (2026-11-29)

Survey item N4 (`docs/proposals/2026-11-improvement-opportunities.md`, section 5.1): take
the merged result's coarsest pyramid bands and base from the stack's stopped-down guide
frames, registered and flux-matched, so that glow, halos and rims at depth steps (each
plane's coarse band holds every other depth's blur) give way to a physically
all-in-focus picture at coarse scales, while the stack keeps the fine scales.

**Outcome: built, measured, not good enough to wire (recommendation (c)).** The step
works as designed (registration, fusion, flux match, specular exclusion, diffraction
compensation, ground protection, default byte for byte unchanged), but on the
2026-11-29 wing the stopped-down reference is not a cleaner coarse picture than the
stack where it matters: it carries *more* light on the ground beside the wing than the
stack does, the step removes no measurable ground glow, and the crops show a soft haze
added around small bright features. See "Recommendation" at the end.

## What was built

A default-off switch, `STREHL_GUIDE_TONE` (`crates/strehl-cli/src/guide-tone.rs`, tests
in `guide-tone-tests.rs`, one call in `merge_cmd.rs` after the band merge has collapsed
its planes and before the write; the fold, GPU and CPU, is untouched):

| Value | Effect |
| --- | --- |
| unset, empty, `0`, `off` | nothing: `mode()` is `Off` and the call is skipped (byte identity below) |
| `on` | every guide frame of the stack's index |
| `before`, `after` | only that sweep |
| `shift:DX,DY` | placebo: the reference displaced by DX, DY output px after registration |
| `far` | placebo: fusion weights inverted (each region takes its least sharp guide frames) |
| anything else | the render fails with an error |

`STREHL_GUIDE_TONE_LEVEL` (default 4) is the finest replaced band `K`;
`STREHL_GUIDE_TONE_SOURCE` names a `guide.json`, its folder, or one RAW (default
`<stack>/guide/guide.json`, schema `strehl-guide-v1`, the layout the desktop now writes);
`STREHL_GUIDE_TONE_DEBUG` names a folder for the reference, weight, trust and correction
as raw `f32` plus `meta.json`. All four are declared in `scripts/check-defaults.py`
(which still fails only on `STREHL_RESTORE`). Not run on a lateral-CA preview pass.

The step, on the collapsed planes (`m`, black-subtracted DN, per colour the mean of the
planes carrying it; with the four-shot colour carry that is 4 planes per colour):

1. **Guide frames** are decoded as capture frames are (`strehl_raw::decode`, archives
   included), black-subtracted into their four CFA planes, single-photosite impulses
   clamped to their eight neighbours' range (hot sites of a 20 s exposure); clipped
   quads (any photosite at 0.90 of the pin) are marked.
2. **Registration** to the merged green: one affine plus gain and offset by
   coarse-to-fine Gauss-Newton on square-root intensities (levels 5 to 1, Huber
   weights, specular sites left out); red and blue refine their own affine from green's
   (lateral colour); then a **local field**: translation fits on 96 quad px tiles at
   level 1, tiles that disagree with their 5 x 5 neighbourhood median by over 3 px
   dropped, gaps filled from neighbours, one binomial smoothing, added to the affine.
3. **Fusion**: each frame's weight is `(E_j / E_stack)^4` from its band-2 energy pooled
   over 32 quad px cells, so each region takes its sharpest guide frames.
4. **Weight** `w` per site: 0 at specular sites (any colour of the stack or of the
   matched reference over 0.25 of the raw pin, or a clipped guide quad, dilated 6 quad
   px), outside the guide, and where the reference is out of focus at the replaced
   scales (trust: the reference's band `K-1` power over the stack's, ramped 0.35 to 0.6
   on textured cells, one cell of erosion).
5. **Flux match** per colour: one gain, the median ratio over the brightest 30 % of
   usable 32 px cells; an offset that keeps the darkest cells (the far ground) where the
   stack had them. A quadratic gain field is fitted and only reported (see below).
6. **Diffraction compensation**: the reference's bands `K..6` are scaled by the ratio of
   the stack's and the guide's Airy MTFs at each band's effective frequency
   (`0.22 / 2^k` cycles per quad px; `N_eff = 2.339 N`, MEASURED 13.1 at f/5.6 on this
   rig; apertures from the stack manifest's `FNumber` and the index's `f_number`).
   `diffraction.py` simulates a 1/f field through the engine's pyramid; the band
   approximation reproduces it within 1 % (test
   `the_diffraction_factor_matches_the_simulated_pyramid`).
7. **Replacement**: `out = m + E^K( R^K(w (g G + b - m)) / max(R^K(w), 1/2) )` with the
   pyramid's own REDUCE and EXPAND. With `w = 1` this is exactly the stack's bands finer
   than `K` with the reference's bands `K` and coarser and its base (test
   `the_replacement_is_the_coarse_collapse_of_the_reference`); masked sites take the
   surrounding correction (normalised convolution, test
   `a_masked_hole_takes_the_surrounding_correction`).
8. **The ground is never lifted**: where the stack's level-2 green is within 2 times the
   ground's level the correction may only darken, ramping to the full correction at 4
   times it (the owner's rule: the ground renders black, no gradients or banding there).
9. The correction is added to every plane at its own CFA site (bilinear on the smooth
   field).

### Tests (VERIFIED, `cargo test --locked --release -p strehl-cli --lib guide_tone`, 9 passed, 1 ignored)

Each has a failing control: the switch refuses typos and bad levels; the index reads
relative and absolute files and refuses another schema; the collapse identity holds to
1e-3 DN, and the finest band moves by 0.0018 of its power (MEASURED, K=3) when the
reference differs only at coarse scales; a masked hole takes the surrounding correction
and the unmasked control leaks the masked value; a planted 2000 ppm, 1 mrad, (3.3,
-2.1) px affine is recovered within 0.1 px at the corners (the identity start was off by
more than 2 px); a synthetic glow on black ground falls by more than 80 %, the far
ground moves by under 0.5 DN, and a reference displaced by 6 px scores at least 1.5
times worse at the outline; a glint the guide sees at half its level keeps 95-105 % of
its light while the unmasked control prints a dark ring of more than 50 DN; each plane
receives the correction at its own site. `replay` (ignored) re-runs the step and the
metrics below on a debug dump.

## Inputs and build

* New stack `D:\StrehlCaptures\stack-1795947971615-23060` (s29): dragonfly wing, 216
  four-shot planes 56,870-59,880 step 14, base 2.5 s ISO 100 f/5.6, highlight groups
  1/60 s every second plane; guide frames in `guide/guide.json`: 7 before and 7 after,
  56,900-59,850, f/22 ISO 200 20 s (the base's exposure).
* Old stack `D:\StrehlCaptures\stack-1795860804269-14989` (s28): same staging, base 1 s;
  one f/22 frame `opportunities-2026-11-28\b-9.ARW` at 58,000, named by
  `old-stack-guide.json` here.
* Builds: `cargo build --locked --release -p strehl-cli --bin strehl` with
  `STREHL_BUILD_ID=n4-check` for both the reference (origin/main `cc05cc708`) and this
  branch (stamp `strehl 0.1.0-alpha.6 (n4-check)`).
* Renders as the desktop renders: `strehl stack <dir> --merge pyramid --srgb --out
  photo.tif --linear-master master.tif`, every `STREHL_*` removed, then
  `STREHL_PIXEL_SHIFT=remosaic`, `STREHL_GPU_FOLD=auto` (or `off`),
  `STREHL_CACHE_DIR=C:\strehl-scratch\n4-out\cache` (alignment solved into that cache,
  nothing written into the capture folders), plus the arm's switches. Output 9504 x
  6336; coverage scale 0.9566 (s29), 0.9599 (s28). No timings are reported.

## Byte identity without the switch (MEASURED)

| Stack, fold | File | SHA-256 (first 16), reference build = this build, switch unset |
| --- | --- | --- |
| s29, GPU | photo | `EFEF4C934A978C6A` (361,310,510 bytes) |
| s29, GPU | master | `BF8BDF1E1924E8B3` (722,614,979 bytes) |
| s28, GPU | photo | `16842E290CE258AD` |
| s28, GPU | master | `1EA84C2F12C8C5A2` (the Q47 record's master hash) |
| s29, CPU (`STREHL_GPU_FOLD=off`) | photo | `EFEF4C934A978C6A` (the GPU fold's bytes) |
| s29, CPU | master | `BF8BDF1E1924E8B3` |

The s29 rows were repeated with the final build (`strehl-n4b`, after the reproducibility
fix below): `EFEF4C934A978C6A` / `BF8BDF1E1924E8B3` again.

**Switched on, reproducible (MEASURED).** The first on-renders differed between the GPU
and CPU folds (and so would between runs) by 1 display level on 0.004 % of pixels,
although the merged planes are bit-identical: the registration summed its normal
equations with a work-stealing parallel reduction. It now sums rows in order. With the
final build, `STREHL_GUIDE_TONE=on` gives photo `952109816A03C486` and master
`0E66E89EF795806E` on the GPU fold twice and on the CPU fold. Against the measured
renders below (the earlier build) the final build differs by 1 display level on 0.0044 %
of pixels; the measurements stand. (The earlier build also differs from the final one
in formatting and test-only lints.)

## Evidence

### Flat-ground control first (MEASURED, s29, render logs and `replay`)

* The step does not lift the ground. Display statistics of the photograph's brightest
  channel over the ground rectangle y 0-1000, full width (`look.py ground`, default
  tone, which places this ground at 8-bit 1, not 0):

  | Arm | median 8-bit | share at 0 | share over 2 | max |
  | --- | --- | --- | --- | --- |
  | off | 1 | 0.104 % | 0.0031 % | 11 |
  | on | 1 | 0.148 % | 0.0028 % | 11 |
  | before | 1 | 0.145 % | 0.0028 % | 11 |
  | shift:12,0 | 1 | 0.146 % | 0.0028 % | 11 |

* The correction on the far ground (level-2 green more than 384 quad px from the
  subject, `replay`): mean -1.85 DN, p1 -11.6 DN, p99 0.00 DN (the ground clamp; the
  ground sits at 36.5 DN). It only darkens. Before the clamp existed the first render
  lifted the ground above the wing's upper edge by up to 57 DN with the f/22 frames'
  diffraction rays (seen in that render's correction map, not kept).
* The guide's noise on the ground per band (reference over stack band power on ground
  samples): 0.44, 0.67, 0.78, 0.86, 0.93, 0.95, 0.81 for bands 0-6; at the replaced
  bands its rms is 11-22 DN against a ground of 36 DN, but this "ground" class contains
  the dark ground beside the wing, where the two disagree in content as well (below).

### Band table: where the reference's coarse bands can be trusted (MEASURED, render logs)

Green, usable subject samples: the reference's band power over the stack's, and the
correlation of the two bands' coefficients. DERIVED, diffraction alone (`diffraction.py`,
N_eff 13.1 and 51.5, 535 nm): the power the stopped-down pupil should pass.

| Band (scale, quad px) | s29 power | s29 coherence | diffraction predicts | s28 power | s28 coherence |
| --- | --- | --- | --- | --- | --- |
| 0 (2-4) | 0.172 | 0.618 | 0.076 | 0.145 | 0.607 |
| 1 (4-8) | 0.492 | 0.878 | 0.363 | 0.456 | 0.890 |
| 2 (8-16) | 0.706 | 0.950 | 0.644 | 0.674 | 0.965 |
| 3 (16-32) | 0.828 | 0.977 | 0.814 | 0.799 | 0.988 |
| 4 (32-64) | 0.887 | 0.989 | 0.907 | 0.853 | 0.995 |
| 5 (64-128) | 0.928 | 0.987 | 0.953 | 0.887 | 0.998 |
| 6 (128-256) | 0.956 | 0.995 | 0.976 | 0.898 | 0.999 |

The reference's coarse-band deficit is diffraction: the measured powers follow the Airy
prediction within 0.02 at bands 3-6 on s29 (fine bands read higher than predicted: the
single guide frames' noise adds power there). After the compensation the s29 powers at
bands 4/5/6 are 0.930/0.979/0.996. Coherence first reaches 0.98-0.99 at band 4 on both
stacks, which is why `K = 4` is the default: band 3 (0.977) would replace scales the
reference resolves at 0.81 of the stack's power before compensation; band 5 leaves the
32-64 px band, where halos live, to the stack. `K` 3 and 5 were also measured (below).

### Registration (MEASURED, s29 log)

* Affine: the frames' scale against the output runs from -68,600 ppm (56,900) to
  -19,400 ppm (59,850), which is the output's coverage scale (0.9566, -43,400 ppm) plus
  focus breathing of about 16.5 ppm per focus unit; before and after sweeps agree to 0.1
  ppm in scale but differ by 0.4 to 1.1 mrad in rotation and by 3 to 6 px in shift: the
  subject walked between the two sweeps (an hour apart).
* Tiles (96 quad px, textured half), median shift left after the affine / after the
  local field: 1.97/0.71 px (57,400), 2.39/1.00 (57,900), 3.94/1.95 (58,400); frames at
  58,900-59,850 keep 4-12 px because most of their tiles are out of focus there (their
  fusion weight is low in those regions). The p90 stays at 8-35 px for the same reason.
  The tile statistic does not separate a frame's sharp tiles from its blurred ones: a
  weakness of this check.
* s28, one frame: 2.85 px median after the affine, 1.28 after the local field.

### Flux and aperture effects (MEASURED, s29 log)

* Gains (reference to stack) R/G/B 0.852/0.833/0.847: the f/22 frames are 17-20 %
  brighter than the stack's base at the nominally equal exposure (the camera's aperture
  follows 1/N^2 within about 10 %, survey section 5.1). s28: 0.347/0.338/0.344 against a
  nominal 0.40 (base 1 s).
* A quadratic gain field would range 0.75-0.94 (R), 0.62-0.92 (G), 0.70-0.92 (B) over
  the frame: a large smooth difference that is vignetting or a veil, which the data
  cannot tell apart. Only the constant gain is applied; a fitted field absorbed a
  synthetic veil in the tests.
* Glints: at bright sites (0.25-0.75 of the pin) the matched reference reads 0.593 of
  the stack, at diffuse sites (0.02-0.08) 0.954. The survey's "bright sites fell to a
  median 0.6 at f/16-f/22" is reproduced; the specular mask (6.5 % of the frame on s29,
  4.3 % on s28) keeps these sites out.
* Trust: 21.9 % of cells under 0.5 on s29 (14 frames), 45.9 % on s28 (one frame).

### Halo and glow (MEASURED, `replay` on the s29 render's dump; `summarise.py`)

**Metric.** Glow: the mean excess of the output's green over the far ground (DN), on
ground samples, by distance from the subject (the stack's level-2 green over 8 times its
5th percentile), quad px. A lower excess beside the subject is less glow. It can be
fooled by anything that darkens the near ground (a wrong offset, a reference displaced
away from the subject) and by real light there (debris; the guide's own diffraction);
hence the independent reference's own profile is shown.
Agreement: rms of the level-`K` Gaussian of (output - independent reference) over
samples the independent reference trusts, edge samples (top fifth of the stack's band
`K-1` energy) and the rest. The independent reference is the *after* sweep, matched to
the stack by its own flux fit; the correction uses only the *before* sweep. It can be
fooled by what both sweeps share (the f/22 aperture: diffraction, glint loss).

| Arm (K = 4) | 4-8 | 8-16 | 16-32 | 32-64 | 64-128 | agree edge | agree rest |
| --- | --- | --- | --- | --- | --- | --- | --- |
| off (the stack) | 139.9 | 70.1 | 49.1 | 35.5 | 2.2 | 24.0 | 11.2 |
| before | 141.4 | 70.9 | 50.1 | 36.4 | 3.3 | 18.4 | 5.4 |
| placebo shift:12,0 | 141.6 | 69.8 | 49.7 | 36.3 | 3.2 | 28.7 | 9.0 |
| placebo shift:4,0 | 141.7 | 70.9 | 50.3 | 36.6 | 3.3 | 16.1 | 6.5 |
| placebo far | refused: the flux match found no bright red cells | | | | | | |
| the after reference itself | 172.0 | 82.6 | 54.0 | 40.7 | 7.5 | - | - |

| K | off edge/rest | before edge/rest | shift:12,0 edge/rest | shift:4,0 edge/rest |
| --- | --- | --- | --- | --- |
| 3 | 40.3 / 11.5 | 18.2 / 5.7 | 57.6 / 12.1 | 26.2 / 6.8 |
| 4 | 24.0 / 11.2 | 18.4 / 5.4 | 28.7 / 9.0 | 16.1 / 6.5 |
| 5 | 16.7 / 8.5 | 11.1 / 4.1 | 11.9 / 4.9 | 11.3 / 4.4 |

What this says:

* **No glow is removed beside the subject.** The stack's own excess beside the wing is
  140/70/49/36 DN at 4-64 quad px; the step leaves it within +1.5 DN (slightly more).
  The stopped-down reference itself has *more* light there (172/83/54/41 DN), after its
  diffraction compensation: at f/22 (N_eff about 51) the pupil's skirt and the frames'
  veil spread more of the wing's light onto the ground than the stack's merge leaves.
  The premise "a stopped-down frame is the coarse truth" does not hold next to bright
  structure on this subject. The ground clamp is what keeps the step from adding it.
* **Coarse tone moves toward the f/22 sweep**, which is partly by construction: the
  after sweep shares the aperture. The 12 px placebo scores worse than doing nothing at
  edges (28.7 against 24.0 at K=4; 57.6 against 40.3 at K=3), so the metric sees a
  misplaced reference. The 4 px placebo scores better than the unshifted arm at edges
  (16.1 against 18.4): the metric cannot resolve 4 px at K=4, and the before and after
  sweeps differ by 3-6 px of walk, which may favour a shift toward the after sweep.
  UNVERIFIED which.
* s28 (one f/22 frame, scoped by the trust map to where it is sharp): glow 54.8/27.4/
  19.2/13.5 DN off, 55.4/27.7/19.7/13.8 on, 54.8/27.2/19.4/13.7 for the 12 px placebo.
  No independent reference exists for s28.

### Fine bands unchanged

MEASURED with `scripts/second-subject.py D:\StrehlCaptures\stack-1795947971615-23060
--switch STREHL_GUIDE_TONE=on --fold gpu --cli <this build> --shared-cache` (the step
does not touch the gather): whole, odd and even renders per arm, 256 px tiles, linear
masters. The flat-ground control passed (89 tiles) in every channel. Switch over
default, for every channel and every band 0.03-0.08 to 0.32-0.45 cycles/px: ground noise
1.000, subject noise 1.000, subject signal 1.000; subject S/N moves by at most 0.02 in
the last digit (green 0.32-0.45: 2.28 to 2.30). Red and blue placement against green:
median 0.098/0.071 px off, 0.097/0.069 px on. The bands the stack supplies are
unchanged; the harness's lowest band (0.03-0.08 cycles per output px, periods of 12-33 px) is
finer than the replaced scales (32 quad px = 64 output px and coarser). Report:
`harness-report.md` (its wall-time table removed: shared machine).
Blind spot: the halves share the same guide reference, so anything the step adds reads
as signal in both; at these bands it adds nothing measurable.

### The photograph (MEASURED, `look.py diff`, s29 GPU)

Against the off arm, `on` changes 29.5 % of pixels in 8-bit display, 0.36 % by more
than 4 levels, at most 34 levels, p99 3 levels. `before` 29.6 % / 0.37 %; the 12 px
placebo 34.5 % / 0.38 %. |green correction| median 2.0 DN, p99 81, p99.9 233 DN (pin
14,848); the 12 px placebo p99 95 DN.

## What to look at

`crops/`: the 16-bit sRGB photograph converted to 8 bits by round(v / 257), identically
for every arm; native 400 x 400 pixels, origin in the name (top-left in the 9504 x 6336
photograph). `s29-off-overview.png` (the off photograph), `s29-correction-overview.png`
(green channel correction on the quad grid: green brightens, red darkens, scaled to its
p99.5 of 115 DN) and `s29-weight-overview.png` (the usable weight, white = 1) are
resized to 960 px for orientation only.

| Crop | Where | Observed (off, on, shift:12,0) |
| --- | --- | --- |
| `x4156-y2770` | dark membrane with two wax patches above a bright band | on: each wax patch gains a soft surrounding haze and looks less crisp; the dark membrane between is slightly lifted |
| `x2770-y2870` | coloured membrane and the dark edge of an overlapping layer | on: the violet glint's surroundings a little darker, colour patches slightly softer; differences small |
| `x7522-y2275` | glints on blue bands over dark membrane | no visible difference (glints and bands are masked) |

## Recommendation for the desktop

**(c) Not good enough: do not wire it.** MEASURED on one subject (s29) and one older
stack with one frame (s28):

* the halo/glow it was meant to remove is not reduced beside the subject, because the
  f/22 frames carry more light there than the stack (diffraction and veil at N_eff 51),
  and the step would add it if the ground clamp did not stop it;
* inside the subject it adds a soft haze around small bright features (crops), which is
  the stopped-down pupil's skirt at scales the band compensation does not fully remove;
* the flux and large-scale tone differ from the stack by 17-20 % and by a smooth field
  of up to 30 % that cannot be attributed to vignetting or to veil from these data.

What would change this: a reference less glowy than the stack, i.e. a smaller stop-down
(f/11-f/16, N_eff 26-37: half the skirt) with a denser sweep; or N4 restricted to the
base band and band 6 only (`STREHL_GUIDE_TONE_LEVEL=6`, not measured here) as a tone
reference; or a per-site deconvolution of the f/22 PSF. The guide frames remain useful
for N3 (alignment anchor) and as the measured flux and glint-ratio reference above.

## Performance (rule 51): not timed; how to time it

The step runs once per render on the collapsed planes, after the fold; off, it costs one
environment read. On, per render it decodes each guide frame (14 here), registers it
(affine plus about 1,600 tile fits at level 1, twice), samples three colours, and then
runs a handful of full-plane pyramid passes. The render log prints `guide tone : applied
in N s` (11.7 s on s29 and 2.7 s on s28 on a shared machine: not a timing). Everything is
a pure function of the guide frames and the merged planes; the reference could be cached
per stack, and the guide decode and registration could overlap the fold if registered
against a stack plane instead of the merged result.

To time it (idle machine, same build, both folds):

```powershell
$env:STREHL_FOLD_TRACE = '1'
# arm A: switch unset; arm B: STREHL_GUIDE_TONE=on; each with STREHL_GPU_FOLD=auto and =off
strehl stack D:\StrehlCaptures\stack-1795947971615-23060 --merge pyramid --srgb --out a.tif --linear-master a-master.tif
```

Report `total`, `collapse+write` and the `guide tone : applied in` line per arm and
fold, with host load.

## Files

* `look.py`: crops, overviews, difference maps, ground statistics, debug-dump previews.
* `diffraction.py`: the Airy prediction of the band table.
* `summarise.py`: one line per arm from a replay's JSON lines.
* `replay-final-k3.jsonl`, `replay-final-k4.jsonl` (+ `.reference`: the after sweep's
  own profile), `replay-final-k5.jsonl`: s29 metrics; `replay-old-k4.jsonl`: s28.
* `old-stack-guide.json`: the s28 guide index.
* `harness-report.md`: the fine-band harness on s29.
* `crops/`: 9 crops and 3 overviews (`git add -f`: the repository ignores `*.png`).

Renders, logs, caches and debug dumps were in `C:\strehl-scratch\n4-out\` and are
deleted.
