# qh-shadow: the close-up's open computation tests (quality hunt, 2026-12-18)

Lane `qh-shadow`, worktree `C:\strehl-scratch\impl\wt\qh-shadow`, branch `impl/qh-shadow` from lane
`qh-compute`'s head b26f5b6cc. Scratch `C:\strehl-scratch\impl\qh-shadow\`. Evidence and scripts under
[qh-shadow/](qh-shadow/); owner-ready pairs in [qh-shadow/owner-pairs/](qh-shadow/owner-pairs/) with
[captions.txt](qh-shadow/owner-pairs/captions.txt). Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED.
Author-run, not reviewed. Six tests that lane `qh-compute` left open, run on the night 11 close-up and its repeat
set.

## Summary

| Test | Verdict in one line | Label | Seen with my own eyes |
| --- | --- | --- | --- |
| 1 Deep body noise, a denoiser told the variance | Grain in the darkest body tones is 0.2 to 0.4 of an 8-bit code rms in today's finished picture, under a code even for one group; a denoiser told the variance beats the same denoiser blind (the blind one takes 6 to 40 % of the real fine detail out of dark areas), but neither changes what the eye sees, at native scale or at the Web size | MEASURED (repeat-set truth), VERIFIED by eye | yes: three dark regions, today against the told denoiser, no difference visible; the x16 difference is flat grain |
| 2 More groups per plane against a finer step | At one plane the fold averages repeat groups like a plain mean (noise power 1/k for k = 1 to 6) and keeps their fine detail; across planes it averages about 3 to 4 groups' worth at today's step 17 and about 1.5 at step 34, so a finer step buys about what repeats buy at the same capture time and also samples depth: today's policy stands, and qh-capture's model (light per depth is the currency) holds within about 30 %. The review's "six groups keep 0.35 to 0.43 of two groups' finest signal" does not hold in the body's texture, at one plane or between the stack's neighbouring planes (0.99 to 1.01; the whole stack 0.91 to 0.97 of its best single group); the measure reads a loss when glints stay in the tiles and when the sets are minutes apart | MEASURED (1/k, swap experiment, arms with every group alone), DERIVED (the policy), ARGUED (how much of the review's figure glints and time explain) | yes: the stack and its best single group cannot be told apart; today's glints, against the fusion-off picture, are the better ones |
| 3 The veil beside hairs | No hair stands in front of a deeper surface in this framing; at the one strong depth step (the eye, 25 to 40 planes nearer, over the bright pronotum) the finished master carries no veil past the edge's own 4 to 8 px transition on either side, although the single plane where the pronotum is sharp carries both the spill and the occlusion dip; no prototype (the bar was not met) | MEASURED (107 rows, two single planes) | yes: four panels, no glow beyond the edge |
| 4 Red's own focus | Red is sharpest 2.3 to 2.6 planes (39 to 45 units) behind green, but that is 0.22 of green's band width against M1's 0.43 by the same estimator: the reopen line is not met; F3 on gives red +2 % in 0.06-0.15 cycles/px at the median, 88 of 233 subject tiles lose more than 2 %, the colour fringe at edges does not fall | MEASURED (two estimators, a calibration stack, an engine pair) | yes: on and off cannot be told apart |
| 5 The restoration in linear light | A linear-domain arm (built behind `STREHL_RESTORE_DOMAIN=linear`) removes qh-compute-02's level shift (rich tiles green 1.029 to 1.005) at equal detail (-1 to -2 % amplitude), but rings beside glints 13 times as often (8.4 % of the samples 3-8 px from a glint fall under half their unrestored level, against 0.66 % today): a negative as built; the square root earns its place | MEASURED (engine arm, same build), VERIFIED by eye (rings in the difference) | yes: the rings are plain in the x8 difference; at native scale only on close inspection |
| 6 The repeat, settle and dark sets | The scene moves 1.2 to 1.5 px and 2.2 px over the 8.8-minute series, not rigidly, and the four members of a group move 0.1 to 0.9 photosite inside its 35 s; registration removes the drift between groups, but the groups that moved most inside themselves read softer (the first six against the last six, 0.80 at 0.35-0.45 cycles/px, glints in); 3 of 16 groups slipped a photosite and were rebuilt, 2 fell back to one shot because one member's windows disagreed, which throws away the two or three members that were measured | MEASURED | no picture defect shown at native scale |

Counts: 0 entries in the brief's form that I would ask to build; 6 negatives (N1 to N6); one observation with a
proposed test (O1, test 6); 9 ideas not tested. The one-line reading: at this lens's aperture the close-up's dark
tones are already quiet at 8 s and ISO 100, its red is not far enough out of focus to fold apart, its depth steps
carry no veil the fold keeps, and the restoration's square root is what keeps glints clean. The open lead is
capture-side: motion inside a four-shot group at 2.8x.

## Inputs, builds and renders

- The close-up: `C:\strehl-scratch\impl\rig\caps\night11\product\stack-1797591159745-115392` (64 planes, 60 000 to
  61 071 step 17, 8 s ISO 100 f/8, highlight groups every second plane, 512 RAWs). The repeat set `C`
  (`...\night11\C\stack-1797596038605-115392`, 16 four-shot groups at 8 s at 60 680, which is plane 41 of the
  stack, index 40). M1 for calibration: `D:\StrehlCaptures\stack-1796815577662-6379` (read only). Every capture
  read only; arms are hard links in scratch (`qh-shadow/scripts/arm.py`, `swap_arm.py`); every render's input
  listing was unchanged (`input-unchanged True`).
