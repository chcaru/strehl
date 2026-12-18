# Review of lane qh-code (quality hunt of 2026-12-18)

**Status:** independent review of `experiments/quality-hunt-2026-12-18/qh-code.md` (branch `impl/qh-code`,
head 1e5b510ba). Reviewer's branch `impl/qh-review-code`, worktree `C:\strehl-scratch\impl\wt\qh-review-code`,
scratch `C:\strehl-scratch\impl\qh-review-code\`. Nothing in product code changed: the reviewer's harness is
`crates/strehl-edit/src/qh-review-code-tests.rs`, `#[cfg(test)]` and `#[ignore]`. Evidence in
[qh-code/](qh-code/). Times are those of the night of 2026-12-18, 03:20 to 04:20.

## How this review differs from the lane's measurements

The lane measured claims 01, 03 and 05 on 1492 px crops of two masters with the **default recipe** and,
for claim 03, against an **SDR** export. The owner develops with his own recipes and publishes an **HDR**
Web file. So every develop and export number below was made again:

- on the **whole master**, with the **owner's saved recipe** (`result.strehl-edits.json` beside each master,
  read only; moth: contrast 20, highlights 30, vibrance 50, saturation 10, a spatial treatment with local
  contrast 0.7; scarab: the same without the highlights). The spatial treatment is a grid over the whole
  picture, so a crop would develop it in the wrong place;
- through the export's own staged path (`export::gain_map_renditions`, which runs `develop_buffer`,
  `run_stages` and `hdr_gamut` exactly as the plain HDR AVIF export does), with the owner's Web preset read
  from a scratch copy of `export-presets.json`: AVIF, Rec.2020, HDR, quality 100, speed 0, 2546 px
  Mitchell, sharpen 0.5 / 0.8 px / 0.016, **no gain map** (the field is absent, so `false`);
- against the files the owner actually delivered: `D:\edited\macro\insects\stack-1796648455445-2293-result-Web.avif`
  (moth, 7 December) and `green-gold-scarab-result-Web.avif` (scarab, 5 December), decoded with libavif
  1.4.0 (imagecodecs), which applies each file's own nclx matrix and range.

