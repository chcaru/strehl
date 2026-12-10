# Frontier 2026-12-10, fusion lane: the optimal estimator of the in-focus picture

Ledger row `frontier-fusion-2026-12-10`. Owned paths: this file and [fusion/](fusion/). Status:
**in progress** (author-run; not independently reviewed). Scratch `C:\strehl-scratch\frontier\fusion`.

**Question.** What is the optimal estimator of the in-focus picture from a focal stack, how far is the
shipping pyramid fold from it on real four-shot stacks, and what does a denser stack buy?

## 1. Theory (DERIVED; `python fusion/theory.py info|mc`)

### 1.1 The model and the bound

One opaque surface at depth `D(x)` (in planes). Plane `k`, spatial frequency `f`:

```text
Y_k(f) = H(f, k - D) S(f) + N_k(f),    N_k independent between planes, variance sigma^2(f)
```

`H` is the defocus transfer normalised to 1 in focus (the in-focus lens and pixel transfer stay in
`S`). The best linear unbiased estimate and its variance:

```text
S^(f) = sum_k H_k Y_k / sum_k H_k^2,        var = sigma^2 / sum_k H_k^2
```

So at frequency `f` the stack is worth **EW(f) = sum_k H(f, k - D)^2 in-focus planes**: the equivalent
width of the through-focus *power* curve in planes. Nothing linear and unbiased does better, and a
Wiener (MMSE) estimate only adds the denominator `+ sigma^2 / P_S`. Any estimator of the form
"weights times frames" can be scored against this bound by its noise at matched amplitude:

```text
weights w_k:   gain g = sum w_k H_k / sum w_k,   noise n = sigma^2 sum w_k^2 / (sum w_k)^2,
excess noise R = (n / g^2) * sum H_k^2 / sigma^2 >= 1,  = 1 only for w_k proportional to H_k.
```

For a Gaussian through-focus amplitude `H = exp(-j^2 / 2 s^2)` (power FWHM `W = 1.665 s` planes):
`EW = s sqrt(pi) = 1.064 W`. A perfect lens's curve is `jinc^2` with `EW = 1.050 W`: the same number.
With the audit's measured widths (capture.md, butterfly f/8, 8-unit step): B1 9.9, B2 6.5, B3 5.4
planes, so a stack holds **10.5 / 6.9 / 5.7 planes' worth** of each band at every in-focus point
(DERIVED from MEASURED widths; section 3 measures the coherent widths, which are narrower).

A soft-power selector with exponent `p` on band energy has weights `H^(2p)`. With noise-free weights:

| exponent p | 0.5 | 1 | 2 | 4 | 8 | hard max |
| --- | --- | --- | --- | --- | --- | --- |
| gain `sqrt(2p / (2p + 1))` | 0.707 | 0.816 | 0.894 | 0.943 | 0.970 | 1 |
| excess noise `R = (2p + 1) / (2 sqrt(2p))` | 1.00 | 1.06 | 1.25 | 1.59 | 2.13 | `EW` |

The gain is a fixed, known shrink (the weights blend defocused planes in), which a calibrated band gain
undoes exactly; `R` is what is left after that. So even an ideal election at exponent 8 carries 2.1x
the noise power the stack allows, and one at exponent 1 or 2, with its amplitude restored, would carry
1.06x or 1.25x. The matched filter is exponent 0.5 with the right normalisation.

### 1.2 What the stack holds per frequency, and the aperture

For a perfect lens (Hopkins/Stokseth), `H(nu, W20) = MTF0(nu) jinc(8 pi (W20 / lambda) nu (1 - nu))`,
`nu = f / f_cutoff`, `W20 = dz_image / (8 N^2)`. The power curve's equivalent width is
`0.1351 / (nu (1 - nu))` waves of `W20` at every `nu` (table from `theory.py info`): widest at low
frequencies and again toward the cutoff, narrowest at half the cutoff. In planes that is
`EW = 1.08 lambda N^2 / (dz nu (1 - nu))`. Photons per frame go as `t / N^2`, so the information the
stack holds at an absolute frequency `f`, per unit noise variance, is

