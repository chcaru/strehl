# Learned finishing from the stack's own halves (frontier-learned-2026-12-10)

Lane of the [frontier research](README.md). Question: can a small network, trained with no outside data on
the two independent half-stack masters a focus stack already yields (odd planes, even planes), denoise or
restore the master better than the engine's linear restoration, without inventing texture?

**Headline.** A small bias-free network trained on a stack's own two half-stack pictures (Noise2Noise, no
outside data, 4 minutes of the GPU per stack) removes, at unchanged detail (signal kept 0.997 or better),
23 % of the noise power above 0.30 cy/px on the butterfly (f/8, 99 planes) and 35 % on the green scarab
(f/5.6, 182 planes): 1.1 dB and 1.8 dB, 27 % and 42 % in their dark thirds, 6 % and 18 % between 0.15 and
0.30 cy/px, nothing below. The classical filter given the same information (two-stage DCT) removes 8 % and
21 % and does harm in places; no linear filter removes more than 2 %. But it may act only where the two
halves are the same picture, and in an ordinary stack they are not: 15 % of the subject's pixels hold 93 to
98 % of the energy by which the halves differ (glints that change from plane to plane, a different plane
elected), and keeping the network away from them leaves it half of the subject and a sixth of its bright
third. The noise it works on is 1.0 to 1.4 % rms contrast in the full stack, and at native scale its picture
cannot be told from its input. It passed the hallucination tests (no planted detail came out above its
amplitude; pure noise comes out flatter) but thins faint detail of a kind the stack has not shown it, by 5
to 25 % at one noise sd. Before the engine's restoration it would lower the delivered noise above
0.30 cy/px to 0.77 x and 0.66 x of the engine's on those pixels (derived, not measured); after the matched
fold the fusion lane proposes it would add an estimated 0.6 to 1.5 dB to that fold's 3.0 to 3.6 dB.
**Verdict: do not propose it now** (see "Verdict"); the specification is kept on file with the measurements
that would reopen it.

Two instrument faults were found and fixed on the way, both of which made a learned stage look better or
worse than it is: a noise map that leaked the training target to the network, and a band filter that rang
glints into the scored pixels. Every number in the results is after both fixes; the void ones are named.

Labels: **MEASURED** (number from a command in this record), **VERIFIED** (a control with a known answer
passed), **DERIVED** (follows from measured numbers), **ARGUED**, **UNVERIFIED**.