- Builds: the reference `C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe` (candidate 19); this
  lane's `strehl-qhs.exe` (`strehl 0.1.0-alpha.6 (b26f5b6cc6fc-dirty)`, the source of commit 716df3a00, SHA-256
  `05caafe4...`), which renders the close-up byte-identical to candidate 19 at its defaults (master `9c4616c7...`,
  the same as qh-compute's cu-def: VERIFIED); the F3 branch `impl/f3-focus` at cace97928 (`strehl-f3.exe`,
  `21fcef69...`), whose switch-off render of the close-up is also `9c4616c7...` (VERIFIED: off is today here).
  Release builds, `--locked`, `CARGO_BUILD_JOBS=4`, `CARGO_INCREMENTAL=0`, line-tables-only debug; "Compiling
  strehl-cli" seen; two dead-code warnings in this lane's change (the root-domain wrappers, used only by tests),
  since marked `#[cfg(test)]` in commit 3 (that edit was not compiled: a rebuild was started and stopped when the
  experiment it was for was dropped; it touches no non-test code path).
- Renders: `qh-shadow/scripts/render.py` (qh-compute's driver with tonight's limits: start at 27 GB available
  with `gpu.lock`, idle 300 s or more, `wow=0`; stop under 5 GB or on the owner's return; read-ahead 2048 MB for
  the close-up), the desktop's four-shot environment at every default, a private cache and `LOCALAPPDATA` per
  render, GPU fold. 46 render runs: 44 exit 0; `p6b-l3-mean` refused by the engine (Lanczos-3 with the pixel-shift
  assembly); `pf-hm` stopped by the watchdog at 4.7 GB available (other processes) and rerun clean. The ledger with
  each master's SHA-256, available memory at the start and lowest, peak private bytes and wall time is
  [results/renders.txt](qh-shadow/results/renders.txt) (lowest available 10.5 GB in a completed full close-up render,
  with other lanes at work).
- "Mean fold" renders use `--pyramid-exponent 1e-6 --pyramid-sharpen 1`: every weight is 1, so the fold is the
  registered mean of the groups (the log reads "per-band exp: 0 0 0 0 0 0 0").
- Developed views use `strehl-cli develop <master> --out <tiff>` with no recipe (the owner has none for this
  stack), the same for both arms of a pair; where the develop's automatic tone points could differ between arms
  (test 5) the pair uses one fixed transform instead: `(v - 0.00025) / (1.1539 - 0.00025)`, sRGB curve, the
  close-up's tone points from its render log. The Web size is emulated (Mitchell reduction by 9504 / 2546 in
  linear light and the preset's output sharpening on sRGB codes; DERIVED, `shadow.py`).

## Test 1: noise in the deep body tones, and a denoiser told the variance

**First look.** `look1.py` on today's master and depth map: the subject's darkest fifth (cells under 0.032 linear,
median 0.019) lies on the eye, the antenna's socket and the shadowed right side of the pronotum. Native crops of
the four windows with the most dark in-focus cells (`crops/t1-today-x816-y1808-400px.png`, `...x320-y3904...`;
overview `results/look1-dark-cells-overview-16x.png`) show faint coloured speckle and fine streaks in the darkest
cuticle, nothing that reads as grain; at the Web size (`crops/t1-web-today-x816-y1808-400master.png`) nothing. A
column spectrum of the streaked patch at (816, 1808) has no periodic peak (a pattern would): it is surface
structure, the same in today's master, the unrestored master and the base-only render.

**Measurement.** Truth from the repeat set: masters of disjoint group sets at 60 680, rendered alike with the
restoration off and the mean fold, registered onto a 14-group (then a 12-group) mean by an affine shift field
(`reg.py`, 0.08 to 0.18 px rms). On 64 px tiles of a fixed grid, `P(a - b) / (1/kA + 1/kB)` gives one group's
noise per band; tiles are classed by the truth's level and texture, never by the noise read
(`noise_pairs.py`, `results/noise-p1.json`, `noise-pk.json`).

- The metric fails where it must: a further 0.5 px misregistration of one arm raises the textured tiles' reading
  up to 8 times in 0.02-0.06 cycles/px and leaves flat tiles within 10 % (run, same files). Rich tiles are left
  out of every noise figure below.
- One group's noise is photon noise: power proportional to level (0.015 to 0.31 linear, factor 20 in level, the
  power per unit level stays within about 20 %), green variance 2.18e-5 x the green level in master units (red
  1.79e-5, blue 2.94e-5, both against green's level: under the colour carry red and blue hold green's noise), no read
  floor
  (`eval_dn.py` fit on a third pair, 1 203 flat tiles). Its spectrum falls 2 to 3 times from 0.06 to 0.5
  cycles/px (correlated by the gather and the carry).
- k-group averages (k = 1, 2, 4, 6; disjoint pairs) give the same single-group power at dark levels (0.003 to 0.03
  linear) within 10 % in 0.30-0.50 cycles/px and within 30 % in 0.15-0.30 (k = 2 and 4 within 10 %): averaging at
  one plane is 1/k where the noise is. At bright
  levels and in the lowest bands the k = 6 pair reads up to 2.5 times k = 1, because its two halves differ in more
  than noise: groups differ by about 1 % in level (`still-C8s.json`, signal 0.94 to 1.03 of the series' mean) and
  the first six groups are softer than the last six (test 6); no averaging removes that.
- The finished picture holds 2.7 to 4.2 groups' worth of averaging at its own depth (test 2).
- On screen: the default develop's slope (`tone_slope.py`, the master against its developed TIFF at the same
  pixels, `results/tone-slope.json`) is about 1 000 8-bit codes per linear unit at 0.0145 and 1 600 at 0.003. One
  group's green noise there is 0.55 and 0.41 codes rms; the finished picture's 0.27 to 0.34 and 0.20 to 0.25
  (DERIVED from the MEASURED parts). An 8-bit step alone is 0.29 codes rms. At the Web size the reduction divides
  fine-grain amplitude by about 3.7.