```text
I(f)  ~  (t / dz) * lambda * MTF0(nu)^2 / (nu (1 - nu)),     nu = f lambda N / pitch
```

`N^2` cancels except through `nu`. This **corrects the root's hypothesis 3**: the photons a point
collects in focus are not independent of the aperture. At low frequencies depth of field grows as `N`
(geometric), not `N^2`, so at equal shutter time and step a wider aperture holds more at every
frequency (relative `I` at 0.10 / 0.20 / 0.30 / 0.40 cy/px: N_eff 13.1 3.90 / 1.26 / 0.45 / 0.12 against
N_eff 18.7 2.30 / 0.52 / 0.075 / 0.000). At equal *exposure per frame* (shutter scaled by `N^2`) the
stopped-down lens holds more below about 0.18 cy/px and less above. A real lens's aberrations wide open
change `MTF0`, not the argument; the optics lane owns that comparison.

What does hold: **`I(f)` is proportional to `t / dz`.** Halving the step is worth exactly as much as
doubling the shutter time, at every frequency, for an estimator that uses every plane. Planes are
photons.

### 1.3 Estimators with noisy weights (Monte Carlo)

`theory.py mc`: the scalar model with 13 coefficients per energy window (the fold's `smooth5`,
nu = 13.4), gate 2.0, exponent 8, weights from the excess over the gate. `SNR x` is the estimator's
signal-to-noise power over one in-focus plane's.

| Case | one plane | matched, depth known | soft power 8, noise-free | the fold's election | matched, depth from the same energies |
| --- | --- | --- | --- | --- | --- |
| B3-like signal, weights from its own band, one-plane SNR 1 | 0.99 | 5.73 | 2.70 | 0.78 | 2.88 |
| B3-like signal SNR 0.3, weights from a B2-like band at SNR 10 | 0.98 | 5.73 | 3.15 | 1.73 | 5.61 |
| B3-like signal SNR 1, weight band SNR 30 | 0.99 | 5.73 | 3.16 | 2.33 | 5.69 |
| B3-like signal SNR 3, weight band SNR 80 | 0.99 | 5.74 | 3.17 | 2.75 | 5.72 |

The four-shot fold weighs every site plane with the half-resolution luma bands (one weight map per
band for all twelve planes; site lift changes the basis, not the weights), so the second block is its
case: **the election reaches 1.7-2.8 of the 5.7 planes the finest band holds, a factor 2.1-3.3 in noise
power; the matched filter with a depth read from the same energies reaches 5.6-5.7.** Depth errors
cost the matched filter little: 0.5 / 1 / 2 / 3 planes of error keep 0.993 / 0.976 / 0.908 / 0.806 of
the amplitude.

### 1.4 The matched filter without a depth map (DERIVED; Monte Carlo `theory.py mc2`)

The matched weight of plane `k` is `h_k`, and the signal energy the fold already measures in plane `k`
is `e_k = P h_w,k^2` (`P` the local in-focus energy, `h_w` the transfer of the band the energy is
measured in). So the weight can be read from the energies, with no depth:

```text
w_k = e_k^q,  q = (s_w / s)^2 / 2        (q = 1/2 when the band weighs itself; then w_k = sqrt(P) h_k)
estimate = sqrt(P) * sum_k w_k L_k / sum_k w_k^2
P        = sqrt(2) * sum_k w_k^4 / sum_k w_k^2          (exact for a Gaussian profile)
kappa    = sum_k w_k^2 / (P * EW),  EW = s sqrt(pi) / step
```

Every sum is a running sum over frames in arrival order: **one pass, no depth map, no window of
frames, no maximum.** It is the election with its exponent lowered from 8 to `q` (0.5 to 0.8) and its
normaliser changed from `sum w` to `sum w^2 / sqrt(P)`; `kappa` is 1 when the through-focus energy has
the width of one surface and rises where it is wider (two layers, a glint off the surface, leak of far
planes). It does not depend on the stack's length: a far plane's weight is its own energy, and it is
admitted only above the gate.