Inputs (read only): moth master `C:\Users\chris\Pictures\Strehl\strehl-1796662060204-26336-0\master.tiff`
(capture `D:\StrehlCaptures\stack-1796648455445-2293`, 99 planes, a ladder stack), scarab master
`strehl-1796517716087-30520-0`. Build: the reviewer's branch at 1e5b510ba plus the harness, `cargo test
--locked -p strehl-edit --release --lib qhr_ -- --ignored --nocapture --test-threads=1`, lean environment
(`CARGO_BUILD_JOBS=4`, `CARGO_INCREMENTAL=0`, line-tables-only), exit 0, no warnings. Reference CLI for
develop runs: `C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe`.

Harness control, run first: the owner's delivered Web files against the harness's "today" rendition.
Moth: rms of ln luminance 0.0097, high-pass rms 0.013; against the unsharpened rendition 0.111 and the
lane's prototype 0.070. Scarab: 0.0067 / 0.0089 against 0.059 and 0.037. So the harness reproduces what the
owner published, and the published files carry today's sharpening (VERIFIED,
[moth-web-review.txt](qh-code/moth-web-review.txt), [scarab-web-review.txt](qh-code/scarab-web-review.txt)).

## Verdicts

| entry | lane's claim | reviewer's numbers (owner's recipes, whole pictures) | verdict | confidence |
| --- | --- | --- | --- | --- |
| qh-code-01 | Web export gets 0.73-0.75 of the SDR sharpening; new coding switch | 0.81 (moth) and 0.79 (scarab) of the SDR rms effect; the delivered files carry it; the fix needs no code: threshold 0.009-0.010 in the preset matches SDR, the lane's prototype overshoots beside bright scales | LOWERED (real; the prototype is the wrong fix) | high on the mechanism, medium on the look |
| qh-code-05 | HDR over-saturates colour outside sRGB; p95 dE 3.95 / 17.7 | p95 dE 4.86 (moth) / 15.7 (scarab) against SDR Rec.2020; odd extension 2.81 / 3.38; the change it makes is p50 0.6-1.1, p95 2.4-4.3 (under one to two JNDs; 15 in one sparse rim window), largest on silhouette rims | CONFIRMED (size), visibility UNVERIFIED | medium |
| qh-code-02 | 1 px chroma smoothing biases colour at sharp edges; guided filter fixes it (scarab: bright x0.67-0.80, dark x1.29-1.48) | moth render pair tonight: dark side lent x1.31-1.59 (about two JNDs), bright x0.82-0.91; guided x0.94-1.00; but guided keeps 1.4-2.1 x the default's colour noise on bright edges and in hair; ground stays black; real glint cores unaffected | CONFIRMED (bias, larger on the moth), LOWERED (fix is a trade) | high on the bias, medium on the fix |
| qh-code-03 | zoomed-out view shows more light and 6x the sparkle of the Web file | SDR view: +3.9 % light, 4.7 x the pixels over 0.8, of which 2.8 x order and 1.7 x the box filter; against the HDR Web file +2.1 %, 1.5 x over white (1.29 x order); scarab nil | CONFIRMED (mechanism), LOWERED (size) | medium |
| qh-code-04 | ladder rungs resampled twice | reading and DERIVED transfer reproduced; the cores sit above the export's peak, only a 2-photosite ring is in range; a matched simulation at the p95 fraction, developed with the owner's recipe, shows nothing at native scale even at 4x | LOWERED to "real, not visible" | high |

## qh-code-01: HDR sharpening cored in PQ units

**Verdict: LOWERED.** The mismatch is real, on the owner's path, and in the files he published. It is a
calibration of one preset value, not lost quality the code cannot reach, and the lane's prototype is the
wrong fix.

- Reading: VERIFIED. `run_stages` picks `Coding::Pq` for every HDR domain (`export-pipeline.rs:359-362`),
  and `sharpen` cores and scales the detail in those units (`sharpen.rs:123-146`). The Web preset as saved
  has no `gain_map`, so it is the plain PQ AVIF path (`export.rs:329-331`, `avif.rs:187`). The lane's slopes
  reproduce (DERIVED): PQ 0.068 / 0.079 / 0.092 / 0.100 / 0.104 code per unit ln Y at 0.02 / 0.05 / 0.18 /
  0.5 / 0.9 of white, sRGB 0.086 / 0.126 / 0.215 / 0.329 / 0.421.
- The lane's synthetic failing input was not rerun; the whole-picture runs below supersede it.
- MEASURED, whole pictures, owner's recipes, Web size 2546 x 1697 (share of visible pixels moved by over
  0.5 %, rms d ln Y; [moth-web-review.txt](qh-code/moth-web-review.txt),
  [scarab-web-review.txt](qh-code/scarab-web-review.txt)):

  | arm | moth | scarab |
  | --- | --- | --- |
  | SDR, sRGB coding, 0.016 | 48.8 % / 0.144 | 34.1 % / 0.081 |
  | HDR today, PQ, 0.016 (what was published) | 38.7 % / 0.116 | 19.2 % / 0.064 |
  | HDR, the lane's prototype (sRGB of Y / 203, continued above 1) | 48.7 % / 0.153 | 34.7 % / 0.083 |
  | HDR, PQ, threshold 0.010, no code change | 54.0 % / 0.135 | 33.8 % / 0.078 |
  | HDR, PQ, threshold 0.009, the product's own code | 57.3 % / 0.139 | 37.3 % / 0.080 |
  | HDR, PQ, threshold 0.008, no code change | 60.7 % / 0.143 | 41.3 % / 0.083 |

  Lane: 0.73-0.75 of the SDR effect on default-recipe crops. Reviewer: 0.81 and 0.79 on the whole
  pictures with the owner's recipes.
- What "right" is. Reading A (the lane's): the SDR strength is the target, because the threshold 0.016 was
  calibrated on sRGB coding against a flat field (`sharpen.rs:30-34`, ledger rule 9). Reading B: PQ is the
  more perceptual coding (uniform in absolute JNDs), so the HDR coring could be the honest one and the SDR
  one too eager. The evidence favours A for the part of the picture below white: in PQ the 0.016 threshold
  cores texture of 15 to 23 % contrast in the mid-tones, far above the noise the calibration was made
  against (it was set just above an 8 % flat field). Neither reading supports the prototype above white:
  there its extended sRGB slope is 5 to 7 times PQ's (2 % of contrast at 4 x white against 14.7 %), a
  strength no SDR export ever applied (SDR rolls those values off first).
- Control (flat-region first, as rule 9 asks): gradient energy of ln Y on the smoothest decile of visible
  pixels, sharpened over plain: SDR x1.172 / x1.105, today x1.060 / x1.013, prototype x1.171 / x1.109,
  PQ at 0.010 x1.179 / x1.065 (moth / scarab). Gradient energy alone proves nothing; it says the
  threshold 0.010 lets through on flat areas what SDR lets through, no more. It can be fooled by fine
  low-contrast texture inside the "flat" decile, which would read as noise gain.
- A cost the lane did not state, MEASURED: darkening beside bright scales. In the 1 px ring around pixels
  over reference white, the share darkened by more than 20 % and the share at the 0.5 gain clamp: SDR 7.8 %
  / 1.2 % (moth), 2.5 % / 0.3 % (scarab); today 5.3 % / 0.6 %, 1.5 % / 0.2 %; prototype **14.5 % / 3.4 %**,
  **5.3 % / 1.1 %**; PQ at 0.010 6.4 % / 0.7 %, 1.9 % / 0.2 %. The prototype darkens beside highlights
  about twice as often as even the SDR export; the preset change does not
  ([moth-web-mirror.txt](qh-code/moth-web-mirror.txt), [scarab-web-mirror.txt](qh-code/scarab-web-mirror.txt);
  the numpy mirror of `sharpen.rs` reproduces the product's output, median relative difference 0, and the
  Rust prototype's, median 0).
- dE ITP (BT.2124, a JND is about 1) between today and the prototype over visible pixels, moth: p50 0.08,
  p95 8.25, 36 % of pixels over 1; scarab p50 0.00, p95 3.95, 26 % over 1. Per-pixel dE ignores spatial
  frequency, so it overstates how visible a change in 1-2 px texture is.
- Seen with my own eyes: three 300 px windows of the moth at the Web size, one display transform (nits /
  203, Rec.2020 to linear sRGB, clipped, sRGB-coded): orange scales and a black spot (400, 320), green
  scales over a vein (1320, 600), abdomen hair (1200, 1200), today against the prototype; and the owner
  pairs below, today against threshold 0.009. Side by side, the more sharpened arm reads slightly crisper: deeper gaps between scale rows, more defined hair. No rings in any arm at 1:1 or in a 4 x
  enlargement of the brightest scales (585, 320, 72 px). Alone, neither would be called soft. So the second
  reviewer's "no rings, no visible difference on the site's files" holds for rings; for strength, the
  difference is visible only side by side.
- Corrected gain: the published Web files get about 0.8 of the sharpening the preset gives an SDR export.
  Setting the Web preset's threshold to 0.009 gives SDR-equivalent strength, MEASURED with the product's
  own export path: rms 0.139 against SDR's 0.144 (moth), 0.080 against 0.081 (scarab), with the 1 px ring
  beside highlights darkened by over 20 % in 6.6 % / 2.0 % of its pixels (SDR 7.8 % / 2.5 %, today 5.3 % /
  1.5 %).
- Fix: no code. The owner's preset already has the control (memory, "add no setting for what existing
  settings already allow"). Offer: Web preset threshold 0.009, shown as the owner-ready pair below. If a
  code default is wanted later (a different default threshold for HDR exports), it changes only new
  presets. The lane's `STREHL_HDR_SHARPEN_CODING=srgb` is not recommended: above white it sharpens bright
  edges harder than any SDR export does.
- Confidence: high that the Web file is sharpened less than an SDR export at the same setting, and that
  0.009 closes it. Medium that the owner wants it: the difference is visible side by side only, and it is a
  look. The pair decides.

## qh-code-05: the HDR display curve passes negative channels

**Verdict: CONFIRMED** in mechanism, direction and size on the owner's recipes. **Visibility UNVERIFIED**:
the colours in question lie outside sRGB, and no wide-gamut viewing was possible in this review.

- Reading: VERIFIED. `developed_sample` returns a negative channel untouched (`image.rs:446-448`) and curves
  every other channel on sRGB-coded values (`:449-460`); near zero the curve's slope is 0.45 above and 1.0
  below. The desktop's HDR view uses the same function on the box mean (`display-region.rs:231`). The
  reviewer's reimplementation (`qhr_hdr_negative_channels`) equals `developed_sample` on every sampled
  pixel (0 mismatches).
- MEASURED, whole pictures with the owner's recipes, every third pixel, visible and under 0.6 of white
  ([neg-moth.log](qh-code/neg-moth.log), [neg-scarab.log](qh-code/neg-scarab.log)). Pixels with a negative
  sRGB channel: moth 7.7 % (lane, default recipe, crop: 8.0 %), scarab 6.6 % (lane 0.8 %: the owner's
  vibrance 50 and saturation 10 push many more colours out of sRGB). dE OKLab x100 against the SDR
  Rec.2020 rendition, p50 / p95, and the chroma ratio at p95:

  | arm | moth | scarab |
  | --- | --- | --- |
  | control, no negative channel (today) | 0.11 / 0.96 | 0.39 / 1.17 |
  | today | 0.75 / 4.86, chroma x1.34 | 0.98 / 15.68, chroma x2.58 |
  | odd extension (the lane's fix) | 0.70 / 2.81, chroma x1.11 | 0.55 / 3.38, chroma x1.35 |
  | curve in Rec.2020 primaries (reviewer's alternative) | 0.46 / 5.26 | 0.55 / 9.72 |

  Lane (default recipe, crops): p95 3.95 / 17.70 today, 1.85 / 3.58 odd. Same picture.
- What "right" is. Reading A (the lane's): the HDR rendition should be the SDR rendition in the wider
  gamut, and the code's own comment says so (`image.rs:441`, "match the original SDR midtone style"). Reading
  B: a per-channel S-curve is itself a saturation boost for small positive channels, so passing a negative
  channel is the neutral choice and the odd extension is a desaturation. The measurement favours A in
  direction: today's tail is 1.3 to 2.6 times as chromatic as the SDR Rec.2020 rendition; the odd extension
  brings it to 1.1 to 1.35. The reviewer's alternative (the curve in the output primaries) reproduces the
  SDR Rec.2020 rendition exactly where a colour is inside Rec.2020 (control 0.00) but leaves a worse tail,
  so a share of these pixels is outside Rec.2020 as well. On the scarab 27 % of the master's negative pixels
  are under 0.02 of white: dark noisy colour, not reflectance.
- Where it lands, MEASURED on two native 300 px windows per subject (moth (0, 778) and (2900, 1500),
  scarab (3284, 1814) and (4800, 3000)): the change today -> odd is p50 0.6-1.1 and p95 2.4-4.3 (one JND
  is about 2) where such pixels are dense, p95 15 in the one window where they are sparse (444 pixels, all
  at the silhouette), and the largest changes lie along silhouette rims against the ground and in dark gaps, not on
  the open body ([scarab de map](qh-code/c5/scarab-x3284-y1814-de-today-vs-odd-x10.png)). Those rims are
  where qh-code-02's smoothing writes negative camera channels, so the two entries meet there.
- Seen: the four-arm panel of the scarab window under an sRGB-clipped transform shows no difference to my
  eye; that transform clips the very colours at issue, so it settles nothing.
- Corrected gain: as the lane says, with the owner's recipes. Fix as the lane proposes
  (`STREHL_HDR_CURVE_NEGATIVE=odd`, default `pass`, off byte-identical); the SDR path untouched.
- Confidence: medium. A pair on the owner's HDR display (moth and scarab HDR exports, `pass` against
  `odd`) is the test. Low cost, no rule 51 exposure beyond one branch per channel.

## qh-code-03: the zoomed-out view develops a mean; the export reduces what it developed

**Verdict: CONFIRMED in mechanism, LOWERED in size** for the file the owner publishes, and the lane's
bright-pixel figure is part filter, not all order.

- Reading: VERIFIED. The view averages the scene-linear samples (after the neighbourhood stage) over each
  display pixel and develops the mean, both for its SDR codes (`display-region.rs:163-194`) and its HDR
  texture (`:231`); the export develops each source pixel and reduces in display-linear light or nits
  (`export-pipeline.rs:340-353`).
- MEASURED, whole pictures, owner's recipes, stride 4 (2376 x 1584). The placebo the lane did not run:
  the export's order with the view's own filter (develop at full size, then the same 4 x 4 box), which
  separates the order from the filter ([view-placebo-moth.txt](qh-code/view-placebo-moth.txt),
  [view-placebo-scarab.txt](qh-code/view-placebo-scarab.txt)):

  | moth | view | export's order, view's box | export (Mitchell) | order alone | filter alone |
  | --- | --- | --- | --- | --- | --- |
  | SDR mean luminance | 0.0519 | 0.0500 | 0.0500 | x1.039 | x1.000 |
  | SDR pixels over 0.8 | 0.622 % | 0.224 % | 0.132 % | x2.8 | x1.7 |
  | HDR mean (x white) | 0.0577 | 0.0565 | 0.0565 | x1.021 | x1.000 |
  | HDR pixels over white | 0.820 % | 0.634 % | 0.542 % | x1.29 | x1.17 |

  Scarab: no difference (SDR mean x0.996, over 0.8 0.31 / 0.26 / 0.24 %). Lane (moth crop, default recipe,
  SDR): mean x1.044, over 0.8 six-fold. The mean is all order (the lane said so); the bright-pixel count is
  about two thirds order and one third the box's narrower footprint.
- What "right" is. Reading A: the export's order makes the Web file a faithful miniature of the developed
  full-size picture (what the eye integrates when the full picture is viewed from farther away). Reading
  B: the view's order is the development of a camera with larger pixels, and has its own physical sense;
  finish.md D5 tried giving the export that order and stopped it. Neither order is wrong. The defect is
  that the owner judges at one order and publishes the other. The evidence says the gap is real for an
  SDR desktop view of the moth (4.7 x the bright pixels, +4 % light; +9 % light in the brightest green
  window) and small for the HDR Web file (+2 % light, 1.5 x the pixels over white, 1.29 x of it order).
- Seen: moth window (1232, 560), 300 px of the view grid, side by side. SDR: the view is visibly brighter
  and crisper in the green scales than the export at the same size. HDR, two stops down: the same
  direction, smaller.
- Fix: the lane's "export size" zoom stop (develop, then reduce, only at that stop) is the right shape.
  Developing every source pixel for each redraw of a zoomed-out view would cost a full-size develop per
  slider move (about 1.5 s for 60 MP, from the harness's timing of two renditions), so a general switch of
  the view's order would fail rule 51's smoothness test; the stop must be measured before and after.
- Confidence: medium. The gap is measured and seen on one of two subjects; whether it misled any of the
  owner's choices is ARGUED.

## qh-code-04: a ladder rung's samples are resampled twice

**Verdict: LOWERED to "real, not visible".**

- Reading: VERIFIED, with a correction. `value_from` interpolates a shorter rung with Catmull-Rom at the
  rung's measured shift (`highlight-fusion.rs:1463-1468`, `:1973`), the result is stored in the longest
  rung's members and the gather pulls it again. The lane says the brightest glint cores take the rung's
  value. The rung replaces every site whose **5 x 5** neighbourhood reaches the ramp: `top` is the maximum
  over `GUARD = 2` (`:1478-1486`, `:198`), so the replaced sites are the cores **and a 2-photosite ring**.
  The cores themselves sit above the export's peak: on the moth the ramp starts at 0.75 x the companion
  ratio 24.9, about 18.7 master units, which is 10.5 x display white (1.786) against the HDR peak of 4.93 x
  white (1000 nits); every core is clipped or blended to the peak in every export. Only the ring can show.
- DERIVED, reproduced: the extra interpolation's transfer at 0.375 cycles/px is 0.839 at the median vertical
  fraction (0.215) and 0.581 at the p95 (0.42). Averaged over a uniform gather fraction, the double pull's
  transfer over the composed pull's is exactly |H_f|, so the lane's figure holds in expectation.
- MEASURED, simulation on real glints (`ladder_sim.py`): a 384 px native crop of the moth master at the
  densest glint field, origin (6140, 1856). Two arms with the same net displacement: `composed` pulls every
  site once at f + g (the lane's fix); `today` pulls the replaced sites (cores over 18.7, grown by 2, then
  by 2 more for the second pull's footprint) at f, then at g. f = p95 (0.185, 0.42) and median (0.084,
  0.215), g = (0.25, 0.25). Control: f = 0 gives identical arms (difference 0). Touched: 2.5 % of the crop.
  Relative change in the touched ring between white and the HDR peak: median 3.4 %, p95 11.8 % (p95
  fraction); 2.1 % and 6.9 % (median fraction) ([sim-p95.txt](qh-code/ladder/sim-p95.txt),
  [sim-p50.txt](qh-code/ladder/sim-p50.txt)). Both arms developed with the reference CLI and the owner's moth
  recipe (`develop --hdr --color-space rec2020 --quality 100 --speed 6`; the recipe's spatial grid is
  misplaced on a crop, identically in both arms): dE ITP over the touched sites p50 4.1, p95 17.1 (p95
  fraction); 2.9, 11.4 (median); over all pixels p50 0.69, which is the encoder's own floor (outside the
  mask the inputs are identical).
- Seen: the two developed arms side by side at 1:1, two stops down so light to 4 x white is unclipped, and
  a 4 x nearest-neighbour enlargement of the densest 96 px: I see no difference in the cores or their rings
  ([pair](qh-code/ladder/moth-p95-pair-ev2.png), [enlargement](qh-code/ladder/moth-p95-zoom4-x234-y102.png)).
  The simulation applies the double pull to the finished master, after the fold and the restoration; the
  product applies it per frame before them, and the fold averages frames with different fractions, so the
  real difference is at most this.
- Fix: none recommended now. The lane's `STREHL_HIGHLIGHT_LADDER_PULL=composed` adds a second sparse list
  through the gather on CPU and device (rule 51) for a change nobody can see at the owner's settings. Reopen
  if an export's peak is raised far enough to show ladder cores (over about 10 x reference white).
- Confidence: high.

## qh-code-02: the colour-difference smoothing moves colour at sharp edges

**Verdict: CONFIRMED, and larger on the second subject; the guided fix LOWERED to a trade.** The bias is
real, about two OKLab JNDs on the dark side of the moth's scale edges, and seen at native scale. The
guided prototype removes it but leaves 1.4 to 2.1 times the default's colour noise on bright edges and
in hair: a trade the owner should see, not a clean gain.

- Reading: VERIFIED. `smooth_chroma` replaces red and blue by green plus a 1 px Gaussian of their
  difference from green (`colour-carry.rs:98-109`), once per render on the CPU at the write, after the
  restoration (`merge_cmd.rs:14082-14096`), and the glint layer's copy the same way
  (`glint-layer.rs:1555-1566`). The desktop does not set `STREHL_CHROMA_FILTER` (`jobs.rs:1063-1130`), so
  the default `smooth` is the owner's path. It is not a per-frame stage and does not run on the device:
  the guided version would cost once per render at the write, not per frame.
- The lane's render pair (scarab) was deleted before review. Its committed crops were examined: carry raw,
  default and guided, colour tripled, at native scale. The guided arm keeps the pit's red rim and the
  stripe edges closer to the raw arm while staying as quiet as the default on the open elytra; the
  differences are slight even tripled, as the lane says.
- What "right" is. The lane takes the raw arm as truth. That is fair for the signed bias (the sign follows
  bright against dark, which neither noise nor lateral colour does: residual lateral colour, about 1 px rms
  red against green in the record, changes sign with edge orientation and averages out of a signed mean),
  and not for the chroma ratio of dark pixels, where the raw arm's noise inflates its chroma (the guided
  arm's dark-side ratio of 0.86 is that, not a loss).
- The decision record. `colour-carry.rs:85-97` records why 1 px was chosen: signal to noise 11.9 / 12.8 /
  11.8 against raw's 5.8 / 12.8 / 3.5, with colour-edge coherence 0.92-0.94 of the plain render (2 px:
  0.60). The record's own road to better edge colour is the measured filter (4S item 3,
  `STREHL_CHROMA_FILTER=measured`, built, off, waiting for a second subject and the CA components). A
  guided filter is a third road; it does not contradict the record, which chose the 1 px width for noise
  and accepted the edge cost. Its fixed range (0.25 in ln G) is a private noise assumption: in deep shadow
  the weights follow noise. AGENTS asks for one injected noise model; a version for the product should take
  its range from the model (the variance of ln G is sigma^2 / G^2), not a constant.
- Second subject, MEASURED: the sunset moth rendered twice tonight with the reference build in the
  desktop's environment (`scripts/render.py`, GPU fold, fresh cache each, capture
  `D:\StrehlCaptures\stack-1796648455445-2293`): default 97.2 s, `STREHL_CARRY_RGB=raw` 99.4 s, both exit 0,
  peak working set 17.1 / 17.4 GB, lowest available 17.4 / 16.2 GB ([render-runs.txt](qh-code/render-runs.txt)).
  The lane's mirror run on the raw arm equals the default arm (median relative difference 1e-7 to 7e-5;
  69-98 % of samples within 1e-3, the rest the glint layer's). Five native 400 px windows, the reviewer's
  own classes on the raw arm's green ([chroma-moth.txt](qh-code/chroma-moth.txt)); signed mean OKLab x100
  against the raw arm and the chroma ratio:

  | window (origin) | class | default | guided |
  | --- | --- | --- | --- |
  | orange scales, black spot (2000, 1700) | bright side, 2301 px | dL -0.87 da -0.28 db -1.20, x0.89 | +0.14 +0.26 +0.03, x1.00 |
  | | dark side, 1604 px | +3.18 +1.84 +3.31, x1.31 | +0.03 -0.12 +0.21, x0.99 |
  | green scales, vein (4950, 2250) | bright side, 3478 px | -0.00 +1.42 -1.37, x0.82 | -0.02 -0.01 -0.07, x0.99 |
  | | dark side, 4267 px | +0.42 -3.26 +3.38, x1.57 | +0.09 -0.07 +0.28, x0.99 |
  | abdomen hair (4550, 4550) | dark side, 4004 px | -0.19 -2.36 +1.45, x1.56 | +0.04 -0.06 +0.14, x0.94 |
  | glint field (6140, 1856) | dark side, 6669 px | +0.73 -3.69 +3.89, x1.59 | +0.07 -0.03 +0.21, x1.00 |
  | edge to the ground (4800, 5900) | bright side, 3980 px | -0.02 +0.04 -0.08, x0.84 | +0.01 +0.03 +0.02, x0.96 |

  Standard errors 0.01-0.14. Dark-side pixels with camera R or B under -0.01: default 4.2 / 4.3 / 0.2 /
  10.4 % in the first four windows, guided 0. The dark-side shift on the moth (up to 3.7 / 3.9 in a and b)
  is about twice the scarab's.
- The cost, MEASURED on the same windows: colour noise (OKLab a / b minus its 5 x 5 mean, x100) on the
  bright side of edges, default 1.98 / 1.63, 1.99 / 2.06, 0.94 / 0.94, 0.44 / 0.47 against guided 2.79 /
  2.32, 2.45 / 2.70, 1.56 / 1.53, 0.91 / 0.90; raw 3.33 / 2.58, 2.79 / 3.08, 1.89 / 1.89, 1.16 / 1.10. On
  the bright side of an edge the guided filter averages only with like neighbours, so it keeps half to
  three quarters of raw's colour noise. The lane's flat control (open flat areas) is equal in both arms
  (0.09 / 0.20 at 23 px; the moth has few flat pixels); the cost sits where the gain is, at edges.
- Glints, MEASURED: on real glint cores the default's colour noise already equals raw's (8.44 / 5.61
  against 8.20 / 5.43; 5.19 / 5.85 against 5.10 / 5.69): the glint layer, not the smoothing, decides the
  cores. Guided is lower there (6.50 / 4.26, 4.38 / 4.88) and in the 2 px ring. The synthetic risk below did
  not show on real glints.
- Ground, MEASURED (window (4800, 5900), 35 445 ground pixels under 2 x the baseline black): mean channels
  equal in the three arms to 1e-5; share with a channel over black + 1/1000 of white raw 0.079 %, default
  0.020 %, guided 0.039 %. The ground stays black.
- Seen with my own eyes, native scale, 300 px, one transform (linear / display white, clipped,
  sRGB-coded), raw | default | guided: in the glint field (6190, 1906) the default puts green into the dark
  gaps between scales and evens the scale centres' colour, while raw and guided keep the gaps dark and the
  centres' yellow; visible tripled, and slightly at 1:1 without boost
  ([pair](qh-code/c2/moth-x6190-y1906-s300-raw-default-guided.png),
  [tripled](qh-code/c2/moth-x6190-y1906-s300-raw-default-guided-sat3.png)). In the hair (4600, 4600) the
  guided arm is visibly more speckled inside the scales, and no new fringe appears on the hairs
  ([tripled](qh-code/c2/moth-x4600-y4600-s300-raw-default-guided-sat3.png)).
- Synthetic check, MEASURED (`glint_noise.py`, the lane's own functions; white Gaussian glints of core
  sigma 0.6 / 1.0 / 2.0 px at 20 x the body's green, shot noise with the body's green at S/N 60):
  colour-difference noise in the cores relative to their green, raw 0.0078 / 0.0075 / 0.0076, product
  0.0018 / 0.0020 / 0.0021, guided 0.0065 / 0.0050 / 0.0036 ([glint-noise.txt](qh-code/glint-noise.txt)).
  On real glints the glint layer makes this moot (above).
- Cost in time: DERIVED, not timed. A 7 x 7 cross-bilateral with one exponential per tap on 60 MP and two
  planes is about 3e9 exponentials against the separable Gaussian's 1.7e9 multiply-adds: on the order of
  one second on the CPU at the write, plus the glint layer's copy. Rule 51 applies (the write is on the
  render's critical path): measure on a typical and a glint-heavy stack before shipping.
- Corrected gain: on the moth's dark sides the lent colour falls from x1.31-1.59 to x0.94-1.00 and the bright
  sides keep x0.96-1.00 against x0.82-0.91, about two JNDs along every sharp scale edge at native scale,
  invisible at the Web size; paid for with 1.4-2.1 x the default's colour noise on the bright side of
  those edges.
- Fix: as the lane proposes, default off (`STREHL_CHROMA_FILTER=guided`, `smooth` byte-identical), with the
  range taken from the injected noise model rather than the constant 0.25 (that is what lets it average
  noise at a bright edge without crossing it), then a pair for the owner and rule 51 timings. A
  narrower alternative to test: guided weights only where the neighbour is much darker (the dark side's
  borrowing is the larger error), which keeps today's smoothing elsewhere.
- Confidence: high that the bias exists and is larger on the moth (two subjects, mirror control, seen);
  medium that a noise-model range makes the guided filter a net gain.

## Negatives: what the reviewer tried to break

- **AVIF signalling** (lane: Kr/Kb match the signalled matrix, full range, VERIFIED by reading). Tried on
  the owner's delivered Web files decoded by libavif, which trusts the file's nclx: dE ITP against the
  export's own rendition p50 0.84 / 0.71, the most saturated decile p50 0.90 / 0.71, mean Ct and Cp offsets
  under 0.07 (moth / scarab). The metric made to fail first: the same files re-decoded with BT.709's
  coefficients give 5.27 / 2.01 on the saturated decile and offsets up to 1.35. **Survives** (VERIFIED,
  `signalling.py`).
- **Mitchell resize clean, unclamped, HDR in nits.** Tried: the kernel's negative lobes beside a glint far
  above a dark body could take a neighbour below zero, which the PQ coding would turn black (dark rings at
  the Web size). On both Web renditions (after `hdr_gamut`, which is where the export encodes): no
  negative sample at all; zero-luminance pixels within 4 px of light over 2 x white: 38 of 61 392 (moth),
  0 of 19 583 (scarab), scattered, no ring. **Survives** (MEASURED).
- **Resampling count in the engine.** Re-read for the ladder only: the lane's count is right except that
  the ladder's second pull reaches a 2-photosite ring as well as the cores (qh-code-04 above). Otherwise
  not broken.

## Found on the way (not in the lane's log)

- MEASURED: the lane's qh-code-01 prototype darkens the 1 px ring beside bright scales twice as often as
  even the SDR export (14.5 % against 7.8 % of ring pixels by over 20 %, moth). The sRGB curve continued
  above white is steeper than any coding an SDR export applies there.
- MEASURED: the owner's existing preset threshold reaches the SDR-equivalent HDR sharpening (0.009);
  qh-code-01 needs no code.
- MEASURED: qh-code-03's bright-pixel ratio is a third filter (box against Mitchell), two thirds order.
- MEASURED: qh-code-02's guided prototype keeps 1.4-2.1 x the default's colour noise on the bright side of
  edges and in hair (moth), a cost the lane's flat control could not see.
- MEASURED: qh-code-05's largest changes are on silhouette rims, where qh-code-02 writes negative camera
  channels: the two defects compound at the edges of the subject in HDR exports.
- MEASURED: the HDR view's texture is the developed box mean too (`display-region.rs:231`), so an HDR
  desktop view carries qh-code-03's order as well (the HDR rows above, 1.29 x from order); the lane
  measured only the SDR view against an SDR export.

## Not checked

- qh-code-02's guided filter with a range from the noise model (not built); its time on the device or CPU.
- The lane's synthetic failing inputs as such (the whole-picture runs replace them); the lane's
  `colour-carry.rs` test was read, not run.
- Viewing on an HDR or wide-gamut display (qh-code-05's visibility; qh-code-01's pair as the owner will
  see it).
- The other six negatives (pyramid phase, f32 accumulation, companion variance, u16 rounding, square-root
  restoration bias, device against host arithmetic), and the lane's ideas list.

## Owner-ready pairs

In [qh-code/owner-pairs/](qh-code/owner-pairs/). Each is two 300 px panels side by side with a 4 px grey
gutter, both made by the product's own code.

- `qh-code-01-moth-web-x400-y320-s300-today-vs-threshold0.009.png`: the sunset moth's Web export as
  published (left) and with the Web preset's sharpening threshold at 0.009 instead of 0.016 (right). Web
  size 2546 x 1697, origin (400, 320), 300 x 300; nits / 203, Rec.2020 to sRGB, clipped, sRGB-coded.
- `qh-code-01-scarab-web-x1040-y760-s300-today-vs-threshold0.009.png`: the same for the green scarab, origin
  (1040, 760) at the Web size.
- `qh-code-03-moth-x1232-y560-s300-sdr-view-vs-web-export.png`: what the desktop shows zoomed out to a
  quarter (left) against the Web-size export resized to the same 2376 x 1584 (right), SDR, origin
  (1232, 560), 300 x 300, each in its own sRGB codes. Same pair in HDR, two stops down:
  `qh-code-03-moth-x1232-y560-s300-hdr-view-vs-web-export-2stops-down.png`.

## Kept on disk and how to rerun

- Scratch `C:\strehl-scratch\impl\qh-review-code\`: scripts, logs and text outputs only (about 200 KB).
  Deleted once their numbers and PNGs were recorded here: the cargo target, the full-size and Web-size
  buffers, the ladder TIFFs and AVIFs, the crops, the scratch copies of the owner's presets, and the moth
  render pair (both masters, photographs and caches, 1.9 GB). To rebuild the pair:
  `python -I render.py moth-default D:/StrehlCaptures/stack-1796648455445-2293` and the same with
  `moth-carryraw ... STREHL_CARRY_RGB=raw`.
- Harness: `crates/strehl-edit/src/qh-review-code-tests.rs` (tests `qhr_web_renditions`,
  `qhr_hdr_negative_channels`, `qhr_view_against_export`, `qhr_full_renditions`; inputs `QHR_MASTER`,
  `QHR_RECIPE`, `QHR_OUT`, optional `QHR_WINDOW`, `QHR_STRIDE`, `QHR_LONG_EDGE`, `QHR_THRESHOLD`). Scripts in
  [qh-code/scripts/](qh-code/scripts/): `sharpen_review.py`, `sharpen_mirror.py`, `signalling.py`,
  `owner_pair.py`, `neg_crops.py`, `view_review.py`, `view_placebo.py`, `ladder_sim.py`, `avif_pair.py`,
  `glint_noise.py`, `chroma_review.py`, `render.py`.
- No key-holding file was opened, copied, printed or hashed: under `%LOCALAPPDATA%\strehl` only
  `develop-presets.json`, `export-presets.json` and `projects.json` were copied to scratch, and only the
  export presets were read.

## Second look (the lane's second pass, head 98591def6, merged at f113ac49f)

Same method as above: the code reread, the owner's own recipes, the export's own `develop_value`, crops
looked at. New harness tests `qhr_ground_collar` and `qhr_turned_crop` in
`crates/strehl-edit/src/qh-review-code-tests.rs`; evidence under [qh-code/second/](qh-code/second/).

| item | lane's claim | reviewer's numbers | verdict | confidence |
| --- | --- | --- | --- | --- |
| qh-code-06 | ground key keeps a 10-20 px grey collar (dragonfly 0.37 / 0.27 / 0.11 nits at 3-6 / 6-10 / 10-16 px); two prototypes cut it 3-10x for 8 % of the edge light | the owner uses this key on 1 of 19 photographs (8236-0; the dragonfly carries the older dark key, which has no disc); there, owner's recipe: 0.11 / 0.081 / 0.043 nits, a mean of 1.8 / 1.3 / 0.7 SDR codes; not visible at normal brightness, seen at +4 stops; the "8 %" is the pedestal taken off the subject (a black-point shift), not light lost by removing the disc; removing the disc alone takes the 6-16 px collar down about 40 % and leaves the subject's light whole | LOWERED (real, invisible at normal brightness; one picture) | high |
| qh-code-07 | straightened crop resampled twice: 0.69 / 0.56 of the power at 0.35-0.45 / 0.45-0.5 cycles/px | reproduced at full size with the owner's recipe (0.705 / 0.585); at the Web size every band 0.99-1.02; no photograph in the library is straightened | CONFIRMED (mechanism), LOWERED (no cost on the owner's pictures or at the Web size) | high |
| white level 15360 | not changed without a rig linearity measurement | qh-raw's measurement holds for red and green near the top, not for blue; moving `white` changes nothing on a fused stack, since the hand-over ramp completes at 14796 raw; on unfused stacks it would add 0.096 stop of coloured highlight above about 1.2 x display white; it breaks saved master-unit values | NOT WORTH IT | high |
| negative: glint weight cap unreachable | the tap reads member 1 before fusion, so the cap never binds | the stated reason is wrong (the glint layer reads the fold's fused energies); the result holds on five real masters, with the moth at 0.76 of the cap | SURVIVES, reason corrected, thin margin | medium |
| negative: blue cutoff costs nothing | blue's band power moves under 1 % | moth render pair tonight (blue at the rule against blue at green's): dE OKLab x100 between arms p99 0.23-0.63, no pixel over 2, blue-yellow shift at edges at most 0.18; blue's band power moves up to 8.6 % in two windows, not under 1 %, and still does not reach the picture | SURVIVES (a stronger test) | high |

### qh-code-06: the ground key's collar

- Reading: VERIFIED. The key's light is `max(luma - pedestal, 0)` blurred at sigma 3/9504 of the long edge,
  then its maximum over a disc of radius 8/9504 (`neighbourhood.rs:394-451`); the membership is 0 above
  `T x 2^softness` (`recipe-finishing.rs:324-347`); the output is `v (1 - m)` on the sample with its
  pedestal (`neighbourhood.rs:546-563`). Control: today rebuilt from `ground_key` and `membership` equals
  the neighbourhood stage in every sample (0 of 8.6 M differ).
- Which pictures. The owner's 19 edit files: the ground key (`key: ground`) on one,
  `strehl-1796501579584-8236-0` (a spined beetle; threshold 0.000488, pedestal 0.000479, softness 1); the
  older dark key on three (the dragonfly `strehl-1795715293316-42828-0` among them: threshold 0.0079,
  softness 4), which is a local mean with no disc (`neighbourhood.rs:165`, `:580-667`); no backdrop on the
  other fifteen, the moth and the scarab included (their ground is the baseline's black). The lane measured
  the dragonfly with a freshly measured ground key and the default recipe: a picture the owner did not
  make.
- MEASURED on 8236-0 with its own recipe and key, a 2400 x 3600 region of the legs at (500, 800), the
  export's own development (`qhr_ground_collar`, [collar8236.txt](qh-code/second/collar8236.txt)). Open ground
  by distance from the outline:

  | distance px | HDR nits: today | pedestal off (p1) | p1 and no disc (p2) | no disc, pedestal kept (p2b) | SDR mean code, today | share of pixels with a code of 3 or more, today |
  | --- | --- | --- | --- | --- | --- | --- |
  | 1-3 | 0.161 | 0.115 | 0.115 | 0.160 | 2.75 | 91 % |
  | 3-6 | 0.111 | 0.066 | 0.064 | 0.098 | 1.84 | 64 % |
  | 6-10 | 0.081 | 0.037 | 0.034 | 0.051 | 1.34 | 42 % |
  | 10-16 | 0.043 | 0.019 | 0.017 | 0.025 | 0.70 | 23 % |
  | 16-24 | 0.011 | 0.006 | 0.005 | 0.007 | 0.18 | 7 % |
  | 32 and more | 0.000 | 0.000 | 0.000 | 0.000 | 0.00 | 0 % |

  Unkeyed ground far from the subject: 0.03 nits. The 1-3 px band is mostly the subject's own optical
  glow, which no arm removes.
- Visible? Seen with my own eyes, 300 px native windows, one transform per row. At the export's own SDR
  codes (unkeyed, today, p2 side by side) I cannot see a collar on any of three windows: its mean code is
  1-3 of 255 beside a lit subject. Lifted 4 stops (x16 in display-linear light) it is plain: a grey band
  along the spines and round grey discs around isolated specks, the disc's own shape
  ([lifted](qh-code/second/lib8236-master-x1028-y3886-s300-sdr-lift4-today-p1-p2.png),
  [3 x enlargement](qh-code/second/lib8236-x695-y2939-s120-zoom3-lift4-unkeyed-today-p2b-p2.png)). On an
  HDR screen it is 0.04-0.16 nits against a true black: perhaps at the threshold of seeing in a dark room
  on an OLED, beside a subject of 1 nit and more (UNVERIFIED; not viewed).
- The "8 % of the edge light". On 8236-0 the subject's pixels within 3 px of ground keep 1.246 nits today,
  1.197 with p1 or p2 (-3.9 %) and 1.246 with p2b. All of it is the pedestal subtracted from the subject;
  removing the disc takes none. On thin structures (spines and setae 4 px wide or less, 81 334 px) p1 and
  p2 leave the median pixel 0.83 of its light (the black-point shift again), p2b 1.000.
- Hairs and tips. The disc exists, by the record, so that "a one-quad seta keeps its light"
  (`experiments/specular-subject-impl-2026-12-04/README.md`, GT1). Removing it (p2b) takes 47 of the 81 334
  thin pixels under half their light where today keeps them, in clusters of 2 to 4 px; in the 3 x
  enlargement of the largest cluster I see no spine or tip lost. On these bright spines the fault the disc
  guards against does not return. On faint translucent hair or a wing membrane it may (the lane saw proto
  2 darken a membrane); none of the owner's ground-keyed pictures has one, so this is untested.
- Corrected gain: on the one picture, about 40 % off the 6-16 px collar by removing the disc (p2b), with
  no change to the subject; the pedestal subtraction (p1) takes more of the collar but darkens the
  subject's dark parts by the ground's level, a tone change the owner should choose, not a fix. Neither is
  visible at normal brightness.
- Fix, if wanted: the disc limited to the outline as the lane proposes (`GROUND_KEY_DISC=outline`,
  default `full`), and the pedestal taken off in proportion to the membership (ground only) rather than
  everywhere (untested). Not urgent.
- Owner-ready pair: `owner-pairs/qh-code-06-lib8236-x1028-y3886-s300-sdr-lift4-today-vs-nodisc.png`: the
  beetle's leg spines, master origin (1028, 3886), 300 x 300, the export's SDR codes **lifted 4 stops**
  (x16 in display-linear light, then sRGB-coded); today (left) against the key without its disc (right).
  The same crop unlifted, `...-sdr-lift0-today-vs-nodisc.png`, shows no difference.

### qh-code-07: the straightened crop's second resample

- Reading: VERIFIED. `Geometry::Turned` samples the scene-linear master with `catmull_rom` at every
  output pixel (`export-pipeline.rs:104-129`), before the resize; the engine's own pull is not composed
  with it.
- MEASURED, the scarab with the owner's recipe, the crop (0.1, 0.1)-(0.9, 0.9) straight against turned by
  0.5 degree, through the Web preset's staged path without sharpening (`qhr_turned_crop`; turned over
  straight luminance power by band of cycles per output pixel, Hann window, central 2048 / 1024 px;
  [turned-scarab.txt](qh-code/second/turned-scarab.txt)):

  | size | 0.02-0.05 | 0.05-0.15 | 0.15-0.25 | 0.25-0.35 | 0.35-0.45 | 0.45-0.50 |
  | --- | --- | --- | --- | --- | --- | --- |
  | full, 7604 x 5068 | 1.006 | 1.015 | 0.986 | 0.879 | 0.705 | 0.585 |
  | Web, 2546 x 1697 | 1.002 | 1.006 | 1.013 | 1.017 | 1.012 | 0.993 |

  At the Web size (a reduction of 3.0 here, 3.7 uncropped) the output's Nyquist sits at 0.17 cycles per
  source pixel, where Catmull-Rom passes about 0.99 of the power: the loss does not survive the resize.
  Seen: at full size the turned crop's fine green grain is slightly softer side by side
  ([pair](qh-code/second/scarab-full-x3652-y2384-s300-straight-vs-turned.png)).
- No edit file in the library carries a crop, straight or turned (19 of 19 checked).
- Verdict: the lane's numbers stand for a full-size export of a straightened crop; nothing for the Web file
  or for anything the owner has made. A fix (Lanczos 3 for the turn) is cheap but has no customer yet.

### The white level (15360)

- What 15360 feeds (reread): the picture's scale (`(v - black) / (white - black)`), the chroma roll-off's
  end `top = (white - black) / (16383 - black) = 0.9355` of the ceiling (`strehl-core/src/color.rs:291-306`,
  set on purpose so the roll-off ends where the merge's hottest pixel sits; BUILD-HIGHLIGHT), the
  restoration's tile test at 0.80 of `white - black` (`optical-restore.rs:172`), the pixel-shift windows'
  clip fraction and the noise model's range. The highlight hand-over does **not** use it: the ramp runs 0.75
  to 0.90 of `16383 - black` (`highlight-fusion.rs:195-196`, `:1847-1851`), so on a fused plane every base
  sample over 0.90 x 15871 + 512 = 14796 raw is already the companion's, below 15360. The coordinator's
  "0.09 stop higher before a rung takes over" therefore does not happen: the rung's take-over does not move.
- qh-raw's linearity, checked: one run, one plane (`linearity-s2293-p1.txt`), member 1 of the base (1 s)
  against its rungs (0.1 s, 0.01 s), 8 x 8 blocks binned by the base block's maximum. Near the top, red
  reads 0.9957 (14848-15400 DN over black, 56 blocks) and 0.9990 (15400-15871, 50), green 0.9969-0.9980
  (140 and 103 blocks), against 1.000 at mid-level: linear within 0.4 % to the container for red and green.
  **Blue has no block above 8000 DN** in that run: unmeasured near the top. The eight runs support the bit
  depth (every code used), not the linearity. The block maximum binning puts one sample of each block near
  the top and the rest lower, so the top bins test fewer samples than their counts suggest.
- What moving `white` to the measured clip would change in a finished picture:
  - Fused stacks (7 of the library's 23 renders fuse highlight groups, 5 to 23 planes each, by their
    render logs; the recent ones): the scale is absorbed by the baseline, which places white on the subject (no
    visible change); the roll-off's end moves from 0.9355 to 1.0 of the **fused** ceiling (24 to 102 times
    the base's clip), far above any export's peak (4.9 x reference white): invisible; more restoration tiles
    pass the 0.80 test (12 697 against 11 878 DN), which can move the cutoff fit near highlights. Gain: none.
  - Unfused stacks (the other 16 renders, older): base samples from 15360 to 16383 raw (0.096 stop) would keep
    their colour instead of being rolled to neutral; on the moth's base frames 0.07 % of active samples sit
    there. In those pictures that is highlight at about 1.2 x display white and above (ARGUED from the
    placement), inside the SDR shoulder and about 240-250 nits in HDR. Gain: small, on old pictures, not shown.
  - What could break: every saved value in master units changes by 6.9 % on a re-render (the ground key's
    threshold and pedestal on 8236-0: 0.096 stop off), caches keyed on the binary rebuild (rule 52), the
    restoration's tile choice and fit near highlights move, and blue's linearity at the top is unmeasured.
- Verdict: not worth it. A clear no for the owner's current captures; revisit only for unfused stacks and
  after blue's top is measured.

### Two second-pass negatives tried

- **The glint layer's weight cap "unreachable on real data".** The lane's render pair is valid (the switch
  reaches the device: `merge_cmd.rs:11346-11350` passes `glint_layer::scale()` to `enable_glint`), and its
  masters are identical. But its reason is wrong. The energies the glint layer reads are the fold's own:
  `depth_guide::record(index, luma)` (`merge_cmd.rs:8202`) is active by default (`STREHL_DEPTH_PASS=fused` is
  the default, `depth-guide.rs:1164-1185`), the luma is formed after the companion is blended in
  (`merge_cmd.rs:9130-9135`), `finish_tap` keeps "the fold's own energies (kept for the glint layer)"
  (`depth-guide.rs:1492`) and `frame_cells` reads them (`glint-layer.rs:705`). Member 1 plans the
  restoration only. So the cap's headroom is set by real fused glints, and it is thin. MEASURED, the largest
  3 x 3 sum of band-0 cell energies on five fused masters' green in raw DN (`glint_cap.py`; the restored
  master is sharper than any frame, so this overstates; the cap is at 3.24e10 DN^2): moth 2.46e10 (**0.76
  of the cap**), 41072-0 0.28, 8236-0 0.12, 97020-0 0.12, scarab 0.02 ([glint-cap.txt](qh-code/second/glint-cap.txt)).
  The negative survives on the owner's pictures so far. A glint about 15 % brighter in amplitude than the
  moth's brightest would bind it, and the lane's prototype scale (2^-24) is the cheap insurance.
- **The restoration's blue cutoff "costs nothing in today's default".** The lane measured blue's band power,
  which cannot see a low-frequency blue halo beside edges, the kind of error a mis-set blue filter makes and
  the 1 px colour-difference smoothing keeps. Render pair tonight on the moth (it has cyan and blue scales;
  reference build, the desktop's environment, `scripts/render.py`, cutoffs given in both arms:
  `0.564,0.632,0.727`, today's rule, against `0.564,0.632,0.632`, blue at green's; 116.2 s and 109.0 s, exit
  0, peak working set 16.3 / 17.0 GB, lowest available 13.3 / 12.3 GB; [cutoff-moth.txt](qh-code/second/cutoff-moth.txt)).
  The moth's own per-channel fit puts blue at 0.728, so here the rule matches the data and the second arm
  is the mis-set one. On four native 400 px windows (glint field, green scales, abdomen hair, orange scales):
  dE OKLab x100 between the arms p50 0.03-0.08, p99 0.23-0.40 over visible pixels, 0.38-0.63 on the
  bright and dark sides of strong edges, no pixel over 2; the mean OKLab b on edges moves by at most 0.18.
  Blue's band power does move, up to 8.6 % at 0.15-0.25 cycles/px on the hair and orange windows (the
  lane's "under 1 %" is the scarab's), but it does not reach a visible colour. Seen: the hair window side by
  side, no difference to my eye ([pair](qh-code/second/moth-x4550-y4550-s400-cutoff-rule-vs-bluegreen.png)).
  **Survives.**