**Prototype.** Two denoisers written from their published descriptions (`denoise.py`): a sliding-window empirical
Wiener filter (16 px windows, Yaroslavsky) and non-local means (scikit-image, BSD-3; Buades, Coll and Morel). Each
run told the variance (the model above over k, per pixel from the smoothed green level, and the measured noise
spectrum) and blind (one sigma from the crop's own finest-band MAD), with the strength swept. Scored against the
12-group truth on four 384 px crops of dark body in focus at 60 680 (`eval_dn.py`, `results/dn-p1a.json` for one
group, `dn-p2a.json` for two): real detail kept, `cross(D, T) / cross(X, T)` (fooled only by a denoiser whose
error correlates with the truth); noise left, `[P(D - T) - P_T] / [P(X - T) - P_T]`. One group as input:

| Arm | Dark flat: detail kept 0.06-0.15 / 0.15-0.30 | Dark flat: noise left 0.15-0.30 / 0.30-0.43 | Dark textured: kept 0.15-0.30 | Bright: kept, noise left |
| --- | --- | --- | --- | --- |
| Wiener, told, kappa 3 | 0.999 / 0.965 | 0.92 / 0.34 | 0.988 | 0.997-0.999, 0.99-1.00 |
| Wiener, blind, kappa 0.5 (its weakest) | 0.991 / 0.805 | 1.06 / 0.29 | 0.937 | 0.993-0.997, 0.99-1.00 |
| NL-means, told, h 1.0 | 0.995 / 0.952 | 0.90 / 0.37 | 0.994 | 0.998-1.000, 1.00 |
| NL-means, blind, h 0.4 (its weakest) | 0.878 / 0.621 | 1.39 / 0.46 | 0.898 | 0.983-0.996, 1.01-1.04 |

The blind arms take their one sigma from a crop whose noise is set by its bright parts, so they smooth the dark
areas hardest and destroy 6 to 40 % of their real 0.15-0.30 detail before removing anything the told arms do not
(a "noise left" over 1 is lost detail counted as error). Told, both filters remove half to two thirds of the noise
power above 0.30 cycles/px in dark flat areas and leave the bright areas alone. With two groups as input (about the
finished picture's level) the order is the same. MEASURED.

**The pair.** Today's finished master against the same master with the told Wiener filter (kappa 3, the noise
model over 1.9, the lower bound of test 2) in three dark regions, developed alike
(`pair_dn.py`; `owner-pairs/t1-dark-body-today-vs-denoiser-told-x816-y1808-400px.png`, its Web view, and
`t1-pronotum-dark-...-x3488-y5248-400px.png`; panels today | denoised | difference x16 about mid grey). The change
is 1.7e-4 to 3.3e-4 linear rms (0.2 to 0.3 codes). The two cannot be told apart at native scale; the difference is
flat fine grain with no structure; at the Web size nothing. VERIFIED by eye.

**Verdict: N1, negative.** A denoiser told the variance is the right kind (the blind one harms dark detail first),
but at 8 s and ISO 100 the close-up's dark tones carry under half a code of grain and there is nothing visible to
take out. Known ground: D9 (learned restoration, invisible), D7 (variance map, proposed), qh-compute idea 6. New:
the repeat-set truth, the 1/k law at one plane, the noise in display codes, the told-against-blind comparison at
matched detail.

## Test 2: more groups per plane against a finer focus step

**Measurement.**

- At one plane, averaging is 1/k (test 1). The default fold treats repeat groups like a plain mean for noise: the
  6-group default-fold pair reads the same single-group power as the 6-group mean pair in 0.15-0.50 cycles/px
  (1.00 to 1.04) and up to 1.2 times in the lowest band (`noise-pk.json`, `d6` against `p6`). So IQ 1 /
  DI A49's worry (fixed-focus bursts do not average) does not hold at this plane. The same default-fold master
  reads 0.97 / 0.94 / 0.87 of the mean's signal in 0.15-0.25 / 0.25-0.35 / 0.35-0.45 cycles/px with glints left in
  (`sharp_mean.py`, `results/sharp-mean.json`) and 1.00 to 1.01 with them clipped (below): the glints, not the
  texture.
- Across planes, the swap experiment (`swap_arm.py`, `swap.py`, `results/swap-summary.json`): the product's base
  groups (pf, 64 planes, step 17) and its odd half (ho, 32 planes, step 34) rendered twice, once with the group at
  60 680 swapped for repeat-set group 2. Everything else equal, the masters differ by `w x (g1 - g2)`, `w` the fold's
  weight on that plane; the groups' own difference is read from their single-group renders. On 71 tiles in focus
  at 60 680 the median per-tile `w` in 0.15-0.30 / 0.30-0.43 cycles/px is 0.48 / 0.59 (full) and 1.01 / 1.01
  (half). The control failed first: on 1 015 tiles 6 or more planes away, where `w` should be near 0, it reads 0.34
  / 0.24 (full) and 0.49 / 0.29 (half), because one swapped frame moves the joint alignment by a few hundredths of a
  pixel everywhere and sharp texture turns that into a difference. Subtracting that background in power gives `w`
  0.33 / 0.53 (full) and 0.89 / 0.97 (half): if the weights through focus are Gaussian in plane index, the fold
  averages `sqrt(2) / w` = 2.7 to 4.2 planes at step 17 and 1.5 to 1.6 at step 34 (DERIVED from MEASURED parts).
- A second, weaker reading agrees on the direction: the product's master against the repeat-set truth, past the
  optical cutoff (0.43-0.50, noise only) on 77 flatter tiles at 60 680, reads 1.9 groups' worth at step 17 and 1.4
  to 1.5 at step 34 (`neff.py`, `results/neff2-summary.json`); real differences between a 40-minute-later repeat
  and the stack can only lower it, so it is a lower bound.

**The review's repeat-set finding, reproduced my way and located.** The review of qh-compute found that six
groups of the repeat set through today's engine keep only 0.35 to 0.43 of two groups' green signal at 0.30-0.40
cycles/px, cause not shown, and asked whether the same loss sits between neighbouring planes of a real stack. Arms
(all restoration off, base groups only, every group rendered alone as well; `finest.py`, `sharp2.py`,
`plane3.py`, `stack_vs_best.py`; `results/sharp2*.json`, `plane3*.json`, `stack-vs-best*.json`):

- *The estimator.* Signal transfer of an arm X relative to one group alone: `cross(X, a) / cross(b, a)`, `a` and
  `b` single groups independent of X (the cross with an independent group holds signal only), every panel
  registered onto the anchor by an affine field and Fourier-shifted (no resampling loss), 64 or 128 px tiles textured
  in the anchor. Controls: a 0.5 px Gaussian on one group reads 0.87 / 0.73 / 0.60 at 0.15-0.25 / 0.25-0.35 /
  0.35-0.45 (falls where it must); the Catmull-Rom emulation at phase 0.5 reads what its transfer predicts
  analytically (0.97 / 0.88 / 0.79 / 0.66 against 0.95 / 0.87 / 0.77 / 0.63 by band).
- *The measure is fooled by glints, in the direction of a loss.* On the close-up's in-focus scales nearly every
  textured tile holds a glint near the pin; a pinned glint's plateau changes shape between a single group, a fold of
  several and the highlight fusion, and its harmonics dominate the fine-band cross. With glints included, the stack
  read 0.63 / 0.55 of its best group at 0.30-0.35 / 0.35-0.40 and the default product path (highlight groups fused)
  0.19 / 0.03. With every panel clipped at 0.5 linear (glints made alike in all arms, the body's texture below
  untouched) the same arms read 0.92 / 0.94 and 0.56 / 0.48, and the default path's remaining shortfall is the
  highlight fusion itself (its render with `STREHL_HIGHLIGHT_FUSION=off` is byte-identical to the base-only stack,
  `92fcd056...`): it replaces the pinned glints and their guard band with the short groups' real values. Inspected at
  native scale and three times enlarged (`crops/t2hf-glint-zoom3-x1700-y4140-160px.png`, today | fusion off, both
  finished, then both unrestored), today's glints are coloured and shaped where the fusion-off picture has white
  plateaus, and the scales around them are the same. So that reading is the fusion doing its job, not a loss, and
  every figure below is read with glints clipped. VERIFIED by eye.
- *Six late groups at one plane* (groups 11-16: no fall-back, two rebuilt after a slip; reference group 2, each arm
  over the six singles' median; `results/sharp2-clip05.json`, unclipped `sharp2.json`):

  | Arm, glints clipped at 0.5 | 0.06-0.15 | 0.15-0.25 | 0.25-0.30 | 0.30-0.35 | 0.35-0.40 |
  | --- | --- | --- | --- | --- | --- |
  | The engine's mean of the six (mean fold) | 1.00 | 1.01 | 1.00 | 1.00 | 0.99 |
  | The engine's default fold of the six | 1.00 | 1.01 | 1.01 | 1.01 | 1.01 |
  | This lane's mean, affine placement, Fourier shift | 1.00 | 1.01 | 1.00 | 1.01 | 1.01 |
  | This lane's mean, re-registered per 128 px tile | 1.00 | 0.99 | 0.98 | 0.97 | 0.96 |
  | The default fold, glints left in (for comparison) | 1.00 | 1.00 | 0.97 | 0.91 | 0.83 |

  Every late arm, singles included, reads 0.87 and 0.82 of group 3 at 0.30-0.35 and 0.35-0.40: group 3 was shot 35 s
  after the reference group, the late ones 5 to 9 minutes after it, and the scene changes over minutes (the review's
  own figure: 0.72 of the 0.30-0.43 signal for pairs 4.8 minutes apart). Averaging the late groups costs nothing
  against the groups themselves.
- *Three neighbouring planes of the stack* (60 663, 60 680, 60 697, glints clipped; `plane3-clip05.json`), against
  plane 41 alone: planes 40 and 42 alone 1.01-1.07 and 0.89-0.94 (as sharp at that depth, within the reference's
  scatter); this lane's exact local mean of the three 0.98-0.99; the engine's three-plane mean fold 0.99-1.00; its
  default fold 1.07-1.11 (it picks the sharper plane per coefficient). The Catmull-Rom emulation on top of the
  single renders (0.93 / 0.90 / 0.83) overstates the engine's cost: a lone group's members 2 to 4 are already
  resampled at 0.2 to 0.6 photosite, so a stack's warp moves the phases rather than adding a pass.
- *The whole stack against its best single group* (pf-off against pp41-off, glints clipped, 64 tiles):
  0.97 / 0.91 / 0.92 / 0.94 at 0.15-0.25 / 0.25-0.30 / 0.30-0.35 / 0.35-0.40; hard-max selection 0.97 / 0.90 /
  0.91 / 0.88; the odd and even halves 0.92-0.94 / 0.85-0.87 / 0.84-0.88 / 0.80-0.89. At native scale the stack and
  its best group cannot be told apart (`crops/t2-best-vs-stack-x3600-y5250-384.png`, stack | best group | today).

So, in the body's texture, averaging through today's engine keeps the groups' fine detail: six repeat groups at one
plane lose nothing against the groups themselves (mean fold or default fold), three near-repeat planes of the stack
lose nothing, and the whole stack keeps 91 to 97 % of its best single group's fine signal at 0.15-0.40 cycles/px.
Placement and resampling are not costing detail (the engine's plain mean keeps a single group's detail; a local
re-registration per tile keeps a little less, from its own jitter); the two fall-back groups were outside these arms.
The loss the review read is reproduced only where its conditions hold: with glints left in (the default fold of six
reads 0.91 / 0.83 at 0.30-0.35 / 0.35-0.40, because glint plateaus change shape under any fold) and between sets
minutes apart, the first six of which moved most inside themselves (test 6: 0.80 of the last six at 0.35-0.45).
MEASURED on one plane and one stack; that these two account for the review's whole 0.35 to 0.43 is ARGUED (its
arms were not re-read here). A gate or metric that judges fine-band signal on this subject must leave the glints and
their guard band out.

**Policy (DERIVED).** For the same capture time, one group at step 17 holds 2.7 to 4.2 groups' worth of averaging;
two groups at step 34 would hold 2 x 1.5 to 1.6 = 3.0 to 3.2. Within the measurement's spread the two are equal in
noise, and the finer step samples depth twice as densely (and keeps the fold's selection where the surface
slopes). So the better policy for the close-up is today's: spend time on a finer step, not on repeats. This confirms
qh-capture-02's model (more frames per plane and a finer step buy the same light per depth) within about 30 %, and
corrects the past-band reading (1.3 times per halving of the step), which underestimates the fold's averaging. At 8
s neither buys a visible change in the dark tones (test 1).

**Verdict: N2, negative for a change.** Known ground: C1 (light per depth), DI A49 / IQ 1 (burst averaging), the
matched-fusion lane's density law (fold.md: "with no sign of saturating" from 48 units down to 6). New: the
fold's weight on one plane measured in the engine on a real close-up, step 17 against step 34, and the repeat
groups' 1/k at one plane.

## Test 3: the veil beside hairs

**First look.** No hair or seta stands in front of a deeper surface in this framing: the rig lane's live view at
60 680 said so, and a search of the depth map for confident subject cells whose 5 x 5 neighbourhood spans 8 planes
or more (`look3.py`, `results/look3-depth-steps-overview-16x.png`) finds the scale fields (each scale a bump: the
"steps" are single scales, `crops/t3-today-x1024-y4112-400px.png`), the pronotum's outline and one strong step: the
eye (in focus at planes 36 to 53, dark, 0.02 to 0.05 linear) over the bright pronotum and its brown fringe of
setae (planes 9 to 22, 0.3 linear), at (560..960, 3904..4304).

**Measurement.** Profiles across that edge, 107 rows, the edge placed per row on today's master (its largest
smoothed step) and the same columns read in the other masters after registration (`t3profile.py`,
`results/t3profile.json`). Excess over each panel's own level 40 to 60 px into the eye:

