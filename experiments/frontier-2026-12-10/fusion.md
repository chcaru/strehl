# Frontier 2026-12-10, fusion lane: the optimal estimator of the in-focus picture

Ledger row `frontier-fusion-2026-12-10`. Owned paths: this file and [fusion/](fusion/). Status:
**lane complete, 2026-12-10 04:40; 3.9 and 5.10 added 05:45** (author-run; not independently
reviewed; nothing implemented, no source changed, nothing committed by the lane). Scratch `C:\strehl-scratch\frontier\fusion`.

**Question.** What is the optimal estimator of the in-focus picture from a focal stack, how far is the
shipping pyramid fold from it on real four-shot stacks, and what does a denser stack buy?

**Result in short** (sections in brackets; every number is green, at the same delivered spectrum).

- The best linear estimate of a band is the matched filter over the planes; a stack is worth
  `1.06 x` its through-focus power width in planes: 8.6 / 5.1 / 4.1 planes on the butterfly at f/8
  (MEASURED, 3.3).
- **The shipping fold carries 2.0-2.3 times the noise power of a one-pass matched estimate on the
  engine's own planes in B2 and B3, 2.9 times in B1** (MEASURED, butterfly, 63 tiles, 3.5); about 2
  times on sensor noise alone on three subjects (3.4, 3.7). The restoration does not change a
  ring's signal-to-noise ratio (1.00 / 1.03 / 1.05), so the loss is the fusion's.
- The engine itself reaches 0.27 / 0.40 / 0.59 of its noise with exponent 1 on every level, and pays
  9 % of dark lift for it (MEASURED in the engine, 3.5): the gain is real in the engine's geometry
  and the haze comes from the coarse levels.
- Depth-held windows make glint beads (+14-17 %) and fail on weak texture unless the depth is a
  regularised surface; energy-read weights do neither but veil two-layer hair (0.74-0.80 of the
  detail); a two-layer solve keeps it (1.04) (3.6, 3.7).
- Planes are photons for both estimators (1.5-1.95 times per halving of the step from 48 to 6
  units); the matched filter from every second plane equals the election from every plane (3.7).
- Specification in section 5: matched fusion of the two finest levels from a regularised two-layer
  depth product with uncertainty, energy-read weights where the depth is not confident, the
  election elsewhere; arms, acceptance thresholds, cost, falsifiers, capture.
- In the engine a gate-assembled 3.2 s plane is not photon-limited on lit texture: pairs of planes
  of a still scene differ by 1.7-2.3 times the sensor noise at 0.20-0.35 cy/px, a fixed share of
  the signal, so past about 1 s a longer shutter buys nothing there at equal capture time
  (0.88-1.05); refused groups cost up to 3.3 times; the cause is not shown to be member placement
  (3.9, 5.10).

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
| plain mean of the 17 planes | 0.55 / 0.73 / 0.57 | 0.34 / 0.39 / 0.51 | 0.62 / 0.83 / 0.92 |
| election, exponent 2 on the fine levels | 0.82 / 0.83 / 0.71 | 0.48 / 0.59 / 0.64 | 0.92 / 1.03 / 1.13 |
| election, exponent 1 on the fine levels | 0.80 / 0.88 / 0.71 | 0.36 / 0.50 / 0.58 | 0.94 / 1.18 / 1.35 |
| **energy-matched (one pass)** | **0.52 / 0.58 / 0.48** | **0.29 / 0.43 / 0.48** | **0.57 / 0.64 / 0.73** |
| the same with the width check (stack reference, ramp 1.3-1.8) | 0.52 / 0.58 / 0.48 | 0.29 / 0.43 / 0.48 | 0.60 / 0.68 / 0.76 |
| depth-window matched | 0.51 / 0.53 / 0.50 | 0.45 / 0.52 / 0.52 | 0.51 / 0.55 / 0.59 |
| matched, ring widths, tile depth | 0.49 / 0.55 / 0.46 | 0.26 / 0.41 / 0.47 | 0.51 / 0.55 / 0.60 |
| matched, band widths, tile depth | 0.49 / 0.54 / 0.47 | 0.24 / 0.39 / 0.47 | 0.52 / 0.55 / 0.58 |
| placebo: planes shuffled in depth | 0.62 / 1.14 / 0.99 | 1.98 / 4.63 / 2.87 | 0.71 / 1.34 / 2.22 |

- **A matched estimate carries about half the election's noise power at the same delivered
  spectrum, in every band, on both subjects** (0.46-0.60 in B2 and B3 across the two matched forms and
  both subjects, except the energy-matched one on the scarab's finest band, 0.73).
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

### 3.5 The engine's own fold against the prototypes on identical inputs (MEASURED)

`python fusion/batch.py bfly <capture> <tiles> 20 52`, then
`python fusion/run.py eng bfly fusion/results/bfly-eng-asplaced-lag8.json --planes 20:52 --lag 8 --cap 8 --em-smooth 3 --no-register`
(and without `--no-register`). Engine `3fa3a84c3`, butterfly f/8 (`stack-1796648455445-2293`), GPU
fold, desktop settings, private cache and map, `render.lock` held for every render. 63 subject tiles
of the audit's list whose depth lies in planes 28-44. Inputs of the prototypes: the engine's own
render of each plane 20..52 through the whole stack's geometry (`STREHL_FRAME_PARITY=k-k`,
restoration off: "folded 1 / 99 frames"). The engine's rows: its fold of the even planes against its
fold of the odd planes (`STREHL_FRAME_PARITY=even|odd`), fold only and as shipped. The prototypes are
built from the same even and the same odd planes. So every row is a half-stack at twice the shipping
step, with independent weights in the two halves.

| Estimator | signal B1 / B2 / B3 (against the engine fold) | noise as delivered | **noise at matched MTF** |
| --- | --- | --- | --- |
| engine fold, half-stacks (reference) | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |
| engine as shipped (restoration on), half-stacks | 1.26 / 1.35 / 1.36 | 1.27 / 1.40 / 1.42 | 1.00 / 1.03 / 1.05 |
| prototype election (3.4) | 1.10 / 1.01 / 0.97 | 0.65 / 0.74 / 0.85 | 0.59 / 0.74 / 0.87 |
| plain mean of the planes within 8 | 0.53 / 0.23 / 0.16 | 0.40 / 0.12 / 0.12 | 0.79 / 0.58 / 0.68 |
| election law, exponent 2 on the fine levels | 0.94 / 0.73 / 0.64 | 0.34 / 0.33 / 0.35 | 0.37 / 0.47 / 0.54 |
| election law, exponent 1 on the fine levels | 0.80 / 0.54 / 0.44 | 0.27 / 0.22 / 0.23 | 0.35 / 0.44 / 0.50 |
| **energy-matched (one pass)** | 1.11 / 0.72 / 0.59 | 0.37 / 0.29 / 0.31 | **0.35 / 0.43 / 0.50** |
| depth-window matched | 1.49 / 1.30 / 1.20 | 0.58 / 0.59 / 0.66 | 0.39 / 0.46 / 0.55 |
| matched, ring widths, tile depth | 1.13 / 1.12 / 1.14 | 0.28 / 0.36 / 0.56 | 0.25 / 0.32 / 0.50 |
| placebo: planes shuffled in depth | 0.87 / 0.42 / 0.30 | 6.1 / 11.0 / 2.6 | 8.2 / 28.9 / 8.5 |

With a local registration of the planes inside each crop first (`bfly-eng-registered-lag8.json`): energy-
matched 0.43 / 0.44 / 0.50, depth window 0.39 / 0.44 / 0.54, ring matched 0.31 / 0.29 / 0.46. With
planes 24..44 and a window of 6 planes (51 tiles): 0.70 / 0.60 / 0.52 and 0.56 / 0.53 / 0.55 as placed.

- **On its own inputs the shipping fold carries 2.0 to 2.3 times the noise power of the one-pass
  matched estimate at the same delivered spectrum in B3 and B2, and 2.9 times in B1** (1.8 to 2.6
  times for the depth-window form). The plain mean of 17 planes, brought to the same spectrum, is
  already quieter than the fold in every band.
- The engine's fold is itself noisier than the prototype election (0.59 / 0.74 / 0.87), so the
  prototype understates the engine's loss; the tables of 3.4 are conservative by that factor.
  UNVERIFIED why: candidates are the lifted planes' weights (read from coarser luma levels than the
  prototype's), pooled evidence, and the exponent ladder.
- **The restoration does not change the signal-to-noise ratio of a ring** (1.00 / 1.03 / 1.05): it lifts
  signal and noise together (1.26-1.36 against 1.27-1.42 in power). That is hypothesis 2's
  comparison at matched delivered MTF. The loss is in the fusion step, and a joint estimator can only
  recover it there.
- **Placement, as fusion sees it.** The engine's map leaves planes sliding against each other by
  0.01-0.04 px per plane inside a crop (0.18-0.28 px rms over 6 planes either side). The coherent
  widths as placed are 4.79 / 2.81 / 2.31 planes against 4.79 / 2.89 / 2.44 after local registration:
  3 to 5 % of the planes' worth in B2 and B3. Enough for a matched sum over 4 to 5 planes.
- In this split, unlike the `sites` split of 3.4, the election law at exponent 1 or 2 does as well as
  the energy-matched form. The split counts the two halves' disagreement about which plane to take
  as noise, and any soft weight removes most of that; the `sites` split, which sees sensor noise
  alone, is where the pooled energy and the normaliser earn their difference (0.52 / 0.58 / 0.48
  against 0.80 / 0.88 / 0.71). Both are real; the engine arms at the end of this section measure
  the exponent alone in the engine.
- How this can be fooled: half-stacks have twice the shipping step, which hurts the election more
  than the matched forms (3.7: at the full density the prototype ratio is 0.52 / 0.58 / 0.48, at half
  0.60 / 0.70 / 0.59); the prototypes fuse the rendered green, the engine fuses twelve site planes;
  the tiles are textured and unclipped. Crops: `experiments/frontier-2026-12-10/pictures/fusion/bfly-eng-t*-strip.png`
  (engine fold, energy-matched, the same with the width check, depth window; 256 px native each,
  one display transform, level gains matched to the engine fold).

**The exponent alone, in the engine itself** (`python fusion/arms.py bfly <capture> <tiles>
e1=--pyramid-exponent=1,--pyramid-sharpen=1.0 e2=--pyramid-exponent=2,--pyramid-sharpen=1.0`, then
`python fusion/enghalves.py bfly fusion/results/bfly-eng-asplaced-lag8.json fold e1 e2 def`). No prototype
in this table: each row is the engine's fold of the even planes against its fold of the odd planes,
with one exponent on every level, the same 63 tiles, against the default fold's half-stacks.