Monte Carlo with the measured butterfly widths (signal band `s` 2.31 planes, weights from a band with
`s` 2.85; `EW` 4.1 planes; `results/theory-mc2.txt`), signal-to-noise power over one in-focus plane:

| one-plane SNR, signal band / weight band | bound | election, exponent 8 | election, exponent 1 | election, exponent 2 | one-pass matched | matched, depth from the window's energies |
| --- | --- | --- | --- | --- | --- | --- |
| 0.3 / 10 | 4.22 | 1.52 | 3.77 | 3.09 | 3.96 | 4.15 |
| 1 / 30 | 4.18 | 1.89 | 4.03 | 3.52 | 4.11 | 4.16 |
| 3 / 80 | 4.16 | 2.12 | 4.08 | 3.64 | 4.13 | 4.16 |
| 1 / 3 | 4.18 | 1.03 | 2.26 | 1.74 | 2.60 | 3.71 |
| 0.3 / 1 | 4.22 | 0.52 | 0.70 | 0.62 | 0.76 | 2.11 |
| 1 / 30, 161 planes instead of 41 | 4.06 | 1.87 | 3.92 | 3.44 | 3.96 | 4.04 |

Amplitude kept: election 0.94-0.96, exponent 1 0.77-0.81 and exponent 2 0.86-0.88 (constants a band
gain undoes), one-pass matched 0.99-1.01 (0.97 at weight SNR 3).

Two things follow. **The election's exponent is the loss**: at exponent 8 the weights are four times
narrower than the matched ones, and the election delivers 1.5-2.1 of the 4.1 planes the band holds
where its weight band is strong, and less than one plane where it is weak. And energy-read weights
need the weight band well above its noise (pooling the energy over a wider neighbourhood buys that,
3.4); below that only a depth carried in from neighbours keeps the bound (last column).

## 2. Prior art in this repository (read before proposing)