| Panel | d = -16 | -12 | -8 | -4 | 0 | +4 | +8 | +16 (bright side) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Today's master (level 0.034 at -60..-40) | +0.004 | +0.005 | +0.000 | +0.022 | +0.165 | +0.318 | +0.331 | +0.282 |
| Restoration off | +0.004 | +0.008 | +0.003 | +0.027 | +0.163 | +0.292 | +0.301 | +0.266 |
| Single plane 16 (the pronotum sharp, the eye 30 planes out) | -0.001 | +0.006 | +0.016 | +0.019 | +0.049 | +0.118 | +0.181 | +0.237 |

Plane 16 shows both effects a veil would leave: the defocused eye's spill over the pronotum (its level near the
edge falls to half of that 16 px out) and the pronotum's light on the eye side out to about 12 px. Today's master
shows neither: on the eye side nothing above the eye's own texture beyond 4 px (the +0.004 to +0.005 at 12 to 16
px is non-monotonic and 1 % of the bright side's level), and the bright side does not dip near the edge. The
predicted spill from the through-focus law fitted on this stack (below: c of about 0.27 px of Gaussian blur a plane
in the coarse band, so sigma of about 8 px at 30 planes) matches plane 16's 12 px reach (DERIVED). The fold took
the eye from the eye's planes and the pronotum from the pronotum's, right to the edge. Panels (one fixed
transform, x3): `owner-pairs/t3-eye-edge-today-unrestored-plane49-plane16-x560-y3904-400px.png` (today |
unrestored | plane 49 | plane 16; the single planes registered on a block where each is sharp, so their far side
is approximate).