| Engine arm (half-stacks) | signal B1 / B2 / B3 | noise as delivered | **noise at matched MTF** | dark pixels (the default's lowest tenth), shift over the tile median: median, worst tile |
| --- | --- | --- | --- | --- |
| default fold (exponents 4 ... 8) | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 0 |
| exponent 2 on every level | 0.80 / 0.71 / 0.60 | 0.30 / 0.31 / 0.36 | **0.38 / 0.46 / 0.61** | +3.6 %, +8.3 % |
| exponent 1 on every level | 0.59 / 0.46 / 0.34 | 0.16 / 0.17 / 0.20 | **0.27 / 0.40 / 0.59** | +9.0 %, +17 % |
| default with the restoration | 1.26 / 1.35 / 1.36 | 1.27 / 1.40 / 1.42 | 1.00 / 1.03 / 1.05 | -2.2 %, -4.2 % |

- **The engine reaches the prototypes' gain in its own geometry** (twelve site planes, one luma
  weight map, pooled evidence) when its weights are softened: 0.27-0.61 against 0.35-0.55 for the
  prototypes on the same split. The size of the loss is therefore not an artefact of the emulation.
- **It pays with the haze the decision record describes**: dark pixels rise by 9 % of the tile median
  (17 % in the worst tile) at exponent 1 and 3.6 % at exponent 2, because the coarse levels average
  defocused planes too, and the delivered fine detail falls to a third of its power. Ground tiles:
  mean 0.002809 -> 0.002849 of full scale, difference of the halves 0.00036 -> 0.00018 rms.
- A ladder that falls toward the fine levels (8 on the coarse levels, 1 to 2 on the two finest)
  would separate the two effects with no new estimator; the CLI refuses it (`--pyramid-sharpen` must
  be at least 1). It is the cheapest arm of 5.5 and the first falsifier of 5.8.
- This split cannot say whether a softened election is as good as a matched one on sensor noise:
  the `sites` split of 3.4 says it is not (0.71-0.88 on the butterfly, above 1 on the scarab).

### 3.6 Controls on real data, glints, two layers (MEASURED)

**Flat ground and the tile from elsewhere** (`python fusion/ground.py bfly <run.json>`,
`results/bfly-ground.txt`). Six ground tiles of the butterfly frame (9.2 DN), planes 29-44:

| Estimator | cross power over noise, B1 / B2 / B3 (0 expected) | noise against one plane |
| --- | --- | --- |
| one plane | +0.18 / +0.02 / -0.06 | 1 / 1 / 1 |
| plain mean of 16 planes | +0.13 / +0.03 / -0.05 | 0.160 / 0.126 / 0.077 (white noise: 0.0625) |
| matched, ring widths | +0.13 / +0.02 / -0.06 | 0.300 / 0.344 / 0.257 (white noise: 0.128 / 0.216 / 0.232) |
| election (prototype, no ensemble gate) | +1.29 / +0.25 / -0.04 | 0.76 / 0.86 / 0.87 |
| energy-matched (no ensemble gate) | +0.36 / +0.09 / -0.05 | 0.45 / 0.44 / 0.33 |

- Linear estimators read no signal in B2 and B3 and a little in B1 (the ground is not featureless at
  16 px). Cross power of one subject tile with *another* tile's estimate: -0.010 / -0.014 / +0.002 of
  the same tile's. Both controls pass.
- **The ground's noise does not average down as 1/N**: the mean of 16 planes keeps 2.6 / 2.0 / 1.2
  times the white-noise prediction. A share of what the two site estimates do not have in common is
  the same in every plane (about 10 % of one plane's noise power in B1, 7 % in B2, 2 % in B3 at this
  level): photosite fixed pattern and row structure. No fusion of planes removes it. It bounds what
  any estimator can gain in the deepest shadows and belongs to the dark and flat calibration.
- Selecting estimators manufacture detail on flat ground that both site estimates share (the
  election 1.3 times its own noise in B1): the reason the ensemble gate exists, and a reminder that
  the `sites` split cannot see selection noise. The matched form does it four times less, and the
  engine's gate would take both to the plain mean there.

**Glints** (`python fusion/glints.py scarab fusion/results/scarab-raw-sites-step1.json`, 16 tiles of the green
scarab with 0.1-0.9 % of their area clipped near focus; medians over tiles, against the prototype election):

| Estimator | 99th percentile | 99.9th | maximum | median level |
| --- | --- | --- | --- | --- |
| energy-matched | 0.93 | 0.99 | 1.02 | 1.00 |
| depth-window matched | 1.02 | 1.14 | 1.17 | 0.93 |
| election law, exponent 1 | 0.89 | 0.88 | 0.89 | 1.22 |

- **Depth-held weights concentrate glints** (the beads of `fdepth`: peaks 14-17 % higher, body 7 %
  lower); **energy-read weights do not** (peaks within 2 %), because each coefficient follows its own
  focus. A lower exponent alone dims the glints and lifts the body's median by 22 %: haze.
- A width statistic does not separate glints from body (3.5 % of glint pixels and 4.8 % of body
  pixels lie above 1.5 times the median width): a glint is as narrow through focus as texture is.
  Glints are a different depth, not a different width. They need the glint layer's own mask.
- The prototype election digs holes around glints (2-9 % of pixels under zero without the hull
  clamp); dark-level comparisons against it are meaningless on glint tiles and are not quoted.

**Two layers** (`python fusion/glints.py bfly2 ... --kind edge --lag 18 --cap 16`; two butterfly tiles
where hair stands 15-19 planes off the surface behind it; found by a two-peak scan of the tile curves):

- Where the pooled through-focus energy is at least 1.3 times as wide as the tile's median (26-29 %
  of these tiles), the energy-matched estimate, at the election's band gains, keeps **0.74-0.77** of
  the election's fine detail (levels 0 + 1, rms), the depth-window form 0.82; outside those zones
  0.985-0.99 both. By eye the hairs in the zone are veiled. Dark level +1.6 % of the median as
  delivered, -1.7 % at matched gains.
- So a matched estimate **must** hand two-layer neighbourhoods back to a selector, and the width
  statistic finds them. Sloped hair does the same thing on a small scale: pooling energy along a
  hair that runs through depth widens its weights (crop `bfly-eng-t58-strip.png`: tips of hairs over
  the ground are fatter in both matched forms). The reference for the width must be the stack's
  median, not the tile's (a tile that is all hair hides itself).
- NOT MEASURED: the checked estimate on enough two-layer area to quote a number; layers closer than
  the width resolves (4-8 planes).

### 3.7 What plane density buys (MEASURED)

`python fusion/decim.py <step-1 run> <other runs>` puts every estimator of every run on one scale: its
noise, ring by ring, at the delivered spectrum of the election at the full density, over that
election's noise. How it can be fooled: decimated runs pool their phases, so tiles count twice or
more; the reference is the prototype election (no ensemble gate, no hull); sums are in contrast
units, so darker tiles weigh more.

**The butterfly at f/8, decimated** (step 8 units = 0.35-0.43 of the fine bands' coherent width;
`run.py raw bfly ... --step 2 | 4`, 48 tiles, `sites` split):

| Step | election | election law, exponent 1 | energy-matched | depth-window matched | matched, ring widths |
| --- | --- | --- | --- | --- | --- |
| 8 units (every plane) | 1 / 1 / 1 | 0.80 / 0.89 / 0.71 | 0.52 / 0.58 / 0.48 | 0.51 / 0.53 / 0.50 | 0.49 / 0.55 / 0.46 |
| 16 units | 1.36 / 1.53 / 1.78 | 0.98 / 1.24 / 1.22 | 0.81 / 1.06 / 1.04 | 0.87 / 1.02 / 1.13 | 0.79 / 1.05 / 1.00 |
| 32 units | 1.97 / 2.34 / 2.96 | 1.44 / 2.06 / 2.37 | 1.40 / 2.07 / 2.30 | 1.59 / 2.10 / 2.52 | 1.41 / 2.15 / 2.34 |

**The dense stack of the scarab head at f/8** (tonight: 121 planes, 56140..56860, step 6, 1 s, ISO
100, four chunks; `python fusion/rawstack.py all "<the four folders>" dense8`, then `python fusion/run.py
raw dense8 fusion/results/dense8c-sites-stepN.json --chain --lag 28 --cap 24 --em-smooth 3 --tiles
0,1,2,3,4,5,6,7,8,9,10,12,13,15 --step N`; plane flux wander 1.6 % rms, 4.7 % max, normalised). 14
tiles of the flatter cuticle, 259-620 DN. At this magnification the optics pass nothing above 0.40
cy/px (the election's signal over noise falls from 4500 at 0.19 to 130 at 0.29 and 33 at 0.33
cy/px), so the bands used here are 0.06-0.15 / 0.15-0.23 / 0.23-0.30 cy/px (`DECIM_BANDS`).
Coherent widths: 11.1 planes at 0.09 cy/px, 7.1-7.5 planes at 0.19-0.25 (43-67 units): **step 6 is
0.09-0.14 of the coherent width, three to four times denser than today's captures**; every fourth
plane (24 units) is about today's density.

| Step, `sites` split | election (prototype) | election law, exponent 1 on the fine levels | energy-matched | depth-window matched (raw per-pixel depth) | matched, ring widths, tile depth | one plane |
| --- | --- | --- | --- | --- | --- | --- |
| 6 units (every plane) | 1 / 1 / 1 | 0.49 / 0.45 / 0.46 | 0.52 / 0.54 / 0.59 | 0.64 / 0.76 / 0.90 | 0.51 / 0.45 / 0.43 | 5.5 / 5.1 / 4.9 |
| 12 units | 1.51 / 1.74 / 1.85 | 0.71 / 0.80 / 0.85 | 0.75 / 0.96 / 1.12 | 0.94 / 1.34 / 1.67 | 0.75 / 0.82 / 0.84 | 5.4 / 4.8 / 4.5 |
| 24 units | 2.39 / 2.91 / 3.23 | 1.14 / 1.43 / 1.58 | 1.21 / 1.68 / 2.02 | 1.52 / 2.37 / 3.05 | 1.22 / 1.49 / 1.57 | 5.5 / 5.4 / 5.8 |
| 48 units | 3.66 / 4.61 / 5.28 | 2.00 / 2.71 / 2.99 | 2.10 / 3.16 / 3.80 | 2.70 / 4.25 / 5.19 | 2.17 / 2.83 / 3.00 | 5.6 / 6.0 / 6.8 |