- **`STREHL_FUSION=depth`** (`pyramid-depth-guide.rs`, `merge_cmd/depth-guide.rs`, 2026-11-15) is the
  per-band matched filter: a pre-pass gathers every frame, measures a focus plane per 8 px cell (the
  mid band's through-focus peak) and a *coherent* width per band; each frame's weight at a coefficient
  is `t = exp(-j^2 / 2 s_k^2)` (zero under 0.3), accumulated `sum t L / sum t^2` on the finest levels
  and `sum t L / sum t` on coarser ones and the base. MEASURED then (A7CR scarab single shots, odd/even
  halves): finest-band detail 0.78-0.81 of the election's at 0.53-0.60 of its noise, signal-to-noise
  power 1.8-2.15x. Dark areas lifted by about 10 %.
- **`STREHL_FUSION=calibrated`** (`fusion-calibrated.rs`, 2026-11-17): two folds; the fusion's fine
  bands (Gaussian bands to 32 px) each multiplied by a measured gain (1.27 / 1.07 / 1.01 ...) over the
  election's coarse remainder. MEASURED: fine detail 1.01-1.09 of the election's at 0.75-0.84 of its
  noise (SNR power 1.81x G, 1.83x R, 1.45x B); signal flat within 3 % to 0.40 cy/px; dark level 3-4.5 %
  *darker* at 6-100 px from bright detail. 335 s against 100 s (CPU fold only).
- **Why both are off** (green scarab quality round 2026-12-04, arms `fdepth`, `fcal`; specular plan GS1,
  GS2): on the mirror-like scarab the glints focus away from the surface (the sharpest plane lies more
  than 7 planes from a smooth surface at 21 % of pixels), so depth-held weights draw them as chains of
  beads; dark legs beside glare turn hazy; `calibrated` drives the body between glints to or below
  zero; the surface prior (`prior`, `surface`) failed its gates on three depth maps. And cost: CPU fold
  only, 270 s against 34 s.
- **Since then** the glint layer (GS3, default since 2026-12-08) draws glints from the frames at their
  own measured focus beside the election, the fold records per-cell band energies of every frame in
  its one pass (for the layer, the depth map and the restoration's reference frames), and the optical
  restoration measures the stack's own transfer from its half-stacks. Those three are what a new
  attempt can stand on, and they are why it could end differently (section 6).

### 2.1 What the shipping fold computes per band on a four-shot stack (read from the source)

`crates/strehl-core/src/pyramid.rs` (`fused_pooled_level`, `select_weight`), `crates/strehl-gpu/src/fold.wgsl`
(`level`, `accum`), `docs/proposals/2026-12-site-lift-fold-spec.md`.

- Twelve planes per frame on the half-resolution grid: each colour at each of the four sites, held
  while folding as `LL, LH, HL, HH` per colour (site lift, default since 2026-12-06). **One weight map
  per pyramid level for all twelve**, computed on the green luma at the quad centre.
- Per level, finest first: energy `e = smooth5(L^2)` (about 13 degrees of freedom); evidence pooled
  from finer levels `ev = 2 ev_finer + e / unit`; `eff = unit ev / levels`; floor `2 beta var` (the
  injected noise model); weight `((eff - floor) / floor / 64)^p`, zero under the floor; `p` = 8 on the
  four finest levels, then 7.84, 5.6, 4. Per plane it accumulates `sum w L`, the unweighted `sum L`,
  and once per level `sum w`; with the ensemble gate also the maximum and the sum of `e / unit` and
  two more sums. The ensemble gate replaces selection by the plain mean where the stack as a whole
  shows no signal; the result is clamped to the hull of the inputs.
- So everything finer than 0.25 cy/px of the full-resolution picture (it lives in `LH, HL, HH`) is
  fused with weights read from luma detail **coarser than 0.25 cy/px**, and at the power 8. In the
  model of section 1 the weights then have an amplitude width of `s_w / 4`: about 0.7 planes on the
  butterfly, against the 2.3 to 2.9 planes the signal is coherent over. That is the loss this lane
  measures. It also explains why the fine bands are safe from the weights' own noise on a four-shot
  stack (the weight band is 30 to 100 times stronger than the band it steers), which a single-shot
  fold is not.

## 3. Measurements

### 3.1 Method

Two routes to the planes of one four-shot stack, both scored on 256 px tiles (Hann window, contrast
units, 0.02 cy/px rings, bands B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.50 cy/px; the audit's unit).

- **Raw route** (`fusion/rawstack.py`): the stack's RAWs restored to scratch, the audit capture lane's
  decode and assembly (nominal A7CR sequence), and per plane **two greens**: one from the members that
  put a G1 photosite on each scene position, one from the G2 members. Their sensor noise is independent
  and everything else is shared. Nothing of the engine is involved. Planes are registered inside each
  384 px crop by phase correlation against the plane nearest the tile's depth (1/50 px grid).
- **Engine route** (`fusion/batch.py`, `fusion/render.py`): the engine at `3fa3a84c3` renders the
  stack's linear master (a) as shipped, (b) fold only (`STREHL_OPTICAL_RESTORE=off`), (c) each of those
  from the even and from the odd planes (`STREHL_FRAME_PARITY`), and (d) one plane at a time through
  the whole stack's own geometry (`STREHL_FRAME_PARITY=k-k`, restoration off, lateral CA reused with
  `STREHL_REUSE_CA_FROM`). (d) gives the prototypes exactly the pixels the fold folds: assembly, member
  compensation, CA, alignment and gather included. Green of the BT.709 master.

**Score.** Every estimator is built twice from data with independent noise; signal is the real cross
spectrum of the two, noise is the mean auto spectrum minus it. Two splits:

- `sites` (raw route): both estimates use every plane, one from the G1 greens, one from the G2 greens,
  with shared weights (as the fold shares its luma weights across site planes). Noise is sensor noise
  alone. **Blind to** whatever the two share: weight noise, depth error, motion between planes.
  Photosite fixed pattern counts as noise.
- `planes`: one estimate from the even planes, one from the odd; each finds its own weights and depth.
  Sees weight noise and motion as noise, at half the plane density. Fixed pattern that follows the
  photosites counts as **signal** here (both parities use the same photosites); with focus breathing
  moving the picture across the sensor by about 0.2 px a plane this is small off axis.

**The comparison figure is "noise at matched MTF"**: per ring, the estimator's noise scaled to the
reference's signal in that ring, summed over the band, over the reference's noise. It is the noise
power the estimator would carry after a linear filter made its delivered spectrum equal to the
reference's, ring by ring. A band's raw signal-to-noise ratio is not comparable between estimators
with different in-band tilt (the plain mean of 17 planes has a high band SNR because it keeps the low
rings and loses the high ones).

**How it can be fooled.** (1) Anything correlated between the two estimates is signal: on the `sites`
split that includes selection noise. Every headline is therefore read on both splits or on the
engine's own half-stacks. (2) The reference plane is the plane nearest the *tile's* depth; relief
inside a tile leaves parts of it out of focus, so per-pixel estimators gain signal over it (ratios
above 1 are relief, not sharpening). Estimators are compared with each other, not with that plane.
(3) Coherent widths are fitted on the lag between planes alone (`X(a, b) = A(m) exp(-(b - a)^2 / 4 s^2)`
with a free amplitude per midpoint `m`), which relief does not change; a width from a tile's
through-focus energy curve is broadened by relief (the audit's 9.9 / 6.5 / 5.4 planes FWHM are of that
kind). (4) Tiles were chosen with no clipping within 6 planes of focus, B1 single-plane SNR above 50
and the largest B2 signal: textured, well-exposed subject. Glint tiles are handled separately.

### 3.2 Controls (run before any headline; `fusion/synth.py`, `fusion/controls.py`)

A planted stack in the raw route's format: 12 real in-focus butterfly crops as scenes, a planted
through-focus transfer `H = exp(-j^2 / 2 s(f)^2)` with `s(f) = 2.5 + 0.45 / (f + 0.05)` planes, a planted
non-integer depth, a tilt of 2 planes across the crop on half the tiles, planted drift (0.03, -0.05)
px/plane plus 0.05 px jitter, and planted noise from the injected model, independent in the two greens.

| Control | Planted | Read (MEASURED on the plant) |
| --- | --- | --- |
| Placement | drift + jitter per plane | error 0.011 px rms within 5 planes of focus (worst 0.021), 0.027 px over 10 planes |
| Blur: coherent width per ring | `s(f)`, 24 rings | measured / planted median 1.002, worst 1.012 (fit grid 2.7 %); without registration 0.950 |
| Noise of one plane | model variance | measured / planted 1.000 / 1.003 / 0.997 (B1 / B2 / B3) |
| The bound | `1 / sum h^2` = 0.106 / 0.135 / 0.161 | matched filter (rings, tile depth) 0.105 / 0.133 / 0.157; pyramid bands with per-pixel depth 0.113 / 0.141 / 0.161 |
| Placebo: planes shuffled in depth under the same weights | no gain | 0.118 / 0.181 / 0.268, worse than the plain mean of the same planes (0.111 / 0.154 / 0.204) |
| Lag model | Gaussian in lag | pair coherence at lags 2-14 within 0.005 of the fitted model |

The first version of the noise control read 1.14: it compared with the tile's *mean* level, and the
noise of a textured tile under a Hann window follows the level map. With the planted variance map
pushed through the same code it reads 1.000. Flat ground and the tile-from-elsewhere placebo are in
3.6.

### 3.3 What the stack holds: the coherent through-focus width per ring (MEASURED)

`python fusion/run.py raw <name> ...` then `python fusion/infofit.py <json>`. Raw route, planes
registered inside each crop, widths from the lag between planes (3.1), two-fold cross-fitted.

| Stack | amplitude width `s`, planes (B1 / B2 / B3) | planes' worth `EW = s sqrt(pi)` | the same without registration | `EW` by ring (cy/px: planes) |
| --- | --- | --- | --- | --- |
| butterfly, f/8, step 8 units, 1 s, 48 tiles | 4.83 / 2.85 / 2.31 | 8.6 / 5.1 / 4.1 | 4.24 / 2.43 / 1.59 | 0.07: 10.6, 0.11: 7.3, 0.15: 5.8, 0.21: 4.7, 0.27: 4.1, 0.33: 4.0, 0.39: 4.2, 0.45: 4.7, 0.49: 4.9 |
| green scarab, f/5.6, step 7 units, 2.5 s, 18 tiles | 4.24 / 2.56 / 1.68 | 7.5 / 4.5 / 3.0 | 3.52 / 1.82 / 1.02 | 0.07: 8.8, 0.11: 6.4, 0.15: 5.1, 0.21: 4.2, 0.27: 3.7, 0.33: 3.2, 0.39: 2.8, 0.45: 2.4, 0.49: 2.2 |

- **The butterfly at f/8 follows the diffraction defocus law to 1.4 % rms over 22 rings**
  (0.07-0.49 cy/px, worst ring 3.6 %): `EW(f) = 1.003 / (nu (1 - nu))` planes with `f_c = 0.670` cy/px,
  that is `N_eff` 10.6 at 0.53 um. The width falls as `1/f` at low frequencies, bottoms at half the
  cutoff (4.0 planes at 0.33 cy/px) and **rises again toward the cutoff**: the finest detail the lens
  passes is held over *more* planes than the mid band. Two numbers describe the whole stack.
- **The scarab at f/5.6 (wide open) does not**: the fit is 7.7 % rms and the width keeps falling to
  2.2 planes at 0.49 cy/px. Wide open the lens's own aberrations narrow the range over which the
  finest detail stays coherent. Widths must therefore be measured per stack; the law is a prior, not
  a substitute.
- The audit's through-focus widths (9.9 / 6.5 / 5.4 planes FWHM, capture.md) are tile energy curves:
  as an amplitude width they are 5.9 / 3.9 / 3.2 planes, 1.2 to 1.4 times the coherent ones. Relief
  inside a 256 px tile is the difference. The planes' worth to use is the coherent one.
- Between different planes the cross power is 2 to 4 % under the Gaussian's extrapolation to lag 0
  (lag 2 over lag 0: 0.947 / 0.849 / 0.800 measured against 0.958 / 0.884 / 0.829 modelled): what
  placement inside the crop (1/50 px registration) and motion between planes cost any estimator that
  adds planes coherently. Without registration the raw planes move 0.07 to 0.36 px per plane (focus
  breathing), and the widths read 12 to 40 % narrower.

### 3.4 Estimators on the shipping-step stacks, raw route (MEASURED)

`python fusion/run.py raw bfly fusion/results/bfly-raw-sites-step1.json --em-smooth 3` (and `scarab`;
`--split planes`). Every row is built from the same planes within 8 planes of each tile's depth, plane
flux normalised (wander about the trend 0.36 % rms on the butterfly, 0.99 % on the scarab). Estimators:

- *election (prototype)*: the fold's weight law on a Laplacian pyramid of the full-resolution green
  (smooth5 energy, pooled evidence, floor at twice the model's noise, exponent 8, weights of the
  finest level taken from the level below as on a four-shot stack; no ensemble gate, no hull). It is
  a stand-in: 3.5 sets it against the engine's own fold.
- *election, exponent 1 or 2 on the three finest levels*: the same with the exponent lowered.
- *energy-matched*: the one-pass estimator of 1.4 on the three finest levels (energy pooled with a
  Gaussian of 3 level px, weights `(e - noise)^q`, normaliser `sum w^2 / sqrt(P)`); *checked*: with the
  width check falling back to the election.
- *depth-window matched*: `sum t L / sum t^2`, `t = exp(-(k - D(x))^2 / 2 s^2)` zero under 0.3, `D(x)` per
  pixel from the luma's through-focus energy, on the same three levels; *normalised* is `sum t L / sum t`
  (what `STREHL_FUSION=depth` computes on its non-matched levels).
- *matched, ring / band widths*: the frequency-domain matched filter with one depth per tile.

Noise at matched MTF against the prototype election (lower is better; 1 / it is the gain in
signal-to-noise power):

| Estimator | butterfly f/8, `sites` split, 48 tiles | butterfly, `planes` split (halves at twice the step) | green scarab f/5.6, `sites`, 18 tiles |
| --- | --- | --- | --- |
| election (prototype) | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |
| the plane nearest the tile's depth | 2.74 / 2.94 / 3.32 | (not comparable, see 3.1) | 2.12 / 2.02 / 1.92 |
| plain mean of the 17 planes | 0.55 / 0.73 / 0.57 | 0.33 / 0.38 / 0.51 | 0.62 / 0.83 / 0.93 |
| election, exponent 2 on the fine levels | 0.82 / 0.83 / 0.71 | 0.48 / 0.59 / 0.64 | 0.92 / 1.03 / 1.13 |
| election, exponent 1 on the fine levels | 0.80 / 0.88 / 0.71 | 0.36 / 0.50 / 0.58 | 0.94 / 1.18 / 1.35 |
| **energy-matched (one pass)** | **0.52 / 0.58 / 0.48** | **0.28 / 0.42 / 0.48** | **0.57 / 0.65 / 0.74** |
| depth-window matched | 0.51 / 0.53 / 0.50 | 0.44 / 0.52 / 0.52 | 0.51 / 0.54 / 0.59 |
| matched, ring widths, tile depth | 0.49 / 0.55 / 0.46 | 0.25 / 0.41 / 0.47 | 0.51 / 0.55 / 0.60 |
| matched, band widths, tile depth | 0.49 / 0.54 / 0.47 | 0.23 / 0.39 / 0.47 | 0.52 / 0.55 / 0.58 |
| placebo: planes shuffled in depth | 0.62 / 1.14 / 0.99 | 1.96 / 4.59 / 2.78 | 0.72 / 1.36 / 2.23 |

- **A matched estimate carries about half the election's noise power at the same delivered
  spectrum, in every band, on both subjects** (0.46-0.60 in B2 and B3 across the two matched forms and
  both subjects, except the energy-matched one on the scarab's finest band, 0.74).
- **Lowering the exponent alone does not do it**: 0.71-0.88 on the butterfly, worse than the election
  on the scarab. The three ingredients of 1.4 are each needed (pooled, noise-corrected energy; the
  matched exponent; the normaliser).
- The energy-matched estimate equals the depth-window one on the butterfly and trails it on the
  scarab, a darker subject (median 79 DN against 229) with a weaker weight band: as the last column of
  the table in 1.4 predicts.
- Pooling: with a Gaussian of 1.5 level px the energy-matched estimate reads 0.61 / 0.67 / 0.55, with 3
  px 0.52 / 0.58 / 0.48, with smooth5 alone (planted stack, 3.2) half way between the election and
  the bound.
- **Per-ring weights buy nothing over per-band weights** (0.49 / 0.55 / 0.46 against 0.49 / 0.54 /
  0.47): the "joint per-frequency" estimator of hypothesis 2 has no noise advantage over a per-band
  one. A band's delivered amplitude does tilt across its octave (signal columns in the JSON), which a
  gain per level or the restoration's measured blend transfer takes out.
- On the `planes` split the election looks worse still (the matched forms read 0.25-0.5 of it): two
  elections from interleaved planes disagree in *which* plane they took, and that disagreement
  (patchwork, in the high-SNR bands) is counted as noise there. It is real error, but each half has
  twice the shipping step, so it overstates what the full stack shows.
- Amplitudes as delivered, against the election (power): the normalised depth window 0.81 / 0.78 /
  0.77, which is the "detail 0.78-0.81" the 2026-11-15 measurement of `STREHL_FUSION=depth` reported;
  the matched depth window 1.31 / 1.27 / 1.26 (its level widths, taken from the rings inside each
  nominal octave, are narrower than the levels' real pass bands, so `sum t L / sum t^2` overshoots:
  fit widths on the level's own products, as the depth guide does); the energy-matched 0.99 / 0.73 /
  0.64 (its weights follow the level's energy, which sits at the low end of the octave).