**The through-focus law on this stack** (`focus_tf.py`, `focus_fit.py`, own estimator below): green's band energy
through focus is Gaussian in plane index to 2 to 4 % of its peak (median relative residual), symmetric (left over
right width 1.02 to 1.05, 16-84 % 0.80 to 1.29), power FWHM 18.1 / 13.0 / 10.3 planes (310 / 220 / 175 units) in
the three bands. Consistent with SYNTHESIS facts 1077 to 1084.

**Verdict: N3, negative; no prototype.** At 2.8x the depth steps are larger in pixels, but in this framing there is
no hair over a deeper surface and the one strong step carries no veil in the finished picture; the bar for a
depth-aware correction (a visible veil) is not met. Known ground: F4 (refused on evidence), F5 (6 % of a hair's
contrast, half kept), facts 1298 / 1310 (the fold manufactures the halo). What would reopen it: a close-up with a
seta or antenna crossing a sharp deeper surface (a capture request, not shot tonight).

## Test 4: red's own focus

**The offsets, two estimators.**

- Own estimator (`focus_tf.py`, `focus_fit.py`; member 1 of every base group restored by the codec's tool, each
  CFA lattice's band energy per 64-lattice-px tile with the noise bias removed under the model, a Gaussian fit in
  plane index per tile, colour and band; `results/tf-product-fit-summary.json`, `tf-m1-fit-summary.json`):

  | Stack | Tiles | Red offset, B1 / B2 / B3, units (planes) | Null G2 - G1 | Red offset in green's widths, B1 / B2 / B3 | Red kept at green's focus, B3, p10 / median |
  | --- | --- | --- | --- | --- | --- |
  | Close-up, night 11 | 377 | +40.5 / +39.7 / +39.4 (2.32 to 2.39) | +0.06 planes | 0.13 / 0.18 / 0.22 | 0.72 / 0.86 |
  | M1, closest focus, f/8 | 3 198 | +49.2 / +51.5 / +52.4 (3.8 to 4.0) | 0.00 | 0.24 / 0.35 / 0.43 | 0.65 / 0.70 |

  The estimator is calibrated by M1: it reads M1's red at 51.5 units where the colour-focus lane read 51.1 / 52.0,
  and its finest band's ratio, 0.43, sits where that lane's B2 ratio sat (0.39 to 0.48). Blue on the close-up:
  +14.3 units (0.84 planes), kept 0.98.