- **Planes are photons for both estimators.** Each halving of the step buys the election 1.5-1.85
  times in signal-to-noise power and the matched filter 1.5-1.95 times, from 48 units down to 6,
  with no sign of saturating. At step 6 the election is worth 5 single planes and the matched
  filter 11, against a bound of 13-20 (1.77 times the coherent widths).
- **The matched filter carries half the election's noise at every density**: 0.51 / 0.45 / 0.43 at 6
  units, 0.50 / 0.47 / 0.45 at 12, 0.51 / 0.51 / 0.49 at 24, 0.59 / 0.61 / 0.57 at 48. The election's
  loss is a constant factor of about two (DERIVED 2.13 for exponent 8 with noise-free weights), on
  this subject as on the butterfly (0.46-0.55 at step 8). **The matched estimate from every second
  plane is better than, or equal to, the election from every plane** (0.75 / 0.82 / 0.84 here, 0.81 /
  1.06 / 1.04 on the butterfly).
- **Which matched form wins depends on the texture.** On this weakly textured cuticle the window
  held at each tile's depth is best, the energy-read form 2-37 % behind it, and the window held at a
  raw per-pixel depth worst (0.64-0.90): a per-pixel maximum of a noisy energy curve puts the
  window on the wrong planes. On the butterfly's scales the three agree. A depth product therefore
  has to be a regularised surface with a stated uncertainty (5.2), not a per-pixel maximum.
- On this stack the election law at exponent 1 on the fine levels matches the matched filter
  (0.49 / 0.45 / 0.46). It is the matched exponent here by coincidence of widths (the weight band is
  1.47 times as wide through focus as the band it weighs, `q = 1.08`, 1.4), and with dozens of planes
  inside the window the weights' noise averages out. At today's density it gains less (0.71-0.89 on
  the butterfly) or nothing (the green scarab, 3.4).
- A first set of runs on this stack included a tile at ground level (5 DN) and was dominated by
  it, and the first decode of the quarter stack lost eleven planes when the machine ran out of
  memory; both were caught, the planes decoded again, and those results deleted.

**What the `sites` split calls noise on a four-shot stack is not all sensor noise.** The two green
samples of a pixel come from different shots of the group. On single planes of the 14 tiles the
difference of the two has, over the sensor's shot and read noise (0.41 DN per electron, 2.6 e-; the
root's later read noise, 3.3 e- rms at ISO 100, changes these by 1-3 %):

| Stack | \|f\| 0.05-0.15 | 0.15-0.20 | 0.20-0.25 | 0.25-0.30 | 0.30-0.35 | at (0.5, 0) | at (0, 0.5) | at (0.5, 0.5) cy/px |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 s (`dense-f8`, lamp wander 1.6 % rms) | 1.15-1.21 | 1.61 | 2.59 | 4.59 | 6.26 | 38 | 12 | 1.00 |
| 0.25 s (`dense-f8-quarter`, lamp wander 0.15 % rms) | 1.05 | 1.13 | 1.36 | 1.84 | 2.21 | 2.7 | 1.6 | 1.01 |

