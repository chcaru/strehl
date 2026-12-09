# Fix round 2026-12-09, review lane: independent review of the audit of 2026-12-08

**Status:** phase 1 complete (lane fix-review-2026-12-09); phase 2 batches 1-2 complete ([Phase 2](#phase-2-candidate-defaults)). This file is updated as verdicts land;
the fix lanes read it. Scripts and outputs: [review/](review/).

## Read first (fix lanes)

- **Phase 2 verdicts** (candidate defaults): ground region FLIP WITH CONDITIONS (the key cuts a dim
  seta into dashes and blacks specks in the weevil's dark bands: owner to see the witnesses), HDR
  gamut FLIP, Lanczos clamp FLIP, dither DO NOT FLIP, restoration noise gate FLIP WITH CONDITIONS,
  row 9 REFUTED for B1/B2 (halos untested). See [Phase 2](#phase-2-candidate-defaults).
- **finish: the toe is NOT what lifts the ground (row 7 mechanism REFUTED).** On the owner's
  butterfly, striped scarab and life-size weevil masters, `DisplayBaseline::place` with its soft toe
  and the same placement **without any toe** give identical 8-bit codes on every ground pixel
  sampled (ground at codes 1-2: 69 % / 72 % / 85 % either way). The cap `gain = (soft / l).min(s)`
  returns `s` whenever the toe would exceed the linear value: with black at or below 0 (striped
  scarab, both weevils, scarab 23913) that is **every** pixel, so placement is exactly linear and the
  toe never acts; with the butterfly's black (0.00023) it is every pixel below about 3 % of the
  range (DERIVED: soft - y ~ 0.004^2 / 4y against black / (white - black)). It also makes `black`
  irrelevant there: dark pixels are placed as `v / (white - black)` from zero. The ground is a
  real positive level (backdrop light, about 10 DN green at 1 s on the butterfly, 1 DN at 0.1 s, so it
  scales with exposure), blue-tinted (B/G 1.1-2.9), sitting 0.0002-0.0008 of the range **above** the
  baseline black (which is at or below 0). Raising black to the ground's 99th percentile with today's
  formula changes nothing (measured). A "toe reaching 0 below black" alone will not move one ground
  pixel; black must sit above the measured ground level **and** placement must honour it in the dark
  (or a key must act). Details: [row 7](#row-7-ground-not-pure-black).
- **exposure: the "body 6-8 stops under the clip" figure is biased by tile selection (row 1, size
  REFUTED as stated).** The audit's reference tiles admit only tiles with an unclipped group near
  their peak, so bright tiles are left out by construction; the exposure lane's `headroom.py`
  "body" inherits it (scarab: +2 stops clips 0.06 % of "body" samples). On the whole lit area of an
  in-focus plane: butterfly +1 stop clips 3.5 % of lit quads in some channel (9.8 % of sharp quads),
  +2 stops 12 % (29 %); scarab +1 stop 0.16 % (0.37 %), +2 stops 4.4 % (9.6 %); the two weevils
  clip nothing measurable at +2 stops (0.01-0.03 %). Headroom without leaning on the tiers is about
  0 stops (butterfly), 1 stop (scarab), 2+ stops (weevils, which have no tiers at all and are not
  glint-limited). Details: [row 1](#row-1-noise-and-exposure).
- **placement: the audit's "fold loses 4-7 % / 10-23 %" (row 2) is REFUTED against a RAW reference.**
  On depth-pure tiles the fold-only master keeps B1 1.00 / B2 0.98 (butterfly) and 1.06 / 1.07
  (scarab) of the best RAW group's signal; the B2 shortfall is the gather. The residuals of row 3 are
  real and local, but `bt.py`'s T is not a safe score for them: check any gain with the RAW-referenced
  estimator (`review/fold_rawref.py`). Details: [row 2](#row-2-does-the-fold-keep-less-than-the-frames-hold).
- **gather: prior art says a sharper kernel was a null, and the restoration already absorbs most of
  the Catmull-Rom loss.** `strehl-core/src/restore.rs` records BUILD-SHARP: Lanczos-3 against
  Catmull-Rom scored -0.045 +- 0.67 um on ESF rise (null). `STREHL_OPTICAL_RESTORE_GATHER` (gather in
  the restoration model) measured "near null" because the fitted cutoff absorbs the gather loss
  (signal -2 to +6.5 % at 0.2-0.4 cy/px, SNR unchanged; a7cr-fourshot-impl item 5). The audit's 25 %
  is a fold-only (restoration off) figure, uniform over the band; weighted by a realistic falling
  spectrum the Catmull-Rom loss is 12-16 % of B3 amplitude. Score a sharper gather on the default
  (restored) master at equal ground noise, not fold-only. Details: [row 5](#row-5-gather-kernel).

## Verdicts

| # | Budget row | Verdict | One line |
| --- | --- | --- | --- |
| unit | Shared unit (capture/bands.py) | CONFIRMED with caveats | sound estimator; contrast power is exposure-free for signal, not for noise; the budget mixes power and amplitude rows |
| 1 | Noise / exposure | size REFUTED as stated; lever PLAUSIBLE for the weevils only | selection-biased tile means; true headroom 0 / 1 / 2+ stops |
| 2 | Fold keeps less than the frames share | REFUTED as a loss against what the frames hold (B1/B2); the T figures are a reference artefact | against the best RAW group on depth-pure tiles the fold-only master keeps B1 1.00 / B2 0.98 (butterfly) and 1.06 / 1.07 (scarab) |
| 3 | Placement residuals | CONFIRMED, and local (a better global map cannot remove it); weevil about 2x the audit's | independent RAW-pair estimator: 0.10-0.16 / 0.52-0.65 / 0.45 px, vertical 1.4-2.7x horizontal |
| 4 | Fold seams | arcs PLAUSIBLE (visual, one bead); U as their measure REFUTED (confounded by depth spread); cause UNSETTLED | depth map is not read by the fold, so not a depth-map step; present without restoration |
| 5 | Gather kernel | magnitude REFUTED (overstated about 2x for real signal); lever UNSETTLED, prior art null | 12-16 % of B3 on real spectra; restoration absorbs most |
| 6 | Sway at closest focus | B2 PLAUSIBLE; B3 UNSETTLED | the B3 placebo itself reads 0.76 +- 0.11 |
| 7 | Ground not pure black | size CONFIRMED; mechanism REFUTED | toe inactive in the dark; ground is real light above black |
| 8 | 8-bit banding | regime CONFIRMED; percentages metric-dependent (+-50 %) | row-run metric reproduced (39 % / 30 %); a direction-free estimator reads 25 % / 53 % |
| 9 | Restoration at depth edges | UNSETTLED | intervals overlap; the glint layer's light lowers contrast-normalised T |
| 10 | Tone curve compresses highlights | arithmetic CONFIRMED (slope 0.45 at both ends); a tone choice, reference-dependent | not a fix lane item this round |
| 11 | Aperture | not re-measured; R1 decides | the DERIVED diffraction figures assume N_eff that the capture lane itself says is unmeasured per stack |
| 12 | Smaller (HDR clip, zoomed-out view, Lanczos-3 rims, borrowed companions) | PLAUSIBLE, not re-measured | borrowed companions grow with any base-exposure increase (row 1) |

## The shared unit

Read: `experiments/audit-2026-12-08/capture/bands.py`, `common.py`, capture.md controls.

- **Signal estimator (CONFIRMED by reading).** Green-from-the-G1-member against green-from-the-G2-member
  at each site: two different members (different exposures), so shot noise is independent; PRNU is
  independent too (different physical photosites see a site). The shared-read-noise term the capture
  lane found (diagonal neighbours of one member, 0.31 of read variance) follows from the geometry:
  a G1 photosite's diagonal neighbour is a G2 photosite of the same member, so `ga(p)` and
  `gb(p + diag)` share a readout. Its size (-1.3 % of noise power at 30 DN in B3, under 0.2 % at
  300 DN) is small against signal wherever SNR is near 1 or above. ARGUED from the code plus the
  lane's MEASURED fit.
- **Other ways to fool it.** (a) Anything common to both greens and not scene detail: clipped
  glints (excluded), defocused glint discs (real signal, but not "detail"), and in the masters a
  shared processing step (the gather; see row 5). (b) Contrast normalisation by the tile mean: an
  additive offset (veil, black error) changes contrast power in dark tiles; the lane says so. (c)
  Misregistration between the two members lowers cross power at B3 (the zipper), so a badly placed
  group's B3 "signal" is a lower bound, as stated.
- **Comparability across subjects and exposures.** Contrast power is exposure-free for **signal**;
  noise in contrast units scales as 1/level (shot) or 1/level^2 (read), so "kept" fractions
  (S/(S+N)) are exposure- and tone-specific by design. Within a subject and tile the ratios are
  comparable; across subjects only as "what this capture keeps".
- **Units in the budget table (caveat for the root).** Row 1 is a power fraction S/(S+N) (noise
  added, not detail removed), row 2 an amplitude transfer T, rows 3 and 6 power, row 5 amplitude.
  0.77 of B3 power (row 1) is 0.88 in amplitude; ranking row 1 above row 2 compares unlike units,
  and "kept" for noise is not the same kind of loss as attenuation (the fold averages noise down;
  the default master's ground holds 0.15-0.3 of one plane's B3 noise power, merge.md item 7).

## Row 1: noise and exposure

Command (MEASURED; installed `strehl-raw-archive.exe`, rawpy 0.27.0 through the capture lane's
`common.decode`, member 1 of each group, black removed, active area):
`python review/exposure_check.py D:/StrehlCaptures/<stack> <plane>`; output
`review/results/exposure-<stack>.json`. Plane = the capture lane's most common reference plane
(butterfly 37, scarab 61, weevil close 65, weevil life 46). Lit = quad green above 16x the frame's
5th-percentile green and 20 DN; sharp = lit quads in the top third of |Laplacian| (in focus). Clip =
16383 - black. Clip shares count a quad if its largest channel would reach 0.98 of the clip.

| Subject, base | Lit green, stops under clip p50 / p90 / p99 | Lit quads clipped now / +1 / +2 / +3 stops | Sharp quads, same |
| --- | --- | --- | --- |
| Butterfly 1 s | 3.9 / 2.0 / 0.3 | 1.1 % / 3.5 % / 12 % / 31 % | 2.9 % / 9.8 % / 29 % / 55 % |
| Scarab 2.5 s | 4.1 / 2.4 / 1.5 | 0.00 % / 0.16 % / 4.4 % / 24 % | 0.00 % / 0.37 % / 9.6 % / 44 % |
| Weevil close 1/4 s | 6.1 / 4.7 / 4.2 | 0 / 0 / 0.01 % / 0.05 % | 0 / 0 / 0.03 % / 0.14 % |
| Weevil life 1/4 s | 5.0 / 3.8 / 3.1 | 0 / 0 / 0.01 % / 0.68 % | 0 / 0 / 0.03 % / 1.6 % |

- **"Body 6-8 stops under the clip" is a tile-selection artefact (REFUTED as a description of the
  capture).** The capture lane's figure is the median tile mean of reference tiles, which by
  construction exclude tiles with a clipped sample near their peak (capture.md, Method). The lit
  green median is 3.9-6.1 stops under; the butterfly is already clipping 1.1 % of lit quads.
- **"Because glints set the exposure" is wrong for the weevils** (no tiers, nothing at the clip,
  p99.9 2.7-3.6 stops under): they are simply under-exposed, at 1/4 s for sway reasons; more light
  (R3), not a longer exposure, is the lever there (the 1 s / 1/4 s comparison already shows motion
  cost at closest focus).
- **Do the tiers free the base?** Butterfly 1/10 s tier: p99.99 of lit max-channel 0.4 stops under
  the clip, 0.04 % of lit quads clipped; at a base of +1 or +2 stops the tier still holds what the
  base would clip with 3-4 stops of overlap (DERIVED from the table). But the tiers exist on every
  second plane only (butterfly 50 of 99, scarab 91 of 182; weevils none), so at +2 stops 12-29 %
  (butterfly) or 4-10 % (scarab) of the in-focus subject would come from a companion that half the
  planes borrow from one focal step away (merge.md item 6). The cost the merge lane called "ARGUED
  small" scales with that share. **Exposure lane:** require a companion on every plane (your E1
  does) and score the hand-over region, not only B3 on body tiles.
- **Noise as "the largest loss" (UNSETTLED).** S/(S+N) is a one-group power ratio; the master
  averages: default ground holds 0.15-0.21 of one plane's B3 noise power (butterfly, weevil), so
  the finished picture's B3 SNR is roughly 5x a group's. The DERIVED "averaging the groups within
  half the band's width" row (0.73 at closest focus) is the fairer comparison and still ranks the
  close weevil's noise high. The ranking against row 2 is in mixed units (see the unit section).
- Limits: one plane per subject (the exposure lane's `headroom.py` frame fractions over 6 planes
  agree in size: scarab 0.70 % of all frame samples at +2 stops with 24 % of the frame lit).

## Row 5: gather kernel

Read: `crates/strehl-cli/src/align_cmd.rs` (`warp_fullres_banded`, the four-shot path),
`strehl-core/src/align.rs` (`gather_row_catmull_rom_checked`), `strehl-core/src/restore.rs`,
`crates/strehl-cli/src/merge_cmd/optical-restore.rs` (`STREHL_OPTICAL_RESTORE_GATHER`).

- **Model of positions (CONFIRMED by reading).** Four-shot groups are assembled on the full-resolution
  photosite grid (integer member offsets, optional residual compensation in `compensate_rows_cols`),
  then every output site is gathered with Catmull-Rom at `2 * t(p + site offset)` in source pixels,
  with `t` the frame's similarity (breathing scale, rotation, shift, the master's coverage scale
  0.9932, per-channel CA). The coverage scale alone cycles the sub-pixel phase every ~150 px, so
  even the anchor plane samples all phases: the uniform-phase model is right on average; locally
  the loss varies with phase (none at phase 0, worst at 0.5), a sharpness modulation with a period
  of order 100 px.
- **Size (DERIVED, `python review/kernel2d.py`, `review/results/kernel2d.json`).** 2-D separable response with
  independent x/y phases, averaged over the band's FFT bins of a 256 tile:

  | Kernel | B2 rms amplitude | B3 rms amplitude | B3, signal-weighted (f^-2 x diffraction, fc 0.45 / 0.60 / 0.80 cy/px) |
  | --- | --- | --- | --- |
  | Catmull-Rom | 0.960 | 0.793 | 0.884 / 0.856 / 0.838 |
  | Lanczos-3 | 1.012 | 0.897 | 0.990 / 0.964 / 0.945 |

  The audit's 0.746 is the 1-D band mean uniform in frequency; real B3 signal is concentrated at
  the band's low edge (signal ends near 0.44 cy/px at f/8, capture.md), so the loss on detail
  actually present is 12-16 %, not "about a quarter". Lanczos-3 keeps 11-13 % more (the audit's
  "about 10 %" holds).
- **Prior art (VERIFIED by reading).** BUILD-SHARP, recorded in `restore.rs`: Lanczos-3 gather against
  Catmull-Rom, -0.045 +- 0.67 um ESF rise, a null; the phase-averaged MTFs differ by at most 13.3 %.
  `STREHL_OPTICAL_RESTORE_GATHER` measured near null because the restoration's fitted cutoff
  absorbs the gather. A kernel attenuates signal and noise alike at each frequency, so after a
  restoration re-fitted to the new kernel the gain is mostly the phase modulation and ringing
  trade, not SNR.
- **Gather lane:** measure on the default master (restoration on) at matched ground noise, with
  the restoration's own diagnostics (G blend transfer, noise multiplier) recorded per arm; include
  a phase-0 control (anchor-like plane) where both kernels must agree; ringing at glints next to
  black (the finish lane's Lanczos-3 export rims are the same lobe).

## Row 7: ground not pure black

Commands (MEASURED; owner masters read-only, `C:\Users\chris\Pictures\Strehl\<id>\master.tiff`
and `result.tiff`): `python review/ground_check.py <folders>`, `python review/toe_ablation.py
<folders>`; outputs `review/results/ground-check.json`, `review/results/toe-ablation.json`.
Independent ground mask: 64 px blocks of the linear master whose 99th-percentile luma is under black +
1 % of the range and at least 128 px from any block reaching 10 % of the range (400 blocks sampled).
Control: a planted 1 % code-1 patch in an all-zero image reads 1 % (asserted).

| Owner master | Engine photograph, 8-bit equiv.: zero / codes 1-2 / >= 3 | finish lane | Baseline view (no recipe), product / no toe | Ground level, range units (R, G, B) |
| --- | --- | --- | --- | --- |
| Butterfly `strehl-1796662060204-26336-0` | 30.5 / 69.3 / 0.2 % | 27.2 / 71.7 % | 30.5 / 69.3 % both | 0.00010 / 0.00020 / 0.00022 |
| Striped scarab `strehl-1796517716087-30520-0` | 28.3 / 71.6 / 0.1 % | 31.0 / 68.5 % | 28.3 / 71.6 % both | 0.00035 / 0.00030 / 0.00055 |
| Weevil life `strehl-1796502948836-8236-1` | 11.7 / 84.7 / 3.6 % | 16.9 / 79.9 % | 11.7 / 84.7 % both | 0.00067 / 0.00077 / 0.00137 |
| Scarab `strehl-1796501579584-8236-0` (ground key) | 99.8 / 0.1 / 0.1 % | 99.0 / 0.4 % | 2.1 / 76.5 % (product) | 0.0003-0.0008 |

- **Size CONFIRMED** with a different mask: the engine photograph leaves 69-85 % of the ground at codes
  1-2 on three subjects and is pure black only where the key acts (scarab 23913).
- **Mechanism REFUTED.** In `image.rs` `place`, `gain = (soft / l).min(s)`: the toe value is always
  above `y`, so with black <= 0 the cap returns `s` for every pixel, and with a small positive black
  for every pixel below about `0.004^2 / (4 black s)` of the range (3 % on the butterfly). There the
  placement is `v / (white - black)` from zero: the toe never acts and `black` is not subtracted.
  Product and no-toe arms are identical on every sampled ground pixel of three subjects; a toe-only
  arm (no cap) would lift 90-99 % of the ground to code 3 or more. The finish lane's arithmetic
  ("a sample at the black point maps to 0.002, code 3") omits the cap.
- **What lifts the ground:** its own level. Ground green is about 10 DN at the butterfly's 1 s and 1 DN
  at its 0.1 s tier (MEASURED, `exposure_check.py` ground_G_DN), so it is light (backdrop, veil), not a
  black-level offset. It is blue-tinted (B/G 1.1, 2.9, 2.4), which is why the lift shows in blue.
  Baseline black is at or below 0 on these masters, below the ground.
- **Finish lane:** (1) black must be placed at or above the measured ground level (per channel, or on
  the largest channel, given the blue cast); (2) `place` must apply it in the dark (the cap must not
  restore the zero-based gain below black) or a key must zero it; (3) the engine photograph
  (`image_out.rs`, `TONE_TOE`) needs the same; (4) check that pixels just above the ground (faint
  setae, defocused rims) are not crushed: the finish lane's key ablation (near-edge b0 97.6 %) is
  the right instrument. Planted check to add: a synthetic ground at +0.0005 range units with blue
  2x must render 0 after the fix and code 1-2 before.

## Row 2: does the fold keep less than the frames hold?

Commands (MEASURED; installed CLI `strehl 0.1.0-alpha.6 (desktop-91a4c3304971948c)`, sha256
`61e7c898...`, desktop render environment of `review/render.py`, `STREHL_OPTICAL_RESTORE=off` (fold only,
as the audit's arm), private `STREHL_CACHE_DIR`, render.lock held):
`python review/render.py bfly-noR-m <butterfly> STREHL_OPTICAL_RESTORE=off --master` (master sha256
`4838154176895ff5...`), the same for the scarab (`fdf697e2312989384...`);
`python review/decoder_matrix.py <log> <npy>`;
`python review/fold_rawref.py <master> <S4 in-focus warp map> <log> <capture reference json> <out>
--matrix <npy> --stack <stack> --anchor-groups 3`; `python review/rawref_strata.py <out> <reference>`.
Outputs `review/results/fold-rawref-{bfly,scarab}-noR.json`.

**Estimator (independent of `bt.py`):** reference = the capture lane's best RAW four-shot group per
in-focus tile (nominal assembly, G1-member x G2-member cross power: noise-free signal, shared unit).
Master = the full-resolution linear master turned back into white-balanced camera green with the
decoder matrix of the render's own log (camera green = 0.078 R + 0.689 G + 0.233 B; a direct fit of the
camera-linear output gives 0.071 / 0.713 / 0.216 and the same results to 0.01). Each tile is mapped into
the master through the render's own warp map and coverage scale; band edges are scaled by the frame's
magnification; power spectra need no sub-pixel registration. T = sqrt(master power / reference signal)
per tile, amplitude, contrast-normalised as the audit (a global-gain variant agrees within 0.02).

**Controls.** Anchor: the RAW groups themselves through the same estimator read 1.000 / 1.004 (butterfly)
and 1.001 / 1.009 (scarab) in B1 / B2 (24 and 22 tiles), so the estimator reproduces the capture lane's
reference; the mapped master tile sits 0.5 / 0.8 px (median) from the RAW tile. Master-path placebo:
an engine render of one plane alone (`STREHL_ONLY_FRAME=36`, plane 37, restoration off, own geometry;
master `b87cb850399cfa49...`; `--identity-plane 37`, 9 tiles) reads **1.011 / 0.983** against its own
RAW group, so the engine's per-plane path (assembly, CA, colour) reads 1 in this unit; output
`review/results/fold-rawref-bfly-only37-placebo.json`. Weights: using the
master's BT.709 green directly instead reads 8 % higher (the matrix's negative lobes add contrast),
which is why it is inverted. Bias, stated: one RAW group holds one plane, so on tiles that straddle
depth the master legitimately holds more; the tiles are split by their RAW B1 through-focus width (a
wider curve = more depth inside the tile).

| Fold only against the best RAW group, median T (B1 / B2 / B3*) | Butterfly | Scarab |
| --- | --- | --- |
| narrowest third of through-focus widths (depth-pure) | **1.000 / 0.977 / 0.88** (61 tiles; B1 IQR 0.99-1.02) | **1.058 / 1.068 / 0.98** (43) |
| middle third | 1.015 / 1.002 / 0.89 | 1.068 / 1.094 / 1.03 |
| widest third (straddling depth) | 1.115 / 1.231 / 1.19 | 1.196 / 1.342 / 1.40 |
| audit (merge lane, against the bracketing pair) | 0.952 / 0.934 / 0.961 | 0.771 / 0.832 / 0.903 |

\* B3 includes the master's noise (auto power) and the gather (0.79 in power-rms amplitude), so it is
neither a loss nor a gain here; B2 includes the gather's 0.96, so the butterfly's depth-pure B2 0.977 is
the gather, not the fold.

- **REFUTED as a loss against what the frames hold:** on depth-pure tiles the fold-only master keeps
  all of the best single group's B1 and B2 on both subjects (the butterfly's 2 % in B2 is the shared
  gather). On the scarab the audit's 23 % B1 loss becomes a 6 % excess. The audit's T is measured
  against a different reference (two engine-rendered planes at the depth map's focus, per-tile phase
  registration, the clip window over base-only planes on the scarab, and BT.709 green); one or more of
  those reads low, most likely on the scarab's glint-heavy tiles where the base-only planes keep
  unclipped glint halos the highlight-fused master does not reproduce (ARGUED, not isolated).
- **Consequences:** the "fold loss" is not a target for the placement lane by itself; the residuals
  (row 3) are real, but their cost to the master must be shown by a measure that reads 1 for a good
  fold. **Placement lane:** before using `bt.py` T as the score, run it and this estimator on the same
  master; a fix that raises T but not the RAW-referenced figure has changed the reference, not the
  picture. The noise gate (`--pyramid-gate`) "recovering" 0.03-0.04 of T is likewise not established
  as detail.
- Not covered: the close weevil (no render here); restoration on (the default) is a separate question
  (it raises detail and noise; row 9).

## Row 3: placement residuals between adjacent planes

Command (MEASURED): `python review/placement_check.py D:/StrehlCaptures/<stack> <planes>`; outputs
`review/results/placement-<stack>.json`. Independent of the engine's map and of the merge lane's
renders: RAW G1 lattices of member 1 of the base groups of planes p and p + 1 (capture lane's loader);
per 256-photosite tile (textured in both, top 30 % of band energy) the shift of p + 1 against p by
phase correlation (upsample 100) in two disjoint bands (DoG 2-4 and 0.7-1.4 lattice px); a similarity
fitted to all tiles per band (robust): the best any per-frame global map could do for this pair. The
residual after it is local. Estimator noise is separated by the two bands: cov(rL, rH) estimates the
true residual variance. Control: frame p against itself shifted by (+0.30, -0.20) px reads the shift to
0.002 px and residuals under 0.008 px on all three subjects.

| Subject, pair | Tiles | True local residual rms x / y, photosite px | 2-D | Estimator noise x / y (one band, one tile) | merge lane (pair a - b) |
| --- | --- | --- | --- | --- | --- |
| Butterfly 37/38 | 265 | 0.048 / 0.086 | 0.10 | 0.04 / 0.08 | 0.11 |
| Butterfly 56/57 | 260 | 0.094 / 0.131 | 0.16 | 0.06 / 0.08 | |
| Scarab 61/62 | 134 | 0.31 / 0.41 | 0.52 | 0.30 / 0.23 | 0.42 |
| Scarab 101/102 | 233 | 0.27 / 0.59 | 0.65 | 0.30 / 0.18 | |
| Scarab 129/130 | 246 | 0.20 / 0.52 | 0.56 | 0.19 / 0.20 | |
| Weevil close 65/66 | 132 | 0.16 / 0.43 | 0.46 | 0.25 / 0.11 | 0.21 |
| Weevil close 101/102 | 123 | 0.19 / 0.41 | 0.45 | 0.19 / 0.17 | |

- **CONFIRMED in size on the butterfly and the scarab; the close weevil reads about twice the audit's
  figure** (different tiles: 256 px textured tiles here, 128 px depth-flat tiles there). Vertical is
  1.4-2.7x horizontal on every pair, as the audit found.
- **It is local.** This is what remains after the best per-pair similarity, so a better global map
  cannot remove it; only a local (or depth-dependent) correction can. Within-group sway is a rigid
  shift per member and is absorbed by the similarity.
- **Placement lane:** (1) one tile's single-band shift has estimator noise of 0.2-0.3 px on the scarab and
  the weevil, comparable to the residual itself, so a per-tile field estimated tile by tile would add
  about as much error as it removes: pool (both bands, larger windows, a smooth or depth-indexed field)
  and prove it with a planted non-rigid field read back. (2) The residual is pair-specific and mostly
  vertical; the merge lane's open lead (a vertical offset growing with defocus on both sides of focus)
  predicts exactly a local, depth-dependent vertical disagreement between adjacent planes, so a field
  indexed by depth (or by each tile's defocus difference) may fit where a per-frame field does not.
  (3) Score where the fold consumes it: the T and seam measures on depth-pure tiles, not U.

## Row 4: fold seams

- **Depth-map steps are not a cause (VERIFIED by reading).** `STREHL_DEPTH_MAP` only writes the depth map
  the restoration measured; `depth-guide.rs` says "nothing in the render reads this file" and fusion is
  off. The fold selects per pyramid coefficient. Restoration is not the cause either: the arcs are in
  the fold-only master (merge lane's crop), and restoration amplifies them.
- **U is not a seam measure (REFUTED as evidence, ARGUED from the estimator).** `U = (P_M - T^2 S) / N` counts
  every part of the master's power that is not coherent with the bracketing pair. On a tile whose depth
  straddles more than the pair, the master's correct in-focus content from planes a - 1 or a + 2 is
  incoherent with a and b and lands in U. The merge lane's own summary shows it: U in B1 is 6.7 (fold
  only) and 8.8 (default) on the close weevil, where N is only 0.4-2 % of S (focus difference, not
  noise) - that is 3-15 % of the signal power incoherent with the pair, the same content that pulls T
  below 1 on straddling tiles. The subject order of U (weevil 128 px tiles at IQR 2 > scarab at IQR 3 >
  butterfly at IQR 1.5) is also the order of depth spread inside the tiles. U cannot tell seams from
  legitimately selected other-plane detail.
- **What remains:** the arcs in the 6x bead crop (author-viewed, one bead). Misregistration between
  the planes either side of a selection boundary, a photometric step between planes, and pyramid mask
  disagreement across levels all draw contour-following arcs on a smooth curved surface; none is
  separated. **Placement lane:** score seams with something that localises them: B3 (or high-pass)
  power on the selection boundaries against inside the regions, on depth-pure smooth tiles, before
  and after your correction; add a photometric plant (one plane's gain +1 %) to see whether a level
  step draws the same arcs. If local placement removes the arcs, the cause is settled; a fall in U
  alone is not evidence.

## Row 6: sway at closest focus (capture)

Not re-measured (the rig lane's R2 is the direct test). From capture.md: the 1 s / 1/4 s comparison
reads B2 0.71 +- 0.03 against a placebo of 0.985 (PLAUSIBLE, one 24-plane partial stack, 47 tiles), but
B3 0.53 +- 0.06 against a placebo of **0.76 +- 0.11**, so the instrument itself reads a quarter of B3
lost when nothing differs: the B3 figure is UNSETTLED. The "12 % of B3 between members" is the zipper
dose against groups placed within 0.1 px, a real but lower-bound reading (the zipper makes B3 cross
power negative). Rig lane: fit B2 first; read B3 only with a placebo near 1.

## Row 8: 8-bit banding

Command (MEASURED): `python review/banding_check.py <owner masters>`; output
`review/results/banding-check.json`. The finish lane's `treads()` is executed from `banding.py`'s source
unchanged (ast). Image: the owner master's green through the baseline alone (no recipe), the finish
lane's smooth mask.

| | Controls (1 code / 10 px ramp along x / y / 45 deg) | Weevil close tile | Scarab 23913 |
| --- | --- | --- | --- |
| Smooth share of image | | 28.8 % (finish: 31 %) | 2.1 % (1.3 %) |
| Row runs, share of smooth px in treads >= 8 (finish metric) | 9.8 / **0 (not counted)** / 13.8 px | 38.7 % (finish: 41 %) | 29.9 % (31 %) |
| Column runs, same | 0 / 9.8 / 13.8 px | 40.1 % | 26.7 % |
| Direction-free: tread = 1 / gradient of the 3 px Gaussian | 10 / 10 / 10 px | 24.7 % | 52.6 % |

- The finish lane's figures reproduce on the baseline view (CONFIRMED). The row-run metric is direction
  dependent: a purely vertical gradient reads no treads at all (full-width runs are dropped, partial
  ones are cut by the mask), a 45-degree one reads 1.4x the true width; runs are also truncated by the
  mask's edges. A direction-free estimator moves the shares by up to a factor of 1.8 either way. The
  regime is real (a quarter to a half of smooth pixels on treads of 8 px or more); the percentages
  are +-50 %.
- **Finish lane:** a run-length metric is guaranteed to favour any dither (noise breaks runs). Score the
  dither by the low-frequency quantisation error instead (the error image low-passed below about 0.1
  cy/px, D8 against D8d against the float), plus the added noise (TPDF +-1 LSB adds 0.41 code rms),
  and look at a native crop of the close tile's surround. Also fix the aggregation (`banding.py`
  weights per-strip pixel fractions by run counts).

## Row 9: restoration at depth edges

UNSETTLED (ARGUED from merge.md's numbers). The pooled close-weevil B3 is 0.764 [0.687, 1.023] default
against 0.820 [0.713, 0.890] fold only: overlapping intervals. Pair 83 (0.70 against 0.82) is one pair.
T is contrast-normalised per tile: the glint layer paints glints from their own focus (merge.md: it
raises the scarab's 99.9th percentile G 1.52 -> 3.51), which raises a tile's mean and so lowers T
without removing any detail; the "glint layer off" arm alone moves B3 0.764 -> 0.831. **Edges lane:**
before attributing a loss to restoration, (1) compare tile means default against fold only on the
straddling tiles, (2) use a gain fitted over many tiles instead of each tile's own mean, (3) separate
glint-layer off from restoration off (arms exist: `noG`, `noR`), and (4) record which tiles the
restoration refused (100 of 200 near clipping on this stack).

## Row 10: tone curve and highlight detail

The S-curve `x + (smoothstep(x) - x) * 0.55` has slope 1 - 0.55 = 0.45 at both ends and 1.275 at
mid-grey (DERIVED), so fine contrast in the top and bottom display tones is compressed by about half
against a neutral placement by construction; the shoulder adds 14-21 % (the finish lane's ablation,
twin-checked against the product to 1e-6). CONFIRMED as arithmetic. Calling it a loss depends on the
reference (R0, a neutral linear placement that itself clips glints at code 255); any SDR tone map must
compress somewhere. Not a fix item this round.

## Phase 2: candidate defaults

Batch 1: the finish lane's four switches. Batch 2: the edges lane's restoration noise gate and its
row 9 claim. **No timings were run** (rig.lock held; the root's instruction). Every flip below also
needs the owed timings and, where it touches the engine photograph, the root's byte-freeze
re-baseline; those conditions are not repeated per row.

| Switch | Verdict | One line |
| --- | --- | --- |
| `STREHL_GROUND_REGION=robust` | **FLIP WITH CONDITIONS** | region rule reproduced exactly; it blacks only light at codes 1-3, but some of that light is subject (a dim seta cut into dashes, specks in the weevil's dark bands): the owner sees the two witnesses first |
| `STREHL_HDR_GAMUT=blend` | **FLIP** | hue error halves in OKLab and falls further in CIELAB; the saturation it gives up is under one just-noticeable difference at the median; "luminance error 0" is by construction, not evidence |
| `STREHL_LANCZOS_CLAMP=on` | **FLIP** (optional filter only) | a correct main-lobe min/max clamp, tested on a failing input; Mitchell, the default, does not run it |
| `STREHL_DITHER=tpdf` | **DO NOT FLIP** (no-flip confirmed) | the one master with smooth areas carries 0.30 code of noise (median), where the lane's own control shows rounding at the noise floor |
| `STREHL_RESTORE_NOISE_GATE=on` | **FLIP WITH CONDITIONS** | E_n is the injected model; reproduced byte-identically; lit subject keeps 97-99.5 % of the increment, and what the gate takes from dim textured areas looks like speckle |
| Row 9 "REFUTED" (edges lane) | **ACCEPTED for B1/B2**; artefacts UNSETTLED | restoration's gain is the same on straddling and depth-pure tiles (reproduced on the life-size weevil); auto-power T cannot see a halo |

### Instruments and identities

- **Desktop dumps (MEASURED).** I built the finish lane's `finish/finish-fix.rs` (unchanged) in a
  review worktree `C:\strehl-wt\review` on `fix/review` at `7712afb96`. It was registered locally
  in `strehl-edit/Cargo.toml` and never committed: `cargo build --release --locked -j 8 -p
  strehl-edit --example finish-fix`, "Compiling strehl-edit" seen, NASM on PATH.
  - For each owner master there are two `dump`s, each under render.lock
    ([review/phase2_dumps.py](review/phase2_dumps.py)). Before: the saved recipe with its backdrop
    removed. After: the same plus `seed` with `STREHL_GROUND_REGION=robust`.
  - The masters are under `C:\Users\chris\Pictures\Strehl\`, read-only: butterfly
    `strehl-1796662060204-26336-0`, striped scarab `...1796517716087-30520-0`, life-size weevil
    `...1796502948836-8236-1`, scarab 23913 `...1796501579584-8236-0` and close tile
    `...1795477911678-55588-0`.
- **Engine renders (MEASURED).** I built `strehl-cli` at `7712afb96`: `strehl 0.1.0-alpha.6
  (7712afb96c09)`, sha256 `190a0da2e46920a3...`, "Compiling strehl-cli" seen.
  - The environment is the desktop's ([review/render.py](review/render.py), now with a
    `REVIEW_CLI` override), with `--master` and render.lock held.
  - Capture: life-size weevil `D:\StrehlCaptures\stack-1795460665629-8651`, read-only, private
    `STREHL_CACHE_DIR`.
  - The linear masters' sha256 **equal the edges lane's** (VERIFIED):

    | Arm | Switch | sha256 prefix |
    | --- | --- | --- |
    | fold only | `STREHL_OPTICAL_RESTORE=off` | `c9692c7a94a2` |
    | default | none | `3558eff305e1` |
    | gate | `STREHL_RESTORE_NOISE_GATE=on` | `75eed9c8198d` |

  - The gate's log reads mean weight R 0.240, G 0.286, B 0.302.
- Scripts and outputs live in [review/](review/). Witness crops are in
  `C:\strehl-scratch\sw\shared\review\` (native 256 px; panels are before | after | before x8 |
  after x8 unless stated).

### Ground region (`STREHL_GROUND_REGION=robust`): FLIP WITH CONDITIONS

**The rule does what it says (VERIFIED).**
- An independent Python twin of `robust_region` ([review/ground_probe.py](review/ground_probe.py):
  quad luma, 16-quad blocks, floor scan, pockets) reproduces the tool's seeded share **exactly** on
  all four seeded masters:

  | Master | Seeded share | Floor percentile |
  | --- | --- | --- |
  | butterfly | 0.0999 | p5 |
  | striped scarab | 0.6124 | p10 |
  | life-size weevil | 0.2552 | p15 |
  | scarab 23913 | 0.4774 | p5 |

- Like the tool, the twin finds no region on the close tile (largest 2.17 % < 4 %).
- The planted test `tests/ground-robust.rs` and the unit tests exercise the two defeats (rim and
  pockets) and a refusal.

**What the key blacks (MEASURED, `ground_probe.py`; keyed = largest channel falls by >= 1 code).**
- Across the four seeded masters, the keyed pixels' **before** codes have p99 of 1-3.
- Codes >= 4 are 0.04-0.25 % of keyed pixels, and codes >= 8 are at most 0.04 %. The maximum is
  16-36 codes, at isolated pixels inside the feather.
- So the seed removes only light the 8-bit view already shows at codes 1-3. Where the planted
  control puts a code-6 textured disc behind a bright ring, the probe flags it.

**It does reach the subject (MEASURED, witnessed). This is the condition.**

The lane's census cannot see this. Its "ground" is any dark area 48 px from code 26, so a dark
subject part counts as ground. Its detail zones start at code 26, and the near-edge b0 sum is
dominated by bright edges. Neither measure sees subject light at codes 1-3.

1. **Butterfly.** A long dim seta crosses the ground from the thorax. Before codes are about 1-3,
   with a 9 px mean of 3.2 at its brightest keyed point. It is **cut into dashes**: its middle run
   goes to 0 while its ends survive.
   - Witness: `bfly-brightest-x9020-y5336-before-after-x8.png`.
   - Context: `bfly-context-x8480-y4600-half.png`.
2. **Life-size weevil.** Inside the dark bare-cuticle bands of the elytra, scattered specks and
   patches go from codes 1-3 to 0.
   - Witness: `wlife-brightest-x4018-y4242-before-after-x8.png`, at x8 only.
   - Overview: `wlife-subject-keyed-overview.png`, keyed-inside pixels in red.
   - Most of that overview's red is ground enclosed by the legs, which my filled outline counts as
     subject. So its 3.8 % "keyed inside" is an upper bound. The other three read 0.07-0.19 % of
     their outline ([review/subject_keyed.py](review/subject_keyed.py),
     `results/subject-keyed.json`).
3. **Scarab 23913.** On the dark underside, the dim light between parts goes to 0, and every small
   feature keeps a lifted ring the width of the key's disc and blur (about 17 px) inside a black
   surround.
   - Witness: `scarab-island0-x4504-y4684-before-after-x8.png`, visible at x8.
   - This scarab already carries the owner's first-rule key, and the desktop keeps a saved key, so
     its desktop view does not change.

These are properties of the key operator (`GROUND_RADIUS/SIGMA` disc, threshold one stop over the
ground's p99.9). The robust rule does not cause them; it makes the operator act on three more
subjects. At normal viewing they are codes 1-3 against a black ground (ARGUED: hard to see
unaided). The seta's dashes are the one artefact a print could show.

**Conditions.**
- (a) The owner looks at the butterfly seta and weevil band witnesses and accepts them.
  Alternatively, a later change keeps the key from acting on keyed components that are not
  connected to the measured region. Detached keyed components are 0-13 % of keyed pixels
  (butterfly 13 %, weevil 4.9 %, striped 2.7 %, scarab 0.04 %), measured by `ground_probe.py`;
  some of them are ground pockets under the 0.2 % pocket size.
- (b) The close tile stays unkeyed. That is the right refusal: its dark field is defocused body,
  and the 2.17 % largest pocket is far from the 4 % bound.
- (c) Owed engine timings.
- (d) Byte-freeze re-baseline.
- I did not re-render the engine photograph arms. The engine shares `robust_region` (code read),
  so the desktop findings apply to it with the engine's own constants (UNVERIFIED on renders).
- The under-black rim the lane hands to merge/placement is visible in the weevil overview as a
  dark moat around the outline. It agrees with my phase-1 finding that black sits at or below 0
  there.

### HDR gamut (`STREHL_HDR_GAMUT=blend`): FLIP

- **The reference (challenged).**
  - The lane's "luminance error p95 0" is true **by construction**: the blend moves along the line
    to the grey of the same Rec.2020 luminance. It is not evidence.
  - The independent figures are OKLab lightness (the lane's: p95 0.57-8.7 -> 0.23-4.8, x100) and
    hue in a second space.
  - The blend is linear-light, so a space whose hue lines curve could flatter it in OKLab.
    [review/hdr_check.py](review/hdr_check.py) therefore scores hue against the unclipped value in
    OKLab **and** CIELAB D65, every 2nd pixel of each master's developed value (`dev.f32`).
  - Out-of-range samples are 0.2-13 % of visible samples. In practice they are all negative
    channels: over the peak is under 0.2 % of them.
- **Hue p50 / p95, clamp -> blend (MEASURED):**

  | Master | OKLab p50 | OKLab p95 | CIELAB p50 | CIELAB p95 |
  | --- | --- | --- | --- | --- |
  | butterfly | 2.4 -> 1.2 | 15.9 -> 9.1 | 1.9 -> 0.7 | 9.4 -> 5.4 |
  | scarab | 2.9 -> 1.8 | 39.9 -> 18.5 | 2.0 -> 0.3 | 19.5 -> 5.2 |
  | striped scarab | 1.9 -> 0.6 | 15.1 -> 7.3 | 2.1 -> 0.2 | 11.0 -> 5.6 |
  | life-size weevil | 5.7 -> 4.0 | 54.5 -> 37.1 | 2.2 -> 0.5 | 25.1 -> 6.2 |
  | close tile | 4.8 -> 3.0 | 45.5 -> 38.3 | 3.0 -> 0.5 | 16.0 -> 5.5 |

  - The blend is the better map in both spaces, by more in CIELAB.
  - Samples where the blend's hue is worse than the clamp's by over 5 degrees are 0.06-1.5 % (OKLab)
    and 0.005-0.45 % (CIELAB) of out-of-range samples.
- **Saturation given up (MEASURED).** Measured as the OKLab chroma difference, blend minus clamp,
  x100.
  - The median is -0.04 to -0.5, and p5 is -0.9 to -6.5 (the weevils, whose out-of-range samples
    are 0.2-0.5 % of the frame).
  - Samples that are less saturated by more than 2 units (about one just-noticeable difference)
    **with no hue gain in return** are at most 0.07 % of visible samples.
  - The loss is invisible at the median and confined to a small share where it is not.
  - The SDR path already maps with the same `gamut_map` by default, so the flip also makes HDR
    and SDR agree (code read).
- The lane's product check (decoded AVIF follows its own twin) stands; I did not repeat it.

### Lanczos clamp (`STREHL_LANCZOS_CLAMP=on`): FLIP for the optional filter

Code read (VERIFIED by reading `resample.rs` `resize_clamped`):
- Each output is clamped per channel to the min/max of the source rectangle under both passes'
  main lobes (`|x| < 1` filter unit), which is the standard anti-ringing clamp.
- Mitchell never takes the path (unit-tested). The test's failing input rings under 0 without the
  clamp, and a ramp is unchanged with it.
- The clamp cannot invent values. It can only remove over- and undershoot, so its failure mode is
  a softer edge than unclamped Lanczos; the lane measures that as 94-98 % of Lanczos b0, still
  above Mitchell.
- The residual dark drops on scarab 23913 (3 119, 18x Mitchell) are against a box-filter reference
  that is itself softer. They may be real dark gaps (ARGUED).
- I ran no new measurement. Nothing in the evidence argues against the flip, and the default
  filter is untouched.

### Dither (`STREHL_DITHER=tpdf`): do not flip (confirmed)

- [review/phase2_dumps.py](review/phase2_dumps.py) `noise_census` measures smooth-area noise on
  the product view before quantisation. It uses 512 px windows over half smooth: a Gaussian-4
  gradient under 0.25 code per pixel, codes 8-247.
  - **Only the close tile has such windows** (9). Their noise is p10 / p50 / p90 =
    **0.22 / 0.30 / 0.50 code** (MEASURED).
  - The other four masters have none, which agrees with the lane's 0.4-2.2 % smooth share.
- On the lane's own control (`finish/lf_control.py`), rounding's low-frequency error with
  0.2-0.3 code of noise already in the signal is 0.064 -> 0.037. TPDF reads about 0.035-0.041.
  - So the most dither could gain, in the quietest tenth of the close tile's smooth area, is about
    0.02-0.03 code rms at sigma 4 (DERIVED). It adds 0.21 code rms of noise and 36 % to the JPEG.
- The tread metric fails in the direction that flatters dither: dither breaks runs whether or not
  the low-frequency error changes. So treads alone cannot carry the flip.
- Revisit only if masters become much cleaner (under 0.2 code in smooth areas), for example after
  a denoiser.

### Restoration noise gate (`STREHL_RESTORE_NOISE_GATE=on`): FLIP WITH CONDITIONS

**The noise reference (VERIFIED, code read).**
- `set_noise` receives the fold's injected `NoiseModel` (call site in `merge_cmd.rs`, after the
  model is built). It stores per-plane `(gain_dn_per_e, read_floor_dn)` for R, G1 and B.
- `gate_weights` carries `scale (g s + f^2) / (4 (s + offset))` into the square-root domain. No
  statistic is measured from the image, so this is **not** a private per-stage estimate (rule 3
  holds).
- Two biases, both towards leaving samples unrestored (DERIVED):
  - E_n is one frame's variance, but the merged sample averages at least the two green members of
    a four-shot site and often several frames. For green it overstates the merged noise at least
    2x.
  - G uses the G1 plane's model alone.
- The cost lands on detail whose restored increment sits within a few times one frame's noise. It
  is bounded below by fold-only: the gate only scales the increment, `k` in [0, 1].
- Exposure-ladder (highlight-group) samples scaled up from a short exposure carry more noise than
  the model's one frame at that level. The gate would under-protect there, but only in highlights
  (ARGUED, not measured).

**Does it remove texture? (MEASURED, [review/gate_probe.py](review/gate_probe.py) on the three
weevil masters above.)**
- Per 64 px tile in green, "kept" is the high-passed power of `gate - noR` over that of `def - noR`
  (the share of restoration's increment the gate keeps).
- "Texture" is the tile's high-passed fold-only rms over the lower envelope of tiles at the same
  level. About 1 means as smooth as the smoothest tiles at that light.
- Controls: an unchanged increment reads 1, and a zeroed one reads 0 (asserted).

| Tiles | Count | Kept p10 / p50 / p90 | Kept, power-weighted |
| --- | --- | --- | --- |
| Ground (level < 0.2 % of white) | 9 525 | median 0.037 | |
| Dim, 0.2-2 % (dark cuticle, defocus) | 983 | 0.74 / 0.94 / 0.98 | 0.971 |
| Dim with texture > 2 | 730 | median 0.95; 3 tiles under 0.5 | |
| Subject > 2 %, texture low tercile | 1 380 | 0.92 / 0.97 / 0.99 | 0.982 |
| Subject, texture high tercile | 1 380 | 0.98 / 0.995 / 0.999 | 0.997 |

- No lit subject tile has texture > 2 with kept < 0.5.
- **Native crops** (green, sqrt display per crop; panels fold only | default | gate | (default -
  gate) x8):
  - `wlife-gate-dimtex-x3424-y5216-...png` and `wlife-gate-dimtex-x6048-y3616-...png` are the
    textured dim tiles with the lowest kept. In the first, the fine diagonal hair strokes in the
    dark cuticle are the same in all three arms. The difference panel is flat there, and fine
    speckle along the dim scale band is all the gate took.
  - `wlife-gate-lowkept-x2464-y4960-...png` (lit, smooth, kept 0.41): the difference is
    structureless speckle.
- **Against the RAW reference** (`fold_rawref.py`, decoder matrix of the render's log, S4 warp
  map; T_c medians B1 / B2 / B3 by through-focus-width tercile):
  - Fold-only reproduces the lane's 1.018 / 0.997 / 0.853 on the narrowest third.

  | Arm | Narrowest third | Widest third |
  | --- | --- | --- |
  | default | 1.119 / 1.181 / 1.052 | 1.227 / 1.394 / 1.326 |
  | gate | 1.117 / 1.177 / 1.048 | 1.221 / 1.393 / 1.322 |

  - The cost is 0.1-0.5 % of amplitude. T here is auto power, so this bounds the detail cost from
    above (noise removed lowers it too).
- **Conditions.**
  - Timings: two blurs and a pass per channel, serialised with the glint layer's rows.
  - Byte-freeze re-baseline for every restored row.
  - Scope of evidence: one subject reproduced here (life-size weevil). The other three are the
    lane's.
  - A softer `lambda` 0.5 remains the fallback if the owner finds dim surfaces flattened.

### Row 9 (edges lane: "REFUTED"): accepted for B1/B2

- On the life-size weevil, restoration's gain over fold only is the same on the widest
  (straddling) third as on the narrowest (depth-pure) third: B1 1.098 against 1.099, B2 1.165
  against 1.185 (MEASURED, table above). That reproduces the lane's table 1 pattern with my own
  renders.
- The pair-83 decomposition (glint layer 0.11, restoration about 0) is the lane's MEASURED result
  with tile means fixed per arm. I did not re-run it, but it answers my phase-1 items (1)-(4).
- **Still UNSETTLED:** whether restoration with one PSF per tile adds out-of-phase artefacts
  (halos) at a depth step. Auto-power T rises with in-phase sharpening and cannot distinguish them
  from detail. That would need a cross-power or a residual (U-like) measure on straddling tiles,
  read against a RAW pair rather than the depth spread (my row 4 caveat).
- So the verdict is **REFUTED as a loss of B1/B2 at depth edges; artefacts not tested.**

## Pending

Phases 1 and 2 (batches 1 and 2) are complete. Not covered:
- the close weevil's fold;
- the cause of the audit's low T on the scarab (ARGUED above);
- engine-photograph renders of the robust ground key;
- the HDR product decode;
- a halo measure at depth steps.
