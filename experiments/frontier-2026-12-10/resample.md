# Frontier research 2026-12-10: the resample lane

Ledger row `frontier-resample-2026-12-10`. Scripts and result files: [resample/](resample/).
Nothing here is implemented in the engine; no source on `main` was edited; no commit was made by this
lane. Build used for the two renders: `strehl 0.1.0-alpha.6 (3fa3a84c3c2b)`,
`C:/strehl-scratch/frontier/bin/strehl.exe`.

**The question.** The banded Catmull-Rom gather costs 15-21 % of B3 amplitude on average and
modulates sharpness with the sub-pixel phase. Two rounds tried sharper 4-tap cubics and stopped. Is
there a way of moving samples onto the output lattice that keeps the detail uniformly, without
ringing at glints, and what exactly did the earlier rounds run into?

Bands throughout: B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.50 cycles per photosite, axis bins out.
Labels: MEASURED / VERIFIED / DERIVED / ARGUED / UNVERIFIED.

## Short answer

1. **One frame loses nothing at the gather; the frame as a whole does.** At a fixed sub-pixel phase
   the gather is one linear filter on signal and noise alike, so the signal-to-noise ratio at every
   frequency is the source frame's (DERIVED). But the phase drifts across the frame (period 147 px
   on the butterfly), so the filter differs from place to place, and no single later filter undoes
   it. What that costs depends on how many planes feed a coefficient:
   - **one plane:** a pattern of crisp, grainy patches and soft, quiet ones. On a real butterfly
     plane Catmull-Rom's B3 signal amplitude runs 1.00 at phase (0, 0) to 0.69 at (0.5, 0.5), B2
     1.00 to 0.95 (MEASURED, E1). Against a known scene it is an error: on the plant the B3 fidelity
     of Catmull-Rom's fold is 0.30-0.76 of an exact gather's and its B2 fidelity 0.48-0.92, across
     two subjects and two noise levels; cubic O-MOMS 0.96-1.05 and 1.01-1.03 (MEASURED, E5).
   - **several planes at unrelated phases:** the pattern averages into a uniform attenuation, which
     the restoration undoes at its noise price, plus a true loss of `|E H|^2 / E|H|^2`: 6-10 % of B3
     signal-to-noise power for Catmull-Rom, 1.6-3.4 % for O-MOMS (DERIVED).
2. **The shipped master is mostly in the second regime, with a fifth of the pattern left.** A lock-in
   on the default butterfly master finds the gather's pattern at the predicted origin, with the
   predicted sign flip at half phase: B3 power 14 % lower at phase (0.5, 0.5) than at (0, 0),
   beta = 0.22 [0.17, 0.27] of one plane's modulation; a wrong-plane placebo reads 0.02
   [-0.02, 0.06] (MEASURED, E3). It had not been measured in a single master before.
3. **What the earlier rounds ran into.** (i) Their score, tile-mean B3 at matched ground noise,
   averages over the pattern and cannot see it; what it can see of a kernel change is the few per
   cent of loss (a) and the kernel's side effects. (ii) The kernel they chose has large side
   effects: Keys a = -1 is first-order, over-boosts B2 by 7-11 % at half phase and errs in B1 by
   twice the noise power (MEASURED, E1, E4), and it notches glints even on unclipped data (271-936
   notches against 0, E2), so its guard had to cover every bright point and gave the gain back.
   (iii) The gate-floor probe stayed on Catmull-Rom, so those arms ran with another kernel's floor.
4. **A prefiltered cubic ends differently.** Cubic O-MOMS has the same four taps at the gather, is
   flat to 0.2 % in B1 and B2, keeps B3 at 0.93-1.00 across phase on real content, has no notch on
   unclipped glints and 0.5-0.6 of Catmull-Rom's error there; its only ringing is at clipped
   plateaus, and reverting to Catmull-Rom within 6 px of a pinned sample removes every notch on
   three glint fields while keeping 0.68-0.75 of Catmull-Rom's error (MEASURED, E2).
5. **Recommendation: cubic O-MOMS with a 25-tap separable prefilter on the assembled planes, the
   pin guard, and the gate-floor probe pulled through the same kernel.** Expected in the engine: the
   residual pattern down about fivefold, B2 flat, B3 before restoration up about 15 %, a few per cent
   of B3 at matched noise on detail-rich subjects and none on noise-limited ones, less error beside
   glints. The plant is the optimistic bound and the shipped master's beta the realistic one.
   Specification at the end.
6. Phase-aware gains on Catmull-Rom (measured no better than Catmull-Rom itself, E5), a finer working
   lattice and accumulation without interpolation are analysed below; each is dominated by item 5 at
   this stack geometry.

## What the earlier rounds ran into (read in full)