- A row- and column-alternating pattern (none on the diagonal) with skirts reaching down to 0.2
  cy/px. Scaling each of the four pixel-parity classes of each green to the tile's mean (`python
  fusion/mesh.py dense8 <run.json>`) removes the spikes at the half-sampling points (38 -> 11, 12 ->
  3.2: a flux difference of about 0.2 % between the shots of a group) and leaves the skirts as they
  were (4.59 -> 4.57 in 0.25-0.30 cy/px). **The part inside the bands is placement: the four shots
  of a group do not land a whole pixel apart.** Relative to the signal it is the same at both
  shutter times (3.6 and 5.3 units of the 1 s stack's sensor noise in 0.25-0.30 and 0.30-0.35 cy/px
  against 0.88 x 4.1 and 1.31 x 4.1 for the quarter stack), so it is geometry and does not grow with
  the exposure.
- This lane's raw route assembles the four shots on the nominal one-pixel grid and does not
  register them; the engine registers members (UNVERIFIED here how much of this it removes;
  measured since in 3.9). So: (a) in
  the upper bands the `sites` split measures member placement as well as photons, on every stack of
  3.4; the mismatch is independent from group to group, so averaging planes reduces it like noise
  and the comparisons between estimators stand; (b) in this route a 1 s plane of this subject is
  not photon-limited above 0.2 cy/px: a longer shutter cannot improve it there, more planes or
  better member registration can.

**The plane split on this stack** (even against odd planes, `--split planes`; halves at 12, 24 and
48 units). At 12 units the matched forms read 0.30 / 0.46 / 0.34 (tile depth), 0.36 / 0.56 / 0.44
(energy-read, and the same for exponent 1) and 0.39 / 0.71 / 0.62 (raw per-pixel depth) of the
election. At 24 and 48 units every estimator's figure grows three- to fourfold per doubling: the
halves are then compared across planes that this route places by a chain of registrations through
0.2-0.3 px of scale drift per plane, and that placement, not the fusion, is what the split
measures there. Not used for the density law.

**F1: the same positions at a quarter of the shutter** (`dense-f8-quarter`, 0.25 s, ISO 100, 121
planes, lamp wander 0.15 % rms; `fusion/results/dense8qf-*.json`; focus drifted 1.3-3.2 planes between
the stacks, depths fitted per stack). On the scale of the table above (`sites` split):

| Stack | election | election law, exponent 1 | energy-matched | matched, tile depth | one plane | capture time (root's journals) |
| --- | --- | --- | --- | --- | --- | --- |
| 0.25 s, every plane (6 units) | 3.14 / 2.15 / 1.38 | 1.37 / 1.00 / 0.66 | 1.35 / 1.06 / 0.72 | 1.38 / 1.05 / 0.67 | 20.0 / 12.9 / 8.4 | 121 x 4.8 s = 581 s |
| 1 s, every fourth plane (24 units): the same light | 2.39 / 2.91 / 3.23 | 1.14 / 1.43 / 1.58 | 1.21 / 1.68 / 2.02 | 1.22 / 1.49 / 1.57 | 5.5 / 5.4 / 5.8 | 31 x 7.13 s = 221 s |
| 1 s, every plane: four times the light | 1 / 1 / 1 | 0.49 / 0.45 / 0.46 | 0.52 / 0.54 / 0.59 | 0.51 / 0.45 / 0.43 | 5.5 / 5.1 / 4.9 | 121 x 7.13 s = 863 s |

- Where photons rule (0.06-0.15 cy/px: one plane at a quarter of the shutter has 3.6 times the
  noise, 4.1 expected) **equal light gives the matched filter equal noise to within 13 %** (1.38
  against 1.22) and costs the election 31 % (3.14 against 2.39). Planes are photons; a little less so
  for the election, whose weights are noisier on quarter-exposed planes.
- In the upper bands the quarter-shutter stack is *better* at equal light (matched 0.67 against 1.57,
  election 1.38 against 3.23): what limits a 1 s plane there is member placement, which four times
  the planes average down and four times the exposure does not touch. In the plane split (weights
  and plane-to-plane placement included, with this route's chained placement) it is four to six
  times better (matched 0.69 / 1.24 / 0.97 against 3.9 / 6.8 / 4.3 for the 1 s halves at 48 units).
- Against the 1 s stack with every plane (four times the light for 1.5 times the time) the quarter
  stack has 2.7 / 2.3 / 1.6 times the matched filter's noise.
- How it can be fooled: two stacks taken 50 minutes apart (the lamp ten times steadier in the
  second); the `sites` split; a raw route without member registration; 14 tiles of one subject.

### 3.8 What could not be settled

- **The estimator in the engine's own geometry.** Every prototype fuses the full-resolution green of
  a 384 px crop on a plain Laplacian pyramid. The engine fuses twelve site planes at half
  resolution with one luma weight map. The lifted planes' exponents and widths in 5.2 are DERIVED,
  not measured. The first build step (F-A behind its switch) is the measurement.
- **Why the engine's fold is noisier than its emulation** (0.59 / 0.74 / 0.87 on identical planes).
- **Red and blue.** Everything here is green. Red's focus lies 33-37 units from green's (colour-
  focus lane), more than the fine bands' coherent width: a matched window per colour needs its own
  centre (5.2 says how the depth product and CF1 supply it). No red or blue matched estimate was
  measured.
- **Two layers at scale**: two tiles, layers 15-19 planes apart. Layers closer than about twice the
  coherent width (4-8 planes), occluding layers, and the share of a whole subject that the width
  check hands back to the election are not measured.
- **With the restoration**: whether the Detail budget then picks a sharper target (criterion 10) was
  not run: it needs the estimator inside the engine.
- **Time and memory** of either stage: nothing was built.
- **The scarab**: 18 tiles, law fit poor (7.7 % rms), the energy-read form weaker there (0.73 in B3)
  than the depth window (0.59). Whether a darker, glossier subject keeps half the gain in the
  engine is open.
- **Half-stack bias**: every plane-split number compares estimators at twice the shipping step.
- **The `sites` split is not sensor noise alone**: above 0.2 cy/px it also holds the misplacement
  of the four shots of a group, which this lane's raw route does not register (3.7). How much of
  the fine-band noise of an engine master is that, and how much photons, was not measured here;
  3.9 measures it on still series.
- **Pooling.** Every table is a ratio of sums over tiles in contrast units, so a tile weighs by its
  relative noise: the darkest butterfly tile (20 DN against a median of 229) holds 14 % of a shot-
  noise sum, the darkest scarab tile 20 %. No per-tile ratios were kept, so medians over tiles
  cannot be given. One tile at ground level (5 DN) got into the first runs on the dense stack and
  dominated them; those runs were discarded and repeated without it (3.7).

### 3.9 Member placement in the engine (MEASURED; `fusion/member.py`, `memberraw.py`, `member_wrap.py`)

Added 2026-12-10 05:45 at the root's request, to close what 3.7 left UNVERIFIED: how much of the
fine-band error of an **engine** plane is the placement of the four shots, by shutter time, and so
whether a long shutter is photon-limited in the engine above 0.2 cy/px.

**Data** (capture corpus, read only; one focus position 56500, f/8, a still scene): `stillB-800-0.4`,
`stillB-320-1`, `stillB-100-3.2` (6 four-shot groups each, about 02:31) and `stillD-100-3.2` (30
groups, 04:41-04:49; groups 0-9 furnace off, 10-19 furnace running; 20-29 not rendered).

**Method.** Each group is rendered as its own plane by the engine (`strehl.exe` 3fa3a84c3, GPU fold,
`STREHL_FRAME_PARITY=k-k`, `STREHL_OPTICAL_RESTORE=off`, `STREHL_HIGHLIGHT_PLAN_JOURNAL=off`, private
cache and map, `--master`, `render.lock` held; 5-10 s a render). 384 px crops of the master
(BT.709 linear, before tone) are kept on 14 in-focus textured tiles and 36 flat or defocused tiles of
matched level (0.04-0.29 of white; `results/member-tiles.json`). For a pair of planes of one series
the reading is the ring power of their difference on the textured tiles over the power the **same
pair** shows on the flat tiles at the tile's level (a fit `a L + b` per pair with the pair's noise
spectrum). 1.00 means the two planes differ by sensor noise alone. "As placed" takes the planes as
the engine's alignment left them; "registered" first removes one gain and one rigid sub-pixel shift
per tile and pair, which takes out placement between planes. Green of the master; red agrees for
gate-passed pairs (1.11 / 1.11 / 1.70 / 2.18 / 2.02, furnace-off segment). 73 single-plane renders
in all (the brief said about 60; the two arms on `stillD` took the last 20).

```
python fusion/member.py full sB32 <capture>;  python fusion/member.py tiles sB32
python fusion/member.py render <series> <capture> def [--twice0] [--groups=N --first=K]
python fusion/member.py render <series> <capture> measured STREHL_PIXEL_SHIFT_ASSEMBLY=measured
python fusion/member.py render <series> <capture> resoff STREHL_PIXEL_SHIFT_RESIDUAL=off
python fusion/member.py score  <series> <arm> --iso=N [--groups=10 --first=K --label=-off|-on]
python fusion/member.py planes <series> <arm> --iso=N [...]     # per plane: built how, noise, transfer
python fusion/member.py plant sB32 def                          # the placebos
python fusion/memberraw.py <capture> <group> ...                # member positions from the RAWs alone
python fusion/member_wrap.py arms | same | verdicts | attribute
```

**Flat control first.** Half of the flat tiles predict the other half within 0.99-1.03 in every band
and series (green; red 1.03-1.13). Against the sensor model the control does **not** read 1: a pair
of gate-assembled planes shows 0.76-0.79 of the two-sample green model (gain 0.00405 DN/e- per ISO
unit) over 0.15-0.45 cy/px, because the master's green is a matrix mix after white balance and the
pipeline's noise is not white (power in 0.15-0.35 over power at 0.44-0.50 is 1.7-2.0 on pure
noise). So "sensor noise" below is the pipeline's noise transfer **calibrated on the flat tiles of
the same renders**, per pair; nothing is scaled by the model.

**Placebos** (`member.py plant`). The same group rendered twice: largest difference exactly 0. A
0.25 px shift planted on one plane after the engine: measured over predicted 0.998-1.001 in every
band, and registration leaves 0.0016 of it. A 0.25 px shift of one member emulated on the crops
(the sites whose second green sample comes from it): 0.0626-0.0669 of the plane-shift power in the
bands to 0.35 cy/px (1/16 predicted: the plane moves by a quarter of the member's shift), all but
0.0004-0.006 removed by registration, and 146 times the plane-shift power at the diagonal
half-sampling point. So a displaced member is a small plane shift plus a checkerboard image, and
this instrument sees both. A plant on the RAW before the engine was not made.

**What the gate did** (the engine's log, per group; `results/member-logs/`).

| Series | Shutter | Gate-assembled | Refused, rebuilt from measured positions (members used) | Refused, folded as member 1 alone |
| --- | --- | --- | --- | --- |
| stillB | 0.4 s ISO 800 | 0 of 6 | 0 | 6 (4 "whole-photosite slip", 2 "offsets unmeasurable") |
| stillB | 1 s ISO 320 | 1 of 6 | 2 (2 and 3 of 4) | 3 |
| stillB | 3.2 s ISO 100 | 1 of 6 | 3 (2 of 4 each) | 2 |
| stillD, furnace off | 3.2 s ISO 100 | 6 of 10 | 4 (4 of 4; 2 slips, 2 witness pairs 0.25-0.31 photosite off) | 0 |
| stillD, furnace on | 3.2 s ISO 100 | 9 of 10 | 1 (4 of 4; witness 0.20 photosite off) | 0 |

**The table asked for.** Difference power over the same pairs' sensor noise, green, by ring
0.05-0.15 / 0.15-0.20 / 0.20-0.25 / 0.25-0.30 / 0.30-0.35 cy/px (pairs in brackets, 14 tiles each).

| Shutter, series | Pairs | As placed | Registered | Plane shift, px rms |
| --- | --- | --- | --- | --- |
| 3.2 s, stillD furnace on | both gate-assembled (36) | 1.37 / 2.02 / 2.69 / 2.64 / 2.04 | 1.22 / 1.32 / 1.67 / 1.91 / 1.72 | 0.048 |
| | one rebuilt (9) | 1.83 / 2.89 / 3.59 / 3.21 / 2.26 | 1.58 / 1.64 / 1.93 / 2.00 / 1.75 | 0.060 |
| 3.2 s, stillD furnace off | both gate-assembled (15) | 1.45 / 1.77 / 2.58 / 2.84 / 2.42 | 1.36 / 1.40 / 1.96 / 2.33 / 2.16 | 0.038 |
| | one rebuilt (24) | 2.40 / 4.10 / 6.01 / 5.30 / 3.52 | 2.15 / 3.45 / 5.16 / 4.68 / 3.25 | 0.047 |
| | both rebuilt (6) | 1.80 / 2.75 / 3.98 / 3.90 / 2.93 | 1.66 / 1.97 / 2.88 / 3.14 / 2.63 | 0.050 |
| 3.2 s, stillB | the one assembled group with a refused one (5) | 3.34 / 5.74 / 8.28 / 7.19 / 4.43 | 2.33 / 3.81 / 6.20 / 6.07 / 4.16 | 0.108 |
| | both refused (10) | 1.72 / 3.38 / 5.26 / 5.12 / 4.01 | 1.48 / 2.36 / 3.69 / 3.97 / 3.59 | 0.086 |
| 1 s, stillB | the one assembled group with a refused one (5) | 1.47 / 2.30 / 3.49 / 3.61 / 2.62 | 1.43 / 2.16 / 3.27 / 3.41 / 2.51 | 0.053 |
| | both refused (10) | 1.10 / 1.36 / 1.66 / 1.74 / 1.60 | 1.09 / 1.30 / 1.56 / 1.68 / 1.57 | 0.046 |
| 0.4 s, stillB | all member 1 alone (15) | 1.01 / 1.00 / 1.04 / 1.10 / 1.18 | 1.00 / 0.99 / 1.02 / 1.09 / 1.17 | 0.039 |

Signal over one plane's noise on these tiles: 1858 / 793 / 539 / 183 / 44 at 3.2 s, 252 / 121 / 92 /
35 / 8 at 1 s, 72 / 36 / 27 / 10 / 2 at 0.4 s. Single gate-assembled pairs at 3.2 s range 1.14-1.77 /
1.24-2.65 / 1.36-3.08 / 1.28-2.90 over 0.15-0.35 cy/px (registered).

What the table shows:

- **A 3.2 s plane is not photon-limited above 0.2 cy/px on textured, well-lit detail.** Two
  gate-assembled planes of a still scene differ by 1.7-2.3 times the sensor's noise power at
  0.20-0.35 cy/px after registration (2.0-2.8 as placed), 1.3-1.4 at 0.15-0.20, 1.2-1.4 below 0.15.
- **The excess does not depend on the time between the two groups**: neighbours 1.33 / 1.65 / 1.87
  / 1.65, three or more groups apart 1.38 / 1.75 / 1.97 / 1.77 (furnace-on segment, registered,
  0.15-0.35). It is not drift. The part registration removes is placement between planes (0.04-0.05
  px rms on these series).
- **It is a fixed share of the signal, not of the exposure.** In `stillB`, where the mix of refused
  groups is alike at both shutters, the excess over 1 is 3.1-3.8 times larger at 3.2 s than at 1 s
  (all pairs, registered: 1.69 / 2.74 / 4.38 / 4.56 / 3.76 against 1.18 / 1.53 / 2.03 / 2.16 / 1.84),
  and the sensor noise is 3.2 times smaller: the same absolute error at both. ARGUED from that:
  where the signal is weak (shadows, low-contrast texture) the plane stays photon-limited at any
  shutter; no dark textured tile was available to measure it.
- **The furnace did not worsen it**: the furnace-on segment reads lower than the furnace-off segment
  and had 1 refusal against 4. The off segment came first, so furnace and order are not separated.
- **Refused groups cost the most.** Per plane (`member.py planes`; noise from the flat tiles,
  transfer from the cross spectra, both against the best plane of the series): rebuilt from all
  four members, noise 1.02-1.19 and amplitude transfer 0.84-0.96 at 0.30-0.35 cy/px, so 1.04-1.75
  times the noise at equal sharpness (gate-assembled planes themselves 1.00-1.33); rebuilt from two
  or three members 1.5-2.4 times; member 1 alone 2.3-3.3 times (noise 2.0-2.1, transfer 0.83-0.86). A rebuilt plane's **red** sits 0.3-0.5 px from a
  gate-assembled plane's red (plane shift 0.47 px rms for mixed pairs against 0.09 for assembled
  pairs, both `stillB` 3.2 s and `stillD`); its green does not (0.05-0.11).
  **Correction (2026-12-11): the 0.47 px is this instrument's, not the rebuild's.** `member.py`
  renders each group alone (`STREHL_FRAME_PARITY=k-k`) and did not reuse a lateral-colour fit, so each
  one-group render fitted and applied its own red translation and scale from one plane. Under one
  shared correction a rebuilt and an assembled plane of `stillD` differ by **0.07 px** red less green
  (0.071 px rms, groups 0 and 2), and the same group assembled and rebuilt by 0.02 px. In a stack
  render one fit serves every plane. ([p4a.md](../frontier-impl-2026-12-10/p4a.md), "Step 6: the red
  of a rebuilt plane"; VERIFIED with a shared-fit control in
  [reviews/p4a.md](../frontier-impl-2026-12-10/reviews/p4a.md), question 4.)

**Is it member placement?** Not shown, and one test says no for gate-assembled groups.

- Members do sit off the grid. Registering the binned members of each group against member 1 from
  the RAWs (`memberraw.py`, good to about 0.1 photosite; spread over tiles 0.01-0.04): against the
  nominal sequence the members are off by 0.16-0.33 photosite rms in y and 0.09-0.15 in x (0.23 /
  0.16 / 0.31 in y at 0.4 / 1 / 3.2 s in `stillB`, 0.33 in `stillD`). Where the engine prints a
  member's sub-photosite position the two agree within 0.02-0.07 photosite (three members).
- Half-sampling points of gate-assembled pairs read 0.78-1.13: no checkerboard signature is left.
- A plane's share of the pair excess (pair excess = e_i + e_j, 0.20-0.30 cy/px; explains 45-48 % of
  the variance between pairs) does **not** follow how far its members sat from whole photosites:
  correlation 0.04 over the 15 gate-assembled groups of `stillD` (permutation p 0.91); 0.35 over
  all 20 (p 0.11), carried by the rebuilt groups.
- The planes' different band transfers explain 0.02-0.04 of the reading (furnace on, all pairs)
  and 0.15-0.38 (furnace off, all pairs); the rest is not a transfer difference.
- Arms on the same ten groups (`stillD` 10-19, all pairs, registered): default 1.30 / 1.38 / 1.72 /
  1.93 / 1.72; **every group assembled from measured positions**
  (`STREHL_PIXEL_SHIFT_ASSEMBLY=measured`) 1.41 / 1.87 / 2.54 / 2.42 / 1.91 (as placed 1.60 / 2.82 /
  3.87 / 3.34 / 2.30 against 1.47 / 2.19 / 2.87 / 2.75 / 2.08). On the same RAWs that assembly has
  the same flat-tile noise (0.99-1.01) and 0.97 of the in-focus power. So the measured assembly as
  built is **worse** than the gate's first-order compensation on groups the gate passes.
  `STREHL_PIXEL_SHIFT_RESIDUAL=off` is not an arm without compensation: the gate then refuses 9 of
  the 10 groups on the raw witness (0.20-0.69 photosite) and they are rebuilt, bit for bit as in
  `measured`; the one group still assembled sits 0.11 px from the others (pairs with it 3.31 / 4.89 / 5.65 / 4.35 / 2.87 as
  placed, 1.48 / 1.97 / 2.53 / 2.36 / 1.94 registered).

So the excess of gate-assembled pairs is real, independent from group to group and proportional to
the signal, but what it is made of is UNVERIFIED. Candidates not separated here: shear inside a
frame from the electronic shutter, blur during the exposure that differs between members, the
alignment resampler's transfer changing with the fractional shift, the second-order remainder of the
first-order compensation. It rises faster with frequency than a displacement would (excess over
signal 0.0004 / 0.0012 / 0.005 / 0.016 over 0.15-0.35 cy/px).

**The gate's refusals on this scene are mostly failed measurements, not slips.** At 0.4 s and 1 s the
gate refused 11 of 12 groups. The RAW-side registration finds the four CFA parities covered in 10 of
those 11, with every member within 0.25 photosite of a whole offset in 8. Example: 0.4 s group 1,
engine offsets `[(0, -1), (1, 0), (1, 0)]`, RAW side (0, -1), (1, -1), (1, 0), the nominal sequence
with residuals under 0.12. Five were "offsets unmeasurable (too little scene structure)". The scene
has a small in-focus area, so this may not carry to a product stack (the root counted 22 of 52
refused on tonight's); which side is right on the four disputed whole offsets is UNVERIFIED
(`results/member-raw-positions-*.txt`, `member_wrap.py verdicts`).

**What it means at equal capture time** (DERIVED from the gate-assembled pairs at 3.2 s, registered,
taking the same absolute error at 1 s, which is MEASURED only on the mixed `stillB` groups; a group
costs 15.8 s at 3.2 s and 7.13 s at 1 s). Information of the 3.2 s capture over the 1 s capture:
1.44 by light alone; 1.18-1.27 below 0.15 cy/px; 1.16-1.20 at 0.15-0.20; **0.88-1.05 at 0.20-0.35**
(0.82-0.94 if the planes are averaged as placed). Per plane, a 3.2 s plane keeps 0.43-0.51 of a 1 s
plane's error there instead of 0.31.

**How this can be fooled.** (1) Anything that differs between two renders of a still scene and is not
sensor noise reads as excess: lamp change (the gain per tile is fitted), focus creep (would grow
with separation; it does not), non-rigid motion inside a 384 px tile. (2) Glints: the textured tiles
have peaks about 5 times their level; a glint that moves between groups reads as excess. (3) The
flat tiles calibrate the noise at their level by a line in level; a noise transfer that depends on
texture (the rebuilt planes' robustness weights, the single-member demosaic of the 0.4 s planes)
is not seen by them, so readings for refused planes mix error with a different noise transfer.
(4) The 0.4 s row is not a floor for member placement: its planes are single members, its signal
over noise is 8 times lower, and in absolute terms its excess (0.02-0.17) is as large as the 3.2 s
planes'. (5) No pair of gate-assembled groups exists at 0.4 s or 1 s, so the shutter comparison for
gate-assembled planes rests on the scaling above. (6) 14 tiles of one subject at one focus position;
pooling as in 3.8. (7) The RAW-side positions bin 2 x 2 photosites; colour detail biases them by up
to about 0.1 photosite.

## 4. Answers to the directive's four hypotheses

1. **The matched filter and the fold.** CONFIRMED in form, corrected in size. The minimum-variance
   unbiased estimate of a band coefficient is `sum h y / sum h^2`; the stack's worth is
   `EW = sum h^2 = 1.064 x` the power FWHM in planes (DERIVED, 1.1): 8.6 / 5.1 / 4.1 planes on the
   butterfly at f/8, step 8; 7.5 / 4.5 / 3.0 on the scarab wide open, step 7 (MEASURED, 3.3). A soft
   power of exponent 8 with noise-free weights has 2.13 times the bound's noise (DERIVED); with the
   fold's own noisy weights 2.0 to 2.7 times (Monte Carlo, 1.4). **MEASURED: 2.0 to 2.3 times in
   B3 and B2 and 2.9 times in B1 against the engine's own fold on identical planes (3.5), 1.7 to 2.2
   times against its emulation on sensor noise alone (3.4).** What the fold computes per band on a
   four-shot stack is in 2.1: on the fine levels an election among about two planes at today's
   step (five at a step four times finer), with weights
   read from a coarser band's energy at exponent 8, the same weight for the four sites of a colour.
2. **A joint per-frequency estimator against fold + restoration.** The restoration leaves the
   signal-to-noise ratio of every ring where the fold put it (1.00 / 1.03 / 1.05 at matched delivered
   MTF, MEASURED, 3.5). A joint estimator's whole advantage is therefore the fusion's: about half
   the noise power at the same delivered spectrum. Weights per frequency ring buy nothing over
   weights per band (0.49 / 0.55 / 0.46 against 0.49 / 0.54 / 0.47, MEASURED): **there is no case for
   a frequency-domain fusion; a per-band matched fold followed by the existing restoration is the
   joint estimator** to within these numbers. The Wiener shrink itself is a rendering choice (it
   trades delivered MTF for noise and is nothing at matched MTF).
3. **Planes are photons.** CONFIRMED for both estimators, CORRECTED on the aperture. On the dense
   stack each halving of the step from 48 to 6 units buys the election 1.5-1.85 times and the
   matched filter 1.5-1.95 times in signal-to-noise power, and the matched filter keeps half the
   election's noise at every density (3.7). At equal light a quarter-shutter stack with every plane and a 1 s
   stack with every fourth give the matched filter the same noise within 13 % where photons rule
   (F1, 3.7). The aperture does not cancel at a fixed
   frequency (1.2).
4. **Why `STREHL_FUSION=depth` is off, and what a correct version does differently.** It was
   switched off for glint beads, haze on legs, a dark lift and its cost. REPRODUCED here in the
   prototype of its rule (one depth per pixel, a Gaussian window): amplitude 0.81 / 0.78 / 0.77 for
   its normalised form (its recorded 0.78-0.81), glint peaks up 14-17 %, two-layer detail down to
   0.82. Its noise gain is real (0.39-0.55 of the fold). A correct version (section 5): only the
   fine levels (no defocused light is averaged in, so no dark lift); the matched normaliser
   `sum t^2`; windows widened by the depth's stated uncertainty; a second layer where the stack
   holds one; glints left to the glint layer; the election wherever the model's width check fails;
   one pass on the device, or one pass plus a cheap depth preview.

## 5. Specification: matched fusion of the fine bands

Status: **proposal for the root's plan; nothing implemented, no source changed.** Evidence: sections
1 and 3 (Python prototypes on real four-shot stacks and on the engine's own plane renders). Labels
say where each number comes from.

### 5.1 The estimator

Scope: `--merge pyramid` on four-shot stacks with site lift (the shipping path). Only the **fine
levels** change: half-resolution pyramid levels 0 and 1 of every plane (`LL` and the lifted
`LH, HL, HH`), which hold everything from 0.06 cy/px of the full-resolution picture up. Coarser
levels, the base, the ensemble gate, the hull clamp, highlight fusion and the glint layer stay as
they are: averaging planes at coarse scales carries defocused light into dark areas (section 2),
and a defocused neighbour has no content in the fine levels.

On a fine level every plane of the stack is modelled, per coefficient, as one or two layers seen
through the band's through-focus transfer:

```text
L_k = t1_k S1 (+ t2_k S2) + noise,      t_j,k = transfer of plane k for a layer at depth z_j
one layer :  S = sum_k t1_k L_k / sum_k t1_k^2                         variance sigma^2 / sum t1^2
two layers:  [G11 G12; G12 G22] [S1; S2] = [A1; A2],  A_j = sum_k t_j,k L_k,  G_ij = sum_k t_i,k t_j,k
             delivered coefficient = S1 + S2
