# Fix round 2026-12-09, review lane: independent review of the audit of 2026-12-08

**Status:** phase 1 in progress (lane fix-review-2026-12-09). This file is updated as verdicts land;
the fix lanes read it. Scripts and outputs: [review/](review/).

## Read first (fix lanes)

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
| 2 | Fold keeps less than the frames share | pending | independent estimator running |
| 3 | Placement residuals | pending | |
| 4 | Fold seams | pending | |
| 5 | Gather kernel | magnitude REFUTED (overstated about 2x for real signal); lever UNSETTLED, prior art null | 12-16 % of B3 on real spectra; restoration absorbs most |
| 6 | Sway at closest focus | not reviewed yet | |
| 7 | Ground not pure black | size CONFIRMED; mechanism REFUTED | toe inactive in the dark; ground is real light above black |
| 8 | 8-bit banding | pending | |
| 9 | Restoration at depth edges | pending | |
| 10 | Tone curve compresses highlights | pending | |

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

## Pending

Rows 2, 3, 4 (independent estimator of the fold's loss on renders, placement and seams), 6, 8, 9,
10.