- The F3 lane's estimator, in the engine (`STREHL_COLOUR_FOCUS=on` render log): red +2.63 frames (IQR 2.28 to
  3.00, 96 tiles; 44.7 units), amplitude at its own focus 1.061 of that at green's (M1: 1.088), field centre +2.85,
  corner +1.64; blue +0.80, 1.006, not corrected; null -0.03 frames.

**The reopen line is not met.** Red's offset at 2.8x is 39 to 45 units, close to M1's 50 in units, but the close-up's
through-focus curves are about twice as wide in planes, so in units of green's width it is about half M1's (0.22
against 0.43 by one estimator, kept 0.86 against 0.70). MEASURED.

**The arm anyway.** The F3 build at default settings, off (today's bytes) against on, both finished masters
(`test4.py`, `results/test4-summary.json`; 233 subject tiles chosen on off, by their own noise reading):

- Red amplitude on / off: 0.06-0.15 cycles/px median 1.020 (10th percentile 0.925); 0.15-0.30 1.001. Green and blue
  1.000.
- 88 of 233 tiles lose more than 2 % of red power in 0.06-0.15 (worst 0.70), F3's acceptance 7 again.
- The red-green fringe at edges (the top 2 % of off's gradient, the local mean removed): 1.009 (10th to 90th
  percentile 0.91 to 1.14); blue-green 1.000. No fall.
- Colour: R/G of tile means -1.3 % on subject tiles, +1.4 % on smooth ones.
- The pair (`owner-pairs/t4-colour-focus-off-vs-on-x1450-y4000-384px.png`, the tile with red's largest gain, 1.41;
  off | on | difference x8): the two cannot be told apart; the difference is red moving at scale rims and glints.
  VERIFIED by eye.

**Verdict: N4, negative.** Known ground: F3 (parked 2026-12-13), qh-raw-02 (the offset, close focus), the reopen
line in qh-compute's lead 3. New: the close-up's offset in band widths by a calibrated estimator, and the engine arm
on the owner's four-shot path (F3 runs there with the colour carry).

## Test 5: the restoration in linear light

**The arm.** `STREHL_RESTORE_DOMAIN=linear` (this branch, default `root`, today's bytes at the default: VERIFIED
on the close-up): `crates/strehl-cli/src/merge_cmd/optical-restore.rs`, `Domain`; the picture's kernel applied to
the linear samples, the glint cap at `BODY_CAP` x the body level in linear light, the excess carried, the noise
gate's one-frame variance in linear output units (`scale^2 (g s + f^2)`). Kernel, strength and every measurement
are today's. One render of the close-up, the same build as today's (`cu-lin-qhs`, `d5e33671...`; the log line
"square-root domain" in the restoration's summary is the unchanged description, not the arm).

**Readings** (`test5.py`, `results/test5.json`; qh-compute's tiles and classes, `lead1-cu.json`; against the
unrestored master; the unrestored master against itself reads 1 everywhere):

| Arm | Rich tiles' level R / G / B (152 tiles) | Green amplitude 0.06-0.15 / 0.15-0.30 / 0.30-0.43 / past 0.45 | Ring beside glints: samples under half / median / 10th percentile |
| --- | --- | --- | --- |
| Today (root) | 1.021 / 1.029 / 1.008 | 1.218 / 1.344 / 2.043 / 1.400 | 0.66 % / 0.982 / 0.776 |
| Linear | 1.002 / 1.005 / 1.002 | 1.206 / 1.327 / 2.009 / 1.374 | 8.41 % / 0.934 / 0.546 |

The ring reading is R3's (qh-compute `glint_ring.py`'s rule, the whole frame in 512 px blocks: 8 235 glint core
samples at 16 x their 31 px median, 115 033 annulus samples 3 to 8 px out). Today's level matches qh-compute-02's
reading to the third decimal (reproduced, not a review of its cause). The linear arm keeps the level as recorded
and the same detail (1 to 2 % less lift, 2 % less noise past the cutoff), but its kernel rings beside every glint:
the capped glint, four times its body in linear light, is a step the kernel overshoots, where the root compresses
it to a step of two. The pair, one fixed transform (`owner-pairs/t5-restoration-root-vs-linear-vs-unrestored-x1450-y4000-384px.png`
and the glint close-up `t5-glint-...-x1694-y4119-192px.png`; today | linear | unrestored | difference x16 or x8):
the difference shows concentric rings round every glint and a slightly lower level over the scales; at native scale
the glints sit in a darker surround only on close inspection. VERIFIED by eye.

**Verdict: N5, negative as built.** The square root is what keeps glint rings rare; moving the filter to linear light
fixes the level and breaks the glints. qh-compute-02's level-keeping correction (which keeps the root) is the
better route. Idea 9 (a window-local design near glints) was not reached (see the list).

## Test 6: what the repeat, settle, ISO and dark sets show

**Measurement.**

- Motion inside a group (`strehl-cli stillness series` on `C`, `results/still-C8s.json`): members' displacement from
  their nominal places, rms over the group, 0.06 to 0.45 px across and 0.05 to 0.31 down; the worst tile 0.19 to 0.92
  photosite; 3 of 16 groups past half a photosite (groups 1, 12 and 16). The engine's assembly over the 16 groups
  (the mean render's log): 3 refused ("a shot slipped by a whole photosite": groups 1, 12, 16) and rebuilt from measured positions, 2
  ("offsets unmeasurable") folded as member 1 alone, residuals 0.22 / 0.24 photosite rms. On the product stack: 12 of
  64 groups rebuilt, residuals 0.22 / 0.23 photosite rms (qh-compute's cu-def log).
- Why groups 9 and 10 fell back to one shot (their own renders' logs, `g9-off`, `g10-off`): the gate measures each
  member's offset from ten windows across the frame; in group 9 member 3's windows (in group 10 members 2 and 3's)
  registered in fewer than five windows and disagreed by more than 0.05 photosite, so the frame was "NOT placed";
  the witness then read "too little scene structure", and N11's rebuild found "no member could be placed", so the
  group was folded as member 1 alone, although members 2 and 4 (group 9) and 4 (group 10) were measured to 0.003 to
  0.009 photosite. One member that moved unevenly costs the other three. What a one-shot plane costs where it is the
  sharpest plane (`oneshot.py`, `results/oneshot.json`; each group alone, against the four-shot neighbours 11 to 13,
  reference the product's own group at 60 680, 63 textured tiles, glints in): signal 0.92 and 0.92 at 0.15-0.25,
  0.85 and 0.83 at 0.25-0.30 (the readings above 0.30 scatter too much to use), and fine-band noise power 1.63 times a
  four-shot pair's on the flatter tiles. MEASURED; on the product stack no group fell back (cu-def log: 0 folded as
  one shot), so the cost is the repeat set's, a capture with more motion inside its groups would pay it.
- Motion between groups (`shift_series.py`, member 1 of each group against the first, G lattice, affine fit, in
  sensor px; `results/shift-C8s.json`): over the 8.8 minutes the picture moved 1.2 to 1.5 px in one axis (most of
  it in the first 2.5 minutes) and 2.2 px in the other (steadily, about 0.25 px a minute), with a scale change of -95
  ppm (0.45 px at the frame's edge); the residual of each group's affine fit over the blocks grows from 0.05 to 0.20
  lattice px (0.1 to 0.4 sensor px) over the series: the drift is not rigid, as the review found.
- Does the fusion remove it or blur over it (`sharp_mean.py`): registration removes the drift between groups (the
  census reads 0.02 px median, `t14-mean` log). A 6-group mean of the series' last groups keeps a single group's
  detail in every band (1.00 to 1.02 of group 3's, 0.02 to 0.45 cycles/px). A 6-group mean of the first groups keeps
  0.98 / 0.95 / 0.90 / 0.80 of the last six's in 0.06-0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.45; the 12-group mean
  that mixes them, 0.97 / 0.92 / 0.79 of one group's in the top three bands. The control: one group blurred by a
  0.5 px Gaussian reads 0.87 / 0.73 / 0.60 in the same bands. The early groups moved most inside themselves
  (stillness: drift 0.16 to 0.31 px against 0.06 to 0.15 later); the softness follows the motion inside a group, not
  the registration between groups. MEASURED, one series, with glints in the tiles (not re-read with them clipped;
  test 2 shows glints lower such readings, so the early groups' figure is an upper bound on their softness).
- The dark sets: a 0.43-0.50 cycles/px noise-only band and dark-frame levels are qh-raw's territory and were not
  re-read here; the ISO set E was not read (qh-capture's R4).

**O1, observation (not an entry): motion inside a four-shot group at 2.8x.** At 8 s a group takes 35 s, and the
stand moves 0.1 to 0.9 photosite in that time while the series drifts 0.4 px a group. A fifth of the groups are
refused and rebuilt, and the groups that moved most are measurably softer in the band above 0.25 cycles/px. Not
shown as a visible defect: the effect sits where the optics pass little (the green cutoff is 0.44 to 0.46) and the
fold mixes neighbouring planes. Test that would settle it: per group of the product stack, its fine-band signal
(pair power with its neighbours) against its members' measured motion (the group record already holds the
offsets); if the moving groups are softer at native scale in a finished crop, propose a weight by measured motion in
the fold, or a retake rule at the host. Known ground: the four-shot gate and N11's rebuild (default), qh-capture-04
(the first plane after the approach), the heating hold's settle; the drift's cause (camera heat, survey 2) is not
re-measured here.

## Negatives

- **N1** grain in the deep body tones is under a code; a told denoiser is better than a blind one but changes nothing
  visible (test 1).
- **N2** repeats against a finer step: equal in noise within 30 %, the finer step also samples depth; keep today's
  policy (test 2).
- **N3** no veil in the finished close-up at its one strong depth step; no hair over a deeper surface in this framing
  (test 3).
- **N4** red's focus at 2.8x: 0.22 of green's band width, half M1's; F3 on gives red +2 % median and loses on 38 % of
  tiles (test 4).
- **N5** the restoration in linear light: level fixed, glint rings 13 times as frequent (test 5).
- **N6** the review's "averaging more frames loses the finest signal": in the body's texture it does not, at one plane
  (six repeat groups, mean or default fold: 0.99 to 1.01 of the groups' own detail) or across the stack's neighbouring
  planes (three planes 0.99 to 1.00; the whole stack 0.91 to 0.97 of its best group); the reading falls only with
  glints in the tiles or with sets minutes apart (test 2). The default fold averages repeat groups like a mean for
  noise too (1/k).

## Ideas not tested (each with the test that would settle it)

1. **The local design near glints (qh-compute idea 9).** R3 reading 2 on the close-up's glints with qh-compute's
   `qhc.local_restore` against today; the close-up has 8 235 glint core samples, enough to read. Not reached.
2. **The linear domain with a lower glint cap.** The ring comes from the capped step; a linear cap at 1.5 to 2 x the
   body might keep the level and the glints. Test: `STREHL_RESTORE_DOMAIN=linear` with `STREHL_RESTORE_GLINTS_CAP` at
   1.5 and 2, the same three readings.
3. **Motion-weighted groups (O1).** The per-group test above, then a fold weight from the members' measured motion.
4. **A veil where there is one.** A close-up with a seta or the antenna across a sharp deeper surface; the profile of
   `t3profile.py` against plane-by-plane panels.
5. **Red's offset field.** The engine reads red +2.85 planes at the centre and +1.64 at 0.8 of the way to a corner
   (the estimator's field fit); qh-raw read the opposite trend on another close-up. Both are within the scatter of
   one median; a second close-up subject would settle whether a field matters.
6. **Denoising at the HDR export.** The owner's HDR preset puts dark tones on a brighter display; the told-denoiser
   pair developed at the HDR preset and viewed on the owner's screen would test whether a fifth of a code becomes
   visible there. ARGUED unlikely (the noise scales with the picture).
7. **A better gather kernel for the four-shot assembly.** Members 2 to 4 of every group sit 0.2 to 0.6 photosite off
   the grid and are resampled by Catmull-Rom, whose transfer at 0.30-0.40 cycles/px is about 0.63 to 0.77 at phase
   0.5 in both axes (DERIVED, `shadow.cr_weights`; the emulation matches it) and near 1 on the grid; Lanczos-3 is
   refused with the pixel-shift assembly ("implemented on the default banded Catmull-Rom gather only", this lane's
   `p6b-l3-mean` render). Test: a Lanczos or windowed-sinc gather for the assembly behind a switch, a single group
   against today on in-focus tiles with glints clipped. Known ground: M118 (Lanczos-3 +0.09 to 0.11 dex end to end,
   2.9 to 3.9 times the merge's wall time).
8. **The swap experiment with a pinned warp map.** The control's background (0.24 to 0.34 in `w`) is the joint
   alignment moving; loading one sidecar for both renders (`STREHL_WARPMAP`, a sidecar solved with the swapped
   frame's placement fixed) would remove it and sharpen test 2's figures.
9. **The ISO set E and the settle set C2.** Not read here (qh-capture's R4 and R2 cover them).
10. **A fall-back that keeps the members it could place (test 6).** Groups 9 and 10 fell to member 1 alone because
    one member's windows disagreed; rebuilding from the placed members (N11 already rebuilds from two shots) would
    keep three of four. Test: the two groups rendered with such a rule, their fine-band signal and noise against
    today's.
11. **The review's arms re-read with glints clipped.** Its six-against-two figure (0.35 to 0.43) re-read on its own
    masters with every panel clipped at 0.5 and its halves' time apart matched would show how much of it the glints
    and the minutes account for (ARGUED above to be most of it).

## References

- L. Yaroslavsky, "Local adaptive image restoration and enhancement with the use of DFT and DCT in a running window",
  Proc. SPIE 2825 (1996).
- A. Buades, B. Coll, J.-M. Morel, "A non-local algorithm for image denoising", CVPR 2005; scikit-image's
  `denoise_nl_means` (BSD-3), used as a library.
- J.-L. Starck, F. Murtagh, A. Bijaoui, Image Processing and Data Analysis (1998), the generalised Anscombe
  transform; M. Makitalo, A. Foi, "Optimal inversion of the generalized Anscombe transformation for Poisson-Gaussian
  noise", IEEE TIP 22 (2013) (the variance-normalised form used here is the same idea; `denoise.py`).
- The project's own: qh-compute.md (entries 02, ideas 6, 8, 9), f3-focus.md, fold.md F3, qh-raw.md entry 02,
  qh-capture.md entries 02 and 04, the known-ground map qh-ground.md.

## Kept on disk, and the commits

- Kept in `C:\strehl-scratch\impl\qh-shadow\` for a review (19 GB, under the lane's 25): the masters of
  `cu-lin-qhs`, `cu-f3-on`, `cu-hf-def`, `pf-off`, `pp40-off`, `pp41-off`, `pp42-off`, `pq3-mean`, `t12x-mean`,
  `p1a-mean`, `p1b-mean`, `p6a-mean`, `p6b-mean`, `p6b-def` and the single groups `g1`, `g4` to `g6`, `g9` to `g16`
  (`render\<tag>\master.tiff`, each with its log), the arms (hard links, no space of their own), the two builds
  (`bins\`), the developed TIFFs and the work JSON. Deleted once their numbers were recorded: `c16-mean`, `t14-mean`,
  `p2a-mean`, `p2b-mean`, `p4a-mean`, `p4b-mean`, `p6a-def`, `ho-off`, `he-off`, `hos-off`, `pfs-off`, `pp16-off`,
  `pp49-off`, `pf-hm`, `pq3-def`, the three renders byte-identical to others (`cu-root-qhs` and `cu-f3-off` to cu-def,
  `cu-hf-off` to `pf-off`), every `result.tiff`, both cargo target trees. Each is rebuilt by its command above
  (SHA-256 in `results/renders.txt`). Batch scripts 1 to 6 in `scripts/` hold every render's arguments.
- The F3 branch's worktree (`C:\strehl-scratch\impl\wt\qh-shadow-f3`, detached at cace97928, used only to build
  `bins\strehl-f3.exe`) was removed at the end; the scratch copies of the owner's three preset files were deleted.
- Evidence in git: `qh-shadow/scripts/`, `qh-shadow/results/` (summaries), `qh-shadow/crops/`,
  `qh-shadow/owner-pairs/`.