```

One layer is the matched filter of 1.1, the minimum-variance unbiased estimate. Two layers are its
least-squares extension: a hair's edge and the surface behind it, or a glint and the cuticle under
it, are both in the picture, each at its own focus, and a band coefficient of the in-focus picture
is their sum. An election keeps the stronger and drops the other; a one-layer average spanning both
halves each. MEASURED on the two butterfly tiles with hair 15-16 planes off the surface (3.6,
`fusion/twolayer_ls.py`): inside the two-layer zones the fine detail against the election is 0.80
for the energy-read one-layer estimate, 0.95-0.97 for a one-layer depth window, and **1.04 for the
two-layer solve**; outside 0.98-0.99 for all three.

The sum `S1 + S2` is right where the near layer is thinner than the band's kernel (a hair's edge
over texture) and wrong where it covers: there the picture must show the near layer alone. That
composition is the census lane's specification D1 ("the front layer first", `census.md` section 5),
which builds a matte `M` of the near layer. The two fit together: **the matched filter supplies the
two per-layer estimates, each at its own focus and each with a known variance; D1 composes them**,
`S_near + (1 - M) S_far` on the fine levels, and where D1 is off or has no matte the fold delivers
`S1 + S2`. D1 without a two-layer estimate has to take each layer from single frames (the
election's noise); the two-layer solve without D1 draws the far layer through a thick near one
(5.8, 4).

The weights `t` come from one of two sources. Both are specified; they share everything else.

**Source A, energy-read (no depth needed).** `t_k = (s_k / P)^q`: the frame's own pooled, noise-
corrected band energy `s_k` over the coefficient's peak energy `P`, with `q = 1/2` when the band
weighs itself (1.4). One layer only. In running sums:

```text
e_k = pool(L_k^2) (reduce twice, expand twice: ~2.5 level px, ~100 samples);  u = beta var (the model)
s_k = (e_k - u) / u where e_k > gate u, else 0;   w_k = s_k^q
N_p += w_k L_k,p (12 planes);  S2 += w_k^2;  S4 += w_k^4
P = sqrt(2) S4 / S2;   M_p = sqrt(P) N_p / S2;   n_eff = S2^2 / S4  (= sqrt(2) x the planes' worth)
```

**Source B, analytic from the depth product (5.2).** `t_j,k = g exp(-(k - z_j)^2 / 2 (s^2 + u_j^2))`,
`g = s / sqrt(s^2 + u_j^2)`, zero under 0.3: the band's coherent width `s` widened by the depth's own
uncertainty `u_j` (the expected transfer under that uncertainty). One or two layers per coefficient.
`A_j` are accumulated per plane; `G_ij` are sums of known numbers (accumulate them too, so that a
refused or demoted frame is simply absent).

Which to use where (the rule the fold applies per coefficient, `m` blending over smooth5):

1. Glint mask set (the glint layer's own mask): the election and the glint layer, as today, until
   the depth product carries the glint's focus as its second layer and criterion 4 of 5.6 passes.
2. Depth product confident (`u_1 <= 1 plane`): source B, two layers where `z_2` exists and
   `G11 G22 - G12^2 > 0.05 G11 G22`, else one layer.
3. No confident depth but energy admitted and `n_eff` within 1.3 times the level's median: source A.
4. Otherwise (wide `n_eff` without a second layer in the product, nothing admitted): the election,
   and through it the ensemble gate's plain mean on flat ground.

A level gain `c` (one number per level and plane group, the projection of the election's level on
the estimate's over confident, high-energy coefficients, held to 0.7-1.5) follows, as the
calibrated arm does it; with the optical restoration on, its measured blend transfer sees what is
left.

Stages: **F-A** is source A with rules 1, 3, 4 (no depth product; one pass). **F-B** adds the depth
product and rule 2. F-A is the cheap proof in the engine's geometry and the fallback inside F-B;
F-B is the design.

What this is not: `STREHL_FUSION=depth` and `calibrated` hold one surface per 8 px cell with no
uncertainty and no second layer, on every level of the pyramid (beads, haze, dark lift), in a
second fold or after a pre-pass on the CPU. A lower exponent in the present weight law is not it
either: MEASURED on sensor noise alone (3.4) exponents 1 and 2 reach 0.71-0.88 of the election's
noise on the butterfly and lose to it on the scarab, and they lift the body's median by 22 % on
glint tiles. Only on a stack three to four times denser than today's does exponent 1 on the fine
levels equal the matched filter (3.7), because it happens to be the matched exponent there and
dozens of planes average its weights' noise.

### 5.2 The depth product

What source B needs, per 8 px cell of the plane grid (the grid `STREHL_DEPTH_MAP` already uses), as
four small planes plus two flags:

| Field | Meaning | How | Accuracy needed |
| --- | --- | --- | --- |
| `z1` | focus plane of the strongest layer, fractional plane index | log-parabola through the pooled luma energy (levels 1 + 2) at its maximum and the two samples beside it | 1 plane rms: 0.5 / 1 / 2 planes cost 1.2 / 4.6 / 17 % of B3 amplitude at `s` 2.3 (DERIVED, `exp(-d^2 / 4 s^2)`) |
| `u1` | its uncertainty, planes | from the fit: `s_E / sqrt(2 x peak energy over noise x samples)`, floored by the scatter of `z1` against the 3 x 3 cells' median | to a factor 1.5 |
| `z2`, `u2` | a second layer | the largest energy at least `sep` planes from `z1`, a local maximum with a valley between, opened by one cell and dilated by two. One rule shared with the census lane's D1 (its pages 2 and 3: second maximum and its contrast, at least a quarter of the first, `sep` from the calibrated blur law). The prototype (`twolayer_ls.py`) used 6 planes, 0.15 and a valley under 0.6: rerun criterion 3 with D1's rule | as `z1` |
| `conf` | which rule of 5.1 applies | `u1 <= 1` and peak energy above 16 times the floor | - |
| glint | the layer is a glint | the glint layer's mask and its measured focus, written as `z2` | - |

**The product must be a regularised surface, not a per-pixel maximum.** MEASURED on the weakly
textured scarab head (3.7): a window held at the raw per-pixel maximum of the energy curve keeps
0.64 / 0.76 / 0.90 of the election's noise, the same window held at the tile's depth 0.51 / 0.45 /
0.43, the energy-read weights 0.52 / 0.54 / 0.59. So `z1` is fitted per cell with its `u1`, smoothed
over neighbours in proportion to `u1` (a weighted plane fit over 5 x 5 cells, edges kept where two
confident neighbours disagree by more than their uncertainties), and rule 3 of 5.1 takes over
wherever `u1` stays above a plane.

Cells with no confident peak take the weighted median of their neighbours with `u` grown by the
distance (the depth guide's fill); they are then rule 3 or 4 material unless the grown `u` is still
under a plane. The product is written beside the output (`.depth.tif` gains `u1`, `z2`, `u2`,
`conf` pages) because the colour-focus, placement and restoration work want the same thing. It is
**one product with the census lane's two-peak depth map** (D1): that lane needs which layer is in
front and its matte, this one needs fractional depths and their uncertainty; build it once.

Where it comes from, in order of preference:

1. **A depth preview pass** before the fold: every second plane, member 1 only, the green luma at
   half resolution through the stack's map, levels 0-2 energies per cell. Every second plane, not
   every eighth as the lateral-CA preview: the energy curve is 2.0-3.4 planes wide (amplitude
   width of the weight bands), so two-plane sampling keeps three samples inside it and the
   parabola holds; MEASURED at tile scale, the depth from every second plane differs from the full
   stack's by 0.10 planes rms on the butterfly and 0.35 on the dense stack, whose curves are three
   times wider (run logs). Cost ARGUED: 50 of 396 decodes and one plane instead
   of twelve through the gather, about a tenth of the fold; it can share its decodes with the CA
   preview. Cached with the stack's other measurements.
2. During capture (the desktop folds as frames arrive): the product of a cell is final 3 `s` after
   its peak has passed; source A serves until then and nothing is re-folded. Not a first step.

**Colour (the colour-focus lane's CF1).** Red focuses 33-37 lens units behind green at 56,600 on
this lens (that lane, MEASURED): 4 to 6 planes at today's steps, more than the coherent width of
the fine bands. A matched window centred on green's focus would therefore *miss* red's sharp
planes almost entirely, where the election merely takes red a little soft; the matched fold cannot
ship without the offset. The depth product serves it directly: with `D_c(x)` from CF2's fit (four
coefficients per colour) the window of colour `c` is `exp(-(k - z_j - D_c(x))^2 / 2 (s_c^2 + u_j^2))`
with that colour's own width `s_c` (10-20 % from green's, that lane). **Under source B no ring of
weight maps is needed**: the weights are functions of `k - z - D_c`, evaluated per element in `accum`
as CF1 evaluates `D_c`. CF1's amended form (red accumulated twice, at `D = 0` and at `D_R`, with a
pooled choice per 16 px cell) carries over as two `A1` sets for red with their own `G` sums: 4 more
units. Under source A the weights are data and CF1's ring is used unchanged: colour `c` reads the
energy weight of slot `k - D_c`, and its `S2`, `S4` are green's except at the stack's ends. At the
ends a window that runs off the stack has a small `G11`; cap the normaliser's gain at 2 (deliver the
colour attenuated rather than amplify noise) and ask the capture for the missing planes (5.9).

The coherent widths `s` per level and plane group, with the same pass: the lag products of preview
frames 2, 4, 6 planes apart on a few hundred 64 px tiles (the depth guide's measurement), fitted to
`EW(f) = C / (nu (1 - nu))` where the fit holds to 5 % (f/8: 1.4 % MEASURED) and taken per level where
it does not (wide open: 7.7 %). Exponents for source A on the lifted planes follow from `f_c` alone
(`q = (1/2) (nu_s (1 - nu_s) / (nu_w (1 - nu_w)))^2`, `f_s = 0.5 - f_w`, `f_w = 0.19 x 2^-l` cy/px: about
0.8 and 2 at levels 0 and 1 for `f_c` 0.67; DERIVED) and are forgiving: a factor 2 costs 6 % in noise
and 18 % in amplitude, which the level gain removes.

### 5.3 Fit to the streaming device fold

Read against `crates/strehl-gpu/src/fold.wgsl` (`level`, `accum`) and `Layout` in `lib.rs`.

| | today | F-A | F-B |
| --- | --- | --- | --- |
| Passes over the frames | 1 (+ CA preview of every 8th) | 1 (+ the same) | 1 + the depth preview of every 2nd plane (one member, luma) |
| From neighbouring frames | nothing | nothing | nothing (weights are functions of `k - z`) |
| Per frame, extra | - | pooled energy on 2 levels (luma), one weight and one multiply-add per plane, two moment sums | two exponentials per coefficient from the cell textures (bilinear), one or two multiply-adds per plane, three scalar sums |
| State per coefficient, levels 0-1 | 12 `num`, 12 `usum`, `den`, 4 ensemble | + 12 `N`, `S2`, `S4` per group: 16 units (+ CF1's ring of K weight maps) | + 12 `A1`, `G11`, `G22`, `G12` per colour: up to 21 units; + 4 for red's second candidate (CF1); + 12 `A2` only in tiles the product marks two-layer; F-A's 16 where rule 3 is kept |
| Memory at 61 MP (one unit = 75 MB on levels 0-1) | - | 1.2 GB per arena, 2.4 GB with the half-stack arena | 1.6-1.9 GB per arena + the two-layer tiles (11-24 % of lit pixels in hairy regions per the census lane: under 0.3 GB) (+ 1.2 GB if rule 3 is kept) |
| Collapse | - | level gain (two reductions), `n_eff` histogram | 2 x 2 solve per coefficient, level gain |

All DERIVED from the layout, none measured. The arena already spans two bindings and refuses a
third: the matched sums need their own arena. If the device cannot hold them, say so in the log and
fold as today; never drop the election's sums. Frame order does not matter in either stage (running
sums), so stacking during capture, `STREHL_FRAME_PARITY` and the restoration's two half-stack arenas
work unchanged, each arena with its own sums. CPU fold: the same sums in `fused_pooled_level` and
`add_frame_with_gain_impl`, in one expression order with the device (the weight's `exp` through the
portable math the fold already uses).

### 5.4 Depth edges, glints, model failure

- **Two layers** (hair over wing, leg over body): source B solves for both where the product has
  `z2`; where it has not, a wide `n_eff` sends the coefficient to the election. MEASURED: the width
  statistic marks 26-29 % of the two-layer tiles, the two-peak rule 4-8 % (8-14 % with its margin);
  detail inside as in 5.1. The census lane's count (11-24 % of lit pixels in hairy regions hold two
  sharp layers) says this is not an edge case on the owner's subjects.
- **Sloped hair**: pooling energy along a hair that runs through depth widens source A's weights
  (crop `bfly-eng-t58-strip.png`: fatter tips). The width check catches it only against the stack's
  median, not the tile's. Source B has the same failure at 8 px cells; it needs `u1` to grow there
  (scatter of `z1` against its neighbours), which falls back to rule 3 or 4.
- **Glints**: as narrow through focus as texture, at a different depth. Energy-read weights follow
  them (peaks within 2 % of the election's, MEASURED); a one-layer depth window makes beads (peaks
  14-17 % up). In F-B a glint is the second layer of its cell. Until that is shown, glints stay with
  the election and the glint layer (rule 1).
- **Weak evidence and flat ground**: the election's sums and the ensemble gate, as today. MEASURED
  (3.6): on flat ground a selecting estimator without the gate manufactures detail; linear ones do
  not.
- **Hull**: neither `M` nor `S1 + S2` is a convex combination; the hull clamp stays on.
- **Placement**: MEASURED as the engine places the butterfly, planes slide 0.01-0.04 px per plane
  inside a crop and the coherent widths are 3-5 % under their locally registered values: enough.
  A map that left 0.15 px rms over five planes would cost 13 % of B3 power (DERIVED) and shows as a
  narrow measured width.
- **Plane flux**: the lamp wanders 2 % rms between frames (root, tonight). A coherent sum of five
  planes with 2 % amplitude errors leaves an error of about `4e-4 / EW` of the signal power: half of
  B1's own noise floor on the butterfly (SNR 1300 per plane), nothing in B2 and B3 (DERIVED).
  Normalise each group's flux before the fold; the present election's patchwork wants that too.

### 5.5 Switches and arms

Default off until 5.6 passes; off costs nothing and changes no byte (rule 51).

| Switch | Values | Meaning |
| --- | --- | --- |
| `STREHL_FUSION` | adds `matched` | 5.1; refused on single-shot stacks (the weight band is the signal band there and 1.3's first row applies), with `--merge` other than `pyramid`, temporal energy, hard-max and the estimator backend, like the other fusion values |
| `STREHL_FUSION_SOURCE` | `energy` (F-A), `depth` (F-B), default `energy` until F-B passes | where the weights come from |
| `STREHL_FUSION_LEVELS` | `2` (default), `1`, `3` | fine levels given to the estimate |
| `STREHL_FUSION_POOL` | `2` (default: two reduces), `1`, `0` | source A's energy pooling; `0` is smooth5, the control |
| `STREHL_FUSION_LAYERS` | `2` (default), `1` | the two-layer solve |
| `STREHL_FUSION_CHECK` | `on` (default), `off` | the width check and the fallback to the election |
| `STREHL_FUSION_Q`, `STREHL_FUSION_GAIN` | `auto` / numbers; `level` / `off` | exponents and level gains; `8,8,8` with gain off must reproduce the election's bytes on the fine levels |
| `STREHL_DEPTH_PREVIEW` | `2` (every 2nd plane), `off` | the depth preview pass; `off` leaves F-A |

Arms of the acceptance run: A0 default; A1 F-A; A2 F-A, check off; A3 F-A, pooling off; A4 F-B;
A5 F-B with one layer; A6 `STREHL_FUSION=calibrated` (the existing two-fold depth-window arm) as
the yardstick; A7 the present law at `--pyramid-exponent 1 --pyramid-sharpen 1.0` (no new code:
MEASURED tonight in the engine, 3.5: 0.27 / 0.40 / 0.59 with the dark pixels up 9 %); **A8 the
present law with the exponent falling toward the fine levels** (8 down to level 2, 2 on level 1, 1
on level 0, plus the level gain), which needs one table and the gain and should be built first.

### 5.6 Acceptance

Instrument: `STREHL_FRAME_PARITY=even|odd` half-stacks of one build, fold only and with the
restoration, scored as in 3.1 (cross spectrum = signal, auto - cross = noise per ring, noise at
matched MTF); `fusion/enghalves.py` does it for any arm. Stacks: butterfly f/8
(`stack-1796648455445-2293`), green scarab f/5.6 (`stack-1796268703331-23913`), tonight's scarab
head, the close weevil. Flat-ground tiles first.

| # | Measure | Threshold | Prototype | Must fail on |
| --- | --- | --- | --- | --- |
| 1 | Noise at matched MTF, green, B2 and B3, at least 40 textured unclipped tiles, against A0 | at most 0.65 on every stack (0.6 for F-B) | 0.43 / 0.50 (energy) and 0.46 / 0.55 (depth window) against the engine's fold, butterfly half-stacks | A3 above 0.8 |
| 2 | Delivered signal per ring 0.06-0.40 cy/px against A0 | within 3 % | not tested in the engine's geometry | gain off |
| 3 | Fine detail (levels 0 + 1, rms) inside the two-layer zones of the two butterfly tiles of 3.6 and of the census lane's hair tiles, against A0 | at least 0.97 (F-A); at least 1.0 (F-B) | 0.80 unchecked energy; 1.04 two-layer solve | A2; A5 |
| 4 | Glint tiles: 99.9th percentile and maximum against A0; elytra crops by eye | within 3 %; no beads | 0.99 / 1.02 (energy) | A5 without the glint mask reads 1.1 or more |
| 5 | Dark level: mean of the pixels A0 puts under its 10th percentile, textured tiles | within 1 % of the tile median | +1.6 % as delivered, -1.7 % at matched gains (two tiles) | A7 (+9 % MEASURED); `STREHL_FUSION_LEVELS=4` |
| 6 | Ground tiles: mean and 99th percentile | A0's to four decimals of full scale | by construction | ensemble gate off |
| 7 | Wiring: `STREHL_FUSION_Q=8,8,8`, gain off, layers 1 | A0's bytes on the GPU and the CPU fold | - | any other exponent |
| 8 | Depth product against the full stack's (tile scale and 8 px cells) | `z1` within 1 plane rms on confident cells; `u1` covers the error at 2 sigma on 95 % | 0.10 planes at tile scale from every 2nd plane | every 8th plane |
| 9 | Time and memory (rule 51): both passes, GPU and CPU fold, a typical and an all-texture stack, same build switched off | off identical; on: stated, expected under 10 % (F-A) and under 25 % with the depth preview (F-B); VRAM peak stated | not measured | - |
| 10 | With the restoration at the same Detail budget | a sharper chosen target, or B3 noise down at least 30 % at the same target | not measured | - |

### 5.7 Cost against the present fold

F-A: one pass, no extra file read; 16 accumulator units on two levels (2.4 GB at 61 MP with the
half-stack arena); per frame two luma-only pooled-energy passes and one more multiply-add per plane
on those levels. F-B: the depth preview (ARGUED a tenth of the fold: 50 single-member decodes and a
one-plane gather) and 21 to 25 units plus the sparse second layer. Neither is measured. Against the arms
they replace: `calibrated` is two CPU folds (847 s against 341 s when measured), `depth` a pre-pass
and the CPU fold (270 s against 34 s).

### 5.8 What would falsify it

1. In the engine's own geometry (weights at the quad centre, lifted planes, pooled evidence) A1
   and A4 read above 0.8 of A0's noise at matched MTF. The prototypes fuse a full-resolution green;
   the lifted planes' exponents and widths are DERIVED.
2. A8 (the exponent lowered on the fine levels only, with the level gain) passes criteria 1 to 6.
   Then the fix is a table of constants, and neither source is needed. A7, the exponent lowered on
   every level, already passes criterion 1 in the engine (0.40 / 0.59, MEASURED, 3.5) and fails 5
   (dark pixels +9 %) and 2 (signal 0.34-0.59). Against A8 passing: on sensor noise alone a
   softened election gains 0.71-0.88 on the butterfly and nothing on the scarab (3.4), and it dims
   glints while lifting the body by 22 % (3.6). The half-stack instrument cannot see that
   difference, so criterion 1 must also be read on a `sites`-type split: fold the two green site
   planes of the lifted set as separate masters (a debug output of the fold, not a new estimator).
3. Two-layer and wide-`n_eff` zones cover more than about a fifth of typical subjects and F-B's
   product cannot resolve them (layers 2-6 planes apart): the gain is confined to plain surfaces.
   Count the zones on the four stacks before building F-B.
4. `S1 + S2` is wrong where the near layer occludes rather than adds (a thick leg): the solve then
   draws the far layer through the near one, and the census lane MEASURED that the present fold
   already follows the layer behind on 17-20 % of two-layer pixels. Test on the leg-over-body crops
   of the green scarab against the frame focused on the leg; the cure is D1's matte, the fallback
   the election inside the near layer's footprint.
5. The level gains are not constants of a level (they move with depth or field by more than 3 %):
   criterion 2 fails. So far per-ring weights buy nothing over per-band ones in noise (0.49 / 0.55 /
   0.46 against 0.49 / 0.54 / 0.47, MEASURED).
6. The dark areas where noise shows have fixed pattern, not random noise, as their floor: the mean
   of 16 ground planes keeps 2.6 / 2.0 / 1.2 times the noise `1/N` predicts (3.6). No fusion removes
   that; the dark and flat calibration must come first there.

### 5.9 What the capture should change

Facts used: a four-shot group costs `4 T + c`, `c` = 3.1-3.8 s from tonight's journals (root: 4.8 s a
group at 0.25 s, 7.13 s at 1 s, 15.8 s at 3.2 s; `exposure.md` section 3 has 4.0-4.7 s); read
noise 3.3 e- rms at ISO 100, 3.0 at 320, 1.3 at 800 (the root's corrected values; the 2.6 and
0.96 e- first written here were a quantised statistic and are withdrawn); the lamp wanders 2 % rms between frames and up
to 6 % between groups; the coherent width of the finest band is 2.3 planes of 8 units at f/8 (18
units) and 1.7 planes of 7 units wide open (12 units) (3.3).

1. **As far as photons go, what a stack is worth is its exposure per unit of depth**, `4 T / step`.
   MEASURED (3.7): each halving of the step buys 1.5-1.95 times in signal-to-noise power, for the
   election as for the matched filter, and at equal light a quarter-shutter stack with every plane
   equals a 1 s stack with every fourth within 13 % (matched; 31 % worse for the election). The
   fixed cost per group makes the shutter the cheaper way to buy photons. Share of the capture
   time spent collecting light, `4 T / (4 T + c)`:

   | Shutter | 0.25 s | 0.5 s | 1 s | 2 s | 3.2 s |
   | --- | --- | --- | --- | --- | --- |
   | Light-collecting share of the time (DERIVED from the journals' group times; 0.5 s and 2 s with `c` = 3.1 s) | 21 % | 39 % | 56 % | 72 % | 81 % |

   **But above 0.2 cy/px a 1 s plane of tonight's subject is not photon-limited in this lane's
   route**: the four shots of a group do not land a whole pixel apart, and that mismatch is 3.6 to
   5.3 times the sensor noise in 0.25-0.35 cy/px at 1 s (3.7). A longer shutter does not touch it;
   more planes average it. So, in order: (a) settle how much of the member mismatch the engine's
   member registration removes. The quickest test is the root's `dense-f8-long` (3.2 s, step 13)
   against `dense-f8` (1 s, step 6) in 0.2-0.35 cy/px: equal capture time, so if the long stack is
   not at least as good there, the mismatch is what limits. (b) If it remains, **buy fine detail
   with planes, not shutter**: at equal light the quarter-shutter stack beat the 1 s stack 2.3-fold
   in 0.23-0.30 cy/px, for 2.6 times the time. (c) If it is removed, expose each plane as long as
   the highlights and the stillness allow and only then add planes: four planes at a quarter of
   the shutter cost 2.7 times the time of one plane at the full shutter (4 x 4.8 s against 7.13 s).
2. **The step.** Under the election the step also sets how far the taken plane sits from focus:
   the worst case, half a step, costs `exp(-(step / 2 s)^2 / 2)` of the finest band's amplitude
   (DERIVED): 2 % at 0.43 `s` (today's 8 units at f/8), 9 % at 0.87 `s`, 19 % at 1.3 `s`. The
   election's zones stay in the picture (glints, two layers the product cannot resolve, weak
   evidence), so keep **step at or under 0.45 of the finest band's coherent width**: 8 units at f/8,
   5-6 at f/5.6 (today's 7 is 0.6: the wide-open stacks are the ones stepped too coarsely, not the
   f/8 ones). The width comes from the stack itself (5.2) and belongs in the calibration page's
   focus-step advice, replacing a depth-of-field formula.
3. **What matched fusion returns at today's capture**: half the noise power at the same delivered
   sharpness (3.4, 3.5), which is one stop of exposure for nothing. It can be banked as quality at
   the same capture, or as time: MEASURED (3.7) the matched estimate from every second plane equals
   the election from every plane (0.81 / 1.06 / 1.04 on the butterfly, 0.75 / 0.82 / 0.84 on the dense
   stack), that is half the groups. The first is the
   recommendation; rule 2 argues against the second.
4. **ISO stays at 100.** At the butterfly's median (229 DN) the read noise is about 2 % of the
   variance (DERIVED from the sensor lane's gain, 0.40 DN per electron; not measured here). It reaches a third only in
   ground-dark areas (9 DN), and there the plane-to-plane fixed pattern is the floor first (3.6).
   ISO 800's 1.3 e- would buy nothing visible and costs three stops of headroom.
5. **Normalise the lamp.** Record each group's flux (the mean of an unclipped, in-range region, or
   the frame mean detrended along the stack as `run.py` does) and scale the group before it is
   folded. A matched sum of five planes tolerates 2 % (5.4); the election's plane-to-plane patchwork
   shows it directly, and 6 % steps between groups are visible in flat tone.
6. **Aperture.** Not settled by this lane. The photon argument does not make the aperture cancel
   (1.2): at equal shutter the wider aperture holds more below about 0.19 cy/px and less above, and
   it needs a finer step (rule 2). The rig lanes' f/8 against f/5.6 comparison on detail stands on
   its own; `dense-f56` and `dense-f71` of tonight are there to repeat 3.7 at other apertures.
7. **Span.** Red focuses 33-37 units behind green (colour-focus lane). A matched window for red
   needs the planes around red's own focus, so the stack must run that far past the last surface
   that matters, plus one coherent width: about 55 units at f/8 beyond the far side (7 planes at
   step 8). The election's end rule only softens red there; the matched form would lose it.
8. Nothing else changes in the capture for F-A or F-B: no extra frames, no order constraint, no
   reference frames. The dark and flat calibration (fixed pattern common to the planes) is the
   lever for the shadows, ahead of any fusion.

### 5.10 Member assembly and the gate (after 3.9)

The residual is material: on well-lit texture a gate-assembled 3.2 s plane carries 1.7-2.3 times the
sensor's noise power at 0.20-0.35 cy/px, and a refused group up to 1.75 (four members placed),
1.5-2.4 (two or three) or 2.3-3.3 (member 1 alone) times an assembled plane's noise at equal
sharpness (3.9). 3.9 also changes what should be built: **making the present measured
assembly the rule is refuted as a fix** (it reads 1.87-2.54 where the gate's assembly reads
1.32-1.91, on the same groups), and the excess of gate-assembled planes is not tied to the members'
sub-photosite positions. So the order is: attribute first, then the two parts that are measured.

1. **Attribute the excess of gate-assembled pairs before building** (default-off arms, a still series
   such as `stillD`, the instrument of 3.9; each is a day or less):
   - the same groups folded as member 1 alone through the route the gate already has: if the pair
     excess stays, it is not member assembly at all;
   - the planes without the alignment resampler (a still series needs none): if it falls, it is the
     resampler's transfer changing with the fractional shift;
   - one shift per row band instead of one per tile in the registration: if it falls, it is shear
     from the electronic shutter, and a mechanical or first-curtain capture of the same series is
     the rig test;
   - a planted quarter-photosite shift of one member's RAW data before the engine (not made in 3.9),
     which calibrates what the compensation leaves at a known displacement.
2. **Measure member offsets where the structure is, jointly.** One fit per group of the three
   members' offsets against member 1, whole part and sub-photosite residual together, on the
   tiles of that group with the most in-focus green energy, weighted by gradient energy over noise,
   with its covariance. Prior: the camera's nominal sequence, with the measured scatter (0.16-0.33
   photosite rms in y, 0.09-0.15 in x). "Unmeasurable" then means the answer is the prior with the
   prior's uncertainty, not a group dropped to one member. Check: on `stillB` at 0.4 s and 1 s the
   refusals must fall from 11 of 12 to the 1 to 3 the RAW side finds.
3. **One assembly for every group, exact at the measured positions.** Each colour of a group is
   four interleaved lattices at known offsets (two per green site). Solve per frequency for the
   band-limited plane and its half-sampling images from the four members' spectra (a 4 x 4 system
   per colour; in the image domain a short filter bank per group, since the offsets hold to
   0.01-0.04 photosite across the frame). The present first-order compensation is its linearisation
   at small residuals and must be reproduced there. Its noise gain is the condition of that system:
   1 at the nominal offsets, growing as two members approach the same parity; it is the variance
   scale the fold already takes per plane. Red and blue come from the same solve, which removes
   the 0.3-0.5 px red offset of today's rebuilt planes.
4. **What the gate then does.** It no longer passes or refuses on 0.2 photosite. It (a) tests model
   failure: the members' residual against the reconstruction beyond noise (local motion, a focus
   slip, a wrong member), and demotes per tile, not per frame; (b) reports the noise gain, and
   falls back to the best-conditioned subset of members only where the gain passes a set limit
   (2 as a first value); (c) keeps "member 1 alone" for a group with no second usable member.
5. **Acceptance** (still series; off bit-identical; rule 51 timings before any default): pairs of
   assembled planes at 3.2 s read at most 1.2 in every band to 0.35 cy/px, registered (from
   1.3-2.3); a rebuilt plane within 1.2 times an assembled plane's noise at equal sharpness (from
   1.04-3.3) and its red within 0.1 px (from 0.47); flat-tile noise unchanged within 2 %; no group
   folded as member 1 alone when the RAW side finds the four parities covered. Falsifier: item 1
   shows the excess survives with one member, in which case items 3 and 4 still pay for the refused
   groups but not for the long shutter.
   (Correction, 2026-12-11: read "its red within 0.1 px" against 0.07 px, not 0.47; the 0.47 was the
   one-group renders' own lateral-colour fits, section 3.9's correction.)

**Until then, the capture rule of 5.9 item 1 holds only up to where a plane stops being
photon-limited.** At f/8 on lit texture that is about 1 s at ISO 320 (DERIVED reading 1.1-1.4 for
assembled planes): past it, at equal capture time, a longer shutter buys 1.2 times below 0.2 cy/px
and nothing at 0.20-0.35 (0.88-1.05). Shadows and low-contrast texture, where the error is a share
of a small signal, still gain with the shutter (ARGUED). Planes average this error like noise (it
is independent from group to group), so past about 1 s the time is better spent on a finer step.

## 6. Rig requests

| # | Request | State |
| --- | --- | --- |
| F1 | After `dense-f8` (56140..56860 step 6, 1 s), the same positions at a quarter of the shutter (`dense-f8-quarter`, 0.25 s, ISO 100): its every plane holds the exposure of the 1 s stack's every fourth | captured by the root about 03:40-03:55; analysed in 3.7 |
| F2 | Keep dense stacks at least 80 focus units beyond the nearest and farthest textured surface of interest, so tiles have whole through-focus windows | free; tonight's span holds a 150-300 px in-focus strip per plane and the pronotum is out of range |
| F3 (new, for the acceptance run) | One product stack of a hairy subject at the normal step with a second copy at twice the shutter and twice the step, same lamp: rule 1 against rule 2 on real two-layer areas | not asked tonight |

Also in `experiments/frontier-2026-12-10/pictures/requests.txt`. Lane mistake on record: at 01:51 I stopped
the census lane's `batch.py` orchestrator (PID 65884) because my process match was too wide; its
running render was untouched; notice left in `shared\NOTICE-census-batch-killed.txt`.
