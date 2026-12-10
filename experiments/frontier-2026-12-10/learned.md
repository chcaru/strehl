# Learned finishing from the stack's own halves (frontier-learned-2026-12-10)

Lane of the [frontier research](README.md). Question: can a small network, trained with no outside data on
the two independent half-stack masters a focus stack already yields (odd planes, even planes), denoise or
restore the master better than the engine's linear restoration, without inventing texture?

Labels: **MEASURED** (number from a command in this record), **VERIFIED** (a control with a known answer
passed), **DERIVED** (follows from measured numbers), **ARGUED**, **UNVERIFIED**.

Nothing here changes the engine. Scripts: [`learned/`](learned/). Scratch (deleted at the end):
`C:\strehl-scratch\frontier\learned\`. Crops kept: `C:\strehl-scratch\frontier\shared\learned\`.

## Setup

- Engine `C:\strehl-scratch\frontier\bin\strehl.exe` (3fa3a84c3, release), desktop render settings through
  [`learned/render.py`](learned/render.py) (the fusion lane's driver; private cache and alignment maps,
  `render.lock` held per render, nothing written into a capture folder: checked).
- Half-stack masters: `STREHL_FRAME_PARITY=odd|even`; "fold only" adds `STREHL_OPTICAL_RESTORE=off`
  (which also drops the glint layer); "restored" is the default pipeline on that half. Float linear BT.709
  masters, 9504 x 6336. [`learned/batch.py`](learned/batch.py).
- Stacks: butterfly f/8 `stack-1796648455445-2293` (99 planes), green scarab f/5.6
  `stack-1796268703331-23913` (182 planes), and chunk 2 of tonight's dense stack of the new scarab's head
  (`caps\stack-1796900324430-8919`, 31 planes at step 6, f/8, 1 s, ISO 100).
- PyTorch 2.11 + CUDA on the RTX 5090, shared with the other lanes' renders.
- Split in space: 1024 px blocks; block (by, bx) is a TEST block when (by + bx) % 3 == 0 (18 of 54), a
  TRAIN block otherwise. Training crops lie inside train blocks; every score is read inside test blocks.

## The network and the loss

- Bias-free CNN (Mohan et al. 2020, "Robust and interpretable blind image denoising via bias-free
  convolutional neural networks"): 10 layers of 3 x 3 convolutions, 48 channels, ReLU, **no bias anywhere**,
  last layer starting at zero. 168 912 weights; receptive field 21 px; 170 k multiply-adds per pixel.
- It works in noise units, pixel by pixel: **z = x + s~ net(x / s~, rho)**. s~ = sqrt(k (level + r)) is a
  smooth noise sd map: the pair's block scale k (below) times the input's own luminance under a 33 px box
  (wider than the receptive field). rho is one more input channel: the pixel's own noise sd (level under
  3 x 3) over s~, about 1 everywhere and higher on a bright texel. By construction: scaling picture and
  noise together scales the output (exposure, units and the fold's gain cannot matter); a change of noise
  level (half-stack to full stack) is a change of s~, not of the network; no input holds a pixel of the
  other half.
- Two formulations failed on the way, and the reasons are worth keeping (MEASURED, training logs):
  (a) picture and noise map as six channels with each training crop scaled by its median noise sd: on the
  scarab, where two thirds of the frame is ground, a crop scaled by the ground's noise holds a subject
  thousands of units high, and the network never left the identity (held-out loss 2.1175 against 2.1175
  for no correction after 2000 steps); (b) the picture in noise units alone, with no reference channel: a
  bias-free network is scale-equivariant, so it cannot know where "one noise sd" is; it learned on the
  noisy pairs (synthetic, scarab) and stayed at the identity on the butterfly (2.1598 against 2.1598 after
  1500 steps). rho is the reference: the network's thresholds are weights on it.
- Noise2Noise (Lehtinen et al. 2018): input one half, target the other, both directions. Loss: mean over
  channels and over the pixels where the halves agree of ((f(x, s) - y) / s_T)^2, in linear light, s_T the
  target half's noise sd with its level taken from the input. The weight depends on the input and on
  smooth block maps, not on the target's noise, so the minimiser is the conditional mean of the clean target
  given the input. No variance-stabilising curve is
  applied to the target (a curve applied to a noisy target moves its mean); glints do not dominate because
  the weight is their own noise variance and because the mismatch mask (below) takes the changing ones out.
- "Restore" variant: the target is the other half after the engine's restoration. If the restoration were a
  linear operator R, the target R(S + n) = R S + R n has zero-mean noise given the input half, so the
  minimiser is the conditional mean of the restored clean picture: a learned, denoised deconvolution
  (DERIVED). The engine's restoration is not strictly linear (noise gate, clip, glints carried), so where
  those act the target's mean is the mean of the gated result, and the network learns the gate's average
  behaviour, not a better deconvolution (ARGUED).
- Training: Adam, one-cycle to 1e-3, 6000 steps of 32 crops of 128 px, flips and transposes;
  [`learned/train.py`](learned/train.py). About 4 minutes on the shared card.

## What the two halves actually differ by

The whole idea rests on "the halves are the same picture with independent noise". They are not.

Commands: `python learned/pair.py <fold-odd> <fold-even>`, `learned/shift.py`, `learned/diffstat.py`,
`learned/diffreg.py` (all on the fold-only halves).

| pair | subject pixels where the halves differ by more than 4 to 6 noise sd | share of the half-difference energy those pixels hold (green, high-passed) | one half's noise sd over the level, green, by level decile (darkest .. brightest) | offset between the halves |
| --- | --- | --- | --- | --- |
| butterfly f/8, 99 planes | 15.0 % | 92.6 % | 2.6, 2.2, 2.0, 1.5, 1.3, 1.2, 1.3, 1.5, 1.7, 1.7 % | 0.001 px, scale 9e-7 |
| green scarab f/5.6, 182 planes | 15.1 % | 98.1 % | 4.1, 3.2, 2.6, 2.2, 2.2, 2.7, 3.5, 4.1, 4.4, 3.6 % | 0.009 px, scale 2e-6 |
| dense chunk (new scarab head), 31 planes at step 6 | 1.4 % | 5.7 % | 1.3, 0.6, 0.5, 0.4, 0.4, 0.4, 0.4, 0.4, 0.4, 0.3 % | under 0.05 px (gauge under-reads here) |

All MEASURED. What they say:

- **In an ordinary stack the halves are different pictures where it matters.** On both production stacks
  about 15 % of the subject's pixels hold 93 to 98 % of the energy by which the halves differ, and there the
  difference is many times what noise allows. The crops (`shared\learned\diag-*`: odd | even | ... |
  odd - even x 8) show what it is: glints on iridescent scales and wet-looking cuticle that change from one
  plane to the next, and patches where the two halves elected planes of different sharpness. It is not
  misregistration: the two halves are aligned by separate solves and still sit within 0.01 px of each other
  (planted shift of (-0.05, +0.10) px read back as (-0.051, +0.102) on the butterfly, (-0.049, +0.101) on
  the scarab).
- First signs, before the mask existed: at a fixed level the half-difference variance per unit level rises
  up to 150 x from the smoothest to the most detailed quarter of 32 px cells and spans 300 x overall
  (`diffstat.py`); a fold that averages at most 49 planes cannot change the noise variance by more than
  49 x, so at least 6 x of the largest differences is not sensor noise (DERIVED). A regression of the
  difference on the picture's own detail and gradients explains 21.3 % of it (placebo with the regressors
  taken 64 px away: 0.5 %) (`diffreg.py`).
- **A dense stack's halves are the same picture.** With planes 6 focus units apart the mismatch falls to
  1.4 % of the subject and 6 % of the energy, and what is left has a Gaussian tail (kurtosis 3.85). That is
  the pair Noise2Noise assumes. It is also a pair with almost nothing to remove: 0.3 to 0.6 % noise.
- **The noise that is left to remove is small.** Where the halves agree, one half carries 1.2 to 2.6 %
  (butterfly) or 2.2 to 4.4 % (scarab) of the level as noise over the whole band; the full stack about
  1 / sqrt 2 of that. The scarab is the noisier picture at every level.

Consequences for the method, all adopted below:

1. A mismatch mask (`lib.mismatch`): |high-passed odd - even| over sqrt 2 noise sd, largest channel, rms
   over 3 x 3, ramp from 4 to 6, grown 4 px. Those pixels are left out of the loss, the network's
   correction is multiplied by (1 - mask) in use ("the network acts only where the halves agree"), and the
   scores are read at least 16 px away from them. Without the mask the network learns to dim and reshape
   glints toward their average, and the audit's tile sums, which glints dominate, call that denoising: the
   first run read "risk 0.63 to 0.72" on the butterfly's subject against a linear bound of 0.92 to 0.99,
   and the network's change was concentrated on glints (`shared\learned\diag-*`, last panel).
2. A noise model instead of a noise map: variance = k (level + r), level = luminance (3 x 3 box), r = the
   read-noise level fitted from the pair, k per channel per 16 px block = robust (median) scale of the
   high-passed half-difference (`lib.noise_model`). A mean-square map reads glints as noise (5.5 x too high
   at the 90th percentile of butterfly subject pixels, 13 x at the 99th).
3. The level in the network's map comes from the input half alone (`lib.sd_from`). See the leak below.

## Instruments and their controls

**Score** ([`learned/score2.py`](learned/score2.py)). Each 1024 px test block of each picture is band-passed
in the Fourier domain (the audit's B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.50 cy/px and its 0.02 cy/px rings,
axis bins out) and returned to pixels; sums run over pixels at least 16 px from any mismatch, 64 px inside
the block, in contrast units (divided by the local level squared). With X the input half, Y the other half
and Z an estimate made from X:

- S = sum Xb Yb (what the halves share), N = sum (Xb - Yb)^2 / 2 (one half's noise);
- **kept** = sum Zb Yb / S: signal amplitude kept;
- **risk** = (sum (Zb - Yb)^2 - N) / N: an unbiased estimate of MSE(Z, clean) / MSE(X, clean), because Y's
  noise is independent of Z. 1 = the input, 0 = perfect. It charges lost signal and invented structure
  alike. `10 log10(1 / risk)` is the gain in dB;
- **rho** = (sum Zb^2 - kept^2 S) / kept^2 / N: the noise left at matched signal amplitude (a linear filter
  reads about 1): the "SNR at matched detail" number;
- linear oracles from the same sums: the Wiener risk with one filter per stratum, and with one filter per
  stratum and block: what the best LINEAR filter could do knowing the spectra perfectly.

How it can be fooled: (i) where the halves differ by picture, N is not noise and an estimator that regresses
toward the other half reads below 0 (hence the mask; the `mismatch` rows are printed but are not denoising
scores); (ii) fixed pattern that both halves share counts as signal, so keeping it is rewarded; (iii) the
ground's sums are dominated by hot photosites.

**Synthetic control with a known clean picture** ([`learned/synth.py`](learned/synth.py)): the butterfly
half reduced 3 x as the clean picture, plus two independent draws of planted noise made in "camera" channels
(variance G raw + R^2), carried through a colour matrix and correlated between neighbours. Everything else is
the real code path: train on the pair, apply, score from Y alone, and compare with the true error against
the clean picture.

| synthetic, body pixels (B1 / B2 / B3) | risk estimated from the other half | TRUE risk against the clean picture |
| --- | --- | --- |
| network | 0.678 / 0.596 / 0.696 | 0.680 / 0.597 / 0.700 |
| DCT filter (16 px patches) | 0.960 / 0.897 / 0.999 | 0.954 / 0.896 / 1.000 |

VERIFIED: the score reads the true error to the third decimal. The noise model reads the planted sd at
0.965 (median; 5th to 95th percentile 0.76 to 1.22) although the planted model is not its model, and marks
0.21 % of a pure-noise pair as mismatch.

**The control failed first, and that was the finding.** The second version of the noise map took its level
from the mean of the two halves through a 3 x 3 box. The network learned to read the other half's noise out
of the map: estimated risk -0.78 / -0.69 / 0.39 on the synthetic body, true risk 1.015 / 0.965 / 0.702. A
map that holds a pixel of the target hands the network its target. Fixed by taking the level from the input
alone; the table above is after the fix. This is the trap for any product version: **whatever the fold hands
the network besides the picture must be free of the other accumulator's pixel noise** (a per-block scale is;
a per-pixel half-mean is not).

**The audit's tile score** (`learned/score.py`, 256 px tiles as in `audit-2026-12-08/capture/bands.py`) was
the first instrument. It is correct on the synthetic pair (estimated 0.913 / 0.879 / 0.929, true
0.913 / 0.880 / 0.931 with the first map) and wrong on real halves, for reason (i). Kept for the record;
no number below comes from it.

**Classical baseline with the same information** ([`learned/dct.py`](learned/dct.py)): sliding-window DCT,
16 px patches at stride 2, in an opponent colour space; hard threshold, then an empirical Wiener stage with
the first stage as pilot (the two-stage scheme of BM3D without the block matching; Yu and Sapiro 2011 for
the one-stage form). It knows the same noise map and, per coefficient, the noise's colour measured from the
half-difference; its two thresholds are tuned on train blocks against the other half with the network's own
loss; the same mismatch guard. 8 px patches were worse (synthetic body risk 0.979 / 0.950 / 1.109).