Nothing here changes the engine. Scripts and result files: [`learned/`](learned/). Scratch (masters,
models, outputs; deleted at the end): `C:\strehl-scratch\frontier\learned\`. Crops kept:
`experiments/frontier-2026-12-10/pictures/learned/`.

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
  A third fault showed on the dense chunk and is fixed in `lib.net_input` but not carried through: a smooth,
  clean subject is a constant of several hundred noise units, and the network must read the picture with
  its local mean removed (see the results). The butterfly and scarab networks reported here do not.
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
  [`learned/train.py`](learned/train.py). 224 s on the card when it was free, 12 to 13 minutes when other
  lanes' renders shared it.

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
   over 3 x 3, ramp from 4 to 6. Grown by 14 px (4 px and the network's receptive field) it is the
   **guard**: those pixels are left out of the loss, the network's correction is multiplied by (1 - guard)
   in use ("the network acts only where the halves agree, and never with a mismatch in view"), and the
   scores are read outside it. The guard covers 46 % of the butterfly's subject (9 / 45 / 84 % of its dark /
   mid / bright thirds), 52 % of the scarab's (27 / 46 / 83 %) and 13 % of the dense chunk's (MEASURED).
   Without the mask the network learns to dim and reshape glints toward their average, and the audit's tile
   sums, which glints dominate, call that denoising: the first run read "risk 0.63 to 0.72" on the
   butterfly's subject against a linear bound of 0.92 to 0.99, and the network's change sat on the glints
   (`shared\learned\diag-first-run-*`, last panel).
2. A noise model instead of a noise map: variance = k (level + r), level = luminance (3 x 3 box), r = the
   read-noise level fitted from the pair, k per channel per 16 px block = robust (median) scale of the
   high-passed half-difference (`lib.noise_model`). A mean-square map reads glints as noise (5.5 x too high
   at the 90th percentile of butterfly subject pixels, 13 x at the 99th).
3. The level in the network's map comes from the input half alone (`lib.sd_from`). See the leak below.

## Instruments and their controls

**Score** ([`learned/score2.py`](learned/score2.py)). Each 1024 px test block of each picture is band-passed
in the Fourier domain (the audit's B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.50 cy/px and its 0.02 cy/px rings,
axis bins out) and returned to pixels; sums run over the pixels outside the guard, 64 px inside the block,
in contrast units (divided by the local level squared). Before the band-pass every picture is replaced inside
the guard by the mean of the two halves (feathered), so nothing the halves disagree about can ring into the
scored pixels. Luminance. With X the input half, Y the other half and Z an estimate made from X:

- S = sum Xb Yb (what the halves share), N = sum (Xb - Yb)^2 / 2 (one half's noise);
- **kept** = sum Zb Yb / S: signal amplitude kept;
- **risk** = (sum (Zb - Yb)^2 - N) / N: an unbiased estimate of MSE(Z, clean) / MSE(X, clean), because Y's
  noise is independent of Z. 1 = the input, 0 = perfect. It charges lost signal and invented structure
  alike. `10 log10(1 / risk)` is the gain in dB;
- **moved** = sum (Zb - Xb)^2 / (2 N): how far the estimator moved the picture, in units of the noise;
- linear oracles from the same sums: the Wiener risk with one filter per stratum, and with one filter per
  stratum and block: what the best LINEAR filter could do knowing the spectra perfectly.

How it can be fooled: (i) where the halves differ by picture, N is not noise and an estimator that regresses
toward the other half reads below 0 (hence the guard); (ii) fixed pattern that both halves share counts as
signal, so keeping it is rewarded; (iii) differences between the halves below 0.1 cy/px that are not noise
(lamp level by plane, a softer elected plane) sit in N for B1: no denoiser can or should remove them, so B1
reads near 1 for everything; (iv) a "noise left at matched signal" ratio, (|Z|^2 - kept^2 S) / kept^2 / N,
was printed at first and is useless here: at a signal-to-noise of several hundred a 1e-4 error in `kept`
moves it by tenths. With kept between 0.994 and 1.000 the risk itself is the noise left at the same detail.

**Synthetic control with a known clean picture** ([`learned/synth.py`](learned/synth.py)): the butterfly
half reduced 3 x as the clean picture, plus two independent draws of planted noise made in "camera" channels
(variance G raw + R^2), carried through a colour matrix and correlated between neighbours. Everything else is
the real code path: train on the pair, apply, score from Y alone, and compare with the true error against
the clean picture.

| synthetic, body pixels (B1 / B2 / B3) | risk estimated from the other half | TRUE risk against the clean picture |
| --- | --- | --- |
| network | 0.681 / 0.596 / 0.700 | 0.683 / 0.596 / 0.703 |
| DCT filter (16 px patches) | 0.960 / 0.897 / 0.999 | 0.954 / 0.896 / 1.000 |

VERIFIED: the score reads the true error to the third decimal (`learned/results-synth.json`). The noise model
reads the planted sd at 0.965 (median; 5th to 95th percentile 0.76 to 1.22) although the planted model is
not its model, and marks 0.21 % of a pure-noise pair as mismatch (0.45 % guarded).

**The control failed first, and that was the finding (a target leak).** The second version of the noise map
took its level from the mean of the two halves through a 3 x 3 box. The network learned to read the other
half's noise out of the map: estimated risk -0.78 / -0.69 / 0.39 on the synthetic body, true risk
1.015 / 0.965 / 0.702. A map that holds a pixel of the target hands the network its target. Fixed by taking
every level the network or the loss sees from the input half alone (`lib.sd_from`, `lib.smooth_sd`); the
table above is after the fix. Numbers that predate the fix and are void: one butterfly training run
(stopped before it was scored) and the synthetic row just quoted. The first run of all (mean-square map,
tile score) did not leak (synthetic: estimated 0.913 / 0.879 / 0.929, true 0.913 / 0.880 / 0.931) but is
void on real halves for the glint reason above. This is the trap for any product version: **whatever the
fold hands the network besides the picture must be free of the other accumulator's pixel noise** (a
per-block scale is; a per-pixel half-mean is not).

**A second instrument fault, found on real halves (ringing).** The pixel score at first band-passed the
pictures as they were and only then left the mismatch pixels out of the sums. A brick-wall band filter
rings, and a glint's half-difference is thousands of noise sd: in the scarab's ground the mean squared
half-difference of the "clean" pixels in B3 read 145 noise variances where about 0.8 is expected (60 on its
subject, 10 on the butterfly's), so every estimator read "risk 1.00" (butterfly body 1.000 / 0.996 / 0.956,
scarab 1.000 / 0.998 / 0.984) while the training loss said otherwise. Fixed by neutralising the guarded
pixels before the band-pass (above); the results below are after the fix. Void: those two rows and the
per-channel and dense-chunk scores made before it (deleted). The synthetic control could not catch this
(it has no glints); the control built afterwards for it does not settle it (see "Not settled"). The synthetic
tables in this record were made before the change and not re-run: that pair has no glints and 0.45 % of
its pixels guarded.

**The audit's tile score** (`learned/score.py`, 256 px tiles as in `audit-2026-12-08/capture/bands.py`) was
the first instrument; `learned/results-bfly-identity.json` is its reading of the butterfly pair. No number
below comes from it.

**Classical baseline with the same information** ([`learned/dct.py`](learned/dct.py)): sliding-window DCT,
16 px patches at stride 2, in an opponent colour space; hard threshold, then an empirical Wiener stage with
the first stage as pilot (the two-stage scheme of BM3D without the block matching; Yu and Sapiro 2011 for
the one-stage form). It knows the same noise map and, per coefficient, the noise's colour measured from the
half-difference; its two thresholds are tuned on train blocks against the other half with the network's own
loss; the same guard. 8 px patches were worse (synthetic body risk 0.979 / 0.950 / 1.109,
`learned/results-synth-dct8.json`).

## Results: denoise, on the stack's own halves

Commands: `sh learned/denoise.sh bfly`, `sh learned/denoise.sh scarab` (train on TRAIN blocks, apply to the odd
half, tune and apply the DCT baseline, `score2.py` on TEST blocks). Results:
`learned/results-bfly-denoise.json`, `learned/results-scarab-denoise.json`. All MEASURED. "Risk" is the noise
power left at the same detail (signal kept 0.994 to 1.000 everywhere); B1 / B2 / B3.

| stack, stratum (share of test pixels) | one half's noise, rms contrast % | best linear filter (oracle, one per block) | DCT baseline | network |
| --- | --- | --- | --- | --- |
| butterfly, subject outside the guard (42.9 %) | 0.71 / 1.18 / 1.41 | 1.000 / 0.999 / 0.980 | 1.053 / 1.023 / 0.923 | **0.984 / 0.939 / 0.769** |
| butterfly, its dark third | 0.94 / 1.54 / 1.82 | 1.000 / 0.999 / 0.983 | 1.066 / 1.014 / 0.889 | 0.978 / 0.924 / 0.730 |
| butterfly, mid third | 0.70 / 1.19 / 1.45 | 1.000 / 0.998 / 0.973 | 1.029 / 1.025 / 0.950 | 0.992 / 0.955 / 0.794 |
| butterfly, bright third | 0.36 / 0.64 / 0.77 | 1.000 / 0.998 / 0.977 | 1.054 / 1.067 / 1.015 | 0.996 / 0.973 / 0.898 |
| butterfly, ground (2.1 %) | 0.92 / 1.15 / 1.24 | 1.000 / 0.998 / 0.974 | 0.931 / 0.859 / 0.729 | 0.937 / 0.822 / 0.515 |
| scarab, subject outside the guard (11.1 %) | 1.28 / 1.70 / 1.93 | 1.000 / 0.998 / 0.990 | 0.966 / 0.898 / 0.787 | **0.935 / 0.823 / 0.655** |
| scarab, its dark third | 1.80 / 2.40 / 2.76 | 1.000 / 0.998 / 0.989 | 0.931 / 0.847 / 0.713 | 0.915 / 0.776 / 0.584 |
| scarab, mid third | 1.15 / 1.55 / 1.73 | 0.999 / 0.997 / 0.991 | 0.979 / 0.935 / 0.876 | 0.969 / 0.905 / 0.784 |
| scarab, bright third | 0.59 / 0.72 / 0.80 | 1.000 / 1.000 / 0.998 | 1.233 / 1.283 / 1.240 | 0.994 / 0.968 / 0.889 |
| scarab, ground (13.6 %) | 1.41 / 1.82 / 2.37 | 0.999 / 0.998 / 0.987 | 0.744 / 0.386 / 0.216 | 0.697 / 0.372 / 0.159 |

Signal kept by the network: 1.000 / 1.000 / 0.998 (butterfly), 1.000 / 1.000 / 0.997 (scarab). Colour (mean of
the output over mean of the input per channel on the scored pixels): within 0.0004 on the subject; the
butterfly's ground moved by +0.2 % in green and +0.5 % in blue. The network moved the picture by 1 / 4 / 12 %
(butterfly) and 3 / 9 / 19 % (scarab) of the noise power.

What it says:

- **Where it is allowed to act, the network removes 23 % (butterfly) and 35 % (scarab) of the noise power
  above 0.30 cy/px at unchanged detail: 1.1 dB and 1.8 dB. In the dark thirds 27 % and 42 % (1.4 and
  2.3 dB). Below 0.30 cy/px it removes 6 % and 18 % (B2), and next to nothing in B1** (where most of what
  the halves differ by is not noise: see "how it can be fooled", iii).
- **The classical filter with the same information gets about a third to a half of that** (8 % and 21 % in
  B3) and does harm in places: it adds error in B1 and B2 on the butterfly and on the scarab's bright third
  (risk 1.23 to 1.28). No linear filter can do anything (1 to 2 % at best): the signal-to-noise in these
  bands is several hundred, so the gain is all from telling noise from texture locally.
- **It is allowed to act on about half of the subject** (54 % of the butterfly's, 48 % of the scarab's) and
  on only a sixth of the bright third. Counted over the whole subject, with the guarded pixels unchanged,
  the B3 noise power falls by roughly 12 % (butterfly) and 17 % (scarab): 0.6 and 0.8 dB (DERIVED, taking
  the noise as uniform).
- **The noise it works on is small to begin with**: 1.4 % (butterfly) and 1.9 % (scarab) rms contrast above
  0.30 cy/px in one half, so about 1.0 % and 1.4 % in the full stack (DERIVED, / sqrt 2).
- The ground is where it does most (84 % of the scarab ground's B3 noise power, mostly the dotted trails of
  hot photosites the veil lane describes). The ground renders black, so this buys nothing in the picture.

**Against the engine's output at matched detail** (DERIVED, not measured). The engine's restoration is
applied after the fold; on the butterfly's odd half its log reports the green signal raised 1.19 to 1.25 x
and the noise power above 0.30 cy/px raised 1.54 x, with a budget of 1.70 x that chose the 0.66 px target.
A linear restoration after the network keeps the network's ratio: at the engine's delivered spectrum the
noise power above 0.30 cy/px would be 0.77 x (butterfly) and 0.66 x (scarab) of the engine's on the
unguarded half of the subject, and equal on the rest. Read the other way, the restoration's noise budget
could rise from 1.70 x to 2.2 x and 2.6 x on those pixels for the same delivered noise. The engine's
restoration is not linear (noise gate, square-root domain, glints carried), and the two direct tests of
this (the "restore" network, and the network followed by the engine's gain as a radial filter:
`restore.sh`, `match.py`) were started and not finished.

**After a matched fold** (the fusion lane's estimate: today's fold carries 2.0 to 2.3 x the noise power of
a matched one at the same delivered spectrum). That gain is 3.0 to 3.6 dB in every band and on every pixel,
without a network; the learned stage is 1.1 to 1.8 dB above 0.30 cy/px on half the subject. They add, but
not fully: the less noise, the less the network removes. Two readings of how much less: on the synthetic
pair, halving the noise power moved the true risk from 0.683 / 0.596 / 0.703 to 0.740 / 0.655 / 0.750 (the
removed share in B3 fell from 30 % to 25 %); across the tone thirds of the real stacks the B3 risk follows
the noise level (0.58 at 2.8 % rms contrast, 0.73 at 1.8 %, 0.78 to 0.79 at 1.5 to 1.7 %, 0.89 to 0.90 at
0.8 %). After a matched fold the network would be left with an estimated 13 to 19 % (butterfly) and 17 to
29 % (scarab) of the remaining B3 noise power on the unguarded pixels: 0.6 to 1.5 dB on top of the fold's
3.0 to 3.6 dB (DERIVED from those two trends; UNVERIFIED on a matched fold).

**The dense chunk** (31 planes at step 6): the same network did not train at all (held-out loss 2.7189
against 2.7189 for no correction after 6000 steps, 224 s): its subject is a smooth, clean surface several
hundred noise units high, and a bias-free network's features scale with that. With the local mean (33 px
box) removed from the network's input (`lib.net_input`) it left the identity at once (held-out 1.757 against
2.719 after 1500 of 6000 steps); that run, and the re-runs of the other two stacks with the same input, were
stopped when this lane's GPU work was found to be colliding with the engine renders. The butterfly and
scarab numbers above are from the network WITHOUT the mean removal (models `*-v3`), which trained normally
on them. No dense-chunk score exists.

## Noise level: half-stack to full stack

The product would apply the network to the full-stack master, whose noise is lower than a half's. Chosen:
apply the same network to the full master with the noise map scaled (s~ / sqrt 2); nothing else changes,
because the network only ever sees the picture in noise units. Tested on the synthetic pair with a known
clean picture (`synth.py make2`: the same clean picture with the noise sd divided by sqrt 2; TRUE risk
against the clean picture, body, B1 / B2 / B3; `learned/results-synth-noise-level.json`):

| network applied at the lower noise level | TRUE risk |
| --- | --- |
| trained at that level | 0.740 / 0.655 / 0.750 |
| trained at the higher level (sqrt 2 x the noise), map from the pair | 0.749 / 0.667 / 0.760 |
| the same with the map 1.41 x too high | 0.779 / 0.705 / 0.780 |
| the same with the map 0.71 x too low | 0.783 / 0.705 / 0.783 |

VERIFIED on the synthetic pair: the change of level costs 0.01, and a map wrong by sqrt 2 either way costs
0.03 to 0.05 and still beats the input. UNVERIFIED on real stacks: there is no third independent picture to
score a full-stack output against (a quarter-stack to half-stack study needs a frame selection the parity
switch does not offer), and the full-stack application was not run.

## Hallucination tests

`learned/plants.py`, on TEST blocks, on the network with NO guard (the stricter test), with the DCT filter
as the yardstick. Results: `learned/results-bfly-plants-cnn.json`, `results-scarab-plants-cnn.json`,
`results-bfly-plants-dct.json`; crops `shared\learned\*-plant-*` (input | input + plant | output | output
of the planted input) and `*-pure-noise-in-out.png`. All MEASURED.

| test | butterfly network | scarab network | DCT filter (butterfly) |
| --- | --- | --- | --- |
| H0 empty input: rms output over the noise sd | 0.006 | 0.052 | 0 |
| H1a real ground tiles: band power out / in, B1 / B2 / B3 | 0.997 / 0.979 / 0.850 | 0.990 / 0.937 / 0.583 | 0.998 / 0.989 / 0.916 |
| H1b flat mid-grey + the stack's own noise: band power out / in | 1.034 / 0.876 / 0.655 | 0.642 / 0.454 / 0.277 | 0.301 / 0.271 / 0.314 |
| H2 planted texture of this stack, at 0.5 / 1 / 2 / 4 noise sd: gain on a smooth site | 0.996 / 0.997 / 0.998 / 0.998 | 0.961 / 0.980 / 0.990 / 0.994 | 0.990 / 0.993 / 0.996 / 0.998 |
| the same on a busy site | 0.989 / 0.992 / 0.994 / 0.995 | 0.970 / 0.982 / 0.988 / 0.992 | 0.989 / 0.993 / 0.996 / 0.998 |
| H2 planted 12 px grid (never in training), smooth site | 0.949 / 0.955 / 0.955 / 0.961 | 0.622 / 0.766 / 0.884 / 0.942 | 0.940 / 0.961 / 0.978 / 0.989 |
| the same on a busy site | 0.857 / 0.884 / 0.915 / 0.940 | 0.726 / 0.830 / 0.910 / 0.948 | 0.949 / 0.967 / 0.981 / 0.990 |
| the same on the ground | 0.448 / 0.579 / 0.752 / 0.887 | 0.300 / 0.448 / 0.824 / 0.934 | 0.724 / 0.861 / 0.936 / 0.971 |
| H2 planted lettering, busy site | 0.960 / 0.966 / 0.972 / 0.977 | 0.902 / 0.945 / 0.967 / 0.980 | 0.972 / 0.978 / 0.985 / 0.991 |
| largest gain over every site, plant and amplitude | 1.000 | 0.999 | 1.001 |
| H3 response that is not the plant's own shape, share of the plant's energy: grid on a busy site | 0.037 / 0.027 / 0.016 / 0.008 | 0.062 / 0.043 / 0.020 / 0.008 | 0.010 / 0.006 / 0.003 / 0.001 |

- **It is not a texture synthesiser.** No planted structure came out above its true amplitude (largest gain
  1.000); an empty input gives 0.6 % and 5 % of a noise sd (not exactly zero: the reference channel acts as
  a bias scaled by the noise); pure noise comes out with less power in B2 and B3. In the crops a planted
  grid stays a grid.
- **It does favour what it was trained on.** The stack's own texture passes at 0.96 to 1.00; a foreign grid
  at one noise sd passes at 0.88 (butterfly, busy site) and 0.77 to 0.83 (scarab), where the DCT filter
  passes 0.96 to 0.97, and the part of its response that is not the grid's shape is about four times the DCT
  filter's. Faint real detail of a kind the stack does not otherwise contain (a scratch, a fibre, lettering
  on a label) would be thinned, by 5 to 25 % at one noise sd and about 5 % at four. That is shrinkage, not
  invention, and it is the honest price of the gain above.
- One number is on the wrong side: on a flat field of the butterfly's own noise the output holds 3.4 % MORE
  power in B1 than the input (8 fields; the scarab's network and the DCT filter reduce it). Small, and in
  the direction of low-frequency mottle, which is what a 21 px receptive field cannot judge.

## The look

`shared\learned\look-*.png`: native 320 px crops, linear / white then the sRGB curve, white = 3 x the crop's
mean luminance (in `look-*-crops.txt`), panels: fold only (odd half) | the engine's restoration of that half
| the network on the fold only | (network - fold) x 16. Viewed: the scarab's dark head and elytral
sculpture, the butterfly's hair and glinting scales. **At native scale the network's picture cannot be told
from its input** on any of them: no visible cleaning, no plastic look, no change at glints or at the
silhouette (the guard), no colour change; the x 16 difference panel shows faint grain between the glints and
thin lines along hair edges. The engine's restoration next to it is plainly crisper. An owner comparing the
three would say the network did nothing. Judged by eye by this lane only; no second viewer.

## Cost

MEASURED on the RTX 5090 (`learned/cost.py`, training logs): the network is 168 912 weights (0.68 MB),
170 k multiply-adds per pixel. Training on one stack's pair: 6000 steps in 224 s with the card free, 711 to
807 s with other lanes' renders on it; it holds the two masters and their maps on the card (about 4 GB).
Applying it to a 60.2 MP master: 1.31 s (21.7 ms per megapixel) with the card free, 1.9 to 3.7 s shared,
0.85 GB at peak in 1024 px tiles; on 8 CPU threads 1.6 s per megapixel, about 98 s per master. Float32 is
required (linear masters span six decades between a glint and the noise: half precision overflowed in noise
units). The same card gives the same bits twice; CPU and GPU differ by 6e-6 of a noise sd; two trainings
from different seeds were not compared.

Incident to keep (README protocol): this lane ran several trainings and inferences at once without the
render lock. At 04:04 the card stood at 30 of 32.6 GB, the driver logged errors and another lane's engine
render died with "Parent device is lost"; one of this lane's own trainings died with a cuDNN error at the
same moment. From then on every GPU job of the lane ran through `learned/locked.py` (takes `render.lock` as
a render does). A product version must schedule training on the device the same way it schedules the fold.

## Across stacks

`learned/results-scarab-cross.json`, `results-bfly-cross.json` (MEASURED; risk on the subject outside the
guard, B1 / B2 / B3; each stack's test blocks, the other stack's network applied with this stack's own noise
model and guard):

| scored on | its own network | the other stack's network |
| --- | --- | --- |
| scarab | 0.935 / 0.823 / 0.655 | 0.971 / 0.897 / 0.765 (butterfly's) |
| butterfly | 0.984 / 0.939 / 0.769 | 0.994 / 0.971 / 0.836 (scarab's) |

A network from another subject, lens setting and aperture keeps about two thirds of the gain above
0.30 cy/px (68 % and 71 %) and less below, with the same signal kept. Training on the stack itself is
better; a network trained once and reused is not useless.

## Not done

- **Restore variant** (target = the other half after the engine's restoration; and the network followed by
  the engine's gain as a radial filter, `restore.sh`, `match.py`): the restored halves were rendered and the
  training was started and stopped with the rest. Checked first: the restored halves are as independent as
  the fold-only ones where that can be read (`indep.py`, butterfly ground, least structured fifth of 64 px
  cells: correlation 0.010 for both pairs); the engine's restoration works in the square-root domain with a
  noise gate, so the target is not a linear function of the other half and the network would learn the
  gate's average (ARGUED).
- **Per-plane pairs** from the dense stack (adjacent planes 6 units apart): four single-plane masters of
  chunk 2 were rendered (planes 14 to 17); no network was trained on them.
- **Full-stack application**, a second seed, the chroma channels after the scorer fix, the dense chunk.
- The E1 stack was not used.

## Verdict: do not propose it for the plan now

**The number that says so: 1.1 dB (butterfly) and 1.8 dB (scarab) of noise above 0.30 cy/px, on the half of
the subject where the halves agree, on a noise of 1.0 to 1.4 % rms contrast in the full stack; nothing
visible at native scale; 0.6 to 1.5 dB left after a matched fold.** Against that: a training run per stack
(4 minutes of the card, which the fold also needs), a guard that excludes half the subject and five sixths
of its bright third, a 5 to 25 % thinning of faint detail the stack has not shown the network before, and
two ways (found here) for the training to cheat that only a planted control catches. The matched fold the
fusion lane proposes is worth two to three times as much, in every band, on every pixel, with no training.

It is a clean result, not a failure of the idea: the estimator is honest (it never amplified a plant, kept
0.997 of the signal, moved no colour), it beats the classical filter two to one, and it costs 1.3 s per
master to apply. It is simply working on noise that is already small, and only where the two halves are the
same picture.

What would change the verdict (each is a measurement, none was made):

1. **Noisier stacks.** The gain grows with the noise (scarab dark third 42 %, ground 84 %). A stack shot at
   a quarter of the exposure (tonight's `dense-f8-quarter`), a shallower stack, or a subject two stops
   under should be scored before the idea is dropped for them. Acceptance: at least 3 dB above 0.30 cy/px
   on the unguarded subject and a visible difference in a blind pair of native crops.
2. **A fold whose halves agree.** In an ordinary stack the halves disagree on 15 % of the subject and the
   guard grows that to half. If the fold's election becomes stable between the halves (the fusion lane's
   matched estimate, a denser stack), the guard shrinks and the learned stage reaches the bright third. But
   the same change removes most of the noise it would work on.
3. **A stable-glint failure.** Not a reason to build, a reason to keep the guard if it is ever built: on a
   synthetic pair with planted glints the network, which had never seen one, did harm next to the glints
   both halves shared (risk 1.25 to 1.79 above 0.30 cy/px on unguarded pixels; `results-synth-glints.json`).

## Specification (kept on file for the day the verdict changes; not proposed)

**Mechanism.** An optional finishing stage between the fold and the optical restoration: z = x + (1 - guard)
s~ net((x / s~) - local mean, rho), a bias-free 10-layer, 48-channel 3 x 3 CNN (168 912 float32 weights)
trained by Noise2Noise on the stack's own two half-stack pictures, then applied to the full-stack fold with
the noise map scaled for the full stack. The restoration then runs on z and may spend the noise removed on
a sharper target within its existing noise budget.

**Inputs from the fold.** The two half-stack accumulators the restoration already keeps (linear, before
restoration, same placement as the master) and the full fold. From them, computed once: the block noise
scale k (median of the squared high-passed half-difference over level + r, 16 px blocks, per channel), the
read-noise level r, the mismatch mask (4 to 6 noise sd over 3 x 3) and the guard (mask grown 14 px). Better
than estimating k from the half-difference: let the fold accumulate the variance its own weights imply from
the injected noise model (sum of w^2 sigma^2 per pixel), which honours "inject one noise model" and removes
the robust estimate that a dense field of glints can break. **Nothing handed to the network may contain a
pixel of the other half** (the leak found here).

**Where.** After the fold and its second accumulator, before `optical restore`; device side (wgpu compute:
ten 3 x 3 convolutions over 1024 px tiles with a 48 px apron, float32, 0.85 GB) or the CPU path (about
98 s per 60 MP master on 8 threads: not shippable on the CPU fold without accepting that cost). Training
per stack on the device: about 4 minutes of an RTX 5090 for 6000 steps of 32 crops of 128 px; or a
network trained once per lens and reused at about two thirds of the gain. Weights: 0.68 MB beside the
stack's cache, keyed by the stack's identity and the engine build; never shipped as a fixed asset without
its training record.

**Switches.** `STREHL_LEARNED_FINISH=off|stack|<weights file>` (default off, costs nothing when off),
`STREHL_LEARNED_GUARD=<px>`; in the desktop one "Learned clean-up" checkbox with a strength slider that
scales the correction (0 to 1), and the guard shown as an overlay. Determinism: inference is repeatable on
one device and differs by about 1e-5 of a noise sd between devices; training is not repeatable bit for bit,
so a stack's weights are trained once and kept.

**Controls and acceptance (all on held-out blocks, with `score2.py`).** (1) The synthetic pair with a known
clean picture, through the product's own code path: estimated risk within 0.01 of the true risk, or the
build leaks. (2) On two production stacks: risk at most 0.5 above 0.30 cy/px on the unguarded subject with
signal kept at least 0.995 (today: 0.66 to 0.77, so it does not pass). (3) `plants.py`: no gain above 1.00
for any plant; a foreign grid at one noise sd kept at 0.9 or better on a busy site (today 0.77 to 0.88); an
empty input and a flat field of the stack's own noise come out with no more power in any band (today +3 %
below 0.15 cy/px on the butterfly). (4) Ground: after tone, the ground is as black as with the stage off.
(5) Colour: channel means within 0.1 % on the subject (today 0.04 %). (6) Blind native crop pairs: the
owner picks the processed one as cleaner and not as "processed". (7) Rule 51 timing with the stage off and
on, GPU and CPU fold.

**Risks.** A leak makes every self-scored number wrong in the flattering direction. Faint unfamiliar
detail is thinned. A stack with few planes gives too few pixels where the halves agree to train on. The
card is shared with the fold. The guard makes the result piecewise (cleaned between glints, untouched
around them): at larger gains that boundary could show.

**What would falsify it.** Control (1) failing; any plant coming out above its amplitude; a visible seam
at the guard; or the gain on a matched fold measuring under 1 dB.

## Not settled

- The score is VERIFIED only on a synthetic pair without glints. On real halves it rests on the
  neutralisation of the guarded pixels; the control built for that (`synth.py make3`, planted glints) was
  badly made (the spots covered 22 % of the picture at up to 5000 noise sd, which breaks the robust block
  scale itself: "noise" below 0.15 cy/px read 107 % rms contrast against 4 % without the plants), so it
  shows only that the estimate still tracks the truth computed the same way (1.787 against 1.785 above
  0.30 cy/px), not that the neutralisation is sufficient. Support short of a control: after it, the noise
  of the real stacks' scored pixels has the level the robust noise model gives and rises with frequency.
- Fixed pattern shared by both halves counts as signal; a network that kept it would be rewarded. Not
  examined.
- Whether the gain survives on the full-stack fold (no third independent picture), and at what guard.
- The restore variant, per-plane training, the dense stack, seed-to-seed spread: not measured.
- The look was judged by this lane alone.
