# Frontier research 2026-12-10: optics lane

Ledger row `frontier-optics-2026-12-10`. Worker lane, author-run; nothing here has had an
independent review. Engine for renders: `C:\strehl-scratch\frontier\bin\strehl.exe` (3fa3a84c3,
release). Scripts: `experiments/frontier-2026-12-10/optics/`; small results:
`optics/results/`. No source was changed and nothing was committed by this lane.

Question: what transfer do the lens and pipeline really deliver, how does that differ from what the
optical restoration assumes, what restoration would deliver the most real detail, and which aperture
is best once restoration and capture time are counted.

Written as the work went; sections marked PENDING were not finished when the line was written.

## Summary

All at the lens's closest focus, green, one scene and one night, unless said.

1. **The diffraction cutoff is lower than the engine takes it for.** MEASURED without a model:
   N_eff / N = 2.30, so the green cutoff is 0.382 cycles/px at f/8 (0.270 at f/11, 0.429 at f/7.1,
   0.540 at f/5.6). The engine's fit gives 0.428-0.436 at f/8 (its grid stops at 0.40) and cannot
   measure f/5.6 stacks at all.
2. **Stopped down the lens is nearly diffraction-limited; wide open it is not one lens.** Transfer
   over diffraction: f/8 0.83-0.93, f/7.1 0.65-0.83, f/5.6 0.32-0.62 (ratios MEASURED; the share that
   is the lens's is uncertain by 4 % at f/7.1 and up to 26 % at f/5.6, because the target's glints
   under-fill the wider pupils). At f/5.6 fine detail focuses 30-50 units from mid detail, the two
   directions 22 units apart, and the transfer varies +-12 % across the field. At f/7.1 these are 8
   units, 4-7 units and +-1 % (the field against f/8's).
3. **At closest focus the Detail control does nothing and the default is noisier than it says.**
   MEASURED: Detail = crisp gives the same bytes as the default; the "safe" budget of 1.7 is
   exceeded three- to fourfold by the widest target, which is then used; the filter's largest
   gain, 2.9, sits at 0.35-0.37 cycles/px where there is no signal. True delivered MTF 0.69 / 0.41 /
   0.17 at 0.1 / 0.2 / 0.3 cycles/px against a target of 0.91 / 0.68 / 0.42 (DERIVED).
4. **A truer model alone makes it worse.** MEASURED in the engine: the physical cutoffs with
   today's target double the noise (x11.0 designed against x5.6).
5. **Proposal (O1-O3, one change):** the cutoff from the lens state, the lens's measured transfer
   in the model, and a target tied to the aperture's own diffraction curve with a budget that
   binds. Design on E1's measured spectra: today's sharpness with x1.6-2.1 the noise power in
   0.30-0.50 cycles/px instead of x5.5, no step overshoot, a working Detail control. An arm with
   today's switches (physical cutoffs, Gaussian 0.85 px) MEASURED 16 % less power in that band at
   equal or higher gain wherever there is signal.
6. **Aperture:** see 3.5.
7. **Why the joint fit fails on the overexposed capture** (MEASURED): its reference frames carry a
   pattern past every channel's cutoff, equal in red and green, and disagree with each other in
   the mid band (six times E1's). Not an optical spectrum; the cause is upstream.


## 0. Data and method

**R1 (rig night 2026-12-09, `experiments/fixes-2026-12-09/rig.md`).** Matte PLA print plus a razor
at the lens's closest focus; seven four-shot through-focus sweeps of 30 positions (62600..62774,
step 6 focus units) at f/5.6, f/6.3, f/7.1, f/8, f/11 (ISO 100, shutter 1/4, 1/3, 0.4, 1/2, 1 s),
f/11 at ISO 400 1/4 s, and f/5.6 again. The RAWs are gone; the rig lane's per-group reductions
survive in `C:\strehl-scratch\sw\rig\r1\<arm>\NNNN.npz`: for every 256-px tile (24 x 37) the
cross-spectrum and auto-spectrum of the two assembled greens in 24 rings of 0.02 cycles/px, of
contrast (image / mean). Signal = cross-spectrum (noise in the two greens is independent); noise =
auto minus cross.

**Ring method (`optics/r1_transfer.py`).** For each arm fit each tile's B2 (0.15-0.30) through-focus
curve with a Gaussian plus constant; keep PLA tiles whose peak is at least two steps inside the
sweep and above 8x noise, in every arm: **416 common tiles**. Shift each tile's sweep to its own B2
best focus, pool the tiles in 6-unit bins, and fit each ring's pooled through-focus curve
(Gaussian + constant): amplitude A = in-focus signal power of that ring above the out-of-focus
floor, z0 = that ring's best focus against the B2 peak, W = full width at half maximum.

**Controls and how the method is fooled.**
- Repeat: the two f/5.6 sweeps (first and last of the night) agree in ring power within 2 % from
  0.21 cycles/px up, 4-9 % from 0.13 to 0.19 and 12-16 % at 0.09-0.11 (by band: B2 +1 %, B1 +6 %),
  and in ring best focus within 2.5 units. MEASURED.
- White-noise check: ring 0.03 noise 5.56e-6 against 5.0e-6 from the injected model (0.404 DN/e,
  1.334 DN read, level 230 DN). Passes. Above 0.2 cycles/px auto minus cross is NOT shot noise: it is
  inflated by pixel-shift member misplacement (the zipper), floors go negative. So signal-to-noise
  comparisons below use signal ratios and the white-noise model, never the high-ring "noise".
- Plant on real pixels (the f/8 best-focus crops, both greens blurred by a Gaussian of 0.6 px, the
  same cross-spectrum ring estimator): planted power ratio 0.891 / 0.663 / 0.411 / 0.213 at 0.09 /
  0.17 / 0.25 / 0.33 cycles/px, read 0.895 / 0.674 / 0.432 / 0.245. Right within 2 % to 0.2, and
  **5 to 15 % too mild in power from 0.25 to 0.33** (window leakage down a steep spectrum). So ratios
  between apertures at the high rings are compressed toward 1 by up to that much.
- Rings 0.03-0.07 have through-focus curves wider than the sweep (W 200-600 units): amplitudes there
  are not trusted and are not used.
- A ring is trusted when |z0| < 60, 40 < W < 260 and A > 20x its pooled error.
- The object cancels only in ratios between apertures. Absolute transfers need an object spectrum:
  taken from f/11 assumed diffraction-limited, fitted as a power law over 0.06-0.20 and extrapolated
  above. Ratios between apertures are MEASURED; absolute transfers above 0.20 cycles/px are DERIVED
  under those two assumptions.
- The object must fill the pupil alike at every aperture. This target does not quite (1.9): its
  contrast is carried by glints, which fall 4 / 15 / 26 % behind the body at f/7.1 / f/6.3 / f/5.6.
  Absolute transfers and ratios for apertures wider than f/8 carry that uncertainty.
- One scene, one magnification (closest focus), one night. Green only.

## 1. Measured transfer against the model

### 1.1 Diffraction cutoff and effective aperture at closest focus (MEASURED)

Model-free (cube root of mean power per frequency against frequency, linear, zero crossing):

| Arm | cutoff, cycles/px | N_eff at 535 nm |
| --- | --- | --- |
| f/11 ISO 100 | 0.2712 | 25.9 |
| f/11 ISO 400 | 0.2689 | 26.1 |

**fc(f/11) = 0.270 cycles/px, N_eff = 26.0, N_eff / N = 2.30** (N = 11.31, the true third-stop
value). Scaled by true f-number: f/8 0.382, f/7.1 0.429, f/6.3 0.481, f/5.6 0.540. Each arm's own
cube-root zero: f/8 0.385, f/7.1 0.419, f/6.3 0.464, f/5.6 0.493 / 0.587. Last trusted ring: f/8
0.33, f/7.1 0.37, f/6.3 0.39, f/5.6 0.41 / 0.45.

(The line this lane put in `requests.txt` at 01:45 quoted preliminary cutoffs, f/11 0.285 and f/8
0.39; the figures here replace them. The rig lane's DERIVED N_eff of about 24 at f/8 was too
pessimistic: it is 18.4.)

### 1.2 Lens transfer per aperture (ratios MEASURED, absolute DERIVED)

Object spectrum from f/11: power law exponent 1.20 (log residual 0.004). Lens transfer (photosite
aperture removed), each ring at its own best focus; in brackets the diffraction transfer at that
aperture's cutoff:

| cycles/px | f/5.6 | f/6.3 | f/7.1 | f/8 | f/11 |
| --- | --- | --- | --- | --- | --- |
| 0.09 | 0.486 (0.789) | 0.526 (0.763) | 0.610 (0.735) | 0.654 (0.703) | 0.584 (0.584) |
| 0.11 | 0.402 (0.742) | 0.451 (0.711) | 0.526 (0.677) | 0.575 (0.638) | 0.496 (0.496) |
| 0.15 | 0.290 (0.651) | 0.333 (0.610) | 0.395 (0.564) | 0.438 (0.513) | 0.332 (0.331) |
| 0.19 | 0.225 (0.562) | 0.254 (0.511) | 0.302 (0.455) | 0.327 (0.394) | 0.185 (0.185) |
| 0.23 | 0.176 (0.475) | 0.193 (0.415) | 0.229 (0.351) | 0.234 (0.282) | |
| 0.25 | 0.156 (0.432) | 0.167 (0.370) | 0.196 (0.302) | 0.191 (0.231) | |
| 0.29 | 0.122 (0.351) | 0.126 (0.282) | 0.139 (0.210) | 0.117 (0.136) | |
| 0.33 | 0.093 (0.274) | 0.091 (0.201) | 0.088 (0.128) | 0.069 (0.059) | |
| 0.37 | 0.066 (0.202) | 0.060 (0.129) | 0.042 (0.060) | none | |
| 0.41 | 0.043 (0.137) | | | | |

Measured over diffraction: **f/8 0.83-0.93, f/7.1 0.65-0.83, f/6.3 0.45-0.69, f/5.6 0.32-0.62**. At
closest focus the lens is close to diffraction-limited at f/8 and loses transfer fast as it opens:
the loss comes with the outer zone of the pupil. How much of it is the lens and how much the
target is bounded in 1.9.

### 1.3 Best focus depends on spatial frequency and on aperture (MEASURED)

Each ring's best focus against the same aperture's B2 peak, focus units:

| cycles/px | f/5.6 | f/5.6 repeat | f/6.3 | f/7.1 | f/8 |
| --- | --- | --- | --- | --- | --- |
| 0.09 | -4.8 | -4.0 | +0.2 | +4.5 | +5.0 |
| 0.13 | +1.6 | +3.5 | +1.4 | +2.4 | +1.7 |
| 0.17 | +3.4 | +5.7 | +1.8 | +1.0 | +0.2 |
| 0.21 | +2.1 | +4.2 | +0.5 | +0.0 | -0.2 |
| 0.25 | -1.5 | -0.1 | -2.7 | -1.0 | +0.1 |
| 0.29 | -6.9 | -6.7 | -7.3 | -2.1 | +0.3 |
| 0.33 | -15.5 | -16.3 | -13.8 | -4.5 | +4.1 (weak) |
| 0.37 | -28.1 | -28.8 | -21.5 | -8.4 | |
| 0.41 | -49.5 | -43.5 | | | |

B2 best focus itself moves with aperture (rig.md, drift-corrected): -28 / -42 / -48 / -61..-66 units
at f/6.3 / f/7.1 / f/8 / f/11 against f/5.6. B2 through-focus width (FWHM, median tile): 92 / 99 /
93 / 104 / 195 units at f/5.6 / 6.3 / 7.1 / 8 / 11. Diffraction alone would make f/5.6 half as deep
as f/8 (52 units): aberration (and, on this target, an under-lit outer zone: 1.9) stretches the
wide-open through-focus response to the f/8 depth.

Through-focus asymmetry (skewness of each ring's curve about its centre; negative leans toward
lower positions): f/5.6 -0.8 to -0.1 from 0.11 to 0.27 cycles/px, turning to +0.4 by 0.39 (the
repeat -1.2 to -0.2: the figure depends on where the sweep cuts the curve); f/7.1 -0.1 to +0.3;
f/8 0.0 to +0.24; f/11 +0.35 to +0.43 (its sweep is cut short). Wide open the mid bands carry a
shoulder on the lower side, where the fine detail and the stopped-down focus lie: the picture of
two zones with two foci, the inner (f/8) zone 48 units lower and carrying the fine detail.

Consequences:
- Wide open, the finest detail (0.37-0.41) focuses 28-50 units, about a third to a half of the B2
  depth of field and 2-4 planes at a 13-15 unit step, away from mid detail, on the same side as the
  stopped-down focus. One plane is never the best plane for every band at f/5.6. At f/7.1 the spread
  is 8 units, at f/8 none. DERIVED from the fitted curves: a plane chosen for B2 at f/5.6 holds
  0.69 of the 0.37 ring's own peak power and 0.44 of the 0.41 ring's; at f/7.1 it holds 0.99.
- The through-focus width at f/5.6..f/8 is the same, so a wider aperture needs no more planes at
  this magnification, and f/8 buys no depth per plane until f/11.

### 1.4 The engine's one-parameter fit on these spectra (MEASURED on an emulation)

`fit_cutoff` (core `optical-restore.rs`: `A f^-alpha [MTF_diff(f/fc) sinc]^2`, cube-root domain,
0.20-0.49 cycles/px, fc grid 0.40-0.90) re-implemented in `optics/r1_model.py` and run on each
arm's in-focus spectrum:

| Arm | fitted fc | alpha | physical fc | ratio |
| --- | --- | --- | --- | --- |
| f/5.6 | 0.460 / 0.540 | 0.40 (floor) / 1.45 | 0.540 | 0.85 / 1.00 |
| f/6.3 | 0.436 | 0.40 (floor) | 0.481 | 0.91 |
| f/7.1 | 0.408 | 0.40 (floor) | 0.429 | 0.95 |
| f/8 | 0.400 (grid floor) | 2.50 | 0.382 | 1.05 |
| f/11 | 0.400 (grid floor) | 0.40 | 0.270 | 1.48, residual 0.83 |

Findings:
1. **The cutoff grid stops at 0.40 cycles/px.** At closest focus f/8 is already below it (0.382) and
   f/11 far below (0.270): the fit cannot represent them. A too-high cutoff puts the taper
   (0.85 fc..fc) past the real cutoff and understates the gain needed just below it.
2. **The shape is wrong when the lens is aberrated.** The diffraction curve at the right cutoff
   overstates the f/5.6 transfer by 1.6-3.1x in amplitude over 0.1-0.4 cycles/px, f/7.1 by 1.2-1.5x,
   f/8 by 1.07-1.2x. The fit absorbs part of this by lowering the cutoff and pushing the object
   exponent to its floor (alpha 0.40 against the measured 1.20), so the fitted "object" is wrong
   too. Restoration gain is `target / H_model`: where `H_model` overstates the transfer by k the
   delivered contrast is 1/k of the target. At f/8 with the engine's own fit for this scene (0.428,
   E1) the delivered contrast at 0.19 cycles/px is 0.72 of the target; at f/5.6 about 0.46. DERIVED
   from the table; the check on rendered masters is in 4.3.