[fixes-2026-12-09/gather.md](../fixes-2026-12-09/gather.md) (round 1, stopped),
[fixes2-2026-12-09/gather.md](../fixes2-2026-12-09/gather.md) (round 2, stopped), the reviews' row 5
([review.md](../fixes-2026-12-09/review.md#row-5-gather-kernel)), `gather/phase.py`, `gather/kernels.py`.

| Finding of the rounds | Reading here |
| --- | --- |
| Catmull-Rom keeps 0.793 of B3 rms amplitude (uniform weight), 0.745 coherent; keys-1.0 0.901 / 0.865 | VERIFIED: `kern.py` reproduces both rows to three digits |
| Fold only, keys-1.0 raises subject B3 and ground noise by the same 1.33x | The theorem of the next section; not a finding about keys-1.0 |
| After restoration at matched noise: keys-1.0 +7.8 % B3 butterfly, -3.2 % scarab (round 1); with the glint rule +7.2 % and -3.7 % [-7.3, -0.7] (round 2) | A tile mean cannot see the pattern; a kernel change moves it only through loss (a) below (a few per cent where several planes mix, the butterfly's sign) and through side effects: the restoration re-fitted on a master whose B1/B2 the kernel had changed, and an election whose floor was measured with another kernel |
| Notches beside glints 36 -> 623 (butterfly), 751 -> 2254 (scarab); the hi/lo ratio rule brings them back to Catmull-Rom's count | Reproduced in kind (E2): keys-1.0 notches unclipped data too, so its guard has to cover every glint and gives the gain back there. A prefiltered kernel does not notch unclipped data |
| Phase origin "0.5 photosite, cause not isolated" | Isolated (DERIVED, then MEASURED in E3's scan): `phase.py` evaluates the phase at the block centre `x0 + BL/2 - 0.5`, a half-integer master coordinate; the gather's phase is defined at integer pixels, and half a pixel of master is 0.4966 of a source photosite. With phases taken at pixels the scan peaks at offset (0, 0) |
| Modulation "ARGUED to be what survives" | Round 1 did look at masters, but only at the ratio of two kernels' masters by phase (r 0.44-0.46). The modulation of one shipped master had not been measured; E3 does |
| The gate-floor probe, demosaiced frames and demoted planes kept Catmull-Rom | For the probe this is a defect of the arm: the floor is `gate x beta x var`, and beta in the finest band is 0.54 for Catmull-Rom against 0.69 for keys-1.0 (MEASURED, E4), so the arm ran with a floor 1.27x too low |
| Round 1's device shader never compiled (the GPU fell back to the CPU fold) | Timing claims of round 1 are void; pixels were the CPU's |
| "A scarab-safe sharpening gain belongs in the restoration target, not the gather" | Agreed for the mean. The restoration cannot fix what varies with position inside its tile |

## Theory: what precisely is lost

Write a frame's sample at the output position with sub-pixel phase `p` as an FIR on the source
lattice. With prefilter symbol `P(f)` and basis `phi`,

    H_p(f) = sum_t phi(t - p) exp(-2 pi i f (t - p)) / P(f)

and both the scene and the frame's noise pass `H_p`. So (DERIVED):

- **(c) Restoration's noise cost: none for one frame.** `|H_p|^2` multiplies signal power and noise
  power alike; the signal-to-noise ratio at each frequency is the source frame's. A restoration that
  undoes the mean loss raises signal and noise together. The frame is invertible at every phase
  except at its zero (Nyquist at p = 1/2).
- **(a) Coherence between frames at different phases.** If the fold draws a coefficient from several
  frames with weights that ignore phase, signal adds as `E[H_p]` and noise as `E[|H_p|^2]`; the
  signal-to-noise power kept is `|E H|^2 / E|H|^2`. In B3: Catmull-Rom 0.90 (uniform weight) to 0.94
  (f^-2 weight), cubic O-MOMS 0.966 to 0.984, quintic B-spline 0.979, septic 0.987 (`kern.py`, column
  "avg-eff"). This is the true loss of a mix. The emulations here elect 1.2-1.8 planes per finest
  coefficient, where it is worth 1-3 %; the shipped master's weak pattern (E3) says the engine draws
  on more planes, so there it is nearer its full 6-10 % of B3 power for Catmull-Rom.
- **(b) The modulation.** Where one frame supplies a coefficient, signal amplitude and noise grain
  both follow `|H_p|` across the frame: period 1 / (1 - a') px (147 px on the butterfly, a' = 0.993191
  recomputed from the map). The ratio is uniform, the appearance is not: soft, quiet patches at half
  phase beside crisp, grainy ones at phase 0, and a restoration tuned to the average over-sharpens
  one and under-sharpens the other. Against the scene it is a multiplicative error of relative power
  cov^2, i.e. cov^2 x SNR in units of the noise: small in B3 where the signal is a few times the
  noise, and just as large in B2, where a 2 % modulation meets a signal hundreds of times the noise.
- **The floor is not phase-resolved.** `gate x beta x var` uses one beta per frame. The gathered
  noise power in the finest band runs from 1.0 (phase 0) to 0.41 of the source's, so phase-0 patches
  sit 1.6x above a floor set by the frame mean and half-phase patches 0.75x below it: the election
  leans towards planes at phase 0 (MEASURED, E4: the band amplitude of the gather at the elected
  planes is 0.892 against 0.878 for all planes, and 0.875 under an exact gather's election).
- **Order.** Keys a = -1/2 and a = -1 are third- and first-order approximations; prefiltered cubic
  splines and O-MOMS are fourth-order. A first-order kernel errs in the low bands, where the signal
  is 10^2-10^3 times the noise.

`python resample/kern.py 0` (uniform band weight; the f^-2 column from `python resample/kern.py 1`),
2-D separable, 17 x 17 phases:

| Kernel | Gather taps | B1 amp | B2 amp (cov over phase) | B3 amp / coherent | B3 amp at (0,0), (.5,0), (.5,.5) | B3 cov | B3 avg-eff | B3 min, f^-2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Catmull-Rom (Keys -1/2) | 4 | 0.997 | 0.960 (0.020) | 0.793 / 0.745 | 1.000 0.791 0.556 | 0.139 | 0.901 | 0.651 |
| Keys -1 | 4 | 1.030 | 1.060 (0.026) | 0.901 / 0.865 | 1.000 0.908 0.783 | 0.061 | 0.947 | 0.893 |
| Lanczos-3 | 6 | 1.002 | 1.012 (0.006) | 0.897 / 0.868 | 1.000 0.898 0.778 | 0.062 | 0.956 | |
| Lanczos-4 | 8 | 0.998 | 0.998 (0.001) | 0.930 / 0.909 | 1.000 0.930 0.855 | 0.039 | 0.973 | |
| cubic B-spline + prefilter | 4 | 1.000 | 0.991 (0.004) | 0.875 / 0.849 | 1.000 0.878 0.741 | 0.074 | 0.959 | |
| cubic O-MOMS + prefilter | 4 | 1.000 | 1.000 (0.002) | 0.927 / 0.905 | 1.000 0.910 0.812 | 0.056 | 0.966 | 0.886 |
| quintic B-spline + prefilter | 6 | 1.000 | 0.999 (0.000) | 0.931 / 0.916 | 1.000 0.932 0.858 | 0.038 | 0.979 | 0.920 |
| septic B-spline + prefilter | 8 | 1.000 | 1.000 (0.000) | 0.955 / 0.944 | 1.000 0.955 0.908 | 0.024 | 0.987 | 0.954 |

On a hard unit step (not band-limited; the 1-D cardinal kernel): undershoot / overshoot / reach of
the 1 % and 0.1 % tails, in px: Catmull-Rom -0.074 / +0.061 / 1.3 / 1.5; Keys -1 -0.148 / +0.121 /
1.4 / 1.5; Lanczos-3 -0.118 / +0.110 / 2.2 / 2.4; cubic B-spline -0.108 / +0.099 / 2.3 / 4.3; O-MOMS
-0.124 / +0.110 / 3.1 / 5.2; quintic -0.126 / +0.118 / 3.3 / 6.2. Every sharp scheme rings 11-15 % on
a hard edge and the prefiltered ones reach further, which is why the guard is defined by distance to
a clipped sample and not by the four nearest taps.

## Instruments

| Script | What it measures | Control that makes it fail |
| --- | --- | --- |
| `kern.py` | Kernels, prefilters (Fourier division on a mirror-padded plane), separable gathers, the exact Fourier shift, an "exact" gather (4x Fourier upsample, then a septic spline); the DERIVED tables | reproduces round 1's two published rows |
| `prep.py` | Four-shot groups assembled to two independent full-resolution greens (`ga` from the G1 members, `gb` from G2), black removed, with the audit's `bands.assemble_greens`; restored RAWs deleted after decode | member residuals reported per group |
| `single.py` (E1) | One real plane resampled at 25 known phases by each kernel against the exact Fourier shift; T = Re<K a, E b> / Re<E a, E b> uses the other green as the reference, so noise does not enter | phase 0 must be the identity (T = 1.000 for all, passes); a planted shift (0.30, -0.20) must read back |
| `glint.py` (E2) | Real HDR glints (base fused with the short group), ringing by kernel and guard against a truth with no interpolator in it | Keys -1 must show the notches the fix rounds saw (it does); the first version's sinc truth failed its own check (below) |
| `master_phase.py` (E3) | Lock-in for the gather's phase pattern in one master | phase scan (sign flip at half phase), wrong-plane placebo |
| `fold.py` (E4) | 9 real planes at their real geometry, each gather, a fold emulation, against the same fold of exactly gathered planes | exact arm against itself = 1.000; shows how the two-green score is fooled |
| `plant.py` (E5) | The same with a known truth: real texture and real focus steps on a simulated coarser sensor, synthetic noise | exact arm; `election:` rows separate the election from the gather |

Inputs (read-only): butterfly `D:/StrehlCaptures/stack-1796648455445-2293` planes 55-63 (base 1 s,
tiers 0.1 s and 0.01 s); scarab `D:/StrehlCaptures/stack-1796268703331-23913` planes 137-145 (base
2.5 s, tier 1/30 s). ISO 100; noise model 0.404 DN/e, read 1.334 DN. Member residuals of the groups
used: butterfly plane 59 0.036 px rms, scarab plane 141 0.017 px.

How the instruments can be fooled, and what was done about it:

- **A sinc is not a truth at glints.** The first `glint.py` scored against the Fourier evaluation of
  the fused scene. A sinc rings as 1 / distance around glints 25-33x the pin, so every compact kernel
  "erred" by 0.8 rms and no kernel could be told from another. Replaced by a scene sampled twice as
  finely as a simulated sensor, whose half-photosite neighbours are real samples of the same scene.
  The same result rules out exact Fourier resampling as a gather.
- **The two-green score is biased under a selective fold.** The election is computed from the same
  noise that is scored, so selected noise is correlated between the two greens and reads as signal;
  and against an "exact" arm a softer kernel can score above 1 because attenuating the elected
  plane's noise evens out a fold that elected almost one plane (two planes, weights 0.9 / 0.1,
  transfers 0.5 / 1 give 1.17). E4 is therefore used for amplitudes and uniformity only; signal-to-
  noise claims come from the plant (E5).
- **The plant** uses a 2 x 2 binned scene, so its B3 is the real planes' 0.15-0.25 band: real texture
  and focus steps, but the spectrum's slope near the simulated Nyquist is the real B2-B3 slope moved
  down an octave, and noise is synthetic at a chosen level. It is a model of the fold (soft-power
  election with a noise gate), without site lift, pooled evidence, the ensemble gate or the hull
  clamp.
- **Planted-shift readback** in `single.py`: unwindowed phase correlation read (0.20, -0.09) for a
  planted (0.30, -0.20): the estimator, not the gather. Hann-windowed it reads (0.25, -0.15) for
  Catmull-Rom to (0.29, -0.19) for the quintic and septic; the residual shortfall grows with the
  kernel's attenuation of the fine detail the correlation uses. The control passes for position only
  to 0.05 px; the amplitude readings do not depend on it (T is measured against the exact shift at
  the planted phase).

## E1. One real plane, known phases

`python resample/single.py <group.npz> <y0> <x0> 768 <out.json>`; MEASURED.

Butterfly plane 59 base, tile origin (3840, 3584) in the assembled green, level 421 DN, one-green
signal-to-noise power B1 1883, B2 204, B3 9.0 (`results/single-bfly-p059.json`). Phase-0 identity:
T = 1.000 for every kernel. Measured T at (0.5, 0.5) equals the prediction from the tile's own
cross-spectrum for every kernel to three digits.

| Kernel | B3 amplitude at (0,.5) | (.5,0) | (.5,.5) | rms over phases | min | B2 at (.5,0) / (.5,.5) |
| --- | --- | --- | --- | --- | --- | --- |
| Catmull-Rom | 0.957 | 0.728 | 0.692 | 0.846 | 0.692 | 0.957 / 0.951 |
| Keys -1 | 1.053 | 0.899 | 0.945 | 0.976 | 0.899 | 1.073 / 1.110 |
| Lanczos-3 | 1.007 | 0.910 | 0.915 | 0.959 | 0.910 | 1.017 / 1.020 |
| cubic B-spline | 0.989 | 0.878 | 0.867 | 0.934 | 0.867 | |
| cubic O-MOMS | 0.997 | 0.928 | 0.925 | 0.970 | 0.925 | 0.998 / 0.998 |
| quintic B-spline | 0.999 | 0.955 | 0.954 | 0.977 | 0.954 | |
| septic B-spline | 1.001 | 0.979 | 0.980 | 0.990 | 0.979 | |

Catmull-Rom's B3 power at (0.5, 0.5) is 0.474 of phase 0's. The tile's fine detail is mostly
vertical, so a y shift costs far more than an x shift.

Scarab plane 141, tile origin (2688, 2432) (`results/single-scarab-p141.json`): the tile turned out
to be ground (level 69 DN, one-green signal-to-noise B1 0.6, B3 not above zero). It is kept as the
noise-like case, where the spectrum is flat to Nyquist: B3 amplitude at (0.5, 0.5) Catmull-Rom 0.443,
Keys -1 0.591, cubic B-spline 0.614, O-MOMS 0.692, quintic 0.757, septic 0.839; B2 at (0.5, 0.5)
Catmull-Rom 0.916, Keys -1 1.105, O-MOMS 0.994. On white content every kernel's modulation is deeper
(the uniform-weight column of the DERIVED table), and Catmull-Rom's grain is 0.20 of phase 0's power
at half phase. The scarab's in-focus B3 is carried by its glints (tiles with two-green B3 signal-to-
noise above 1: 148 of 888 on plane 141, 41 of them with under 0.3 % clipped samples); E2 covers them.

## E2. Ringing beside real glints

`python resample/glint.py scarab/p141-base-2.5.npz scarab/p141-highlight-0.0333.npz 2560 4608 --size 2048`;
MEASURED, `results/glint-scarab-p141.json`. Exposure ratio 80.6 (nominal 75), short group offset
(+0.02, -0.05) px. The fused scene peaks at 32.7x the pin. Simulated frame: 1023 px, 26 520 glint-core
samples at phase (0.5, 0.5), 299 746 ring samples scored (1-8 px from a core, truth below the pin and
at least 8 sigma), ring truth median 1528 DN, core median 23 240 DN. Three half-photosite phases
pooled. The engine's order is emulated: the clipped base and the unclipped companion are each
gathered, then blended per output sample by a hand-over ramp on the gathered base (0.5-0.75 of the
pin here). "Dark" = at or below that fraction of the truth.

| Kernel | Base path: dark <= 0.25 / <= 0.10 | Companion path: dark <= 0.25 / <= 0.10 / <= 0, rms rel. error | Fused: dark <= 0.25 / <= 0.10 / <= 0, bright >= 1.5, rms rel. error |
| --- | --- | --- | --- |
| Catmull-Rom | 0 / 0 | 0 / 0 / 0, 0.0371 | 0 / 0 / 0, 23, 0.0370 |
| Keys -1 | 644 / 283 | 936 / 423 / 276, 0.0812 | 871 / 384 / 232, 0, 0.0808 |
| Lanczos-3 | 124 / 41 | 12 / 2 / 1, 0.0342 | 92 / 32 / 18, 37, 0.0389 |
| cubic B-spline | 48 / 14 | 0 / 0 / 0, 0.0222 | 34 / 9 / 5, 23, 0.0302 |
| cubic O-MOMS | 102 / 41 | 0 / 0 / 0, 0.0187 | 58 / 29 / 13, 127, 0.0333 |
| quintic B-spline | 146 / 65 | 0 / 0 / 0, 0.0154 | 87 / 36 / 20, 247, 0.0381 |
| septic B-spline | 267 / 111 | 0 / 0 / 0, 0.0121 | 166 / 66 / 41, 577, 0.0485 |
| Keys -1 + pin guard | 16 / 11 | 936 / 423 / 276 | 195 / 85 / 51, 0, 0.0554 |
| cubic B-spline + pin guard | 0 / 0 | 0 / 0 / 0, 0.0222 | 0 / 0 / 0, 0, 0.0289 |
| **cubic O-MOMS + pin guard** | 0 / 0 | 0 / 0 / 0, 0.0187 | **0 / 0 / 0, 0, 0.0277** |
| quintic B-spline + pin guard | 0 / 0 | 0 / 0 / 0, 0.0154 | 0 / 0 / 0, 0, 0.0276 |
| any kernel + the fix-round ratio rule | 0 / 0 | 0 / 0 / 0, 0.036-0.040 | 0 / 0 / 0, 22-25, 0.036-0.040 |

Pin guard: Catmull-Rom wherever a pinned base sample lies within 4 source px, ramping to the kernel
at 6 px (it covered 24 % of this glint-rich patch). Ratio rule: the fix round's hi / lo ramp 2:8,
with the "hi" window widened to 5 px for prefiltered kernels; it covered 55-86 % of the patch, which
is why it returns Catmull-Rom's numbers.

Reading:

- On **unclipped** data (the companion path) the prefiltered splines have no notch at all and
  1.7-3x less error than Catmull-Rom next to glints 15-130x brighter than their surroundings. Sharp,
  accurate interpolation does not ring on sampled data; glints through this lens are sampled.
- Their notches come only from the **clipped base** (a plateau edge is not band-limited): 48-267 on
  the base path, growing with the order. The pin guard removes all of them, because it is defined by
  where the data stopped being the scene.
- Keys -1 notches on both paths (936 on unclipped data, 276 samples at or below zero): its error is
  the kernel's, not the data's. That is the reason this proposal ends differently from the stopped
  arm: the stopped arm needed a guard around every bright point, and the guard gave the gain back.
- With the guard, O-MOMS's fused error beside glints is 0.75 of Catmull-Rom's and it removes
  Catmull-Rom's 23 over-bright samples.
- **Repeated on two more fields** (same command form; `results/glint-scarab-p139.json`,
  `results/glint-bfly-p059.json`; fused path, dark <= 0.25 / bright >= 1.5 / rms relative error):

  | Field | Catmull-Rom | Keys -1 | O-MOMS, no guard | O-MOMS + pin guard | O-MOMS companion path alone |
  | --- | --- | --- | --- | --- | --- |
  | scarab plane 141 (above), scene to 33x pin | 0 / 23 / 0.0370 | 871 / 0 / 0.0808 | 58 / 127 / 0.0333 | 0 / 0 / 0.0277 | 0 dark, 0.0187 |
  | scarab plane 139, scene to 30x pin | 0 / 33 / 0.0364 | 819 / 3 / 0.0794 | 51 / 115 / 0.0330 | 0 / 4 / 0.0274 | 0 dark, 0.0186 |
  | butterfly plane 59 (1 s base, 0.01 s tier, ratio 103, origin (1536, 6144)), scene to 64x pin | 0 / 13 / 0.0266 | 271 / 0 / 0.0600 | 9 / 30 / 0.0228 | 0 / 0 / 0.0181 | 0 dark, 0.0129 |

  The guard covered 19-24 % of these glint-rich fields. Keys -1 with the same pin guard still leaves
  140-213 notches, all from its companion path.
- Limits: three fields, three phases each; the simulated sensor is 2x coarser than the real one (the
  real glints are sharper against their lattice than these by the lens's transfer between 0.26 and
  0.52 cycles per photosite, which the low-pass restores in kind but not in detail); the hand-over
  ramp is this script's, not the engine's weights. Visibility after tone mapping was not rendered:
  the claim rests on the counts (a sample at a quarter of its truth beside a glint is the notch the
  fix rounds showed in crops).

## E3. The pattern in a shipped master

`python resample/master_phase.py <in-focus warp map> <master.tiff> <result.depth.tif>`; MEASURED,
`results/master-phase-bfly-def.json`. Render: `python resample/render.py bfly-def
D:/StrehlCaptures/stack-1796648455445-2293 --master STREHL_HIGHLIGHT_PLAN_JOURNAL=off` (defaults
otherwise, GPU fold, private cache and map, render lock held), master sha256 `3b5c42fe...8a2b`.
Cover scale recomputed from the map with `cover_scale`'s bisection: 0.993191 (the log prints 0.9932),
period 146.9 px. 32 px blocks; 42 753 blocks have one in-focus plane in the depth map; the upper half
by B1 power (21 377) are regressed: log(B3 / B1 power) on the log of Catmull-Rom's predicted B3 power
transfer at the block's pixels in its in-focus plane.

| | beta | 95 % interval (bootstrap over 256 px super-blocks) |
| --- | --- | --- |
| B3, band weight f^-2 | +0.219 | [+0.174, +0.267] |
| B3, uniform band weight | +0.189 | [+0.151, +0.230] |
| B2, f^-2 (prediction's range is only 0.88-1.00) | +0.241 | [+0.019, +0.471] |
| wrong plane (k + 9) | +0.021 | [-0.022, +0.064] |

Phase scan, beta with (dy, dx) added to the predicted phases (rows dy = 0, 1/4, 1/2, 3/4):

    +0.219  +0.110  +0.005  +0.111
    +0.115  +0.010  -0.098  +0.004
    +0.002  -0.104  -0.212  -0.106
    +0.108  +0.000  -0.107  +0.001

B3 / B1 power by folded phase bin, relative to the bin at (0, 0) (rows phase y, columns phase x);
measured | one plane's prediction:

    1.000  0.981  0.918   |   1.000  0.852  0.728
    0.954  0.920  0.862   |   0.856  0.725  0.606
    0.919  0.903  0.858   |   0.728  0.604  0.486

Sensitivity to which blocks are kept (never on B3): B1 above its 0.9 quantile beta +0.147
[+0.071, +0.235]; B2 above the median +0.227 [+0.186, +0.273]; B2 above its 0.9 quantile +0.183
[+0.108, +0.253]; the wrong-plane placebo stays at 0.00-0.02 in each. Extreme bins 0.84-0.87.

Plane scan, beta with the placement of plane k + d instead of the depth map's k:

    d = -3 +0.009   -2 +0.093   -1 +0.170   0 +0.219   +1 +0.147   +2 +0.095   +3 +0.018

Reading: the pattern is there, at the predicted origin, with the predicted sign change at half phase
and nothing at quarter offsets or under a wrong plane. Its depth in the master is 14 % of B3 power
(7 % of amplitude) between the extreme bins, against 51 % for one plane: **about four fifths of one
plane's modulation is averaged out in the shipped master.** The plane scan says why. Neighbouring
planes have nearly the same phase map (adjacent placements differ by a median 0.08 / 0.24 master px
and 1e-4 in scale), so naming the plane wrong by one costs only a quarter of beta: the depth map's
uncertainty is not the dilution. Planes three apart are unrelated. So the master's fine detail at a
point is drawn from planes spread over several focus steps (mixed, or elected coefficient by
coefficient), each at its own phase. The same estimator on the plant's fold of nine planes, which
elects 1.2-1.8 planes per coefficient, reads 0.83-0.85 (E5): the engine mixes more than the emulation.
What a mix across phases turns the modulation into is loss (a) of the theory section: a uniform
attenuation by `E[H]` (which the restoration undoes at its noise price) and a signal-to-noise loss
of `|E H|^2 / E|H|^2`, 6-10 % of power in B3 for Catmull-Rom. To the eye the residual pattern is
hidden in ordinary texture: the two crops in `experiments/frontier-2026-12-10/pictures/resample/`
(`bfly-restored-phase0-x3600-y912-192px.png`, `...phase05-x4144-y1136-192px.png`, green, one
transform) are at predicted phase 0 and 0.5 but show different wing scales, so they are orientation
only, not a paired comparison.

The fold-only master (`STREHL_OPTICAL_RESTORE=off`) waited 25 minutes behind other lanes' renders
and was withdrawn; E3 is on the restored master only.

## E4. Nine real planes, folded

`python resample/fold.py C:/strehl-scratch/frontier/resample/bfly 55:63 59 3712 3456 --arms ...`;
MEASURED, `results/fold-bfly-c59.json`. Planes registered to plane 59 on the crop (scale differences
-7.2e-4 to +4.1e-4, shifts up to 1.5 px, fit rms 0.17-0.76 px), output lattice the centre plane's at
cover 0.9932, 896 px. Exact arm: n_eff in the finest band 1.20, 90 % of coefficients elected, B3
signal-to-noise power of one green of the fold 3.1.

Band noise power per unit input variance, finest pyramid band (the probe's beta): exact 0.888,
Catmull-Rom 0.543, Keys -1 0.689, cubic B-spline 0.645, O-MOMS 0.721, quintic 0.723, septic 0.763.

Under the exact arm's election (a linear comparison; amplitude A against the exact arm, per-block B3
amplitude ratio over the stronger half of 32 px blocks):

| Kernel | B1 A / error power | B2 A / error power | B3 A | B3 block ratio median [p10, p90], cov |
| --- | --- | --- | --- | --- |
| Catmull-Rom | 1.000 / 0.88 | 0.975 / 0.88 | 0.844 | 0.836 [0.727, 0.943], 0.106 |
| Keys -1 | 1.023 / 1.97 | 1.058 / 1.35 | 0.983 | 0.976 [0.868, 1.044], 0.078 |
| cubic B-spline | 1.000 / 0.86 | 0.996 / 0.91 | 0.938 | 0.930 [0.850, 0.987], 0.066 |
| cubic O-MOMS | 1.000 / 0.87 | 1.001 / 0.95 | 0.977 | 0.969 [0.905, 1.011], 0.056 |
| quintic B-spline | 1.000 / 0.86 | 1.000 / 0.95 | 0.983 | 0.975 [0.920, 1.010], 0.049 |
| septic B-spline | 1.000 / 0.87 | 1.000 / 0.96 | 0.995 | 0.989 [0.945, 1.015], 0.041 |

Error power is in units of the exact fold's noise in that band. Keys -1's error in B1 is twice the
noise: its gain there varies with phase by about 3 %, on a band whose signal is a thousand times the
noise. The prefiltered kernels leave B1 and B2 alone. After a fold of nine real planes Catmull-Rom's
local B3 amplitude still spans 0.73-0.94 of the exact gather's (p10-p90); O-MOMS's spans 0.905-1.01.
With each arm's own election the same ordering holds with wider spreads (Catmull-Rom 0.62-0.95,
O-MOMS 0.80-1.01), partly real (elections differ) and partly noise in the ratio.

Signal-to-noise columns of this script are not used (see "How the instruments can be fooled").

## E5. The same with a known truth

`python resample/plant.py <groups> <planes> <centre> <y0> <x0> --snr3 <S>`; MEASURED on a plant (real
texture, real focus steps and geometry, simulated 2x coarser sensor, synthetic noise; two noise
seeds, whose range is at most 0.007 in every Q below). A = amplitude against the truth; N = residual
power after removing A x truth; Q = signal-to-noise against the truth; N and Q relative to the exact-
gather arm, Q signal-weighted over 0.02-cycle rings. Q counts everything a single global filter
cannot remove, the position-dependent transfer included. "Block amplitude" is the B3 amplitude
against the truth per 32 px block (stronger half), "grain" the block-to-block spread (sd / mean) of
the B3 residual power.

**Butterfly planes 55-63, B3 signal-to-noise 18 in one frame** (the measured value for the mean of
two greens on plane 59's tile; `results/plant-bfly-c59.json`). Exact arm: 1.77 planes per
finest-band coefficient, 99 % elected, fold signal-to-noise B2 2493, B3 45.

| Arm | B2: A / N / Q | B3: A / N / Q | B3 block amplitude p10 / median / p90, cov | grain |
| --- | --- | --- | --- | --- |
| exact gather | 1.000 / 1.00 / 1.00 | 0.999 / 1.00 / 1.00 | 0.962 / 1.000 / 1.029, 0.037 | 0.98 |
| Catmull-Rom | 0.979 / 2.45 / 0.48 | 0.852 / 1.57 / 0.30 | 0.763 / 0.880 / 0.971, 0.090 | 2.39 |
| Keys -1 | 1.066 / 12.9 / 0.07 | 0.990 / 1.36 / 0.51 | 0.923 / 0.997 / 1.054, 0.055 | 2.27 |
| cubic B-spline | 0.996 / 0.99 / 1.02 | 0.944 / 0.92 / 0.86 | 0.895 / 0.952 / 0.997, 0.047 | 1.37 |
| cubic O-MOMS | 1.000 / 0.98 / 1.03 | 0.979 / 0.93 / 0.96 | 0.935 / 0.984 / 1.020, 0.041 | 1.13 |
| quintic B-spline | 1.000 / 0.96 / 1.03 | 0.985 / 0.87 / 1.04 | 0.945 / 0.986 / 1.018, 0.037 | 1.01 |
| O-MOMS with Catmull-Rom's floor | 1.000 / 0.96 / 1.04 | 0.979 / 0.92 / 0.98 | 0.934 / 0.983 / 1.020, 0.041 | 1.14 |
| Catmull-Rom + phase-resolved floor | 0.972 / 5.65 / 0.14 | 0.810 / 1.99 / 0.22 | 0.713 / 0.813 / 0.923, 0.112 | 3.04 |
| Catmull-Rom + phase gains + that floor | 1.098 / 14.1 / 0.07 | 0.939 / 2.63 / 0.22 | 0.822 / 0.952 / 1.038, 0.105 | 3.14 |
| Catmull-Rom + phase gains, own floor | 1.088 / 6.79 / 0.13 | 0.965 / 1.84 / 0.34 | 0.899 / 0.998 / 1.070, 0.071 | 2.32 |

**Scarab planes 137-145, origin (2304, 2816), B3 signal-to-noise 3 in one frame** (a noise-limited
level; `results/plant-scarab-c141-snr3.json`). Exact arm: 1.40 planes per coefficient, 71 % elected,
fold signal-to-noise B2 415, B3 8.1.

| Arm | B2: A / N / Q | B3: A / N / Q | B3 block amplitude p10 / median / p90, cov | grain |
| --- | --- | --- | --- | --- |
| exact gather | 1.005 / 1.00 / 1.00 | 1.007 / 1.00 / 1.00 | 0.956 / 1.010 / 1.063, 0.047 | 0.84 |
| Catmull-Rom | 0.986 / 1.30 / 0.78 | 0.889 / 0.87 / 0.71 | 0.774 / 0.882 / 0.986, 0.094 | 0.94 |
| Keys -1 | 1.055 / 3.24 / 0.26 | 1.005 / 0.94 / 0.88 | 0.944 / 1.007 / 1.071, 0.052 | 0.91 |
| Keys -1 with Catmull-Rom's floor | 1.054 / 3.26 / 0.26 | 1.004 / 0.97 / 0.85 | 0.946 / 1.007 / 1.070, 0.052 | 0.91 |
| cubic B-spline | 1.001 / 0.97 / 1.01 | 0.962 / 0.80 / 1.01 | 0.896 / 0.959 / 1.019, 0.054 | 0.92 |
| cubic O-MOMS | 1.005 / 0.98 / 1.01 | 0.992 / 0.87 / 1.03 | 0.932 / 0.991 / 1.048, 0.050 | 0.91 |
| O-MOMS with Catmull-Rom's floor | 1.005 / 1.01 / 0.99 | 0.991 / 0.90 / 0.99 | 0.931 / 0.991 / 1.046, 0.050 | 0.91 |
| quintic B-spline | 1.005 / 0.98 / 1.01 | 0.994 / 0.85 / 1.05 | 0.940 / 0.994 / 1.046, 0.047 | 0.91 |
| Catmull-Rom + phase-resolved floor | 0.971 / 4.29 / 0.19 | 0.843 / 1.38 / 0.37 | 0.715 / 0.833 / 0.950, 0.119 | 1.53 |
| Catmull-Rom + phase gains, own floor | 1.080 / 2.14 / 0.43 | 0.997 / 1.05 / 0.75 | 0.923 / 0.997 / 1.068, 0.060 | 0.92 |

**Butterfly planes again, B3 signal-to-noise 3 in one frame** (`results/plant-bfly-c59-snr3.json`).
Exact arm: 1.32 planes per coefficient, 90 % elected, fold signal-to-noise B2 322, B3 5.9.

| Arm | B2: A / N / Q | B3: A / N / Q | B3 block amplitude p10 / median / p90, cov | grain |
| --- | --- | --- | --- | --- |
| exact gather | 1.002 / 1.00 / 1.00 | 0.998 / 1.00 / 1.00 | 0.876 / 1.001 / 1.069, 0.109 | 0.98 |
| Catmull-Rom | 0.980 / 1.06 / 0.92 | 0.851 / 0.77 / 0.76 | 0.724 / 0.859 / 0.983, 0.138 | 1.25 |
| Keys -1 | 1.068 / 2.54 / 0.35 | 0.988 / 0.86 / 0.94 | 0.853 / 0.995 / 1.078, 0.118 | 1.19 |
| Keys -1 with Catmull-Rom's floor | 1.068 / 2.54 / 0.35 | 0.988 / 0.85 / 0.95 | 0.850 / 0.993 / 1.077, 0.118 | 1.20 |
| cubic B-spline | 0.997 / 0.93 / 1.04 | 0.942 / 0.77 / 1.04 | 0.830 / 0.944 / 1.024, 0.113 | 0.97 |
| cubic O-MOMS | 1.002 / 0.96 / 1.02 | 0.978 / 0.85 / 1.05 | 0.861 / 0.979 / 1.053, 0.112 | 0.97 |
| O-MOMS with Catmull-Rom's floor | 1.002 / 0.96 / 1.03 | 0.977 / 0.84 / 1.06 | 0.854 / 0.977 / 1.050, 0.114 | 0.97 |
| quintic B-spline | 1.001 / 0.96 / 1.02 | 0.983 / 0.84 / 1.07 | 0.862 / 0.984 / 1.052, 0.108 | 0.97 |
| Catmull-Rom + phase-resolved floor | 0.974 / 1.44 / 0.58 | 0.808 / 0.75 / 0.66 | 0.666 / 0.809 / 0.930, 0.156 | 1.92 |
| Catmull-Rom + phase gains, own floor | 1.090 / 1.75 / 0.56 | 0.963 / 0.92 / 0.82 | 0.831 / 0.982 / 1.092, 0.125 | 1.22 |

Seed range of Q in B3 at this level: up to 0.014.

Reading:

- **O-MOMS is indistinguishable from an exact gather in fidelity** (Q 0.96-1.05 in B2 and B3, both
  subjects, both noise levels); the cubic B-spline is close (0.86-1.04) and the quintic no better in
  any way that matters. Values above 1 are the kernels' lower noise transfer near Nyquist.
- **Catmull-Rom's fold is 0.30-0.76 of the exact gather's in B3 and 0.48-0.92 in B2.** The B2 figure
  is the surprise: a 2 % modulation of a band whose signal is hundreds of times its noise is an error
  comparable with the noise. Its local B3 amplitude spans 0.72-0.98 (p10-p90) where O-MOMS's spans
  0.86-1.05 and the exact gather's own spread is 0.88-1.07. At the higher signal level its grain is
  2.4x as uneven as the exact gather's (O-MOMS 1.15x).
- **Keys -1 is worse than Catmull-Rom below B3** (B2 Q 0.07-0.35): the first-order error. In B1 the
  plant's signal-to-noise is several times the real planes', so its B1 readings (N 6-48 for Keys -1)
  overstate the real ratio; on the real planes the same error measured 2.0 (E4).
- **The election is cleaner behind a flat kernel where the signal is strong.** Applying each arm's
  weights to the noise-free planes, the B3 residual against the ideal fold is 0.100 / 0.132 / 0.097 of
  the exact arm's noise for the exact, Catmull-Rom and O-MOMS elections on the butterfly at 18,
  0.082 / 0.102 / 0.081 on the scarab, and equal (0.072 / 0.070 / 0.069) on the butterfly at 3.
- **The floor mismatch of the stopped arms is small and not consistent:** a kernel run with
  Catmull-Rom's beta loses 2.6 % (Keys -1) and 3.4 % (O-MOMS) of B3 fidelity on the scarab plant and
  nothing on the butterfly at either level (differences inside the seed range).
- **Phase-aware compensation on Catmull-Rom fails.** A phase-resolved floor makes Catmull-Rom worse
  (Q 0.22-0.66): the frame-mean floor's lean towards phase-0 planes was helping, and removing it
  elects softer samples. Per-pixel band gains do level the B3 amplitude (median 0.98-1.00) but leave
  B2 at 0.13-0.56 and B3 at 0.34-0.82, because a pyramid band is not a frequency band and one gain
  cannot fit the slope inside it.
- **Lock-in calibration.** `master_phase.py`'s estimator on the plant's Catmull-Rom fold reads 0.83 /
  0.85 (butterfly at 18), 0.66 / 0.80 (butterfly at 3) and 0.63 / 0.72 (scarab) with a depth-map-like
  plane, 0.60-0.91 with the true elected mix. The shipped master's 0.22 is therefore a real dilution by the engine's fold, not an
  artefact of the estimator.
- Limits: a fold emulation; a scene an octave coarser than the real one; noise white and synthetic.
  The emulation elects 1.4-1.8 planes per coefficient and E3 says the engine mixes more, so the
  engine sits further towards the uniform-loss regime than these tables: they bound the benefit from
  above.

## The candidates

**1. Prefiltered splines (recommended: cubic O-MOMS).** Same 4 x 4 taps at the gather. The cost is a
prefilter per assembled plane and a guard ring. Measured above: flat B1/B2, B3 0.925-1.00 on real
butterfly content, no notch on unclipped glints, none with the pin guard. The cubic B-spline is the
conservative alternative (shorter ringing, B3 0.867-1.00); the quintic buys 0.03 of B3 minimum for
2.25x the gather taps and more plateau ringing.

**2. Phase-aware compensation on Catmull-Rom.** Since the phase of every pull is known, each plane's
fine bands can be divided by the kernel's band amplitude there (on the site-lift planes: g_LH =
1 / a(p_x), g_HL = 1 / a(p_y), g_HH their product, from a lookup table), the noise model scaled by
g^2 and the floor made phase-resolved. Measured on the plant it is worse than leaving Catmull-Rom
alone in B2 and no better in B3 (E5: B3 fidelity 0.22-0.66 with the phase-resolved floor, 0.34-0.82 with gains and the
ordinary floor, B2 0.13-0.56). A scalar per band cannot flatten the slope inside the
band (Catmull-Rom at p = 1/2 passes 0.78 at 0.30 cycles and 0.23 at 0.45), the gain depends on the
scene's spectrum, noise is amplified by up to 5x in power at (0.5, 0.5) exactly where the signal was
weakest, and the zero at Nyquist stays. A short FIR inverse per phase instead of a scalar is an
interpolator designed the long way round: O-MOMS is that filter, with the inverse applied once to the
frame instead of per pull. Dominated.

**3. A finer working lattice.** DERIVED: with the output sampled at R >= 1.5 per source photosite
the baseband holds none of the kernel's images, the transfer becomes the kernel's continuous
transform (Catmull-Rom about 0.5 at the source Nyquist, no zero), independent of phase, and one
global inverse restores it; sqrt(2) is probably enough (the first images land near the kernel's zero
at f = 1). It removes the modulation completely and is the only candidate that also helps the fold's
own bands. Cost: 2-2.25x the fold's pixels, memory and time on a 60 MP frame whose device buffers
are already near limits, and a new output size or a final decimation. `CoverMode::Crop` (exists,
off by default) only removes the coverage scale; planes still differ from the reference by 1e-4 to
5e-3 in scale and by fractions of a pixel in shift, so every phase still occurs. Not recommended
while candidate 1 gets most of the uniformity for a few per cent of time; it becomes interesting
together with any other reason to fold at a finer pitch.

**4. Accumulation without interpolation (kernel regression, Wronski et al. 2019).** ARGUED. The
method earns its resolution from several frames of the same sharp content at different sub-pixel
offsets. A focus stack has about 1.2 sharp planes per coefficient, and pixel shift has already put a
measured sample of every colour at every photosite; with one contributing frame a normalised
Gaussian splat is an interpolator with a worse transfer than Catmull-Rom (sigma 0.5 px keeps 0.45 at
0.40 cycles). It also does not combine with the pyramid for free: the election needs every plane's
bands on one lattice, so either the bands are computed on each frame's own lattice and the finest
band is splatted (the same resampling problem, moved), or the fold runs twice. No case for it at
n_eff 1.2; it would return with burst capture of one plane.

**5. Others.** Exact Fourier resampling: ruled out by E2's first version (a sinc rings across the
frame from glints 30x the pin). Lanczos-3: 6 taps, between the cubic B-spline and O-MOMS in B3, but
notches unclipped data (12) and over-boosts B2 by 2 %; no reason to prefer it. Keys -1: do not
re-propose.

## Why Keys -1 lost 3.7 % of B3 on the scarab at matched noise

Not reproduced, and not settled. On the plant Keys -1's B3 fidelity is above Catmull-Rom's at both
noise levels (0.88 against 0.71 at the noise-limited one, E5), so the loss did not come from the fold
of a sharper kernel as such. What is measured:

1. **The floor belonged to another kernel.** The probe kept Catmull-Rom, so the arm's floor was
   beta 0.543 where its own gather passes 0.689 (E4): 1.27x too low in the finest band. On the plant
   that alone costs Keys -1 2.6 % and O-MOMS 3.4 % of B3 fidelity on the scarab planes at a
   noise-limited level and nothing on the butterfly planes at either level: the right sign and the
   right subject, at most about a third of the size (3.7 % of amplitude at matched noise is about
   7 % of power).
2. **It changed B1 and B2.** B2 amplitude 1.07-1.11 at half phase (E1), an error of twice the noise
   power in B1 on real planes (E4), B2 fidelity 0.07-0.26 on the plant. The restoration re-fitted
   (round 1 records cutoff 0.616 against 0.632 and target 0.70 against 0.67 px) on a master whose
   mid bands the kernel had lifted unevenly; a softer target at matched noise is a lower B3. The size
   of this through the restoration is UNVERIFIED (no engine render of that arm was made here).
3. **The estimator.** Round 2's own bias bound on the scarab was N / 2S = 0.31; the interval
   [-7.3, -0.7] sits well inside it.

The proposed arm does not have mechanisms 1 and 2. Arm A4 below isolates mechanism 1 in the engine.

## Specification

Not implemented. Everything below is a proposal for a default-off arm.

### S1. The gather

Cubic O-MOMS (Blu, Thevenaz, Unser 2001) on prefiltered planes. With `f` the fraction of the source
position past its floor sample, taps at offsets -1, 0, 1, 2:

    w(-1) = phi(1 + f),  w(0) = phi(f),  w(1) = phi(1 - f),  w(2) = phi(2 - f)
    phi(x) = x^3 / 2 - x^2 + x / 14 + 13 / 21            0 <= x < 1
    phi(x) = -x^3 / 6 + x^2 - 85 x / 42 + 29 / 21        1 <= x < 2

The four weights sum to 1. Coordinates, support test, tap order and the row-then-column accumulation
stay exactly those of `gather_rows_catmull_rom_checked` and `gather_value`; only the weight
polynomials change, and the plane read is the coefficient plane.

### S2. The prefilter

The coefficients `c` satisfy (4 c[k-1] + 13 c[k] + 4 c[k+1]) / 21 = s[k] along each axis. Pole
z1 = (-13 + sqrt(105)) / 8 = -0.3441311. Applied as a symmetric FIR so that CPU and device compute
the same f32 values and bands stay independent:

    h[n] = 2.0493902 * z1^|n|,  |n| <= 12, then divided by their sum (1.0000029)
    h[0..12] = 2.0493842, -0.7052570, 0.2427009, -0.0835209, 0.0287422, -0.0098911, 0.0034038,
               -0.0011714, 0.0004031, -0.0001387, 0.0000477, -0.0000164, 0.0000057

VERIFIED numerically (the check is at the end of this lane's session, against `kern.py`): the weights
above equal the prototype's taps at f = 0, 0.25, 0.5, 0.9 and sum to 1; this FIR convolved with the
symbol (4, 13, 4) / 21 differs from a delta by at most 2.9e-6 (0.05 DN at a full-scale edge), and
prefilter plus taps at phase 0 returns the samples to 1e-5 of the image's spread. At 8 taps a side
the error would be 2.1e-4 (3 DN), which is why 12. Rows first, then columns; index clamped at the
plane edge; each output accumulates from n = -12 to +12 in that order, in f32.

- **Device.** Two compute passes after `assemble` (and after `mhc` only if S5's demosaiced arm is
  on), per channel plane of `rgbw`: horizontal into one scratch plane, vertical back. One scratch
  plane of fw x fh f32 (241 MB at 9504 x 6336); `rgbw` then holds coefficients. `gather_value` gets
  `omoms_weights` beside `cr_weights` and a kernel flag in `P`.
- **CPU.** The banded gather prefilters the rows it reads: `catmull_rom_row_support` already gives a
  band's source rows; the band is extended by 12 rows each side (a plugin-halo style expansion), the
  horizontal pass runs on those rows, the vertical pass produces the band's rows. No whole-frame
  serial stage; the work is on the threads that gather.
- The same f32 expressions in the same order on both sides, tested bit for bit against each other as
  the Catmull-Rom row kernel is today.

### S3. The glint guard

Per assembled plane, a sample is *pinned* if any member that delivered it is at or above 0.95 of the
raw pin (the threshold the highlight guard already uses). Let d be the Chebyshev distance in source
samples from the pull's floor cell to the nearest pinned sample of that plane, from three separable
dilations of the pinned mask (radius 4, 5, 6; `hl_dilate_h` / `hl_dilate_v` are the pattern), two
bits per sample:

    m = 0 (d <= 4), 1/3 (d = 5), 2/3 (d = 6), 1 (d > 6)
    value = m * omoms(c) + (1 - m) * catmull_rom(s)

Where m < 1 the Catmull-Rom taps need samples, not coefficients: s[k] = (4 c[k-1] + 13 c[k] +
4 c[k+1]) / 21 over the 6 x 6 coefficients around the cell (36 loads, ring only). The companion
frame is guarded by its own pinned samples with the same rule. No ratio rule: E2 shows it is
unnecessary for prefiltered kernels and turns the kernel off over most of a glint-rich field. E2's
prototype used a Euclidean ramp from 4 to 6 px around samples within 8 DN of the pin; the Chebyshev
steps and the 0.95 threshold here cover a superset of that region.

### S4. What else must use the same kernel

- **Gate-floor probe** (`merge_cmd/gatefloor.rs`): the probe frame goes through the same prefilter
  and weights (no pins in a probe, so unguarded). Expected finest-band beta about 0.72 against 0.54.
  This is the item the stopped arms omitted.
- **Highlight companion pull** (`gather_companion`, the blend in `fold.wgsl`): the companion is
  assembled, prefiltered and pulled with the same kernel and guard, so the base and its companion
  have the same transfer where the hand-over mixes them. The hand-over test compares like with like.
- **Pixel-shift assembly and colour carry.** Under `STREHL_PIXEL_SHIFT=remosaic` the group is
  assembled to measured red, green and blue planes and each site pulls its native channel and the
  two carried ones (twelve planes, `colour-carry.rs`). All twelve pull from prefiltered channel
  planes with the same weights; the carried sites are quantised as today. Residual compensation
  (`compensate_rows`) runs before the prefilter. `smooth_chroma` is unchanged.
- **Colour.** Red and blue have their own pulls (CA refinement: +307 and -220 ppm on the butterfly,
  about 3 and 2 px across the width), so their sub-pixel phase walks against green's across the
  frame. Under Catmull-Rom the three channels then differ in fine-detail transfer at the same site, a
  false colour difference in B3 that `smooth_chroma` currently absorbs; under O-MOMS the difference
  is about a fifth (ARGUED from the transfer table, not measured). The pin test is per channel plane.
- **Restoration.** Its gather term (`STREHL_OPTICAL_RESTORE_GATHER`, `restore.rs`'s model of the
  resampler) takes the kernel's mean transfer; with O-MOMS that is 1.000 / 1.000 / 0.927-0.97 in
  B1 / B2 / B3 and the fitted cutoff stops absorbing a gather loss.
- **Warp map.** The map records its resampler; `omoms3` is a new value, and a map made for one
  kernel is not reused for another (the existing rule).

### S5. Not changed in the first arm

Demosaiced frames (not four-shot) and demoted planes keep Catmull-Rom: their samples are two-thirds
interpolated and their Nyquist content is demosaic error, which a half-phase Catmull-Rom pull
currently hides. A second arm tests them. The alignment's own measurements keep their resampler.
The unwarped `extract` path is untouched (an identity placement never reaches the gather).

### S6. Switches and arms

`STREHL_GATHER_KERNEL = catmull-rom (default) | omoms3 | bspline3`; `STREHL_GATHER_GUARD = pin
(default) | off`; `STREHL_GATHER_DEMOSAICED = catmull-rom (default) | same`. Off is byte-identical to
today (no prefilter pass, no mask).

| Arm | Purpose |
| --- | --- |
| A0 default | reference |
| A1 omoms3 + pin guard, probe through the kernel | the candidate |
| A2 omoms3, guard off | shows the guard is what removes the notches (must fail the ringing bound) |
| A3 bspline3 + pin guard | the conservative kernel |
| A4 A1 with the probe left on Catmull-Rom | the stopped arms' defect, isolated on the scarab |
| A5 A1 + demosaiced frames on the kernel | second step |

### S7. Acceptance

On the butterfly, the scarab and the close weevil, default renders (restoration on), GPU fold and CPU
fold, one fresh isolated map per arm:

1. **Uniformity (the reason for the change).** `master_phase.py` against Catmull-Rom's prediction on
   the butterfly master: beta falls from 0.22 [0.17, 0.27] to at most 0.08 (expected about 0.05: the
   O-MOMS modulation is a fifth of Catmull-Rom's in log power on this content), with the phase scan's
   sign flip gone. On a single plane rendered through the full map (the audit's branch-only
   `STREHL_AUDIT_COVER_MAP`), B3 power by phase bin within 0.85-1.00 of the phase-0 bin (Catmull-Rom
   0.47-1.00) and B2 within 0.99-1.00.
2. **B3 at matched ground noise** with the audit's tiles: not lower than A0 on any subject (lower
   interval bound above -1 %). No gain is required; on the butterfly a gain of a few per cent is
   expected from loss (a).
3. **Ringing.** Round 1's dark-ring count beside glints not above A0's on either subject (A0: 36
   butterfly, 751 scarab), no sample at or below zero beside a glint that A0 does not have, and
   `glint.py`'s fused notch count 0. A2 must fail this, or the guard is not what it is claimed to be.
4. **Phase 0.** A plane at an identity placement differs from A0 by at most 1 DN.
5. **Cost** (rule 51): later render on the butterfly and on a glint-heavy stack within +3 % (GPU) and
   +5 % (CPU fold) of A0, with the trace; off costs nothing.

### S8. Cost

Per assembled frame and channel plane: 2 x 25 taps (13 multiplies with the symmetric fold) per
source sample, once; 180 M samples x 50 taps at 60 MP, three planes. Gather taps unchanged (16).
Guard: three dilation passes of a bit mask, and 36 extra loads on ring pulls only. Device memory: one
scratch plane (241 MB at full resolution) plus the mask. Passes: +2 per plane, +3 mask passes per
frame. UNVERIFIED in the engine; the CPU fold is where it will show.

### S9. What would falsify it

- beta does not fall on the butterfly master: the pattern is not the gather's, or the prefilter is
  not reaching the pull.
- B3 at matched noise falls on the scarab with the probe on the same kernel (A1), interval excluding
  zero: then the election reacts to the kernel in a way the plant does not model, and the arm stops
  like its predecessors, this time with the cause open.
- A1's dark-ring count exceeds A0's: unclipped real glints are not as well sampled as the simulated
  sensor's, and the guard radius or the kernel (A3) has to change.
- A2 passes the ringing bound: the guard is unnecessary and should be dropped rather than shipped.

## Not settled

- No engine render of the proposed arm exists; every number for it is a Python prototype on real
  groups (E1, E2, E4) or a plant (E5). The acceptance tests are the first engine evidence.
- Glints were measured on three fields of a simulated coarser sensor, not in an engine render. One
  native montage (scarab plane 141 field, phase (0.5, 0.5), 128 px, truth | Catmull-Rom | Keys -1 |
  O-MOMS | O-MOMS + guard, white at half the pin, gamma 2.2) is in the shared crop folder: Keys -1's
  notches are visible as black specks on glint rims (60 in that window), the others match the truth
  to the eye. No tone-mapped master exists for the proposed arm.
- E3 was run on the restored butterfly master only; the fold-only master and a scarab master were not
  measured. That the engine draws fine detail from more planes than the emulation is inferred from
  beta and the plane scan; how many, and through which stage (pooled evidence, the ensemble gate,
  the averaging below the floor), was not measured. It decides how much of the plant's benefit
  reaches a master, so the plant's tables are an upper bound and loss (a) a lower one.
- Why Keys -1 lost on the scarab is not reproduced: the plant shows a third of it from the floor
  mismatch and none from the kernel's B3; the restoration's part is UNVERIFIED (arm A4).
- The planted-shift control of `single.py` passes to 0.05 px, not better.
- The fold emulation has no site lift, pooled evidence, ensemble gate or hull clamp; whether site
  lift's shared weight map changes the election's lean towards phase-0 planes is UNVERIFIED.

## Housekeeping

Scratch `C:\strehl-scratch\frontier\resample\` (decoded groups, gather cache, renders) is deleted at
the end of the lane; the result files under `resample/results/` and four small images in
`experiments/frontier-2026-12-10/pictures/resample/` remain (two butterfly crops and a block map from
E3, the glint montage from E2). Capture folders were only read. One render was made (`bfly-def`,
under the render lock); a second was withdrawn while waiting for the lock.
