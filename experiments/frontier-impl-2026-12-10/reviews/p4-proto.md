# Review of lane p4-proto (P4 step 8: the exact-assembly prototype's failure)

Reviewer: independent; did not write the lane's work. Branch `impl/p4-proto`, lane head d2a5d49ad, base
e7b7bd752. Python only; no engine code is touched, so off-is-identical, rule 51 and Rust checks do not apply.
Every run below was mine, in `C:\strehl-scratch\impl\p4-proto-review\` (deleted at the end), from the lane's
scripts unchanged except for the scratch override, with `OMP_NUM_THREADS=1` and at most 6 workers. Python
3.12, the lane's numpy/scipy/scikit-image. Exit code 0 for every run quoted unless stated. My scripts and
their printed output are kept in `reviews/p4-proto/`.

## Verdict: ACCEPT WITH FIXES

The cause is right and the lane's headline numbers reproduce to the digit. The fix I made is small (a
scratch-path override so the record's commands can be re-run). But the hand-off to `p4b` (record section
"What the engine lane needs") has four errors that must be corrected in `p4b`'s brief before it builds: the
recommended green support, a missing noise line, a spread gate that refuses every group of `stillD`, and
two missing fallbacks. They are findings 1 to 5 below. None needs the lane to redo its analysis.

## Findings, in order of weight

1. **The engine-form kernel is noisier than the prototype it is meant to reproduce, and the pair score
   cannot see it.** The pair score divides by the same arm's flat-tile noise, so any noise gain cancels.
   On the real flat tiles the kernel `prior@0.01`, R 2.5 (the lane's recommendation for green and red) reads
   **green 1.06 / 1.07 / 1.09 / 1.10 / 1.11 times the nominal arm's noise power (median over pairs), up to
   1.27 / 1.38 / 1.48 / 1.49 / 1.44**; red 1.07 to 1.13, up to 1.65. The Fourier prototype on the same tiles
   reads green 1.007 / 1.007 / 1.007 / 1.019 / 1.012, red 1.045 to 1.074. Against the bound (all four
   aliases, unbiased, `ea.bound`) the green kernel is 30 to 40 % over on g18 (1.31-1.51 against 1.09), g26,
   g28 and g29; red stays under the bound. A larger green support fixes most of it: R 3.5 brings g18 to
   1.10-1.26, g26 and g28 to 1.07-1.14; R 3.5 with s2 = 0.03 to 1.02-1.15 (`green_noise.py`). Red is the
   other way round: R 3.5 is noisier than R 2.5 on the plant (1.12-1.27 against 1.08-1.23). The record's
   "R 2.5 for green unless rule 51 allows 3.5" should read **R 3.5 for green, R 2.5 for red and blue**, and
   the bar needs a noise line (below). MEASURED (`kernel.py assemble kq25`, `pairs.py`, `noise_check.py`).
2. **The spread gate the record keeps refuses all of `stillD`.** The record's fallback is "positions not
   measured (step 2 spread over 0.05 ...): today's path", and its section 5 says "keep the step 2 spread
   limit of 0.05". `memberstack.py`'s own spread on `stillD` is over 0.05 for **30 of 30 groups** (largest
   member spread per group, median 0.13; `rig/results-memberstack-stillD.json`). The specification's
   acceptance wants at least 28 of 30 groups assembled. The positions themselves are good: per-tile model
   fits spread 0.004 to 0.02 over 14 tiles, and the medians did as well as per-tile fits. So the statistic
   is wrong for a gate, not the positions: a few windows are outliers (two of `stillD`'s ten sit at 99 and
   284 DN). `p4b`/`p4a` need a robust spread (median absolute deviation, or the median's standard error)
   calibrated on `stillD` and the 1 s stack before the gate is used. DERIVED from the committed JSON.
3. **"The flat prior fails on real pairs" is at least partly the score, not the estimator.** In the real
   runs the flat tiles use the group's memberstack position and the textured tiles their own per-tile
   fits. The flat prior's green noise depends steeply on position: at the textured tiles' positions it is
   14 to 57 % higher than at the flat tiles' on g18, g26 and g01 (`pos_sensitivity.py`). Those are the
   groups of the lane's eight "worse than nominal" pairs ("seven with g18 or g26, and (1, 3)"). So the
   score read a noise prediction that was too low as excess. Rejecting the flat prior still stands, on its
   noise (1.5 to 3.8 times nominal at g18 and g26), not on that reading. The same mismatch reaches
   `prior@0.01` R 2.5 by up to 13 % in some rings (g26, g29). The engine has one position per group, so it
   does not inherit this. But any real-data score of the engine must use the same positions on flat and
   textured tiles, or predict noise from the design itself. MEASURED.
4. **Fallbacks missing from the hand-off.** (a) Clipped samples: every group carries about 30 clipped
   photosites in these tiles (`extract.py`'s counts). A 40 to 80 tap kernel with negative lobes spreads a
   clipped sample over its whole support, where the nominal assembly confines it to one site. The kernel
   needs a rule, for example re-solving without the clipped taps, or nominal at sites whose support
   holds one. (b) Non-rigid motion inside a group: the specification keeps the witness's local test as a
   guard, but the record does not mention it. (c) The near-singular rule needs s2 up to about 1 at the
   worst place, not 0.1 to 0.3 (finding 7, question 4). (d) Field-dependent positions (question 5). The
   record covers a spread that is too large, a failed measurement, and a member on another's parity.
5. **Bar (d) as proposed by the root fails at 0.03 photosite.** See question 7.
6. **The per-group story is right, and one more group belongs in it.** An assembly-free measure
   (`sharp.py`, below) confirms g12's member 1 is blurred (vertical detail at 0.825 of its siblings; a
   planted 1.4 px box reads 0.815). It also shows **g21's member 1 soft in both orientations** (0.90 / 0.86),
   which the record does not name. g00 is not soft in absolute terms. It is as sharp as groups 10 to 29;
   groups 1 to 9 are about 6 % sharper than everything else (furnace off). The lane's "lens settling" for
   g00 stays ARGUED.
7. **Near-coincident members: the kernel's noise is not monotone.** Red member 2 moved towards member 1's
   parity: with s2 = 0.01, R 2.5, the worst output parity's noise gain is 1.7 at 0.5 photosite from the
   parity, 7.4 at 0.2, 18.7 at 0.1, **64 at 0.02**, 1.4 exactly on it (the prior fills). The bound is 1.5,
   5.7, 21, 507, infinite. The lane's rule (raise s2 until every parity is at most 2) works, but it needs s2
   = 1 near 0.1 to 0.2 photosite (s2 = 0.3 still gives 3.4). Such a group gets the Wiener softening. That is
   acceptable as a fallback if it is reported. DERIVED (`design.py`).
8. **The 1 px limit had a twin in the nominal arm** (15 refused tiles in groups 0-9). The record says so.
   Noted only because the research record's "groups 0-9 read 3 to 13 times in the nominal arm" is wrong
   for the same reason and should not be cited further.

The fix I made: `p4-proto/common_p4.py`: the scratch folder is read from `P4_SCRATCH` when set (default
unchanged). Without it a re-run writes into the lane's deleted scratch path. Nothing else of the lane's was
edited.

## What I ran, and what it returned

Order: `extract.py --workers 4`, `assemble.py --workers 5`, `pairs.py --arms a,c`, `pairs_an.py`, `bar.py`,
`fitpos.py fit --workers 5`, `kernel.py plant --arms prior@0.01:2.5,prior@0.01:3.5,prior@0.01:5.0`,
`kernel.py assemble kq25 prior@0.01 2.5 --workers 3`, `pairs.py --arms a,kq25`, then my scripts.

- **Reproduction (VERIFIED).** `pairs_an.py`: nominal green as scored 4.07 / 5.67 / 5.04 / 3.06 / 1.83, exact
  18.93 / 26.61 / 21.81 / 10.44 / 4.09, the 19 pairs 1.04 / 1.09 / 1.13 / 1.09 / 1.06: the research record to
  the digit. Unbounded: exact 1.04 / 1.14 / 1.21 / 1.16 / 1.08, nominal 1.18 / 1.71 / 1.92 / 1.66 / 1.37.
  Refused tiles: 96 (exact), 15 (nominal). The class "both groups under 0.25" read 20 to 29 in the exact
  arm as scored (13 refused tiles). A class of near-nominal groups failing hardest is what a score defect
  predicts; an estimator defect would not do that. `bar.py --use free`: exact over nominal at most 1.111 /
  1.216 / 1.216 / 1.201 / 1.101 green, 1.012 / 1.003 / 0.994 / 0.988 / 0.978 red. Flat-tile noise exact over
  nominal 1.007 / 1.007 / 1.007 / 1.019 / 1.012 green. All as the record states.
- **Positions (VERIFIED).** `fitpos.py fit`: model fit minus binned refinement, median over tiles, within
  0.005 photosite for every group and member; tile spread of the fits 0.001 to 0.021.
- **The planted kernel control (VERIFIED).** `kernel.py plant` with the record's arguments reproduces
  `results/kernel-plant2.txt` line for line (same seed): kernel R 2.5 registered 0.91-0.92, noise-free error
  over signal at 0.30-0.35 at most 1.1e-3 red and 1.6e-5 green, flat noise over nominal 1.10-1.18 green and
  1.08-1.23 red.
- **The engine-form kernel on real pairs (VERIFIED).** `kq25` (prior@0.01, R 2.5): exact over nominal at
  most 1.094 / 1.184 / 1.189 / 1.219 / 1.129 green, 1.029 red, as the record.

## The root's questions

### 1. Is the cause right, and the only one?

Yes for the "tens of times". Reproduced above. In the shift regression the exact arm's planes sit at member
1's frame and the nominal arm's at the members' mean. Nothing else in the failing pairs remains once the
limit is lifted: red reads 0.98 to 1.01 over all classes.

Can a free registration absorb a real assembly error? Only the part of an error that is a rigid shift of
the whole plane. A position error in one member of four moves the plane's baseband by about a quarter of
it, and that part would be absorbed with or without the 1 px limit. Lifting the limit changes nothing for
errors under a photosite. The rest of the error (alias leakage, the misfit between lattices) is not a
shift and stays in the reading. Planted check (`review_plant.py`; one member of one group of ten given a
wrong position, its samples at the true one):

| Planted case | Fourier (c), green, pairs with the group / other pairs | Kernel (k), red, same | Noise-free error over signal of that group, green (c), 0.15-0.20 / 0.30-0.35: unregistered, registered |
| --- | --- | --- | --- |
| none | 0.91-0.93 (all pairs) | 0.91-0.92 | 4e-7 / 1.3e-4 (true positions) |
| member 3 given +0.10 in y | 0.90 / 0.94 / 0.95 / 0.94 / 0.93 against 0.90 / 0.93 / 0.92 / 0.91 / 0.93 | 0.93 / 0.93 / 0.91 / 0.92 / 0.93 against 0.93 / 0.91 / 0.90 / 0.91 / 0.92 | 5.3e-4 / 1.4e-3, registered 2.3e-5 / 2.0e-4 |
| member 2 given +0.10 in x | 0.94 / 0.93 / 0.93 / 0.94 / 0.94 against 0.92 / 0.92 / 0.93 / 0.92 / 0.92 | 0.93 / 0.92 / 0.90 / 0.92 / 0.90 against 0.92 / 0.90 / 0.91 / 0.91 / 0.90 | 2.5e-4 / 1.3e-3, registered 1.1e-5 / 2.2e-4 |
| member 3 given a whole photosite wrong (g10's) | 2.50 / 8.38 / 9.62 / 6.70 / 3.45 against 0.92 | 4.41 / 7.27 / 6.45 / 5.14 / 5.13 against 0.92 | 4.9e-2 / 8.2e-2, registered 7.6e-3 / 5.3e-2 |

The 1 px limit changes none of these rows: every shift is under a photosite. So lifting it lets nothing
through that the limit used to catch. But the score, limited or not, **does not read a 0.1 photosite error
in one member**: +0.00 to +0.03 on the pairs with that group, inside the scatter. The noise-free column
says why. A free registration removes 90 to 96 % of that error in green: it is mostly a shift of the plane
by about a quarter of the error (the registration finds 0.02 px). That part is harmless in a stack, because
alignment removes it too. What remains is 2e-5 of the signal at 0.15-0.20 (0.02 of a noise power at this
series' signal). In red the remainder at 0.30-0.35 is 1.6e-2, 19 times the true-position figure, but red's
signal there is too weak on this plant to show in a pair. A whole-photosite error is read at once by both
the prototype and the kernel. So the corrected score is a gate for gross errors, not for position accuracy.
Position accuracy has to be gated on the planted noise-free error against the truth (above), which moves by
a factor of 20 to 50 for 0.1 photosite. MEASURED.

### 2. The seven failing pairs

Does the matched score still detect a planted defect? Only a gross one, and only partly
(`review_plant.py`, the same cases):

| Planted defect | Fourier (c), green, unmatched | Matched | Kernel (k), red, unmatched | Matched |
| --- | --- | --- | --- | --- |
| member 3 given +0.10 in y | 0.90 / 0.94 / 0.95 / 0.94 / 0.93 | 0.90 / 0.94 / 0.95 / 0.94 / 0.93 | 0.93 / 0.93 / 0.91 / 0.92 / 0.93 | 0.92 / 0.93 / 0.91 / 0.92 / 0.93 |
| a whole photosite wrong | 2.50 / 8.38 / 9.62 / 6.70 / 3.45 | **0.98 / 1.00 / 1.17 / 1.82 / 1.72** | 4.41 / 7.27 / 6.45 / 5.14 / 5.13 | **1.62 / 1.49 / 1.26 / 0.91 / 0.60** |

(Correct planes read 0.91-0.93.) The match absorbs most of a gross error in the lower rings and can push a
ring under the plant's floor (0.60). The lane's "within 2.2 % with sharpness matched" therefore says
little about the estimator. What answers the question is direct evidence of the planes' sharpness, below.

Direct evidence, without positions or assembly (`sharp.py`): the high-band (0.15-0.22 cycles/photosite)
over low-band (0.03-0.08) power of each member's own green lattices, by orientation, summed over the 14
tiles. A power spectrum does not depend on where the member sits. Control (`sharp_plant.py`): planted
members of one truth at five real groups' positions read 1.000 +- 0.005 each; member 1 blurred by a 1.4 px
box in y reads 0.855 against its siblings' 1.05 (0.815 relative), horizontal 0.98; a whole plane defocused
(Gaussian 0.4 px) drops the absolute ratio from 0.584 to 0.471 and leaves members equal. Real data:

| Group | Members, vertical / horizontal, against the series median | Reading |
| --- | --- | --- |
| g12 | m1 0.805 / 0.898; m2-m4 0.958-0.990 / 0.977-0.998 | m1 at 0.825 of its siblings vertically: blurred, as the planted 1.4 px box |
| g21 | m1 0.902 / 0.858; m2-m4 0.988-1.016 / 0.946-0.977 | m1 soft in both orientations; not named by the lane |
| g00 | group mean 0.994 / 0.965 | under groups 1-9 (1.036-1.072 / 1.018-1.064); level with groups 10-29 |
| g01-g09 | group means 1.04-1.07 | the sharp block (furnace off) |
| g10-g29 | group means 0.93-1.02 | |

Within-group scatter of a member is 0.012 (median sd). So yes: g12 has a blurred member and g00 is softer
than its own block, both shown without the assembly. MEASURED.

The direction the score is fooled: **a sharper, more correct assembly reads worse when two planes really
differ in sharpness.** The difference of two planes with transfers H_i and H_j carries |H_i - H_j|^2 times
the signal. An assembly that softens every plane (the nominal arm in green, through misplacement) shrinks
that difference. The lane's own defocus plant shows it (one planted group defocused: exact 49 / 66 against
nominal 38 / 53 at 0.15-0.25, on a plant where exact is right). So the unmatched score penalises the
correct estimator on g00 and g12 pairs. The matched score is fooled the other way: it absorbs any error
that looks like a softening, including the nominal arm's misplacement (g10's nominal excess falls from 6.26
to 0.04). It can show that what remains is transfer-like, but it cannot rank two arms in green.

### 3. s2 = 0.01

Not fitted on the score; the score cannot fit it. On the lane's stored readings (`results/pair-readings.json`)
s2 = 1 and s2 = 0.01 (both R 3.5) read the same within 0.01 in every ring on each half of the series
(i+j even / odd; blocks 0-9 / 10-29). Example, odd half, green median: s2 = 1 1.021 / 1.083 / 1.104 / 1.079 /
1.042, s2 = 0.01 1.026 / 1.081 / 1.111 / 1.079 / 1.043. The flat prior is worse in every half (finding 3
qualifies why). So there is nothing for a split-half refit to choose: the optimum on the score is flat
from s2 = 1 down. s2 was set by a criterion that uses no data: the transfer at the nominal places.

What s2 does (`design.py`, no image data; R 2.5; in-band transfer, rings to 0.35 then 0.35-0.42, 0.42-0.47):

| s2 | Red transfer at the nominal places, 0.30-0.35 / 0.35-0.42 / 0.42-0.47 | Red, lowest over the 30 groups | Green noise gain, mean over groups (nominal 0.49) |
| --- | --- | --- | --- |
| 1 (the Wiener value) | 0.942 / 0.865 / 0.758 | 0.914 / 0.801 / 0.650 | 0.353 |
| 0.1 | 0.992 / 0.966 / 0.919 | 0.982 / 0.922 / 0.816 | 0.460 |
| 0.03 | 0.998 / 0.986 / 0.966 | 0.989 / 0.936 / 0.838 | 0.527 |
| 0.01 | 0.999 / 0.995 / 0.987 | 0.991 / 0.940 / 0.844 | 0.586 |
| 0.003 | 1.000 / 0.998 / 0.996 | 0.992 / 0.942 / 0.847 | 0.670 |

Planted with spectra other than the prior's (`spectrum_plant.py`: the scene; a flat spectrum to 0.44; f^-3),
the noise-free error over signal is the same for s2 = 0.003, 0.01 and 0.03 in every ring and colour, to
two figures. It is set by the support, not by s2: red R 2.5 at 0.05-0.15 is 1.2e-5 on the scene, 2.5e-3 on
the flat spectrum, 3.2e-5 on f^-3; R 3.5 cuts the flat spectrum's to 8.0e-4. s2 = 1 adds its softening on
every spectrum (red 0.30-0.35: 5.0e-3 scene, 7.0e-3 flat). So the optimum is flat between 0.003 and 0.03.
Lower s2 buys only noise there, mostly in green. **s2 = 0.03 is as good on error and transfer to 0.35
cycles/px, and quieter in green**; I would state the rule as "the largest s2 whose transfer at the nominal
places is at least 0.99 to 0.35 cycles/px", which gives 0.03 to 0.1.

Why the specification's Wiener value is worse: at s2 = 1 a perfect group is softened (red 0.94 at 0.30-0.35,
0.87 at 0.35-0.42). The softening also changes from group to group with the positions (0.91-0.94 and
0.80-0.86 over the thirty groups). In a focus stack, sharpness that differs between planes for reasons of
assembly is read by the fold as focus. It is quieter (green 0.35 against 0.59), and the pair score cannot
tell the two apart. So "worse" is ARGUED from the transfer (softening is the restoration's job, and
plane-to-plane variation biases the selector), not MEASURED by the score. The prior's shape was taken from
this series' own spectrum. With s2 at or under 0.03 the shape hardly matters (the flat and f^-3 plants
above), so that circularity is harmless.

### 4. Noise

Measured real flat-tile noise of the kernel (prior@0.01, R 2.5) over the nominal arm, against a white-noise
Monte Carlo through the same kernels at the positions those tiles used (`noise_check.py`):

| | Measured, median / largest over 135 pairs | Predicted, median / largest | Measured over predicted, median (5th-95th pct) |
| --- | --- | --- | --- |
| Green | 1.06-1.11 / 1.27-1.49 | 1.05-1.11 / 1.21-1.42 | 1.004-1.010 (0.99-1.07) |
| Red | 1.07-1.13 / 1.26-1.65 | 1.07-1.13 / 1.27-1.62 | 0.999-1.003 (0.98-1.02) |

So the kernel carries the noise its design predicts, within 1 % at the median. MEASURED. Against theory for
the measured positions (the bound): red is under the bound (median MC 1.06-1.09 against 1.13; g29 1.27-1.90
against 2.35). Green is over it (median 1.05-1.10 against 1.035; g18 1.13-1.54 against 1.09; g29 1.41-1.57
against 1.26). The cause is the finite green support, not the model. See finding 1.

Worst case, members nearly coincident (red; green never loses a parity): finding 7. Noise gain per output
parity with s2 = 0.01 peaks at 64 at 0.02 photosite from the parity. The bound there is 507 (alias average,
unbiased; infinite on the parity). No `stillD` group comes near: the largest red bound is 2.35 (g29).

### 5. "One position per group is enough"

Per member and group, an affine fit of the 14 tiles' positions (`field.py`; tile centres span y 320-4928 and
x 5184-8512 photosites, the right half of the frame only; model-fit positions):

- Range over the tiles: median 0.016 / 0.019 photosite (y / x), largest 0.056. Residual about an affine fit
  0.0025 rms, so the variation is a smooth field term, not noise.
- Gradients: median 0.003 to 0.004 photosite per 1000 photosites, 90th percentile 0.008 to 0.010; rotation
  rms 0.004, scale rms 0.004 per 1000. They change sign from group to group (mean over groups 0.001-0.004,
  sd 0.004-0.006), so they are motion (rotation, and a dy/dy term that fits the electronic shutter's
  row-by-row readout), not a fixed bias of the tiles' content. The binned estimator gives the same picture,
  slightly larger.
- Extrapolated linearly to the frame's corners: median 0.057, 90th percentile 0.106, largest 0.167 photosite.
  DERIVED by extrapolation, UNVERIFIED: there is no textured tile on the left half.

When it matters: the lane's position-error plant costs 3 to 5 % of a noise power at the top rings at 0.05
photosite rms and 14 to 20 % at 0.1. So one translation per member is enough inside this subject's region
(max 0.056). Over a full frame with detail in the corners it would not be. The engine should fit an affine
(six numbers) per member from windows spread across the frame, or at least report the windows' residual
against one, and fall back per region where it exceeds about 0.03.

### 6. What the engine lane will build from

Re-run from the record's instructions alone: they are complete once the scratch path can be set (my fix).
Order and dependencies hold (`kernel.py plant` needs `fitted/`, which needs `assemble.py`'s `gNN-d.npy`).
The planted control's numbers reproduce exactly (above). The record left "the kernel was not run on the
drift plant" open; I ran it:

kernel (prior@0.01, R 2.5) on the planted drift (groups drifting -0.75 to +0.75 px in y), unbounded
registration: green 0.97 / 0.99 / 0.96 / 0.94 / 0.93 over all pairs and 1.01 / 1.02 / 0.98 / 0.94 / 0.92 on
the six pairs drifting more than 1 px; red 0.93 / 0.91 / 0.91 / 0.91 / 0.91. With the 1 px limit the same
planes read 88 to 153 in green. The Fourier prototype on the same plant: 0.97 / 0.99 / 0.97 / 0.94 / 0.93.
MEASURED (`review_plant.py`, case `drift`).

Fallback rules against the root's list:

| Case | In the record | Assessment |
| --- | --- | --- |
| Member measured with a large spread | today's path when spread > 0.05 | Present but mis-calibrated: refuses 30 of 30 `stillD` groups (finding 2) |
| Two members nearly coincident | raise s2 until every parity's gain <= 2; report | Present; needs s2 up to about 1, and the gain is not monotone (finding 7) |
| A member more than half a photosite off | not a fallback: the kernel takes the position as given (g10's member 3 at 0.98 off is the exact arm's best case) | Right, provided the measurement reads the whole offset and does not wrap it. The planted parity case below shows what a wrapped position costs |
| Failed measurement | today's path | Present |
| Clipped samples in the support | absent | Missing (finding 4a) |
| Non-rigid motion in a group | absent (the specification keeps the witness's local test) | Missing from the hand-off (finding 4b) |
| A blurred member | no fallback (ARGUED); a leave-one-out marker suggested | Acceptable; `sharp.py`'s per-member ratio is a cheaper, position-free marker |
| Field-dependent positions | absent | Missing (question 5) |

### 7. The bar for the engine lane

- **(a) The planted control's numbers.** Sound and measurable; they reproduce exactly. Two changes. State
  the pass band against the plant's own floor: the score reads 0.91-0.93 for a correct assembly on this
  plant, not 1.0, so "within 0.02 of the Fourier prototype on the same plant and seed" is the real test.
  And add the controls that must fail: the nominal arm (green 1.39 / 3.01 / 3.34 / 2.71 / 1.90) and one
  member given a whole photosite of error (kernel green 1.86 / 3.32 / 3.92 / 2.75 / 2.12, red 4.4 to 7.3;
  question 1). A 0.1 photosite error does not fail the pair score, so test position sensitivity on the
  noise-free error against the truth instead (green 0.15-0.20 rises from 4e-7 to 2e-5 after registration).
  Add the drift plant (question 6: the kernel passes it, 0.92-1.02).
- **(b) Rust matches the corrected prototype pair by pair within a tolerance.** Measurable, but weak: the
  pair score is blind to noise (finding 1) and to a common softening (question 3). Make it stronger and
  simpler: given the same crops and positions, the Rust kernel's weights match `kernel.design` to 1e-6 and
  its planes match `kernel.py`'s to 1e-4 of the signal (float32), GPU and CPU fold alike. Keep pair
  readings within 0.02 as a second line. Say which prototype: the kernel (`kernel.py`), not the Fourier arm.
- **(c) Sharpness matched, exact no worse than nominal on every pair within 3 %.** Measurable and it
  passes (largest 1.021 green). But the matched score cannot rank the arms in green: it absorbs the
  nominal arm's misplacement. So as a gate it adds little. I would keep it as a diagnostic and gate
  instead on: the unmatched score with exact no worse than nominal on every pair that does not include a
  group flagged by a position-free per-member sharpness measure (g00, g12, g21 here); red no worse than
  nominal on every pair, unmatched (it passes, 1.03 largest); and **a noise line**: flat-tile noise within
  3 % of the design's own prediction (it holds to 1 % here), and the design's green noise within 10 % of
  the bound per ring (R 3.5 meets it on the worst groups; R 2.5 does not).
- **(d) Groups within 0.03 photosite assembled nominally; kernel and nominal agree there to under a tenth
  of sensor noise.** Not sound at 0.03. Planted at this series' levels (`near_nominal.py`, members displaced
  by delta in random directions): kernel minus nominal, difference power over one nominal plane's noise,
  green median 0.13 / 0.20 / 0.20 / 0.10 / 0.03 and largest 0.72 / 2.0 / 0.98 / 0.40 / 0.20 at 0.03. It holds
  at 0.01 (median at most 0.024, largest 0.105); 0.02 gives median 0.05, largest 0.30. Red passes at 0.03
  (largest 0.10). The difference grows with the signal-to-noise of the detail, so any fixed threshold holds
  only for one exposure and scene. Exact mode is opt-in and off is byte-identical anyway, so I would drop
  the rule (kernel for every placed group). If a rule is wanted, take 0.01 photosite and measure the
  agreement on the brightest textured tile of the stack.

## Evidence labels for the lane's headline claims

| Claim | Label |
| --- | --- |
| The score's 1 px limit caused the "tens of times" | VERIFIED (reproduced; planted drift placebo in the record; class analysis) |
| Positions were right | VERIFIED (model fit within 0.005 of the refinement) |
| Exact reads 1.04-1.21 in green against nominal 1.18-1.92 with the limit lifted | VERIFIED |
| Red no worse than nominal on every pair | VERIFIED (1.012 largest Fourier, 1.029 kernel) |
| Remaining green excess is real plane sharpness (g00, g12) | VERIFIED by a position-free measure; g21 to be added; the cause of g00's softness ARGUED |
| Matched: every pair within 2.2 % | MEASURED by the lane; not re-run on real data by me; the match hides most of a planted whole-photosite error (question 2), so it is not evidence about the estimator |
| Kernel prior@0.01 reproduces the Fourier prototype on real pairs | VERIFIED on the score; **not on noise** (finding 1) |
| s2 = 0.01 is right | ARGUED; the optimum is flat from 0.003 to 0.03; 0.03 is quieter |
| Flat prior fails on real pairs | MEASURED reading, wrong attribution in part (finding 3); rejected on noise instead |
| One position per group is enough | VERIFIED within the tiles' region; UNVERIFIED for a full frame (question 5) |
| 0.05 photosite accuracy costs 3-5 %, 0.1 costs 14-20 % | MEASURED by the lane on the plant; not re-run by me |

## What I could not check

- The lane's matched-score run on real data (`pairs.py --match 1`), `placebo.py`, `consistency.py`,
  `member_loo.py` and `planemtf.py`: not re-run (time and load). `sharp.py` and my planted cases cover their
  conclusions; the drift case reproduces `placebo.py`'s drift numbers within 0.02.
- Outputs of `design.py` (kept as `design.json`), `green_noise.py`, `pos_sensitivity.py`, `noise_check.py` and
  `near_nominal.py` are quoted from the console of the runs; only `design.json` was kept as a file.
- Field dependence at the frame's corners: no textured tile there.
- Other series (the 1 s dense stack, the product stacks): the lane ran only `stillD`, and so did I.

## Hygiene

One lane commit (d2a5d49ad), files only under `experiments/frontier-impl-2026-12-10/`. The lane's scratch
folder is gone. No lane process found running. My scratch is deleted; my scripts are in `reviews/p4-proto/`.