3. The two f/5.6 sweeps fit to 0.460 and 0.540: the fit is not stable on an aberrated spectrum.

### 1.5 Object-independent check of the cutoffs: through-focus width by ring (MEASURED)

A ring's through-focus curve has a shape that does not depend on the object. For a
diffraction-limited lens its width goes as 1 / (nu (1 - nu)), nu = f / fc: narrowest at half the
cutoff. Measured ring of minimum width: f/11 0.15 (model 0.135), f/8 0.21 (model 0.19), f/7.1
0.23-0.25 (model 0.215): the cutoffs of 1.1 hold without any object or amplitude assumption, to
about +-10 %. Measured width over diffraction-limited width at mid rings: f/8 1.0-1.1, f/7.1
1.16-1.2, f/5.6 1.6-1.8 (its minimum sits at 0.37, not 0.27). The f/8 widths give the defocus
scale: **0.0106 waves of defocus at the f/5.66 pupil edge per focus unit (94 units per wave)**.

### 1.6 Real crops restored with both models (`optics/crops_restore.py`, MEASURED)

Three 512-px PLA crops, the same object in every arm, each arm's best-B2 group, the two greens
filtered with `min(T / H, 8) x taper` to ONE target (Gaussian 0.70 px), no noise term. If a model's
H is right every arm restores to the same signal spectrum. Restored signal power against the f/8
arm (1.00 = the model is right for both arms):

| cycles/px | f/5.6 engine | f/5.6 repeat engine | f/7.1 engine | f/5.6 measured | f/5.6 repeat measured | f/6.3 measured | f/7.1 measured |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0.11 | 0.48 | 0.43 | 0.87 | 1.11 | 0.99 | 1.09 | 1.05 |
| 0.15 | 0.43 | 0.35 | 0.86 | 1.19 | 1.11 | 1.12 | 1.09 |
| 0.19 | 0.41 | 0.31 | 0.88 | 1.19 | 1.12 | 1.12 | 1.09 |
| 0.23 | 0.42 | 0.27 | 0.96 | 1.18 | 1.10 | 1.13 | 1.08 |
| 0.27 | 0.47 | 0.25 | 1.13 | 1.14 | 1.03 | 1.11 | 1.06 |
| 0.31 | 0.57 | 0.24 | 1.52 | 1.10 | 0.98 | 1.13 | 1.10 |

- **Engine model** (diffraction at the fitted cutoff): f/5.6 comes out at 0.41-0.57 of f/8's
  restored power, and the two f/5.6 sweeps, the same lens and scene, differ by up to 2.4x from each
  other (0.57 against 0.24 at 0.31) because their fitted cutoffs differ (0.460, 0.540). f/7.1 runs
  0.86 to 1.5. The rendition depends on aperture and on the fit's luck.
- **Measured transfer**: every arm lands within 0.98-1.21 of f/8 from 0.09 to 0.31 cycles/px (a
  common +5-15 %: the f/8 table sits slightly low on these three crops). Controls: with no filter
  the ratios are those of 3.2 (0.53-0.57 at f/5.6 below 0.2); the f/5.6 repeat agrees with the
  first within 12 %.
- Not independent of the table (the crops are 12 of its 416 tiles): this tests the path from table
  to pixels and exposes the engine model, not the table.
- Crops viewed (400 px native, one transform, `C:\strehl-scratch\frontier\shared\optics\r1-pla2-*.png`):
  restored f/8 and f/7.1 look alike; restored f/5.6 shows vertical smears at the print's glints
  (the direction-dependent transfer of section 2, which a radial kernel cannot undo). Every restored
  crop shows dark rings at glints: the glints are 40-50x the mean, so a 2-4 % negative lobe of the
  restored point spread is as deep as the local tone (see section 4).

### 1.7 The engine on the same lens state: cutoffs, budget, per-channel spectra (MEASURED)

