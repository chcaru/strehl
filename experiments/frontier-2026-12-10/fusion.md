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
  the tiles are textured and unclipped. Crops: `C:\strehl-scratch\frontier\shared\fusion\bfly-eng-t*-strip.png`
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