Renders with this lane's driver (`optics/render.py`, desktop settings, `--master`,
`STREHL_OPTICAL_RESTORE_DUMP`): E1 `stack-1796817766087-6379` (f/8, closest focus, the R1 scene;
master `d53c9a0f...`, the same bytes as the fix round's) and the overexposed capture
`stack-1796854665711-8919` (master `329b5d41...`). The restoration lines of the census lane's logs
(same engine, same settings, `C:\strehl-scratch\frontier\census\out\*\log.txt`) are quoted for the
other stacks. Reader: `optics/dump_analyse.py`.

| Stack | lens state | cutoffs used R/G/B | per-channel fits | green cube-root | Detail "safe" |
| --- | --- | --- | --- | --- | --- |
| E1 | f/8, closest | 0.382 / 0.428 / 0.492 (joint, residual 0.016) | 0.400 / 0.404 / 0.548 | 0.397 | 0.70 px, designed noise rise **x5.57** against a budget of 1.7 |
| M1 | f/8, closest | 0.389 / 0.436 / 0.502 (joint, 0.011) | 0.400 / 0.408 / 0.556 | 0.404 | 0.70 px, **x7.79** |
| overexposed | f/8, closest | 0.382 / 0.428 / 0.492 (green's own; joint 0.568, residual 0.125) | 0.548 / 0.428 / 0.548 | 0.431 | 0.70 px, **x4.19** |
| butterfly | f/8, focus 22657 | 0.564 / 0.632 / 0.727 (joint, 0.0003) | 0.568 / 0.600 / 0.708 | 0.582 | 0.67 px, x1.65 (the budget binds) |
| butterfly | f/5.6, focus 22667 | 0.685 / 0.768 / 0.884 STORED (fit at its ceiling, 0.880) | 0.900 / 0.828 / 0.628 | none | 0.58 px, x1.68 |
| scarab | f/5.6, focus 20108 | STORED 0.768 (fit at its ceiling, 0.900) | 0.800 / 0.816 / 0.900 | none | 0.70 px, x2.06 |

1. **At closest focus the engine's cutoffs are 12-14 % high.** Physical (1.1, scaled by wavelength):
   R 0.341, G 0.382, B 0.440. E1's dump shows where each channel's reference signal actually ends:
   R is zero from 0.35 (2.9e-5 at 0.33 against 0.099 at 0.11), G from 0.39-0.41, B keeps a small
   tail to 0.49 (the blue filter's short wavelengths). Red's own fit sits on the grid floor (0.400).
   The joint fit lands at green 0.428 as a compromise between red (cannot go below the floor) and
   blue (its own fit 0.548, pulled up by the tail). The engine's model-free estimate for green
   (0.397, 0.404) is within 4-6 % of the physical value: it is the better number and is only printed.
2. **At closest focus the Detail control does nothing.** Even the widest target (0.70 px) exceeds the
   "safe" budget three- to fourfold (designed x4.2-7.8 against 1.7; delivered x3.8-7.3), so it is
   used whatever the setting, including "crisp" (budget 3.3). The noise rise in 0.30-0.50 cycles/px
   is three to four times what "safe" promises. Away from closest focus the budget binds (butterfly
   f/8 0.67 px at x1.65; f/5.6 stacks 0.58-0.59 px). Confirmed by a render: 4.3.
3. **What the engine believes it delivers against what its kernel delivers (DERIVED: log x R1
   table; the picture itself gets a little less, 0.41 and 0.17, measured in 4.3).** E1,
   green, system -> restored (target): 0.35 -> 0.67 (0.68) at 0.2 cycles/px and 0.14 -> 0.39 (0.42) at
   0.3. With R1's measured f/8 lens transfer (0.30 at 0.2, 0.10 at 0.3), the photosite aperture and
   the measured blend transfer the true system is 0.25 and 0.077: the model overstates it 1.4x and
   1.8x, and the restored picture carries **0.49 and 0.21** where the target says 0.68 and 0.42. That
   is still above what a perfect f/8 lens gives at this magnification (0.37 and 0.11).
4. **f/5.6 stacks never measure their cutoff** (the fit runs to its ceiling on all four in the
   census), so every f/5.6 picture is restored with one stored diffraction curve (0.768). If the
   lens is as aberrated at mid focus as R1 shows it at closest focus, those pictures are
   under-restored by about 2x in the mid band. The butterfly pair says it is (3.4: f/5.6 carries
   0.6-0.7 of f/8's contrast power in the mid band at focus 22,660; a weak check); the tables that
   would say by how much need the ladder there (rig requests).
5. E1's own spectra, read against the physical cutoffs: red's implied object is a power law of
   exponent 1.2 within +-10 % from 0.11 to 0.27 (red is diffraction-limited); green's falls to 0.68
   and blue's to 0.60 of it by 0.27-0.31 (amplitude 0.82 and 0.77). The fold on E1 keeps 0.79-0.87
   of the reference frames' power in green (0.05-0.25 cycles/px), 0.73-0.82 in red, 0.70-0.83 in
   blue.

### 1.8 Why the joint fit fails on the overexposed capture (MEASURED)

Its reference spectra are not an optical spectrum, in two ways the model cannot represent:

| cycles/px | E1 G signal | E1 G noise | overexposed G signal | overexposed G noise | overexposed R signal |
| --- | --- | --- | --- | --- | --- |
| 0.13 | 1.38e-1 | 1.06e-3 | 1.11e-1 | **6.40e-3** | 4.74e-2 |
| 0.19 | 3.36e-2 | 7.05e-4 | 1.98e-2 | 3.70e-3 | 6.50e-3 |
| 0.27 | 3.34e-3 | 4.11e-4 | 1.70e-3 | 6.12e-4 | 4.43e-4 |
| 0.35 | 8.5e-5 | 2.49e-4 | 5.6e-5 | 1.11e-4 | -5e-7 |
| 0.41 | -1e-7 | 2.03e-4 | 4.3e-6 | 9.4e-5 | **2.6e-5** |
| 0.45 | -6e-7 | 1.81e-4 | **2.0e-5** | 1.28e-4 | **4.6e-5** |
| 0.49 | -2e-6 | 1.71e-4 | **6.9e-5** | 1.95e-4 | **6.7e-5** |

- **A component that rises toward Nyquist, past every channel's optical cutoff, equal in red and
  green** (6.7e-5 and 6.9e-5 at 0.49; blue 9.5e-5), where E1 reads zero or below. It survives the
  cross-spectrum, so it is common to the two reference frames of a tile: a pattern locked to the
  scene at the scale of single photosites. Per tile it is absent in E1 (used tiles: mean -4e-6,
  no trend) and present in 65 % of this capture's used tiles, growing tenfold from the quarter of
  tiles with the fewest bright samples to the quarter with the most (3.4e-5 to 3.3e-4), and it
  goes with the tile's mid-band frame disagreement (rank correlation +0.45), less with brightness
  (+0.20). ARGUED cause: four-shot members displaced in a way that repeats from group to group, so
  each assembled frame carries the same site-parity pattern on the scene's gradients (it then
  survives the cross-spectrum); the exposure ladder's site-by-site hand-over is the other candidate
  (E1 has a ladder too, so the ladder alone is not it). NOT SETTLED. The fold keeps 12-30 % of its
  power (merged over reference 0.12-0.29 at 0.41-0.49), so some of it is in the picture. Red has
  the least optical signal, so it is bent most: hence red fitted above green (0.548) and no
  cube-root estimate for red or blue.
- **The two reference frames of a tile do not agree with each other in the mid band**: "noise"
  (auto minus cross) is 6x E1's at 0.13 cycles/px with a hump at 0.09-0.15, the signature of two
  displaced copies of the scene, not of sensor noise, and the cross-spectrum falls 1.7-2x faster than
  E1's (0.59 of E1's power at 0.19, 0.51 at 0.27, equal at 0.05). The fix round found the same
  capture's frames moved against each other (`fixes2-2026-12-09/handover.md`).
- So the residual limit that `handover.md` added treats the symptom correctly (the fit is refused),
  and green's own fit happens to land on E1's value. The cause is upstream of the restoration.

### 1.9 Control: does the target fill the pupil? (`optics/glint_fill.py`, MEASURED)

The aperture-ratio method assumes the object sends the same light to every part of the pupil. A
mirror-like facet sends the lamp's image into a cone; where the cone is narrower than the pupil, a
wider stop adds light to the diffuse body and not to that glint, so at equal body DN the glint is
fainter at the wider aperture, by up to the ratio of pupil areas, and every spectrum the glints
carry falls with it. That loss would be the object's, not the lens's.

- 743 glints on the three PLA crops (local maxima above 8x the median on the f/8 crop), flux above
  the local median in an 11 x 11 box over the arm's body level, ratio to f/8 (median, quartiles):

| | f/5.6 | f/5.6 repeat | f/6.3 | f/7.1 | f/8 | f/11 |
| --- | --- | --- | --- | --- | --- | --- |
| glint flux over body, against f/8 | 0.74 (0.68-0.80) | 0.74 (0.68-0.81) | 0.85 (0.80-0.90) | 0.96 (0.93-0.99) | 1 | 0.95 (0.89-1.01) |
| if the cones were narrower than every pupil | 0.50 | 0.50 | 0.63 | 0.79 | 1 | 2.00 |

- From f/11 to f/8 the glints keep pace with the body (0.95, not 2.0): they fill the f/8 pupil, so
  **the absolute scale (f/8 against f/11) is not touched by this**. Opening past f/8 they fall
  behind: 4 % at f/7.1, 15 % at f/6.3, 26 % at f/5.6. Two readings that this box cannot separate:
  the glints' cones under-fill the outer zone (the object), or the lens throws that share of a
  point's light outside an 11-px box at the wider stops (a halo: the lens).
- A second reading narrows it. Over a whole crop the glints' light over the body's,
  (mean - median) / median, is 0.74-0.93 at f/8 (the glints carry 43-48 % of all the light) and,
  against f/8: 0.99 at f/11, 0.95-0.97 at f/7.1, 0.88-0.91 at f/6.3, 0.81-0.88 at f/5.6
  (`results/glint-total.json`; the median over each arm's 30 positions, the three crops agree
  within 4 %). A halo that stays within tens of pixels keeps this number; it falls only if the
  light never arrives (under-fill) or is spread wider than the glints' spacing of about 30 px (a
  veil). So of f/5.6's 26 % box deficit, **15-19 % is under-fill or a wide veil, which no
  restoration kernel should undo, and at most 7-11 % is a compact halo**. NOT separated further.
- The body alone cannot be read: only 10 of 768 32-px blocks are free of glints, and on them the
  two f/5.6 sweeps disagree (0.69 and 0.91 of f/8 in 0.06-0.15 cycles/px): the control for that
  reading FAILS, so it is not used. **This target's contrast is carried by its glints.**
- Consequence, stated as bounds. The transfer of each aperture relative to f/8 at 0.19 cycles/px
  (measured / diffraction, over f/8's): f/7.1 0.80, f/6.3 0.60, f/5.6 0.48 if the whole glint
  deficit is the lens's; 0.83, 0.70, 0.65 if it is all the object's. **A lens loss remains either
  way, and f/7.1 is barely affected (3-4 %); the size of the f/5.6-f/6.3 loss is uncertain by
  15-26 %.** The object-free signs of aberration (through-focus widths 1.6-1.8x diffraction wide
  open, focus by frequency, the aperture focus shift, the direction split) do not depend on this,
  though an under-filled outer zone would also lengthen the through-focus response.
- The signal-to-noise comparison of section 3.2 is what the picture gets on a glint-covered
  target, whichever the cause. On a matte subject f/5.6 would do better than measured (by up to
  1 / 0.55 in power), on a specular beetle probably not. A restoration must invert only the lens's
  part, so a transfer table has to be measured on a target that fills the pupil (see the
  specification).

## 2. Field dependence (R1, `optics/r1_field.py`, MEASURED)

The object cancels in the ratio of two apertures at one tile. 417 PLA tiles valid in f/5.6, f/7.1,
f/8, f/11 and the f/5.6 repeat, binned by image radius (fraction of the half diagonal); median,
bootstrap error, tiles:

| Quantity | 0-0.35 | 0.35-0.55 | 0.55-0.75 | 0.75-1 |
| --- | --- | --- | --- | --- |
| f/5.6 : f/8 power, B1 | 0.555 +-0.005 | 0.520 +-0.006 | 0.499 +-0.008 | 0.490 +-0.009 |
| f/5.6 : f/8 power, B2 | 0.608 +-0.011 | 0.513 +-0.016 | 0.458 +-0.007 | 0.402 +-0.011 |
| f/7.1 : f/8 power, B1 | 0.863 | 0.872 | 0.875 | 0.879 (+-0.004..0.007) |
| f/7.1 : f/8 power, B2 | 0.908 | 0.885 | 0.881 | 0.865 (+-0.003) |
| f/8 : f/11 power, B2 | 2.88 +-0.03 | 2.52 +-0.07 | 1.79 +-0.20 | 1.49 +-0.36 |
| f/5.6 repeat : first, B2 (control) | 1.011 | 1.019 | 1.012 | 1.045 |
| B2 focus f/5.6 - f/8, units | +40.8 | +42.3 | +44.3 | +46.1 (+-0.3..0.8) |
| B2 focus f/5.6 repeat - first (drift) | +9.8 | +9.7 | +10.2 | +11.3 |
| tiles | 122 | 147 | 101 | 47 |

Quadrants, f/5.6 : f/8 B2 power: top-left 0.438 (166 tiles), bottom-left 0.563 (209), top-right 0.602
(6), bottom-right 0.641 (36).

Direction of detail (y-varying "v" against x-varying "h", each fitted at its own best focus):

| Quantity | 0-0.35 | 0.35-0.55 | 0.55-0.75 | 0.75-1 |
| --- | --- | --- | --- | --- |
| focus(v) - focus(h), B2, f/5.6 | +4.8 | +6.1 | +11.4 | +14.7 |
| same, f/7.1 | -12.5 | -11.3 | -4.0 | -1.1 |
| same, f/8 | -13.7 | -12.1 | -6.3 | -3.8 |
| same, f/11 | -16.9 | -13.8 | -10.3 | -8.3 |
| v/h power, f/5.6 over f/11 | 0.755 | 0.641 | 0.622 | 0.643 |
| v/h power, f/8 over f/11 | 1.016 | 0.961 | 0.918 | 0.912 |

Reading:
- **At f/5.6 the transfer is field dependent**: B2 power against f/8 runs 0.61 at the centre to 0.40
  at the corner (amplitude 0.78 to 0.63), and 0.44 to 0.64 between quadrants: it is not a function
  of radius alone (a decentring signature). At f/7.1 against f/8 the whole field is within 0.865-0.908
  (amplitude +-1.2 %): **f/7.1 and f/8 share one field shape.**
- f/8 against f/11 falls from 2.9 to about 1.5-1.8 toward the corner, with wide errors: f/11's
  through-focus curve (195 units wide) does not fit inside the 174-unit sweep, so its amplitude and
  floor trade against each other where the tile's depth puts the peak near the sweep end. WEAK; the
  absolute field shape of f/8 is not settled by R1.
- **The v-h focus split is the same across the field in each arm's difference from f/11**: f/5.6
  +21.7..+23.0 units, f/7.1 +4.4..+7.2, f/8 +3.2..+4.5. The f/11 split itself (-17 at the centre)
  includes the scene (the print's layer lines have a direction and their own relief), so only
  differences between arms are optics. So wide open there is an axial astigmatism-like split of
  about 22 units (a quarter of the B2 depth) that is nearly gone by f/7.1, and the f/5.6 transfer is
  13-20 % weaker in amplitude for v detail than for h detail. MEASURED; the cause (tilted or
  decentred element, the teleconverter) is not identified.
- How this is fooled: the print covers the left 60 % of the frame, so radius is confounded with the
  left side; the subject is tilted, so only differences between arms and between directions are
  optics; drift between arms adds a constant (about 10 units over the night, seen in the control).

Size of the gain from a spatially varying restoration: at f/7.1-f/8 the field variation that R1 can
see is +-1-2 % in amplitude between the two; nothing to gain from a field map there until f/8's own
field shape is measured (see rig requests). At f/5.6 a single global kernel is wrong by +-12 % in
amplitude across the field and by 13-20 % between directions.

## 3. Aperture

### 3.1 What the rig night's "f/8 best" was

rig.md's "B2 x1.75 at f/8 against f/5.6" is a ratio of contrast POWER at equal DN (amplitude x1.32),
of unrestored single groups. It is a statement about contrast, not about signal-to-noise per unit of
capture time, and not about what is recoverable.

### 3.2 Signal-to-noise by frequency (MEASURED ratios)

Signal power against f/8, one four-shot group at equal DN (left), and per second of exposure
(right: x measured level ratio x shutter ratio):

| cycles/px | f/5.6 | f/6.3 | f/7.1 | f/11 |
| --- | --- | --- | --- | --- |
| 0.09 | 0.55 -> 1.04 | 0.65 -> 0.97 | 0.87 -> 1.09 | 0.80 -> 0.40 |
| 0.13 | 0.46 -> 0.86 | 0.59 -> 0.89 | 0.82 -> 1.03 | 0.68 -> 0.34 |
| 0.17 | 0.45 -> 0.84 | 0.58 -> 0.88 | 0.82 -> 1.03 | 0.45 -> 0.23 |
| 0.21 | 0.51 -> 0.96 | 0.63 -> 0.95 | 0.89 -> 1.12 | |
| 0.25 | 0.66 -> 1.26 | 0.77 -> 1.16 | 1.05 -> 1.32 | 0.04 -> 0.02 |
| 0.29 | 1.09 -> 2.06 | 1.15 -> 1.74 | 1.41 -> 1.76 | |
| 0.31 | 1.58 -> 2.99 | 1.60 -> 2.42 | 1.75 -> 2.20 | |
| 0.33 | 1.80 -> 3.41 | 1.74 -> 2.63 | 1.61 -> 2.02 | |
| 0.35-0.37 | f/8 has none | f/8 has none | f/8 has none | |
| 0.39-0.45 | f/8 has none | f/8 has none (0.39) | | |

Errors. Resampling the 416 tiles (`optics/boot_ratio.py`, 100 draws, 16-84 %): f/7.1 against f/8
0.839 (0.825-0.855) at 0.11, 0.850 (0.847-0.853) at 0.19, 1.052 (1.048-1.055) at 0.25, 1.407
(1.397-1.417) at 0.29, 1.750 (1.731-1.768) at 0.31 and 1.61 (1.33-2.31) at 0.33: the choice of
tiles moves the ratios by 1-2 % up to 0.31, and the 0.33 ring is not reliable (f/8's signal is
ending). The systematic terms are larger: the estimator compresses ratios toward 1 by 5-15 % from
0.25 to 0.33 (section 0), using every valid tile instead of the PLA class lowers f/7.1's ratio
below 0.2 from 0.81-0.87 to 0.77-0.82 (`optics/arm_ratio.py` on the same reductions), and the
target's glints fall 4 % behind the body at f/7.1 and 26 % at f/5.6 (1.9).

The root's argument (photons in focus per scene point do not depend on aperture under a matched
fold, so f/8 gets a depth-of-field bonus of N^2) does not hold here: the through-focus width is the
same at f/5.6..f/8 (1.3), so the wider apertures need the same number of planes and simply collect
more light per second.

Which column applies. MEASURED tonight by the rig lane (root's note of 02:56; `exposure.md` 2c): a
four-shot group costs 4T + 4.0-4.7 s for a shutter time T, and in a quiet house a single exposure of
up to 4 s loses only 2-2.5 % of mid-band power to motion. So matching the DN at a smaller aperture
with a longer shutter is nearly free in quality and costs time only: neither column is the right
one, the equal-DN ratio times the ratio of plane times is. With the overhead at 4.35 s:

| f/8 shutter | plane time f/8 | f/7.1 | f/6.3 | f/5.6 | time credit f/7.1 / f/6.3 / f/5.6 |
| --- | --- | --- | --- | --- | --- |
| 0.5 s (R1's target) | 6.35 s | 5.94 s | 5.61 s | 5.35 s | x1.07 / x1.13 / x1.19 |
| 3.2 s (tonight's scarab at ISO 100) | 17.2 s | 14.5 s | 12.4 s | 10.8 s | x1.18 / x1.38 / x1.60 |

**Signal-to-noise power per second of capture, against f/8** (equal-DN column x time credit):

| cycles/px | f/7.1, 0.5 s / 3.2 s | f/6.3, 0.5 s / 3.2 s | f/5.6, 0.5 s / 3.2 s |
| --- | --- | --- | --- |
| 0.13 | 0.88 / 0.97 | 0.67 / 0.82 | 0.55 / 0.73 |
| 0.19 | 0.91 / 1.00 | 0.68 / 0.83 | 0.56 / 0.75 |
| 0.25 | 1.12 / 1.24 | 0.87 / 1.06 | 0.78 / 1.05 |
| 0.29 | 1.51 / 1.67 | 1.30 / 1.59 | 1.29 / 1.74 |
| 0.31 | 1.87 / 2.07 | 1.81 / 2.21 | 1.88 / 2.52 |

The per-exposure-second column of the first table is the limit of very long shutters.

Reading at equal DN:
- **f/7.1 against f/8**: 11-19 % less signal power (0.5-0.9 dB) from 0.09 to 0.21 cycles/px, equal at
  0.24, 1.2-1.75x more from 0.27 to 0.33, and signal out to 0.37 where f/8 ends at 0.33 (12 % more
  resolution). The band where f/8 leads has signal-to-noise to spare; the band where f/7.1 leads is
  the band that limits fine detail.
- **f/5.6 against f/8**: half the signal power (3 dB) below 0.21, more only above 0.28, signal out to
  0.41-0.45 (25-35 % more resolution), and it needs what 1.3 and section 2 describe: per-band focus,
  a field map and a direction-dependent kernel.
- f/11 loses everywhere and has no B3 at all at this magnification.

### 3.3 Repeat on the scarab's dense stacks of tonight

PENDING the dense stacks of tonight.

### 3.4 Mid focus: the butterfly at f/5.6 and at f/8 (MEASURED ratio, a weak check)

The butterfly was stacked from one mount at f/5.6 (focus about 22,667) and at f/8 (22,657), far
from closest focus. Both rendered with the default restoration and its dump (masters `4de9764d...`
and `3b5c42fe...`, deleted); `optics/dump_pair.py` pools each dump's reference signal (the
cross-spectrum of the two frames nearest each tile's focus) on the **33 tiles of the same origin
usable in both**.

The f/5.6 stack is exposed lower: reference peaks 0.73-0.76 of f/8's, and the signal ratio in the
lowest rings (0.00-0.04) is 0.74-0.77 in all three channels. Taking 0.76 as the level term:

| cycles/px | green, f/5.6 over f/8 | over the lowest ring's 0.76 | two diffraction-limited lenses |
| --- | --- | --- | --- |
| 0.07 | 0.61 | 0.80 | 1.10 |
| 0.11 | 0.52 | 0.68 | 1.17 |
| 0.19 | 0.44 | 0.58 | 1.38 |
| 0.27 | 0.44 | 0.58 | 1.72 |
| 0.31 | 0.46 | 0.61 | 2.00 |
| 0.35 | 0.51 | 0.67 | 2.39 |
| 0.39 | 0.60 | 0.79 | 2.99 |
| 0.43 | 0.77 | 1.01 | 3.99 |

Red reads the same as green within 0.03 up to 0.31; blue is lower (0.32-0.40 raw from 0.15 to 0.39).
Every tile shows it: green at 0.19, 10th to 90th percentile of the per-tile ratio 0.36-0.53 (raw).
The merged pictures' signal has the same ratio (0.55 / 0.45 / 0.43 at 0.11 / 0.19 / 0.27, green).
The reference frames' signal-to-noise at 0.11 / 0.21 / 0.31 is 118 / 27 / 12 at f/5.6 against
310 / 63 / 23 at f/8.

Reading: **at mid focus too, f/5.6 delivers about 0.6-0.7 of f/8's contrast power from 0.11 to 0.31
cycles/px where diffraction alone would give 1.2 to 2.0**, and passes f/8 only past 0.43. The same
direction and nearly the size found at closest focus (0.45-0.66 from 0.13 to 0.25, section 3.2). So
the wide-open loss is not a property of the closest-focus lens state alone.

How this is fooled, and why it is called weak: the reference frame is the nearest plane and not the
tile's best focus (if f/5.6's through-focus curve is narrower at this focus than f/8's, the same
plane step costs it more; at closest focus the widths were equal, 1.3); the two stacks were shot at
different times; butterfly scales shine, so the pupils may not be filled alike (1.9); and the level
term rests on the two lowest rings having equal contrast at both apertures. It can show a deficit
this large; it cannot rank f/7.1 against f/8.

### 3.5 Recommendation

PENDING the dense stacks of tonight (repeat on the scarab). Current lead: **f/7.1 with a restoration
that uses the measured transfer; f/8 remains right for the restoration as it is today.**

## 4. Target and noise

### 4.1 What the default delivers at closest focus (E1, DERIVED from MEASURED spectra)

`optics/target_e1.py` re-makes the engine's design from E1's dump (green: merged halves' signal,
their noise / 2, blend transfer 0.89 falling from 1 at zero frequency) exactly as core `gain_at`
does, and scores every design on the TRUE system (R1's f/8 lens transfer x photosite aperture x
blend). The emulation is the engine's: it gives a designed noise rise of x5.53 (render log x5.57)
and the log's believed restored MTF (0.67, 0.39 at 0.2, 0.3). Merged S/N (green): 305 / 85 / 22 /
8 / 1.7 at 0.11 / 0.19 / 0.27 / 0.31 / 0.35 cycles/px.

| Design, scored on the true system | MTF at 0.1 / 0.2 / 0.3 | noise power in 0.30-0.50 / everywhere | step overshoot | negative ring of the point spread | line spread FWHM, px |
| --- | --- | --- | --- | --- | --- |
| unrestored | 0.53 / 0.25 / 0.076 | 1 / 1 | 0 | 0.1 % | 2.96 |
| **today**: engine model, Gaussian 0.70 | 0.78 / 0.48 / 0.21 | x5.53 / x3.41 | 1.4 % | 0.6 % | 2.42 |
| engine model, Gaussian 0.50 | 0.82 / 0.58 / 0.32 | x17.4 / x6.97 | 1.7 % | 1.9 % | 2.16 |
| true model, Gaussian 0.70 | 0.90 / 0.67 / 0.38 | x11.5 / x6.85 | 0.9 % | 4.6 % | 2.11 |
| true model, perfect lens (g 1) | 0.67 / 0.37 / 0.12 | x0.54 / x1.48 | 0 | 0.2 % | 2.69 |
| true model, g 0.85 | 0.71 / 0.43 / 0.16 | x1.10 / x2.01 | 0 | 1.5 % | 2.55 |
| true model, g 0.72 | 0.75 / 0.49 / 0.21 | x2.11 / x2.72 | 0 | 2.7 % | 2.42 |
| true model, g 0.50 | 0.82 / 0.61 / 0.33 | x6.50 / x4.96 | 0 | 4.8 % | 2.19 |
| true model, flat target held back by the noise (classical Wiener) | 1.00 / 0.99 / 0.61 | x21.1 / x15.4 | 9.8 % | 9.6 % | 1.82 |

"g" is the aperture's own family: target = MTF_diff(f / fc)^g, fc the physical cutoff. g = 1 is what
a perfect lens of this aperture would deliver with the photosite aperture removed; g < 1 is sharper.

Reading:
1. **Today's default at closest focus delivers 0.78 / 0.48 / 0.21 where its target says 0.91 / 0.68
   / 0.42**, with x5.5 the noise power in 0.30-0.50 (budget 1.7) and x3.4 over the whole plane.
2. **A large part of that noise buys nothing.** Today's gain is 3.1-3.7 from 0.34 to 0.38 cycles/px,
   where the merged S/N is 2.6 falling to 0.5 and the true system transfer is 0.04 to 0.01: the
   model's cutoff is 12 % high and its object exponent is 1.83 where the truth is 1.2, so it
   expects signal there.
3. **Fixing the model alone makes the picture worse**: with the true transfer and the same Gaussian
   target the gains rise 1.4-1.8x and the noise doubles (x11.5). The model and the target must
   change together.
4. **Same sharpness, less noise**: the true model with g 0.72 delivers today's MTF through 0.30 and
   today's line-spread width (2.42 px) with x2.1 instead of x5.5 in 0.30-0.50 (2.6x less) and x2.7
   instead of x3.4 overall, and no step overshoot (today 1.4 %). It gives up the 0.32-0.36 band
   (today 0.18-0.09 delivered there at S/N 6 to 1, g 0.72 0.15-0.02) and its point spread has a
   2.7 % negative ring at 3 px where today's deepest is 0.6 %. Glints are 40-50x the body: a 2.7 %
   ring is as deep as the body tone, so this design relies on the glint carry exactly as today's
   does on the scarab. NOT VIEWED on a render; the numbers are a design comparison.
5. **With the true model the budget binds and Detail works again at closest focus**: budget 1.0 ->
   g 0.87 (FWHM 2.57), 1.7 -> g 0.77 (2.47, MTF 0.73 / 0.47 / 0.19, noise x1.64 / x2.41), 3.3 ->
   g 0.64 (2.34), 5.6 -> g 0.53 (2.22).

### 4.2 Why the Gaussian target saturates (DERIVED)

A Gaussian of 0.70 px asks for 0.68 at 0.2 and 0.42 at 0.3 cycles/px whatever the optics. Near life
size (cutoff 0.6) a perfect lens gives 0.59 and 0.39 there: the target is about what the aperture
can do, the gains are 1.2-1.3 and the budget chooses 0.58-0.67 px. At closest focus (cutoff 0.38)
a perfect f/8 lens gives 0.37 and 0.11: the same target asks for 1.8x and 3.7x more than a perfect
lens, the budget cannot be met by any candidate, the widest is used, and the result is set by the
gain cap, the taper and the model error instead of by the owner. A target tied to the aperture's
own diffraction curve asks for the same thing at every magnification.

### 4.3 Measured on the masters (MEASURED)

`optics/delivered.py`: E1 rendered with the restoration off (`STREHL_OPTICAL_RESTORE=off`, master
`05a4ebb2...`) and on (default, `d53c9a0f...`); green of the linear master; on each of the 75
usable in-focus tiles (512 px) the restored power spectrum over the unrestored one is the filter's
power gain ring by ring (both renders hold the same noise). Median over tiles, quartiles within
+-2 %:

| cycles/px | 0.11 | 0.19 | 0.25 | 0.29 | 0.31 | 0.33 | 0.35 | 0.37 | 0.39 | 0.41 | 0.45 | 0.49 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| amplitude gain, default | 1.34 | 1.60 | 1.84 | 2.09 | 2.30 | 2.56 | **2.88** | **2.90** | 2.08 | 1.38 | 1.03 | 0.87 |
| reference-frame S/N (dump) | 190 | 48 | 13 | 4.7 | 2.4 | 1.0 | 0.34 | 0.08 | 0.02 | 0 | 0 | 0 |

- By band (0.1-0.2 / 0.2-0.3 / 0.3-0.4 / 0.4-0.5): x1.47 / x1.86 / x2.55 / x1.08. The render log's
  delivered kernel says x1.49 / x1.97 / x2.90 / x0.54: the picture gets slightly less than the
  kernel in the mid band (the noise gate, the square-root domain) and, past the cutoff, the noise
  is NOT removed (x0.9-1.4 at 0.41-0.49 where the design is zero).
- **The filter's largest gain, 2.9, sits at 0.35-0.37 cycles/px, where a single reference pair's
  S/N is 0.3 to 0.1 and R1 finds no f/8 signal at all.** This is the direct sight of 4.1 point 2.
- True delivered MTF = measured gain x true system: **0.69 / 0.41 / 0.17 at 0.1 / 0.2 / 0.3
  cycles/px** (target 0.91 / 0.68 / 0.42; unrestored 0.53 / 0.25 / 0.076).
- Not a flat control: E1 has no ground (its 40 darkest tiles are as bright as the rest), so the
  noise-only gain is not read here; 4.1's noise figures are the design's.
- **Detail = crisp gives the same bytes as the default on E1** (master `d53c9a0f...` both; the
  log: "CRISP ... target 0.70 px chosen ... designed rise x5.57 -- even the widest target exceeds
  the budget, so it is used"). At closest focus the control has no effect. MEASURED.
- **An engine arm with the physical cutoffs** (`STREHL_OPTICAL_RESTORE_CUTOFF=0.341,0.382,0.440`,
  master `90d834a6...`), the Gaussian target unchanged:

| | default | physical cutoffs |
| --- | --- | --- |
| log, green: designed / delivered noise rise in 0.30-0.50 | x5.57 / x4.79 | **x11.03 / x9.37** |
| measured amplitude gain by band 0.1-0.2 / 0.2-0.3 / 0.3-0.4 / 0.4-0.5 | x1.47 / x1.86 / x2.55 / x1.08 | x1.60 / x2.40 / x3.42 / x1.56 |
| measured peak gain | 2.90 at 0.35-0.37 | 4.45 at 0.33 |
| measured power gain in 0.30-0.50 on the 40 darkest tiles | x4.2 | x8.2 |
| true delivered MTF at 0.2 / 0.3 (gain x true system) | 0.41 / 0.17 | 0.48 / 0.25 |

  The prediction of 4.1 point 3, seen in the engine: a truer model under the same target doubles
  the noise. And in both arms the band past the cutoff, where the design is zero, is not cleaned:
  the picture's gain there is 0.9-1.4 (default) and 1.2-2.0 (physical cutoffs). So the budget's
  own account (a design that is zero past the cutoff) understates the noise the picture receives.
  Two causes are ruled out as the main one: the square-root domain (a numeric test, white noise on
  a textured body through today's gain shape: x0.01-0.04 of the noise power lands in 0.43-0.50;
  x0.29 with dense 20x glints) and the noise gate (next item). Left: the glint carry, whose cap
  splits every glint into a filtered and an unfiltered part (each of E1's usable tiles has 1-5 % of
  its samples above the cap, so the tiles cannot tell), and the kernel's truncation. NOT SETTLED.
- **The noise gate off** (`STREHL_RESTORE_NOISE_GATE=off`, master `6ddf1f53...`): measured gain by
  band x1.54 / x2.03 / x2.88 / x1.10. The kernel's own account in the log is x1.49 / x1.97 / x2.90
  for the first three: the reader of this section agrees with the engine within 3 % where both
  speak (a check of `delivered.py`). The gate takes 5-12 % of the gain on these textured tiles
  (default x1.47 / x1.86 / x2.55) and does not change the band past the cutoff (0.88-1.39 with it
  off, 0.87-1.38 with it on).

- **An engine arm in the direction of the proposal, with switches that exist today**: the physical
  cutoffs and a softer Gaussian, `STREHL_OPTICAL_RESTORE_CUTOFF=0.341,0.382,0.440
  STREHL_OPTICAL_RESTORE_SIGMA=0.85` (master `3428c560...`). The emulation chose 0.85 px as the
  target that gives today's true MTF under the physical cutoff and predicted a designed rise of
  x4.11; the engine's log says x4.13 (x3.51 delivered; today x5.57 / x4.79).

| cycles/px | 0.11 | 0.19 | 0.25 | 0.29 | 0.31 | 0.33 | 0.35 | 0.37 | 0.39 | 0.41 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| measured gain, default | 1.34 | 1.60 | 1.84 | 2.09 | 2.30 | 2.56 | 2.88 | 2.90 | 2.08 | 1.38 |
| measured gain, physical cutoffs + 0.85 px | 1.35 | 1.59 | 1.86 | 2.21 | 2.55 | 2.91 | 2.48 | 1.72 | 1.55 | 1.38 |

  The same gain through 0.27, 5-14 % more from 0.29 to 0.33 where there is still signal, 14-41 %
  less from 0.35 to 0.39 where there is none; power in 0.30-0.50 on the 40 darkest tiles x3.54
  against x4.23 (16 % less). A small, real step in the predicted direction, MEASURED on masters.
  Crops viewed (400 px native at master (8760, 4408), one transform,
  `C:\strehl-scratch\frontier\shared\optics\e1-{off,def,fcphys-s085}-x8760-y4408.png`): both
  restored crops are plainly sharper than the unrestored one, and the arm cannot be told from the
  default by eye, as a 16 % change of the fine noise should not be. The full change (O1-O3) is
  predicted to do more (design x1.6-2.1 in the band against x5.5) because it also takes the
  transfer's shape and moves the taper to where the signal ends.

- **The razor gives no edge-spread** (`optics/edge_esf.py`, the rig night's `edge1`-`edge5` ROIs on
  the E1 masters): the line fit through the rows fails (rms 70-95 px). The crop shows why
  (`C:\strehl-scratch\frontier\shared\optics\e1-off-edge3.png`, 256 x 320 native): the blade's
  edge is a ground bevel covered with bright striations, not a step. So today's overshoot at an
  edge is known from the design only (1.4 %, 4.1), and the edge threshold of the specification
  needs a real knife edge on the rig.

### 4.4 A free-form least-noise response (tried, NOT ADOPTED)

`optics/target_opt.py`: choose the delivered radial response directly, least restored noise subject
to a sharpness requirement, a bound on the point spread's negative ring (every offset within 24 px),
a response that never rises, and the gain cap: a small quadratic programme. With sharpness stated
as the mean response over 0.05-0.35 cycles/px, set to today's (0.514):

| ring bound | MTF at 0.1 / 0.2 / 0.3 | noise power in 0.30-0.50 / everywhere | step overshoot | line spread FWHM, px |
| --- | --- | --- | --- | --- |
| today's default, for reference (ring 0.64 %) | 0.78 / 0.48 / 0.21 | x5.53 / x3.41 | 1.4 % | 2.42 |
| 0.20 % | 0.80 / 0.50 / 0.18 | x2.91 / x2.82 | 1.7 % | 2.54 |
| 0.64 % | 0.99 / 0.46 / 0.11 | x0.67 / x2.25 | 3.4 % | 2.68 |
| 1.50 % | 1.00 / 0.45 / 0.09 | x0.33 / x2.15 | 5.0 % | 2.76 |

The optimum buys its "sharpness" where noise is cheapest: it lifts 0.05-0.15 cycles/px to 1 and gives
up the fine detail (line spread 2.68 px against 2.42). The answer is set by the sharpness
functional, and choosing that is a perceptual question this lane cannot settle. The one useful
reading is the first row: a response held to a 0.2 % ring matches today's MTF through 0.2 with half
the band noise. The specification therefore keeps a one-parameter family with a physical meaning
(4.1) and states the ring as a reported quantity with a bound. (The run ended with an out-of-memory
error on the host on its last, unneeded row.)

## 5. Through-focus as a wavefront sensor

`optics/sa_model.py`: a scalar pupil, W = W20 r^2 + W40 r^4 + W60 r^6 + W80 r^8, hard-edged stop,
monochromatic, on axis; for each aperture the through-focus |OTF|^2 per ring, read as the
measurement reads it: (a) each ring's best focus against B2, (b) B2's focus shift on stopping down,
(c) transfer over diffraction, (d) B2 through-focus width.

**Plant (passes).** A known wavefront (W40 -2.2, W60 +1.3, W80 +0.6 waves, 0.0105 waves/unit) with
noise on every read quantity, fitted from a coarse grid: the coefficients come back different
(-2.90, +2.44, 0.00, 0.0111) but **the wavefront with defocus removed agrees to 0.003 waves rms of
0.079**. The sweeps identify the wavefront's shape, not individual polynomial coefficients (they
trade along a ridge); the defocus scale comes back within 6 %.

**The R1 sweeps (fails).** Best three-term fit: chi-square 1235 over about 140 values (ring focus
134, aperture shift 431, transfer 633, width 38):

| Quantity | measured | best symmetric model |
| --- | --- | --- |
| B2 focus against f/5.6: f/6.3, f/7.1, f/8, f/11 | -28, -42, -48, -63.5 units | +1, +12, +12, -5 |
| transfer over diffraction at 0.19-0.31: f/6.3, f/7.1, f/8 | 0.45-0.50, 0.65-0.67, 0.83-0.90 | 0.84-0.89, 0.98-0.99, 0.99-1.00 |
| B2 width: f/5.6, f/6.3, f/7.1, f/8 | 92, 99, 93, 104 units | 57, 52, 62, 78 |
| f/5.6 ring focus at 0.29, 0.33, 0.37, 0.41 | -7, -16, -28, -50 units | -5, -8, -30, -72 |

A rotationally symmetric wavefront reproduces the one thing that first suggested spherical
aberration (wide open, fine detail focuses 30-50 units from mid detail) and none of the rest. In
particular the sign: with any such wavefront, stopping down moves the focus AWAY from where the
wide-open fine detail focuses; measured, it moves TOWARD it (f/8 focuses where f/5.6's 0.41 ring
does). And the transfer the outer zone costs (f/7.1 at 0.66 of diffraction, f/6.3 at 0.47) is far
more than any smooth symmetric wavefront that fits the focus data predicts. With section 2's
direction-dependent focus (22 units between the two directions wide open) the lens at closest focus
is not described by spherical aberration alone: whatever the outer zone does (the teleconverter is
the obvious suspect, UNVERIFIED), a low-order symmetric error with a uniformly lit pupil does not
reproduce it. Section 1.9 gives one reason the model may be too simple: the target's glints light
the outer zone less than the centre.

**What a sweep identifies, and what it does not.**
- Identified without knowing the object (each ring's through-focus curve has an object-free
  shape): the diffraction cutoff (ring of minimum through-focus width = half the cutoff; 1.5), the
  defocus scale in waves per focus unit (0.0106 at the f/5.66 pupil edge), each ring's and each
  colour's best focus, the aperture focus shift, the two directions' focus split, the excess
  through-focus width (1.0-1.1x diffraction at f/8, 1.2x at f/7.1, 1.6-1.8x at f/5.6: a direct,
  object-free aberration gauge), and the wavefront's symmetric shape IF the lens has one.
- Not identified: the amplitude of the transfer (the object's spectrum multiplies it), unless a
  second aperture of the same scene or a known target is added. An ordinary stack is a
  through-focus sweep of every in-focus tile at one aperture, so it gives all of the first list for
  free and none of the second.
- Predicting the transfer from a wavefront fitted to the focus data (phase diversity as a model)
  FAILS here with a symmetric wavefront to r^8 and a uniformly filled pupil: it predicts 0.98 for
  f/7.1 where 0.66 is measured (0.69 if the glint deficit of 1.9 is the object's). The model was
  not re-run with an under-filled outer zone, so this is NOT a refutation of the approach, only of
  this model on this target. The transfer has to be measured as a ratio against a reference
  aperture on a target that fills the pupil.

## 6. Depth edges and glints

Read: `experiments/fixes-2026-12-09/edges.md` (author-run there too). Its findings stand and are not
re-measured here: against the best RAW group the restored master keeps MORE B1 / B2 than fold-only
on tiles that straddle depth, on four subjects, so there is no restoration loss at depth edges to
fix; the audit's pair-83 drop is the glint layer drawing one in-focus glint about 1 px wide (a mean
of several near-focus frames 0.3 px apart); the noise gate it built is now the default.

What remains, from this lane's numbers:

1. **The restored point spread's negative ring is the glint problem.** The glint carry filters the
   layer capped at 4x the local body and adds the excess back unfiltered, so beside every glint
   the filter still sees a step of up to 4x the body. The record of 2026-12-04 measured the
   consequence on the scarab (13.5 % of the samples 3-8 px outside glints darkened by half at cap
   4). The ring's depth is a property of the delivered response and belongs in its design: 0.6 %
   of the peak for today's response at closest focus, 2.7 % for the aperture family at equal
   sharpness, 4.6 % if only the model were corrected (4.1). A bound on it, checked on the delivered
   kernel, is what would let the cap rise or the carry go.
2. **The carried peak is never sharpened while its flank is** (edges.md: +0.033 at the pair-83
   streak). With a ring-bounded response the carry could be limited to samples the filter would
   otherwise push below zero, and the rest of a glint restored like everything else. UNTESTED.
3. **Wide open, "in focus" is not one plane** (1.3): at f/5.6-f/6.3 the fine bands of a tile peak
   2-4 planes from its mid bands. The election pools focus evidence across bands, so it takes some
   bands off their own peak, and one global kernel cannot know which. At f/7.1 the spread is 8
   units (under one plane), at f/8 none: not a problem at the recommended apertures. For the fusion
   lane if f/5.6-f/6.3 is ever wanted.
4. **A site-scale pattern in long-exposure reference frames** (1.8) reaches the picture at 12-30 %
   of its power and is brightest where there are bright samples: for the exposure and fusion lanes.
5. The log line "highlight guard covers 71 % of the frame" (E1; 64 % overexposed, 23 % butterfly,
   5 % scarab) describes the guard that the carry replaced; with the carry on (the default) no
   sample is held back by it. The line misleads; the number is not a loss.

## Not settled

1. **How much of the transfer loss wider than f/8 is the lens** (1.9). The R1 target's contrast is
   carried by glints that fall 4 / 15 / 26 % behind the body at f/7.1 / f/6.3 / f/5.6; at f/5.6,
   15-19 % of that is under-fill or a wide veil. The f/7.1 figures move by 3-4 %, the f/5.6 ones
   by up to a quarter. Needs the ladder on a target without glints.
2. **Everything away from closest focus.** R1 is one lens state. At mid focus f/5.6 shows the same
   deficit against f/8 on the butterfly pair (3.4: 0.6-0.7 of f/8's contrast power where diffraction
   would give 1.2-2.0), a weak check that cannot say how much of it is the lens. The second anchor
   of N_eff / N, the transfer tables there, and whether f/7.1 keeps its advantage, are open.
3. **Red and blue.** R1's reductions are green only. E1's dump says red is diffraction-limited at
   f/8 and green and blue are not; no aperture ratios exist for them.
4. **f/8's own field shape**, and so whether a field map is ever needed at the working aperture
   (section 2: the f/11 reference did not fit its sweep).
5. **What the lens's outer zone does** (section 5). No symmetric wavefront to r^8 with a uniformly
   lit pupil reproduces the sweeps; an under-filled outer zone on this target and two zones with
   two foci (1.3) would go some way. Not modelled. The converter is a suspect, untested.
6. **The site-scale pattern in the overexposed capture's reference frames** (1.8): its cause
   (repeating member displacement or the exposure ladder's hand-over) is argued, not shown.
7. **Why the picture keeps gain past the cutoff** (4.3): not the square-root domain and not the
   noise gate (both tested); the glint carry's cap and the kernel's truncation remain, untested
   for want of a tile without glints.
8. **The look.** No rendered picture of the proposal exists (it needs the engine change); every
   figure for it is a design computed on measured spectra, checked only through the engine arms of
   4.3. Edge overshoot has no measured baseline (the razor is no edge).
9. Nothing in this record has had an independent review.

## Rig requests

- 01:45, in `requests.txt` (granted: the root's sequence takes dense f/8, f/5.6 with 60 units more
  toward lower positions, and f/7.1, positions 56140..56860 step 6): add f/7.1 to the dense
  through-focus sweeps. The cutoffs quoted in that line were preliminary (see 1.1).
- For a later night, not filed tonight (each is a calibration, not a subject capture):
  1. **A transfer ladder on a target that fills the pupil** (plain matte paper, flat, no glints) at
     closest focus: f/5.6, f/7.1, f/8 and f/11, four-shot, equal DN, 40 planes of 8 units centred
     on each arm's own B2 best focus (so f/11's 195-unit curve fits), the first arm repeated last.
     Settles what share of 1.2's transfer loss is the lens (1.9), f/8's own field shape (section
     2) and the per-channel tables.
  2. The same ladder at one mid focus position (about 22,600, the butterfly's): how aberrated
     f/5.6 and f/7.1 are there (1.7 point 4 and 3.4), and the second anchor of N_eff / N (O1).
  3. With the 2x converter off, one aperture pair at one focus position: whether the outer-zone
     loss belongs to the converter (section 5). Only if the owner is willing to change the set-up.
  4. **A clean edge** in the frame of the ladder (a backlit razor blade's cutting edge, or a
     chrome-on-glass edge), slanted about 5 degrees to the sensor rows, for the edge threshold of
     O3 and an absolute transfer that needs no reference aperture.

## Specification

Seven items. O1, O2 and O3 are one change: each alone makes the picture worse or does nothing (4.1,
4.3). O4 is the aperture. O5 to O7 are measurements and diagnostics that cost nothing at render.
Nothing here is implemented. Code anchors: core `crates/strehl-core/src/optical-restore.rs`
(`fit_cutoff` :389, `fit_cutoff_joint` :437, `cube_root_cutoff` :533, `ChannelModel::new_with_gather`
:667, `system_mtf` :717, `target` :727, `design_response` :752, `gain_at` :758, `choose_sigma` :878,
`kernel` :937); CLI `crates/strehl-cli/src/merge_cmd/optical-restore.rs` (`restore` :2003,
`choose_cutoffs` :2723, `store_fit` :2816, `stand_in` :2858, the `cutoffs` module, `convolve` :1758
on the device).

### O1. The cutoff comes from the lens state, the fit becomes a check

- **Now.** One diffraction cutoff is fitted per stack over 0.20-0.49 cycles/px on a grid from 0.40
  to 0.90. At closest focus it reads 12-14 % high (1.7), red cannot go under the floor, f/5.6
  stacks run to the ceiling and take one stored constant, and a stack whose frames disagree
  cannot be fitted at all (1.8).
- **Model.** `fc(channel) = pitch / (lambda x N x r)`, with `r = N_eff / N` a property of the lens
  and its focus position only. Anchors on the owner's lens with the converter: r = 2.30 at focus
  62,700 (1.1; an independent measurement of November, N_eff 13.1 at f/5.6, gives 2.32); r between
  1.39 and 1.51 at focus 22,660 (the butterfly's f/8 stack: joint fit 0.632, green's own 0.600,
  cube root 0.582; which of the three is right is UNVERIFIED).
- **Measured** without an object model, on green, from any through-focus sweep of in-focus tiles:
  the cube-root zero of the in-focus spectrum (the engine's `cube_root_cutoff`, within 4-6 % at
  closest focus) and the ring of least through-focus width (half the cutoff, 1.5). A row is stored
  when the two agree within 10 %.
- **Stored** in a new `lens-state.json` beside `optical-cutoffs.json`: lens and converter (EXIF),
  focus position, r, method, tiles, date, source capture. Looked up by linear interpolation of r in
  focus position between rows of the same lens; further than 5 % of the travel from any row, the
  stack's own estimate is used as today.
- **Engine.** `choose_cutoffs` takes the lens-state value first. The per-stack joint fit stays as a
  check and is logged, with a warning when it differs by more than 10 %. Its grid floor goes from
  0.40 to 0.15 and its window ends at the last bin whose reference S/N is at least
  `MIN_REFERENCE_SNR`, so a pattern past the cutoff (1.8) cannot bend it. Wavelengths stay 600 /
  535 / 465 nm (E1: red ends at 0.345, green at 0.39-0.40, blue keeps a tail to 0.49).
- **Switch and arm.** `STREHL_OPTICAL_RESTORE_CUTOFF_SOURCE=fit|lens-state`, default `fit` until
  O3 is in. The arm exists today: `STREHL_OPTICAL_RESTORE_CUTOFF=0.341,0.382,0.440` on E1 (4.3).
- **Accept** when E1 and M1 take green within 5 % of 0.382, the overexposed capture takes the same
  value as E1 without a fit, and the butterfly's f/8 cutoff moves by under 5 %.
- **Cost** none at render. **Risk**: a wrong row mis-restores every stack at that lens state; the
  per-stack check is the guard. **Falsified** if clean stacks' own model-free cutoffs disagree
  with the table by more than 10 %.
- **Must not ship alone**: with today's target it doubles the noise at closest focus (x11.0
  designed, x9.4 delivered against x5.6 and x4.8; measured gain on the darkest tiles x8.2 against
  x4.2).

### O2. The lens's measured transfer in the model

- **Model.** `H = Q(f) x MTF_diff(f / fc) x sinc x sinc x M(f)`, with `Q` a table in 0.02-cycle
  rings to the cutoff, per channel, per lens state (lens, converter, aperture, focus position).
  Measured at closest focus above 0.15 cycles/px (1.2, bounds from 1.9): f/8 0.83-0.87, f/7.1
  0.65-0.69, f/6.3 0.45-0.55, f/5.6 0.33-0.50. The channels differ: on E1 at f/8 (1.7) red holds
  its diffraction curve from 0.11 to 0.27 cycles/px while green falls to 0.82 and blue to 0.77 of
  theirs over the same span (DERIVED, power-law object).
- **Measured** by a transfer ladder, once per lens state: two four-shot through-focus sweeps of a
  flat matte target at equal DN, one at the working aperture and one at a reference aperture
  (f/11 at closest focus; in general the aperture whose cutoff is 0.25-0.30 cycles/px), 30 planes
  each over at least +-1.2 B2 widths of the REFERENCE (R1's f/11 curve did not fit in its sweep),
  about 6 minutes for the pair at 0.5 s. Reduction: `optics/r1_transfer.py` and `r1_model.py`
  (tiles valid in both arms, each tile shifted to its own B2 best focus, ring fits):
  `Q = [MTF_diff,ref / MTF_diff,work] x sqrt(S_work / S_ref)` up to 0.85 of the reference's cutoff,
  the last value held above (Q is flat above 0.15 in every arm measured; the hold is DERIVED and
  flagged in the row).
- **Three checks the reduction must pass before a row is stored.**
  1. The reference is diffraction-limited by its own, object-free signs: cube-root cutoff and
     least-width ring agree within 10 %, and its through-focus width is within 10 % of the
     diffraction width at the fitted defocus scale (1.5).
  2. The target fills the pupil: glints (local maxima above 8x the median) hold their flux over the
     body between the two apertures within 5 %, or there are none (1.9). The R1 print fails this
     for f/5.6 and f/6.3 and passes it for f/7.1 (4 %) and f/11.
  3. A repeat of the working sweep reproduces the ring powers within 7 % (R1's repeat: 1-7 %).
  Plain matte paper, unglazed ceramic or a toner-printed noise pattern are the candidates;
  UNTESTED.
- **Stored** in the lens-state row: `q[channel][25]`, optional 3 x 3 zone and two-direction tables
  (O5), the three checks' numbers.
- **Engine.** `ChannelModel` gains `aberration: Option<Vec<f64>>`, a per-bin table beside
  `transfer`, multiplied into `h` in `new_with_gather` and into `system_mtf`. Absent, it is 1 and
  the bytes are today's.
- **Accept** when (a) the path from table to pixels holds: three crops of one object at two
  apertures restore to the same signal spectrum within +-10 % in power from 0.09 to 0.31 cycles/px
  (prototype 1.6: +2 to +21 %; engine model: 0.24 to 1.5); (b) on a rendered stack at a measured
  lens state, measured gain (`optics/delivered.py`) x table equals the design's delivered MTF
  within 10 % at 0.1, 0.2, 0.3.
- **Cost**: 6-15 minutes of rig time per lens state, none at render. **Risks**: the object (1.9);
  a row used at another magnification (rows are not carried further than 5 % of the travel).
  **Falsified** if two pupil-filling targets give tables more than 10 % apart.

### O3. A target tied to the aperture, and a budget that binds

- **Target.** `T(f) = MTF_diff(f / fc)^g`. g = 1 is what a perfect lens of this aperture delivers
  with the photosite aperture removed: no step overshoot, a point spread without a negative ring.
  g below 1 is sharper than a perfect lens and rings in proportion (4.1).
- **Control.** Detail keeps its three words and its number, and they keep their meaning (a budget
  on the restored noise power in 0.30-0.50 cycles/px): natural = g 1; safe = the smallest g, from
  1.30 down to 0.35 in steps of 0.01, whose designed rise is within 1.7; crisp = within 3.3; a
  number = that budget. `choose_sigma` becomes this search; the candidate loop and the log line
  stay.
- **Two bounds computed on the delivered kernel at design time** (a 128 x 128 transform a
  candidate): the point spread's deepest negative value at most 1.5 % of its peak, and the step
  overshoot at most 0.5 %. A candidate that breaks either is skipped. The log reports g, delivered
  MTF at 0.1 / 0.2 / 0.3, the rise, the ring and the overshoot.
- **Taper.** From 0.85 of the cutoff, or from the frequency where the modelled S / (S + N) falls
  under one half if that is lower, to zero at the cutoff: no gain is spent where the signal is
  below the noise (today 2.9 at 0.35-0.37 on E1).
- **The budget's own account must include the band past the cutoff as the picture receives it**
  (4.3: gain 0.9-2.0 there where the design is zero). Either the filter is applied so that the
  band is really cleaned, or the rise is counted with the measured leak. To be settled at
  implementation with `delivered.py` on a ground tile.
- **Where O2 has no row** the target is still the aperture family with Q = 1: at mid focus the
  Gaussian of 0.67 px that the budget picks today on the butterfly (0.70 / 0.45 at 0.2 / 0.3) lies
  between g 0.71 and g 0.93 of that aperture, so the rendition moves little.
- **Accept at closest focus** (E1, M1, with O1 and O2), at "safe": delivered noise rise in 0.30-0.50
  at most 1.7 (today x3.8-7.3); line-spread width at most 3 % over today's (2.42 px by design);
  true delivered MTF at 0.2 at least 0.95 of today's (0.41 measured); crisp and safe give different
  bytes. Design prediction (4.1): g 0.77, MTF 0.73 / 0.47 / 0.19, rise x1.64, whole-plane noise
  x2.41 against x3.41. **Edge**: the edge-spread of the rendered master across a clean knife edge,
  restoration on against off: overshoot at most 0.5 % of the step (today's design: 1.4 %). The E1 /
  M1 razor cannot serve (4.3: a striated bevel, no step); a backlit blade or a chrome-on-glass edge
  at the working lens state is needed first, and `optics/edge_esf.py` is the reader.
  **Texture at matched noise**: B2 power on the usable tiles at least 0.95 of today's while the
  power in 0.30-0.50 on flat ground is at most half of today's. **Glints**: the share of samples
  3-8 px outside glints darkened by half must not exceed today's (13.5 % on the scarab, cap 4).
- **Accept at mid focus** (butterfly f/8, the scarab): delivered MTF at 0.2 and 0.3 within 5 % of
  today's at "safe", rise not above today's.
- **Cost**: design time only. **Risk**: at closest focus the picture loses the 0.32-0.36 band that
  today's filter lifts (S/N 6 to 1 there) and gains a deeper ring at points; the owner may prefer
  today's grit. **Falsified** by the owner's side-by-side crops at matched noise, or by the glint
  measure rising.

### O4. Aperture

PENDING tonight's dense stacks; see 3.5.

### O5. Field map: measure before building

- The ladder's reduction reports Q by 3 x 3 zone and by direction from the same captures
  (`optics/r1_field.py`). Build a spatially varying restoration only if the zones differ by more
  than 5 % in amplitude at the working aperture.
- Evidence so far: f/7.1 against f/8 is flat to +-1.2 % across the field; f/8's own field shape is
  not settled (the f/11 reference did not fit its sweep); f/5.6 varies +-12 % and 13-20 % between
  directions, with one quadrant worse than the others.
- Design if it is needed: one kernel per zone (at most nine), each tile filtered with the kernels
  of its nearest zones and blended bilinearly between zone centres, in the device convolution;
  cost at most twice the restoration's convolution in the overlap bands (the restoration is 4-6 s
  of a render today).

### O6. A diagnostic: coherent power past the cutoff

From the spectra the restoration already has: the reference cross-spectrum summed from 1.05 fc to
0.49 cycles/px over that from 0.10 to fc. E1: zero or below in red and green. The overexposed
capture: 2e-4 green, 1.2e-3 red, and 65 % of its tiles positive. Log it; warn above 1e-4 ("the
reference frames carry a pattern at the scale of single photosites"). No pixel changes, no cost.

### O7. An aberration gauge for the calibration's aperture comparison

The through-focus width of B2 over its diffraction width (from the cutoff and the defocus scale):
1.0-1.1 at f/8, 1.2 at f/7.1, 1.6-1.8 at f/5.6 at closest focus. It needs no object model and no
second aperture, and tells the owner at calibration whether the outer zone of the chosen aperture
is working. (A target whose glints under-fill the pupil lengthens it too: 1.9.)

### Kernel size

At closest focus the kernel is at its 32-px cap and delivers 0.91-0.93 of the designed gain in
0.25-0.40 (0.97-0.98 at mid focus). With O1 and O3 the response no longer has its steepest part at
the taper. Accept a delivered share of at least 0.95; if it is not met, raise `MAX_RADIUS` to 48
(2.2x the convolution's work on the device) for those stacks only.

## Files

Scripts (`experiments/frontier-2026-12-10/optics/`):

| Script | What it does |
| --- | --- |
| `r1_transfer.py` | ring method on the R1 reductions: per-tile B2 fits, pooled through-focus curves per ring |
| `r1_model.py` | f/11 cutoff, object spectrum, lens transfer per aperture, signal ratios, the engine's `fit_cutoff` emulated |
| `r1_field.py` | aperture ratios, focus shifts and direction split by image radius and quadrant |
| `boot_ratio.py` | bootstrap over tiles of the aperture ratios |
| `arm_ratio.py` | the same comparison on any reduced sweeps, without a tile class |
| `crops_restore.py` | real crops restored with the engine model and with the measured transfer |
| `glint_fill.py` | control: do the target's glints fill the pupil at every aperture |
| `sa_model.py` | pupil model with a symmetric wavefront: plant and fit of the through-focus readings |
| `render.py` | one engine render under the desktop's settings, holding `render.lock` |
| `dump_analyse.py`, `dump_pair.py` | readers of `STREHL_OPTICAL_RESTORE_DUMP` |
| `delivered.py` | the restoration's gain measured on rendered masters |
| `target_family.py`, `target_e1.py`, `target_opt.py` | target families: model lenses, E1's measured spectra, free-form design |
| `edge_esf.py` | edge-spread reader (found no usable edge on E1) |
| `dense_reduce.py`, `dense_watch.py`, `dense_analyse.py` | tonight's dense stacks: reduction at 256- and 64-px tiles, comparison of apertures |

Small results are in `optics/results/`. Crops for the root are in
`C:\strehl-scratch\frontier\shared\optics\`.
