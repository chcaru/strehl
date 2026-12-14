# Strehl image-quality frontier: restoration

Part of [the image-quality frontier plan](../2026-12-image-quality-frontier.md) (2026-12-10). Nothing
here is implemented. Evidence labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED.

**Status on 2026-12-13** (the plan's sections 14.4 and 14.5; records in
[experiments/frontier-impl-2026-12-10/](../../../experiments/frontier-impl-2026-12-10/README.md)):
- R1, in part, on since the owner's yes of 2026-12-11: a stack with 1 to 7 usable tiles is restored on a
  stored, screened fit of the same lens set-up (`STREHL_RESTORE_STORED_WHEN_SHORT=off` gives the
  eight-tile rule; `restore-gear.md`). The stored value is another stack's joint fit, above the DERIVED
  physical cutoff, so not more accurate; the lens-state rows from a sweep are not built and sweeps S1
  and S2 are not run (plan 14.4, row 32).
- R2: not started. R3: the settling experiment run on kept data, nothing built (`restore-gear.md`,
  round 3). R4, R5: not started.
- The refusal near clipping: a finding, not merged (`restore-bright.md`; plan 14.3, row 25).

## 5. Restoration

This section covers the optical restoration: the stage that runs once on the folded master and lifts the
fine bands toward a target, inside a noise budget the owner sets with Detail. Its source is the optics
lane's record ([optics.md](../../../experiments/frontier-2026-12-10/optics.md)), which is author-run and
measured green at one lens state (the lens's closest focus) on one night unless said. An independent
review ([review.md](../../../experiments/frontier-2026-12-10/review.md), claim 6) read the record's
sections 1.1, 1.4, 1.7 and 4.1 to 4.3 and its items O1 to O3, and re-ran what the surviving result files
allow. It changed three things here. The engine's cutoff at closest focus is about 10 % high, not 12 to
14 %. "The same sharpness at a fraction of the noise" is design arithmetic that was never rendered, on a
measure that cannot see what is given up. And R3 is not ready to build as the lane specified it: it now
begins with an experiment, and its build is conditional on the result. The aperture comparison, the
field map and the gauges were not reviewed. R1, R2 and R3 are one change: each alone makes the picture
worse or does nothing, so they are built behind separate switches and accepted together, and none of the
three is built before R3's experiment (R3 step 1) is done. R4 and R5 are measurements and log lines that
cost nothing at render. The aperture question the same record answers (its O4: f/8 stays) is the capture
stage's item [C4](capture.md#c4-aperture-f8-stays-f71-is-tried-again-after-the-restoration-is-rebuilt).

**Names, data and controls shared by R1 to R5** (optics.md sections 0 and 1.7).

- *The print sweeps.* The lane calls them "R1"; that label is an item here, so this section calls them
  the print sweeps. Rig night 2026-12-09 (`experiments/fixes-2026-12-09/rig.md`): a matte PLA print
  plus a razor at the lens's closest focus, seven four-shot through-focus sweeps of 30 positions
  (62600..62774, step 6 focus units) at f/5.6, f/6.3, f/7.1, f/8 and f/11 (ISO 100; 1/4, 1/3, 0.4,
  1/2, 1 s), f/11 at ISO 400 (1/4 s), and f/5.6 again. The RAWs are gone. The rig lane's per-group
  reductions survive (`C:\strehl-scratch\sw\rig\r1\<arm>\NNNN.npz`): for every 256 px tile (24 x 37)
  the cross-spectrum and auto-spectrum of the two assembled greens in 24 rings of 0.02 cycles/px, of
  contrast (image over mean). Signal is the cross-spectrum, because the noise of the two greens is
  independent. Noise is auto minus cross.
- *The ring method* (`optics/r1_transfer.py`). For each arm, fit each tile's B2 (0.15-0.30 cycles/px)
  through-focus curve with a Gaussian plus a constant. Keep the print's tiles whose peak is at least
  two steps inside the sweep and above 8x noise in every arm: 416 common tiles. Shift each tile's sweep
  to its own B2 best focus, pool the tiles in 6-unit bins, and fit each ring's pooled through-focus
  curve (Gaussian plus constant). A is the ring's in-focus signal power above the out-of-focus floor,
  z0 its best focus against the B2 peak, W its full width at half maximum. A ring is trusted when
  |z0| < 60, 40 < W < 260 and A > 20x its pooled error.
- *Controls, and how the method is fooled.*
  - Repeat, MEASURED: the two f/5.6 sweeps (first and last of the night) agree in ring power within
    2 % from 0.21 cycles/px up, 4-9 % from 0.13 to 0.19 and 12-16 % at 0.09-0.11, and in ring best
    focus within 2.5 units.
  - White-noise check, MEASURED: ring 0.03 noise 5.56e-6 against 5.0e-6 from the injected model (0.404
    DN/e, 1.334 DN read, level 230 DN; 1.334 DN is 3.3 e-, the rms read noise that
    [exposure.md](../../../experiments/frontier-2026-12-10/exposure.md) section 1 measures at ISO 100).
    Above 0.2 cycles/px auto minus cross is not shot noise: it is inflated by pixel-shift member
    misplacement
    ([P4](before-the-fold.md#p4-the-four-shots-of-a-group-measure-where-they-landed-and-assemble-them-exactly)),
    and floors go negative. So comparisons use signal ratios and the white-noise model, never the
    high-ring "noise".
  - The same aperture at a quarter of the exposure, MEASURED on the scarab's dense stacks (3.3; 460
    tiles): ring best focus and widths reproduce within 1-2 units, but the peak ratio does NOT read
    1.00. It reads 1.03-1.07 from 0.11 to 0.33 cycles/px, flat in frequency: 1.02-1.03 on the tiles
    from 450 to 715 DN, 1.12 on the darkest fifth. A term that depends on the level (a level 2-4 DN
    too low in the decode would do it, ARGUED). Between stacks at one level the method reproduces
    within about 3 %; between levels a factor of four apart it does not, and no such comparison is
    used in this section.
  - Plant on real pixels, MEASURED: the f/8 best-focus crops with both greens blurred by a sampled
    Gaussian of 0.6 px. The blur's power transfer is 0.893 / 0.672 / 0.429 / 0.241 at 0.09 / 0.17 / 0.25
    / 0.33 cycles/px and reads 0.895 / 0.674 / 0.432 / 0.245: right within 2 % to 0.33. Repeated on one
    in-focus f/8 group of the scarab's dense stack (`optics/dense_plant.py`, 0.6 and 0.4 px, 64 px and
    256 px tiles): within 2 % to 0.25 and 4 % to 0.37. An earlier line of the record called the
    estimator "5 to 15 % too mild"; that was an error in the planted reference and is corrected in the
    record (03:53).
  - Rings 0.03-0.07 have through-focus curves wider than the sweep (W 200-600 units). Their
    amplitudes are not used.
  - The object cancels only in ratios between apertures. Absolute transfers need an object spectrum.
    It is taken from f/11, assumed diffraction-limited, fitted as a power law over 0.06-0.20 and
    extrapolated above. So ratios between apertures are MEASURED and absolute transfers above 0.20
    cycles/px are DERIVED under those two assumptions.
  - The object must fill the pupil alike at every aperture. This target does not quite (R1 evidence,
    the pupil-fill control).
  - One scene, one magnification, one night. Green only.
- *Engine renders.* Engine `3fa3a84c3` (release), desktop settings, `--master`,
  `STREHL_OPTICAL_RESTORE_DUMP`; driver `optics/render.py`, reader `optics/dump_analyse.py`. E1 is
  `stack-1796817766087-6379` (f/8, closest focus, the print scene; master `d53c9a0f...`). M1 is a
  second f/8 stack at closest focus (the record quotes its log and does not name its folder). The
  overexposed capture is `stack-1796854665711-8919` (master `329b5d41...`). The other stacks' lines
  are quoted from the census lane's logs of the same engine and settings. Every rendered master is
  deleted; the restoration's log lines and the SHA-256 of each render are kept in
  `optics/results/render-log-extracts.txt`.
- *The product pair* (optics.md 3.6). The rig record's product stack of the scarab's head, captured
  twice on 2026-12-10: the same 52 planes (55760..56780, step 20), path and exposure ladder, ISO 100, at
  f/8 (`stack-1796903300319-8919`, 2 s base, a 0.2 s rung on every second plane, 721 s) and at f/7.1
  (1.6 s base, 1/6 s rung, 625 s, about 20 minutes later). Each rendered twice: defaults with the
  restoration's dump, and `STREHL_OPTICAL_RESTORE=off`. Masters f/8 `8a3fde3a...` / off `83d39399...`,
  f/7.1 `86facf4c...` / off `2db361c2...`. The f/8 stack was also rendered for the rig record
  ([rig.md](../../../experiments/frontier-2026-12-10/rig.md), "The product-path stack of the head"),
  with the same master hash. Reader `optics/product_pair.py`, green, on the 33 in-focus tiles of the
  same origin usable in both renders. Self-test: the f/8 render given as both arms reads 1.00 in every
  column. A subject the lane did not design its tests on.
- *The pair is not kept whole.* Of the product pair of 2026-12-10 the f/8 stack is kept
  (`stack-1796903300319-8919` under `C:\strehl-scratch\frontier\caps`; rig.md) and the f/7.1 stack was
  deleted for disk space, so no step below may render the pair again. Where an arm or an acceptance step
  names **the product pair protocol**, it means a new capture at close focus with `rig/fr.py` (commands
  in rig.md, `rig/seq5.sh` and `rig/seq6.sh`): positions 55760..56780, step 20 (52 planes), ISO 100,
  heater off, house asleep; `python fr.py product 55760 56780 20 800 100 2.0 0.2 every=2 tag=product`
  (f/8, 2 s, a 0.2 s rung on every second plane) and `python fr.py product 55760 56780 20 710 100 1.6
  0.1667 every=2 tag=product-f71` (f/7.1, 1.6 s, a 1/6 s rung). The numbers quoted from the pair of
  2026-12-10 stand as measured; those of the f/7.1 arm cannot be read again from the files. The f/8
  stack was kept at the review's request, for R3's experiment (R3 step 1).
- *The review's own numbers.* A figure the reviewer computed is marked "MEASURED by the reviewer, not
  independently checked" and comes from [review.md](../../../experiments/frontier-2026-12-10/review.md),
  claim 6. The reviewer's script read `optics/results/r1-transfer.json`, `r1-model.json` and
  `delivered-e1.json` and imported the lane's `r1_model.py` and `target_e1.py`; it is deleted with the
  review's scratch, and the review says what it did. The restoration dumps were gone before the review
  began. The reviewer re-made the designs on a dump synthesised from the record's printed
  signal-to-noise: the MTF, the ring and the line-spread width reproduce, the absolute noise rises do
  not (today's design reads x2.66 there against the render log's x5.57).
- *Labels.* An emulation of the engine's fit is not an engine result. A design computed on measured
  spectra is DERIVED. No rendered picture of the proposed restoration exists.
- *Record state.* optics.md in its final state (2026-12-10, 1403 lines). Its Summary, sections 3.3,
  3.5 and 3.6, "Not settled", "Rig requests" and the specification were read again after the lane
  finished.

### R1. The cutoff from the lens state; the fit becomes a check

Lane label: optics O1.

**What the owner will see.** Nothing alone: R1 must not ship without R3. With R2 and R3, at close focus
the restoration stops spending its largest gain where the lens passes nothing. How much grain that
saves, and at what sharpness, is R3's open question. Stacks that cannot measure themselves today (every
f/5.6 stack, and a stack whose frames disagree) are restored with the right curve, and the log warns
when a stack disagrees with the lens's stored row.

**Mechanism.**

1. *The physical cutoff.* A lens passes no detail finer than `fc = pitch / (lambda x N_eff)` cycles/px.
   `N_eff = N x r`, where N is the true f-number set on the camera and r belongs to the lens (with
   its converter) and its focus position only. At the lens's closest focus r is 2.2 to 2.3 (one
   measured row; the lane's figure is 2.30): f/8 works at about f/18. A colour channel passes a band
   of wavelengths, so its signal ends a little above the cutoff of its centre wavelength: green's
   ends about 7 % above (MEASURED by the reviewer on a planted band, not independently checked).
2. *What the engine does today.* VERIFIED in source for this document
   (`crates/strehl-core/src/optical-restore.rs:389`, `:437`;
   `crates/strehl-cli/src/merge_cmd/optical-restore.rs:131`, `:142`, `:2723`; `optical-cutoffs.rs`).
   `fit_cutoff` fits `A f^-alpha [MTF_diff(f / fc) sinc(f)]^2` to a stack's in-focus reference
   spectrum in the cube-root domain over 0.20-0.49 cycles/px, with fc on a grid from 0.40 to 0.90 in
   steps of 0.004 and alpha from 0.4 to 3.2. `fit_cutoff_joint` fits one green cutoff to all three
   channels; red and blue follow by wavelength (600 / 535 / 465 nm). `choose_cutoffs` uses the joint
   fit when it is below 0.88 (`JOINT_CEILING`) with a relative residual of at most 0.05
   (`JOINT_RESIDUAL_LIMIT`), else green's own fit, else the nearest stored fit of the same gear within
   16 000 focus units (`MAX_FOCUS_DISTANCE`).
3. *Why the fit reads wrong.*
   - The grid stops at 0.40. At closest focus green's cutoff at f/8 (0.38 to 0.40) is at or under
     that floor and far under it at f/11 (0.270); red (0.34 to 0.36) cannot be represented at all.
   - The model has one shape, diffraction. Where the lens is aberrated the fit lowers the cutoff and
     pushes the object exponent to its floor (alpha 0.40 against the measured 1.20), so the fitted
     "object" is wrong too.
   - The joint fit is a compromise between red, pinned at the grid floor, and blue, whose own fit is
     pulled up by a tail of short wavelengths. Green's own fit in the same logs reads 0.404 to 0.408,
     so the error sits in the joint constraint and the floor, not in green (the review's reading).
   - An f/5.6 stack's fit runs to its ceiling, and one stored constant stands in. A stack whose
     reference frames disagree cannot be fitted at all (R5).
4. *What a high cutoff costs.* The gain is tapered to zero from 0.85 of the cutoff to the cutoff
   (`TAPER_FROM`, a raised cosine). A cutoff set too high puts the taper past the real cutoff. The
   filter's largest gain then falls where the lens passes nothing, and the gain just below the real
   cutoff is understated.

**Evidence.**

The cutoff, without a model (optics.md 1.1, 1.5; the print sweeps):

- MEASURED: cube root of mean power per frequency against frequency, linear, zero crossing. f/11 at
  ISO 100 reads 0.2712 cycles/px (N_eff 25.9 at 535 nm); f/11 at ISO 400 reads 0.2689 (26.1). So
  the lane takes fc(f/11) = 0.270, N_eff = 26.0, and **N_eff / N = 2.30** with N = 11.31, the true
  third-stop value. One print target, one night, focus 62,600 to 62,774, green, 416 tiles.
- DERIVED from it by the true f-number: f/8 0.382, f/7.1 0.429, f/6.3 0.481, f/5.6 0.540. By
  wavelength at f/8: red 0.341, green 0.382, blue 0.440. These are the lane's values, and the tables
  of this section were computed with them.
- MEASURED, each arm's own cube-root zero: f/8 0.385, f/7.1 0.419, f/6.3 0.464, f/5.6 0.493 and 0.587
  (the two sweeps). Last trusted ring: f/8 0.33, f/7.1 0.37, f/6.3 0.39, f/5.6 0.41 and 0.45.
- MEASURED, a check that needs no object and no amplitude (1.5): a ring's through-focus width goes as
  1 / (nu (1 - nu)), nu = f / fc, for a diffraction-limited lens, so it is narrowest at half the
  cutoff. Ring of least width: f/11 0.15 (model 0.135), f/8 0.21 (model 0.19), f/7.1 0.23-0.25 (model
  0.215). The cutoffs hold to about +-10 %. The f/8 widths give the defocus scale: 0.0106 waves of
  defocus at the f/5.66 pupil edge per focus unit (94 units per wave).
- From November, outside this lane: N_eff 13.1 at f/5.6, which gives r = 2.32. It came from a spectrum
  fit wide open, the case this record shows to be unstable, so it is weak support and not an
  independent check (the review's reading).
- Superseded: the lane's request line of 01:45 quoted preliminary cutoffs (f/11 0.285, f/8 0.39); the
  rig lane's DERIVED N_eff of about 24 at f/8 was too pessimistic. It is about 18.

What the review found in that measurement
([review.md](../../../experiments/frontier-2026-12-10/review.md), claim 6, reasons 1 to 4; MEASURED by
the reviewer, not independently checked, unless said):

- The two zeros reproduce (0.2712, 0.2689). The method had no plant. Planted with a perfect lens at
  0.270 through the same rings and the same line, it reads 0.2656 and 0.2639: 1.6 to 2.3 % low. So a
  reading of 0.270 stands for a cutoff of 0.277, which scales to 0.392 at f/8.
- The zero moves with the choice of rings: 0.251 to 0.275 in the ISO 100 arm, whose line is pinned by
  its weakest ring (0.25), and 0.265 to 0.271 in the ISO 400 arm. The f/8 arm's own zero reads 0.365
  to 0.402 by the span of rings (0.385 with the lane's five) and, through the same plant, stands for
  0.39 to 0.42.
- With 0.382 the f/8 lens reads 1.17 times diffraction at 0.33 cycles/px, which no lens does. With
  0.400 it reads 0.81, in line with the rings below it.
- A channel has no single cutoff. A planted band of 500 to 590 nm centred on 0.270 reads the same
  zero as its centre (0.2644), but its signal ends at 0.289, 7 % higher. At f/8 that is about 0.41,
  where E1's dump shows green ending (0.39 to 0.41). A hard zero at 0.382 would remove a small real
  tail. The lane's design script itself used 0.39, not the 0.382 its specification states.
- **The reading adopted here: at focus 62,700 the physical green cutoff at f/8 is 0.38 to 0.40
  cycles/px, most likely 0.39 to 0.40, and N_eff / N is 2.2 to 2.3, at that focus position only.**
  Figures in this section that use 0.382, 0.429 or 2.30 are the lane's and may be up to 5 % low.

The engine's fit on the same spectra (1.4; MEASURED on an emulation, `optics/r1_model.py`
re-implements `fit_cutoff`; not an engine result):

| Arm | fitted fc | alpha | physical fc | ratio |
| --- | --- | --- | --- | --- |
| f/5.6 | 0.460 / 0.540 | 0.40 (floor) / 1.45 | 0.540 | 0.85 / 1.00 |
| f/6.3 | 0.436 | 0.40 (floor) | 0.481 | 0.91 |
| f/7.1 | 0.408 | 0.40 (floor) | 0.429 | 0.95 |
| f/8 | 0.400 (grid floor) | 2.50 | 0.382 | 1.05 |
| f/11 | 0.400 (grid floor) | 0.40 | 0.270 | 1.48, residual 0.83 |

- The two f/5.6 sweeps, the same lens and scene, fit to 0.460 and 0.540: the fit is not stable on an
  aberrated spectrum.
- DERIVED from the table: at f/8 with the engine's own fit for this scene (0.428, E1) the delivered
  contrast at 0.19 cycles/px is 0.72 of the target; at f/5.6 about 0.46.
- The review on this table: the fit's two shape parameters trade against each other. In the emulation
  the exponent runs to a limit (0.40 or 2.50) while the cutoff sits on the grid floor, and on E1 the
  engine's fit takes an exponent of 1.83 where 1.2 is measured. So the fitted number is not a cutoff
  in the plain sense. The "physical fc" column is the lane's (r = 2.30).

The engine itself on real stacks (1.7; MEASURED, render logs):

| Stack | lens state | cutoffs used R/G/B | per-channel fits | green cube-root | Detail "safe" |
| --- | --- | --- | --- | --- | --- |
| E1 | f/8, closest | 0.382 / 0.428 / 0.492 (joint, residual 0.016) | 0.400 / 0.404 / 0.548 | 0.397 | 0.70 px, designed noise rise **x5.57** against a budget of 1.7 |
| M1 | f/8, closest | 0.389 / 0.436 / 0.502 (joint, 0.011) | 0.400 / 0.408 / 0.556 | 0.404 | 0.70 px, **x7.79** |
| overexposed | f/8, closest | 0.382 / 0.428 / 0.492 (green's own; joint 0.568, residual 0.125) | 0.548 / 0.428 / 0.548 | 0.431 | 0.70 px, **x4.19** |
| butterfly | f/8, focus 22657 | 0.564 / 0.632 / 0.727 (joint, 0.0003) | 0.568 / 0.600 / 0.708 | 0.582 | 0.67 px, x1.65 (the budget binds) |
| butterfly | f/5.6, focus 22667 | 0.685 / 0.768 / 0.884 STORED (fit at its ceiling, 0.880) | 0.900 / 0.828 / 0.628 | none | 0.58 px, x1.68 |
| scarab | f/5.6, focus 20108 | STORED 0.768 (fit at its ceiling, 0.900) | 0.800 / 0.816 / 0.900 | none | 0.70 px, x2.06 |

- MEASURED: at closest focus the engine's cutoffs are high. Against the lane's 0.382 the joint fit
  (0.428, 0.436) is 12-14 % high. Against the review's 0.38 to 0.40 it is **about 10 % high (7 to
  14 %)**. E1's dump shows where each channel's reference signal ends: red is zero from 0.35 (2.9e-5 at
  0.33 against 0.099 at 0.11), green from 0.39-0.41, blue keeps a small tail to 0.49 (the blue filter's
  short wavelengths). Red's own fit sits on the grid floor (0.400; the reviewer verified in source,
  lines 396 and 447, that it cannot go under). The joint fit lands at green 0.428, between red (which
  cannot go under the floor) and blue (own fit 0.548, pulled up by the tail). Green's own fit in the
  same logs is 0.404 and 0.408: the error is in the joint constraint and the grid floor, not in green.
  Lowering the floor may remove most of it. That arm was not run; it is the first arm of step 9.
- MEASURED: the engine's model-free estimate for green (`cube_root_cutoff`: 0.397, 0.404) is 4-6 %
  above the lane's 0.382 and at the top of the review's span. It is the better number, and today it
  is only printed.
- MEASURED: f/5.6 stacks never measure their cutoff. The fit runs to its ceiling on all four in the
  census, so every f/5.6 picture is restored with one stored diffraction curve (0.768).

The pupil-fill control (1.9; `optics/glint_fill.py`, MEASURED). The aperture-ratio method assumes the
object sends the same light to every part of the pupil. A mirror-like facet sends the lamp's image
into a cone; where the cone is narrower than the pupil, a wider stop adds light to the body and not to
the glint.

| | f/5.6 | f/5.6 repeat | f/6.3 | f/7.1 | f/8 | f/11 |
| --- | --- | --- | --- | --- | --- | --- |
| glint flux over body, against f/8 (743 glints; median, quartiles) | 0.74 (0.68-0.80) | 0.74 (0.68-0.81) | 0.85 (0.80-0.90) | 0.96 (0.93-0.99) | 1 | 0.95 (0.89-1.01) |
| if the cones were narrower than every pupil | 0.50 | 0.50 | 0.63 | 0.79 | 1 | 2.00 |

- From f/11 to f/8 the glints keep pace with the body (0.95, not 2.0): they fill the f/8 pupil. **The
  absolute scale, f/8 against f/11, and so the cutoff and r, are not touched by this.** Opening past
  f/8 the glints fall behind (R2 carries the consequence).
- The body alone cannot be read: only 10 of 768 32 px blocks are free of glints, and on them the two
  f/5.6 sweeps disagree (0.69 and 0.91 of f/8 in 0.06-0.15 cycles/px). That control FAILS and the
  reading is not used.

A second subject: the product pair at focus 56,300 (3.6, and the rig record's render of the f/8
stack, rig.md, "The product-path stack of the head"). What the engine read (MEASURED, render logs and
dumps):

| | f/8 | f/7.1 | ratio (aperture: 1.12) |
| --- | --- | --- | --- |
| Green cutoff, joint fit (used) | 0.464 | 0.516 | 1.11 |
| Green's own fit / cube root | 0.436 / 0.431 | 0.504 / 0.501 | 1.16 / 1.16 |
| Physical, r = 2.12 (O1, DERIVED) | 0.414 | 0.465 | 1.12 |
| Modelled system MTF at 0.2 / 0.3 | 0.47 / 0.22 | 0.56 / 0.30 | 1.19 / 1.36 |
| Designed noise rise in 0.30-0.50 (budget 1.7) | x4.84 | x1.93 | |
| Delivered rise on the usable tiles | x6.49 | x1.97 | |
| In-focus tiles used | 33 of 40 | 39 of 41 | |

- MEASURED (the f/8 render log of the rig record): cutoffs used R / G / B 0.414 /
  0.464 / 0.534 (joint, residual 0.0042). The Detail line reads "target 0.70 px chosen of 0.70-0.35
  in 0.01 px steps, designed rise x4.84 -- even the widest target exceeds the budget, so it is used",
  the budget being 1.70. Green noise power in 0.30-0.50 cycles/px x4.84 designed and x4.89 by the
  kernel's own account; red x2.88 and x2.87. The kernel's amplitude gain on green by band 0.1-0.2 /
  0.2-0.3 / 0.3-0.4 / 0.4-0.5 is x1.29 / x1.58 / x2.25 / x3.53. The engine believes the green system
  delivers 0.05 at 0.4 cycles/px and restores it to 0.18.
- DERIVED by the lane (O1): r is about 2.12 at focus 56,300, a green cutoff of 0.412-0.415 at f/8. The
  three estimators (0.464, 0.436, 0.431) are each divided by what the same estimator over-reads at
  closest focus (1.12, 1.06, 1.04). It fits the scarab's dense sweeps: signal ends at 0.37 at f/8 and
  0.41 at f/7.1, which is 0.88 of 0.414 and of 0.465, as on the print (0.86). The division ties it to
  the closest-focus figure: with the review's 0.39 to 0.40 there, the same arithmetic gives 0.42 to
  0.43 at f/8 and r about 2.05 (this document's arithmetic). So the cutoff at 56,300 is 0.41 to 0.43,
  DERIVED, and not an independent second row.
- MEASURED (3.6): at f/8 the restoration's largest gain, 4.38, is at 0.41 cycles/px, where the merged
  signal-to-noise is 0.5. It applies 2.8 at 0.43-0.45, at or past the DERIVED cutoff (0.41 to 0.43),
  where the signal-to-noise is under 0.1.
- MEASURED (3.6): the fit follows the aperture (0.516 against 0.464, a ratio of 1.11), so on a real
  stack the fit is not pinned to its grid floor as the emulation on the print's spectra was.
- Reading. The joint fit stands 8 % above the stack's own cube-root estimate on all three f/8 stacks
  (0.464 / 0.431, 0.428 / 0.397, 0.436 / 0.404; this document's arithmetic on the logs). So the lane's
  finding 1 (the cutoff is taken too high) and finding 3 (the widest target is over the budget and is
  used; the largest gain sits past the signal) repeat on a subject the lane did not design its tests on.
  The size of the excess at 56,300 (12 % with the lane's cutoff, 7 to 10 % with the review's) is by
  construction of the DERIVED cutoff; the disagreement of the three estimators and the gain past the
  signal are measured.
- The like figure. rig.md sets the fitted 0.464 beside "0.38", which is the cutoff at closest focus
  (62,700). The product stack sits 6 000 to 7 000 units from there. The figure to compare with at
  56,300 is 0.41 to 0.43, and it is DERIVED, not measured. Where this section writes 0.414 or 0.465
  it is the lane's value.

Not measured: r by a sweep anywhere but 62,700, and that one row is good to about 4 %. The second anchor
is UNVERIFIED: at focus 22,660 the butterfly's f/8 stack gives r between 1.39 and 1.51 (joint fit 0.632,
green's own 0.600, cube root 0.582; which of the three is right is not known). Red and blue cutoffs by
sweep (the reductions are green only). r with the converter off, or for any other lens. Whether r is the
same at every aperture: the arms' own cube-root zeros agree with the scaled value within 1 % at f/8, 2 %
at f/7.1, 4 % at f/6.3 and 9 % either way at f/5.6 (this document's arithmetic on 1.1).

**Specification.**

1. *Model.* `fc(channel) = pitch / (lambda x N x r)`, with `r = N_eff / N` a property of the lens
   (with converter) and its focus position only, and N the true third-stop f-number (11.31 for f/11,
   7.127 for f/7.1). Wavelengths stay 600 / 535 / 465 nm (E1: red ends at 0.345, green at 0.39-0.40,
   blue keeps a tail to 0.49). That fc is the cutoff of the channel's centre wavelength and shapes
   the model's transfer. The response's hard zero sits at the end of the channel's band instead: for
   green 1.07 x fc (the reviewer's planted band of 500 to 590 nm; proposed here, and the factors for
   red and blue are not measured). Where the gain stops is set before that by signal-to-noise (R3's
   taper), so the last 4 % of the cutoff does not decide where gain is spent.
2. *Anchors known for the owner's lens with the converter.* r = 2.2 to 2.3 at focus 62,700 (one row,
   MEASURED, good to about 4 %; the lane's value is 2.30). r about 2.05 to 2.12 at 56,300 (DERIVED
   from the first by division, so not independent of it). r between 1.39 and 1.51 at 22,660 (three
   estimators, none checked; UNVERIFIED which). r is not a constant of the lens. It is known at one
   focus position.
3. *Measuring a row.* Without an object model, on green, from a through-focus sweep of in-focus
   tiles: (a) the cube-root zero of the in-focus spectrum (the engine's `cube_root_cutoff`, 0 to 6 %
   high at closest focus), and (b) the ring of least through-focus width, which is half the cutoff
   (1.5). A row is stored when the two agree within 10 %. Proposed here from the review: the zero is
   corrected by a plant (a perfect lens through the same rings and the same line read 1.6 to 2.3 %
   low on the print), and the row stores the zero's span over the choices of rings as its
   uncertainty (0.251 to 0.275 for the print's f/11 arm at ISO 100).
4. *Store.* A new `lens-state.json` beside `optical-cutoffs.json` (the engine's cache folder, or
   `$STREHL_CACHE_DIR`). Row: lens and converter (EXIF), focus position, r, method, tiles, date,
   source capture.
5. *Lookup.* Linear interpolation of r in focus position between rows of the same lens. Further than
   5 % of the travel from any row, the stack's own estimate is used as today. The lane does not name
   that estimate. This document's proposal: off the table nothing changes. `choose_cutoffs` runs
   exactly as today (the joint fit when it is below 0.88 with a residual of at most 0.05, else green's
   own fit, else the nearest stored fit within 16 000 focus units), on today's grid and window, so the
   bytes are today's. The log gains one line: no lens-state row within 5 % of the travel, the cutoff
   taken, and the stack's `cube_root_cutoff` beside it. Taking the cube-root estimate there instead
   (0 to 6 % high at closest focus against the joint fit's 7 to 14 %) is a later arm, not part of this
   item.
6. *Engine.* `choose_cutoffs` (`crates/strehl-cli/src/merge_cmd/optical-restore.rs:2723`) takes the
   lens-state value first. `STREHL_OPTICAL_RESTORE_CUTOFF` keeps its precedence as the given value.
7. *The fit becomes a check.* The per-stack joint fit still runs and is logged, with a warning when it
   differs from the lens-state value by more than 10 %. Its grid floor goes from 0.40 to 0.15
   (`fit_cutoff` `:389`, `fit_cutoff_joint` `:437`). Its window ends at the last bin whose reference
   S/N is at least `MIN_REFERENCE_SNR` (2.0, `:550`), so a pattern past the cutoff (R5) cannot bend
   it.
8. *Switch.* `STREHL_OPTICAL_RESTORE_CUTOFF_SOURCE=fit|fit-low-floor|lens-state`, default `fit`, and
   `fit` stays the default until R3 is in. With `fit` the grid, the window and the bytes are today's.
   `fit-low-floor` is today's choice among the fits, on the grid and window of step 7; it exists for
   the first arm of step 9.
9. *Arms.* The arm exists today without any code: `STREHL_OPTICAL_RESTORE_CUTOFF=0.341,0.382,0.440`
   on E1 (run by the lane, R3 evidence). Proposed here from the review, and first after the build:
   `fit` against `fit-low-floor` on E1, M1 and an f/8 stack near 56,300. Green's own fit already
   reads 0.404-0.408 where the joint fit reads 0.428-0.436, so the joint constraint and the floor
   may carry most of the error. If the joint fit on the lowered grid lands within 5 % of each
   stack's `cube_root_cutoff`, the table is needed only where no fit can run (f/5.6 stacks, frames
   that disagree). If the fit's exponent runs to a limit instead, as it does in the emulation, the
   table stands as specified. Then: `fit` against `lens-state` on E1, M1, the
   overexposed capture and the butterfly at f/8. A pair captured again by the product pair protocol
   (f/8 and f/7.1) is an arm only once a row exists near its focus position: with step 5 a stack at
   56,300 lies 6 400 units from the one measured row and takes today's fit.
10. *Device and CPU.* The change is at design time. The kernel's path (`convolve` `:1758` on the
    device, `STREHL_RESTORE_DEVICE=off` on the CPU) is untouched.
11. *Open in the specification (not settled by the lane).*
    - Coverage. The lens travels 1509..63487, so 5 % of the travel is about 3 100 units. One row is
      measured (62,700). The 56,300 anchor is DERIVED and the 22,660 anchor UNVERIFIED, and step 3
      stores a row only when two measured estimates agree. Read literally, the lens-state path then
      applies from about 59,600 to the close end and nowhere else. Every other stack, the product
      stack at 56,300 included, takes the fallback of step 5. The item reaches further only as
      ladders are measured (R2): about one per 6 000 units of travel. Linear interpolation between
      the two outer anchors gives 2.15-2.17 at 56,300 against the DERIVED 2.12 (this document's
      arithmetic), so a reach wider than 5 % may be good to a few percent. Not tested.
    - The fallback of step 5 is this document's reading. Today's joint fit reads 7 to 14 % high at close
      focus, so off the table the item changes nothing and repairs nothing. The lane names the
      cube-root estimate as the better number and does not say which one the fallback takes.
    - Step 3 says "any through-focus sweep". On the sloped scarab of 2026-12-10 the ring of least width
      could not be read (3.3: the slope across a tile flattens the minimum; 0.27-0.31 at f/7.1 where
      half the cutoff is 0.23). On this evidence a row comes from a flat target (the ladder of R2), not
      from an ordinary stack.
    - The fit's window still starts at 0.20 cycles/px. With the floor at 0.15, a cutoff near 0.27
      (f/11 at closest focus) leaves a few bins; the lane does not move the window's start.
    - Today a stored fit stands in for a stack up to 16 000 focus units away. Whether that rule stays
      for lenses with no lens-state row is not said.

**Acceptance.**

Controls first:

- The fit's failing input: the overexposed capture, whose joint fit is refused (residual 0.125). With
  `lens-state` it must take the same value as E1 without a fit.
- The check's failing input (proposed here): a row planted 15 % wrong must raise the 10 % warning on
  E1, and a stack further than 5 % of the travel from every row must say that it used its own
  estimate.
- Off: `fit` gives E1's master `d53c9a0f...` byte for byte.

Then the lane's thresholds: E1 and M1 take green within 5 % of the row's value; the butterfly's f/8
cutoff moves by under 5 %. The lane wrote the first as "within 5 % of 0.382". The row is 0.38 to
0.40 until a ladder narrows it, so this threshold tests the lookup and not the lens. The first arm
of step 9 is read beside it: the joint fit on the lowered grid against each stack's
`cube_root_cutoff`. The last threshold presupposes a row at 22,660, and the three candidates for it
are 8.6 % apart (0.632, 0.600, 0.582), so it cannot be judged until the mid-focus ladder (R2) has
chosen one.

R1 is not accepted alone. The picture's acceptance is R3's, on the GPU fold and with
`STREHL_GPU_FOLD=off` (the restoration measures on the fold's half-stacks), and with the convolution
on the device and with `STREHL_RESTORE_DEVICE=off`. Rule 51 timings are taken with R3.

**Cost.** None at render (the lane's statement; not timed). Rows cost rig time: R2's ladder gives them.

**Risks.**

- A wrong row mis-restores every stack at that lens state. The per-stack check is the guard.
- **It must not ship alone.** MEASURED in the engine on E1: the physical cutoffs with today's target
  double the noise (x11.0 designed, x9.4 delivered, against x5.6 and x4.8; measured power gain on the
  darkest tiles x8.2 against x4.2, on tiles that are not flat, so signal is counted there). The table
  is in R3. The same holds for `fit-low-floor`: any lower cutoff under today's target raises the gain.
- r changes fast with focus position near the close end: about 2.3 to about 2.1 over 6 400 units (the
  second figure DERIVED from the first). A row used too far away is wrong by several percent; step 5's
  limit is the guard.
- The one measured row is good to about 4 %, and a hard zero at the centre wavelength's cutoff would
  remove a small real tail (green's signal ends about 7 % higher). Step 1's band-end rule and R3's
  taper on signal-to-noise are the guard.

**Falsified by.** Clean stacks' own model-free cutoffs disagreeing with the table by more than 10 %.

**Depends on / interacts with.**

- R3: required. R2: the same lens-state row carries both.
- [P3](before-the-fold.md#p3-the-gather-cubic-o-moms-on-prefiltered-planes): the fit's model has a
  gather term (`STREHL_OPTICAL_RESTORE_GATHER`, default off). Today a gather loss is partly absorbed by
  the fitted cutoff. With cubic O-MOMS the kernel's mean transfer is 1.000 / 1.000 / 0.927-0.97 in B1 /
  B2 / B3 and the fitted cutoff stops absorbing a gather loss
  ([resample.md](../../../experiments/frontier-2026-12-10/resample.md), S4). A stored r is a property of
  the lens and must not carry a gather loss: measure rows on spectra the gather has not touched (the
  ladder's assembled greens are not gathered).
- [F3](fold.md#f3-red-and-blue-at-their-own-focus): red's reference frames sit at green's focus, so
  red's spectrum is defocused at close focus (red focuses +33 to +51 lens units from green; red at 0.75
  / 0.68 of green's delivery in B1 / B2 on M1's fold-only master,
  [colour-focus.md](../../../experiments/frontier-2026-12-10/colour-focus.md)). A red cutoff fitted
  there may partly be defocus. Taking red's cutoff from r and its wavelength removes that confusion from
  the cutoff; the lost transfer is F3's to recover, and after F3 the reference for red and blue must be
  the frames at their own focus.
- R5: the coherent-power gauge needs the physical cutoff.
- [C4](capture.md#c4-aperture-f8-stays-f71-is-tried-again-after-the-restoration-is-rebuilt): the row is
  keyed by lens and focus position, the aperture enters through N, so an f/7.1 stack needs no new cutoff
  row.
- Added 2026-12-11.
  [P4](before-the-fold.md#p4-the-four-shots-of-a-group-measure-where-they-landed-and-assemble-them-exactly)'s
  exact assembly waits on the restoration. Restored, an `exact` master of the day's stack `D` measured
  0.70 to 0.96 of the default's detail, though without the restoration it carries as much repeating
  detail or more. Today's restoration fits its cutoff on each render (on `D` under `exact`: red 0.414
  against 0.392, green 0.464 against 0.440, so a smaller designed lift) and gates its lift on one
  frame's modelled noise, not the master's (`optical-restore.rs`, `gate_weights`), so it lifts a
  quieter master less; one `exact` stack was not restored at all ("at least 8 are needed"). The review's
  remedy, none of it inside P4: gate on the noise the master carries (no item of this plan specifies
  that yet), fit the cutoff once per gear (this item), and fall back to a stored fit rather than to no
  restoration ([reviews/p4b.md](../../../experiments/frontier-impl-2026-12-10/reviews/p4b.md), "Bar
  6", finding B1 and question 4; ARGUED from the report lines and the code, not built).

### R2. The lens's measured transfer in the model

Lane label: optics O2.

**What the owner will see.** Nothing alone. With R1 and R3 the restored picture reaches the sharpness
its design states, where today it delivers about 0.6 of its own target at 0.2 cycles/px at close
focus. Pictures of one subject at f/7.1 and at f/8 get the same rendition. Today they do not: on
the scarab of 2026-12-10 the f/7.1 picture came out visibly softer than its f/8 twin, although f/7.1 put
more fine detail on the sensor.

**Mechanism.**

1. The restoration's gain is `target / H_model`. Where `H_model` overstates the real transfer by a
   factor k, the delivered contrast is 1/k of the target.
2. Today `H_model` is diffraction at the fitted cutoff times the photosite aperture times the measured
   blend transfer. The lens is not diffraction-limited once it opens past f/8 at close focus: the
   transfer it loses comes with the outer zone of the pupil.
3. The one-parameter fit hides part of the loss by lowering the cutoff and bending the object
   exponent (R1), so the error is neither constant across apertures nor stable between two sweeps of
   the same lens.

**Evidence.**

Lens transfer per aperture (1.2; ratios between apertures MEASURED, absolute values DERIVED). Object
spectrum from f/11: power-law exponent 1.20 (log residual 0.004). Lens transfer with the photosite
aperture removed, each ring at its own best focus; in brackets the diffraction transfer at that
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

- Measured over diffraction: **f/8 0.83-0.93, f/7.1 0.65-0.83, f/6.3 0.45-0.69, f/5.6 0.32-0.62**. At
  closest focus the lens is close to diffraction-limited at f/8 and loses transfer fast as it opens.
- These ratios are tied to the cutoff each column was divided by. MEASURED by the reviewer, not
  independently checked ([review.md](../../../experiments/frontier-2026-12-10/review.md), claim 6): with
  0.382 the f/8 column reads 0.83-0.93 and then 1.17 at 0.33 cycles/px, which no lens does; with 0.400
  it reads 0.69-0.91 and 0.81. So "close to diffraction-limited at f/8" holds with the lane's cutoff and
  is a loss of up to three tenths with the review's. The lens transfer itself (the first number in each
  cell) does not move with that choice. It leans on f/11 being diffraction-limited at its own cutoff,
  which the reviewer's plant puts 2 % higher (0.277 for 0.270). The table was not derived again.

Best focus depends on frequency and on aperture (1.3, MEASURED). Each ring's best focus against the
same aperture's B2 peak, focus units:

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

- MEASURED: B2 best focus itself moves with aperture (rig.md of the rig night, drift-corrected): -28 /
  -42 / -48 / -61..-66 units at f/6.3 / f/7.1 / f/8 / f/11 against f/5.6. B2 through-focus width
  (FWHM, median tile): 92 / 99 / 93 / 104 / 195 units at f/5.6 / 6.3 / 7.1 / 8 / 11. Diffraction alone
  would make f/5.6 half as deep as f/8 (52 units).
- MEASURED: wide open, the finest detail (0.37-0.41) focuses 28-50 units from mid detail, on the side
  of the stopped-down focus: a third to a half of the B2 depth of field, 2-4 planes at a 13-15 unit
  step. At f/7.1 the spread is 8 units, at f/8 none on the print.
- DERIVED from the fitted curves: a plane chosen for B2 at f/5.6 holds 0.69 of the 0.37 ring's own
  peak power and 0.44 of the 0.41 ring's; at f/7.1 it holds 0.99.
- MEASURED on the scarab's dense stacks (3.3, focus 56,500): the same spread wide open (-9 / -17 / -28 /
  -43 at 0.29 / 0.33 / 0.37 / 0.41 against -7 / -16 / -28 / -50 on the print). f/8 and f/7.1 also focus
  their fine detail lower there (-11 and -12 units at 0.33), which the print did not show at f/8. The
  quarter-exposure stack reproduces it to the unit. Relief or lens: not separable on one subject.

The path from a table to pixels (1.6; `optics/crops_restore.py`, MEASURED on a prototype, not an
engine result). Three 512 px crops of the print, the same object in every arm, each arm's best-B2
group, the two greens filtered with `min(T / H, 8) x taper` to one target (Gaussian 0.70 px), no noise
term. If a model's H is right, every arm restores to the same signal spectrum. Restored signal power
against the f/8 arm:

| cycles/px | f/5.6 engine | f/5.6 repeat engine | f/7.1 engine | f/5.6 measured | f/5.6 repeat measured | f/6.3 measured | f/7.1 measured |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0.11 | 0.48 | 0.43 | 0.87 | 1.11 | 0.99 | 1.09 | 1.05 |
| 0.15 | 0.43 | 0.35 | 0.86 | 1.19 | 1.11 | 1.12 | 1.09 |
| 0.19 | 0.41 | 0.31 | 0.88 | 1.19 | 1.12 | 1.12 | 1.09 |
| 0.23 | 0.42 | 0.27 | 0.96 | 1.18 | 1.10 | 1.13 | 1.08 |
| 0.27 | 0.47 | 0.25 | 1.13 | 1.14 | 1.03 | 1.11 | 1.06 |
| 0.31 | 0.57 | 0.24 | 1.52 | 1.10 | 0.98 | 1.13 | 1.10 |

- Engine model (diffraction at the fitted cutoff): f/5.6 comes out at 0.41-0.57 of f/8's restored
  power, and the two f/5.6 sweeps differ by up to 2.4x from each other (0.57 against 0.24 at 0.31)
  because their fitted cutoffs differ (0.460, 0.540). f/7.1 runs from 0.86 to 1.5. The rendition
  depends on the aperture and on the fit's luck.
- Corrected by the lane at 04:36: the f/7.1 engine column did not survive a real stack. Here the
  emulated fit put f/7.1 and f/8 at nearly one cutoff (0.408 and the grid floor, 0.400). On the
  product pair the engine's joint fit follows the aperture (0.516 and 0.464) and the restored f/7.1
  picture comes out at 0.59-0.67 of f/8's, not 0.86 (next block).
- Measured transfer: every arm lands within 0.98-1.21 of f/8 from 0.09 to 0.31 cycles/px, with a
  common +5-15 % (the f/8 table sits slightly low on these three crops). Controls: with no filter the
  ratios are 0.53-0.57 at f/5.6 below 0.2; the f/5.6 repeat agrees with the first within 12 %.
- Not independent of the table: the crops are 12 of its 416 tiles. This tests the path from table to
  pixels and exposes the engine model. It does not test the table.
- Crops viewed (400 px native, one transform): restored f/8 and f/7.1 look alike. Restored f/5.6 shows
  vertical smears at the print's glints, the direction-dependent transfer of R4 that a radial kernel
  cannot undo. Every restored crop shows dark rings at glints (R3 risks).

The measured case: one stack at two apertures as finished pictures (3.6, MEASURED in the engine;
the product pair; the table of what the engine read is in R1). f/7.1 over f/8 by ring, 33 shared
tiles:

| cycles/px | merged signal | amplitude gain applied, f/8 | f/7.1 | restored signal | merged S/N, f/8 | f/7.1 |
| --- | --- | --- | --- | --- | --- | --- |
| 0.09 | 0.87 | 1.20 | 1.05 | 0.67 | 524 | 172 |
| 0.13 | 0.84 | 1.29 | 1.11 | 0.63 | 280 | 106 |
| 0.19 | 0.84 | 1.41 | 1.19 | 0.59 | 188 | 77 |
| 0.25 | 0.98 | 1.60 | 1.26 | 0.60 | 100 | 46 |
| 0.29 | 1.15 | 1.79 | 1.32 | 0.62 | 50 | 24 |
| 0.31 | 1.29 | 1.91 | 1.35 | 0.65 | 35 | 16 |
| 0.33 | 1.53 | 2.05 | 1.39 | 0.71 | 23 | 11 |
| 0.35 | 1.95 | 2.23 | 1.43 | 0.80 | 13 | 6.6 |
| 0.37 | 2.73 | 2.58 | 1.47 | 0.89 | 6.8 | 3.7 |
| 0.39 | 4.55 | 3.39 | 1.54 | 0.93 | 2.4 | 1.9 |
| 0.41 | 9.7 | 4.38 | 1.62 | 1.32 | 0.5 | 0.8 |

- The merged signal repeats the single planes' ratios: 0.83-0.87 below 0.21, level at 0.25, 1.15 /
  1.29 / 1.53 / 1.95 at 0.29 / 0.31 / 0.33 / 0.35. f/7.1 put more fine detail into the fold.
- **The restoration undoes it and more.** It takes each stack's fitted cutoff as the whole lens. The
  fit follows the aperture (1.11), so the model says f/7.1's system is 1.19x f/8's in amplitude at 0.2
  cycles/px (0.56 against 0.47) where the merged signal says 0.92-0.93x: wrong between two apertures
  by 1.29x in amplitude. f/7.1 gets a gain of 1.19 where f/8 gets 1.41, and ends at 0.59-0.67 of f/8's
  restored signal power up to 0.31 (0.77-0.82 in amplitude) and 0.71-0.93 from 0.33 to 0.39. The log
  reports both pictures at the target (0.67 at 0.2, 0.40-0.41 at 0.3).
- Crops viewed by the lane (`product-f8-restored-x5944-y824.png` and its f/7.1 twin, 400 px, one
  transform): f/8 is visibly the crisper.
- The lane calls this the measured case for O2: one cutoff cannot describe two apertures of this lens.
- The noise columns do not compare the apertures. The f/7.1 stack's merged noise is 2 to 5 times f/8's
  on the in-focus tiles (3.9x in 0.30-0.50 cycles/px), and the fine-scale power on the black ground of
  the masters is 5 to 7.6 times f/8's. The cause is in the fold, not the frames: one base RAW of each
  stack has the same ground. The pixel-shift gate refused 36 of the f/7.1 stack's 52 groups against 22
  at f/8, and 11 were folded from one member against 0. That the refusals are the whole cause is ARGUED.
  It is [C4](capture.md#c4-aperture-f8-stays-f71-is-tried-again-after-the-restoration-is-rebuilt)'s and
  [P4](before-the-fold.md#p4-the-four-shots-of-a-group-measure-where-they-landed-and-assemble-them-exactly)'s
  matter, not this item's.
- How this is fooled: one pair, about 20 minutes apart. The dump's noise is the engine's half-stack
  difference, which also holds what differs between alternate planes. The gain is a median over 33
  tiles of a filter the glint carry and the noise gate modify per sample; the self-test and E1's
  agreement with the kernel's log bound that at a few percent.

What the engine believes against what it delivers (1.7 point 3; DERIVED, log x the print's table). E1,
green, system -> restored (target): 0.35 -> 0.67 (0.68) at 0.2 cycles/px and 0.14 -> 0.39 (0.42) at
0.3. With the measured f/8 lens transfer (0.30 at 0.2, 0.10 at 0.3), the photosite aperture and the
measured blend transfer, the true system is 0.25 and 0.077. The model overstates it 1.4x and 1.8x, and
the restored picture carries 0.49 and 0.21 where the target says 0.68 and 0.42. Measured on the
masters it is a little less, 0.41 and 0.17 (R3). That is still above what a perfect f/8 lens gives at
this magnification (0.37 and 0.11).

The channels differ (1.7 point 5; DERIVED, power-law object, E1's own spectra read against the
physical cutoffs): red's implied object is a power law of exponent 1.2 within +-10 % from 0.11 to 0.27,
so red is diffraction-limited at f/8. Green's falls to 0.68 and blue's to 0.60 of it by 0.27-0.31
(amplitude 0.82 and 0.77). MEASURED on E1: the fold keeps 0.79-0.87 of the reference frames' power in
green (0.05-0.25 cycles/px), 0.73-0.82 in red, 0.70-0.83 in blue.

How much of the loss is the lens's (1.9, MEASURED; the table is in R1):

- Opening past f/8, the print's glints fall behind the body: 4 % at f/7.1, 15 % at f/6.3, 26 % at
  f/5.6. A box around a glint cannot tell an under-filled outer zone (the object) from a halo thrown
  outside the box (the lens).
- A second reading narrows it. Over a whole crop the glints' light over the body's, (mean - median) /
  median, is 0.74-0.93 at f/8 (the glints carry 43-48 % of all the light) and, against f/8: 0.99 at
  f/11, 0.95-0.97 at f/7.1, 0.88-0.91 at f/6.3, 0.81-0.88 at f/5.6. A halo within tens of pixels keeps
  this number. So of f/5.6's 26 % deficit, **15-19 % is under-fill or a wide veil, which no
  restoration kernel should undo, and at most 7-11 % is a compact halo**. Not separated further.
- Stated as bounds: the transfer of each aperture relative to f/8 at 0.19 cycles/px is 0.80 (f/7.1),
  0.60 (f/6.3), 0.48 (f/5.6) if the whole glint deficit is the lens's, and 0.83, 0.70, 0.65 if it is
  all the object's. **A lens loss remains either way. f/7.1 is barely affected (3-4 %); the size of
  the f/5.6 and f/6.3 loss is uncertain by 15-26 %.**
- The object-free signs of aberration (through-focus widths 1.6-1.8x diffraction wide open, focus by
  frequency, the aperture focus shift, the direction split) do not depend on this, though an
  under-filled outer zone would also lengthen the through-focus response.

Mid focus (1.7 point 4 and 3.4; a weak check). On the butterfly pair (f/5.6 at focus 22,667, f/8 at
22,657; 33 shared tiles), MEASURED: f/5.6 carries about 0.6-0.7 of f/8's contrast power from 0.11 to
0.31 cycles/px where two diffraction-limited lenses would give 1.2 to 2.0. ARGUED from it: if the lens
is as aberrated at mid focus as at closest focus, every f/5.6 picture, restored with one stored
diffraction curve, is under-restored by about 2x in the mid band. Weak because the reference frame is
the nearest plane and not the tile's best focus, the stacks were shot at different times, butterfly
scales shine, and the level term rests on the two lowest rings.

Not measured: any table on a target that fills the pupil. Any table away from closest focus,
including 56,300 where the product pair sits. Red and blue tables (no aperture ratios exist for
them). The engine with a table in its model. An f/7.1 picture restored with its measured transfer:
what it should give is DERIVED by the lane (both apertures restored to one delivered MTF, f/7.1 then
holding its merged signal advantage above 0.25 cycles/px if its groups assemble as f/8's do).

**Specification.**

1. *Model.* `H = Q(f) x MTF_diff(f / fc) x sinc x sinc x M(f)`. Q is a table in 0.02-cycle rings to
   the cutoff, per channel, per lens state (lens, converter, aperture, focus position). M is the
   measured blend transfer the engine has today.
2. *Values known.* At closest focus above 0.15 cycles/px (1.2, bounds from 1.9): f/8 0.83-0.87, f/7.1
   0.65-0.69, f/6.3 0.45-0.55, f/5.6 0.33-0.50. Per channel on E1 at f/8: red holds its diffraction
   curve from 0.11 to 0.27 cycles/px while green falls to 0.82 and blue to 0.77 of theirs over the
   same span (DERIVED). These are Q for the lane's cutoffs (r = 2.30). Q and fc are one pair: a row
   stores both from the same reduction, and a Q is never used with another cutoff (against 0.400 the
   f/8 column reads 0.69-0.91, the reviewer's figure).
3. *Measurement: a transfer ladder, once per lens state.* Two four-shot through-focus sweeps of a
   flat matte target at equal DN: one at the working aperture, one at a reference aperture (f/11 at
   closest focus; in general the aperture whose cutoff is 0.25-0.30 cycles/px). 30 planes each over
   at least +-1.2 B2 widths of the REFERENCE (the print's f/11 curve did not fit in its sweep). About
   6 minutes for the pair at 0.5 s.
4. *Reduction.* `optics/r1_transfer.py` and `optics/r1_model.py`: tiles valid in both arms, each tile
   shifted to its own B2 best focus, ring fits. Then
   `Q = [MTF_diff,ref / MTF_diff,work] x sqrt(S_work / S_ref)` up to 0.85 of the reference's cutoff,
   the last value held above. The hold is DERIVED and is flagged in the row.
5. *Three checks the reduction must pass before a row is stored.*
   - The reference is diffraction-limited by its own, object-free signs: its cube-root cutoff and its
     least-width ring agree within 10 %, and its through-focus width is within 10 % of the diffraction
     width at the fitted defocus scale (1.5).
   - The target fills the pupil: glints (local maxima above 8x the median) hold their flux over the
     body between the two apertures within 5 %, or there are none (1.9). The print fails this for
     f/5.6 and f/6.3 and passes it for f/7.1 (4 %) and f/11.
   - A repeat of the working sweep reproduces the ring powers within 7 % (the print's repeat: 1-7 %).
6. *Target material.* Plain matte paper, unglazed ceramic or a toner-printed noise pattern are the
   candidates. UNTESTED.
7. *Store.* In the lens-state row of R1: `q[channel][25]`, optional 3 x 3 zone and two-direction
   tables (R4), and the three checks' numbers.
8. *Engine.* `ChannelModel` gains `aberration: Option<Vec<f64>>`, a per-bin table beside `transfer`,
   multiplied into `h` in `new_with_gather` (`crates/strehl-core/src/optical-restore.rs:667`) and into
   `system_mtf` (`:717`). Absent, it is 1 and the bytes are today's.
9. *Switch.* The lane names none: a row's presence would change a render. This document proposes
   `STREHL_OPTICAL_RESTORE_TRANSFER=off|lens-state`, default `off`, off byte-identical to today.
10. *Arms.* Before any engine work, the prototype of 1.6 on the new ladder's crops. After the build:
    off against lens-state at the measured lens state, with R1 and R3 on.
11. *Open in the specification (not settled by the lane).*
    - Q is stored in 25 rings of 0.02 cycles/px and the engine's model has bins of 0.01
      (`BIN_WIDTH`). The interpolation is not stated; linear in frequency is the plain choice.
    - With f/11 as the reference at closest focus, Q is measured only to 0.23 cycles/px (0.85 of
      0.270) and held above, while f/8 carries signal to 0.33-0.37. The lane says Q is flat above 0.15
      in every arm measured. By the 1.2 table that holds within 4 % at f/8 and 8 % at f/7.1; at f/5.6 Q
      falls from 0.45 at 0.15 to 0.31 at 0.41 (this document's arithmetic). The hold is safe at the
      working apertures only.
    - Step 3 asks for +-1.2 B2 widths of the reference: 468 units for f/11's 195-unit curve. The lane's
      rig request asks for 40 planes of 8 units (320 units) centred on each arm's own best focus. The
      two do not agree; the wider one is the safe reading.
    - Q is each ring at its own best focus; the fold delivers one election. At f/7.1 the difference is
      1 % (0.99). At f/5.6 a row would state more transfer than a plane holds (0.69 and 0.44 at the
      finest rings), and those rings would stay under-restored (ARGUED). Rows for f/5.6 and f/6.3 are
      not proposed.

**Acceptance.**

Controls first:

- The plant: a sampled Gaussian blur of 0.6 px on real pixels is read by the ring estimator within 2 %
  to 0.33 cycles/px (done; it must be re-run on the new target).
- The repeat: the first arm taken again last reproduces the ring powers within 7 %.
- The pupil-fill check must fail on a target that should fail it: the PLA print at f/5.6 reads 0.74
  where 1.00 +- 0.05 is asked.
- Off: no row, or the switch off, gives today's bytes.

Then the lane's thresholds:

- (a) The path from table to pixels holds: three crops of one object at two apertures restore to the
  same signal spectrum within +-10 % in power from 0.09 to 0.31 cycles/px. The prototype of 1.6 read
  0.98 to 1.21 of f/8 (the lane's O2 line says "+2 to +21 %"), so it does not meet +-10 % yet; the
  engine model read 0.24 to 1.5.
- (b) On a rendered stack at a measured lens state, measured gain (`optics/delivered.py`) x table
  equals the design's delivered MTF within 10 % at 0.1, 0.2 and 0.3 cycles/px.
- (c) Proposed here from the lane's 3.6: a pair captured again by the product pair protocol (of the pair
  of 2026-12-10 only the f/8 stack is kept), at a focus position for which both apertures have rows,
  rendered with those rows and ONE target for both arms, restores f/7.1 to within +-10 % of f/8's signal
  power from 0.09 to 0.31 cycles/px (0.59-0.67 on 2026-12-10 with today's model; reader
  `optics/product_pair.py`, whose self-test must read 1.00). The common target matters: R3's target
  follows the aperture, so under R3's own family two apertures are meant to differ. It needs a pair
  whose folds are alike: the f/7.1 stack of 2026-12-10 had 36 of 52 groups refused by the pixel-shift
  gate against 22
  ([P4](before-the-fold.md#p4-the-four-shots-of-a-group-measure-where-they-landed-and-assemble-them-exactly)).

GPU fold and CPU fold, device and CPU convolution, as R1. Timings with R3.

**Cost.** 6-15 minutes of rig time per lens state (the lane's estimate). None at render.

**Risks.**

- The object. A target that under-fills the pupil reads as a lens loss, and a kernel then inverts a
  loss the lens does not have. The pupil-fill check is the guard.
- A row used at another magnification. Rows are not carried further than 5 % of the travel.
- A table that overstates the loss raises the gain and the noise. R3's budget and ring bound limit it.

**Falsified by.** Two pupil-filling targets giving tables more than 10 % apart.

**Depends on / interacts with.**

- R1 (the cutoff the table is measured against) and R3 (required: a truer model under today's target
  doubles the noise).
- R4: the same ladder reports Q by zone and by direction.
- [F3](fold.md#f3-red-and-blue-at-their-own-focus): per-channel tables need red and blue measured at
  their own focus. Until F3, red's reference is defocused at close focus and its measured blend transfer
  and Q would mix lens and defocus.
- [P3](before-the-fold.md#p3-the-gather-cubic-o-moms-on-prefiltered-planes): the model's gather term
  changes with the kernel; a Q measured on ungathered assembled greens stays valid under either kernel.
- [C4](capture.md#c4-aperture-f8-stays-f71-is-tried-again-after-the-restoration-is-rebuilt): f/7.1 needs
  its own row (0.65-0.69 at closest focus). MEASURED on the product pair: with today's model the
  restored f/7.1 picture carries 0.59-0.67 of f/8's signal power up to 0.31 cycles/px, so f/7.1 with
  today's restoration is refuted by the lane's own thresholds. With the table the prototype on the
  print's crops lands at 0.98-1.21; that is not an engine result. f/7.1 becomes a candidate only after
  R1 to R3, and the lane asks that it not be offered to the calibration's aperture comparison before
  then.

### R3. A target tied to the aperture: the ring bound and the leak are settled first

Lane label: optics O3, with the record's section 4 and its "Kernel size" note.

**What the owner will see.** Nothing until one experiment on an unrestored master is done (step 1).
Then, at close focus, one of two pictures, chosen by the owner on crops. Either a picture as sharp as
today's up to 0.30 cycles/px, with less fine grain, without the 0.32-0.38 cycles/px band that today's
filter lifts, and with a dark ring beside bright points about four times today's. Or a ring held
where it is safe beside glints, with about 10 % less contrast at 0.2 cycles/px and 25 % less at 0.3
than today, and far less fine grain. Today Detail safe and crisp give the same file at close focus.
Under the first picture they differ. Under the second they stay the same there. Away from close
focus the rendition moves little. No rendered picture of either exists; every figure for them is
design arithmetic, and the review could not reproduce the absolute noise figures.

**Mechanism.**

1. *Today's target and budget* (VERIFIED in source for this document,
   `crates/strehl-core/src/optical-restore.rs:727-792`, `:878`;
   `crates/strehl-cli/src/merge_cmd/optical-restore.rs:62-125`). The target is a Gaussian,
   `T(f) = exp(-2 pi^2 sigma_t^2 f^2)`. The designed response is `max(T x S / (S + N), H)`, the gain
   is that over H, capped at 8 and tapered to zero from 0.85 fc to fc. Detail picks the sharpest
   sigma_t from 0.70 px down to 0.35 px in 0.01 px steps whose designed noise rise in 0.30-0.50
   cycles/px stays within a budget: safe 1.7, crisp 3.3, or a number from 1.0 to 6.0. Natural is
   0.70 px with no budget. When no candidate fits, the widest (0.70 px) is used.
2. *Why the Gaussian saturates* (4.2, DERIVED). A Gaussian of 0.70 px asks for 0.68 at 0.2 and 0.42
   at 0.3 cycles/px whatever the optics. Near life size (cutoff 0.6) a perfect lens gives 0.59 and
   0.39 there: the target is about what the aperture can do, the gains are 1.2-1.3 and the budget
   chooses 0.58-0.67 px. At closest focus (cutoff 0.38) a perfect f/8 lens gives 0.37 and 0.11: the
   same target asks for 1.8x and 3.7x more than a perfect lens. The budget cannot be met by any
   candidate, the widest is used, and the result is set by the gain cap, the taper and the model
   error instead of by the owner. A target tied to the aperture's own diffraction curve asks for the
   same thing at every magnification.
3. *The model error compounds it* (4.1). The model's cutoff is about 10 % high and its object exponent is
   1.83 where the truth is 1.2, so it expects signal from 0.34 to 0.38 cycles/px and spends its
   largest gain there.
4. *Why R1 and R2 alone make it worse.* With the true transfer and the same Gaussian target the gains
   rise 1.4-1.8x and the noise doubles. The model and the target must change together.
5. *Past the cutoff nothing is picture* (DERIVED; this document's addition to the lane's record). The
   area of the frequency square outside a disc of radius 0.382 cycles/px is 54 % (1 - pi x 0.382^2; 50 %
   for 0.40). At f/8 and closest focus about half of a white noise floor lies where the optics pass
   nothing; for red (0.341) it is 63 %, for blue (0.440) 39 %. A response that is zero from the cutoff
   removes it at no cost in signal. **Checked against O3:** its target `MTF_diff(f / fc)^g` is zero at
   and past the cutoff for every g, and its taper ends at zero at the cutoff, so the proposed design
   does this. Today's design does it too on paper (`gain_at` returns zero from the cutoff). Two things
   stand between the paper and the picture. Today's cutoff is about 10 % high, so the zero starts late
   (0.428, 42 % of the square). And the picture does not receive the zero: MEASURED on E1's masters, the
   gain at 0.41-0.49 is 0.9-1.4 where the design is zero (evidence below; cause not settled). The share
   of noise power is smaller than the share of area, because the master's noise is not white (E1's ring
   noise falls with frequency).
6. *Three aims that cannot all hold* (the review's finding; the numbers are the lane's own table).
   The lane's item asks for today's sharpness, a negative ring of at most 1.5 % of the point
   spread's peak, and Detail words that give different pictures. In the aperture family the ring
   deepens as the target sharpens: 1.5 % at g 0.85, 2.1 % at g 0.77, 2.7 % at g 0.72, 3.5 % at
   g 0.64. Today's sharpness needs g 0.72. A 1.5 % ring admits nothing sharper than g 0.85 to 0.86.
   So one of the three gives way, and which one is a choice about pictures, not about arithmetic.

**Evidence.**

What the default delivers at closest focus (4.1; E1, DERIVED from MEASURED spectra).
`optics/target_e1.py` re-makes the engine's design from E1's dump (green: merged halves' signal, their
noise / 2, blend transfer 0.89 falling from 1 at zero frequency) exactly as core `gain_at` does, and
scores every design on the TRUE system (the print's f/8 lens transfer x photosite aperture x blend).
Control of the emulation: it gives a designed noise rise of x5.53 (render log x5.57) and the log's
believed restored MTF (0.67, 0.39 at 0.2, 0.3). Merged S/N (green): 305 / 85 / 22 / 8 / 1.7 at 0.11 /
0.19 / 0.27 / 0.31 / 0.35 cycles/px.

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

"g" is the aperture's own family: target = `MTF_diff(f / fc)^g`, fc the physical cutoff. g = 1 is what
a perfect lens of this aperture would deliver with the photosite aperture removed; g < 1 is sharper.

- Today's default at closest focus delivers 0.78 / 0.48 / 0.21 where its target says 0.91 / 0.68 /
  0.42, with a designed x5.5 the noise power in 0.30-0.50 (budget 1.7) and x3.4 over the whole plane.
- A large part of that noise buys nothing. Today's gain is 3.1-3.7 from 0.34 to 0.38 cycles/px, where
  the merged S/N is 2.6 falling to 0.5 and the true system transfer is 0.04 to 0.01.
- Fixing the model alone makes the picture worse: x11.5.
- The lane's design claim (DERIVED, never rendered, and judged OVERSTATED by the review, below): the
  true model with g 0.72 delivers today's MTF through 0.30 and today's
  line-spread width (2.42 px) with x2.1 instead of x5.5 in 0.30-0.50 (2.6x less) and x2.7 instead of
  x3.4 overall, and no step overshoot (today 1.4 %). It gives up the 0.32-0.36 band (today 0.18-0.09
  delivered there at S/N 6 to 1; g 0.72 delivers 0.15-0.02). Its point spread has a 2.7 % negative
  ring at 3 px where today's deepest is 0.6 %. NOT VIEWED on a render.
- By the budget alone, with no ring bound and no leak counted, Detail would choose different designs at
  closest focus: budget 1.0 -> g 0.87 (FWHM 2.57), 1.7 -> g 0.77 (2.47, MTF 0.73 / 0.47 / 0.19, noise
  x1.64 / x2.41), 3.3 -> g 0.64 (2.34), 5.6 -> g 0.53 (2.22). With the lane's ring bound, or with the
  leak counted, it does not (below).
- Reading the two together: the summary's "today's sharpness with x1.6-2.1" spans two designs. Equal
  line-spread width is g 0.72 at x2.11, which is over the safe budget. At safe the design is g 0.77
  at x1.64, with a line spread 2 % wider than today's and 0.19 against 0.21 at 0.3 cycles/px.

What the review found in the design ([review.md](../../../experiments/frontier-2026-12-10/review.md),
claim 6, reasons 5 to 7; MEASURED by the reviewer on the surviving result files, not independently
checked, unless said):

- *The sharpness measure cannot see what is given up.* It is the designed MTF at 0.1 / 0.2 / 0.3
  cycles/px and the line-spread width, scored on the same lens table the design was made with.
  Today's noise in 0.30-0.50 comes from gain between 0.30 and 0.43. A measure that stops at 0.30
  cannot see that gain go, so any design that cuts it reads "same sharpness, less noise". What goes
  is the 0.32-0.38 band, where the merged signal-to-noise is 6 falling to 1.
- *Of the two figures only one is equal sharpness.* x1.6 (g 0.77) is 0.94 / 0.98 / 0.90 of today's
  MTF with a line spread 2 % wider. x2.1 (g 0.72) matches today's to 0.30. Both carry a negative
  ring of 2.1 to 2.7 % against today's 0.64 %, on subjects whose glints are 40 to 50 times the
  body. Nothing was rendered or viewed.
- *The absolute rises are not verified.* The dump they were computed on is deleted. Re-made with the
  lane's own `design` and `score` on the synthesised dump, the MTF, the ring and the width
  reproduce (g 0.85: 0.712 / 0.433 / 0.158, ring 1.55 %, 2.55 px; g 0.72: ring 2.73 %, 2.43 px).
  The rises do not: today's design reads x2.66 against the log's x5.57, and g 0.77 reads x0.92
  against x1.64. Their ratios to today's agree roughly, 0.35 to 0.44 against the record's 0.30 to
  0.38.
- *x5.5 is the engine's design figure, not a noise measured in the picture.* The render log says
  x5.57 for E1, x7.79 for M1 and x4.19 for the overexposed capture. The one measurement in the
  picture, x4.2 on E1's 40 darkest tiles, counts signal as noise because those tiles are not flat.
  From `optics/results/delivered-e1.json`, area-weighted over the rings, the default's mean power
  gain over 0.30-0.50 on the usable tiles is 3.54. Of that, 0.66 comes from rings above 0.40 (56 %
  of the band, mean power gain 1.17) and 0.46 from rings above 0.42, where the design is zero.
- *Under the lane's 1.5 % ring bound safe and crisp pick one design.* g 0.77 (ring 2.14 %) and
  g 0.64 (3.5 %) are both skipped, and both words land on g 0.86: MTF 0.709 / 0.429 / 0.155, which
  is 0.90 / 0.90 / 0.75 of today's, with a line spread 4.5 % wider. That design fails three of the
  lane's own thresholds: width within 3 %, MTF at 0.2 at least 0.95 of today's, crisp and safe
  different bytes.
- *Counting the leak leads to the same place.* The leak alone is a rise of 0.66 out of a safe budget
  of 1.7. Safe then picks g 0.87 (the record's row for a rise of 1.0: 0.90 / 0.89 / 0.73 of today's
  MTF, line spread 6 % wider). At the gain the physical-cutoff arm keeps past the cutoff (1.2 to
  2.0 in amplitude, below) the leak alone is 0.9 to 2.5 and no candidate may meet safe.
- *The one engine arm in this direction delivered 0.6 of its predicted saving* (physical cutoffs,
  Gaussian 0.85 px, below): 16 % less band power measured where the design said 26 %.
- The review's verdicts. "The default's designed rise is x5.5" and "Detail does nothing there" STAND.
  "The same sharpness is available at x1.6 to 2.1" is OVERSTATED. The lane's item O3 is NOT SUPPORTED
  as specified: "same sharpness", "ring at most 1.5 %" and "Detail works again" cannot all be true.

The family against the bounds (the lane's 4.1 table and its budget rows; the reviewer's re-make for
g 0.86, g 0.87 and g 0.64; DERIVED, green, E1, closest focus). Contrast and line spread are against
today's design, 0.78 / 0.48 / 0.21 and 2.42 px (this document's arithmetic where the review gives no
ratio):

| Design | Designed rise in 0.30-0.50 | Negative ring | Contrast at 0.1 / 0.2 / 0.3 against today's | Line spread | Ring bound 1.5 % | 2.7 % | 3.5 % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| today | x5.53 | 0.64 % (overshoot 1.4 %) | 1 / 1 / 1 | 2.42 px | | | |
| g 1.00 (Natural) | x0.54 | 0.2 % | 0.86 / 0.77 / 0.57 | +11 % | passes | passes | passes |
| g 0.87 (budget 1.0) | within x1.0 | not on file; under 1.5 % | 0.90 / 0.89 / 0.73 | +6 % | passes | passes | passes |
| g 0.85 to 0.86 | x1.10 | 1.48 to 1.55 % | 0.90 / 0.90 / 0.75 | +4.5 to 5 % | at the bound | passes | passes |
| g 0.77 (budget 1.7, safe) | x1.64 | 2.14 % | 0.94 / 0.98 / 0.90 | +2 % | skipped | passes | passes |
| g 0.72 (today's sharpness) | x2.11 | 2.66 to 2.73 % | 0.96 / 1.02 / 1.00 | equal | skipped | at the bound | passes |
| g 0.64 (budget 3.3, crisp) | within x3.3 | 3.5 % | not on file | -3 % | skipped | skipped | at the bound |
| g 0.53 (budget 5.6) | within x5.6 | not on file (4.8 % at g 0.50) | not on file | -8 % | skipped | skipped | skipped |

- Under 1.5 % every word that asks for more than g 0.85 gets g 0.85 to 0.86. Under 2.7 % safe (g 0.77)
  passes and crisp (g 0.64) does not. Under 3.5 % both pass.
- The designed rises count the band past the cutoff as zero, and the reviewer's synthetic dump did
  not reproduce them. The rings and the line spreads did reproduce.

Measured on the masters (4.3, MEASURED; `optics/delivered.py`). E1 rendered with the restoration off
(`STREHL_OPTICAL_RESTORE=off`, master `05a4ebb2...`) and on (default, `d53c9a0f...`); green of the
linear master; on each of the 75 usable in-focus tiles (512 px) the restored power spectrum over the
unrestored one is the filter's power gain ring by ring. Median over tiles, quartiles within +-2 %:

| cycles/px | 0.11 | 0.19 | 0.25 | 0.29 | 0.31 | 0.33 | 0.35 | 0.37 | 0.39 | 0.41 | 0.45 | 0.49 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| amplitude gain, default | 1.34 | 1.60 | 1.84 | 2.09 | 2.30 | 2.56 | **2.88** | **2.90** | 2.08 | 1.38 | 1.03 | 0.87 |
| reference-frame S/N (dump) | 190 | 48 | 13 | 4.7 | 2.4 | 1.0 | 0.34 | 0.08 | 0.02 | 0 | 0 | 0 |

- By band (0.1-0.2 / 0.2-0.3 / 0.3-0.4 / 0.4-0.5): x1.47 / x1.86 / x2.55 / x1.08. The render log's
  account of its own kernel says x1.49 / x1.97 / x2.90 / x0.54. The picture gets slightly less than
  the kernel in the mid band (the noise gate, the square-root domain). Past the cutoff the noise is
  NOT removed: x0.9-1.4 at 0.41-0.49 where the design is zero.
- **The filter's largest gain, 2.9, sits at 0.35-0.37 cycles/px, where a single reference pair's S/N
  is 0.3 to 0.1 and the print sweeps find no f/8 signal at all.**
- True delivered MTF = measured gain x true system: **0.69 / 0.41 / 0.17 at 0.1 / 0.2 / 0.3
  cycles/px** (target 0.91 / 0.68 / 0.42; unrestored 0.53 / 0.25 / 0.076).
- Not a flat control: E1 has no ground (its 40 darkest tiles are as bright as the rest), so the
  noise-only gain is not read there, and 4.1's noise figures are the design's.
- **Detail = crisp gives the same bytes as the default on E1** (master `d53c9a0f...` both; the log:
  "CRISP ... target 0.70 px chosen ... designed rise x5.57 -- even the widest target exceeds the
  budget, so it is used"). By the source Natural is 0.70 px too, so all three words name one target
  there (Natural was not rendered).
- At closest focus even the widest target exceeds the safe budget three- to fourfold (designed
  x4.2-7.8 against 1.7; delivered x3.8-7.3). Away from closest focus the budget binds (butterfly f/8
  0.67 px at x1.65; butterfly f/5.6 0.58 px at x1.68). The record's sentence says "f/5.6 stacks
  0.58-0.59 px", but its own table has the f/5.6 scarab at focus 20108 on 0.70 px at x2.06: there too
  the widest target is over the budget.
- The f/8 product stack repeats it at focus 56,300 (R1 evidence): designed x4.84 against 1.70, the
  widest target used. The kernel there has radius 31 / 27 / 8 px for R / G / B and delivers 1.001 /
  1.007 / 0.998 of the designed gain in 0.25-0.40 (the rig record's render log).
- MEASURED on the product pair's masters (3.6; the tables are in R1 and R2): at f/8 the restoration
  is what E1 showed, on a second subject. Its largest gain, 4.38, is at 0.41 cycles/px where the
  merged signal-to-noise is 0.5. It applies 2.8 at 0.43-0.45, past the physical cutoff (0.414), where
  the signal-to-noise is under 0.1. The noise rise in 0.30-0.50 is x6.5 delivered on the usable tiles
  against a designed x4.84 and a budget of 1.7. At f/7.1 the same control comes within 16 % of its
  budget (x1.97 delivered, x1.93 designed), by accident of the higher fitted cutoff.

An engine arm with the physical cutoffs (`STREHL_OPTICAL_RESTORE_CUTOFF=0.341,0.382,0.440`, master
`90d834a6...`), the Gaussian target unchanged (MEASURED):

| | default | physical cutoffs |
| --- | --- | --- |
| log, green: designed / delivered noise rise in 0.30-0.50 | x5.57 / x4.79 | **x11.03 / x9.37** |
| measured amplitude gain by band 0.1-0.2 / 0.2-0.3 / 0.3-0.4 / 0.4-0.5 | x1.47 / x1.86 / x2.55 / x1.08 | x1.60 / x2.40 / x3.42 / x1.56 |
| measured peak gain | 2.90 at 0.35-0.37 | 4.45 at 0.33 |
| measured power gain in 0.30-0.50 on the 40 darkest tiles | x4.2 | x8.2 |
| true delivered MTF at 0.2 / 0.3 (gain x true system) | 0.41 / 0.17 | 0.48 / 0.25 |

- The prediction above, seen in the engine: a truer model under the same target doubles the noise.
- In both arms the band past the cutoff, where the design is zero, is not cleaned: the picture's gain
  there is 0.9-1.4 (default) and 1.2-2.0 (physical cutoffs). So the budget's own account understates
  the noise the picture receives.
- Two causes are ruled out as the main one. The square-root domain: a numeric test, white noise on a
  textured body through today's gain shape, puts x0.01-0.04 of the noise power in 0.43-0.50 (x0.29
  with dense 20x glints). The noise gate: with `STREHL_RESTORE_NOISE_GATE=off` (master `6ddf1f53...`)
  the band past the cutoff reads 0.88-1.39 against 0.87-1.38 with it on.
- Left: the glint carry, whose cap splits every glint into a filtered and an unfiltered part (each of
  E1's usable tiles has 1-5 % of its samples above the cap, so the tiles cannot tell), and the
  kernel's truncation. NOT SETTLED.
- A check of the reader: with the gate off the measured gain by band is x1.54 / x2.03 / x2.88 / x1.10
  and the kernel's own account is x1.49 / x1.97 / x2.90 for the first three. The reader agrees with
  the engine within 3 % where both speak. The gate takes 5-12 % of the gain on these textured tiles.

An engine arm in the direction of the proposal, with switches that exist today (MEASURED): the
physical cutoffs and a softer Gaussian, `STREHL_OPTICAL_RESTORE_CUTOFF=0.341,0.382,0.440
STREHL_OPTICAL_RESTORE_SIGMA=0.85` (master `3428c560...`). The emulation chose 0.85 px as the target
that gives today's true MTF under the physical cutoff and predicted a designed rise of x4.11. The
engine's log says x4.13 (x3.51 delivered; today x5.57 / x4.79).

| cycles/px | 0.11 | 0.19 | 0.25 | 0.29 | 0.31 | 0.33 | 0.35 | 0.37 | 0.39 | 0.41 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| measured gain, default | 1.34 | 1.60 | 1.84 | 2.09 | 2.30 | 2.56 | 2.88 | 2.90 | 2.08 | 1.38 |
| measured gain, physical cutoffs + 0.85 px | 1.35 | 1.59 | 1.86 | 2.21 | 2.55 | 2.91 | 2.48 | 1.72 | 1.55 | 1.38 |

- The same gain through 0.27, 5-14 % more from 0.29 to 0.33 where there is still signal, 14-41 % less
  from 0.35 to 0.39 where there is none. Power in 0.30-0.50 on the 40 darkest tiles x3.54 against
  x4.23: **16 % less**, where the designed rises (x4.13 against x5.57) said 26 % less. The arm
  delivered 0.6 of its predicted saving (the review's arithmetic), on tiles that are not flat. A
  small, real step in the predicted direction.
- Crops viewed (400 px native at master (8760, 4408), one transform): both restored crops are plainly
  sharper than the unrestored one, and the arm cannot be told from the default by eye, as a 16 %
  change of the fine noise should not be.
- The full change is predicted to do more (design x1.6-2.1 in the band against x5.5) because it also
  takes the transfer's shape and moves the taper to where the signal ends. That is a prediction. The
  review could not reproduce the absolute figures behind it, and the one arm run so far fell short
  of its own.

On a noisy stack the restoration read as a loss of signal-to-noise
([engine-pair.md](../../../experiments/frontier-2026-12-10/engine-pair.md) section 5; MEASURED in the
engine, author-run, not reviewed; the cause ARGUED there). Two stacks of the scarab at equal capture
time, each rendered as two half-stack masters, fold only and as shipped. Signal is what the two halves
share, noise what they do not; B1 / B2 / B3 are 0.06-0.15 / 0.15-0.30 / 0.30-0.50 cycles/px.

- As shipped over fold only, signal-to-noise power: 0.49 / 0.37 / 0.86 on the 1 s stack and 0.79 /
  0.93 / 0.98 on the 3.2 s stack. The 1 s stack is the noisy one: the pixel-shift gate refused 107 of
  its 121 groups and 56 planes were folded from one shot.
- A filter that treats both halves alike cannot change that ratio. The restoration designs each half
  from that half's own signal and noise, so the two halves receive different gains, and a mismatch
  of two gains g1 and g2 puts S (g1 - g2)^2 / 2 into what this measure calls noise (this document's
  arithmetic). Part of the loss is therefore the measure's. How much is not separated, and the ring
  0.44-0.50 is not free of signal in that arm.
- It qualifies one statement this item leans on: that the restoration leaves each ring's
  signal-to-noise where the fold put it (1.00 / 1.03 / 1.05, fusion.md 3.5, on the butterfly's
  stack). On a noisy stack that is open.

No edge baseline (4.3; `optics/edge_esf.py`). The razor gives no edge-spread: the line fit through the
rows of the rig night's `edge1`-`edge5` ROIs fails (rms 70-95 px), because the blade's edge is a ground
bevel covered with bright striations, not a step. Today's overshoot at an edge is known from the
design only (1.4 %).

The negative ring and the glints (section 6 of the record; its source `experiments/fixes-2026-12-09/
edges.md` is author-run too).

- The glint carry filters the layer capped at 4x the local body and adds the excess back unfiltered,
  so beside every glint the filter still sees a step of up to 4x the body. The record of 2026-12-04
  measured the consequence on the scarab: 13.5 % of the samples 3-8 px outside glints darkened by half
  at cap 4.
- The ring's depth is a property of the delivered response: 0.6 % of the peak for today's response at
  closest focus, 2.7 % for the aperture family at equal sharpness, 4.6 % if only the model were
  corrected. On the print the glints are 40-50x the mean, so a 2-4 % ring is as deep as the local
  tone.
- The carried peak is never sharpened while its flank is (edges.md: +0.033 at the pair-83 streak).
  With a ring-bounded response the carry could be limited to samples the filter would otherwise push
  below zero. UNTESTED.
- The earlier findings stand and were not re-measured: the restored master keeps more B1 / B2 than
  fold-only on tiles that straddle depth, on four subjects, so there is no restoration loss at depth
  edges to fix.

A free-form least-noise response (4.4; tried, NOT ADOPTED). `optics/target_opt.py` chooses the
delivered radial response directly: least restored noise subject to a sharpness requirement, a bound
on the point spread's negative ring (every offset within 24 px), a response that never rises, and the
gain cap; a small quadratic programme. With sharpness stated as the mean response over 0.05-0.35
cycles/px, set to today's (0.514):

| ring bound | MTF at 0.1 / 0.2 / 0.3 | noise power in 0.30-0.50 / everywhere | step overshoot | line spread FWHM, px |
| --- | --- | --- | --- | --- |
| today's default, for reference (ring 0.64 %) | 0.78 / 0.48 / 0.21 | x5.53 / x3.41 | 1.4 % | 2.42 |
| 0.20 % | 0.80 / 0.50 / 0.18 | x2.91 / x2.82 | 1.7 % | 2.54 |
| 0.64 % | 0.99 / 0.46 / 0.11 | x0.67 / x2.25 | 3.4 % | 2.68 |
| 1.50 % | 1.00 / 0.45 / 0.09 | x0.33 / x2.15 | 5.0 % | 2.76 |

- The optimum buys its "sharpness" where noise is cheapest: it lifts 0.05-0.15 cycles/px to 1 and gives
  up the fine detail (line spread 2.68 px against 2.42). The answer is set by the sharpness
  functional, and choosing that is a perceptual question the lane cannot settle.
- The one useful reading is the first row: a response held to a 0.2 % ring matches today's MTF through
  0.2 with half the band noise.
- So the specification keeps a one-parameter family with a physical meaning and states the ring as a
  reported quantity with a bound. (The run ended with an out-of-memory error on the host on its last,
  unneeded row.)

Not measured: the proposal as a rendered picture. Edge overshoot on a real edge. The noise-only gain on
flat ground. Why the picture keeps gain past the cutoff. The ring beside a real glint for any design
of the family. What the 0.32-0.38 cycles/px band is worth to the eye. The absolute noise rise of any
proposed design on a dump that still exists. Red and blue designs (green only). Anything
at mid focus beyond the log lines.

**Specification.**

Steps 1 and 2 come before any engine work. Steps 3 to 13 say what is built if step 2 chooses to
build. They are the lane's specification, with the ring bound and the leak made consistent with its
own numbers.

1. *The settling experiment* (the review's; it replaces the paper check this document had here,
   whose first failure case the reviewer has since shown on paper).
   - *Input.* One f/8 stack at close focus with black ground and real glints in the frame: the
     scarab's product stack of 2026-12-10 (`stack-1796903300319-8919`, kept; were it gone, one
     captured again by the product pair protocol). Two renders with the engine as it is: the default
     with `STREHL_OPTICAL_RESTORE_DUMP`, and `STREHL_OPTICAL_RESTORE=off` (the lane's two renders of
     that stack gave masters `8a3fde3a...` and `83d39399...`). E1 the same way, for the one lens
     state where the transfer table is measured. E1 has glints 40 to 50 times its mean and no
     ground, so the two stacks answer different readings.
   - *Responses.* With the lane's `design` (`optics/target_e1.py`) on each stack's dump: today's
     (the engine's design re-made), g 0.72, g 0.77 and g 0.86. Each is applied in Python to the
     green of the unrestored master as a plain radial filter, with no glint carry and no noise gate.
     For the product stack the cutoff is the DERIVED 0.41 to 0.43 and the lens table is the
     closest-focus one scaled to it.
   - *Controls first.* The script gives today's design as it did for the lane (a rise of x5.53
     against the render log's x5.57 on E1). Today's response applied in Python returns the kernel's
     own account of its gain by band within 3 % (x1.49 / x1.97 / x2.90 on E1). A plane of white
     noise through each response returns that design's rise. The identity response reads 1.00 in
     every reading.
   - *Reading 1, the leak.* Noise power in 0.30-0.50 cycles/px on flat ground tiles, restored over
     unrestored, in two parts: from 0.30 to the cutoff, and from the cutoff to 0.50. For each Python
     response and for the engine's own default render. The Python filter is zero past the cutoff by
     construction; the engine's render shows what the picture keeps there. Read on ground tiles
     without glints and on tiles with them. The glint carry's cap and the kernel's truncation are
     the two causes left, and a tile without glints separates them.
   - *Reading 2, the ring.* The samples 3 to 8 px outside glints: the share darkened by half (the
     measure of `experiments/fixes-2026-12-09/edges.md`; 13.5 % on the scarab at cap 4 today) and
     the median dip against the local body. For each response, with the glints capped at 4 times
     the local body as the carry caps them, and uncapped.
   - *Reading 3, what is given up.* Signal power on in-focus tiles in 0.15-0.30 and in 0.30-0.38
     cycles/px against today's. The lane's sharpness measure stops at 0.30; this one does not.
   - *Reading 4, the crops.* Today's, g 0.72, g 0.77 and g 0.86 side by side, 400 px native, one
     transform, with glints and fine texture in the crop, and a second copy with the ground lifted
     so that the grain shows. For the owner.
   - *What it does not settle.* The delivered MTF at 56,300 (no transfer row exists there). Red and
     blue. The engine's square-root domain and noise gate on the new responses.
2. *The decision.* From step 1's readings and the owner's crops, one of three.
   - **A, sharpness kept.** The ring bound is 3.5 %, which admits the designs the budget picks: g
     0.77 at safe (0.94 / 0.98 / 0.90 of today's contrast, line spread 2 % wider, designed rise
     x1.64) and g 0.64 at crisp. Today's sharpness exactly is g 0.72 at a designed x2.1, a number
     between the two words. The glints are guarded: the carry is limited to the samples the filter
     would push below zero (UNTESTED). A is chosen only if reading 2 shows the ring beside real
     glints no worse than today's with the guard, and it needs the leak removed (below).
   - **B, ring kept.** The bound is 1.5 % for every word. At close focus one design passes, near
     g 0.86: 0.90 / 0.90 / 0.75 of today's contrast at 0.1 / 0.2 / 0.3 cycles/px, a line spread 4.5
     to 5 % wider, a designed band rise near x1.1 against today's x5.5. Safe and crisp coincide
     there and the log says so. B does not wait on the leak: the ring binds before the budget.
   - **C, not built.** The owner prefers today's picture to both. R1 and R2 are then not built
     either, because a truer model under today's target doubles the noise. The leak (step 7) and
     R5's gauges stand on their own.

   The leak is decided apart from the ring. If reading 1 shows the engine keeping noise past the
   cutoff that the plain filter removes, the cause is found and the band is cleaned first, whatever
   the choice above. On E1 that alone would take the default's delivered band rise from 3.54 to
   about 2.9 with nothing changed below the cutoff (this document's arithmetic on the reviewer's
   figures: 0.66 of the 3.54 lies above 0.40 cycles/px). No budget figure is promised before that.
3. *Target.* `T(f) = MTF_diff(f / fc)^g`, fc from R1. g = 1 is what a perfect lens of this aperture
   delivers with the photosite aperture removed: no step overshoot, a point spread without a negative
   ring. g below 1 is sharper than a perfect lens and rings in proportion (4.1).
4. *Control.* Detail keeps its three words and its number, and they keep their meaning, a budget on
   the restored noise power in 0.30-0.50 cycles/px. Natural = g 1. Safe = the smallest g, from 1.30
   down to 0.35 in steps of 0.01, whose designed rise is within 1.7 and which passes the bounds of
   step 5. Crisp = within 3.3. A number = that budget. `choose_sigma`
   (`crates/strehl-core/src/optical-restore.rs:878`) becomes this search; the candidate loop and the
   log line stay.
5. *Two bounds computed on the delivered kernel at design time* (a 128 x 128 transform a candidate).
   The point spread's deepest negative value is at most the bound step 2 chose: 3.5 % of its peak
   under A, 1.5 % under B. The lane wrote 1.5 % and predicted designs that 1.5 % skips; the two are
   now one choice. The step overshoot is at most 0.5 %. A candidate that breaks either is skipped.
   The log reports g, the delivered MTF at 0.1 / 0.2 / 0.3, the rise, the ring and the overshoot,
   and says so when the ring bound, not the budget, chose the design.
6. *Taper.* From 0.85 of the cutoff, or from the frequency where the modelled S / (S + N) falls under
   one half if that is lower, to zero at the end of the channel's band (R1 step 1). No gain is spent
   where the signal is below the noise (today 2.9 at 0.35-0.37 on E1).
7. *The budget's own account includes the band past the cutoff as the picture receives it.* The
   picture keeps an amplitude gain of 0.9 to 2.0 there where the design is zero; on E1 the default's
   mean power gain above 0.40 cycles/px is 1.17 over 56 % of the band (MEASURED by the reviewer, not
   independently checked). Preferred: the filter is applied so that the band is really cleaned, once
   reading 1 of step 1 has said where the leak is. If cleaning it changes today's default, it goes
   behind its own switch (proposed here: `STREHL_OPTICAL_RESTORE_STOPBAND=as-is|clean`, default
   `as-is`, today's bytes). Otherwise the rise is counted with the measured leak, and at closest
   focus the budget left for the design is then about 1.0 of the 1.7: safe lands near g 0.87
   whatever the ring bound.
8. *Where R2 has no row* the target is still the aperture family, with Q = 1. At mid focus the
   Gaussian of 0.67 px that the budget picks today on the butterfly (0.70 / 0.45 at 0.2 / 0.3) lies
   between g 0.71 and g 0.93 of that aperture, so the rendition moves little.
9. *Kernel size.* At closest focus the kernel is at its 32 px cap and delivers 0.91-0.93 of the
   designed gain in 0.25-0.40 cycles/px (0.97-0.98 at mid focus). With R1 and this item the response
   no longer has its steepest part at the taper. Accept a delivered share of at least 0.95. If it is
   not met, raise `MAX_RADIUS` (`crates/strehl-cli/src/merge_cmd/optical-restore.rs:859`) to 48 for
   those stacks only: 2.2x the convolution's work on the device.
10. *Switch.* The lane names none. This document proposes
    `STREHL_OPTICAL_RESTORE_TARGET=gaussian|aperture`, default `gaussian`, off byte-identical to
    today. `STREHL_OPTICAL_RESTORE_SIGMA` keeps its meaning under `gaussian`. `STREHL_DETAIL` is
    unchanged.
11. *Arms.* Before any code: the lane's arm with today's switches (physical cutoffs, 0.85 px) stands
    as run, and step 1 is done. After the build, on E1, M1 and an f/8 close-focus stack with ground
    in the frame: today; R1 alone (expected worse, the causal control); R1 + R2 + R3 at natural, safe
    and crisp. On the butterfly at f/8 and a mid-focus scarab: today against R3 with Q = 1.
12. *Device and CPU.* Design time only, plus a kernel of at most 48 px on the same convolution
    (`convolve` `:1758` on the device; `STREHL_RESTORE_DEVICE=off` on the CPU; `STREHL_RESTORE_CHECK=1`
    runs both).
13. *Open in the specification (not settled by the lane or the review).*
    - Which of A, B and C: step 2, on step 1's readings and the owner's crops. A bound per Detail
      word (1.5 % at safe, 3.5 % at crisp) would keep the two words apart under B as well. It is not
      designed further here.
    - The glint guard of A exists only as a sentence in the record. Reading 2 says whether it is
      needed; what it costs at a glint's flank is not known.
    - Whether the response keeps today's form, `max(T x S / (S + N), H)` capped at 8, is not said. The
      lane's designs were computed "exactly as core `gain_at` does", so this document reads it as
      kept.
    - Natural changes meaning: from the 0.70 px Gaussian to g 1. At mid focus (cutoff 0.6) that is
      0.59 / 0.39 at 0.2 / 0.3 cycles/px against 0.68 / 0.42 today, so Natural becomes softer there.
      At closest focus g 1 is 0.86 / 0.77 / 0.57 of today's contrast at 0.1 / 0.2 / 0.3 (this
      document's arithmetic on the 4.1 table). The lane sets a mid-focus threshold for safe only.
    - What is used when no g down from 1.30 meets the budget is not said. Today the widest target is
      used and the log says so; the same rule with g 1.30 is the plain choice.
    - The taper's shape under step 6 is not said; today's raised cosine is assumed.

**Acceptance.**

Controls first:

- Step 1 is done with its own controls, and step 2's choice is recorded with the crops it was made
  on, before any engine work. Under C nothing below applies.
- The reader. `optics/delivered.py` on a default render with the noise gate off must agree with the
  log's account of its kernel within 3 % by band (done on E1: x1.54 / x2.03 / x2.88 against x1.49 /
  x1.97 / x2.90).
- The emulation. `optics/target_e1.py` must predict the built design's rise as it predicted the arm's
  (x4.11 predicted, x4.13 in the engine). The designed rise is not the delivered one: that arm
  delivered 16 % less band power where its design said 26 %. Every threshold below is on delivered
  figures.
- A ground tile. E1 has none, so the noise measures below need a stack with flat ground in the frame
  (M1, or the f/8 stack of step 1), and the leak past the cutoff is read there first.
- The causal control. R1 alone must double the noise as measured (x8.2 against x4.2 on the darkest
  tiles). If it does not, the build is not the lane's arm.
- The failing input for Detail. Today crisp and safe give the same bytes on E1. Under A the build
  must make them differ. Under B they may coincide at close focus, and then the log must say that
  the ring bound chose for both.
- Halves restored alike. Before a half-stack signal-to-noise is read for or against any design: the
  gain each half received, from the two halves' dumps, and the share of the reading that the gain
  mismatch alone explains. What is left is the restoration's own (gate, carry, square-root domain)
  and is reported. The engine pair's 1 s stack is the failing input (0.49 / 0.37 / 0.86).
- Off. `gaussian` gives today's bytes on E1 (`d53c9a0f...`).

Then the thresholds, by the choice of step 2. The lane's set is A's. The review showed that under a
1.5 % ring three of them cannot be met, so B has its own.

- A, at closest focus (E1, M1, with R1 and R2), at safe: delivered noise rise in 0.30-0.50, with the
  band past the cutoff counted as the picture receives it, at most 1.7 (today x3.8-7.3 by the logs;
  3.54 on E1's usable tiles by the reviewer's reading). Line-spread width at most 3 % over today's
  (2.42 px by design). True delivered MTF at 0.2 at least 0.95 of today's (0.41 measured). Crisp and
  safe give different bytes. Design prediction: g 0.77, MTF 0.73 / 0.47 / 0.19, rise x1.64 (not
  reproduced by the review), whole-plane noise x2.41 against x3.41.
- B, the same stacks: ring at most 1.5 %. True delivered MTF at 0.2 at least 0.88 of today's and
  line-spread width at most 6 % over today's (the design says 0.90 and 4.5 to 5 %). Delivered noise
  rise in 0.30-0.50, counted the same way, at most 1.7.
- What is given up, reported under A and B and not thresholded: signal power in 0.30-0.38 cycles/px
  on in-focus tiles against today's.
- Edge. The edge-spread of the rendered master across a clean knife edge, restoration on against off:
  overshoot at most 0.5 % of the step (today's design: 1.4 %). The razor on E1 and M1 cannot serve. A
  backlit blade's cutting edge or a chrome-on-glass edge at the working lens state, slanted about 5
  degrees to the sensor rows, is needed first. `optics/edge_esf.py` is the reader.
- Texture at matched noise. B2 power on the usable tiles at least 0.95 of today's under A and at
  least 0.80 under B (0.90 in amplitude at 0.2 by design), while the power in 0.30-0.50 on flat
  ground is at most half of today's.
- Glints. The share of samples 3-8 px outside glints darkened by half must not exceed today's (13.5 %
  on the scarab, cap 4).
- At mid focus (butterfly f/8, the scarab): delivered MTF at 0.2 and 0.3 within 5 % of today's at
  safe, and the rise not above today's.
- Kernel: a delivered share of at least 0.95 of the designed gain in 0.25-0.40.
- The owner's side-by-side crops at matched noise, 400 px native, one transform.

Folds and timings. All of it on the GPU fold and with `STREHL_GPU_FOLD=off`, device and CPU
convolution. To ship: rule 51 timings of both render passes, before and after, on a typical stack and
on a closest-focus stack, with `STREHL_FOLD_TRACE=1` and the host load.

**Cost.** Step 1: two renders each of two stacks with the engine as it is, and one Python pass on one
channel; no rig time, since the f/8 product stack is kept. A build: design time only (the lane's
statement; not timed). This document's estimate: 96 candidates of g in place of 36 of sigma, each with
one 128 x 128 transform for the two bounds. A 48 px kernel is 2.2x the convolution's work for the stacks
that need it; the restoration is 4-6 s of a render today, so that is at most about 5-7 s more if all of
it were convolution. UNVERIFIED.

**Risks.**

- **The item may end softer than today, or not be built.** Under B the close-focus picture has about
  10 % less contrast at 0.2 cycles/px and 25 % less at 0.3 than today (design). Under C nothing of R1
  to R3 is built. The noise saving that was this item's headline exists only under A, and there only
  as design arithmetic whose absolute figures the review could not reproduce.
- **The ring beside glints.** Under A the ring is 2.1 to 3.5 % of the peak against today's 0.64 %. A
  2.7 % ring is as deep as the body tone beside a glint 40 times the body. The design relies on the
  glint carry as today's does, and the guard that would limit the carry is UNTESTED. Reading 2 of
  step 1 is the test; the glint measure in the acceptance is the guard.
- **The safe budget and the leak.** Of the budget band, 56 % lies above 0.40 cycles/px (65 % above
  0.382; this document's arithmetic). The design counts that part as zero. On E1 the picture keeps a
  mean power gain of 1.17 there, a rise of 0.66 by itself (MEASURED by the reviewer, not
  independently checked). With the physical-cutoff arm's gain there (1.2 to 2.0 in amplitude) the
  leak alone is 0.9 to 2.5 and no candidate meets safe. On the f/8 product stack the usable tiles
  received x6.49 where the design said x4.84. Reading 1 of step 1 and step 7 are the guard.
- **A measure that flatters the change.** A sharpness measure that stops at 0.30 cycles/px reads a
  cut of the 0.32-0.38 band as free. The acceptance reports that band, and the owner's crops judge
  it. The owner may prefer today's grit (signal-to-noise 6 falling to 1 there).
- **Designed is not delivered.** The one arm run delivered 0.6 of its predicted saving. On a noisy
  stack the restoration read as a loss of signal-to-noise between half-stacks that is not yet
  explained (the engine pair; ARGUED).
- A too-low cutoff from R1 would cut real detail. R1's check is the guard.

**Falsified by.** For A: the ring beside real glints deeper than today's with the guard on (step 1,
reading 2), the owner's side-by-side crops at matched noise preferring today's, or the glint measure
rising in the build. For B: the owner refusing the softer picture. For the noise figures of either:
the delivered rise on flat ground, with the band past the cutoff counted, not falling to half of
today's.

**Depends on / interacts with.**

- R1 and R2: required together.
- [F2](fold.md#f2-matched-filter-fusion-of-the-finest-band-and-of-noise-limited-detail): the fusion lane
  MEASURED that the restoration leaves the signal-to-noise ratio of every ring where the fold put it:
  1.00 / 1.03 / 1.05 at matched delivered MTF
  ([fusion.md](../../../experiments/frontier-2026-12-10/fusion.md) 3.5). So R1 to R3 are a rendering
  choice, a trade of delivered MTF against noise, and recover nothing the fold lost. On a noisy stack
  the engine pair read otherwise (0.49 / 0.37 / 0.86 as shipped over fold only; evidence above, the
  cause ARGUED), so that statement is known for a clean stack only. A matched fold changes the blend
  transfer M and the noise spectrum the budget is computed on. **R1 to R3 must be accepted again after
  F2.**
- [F3](fold.md#f3-red-and-blue-at-their-own-focus): red's and blue's models assume each colour in focus.
  Until F3 their designs rest on a defocused reference at close focus.
- [P3](before-the-fold.md#p3-the-gather-cubic-o-moms-on-prefiltered-planes): the model's gather term
  follows the kernel. With O-MOMS the mean transfer is 1.000 / 1.000 / 0.927-0.97 in B1 / B2 / B3, so
  less of the fine band is left for the restoration to lift, and the noise spectrum in 0.30-0.50
  changes. Run R3's acceptance on the gather that ships.
- [D7](finish.md#d7-a-noise-map-from-the-fold-and-what-reads-it): the restoration's noise gate would
  read the fold's noise map in place of one injected figure. The budget itself is measured on the
  half-stacks and does not need the map.
- [C4](capture.md#c4-aperture-f8-stays-f71-is-tried-again-after-the-restoration-is-rebuilt): f/7.1 moves
  the cutoff to 0.429 at closest focus (0.465 at 56,300, DERIVED; the lane's values, R1), so the target
  family reaches further at the same g. On the product pair today's budget nearly binds at f/7.1 (x1.97
  against 1.7) only because its fitted cutoff is higher; the f/7.1 picture is the softer one (R2).
- [D5](finish.md#d5-reduced-exports-resize-in-scene-linear-light-then-tone-then-sharpen) (reduced
  exports): output sharpening sits on top of this response; set it after R3.

### R4. A field map: measure before building

Lane label: optics O5.

**What the owner will see.** Nothing now. At f/7.1 and f/8 the field looks even as far as it could be
measured, so one kernel serves the whole frame. A map is built only if a later measurement shows the
corners differ.

**Mechanism.** The restoration uses one radial kernel per channel for the whole frame. A lens whose
transfer changes with image height, or between directions of detail, is then over-restored in one
place and under-restored in another.

**Evidence.** (Section 2; the print sweeps, `optics/r1_field.py`, MEASURED.) The object cancels in the
ratio of two apertures at one tile. 417 tiles valid in f/5.6, f/7.1, f/8, f/11 and the f/5.6 repeat,
binned by image radius (fraction of the half diagonal); median, bootstrap error, tiles:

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

- MEASURED: at f/5.6 the transfer is field dependent. B2 power against f/8 runs 0.61 at the centre to
  0.40 at the corner (amplitude 0.78 to 0.63), and 0.44 to 0.64 between quadrants. It is not a
  function of radius alone, a decentring signature.
- MEASURED: at f/7.1 against f/8 the whole field is within 0.865-0.908 (amplitude +-1.2 %). **f/7.1 and
  f/8 share one field shape.**
- WEAK: f/8 against f/11 falls from 2.9 to about 1.5-1.8 toward the corner, with wide errors. f/11's
  through-focus curve (195 units wide) does not fit inside the 174-unit sweep, so its amplitude and
  floor trade against each other where a tile's depth puts the peak near the sweep's end. **The
  absolute field shape of f/8 is not settled.**
- MEASURED: the v-h focus split is the same across the field in each arm's difference from f/11:
  f/5.6 +21.7..+23.0 units, f/7.1 +4.4..+7.2, f/8 +3.2..+4.5. The f/11 split itself (-17 at the
  centre) includes the scene: the print's layer lines have a direction and their own relief. So only
  differences between arms are optics. Wide open there is an astigmatism-like split of about 22 units,
  a quarter of the B2 depth, that is nearly gone by f/7.1, and the f/5.6 transfer is 13-20 % weaker in
  amplitude for v detail than for h detail. The cause (a tilted or decentred element, the converter)
  is not identified.
- Control: the f/5.6 repeat against the first sweep reads 1.011-1.045 in B2 power across the four
  radius bins.
- How this is fooled: the print covers the left 60 % of the frame, so radius is confounded with the
  left side. The subject is tilted, so only differences between arms and between directions are
  optics. Drift between arms adds a constant (about 10 units over the night, seen in the control).
- Size of the gain from a spatially varying restoration: at f/7.1 and f/8 the variation the sweeps
  can see is +-1-2 % in amplitude between the two, so there is nothing to gain from a map there until
  f/8's own field shape is measured. At f/5.6 one global kernel is wrong by +-12 % in amplitude across
  the field and by 13-20 % between directions.

Not measured: f/8's own field shape. The right 40 % of the frame. Any field shape away from closest
focus. Red and blue.

**Specification.**

1. *Measure first.* R2's ladder reduction reports Q by 3 x 3 zone and by direction from the same
   captures (`optics/r1_field.py`), and stores them as the optional tables of the lens-state row.
2. *Decision rule.* Build a spatially varying restoration only if the zones differ by more than 5 % in
   amplitude at the working aperture.
3. *Design if it is needed.* One kernel per zone, at most nine. Each tile is filtered with the kernels
   of its nearest zones and blended bilinearly between zone centres, in the device convolution.
4. *Switch* (proposed here; the lane names none): `STREHL_OPTICAL_RESTORE_FIELD=off|zones`, default
   `off`, off byte-identical to today.
5. *Open in the specification.* The band the 5 % rule is read in is not said; B2 is the band the
   evidence uses. The ladder's target must cover the whole frame for nine zones to be filled (the
   print covered the left 60 %). A direction table needs a kernel that is not radial; the design of
   step 3 covers zones only.

**Acceptance.** For the measurement, controls first: the repeat arm must read 1.00 within 5 % in
every zone (the print's control read 1.011-1.045 by radius), and the reference aperture's
through-focus curve must fit inside its sweep in every zone (the f/11 arm failed this). Then the
decision rule of step 2. For a build, if one follows (proposed here; the lane gives none): zone
transfers after restoration within 5 % of each other in B2 on the ladder target, no seam visible at
zone borders in 400 px crops, GPU and CPU convolution agreeing under `STREHL_RESTORE_CHECK=1`, and
rule 51 timings.

**Cost.** The measurement costs no rig time beyond R2's ladder. A build would cost at most twice the
restoration's convolution in the overlap bands (the lane's estimate; the restoration is 4-6 s of a
render today).

**Risks.** A map measured on a tilted or partly covered target bakes the target into the kernel. A
map keyed to the wrong lens state. Seams between zones.

**Falsified by.** The zones agreeing within 5 % at the working aperture on a pupil-filling target:
then nothing is built.

**Depends on / interacts with.** R2 (the same captures and row).
[C4](capture.md#c4-aperture-f8-stays-f71-is-tried-again-after-the-restoration-is-rebuilt): the case for
a map exists only at f/5.6 and f/6.3, which C4 does not recommend for stacks. F1 to F4 are untouched.

### R5. Two gauges: coherent power past the cutoff, and an aberration gauge for the aperture comparison

Lane labels: optics O6 and O7, with the record's sections 1.8 and 5.

**What the owner will see.** Two plain lines. One warns that a stack's reference frames carry a
pattern at the scale of single photosites, which today shows only as a fit that fails. One tells the
owner at calibration whether the outer zone of the chosen aperture is working. No pixel changes.

**Mechanism.**

1. *Coherent power past the cutoff.* Above the diffraction cutoff the lens passes nothing, so the
   cross-spectrum of two independent reference frames should read zero there. Power that survives the
   cross-spectrum past the cutoff is common to both frames and is not optical: a pattern locked to the
   scene at the scale of single photosites.
2. *Through-focus width as an aberration gauge.* A ring's through-focus curve has a shape that does
   not depend on the object. For a diffraction-limited lens its width follows from the cutoff and the
   defocus scale. An aberrated outer zone stretches it. The ratio of the measured width to the
   diffraction width needs no object model and no second aperture.

**Evidence.**

Why the joint fit fails on the overexposed capture (1.8, MEASURED). Its reference spectra are not an
optical spectrum:

| cycles/px | E1 G signal | E1 G noise | overexposed G signal | overexposed G noise | overexposed R signal |
| --- | --- | --- | --- | --- | --- |
| 0.13 | 1.38e-1 | 1.06e-3 | 1.11e-1 | **6.40e-3** | 4.74e-2 |
| 0.19 | 3.36e-2 | 7.05e-4 | 1.98e-2 | 3.70e-3 | 6.50e-3 |
| 0.27 | 3.34e-3 | 4.11e-4 | 1.70e-3 | 6.12e-4 | 4.43e-4 |
| 0.35 | 8.5e-5 | 2.49e-4 | 5.6e-5 | 1.11e-4 | -5e-7 |
| 0.41 | -1e-7 | 2.03e-4 | 4.3e-6 | 9.4e-5 | **2.6e-5** |
| 0.45 | -6e-7 | 1.81e-4 | **2.0e-5** | 1.28e-4 | **4.6e-5** |
| 0.49 | -2e-6 | 1.71e-4 | **6.9e-5** | 1.95e-4 | **6.7e-5** |

- MEASURED: a component that rises toward Nyquist, past every channel's optical cutoff, equal in red
  and green (6.7e-5 and 6.9e-5 at 0.49; blue 9.5e-5), where E1 reads zero or below. Per tile it is
  absent in E1 (used tiles: mean -4e-6, no trend) and present in 65 % of this capture's used tiles. It
  grows tenfold from the quarter of tiles with the fewest bright samples to the quarter with the most
  (3.4e-5 to 3.3e-4). It goes with the tile's mid-band frame disagreement (rank correlation +0.45),
  less with brightness (+0.20).
- ARGUED cause: four-shot members displaced in a way that repeats from group to group
  ([P4](before-the-fold.md#p4-the-four-shots-of-a-group-measure-where-they-landed-and-assemble-them-exactly)),
  so each assembled frame carries the same site-parity pattern on the scene's gradients. The exposure
  ladder's site-by-site hand-over is the other candidate; E1 has a ladder too, so the ladder alone is
  not it. NOT SETTLED.
- MEASURED: the fold keeps 12-30 % of its power (merged over reference 0.12-0.29 at 0.41-0.49), so
  some of it is in the picture. Red has the least optical signal and is bent most: hence red fitted
  above green (0.548) and no cube-root estimate for red or blue.
- MEASURED: the two reference frames of a tile do not agree with each other in the mid band. "Noise"
  (auto minus cross) is 6x E1's at 0.13 cycles/px with a hump at 0.09-0.15, the signature of two
  displaced copies of the scene, and the cross-spectrum falls 1.7-2x faster than E1's (0.59 of E1's
  power at 0.19, 0.51 at 0.27, equal at 0.05). The fix round found the same capture's frames moved
  against each other (`experiments/fixes2-2026-12-09/handover.md`).
- So the residual limit that the fix round added treats the symptom correctly (the fit is refused),
  and green's own fit happens to land on E1's value. The cause is upstream of the restoration.

Through-focus as a wavefront sensor (section 5; `optics/sa_model.py`). A scalar pupil, W = W20 r^2 +
W40 r^4 + W60 r^6 + W80 r^8, hard-edged stop, monochromatic, on axis; for each aperture the
through-focus |OTF|^2 per ring, read as the measurement reads it.

- The plant passes. A known wavefront (W40 -2.2, W60 +1.3, W80 +0.6 waves, 0.0105 waves/unit) with
  noise on every read quantity, fitted from a coarse grid: the coefficients come back different
  (-2.90, +2.44, 0.00, 0.0111), but the wavefront with defocus removed agrees to 0.003 waves rms of
  0.079. The sweeps identify the wavefront's shape, not single coefficients. The defocus scale comes
  back within 6 %.
- The print sweeps fail it. Best three-term fit: chi-square 1235 over about 140 values (ring focus
  134, aperture shift 431, transfer 633, width 38):

| Quantity | measured | best symmetric model |
| --- | --- | --- |
| B2 focus against f/5.6: f/6.3, f/7.1, f/8, f/11 | -28, -42, -48, -63.5 units | +1, +12, +12, -5 |
| transfer over diffraction at 0.19-0.31: f/6.3, f/7.1, f/8 | 0.45-0.50, 0.65-0.67, 0.83-0.90 | 0.84-0.89, 0.98-0.99, 0.99-1.00 |
| B2 width: f/5.6, f/6.3, f/7.1, f/8 | 92, 99, 93, 104 units | 57, 52, 62, 78 |
| f/5.6 ring focus at 0.29, 0.33, 0.37, 0.41 | -7, -16, -28, -50 units | -5, -8, -30, -72 |

- A rotationally symmetric wavefront reproduces the one thing that first suggested spherical
  aberration (wide open, fine detail focuses 30-50 units from mid detail) and none of the rest. The
  sign is wrong: with any such wavefront, stopping down moves the focus away from where the wide-open
  fine detail focuses; measured, it moves toward it. The transfer the outer zone costs is far more
  than any smooth symmetric wavefront that fits the focus data predicts. The converter is the obvious
  suspect, UNVERIFIED. The target's under-lit outer zone (R1's pupil-fill control) is one reason the
  model may be too simple.
- What a sweep identifies without knowing the object: the diffraction cutoff (the ring of least
  through-focus width is half the cutoff), the defocus scale in waves per focus unit (0.0106 at the
  f/5.66 pupil edge), each ring's and each colour's best focus, the aperture focus shift, the two
  directions' focus split, the excess through-focus width (1.0-1.1x diffraction at f/8, 1.2x at f/7.1,
  1.6-1.8x at f/5.6), and the wavefront's symmetric shape if the lens has one.
- What it does not identify: the amplitude of the transfer, unless a second aperture of the same scene
  or a known target is added. An ordinary stack is a through-focus sweep of every in-focus tile at
  one aperture, so it gives all of the first list for free and none of the second.
- Predicting the transfer from a wavefront fitted to the focus data FAILS here: it predicts 0.98 for
  f/7.1 where 0.66 is measured (0.69 if the glint deficit is the object's). The model was not re-run
  with an under-filled outer zone, so this refutes the model on this target, not the approach. The
  transfer has to be measured as a ratio against a reference aperture on a target that fills the
  pupil (R2).

A log line that misleads (section 6 point 5). "highlight guard covers 71 % of the frame" (E1; 64 %
overexposed, 23 % butterfly, 5 % scarab) describes the guard that the glint carry replaced. With the
carry on, the default, no sample is held back by it. The number is not a loss.

Not measured: either gauge in the engine. The coherent-power figure on blue for E1. The width gauge on
a subject with relief.

**Specification.**

1. *Coherent power past the cutoff* (O6). From the spectra the restoration already has, per channel:
   the reference cross-spectrum summed from 1.05 fc to 0.49 cycles/px, over that summed from 0.10
   cycles/px to fc. Log it. Warn above 1e-4: "the reference frames carry a pattern at the scale of
   single photosites". Reference values: E1 zero or below in red and green; the overexposed capture
   2e-4 in green, 1.2e-3 in red, with 65 % of its tiles positive. No pixel changes, no cost.
2. *Aberration gauge* (O7). In the calibration's aperture comparison: the through-focus width of B2
   over its diffraction width (from the cutoff and the defocus scale). Reference values at closest
   focus: 1.0-1.1 at f/8, 1.2 at f/7.1, 1.6-1.8 at f/5.6. Report it per arm. A target whose glints
   under-fill the pupil lengthens it too.
3. *The misleading line.* Reword or drop "highlight guard covers N % of the frame" when the carry is
   on (proposed here from the lane's finding; the lane gives no wording).
4. *Switches.* None for pixels: the three are log lines and a calibration report. Masters are
   byte-identical by construction; the log gains lines.
5. *Open in the specification (not settled by the lane).*
   - The gauge of step 1 needs fc from R1. With today's cutoffs blue has no band at all (1.05 x 0.492
     is past 0.49). It works only where 1.05 fc is under 0.49 cycles/px, that is fc under about 0.467:
     close focus or small apertures. At the butterfly's lens state (green 0.632) it cannot be computed
     (this document's arithmetic).
   - Blue keeps a real optical tail to 0.49 on E1 (short wavelengths through the blue filter). The
     lane gives reference values for red and green only; a warning on blue would need its own limit.
   - The band of step 1 starts at 1.05 fc. The one measured cutoff is good to about 4 %, and green's
     signal ends about 7 % above the cutoff of its centre wavelength (the review, claim 6). E1 is
     clean there anyway (zero or below from 0.41). A start at 1.10 fc is the safer reading; the gauge
     then exists only where fc is under about 0.445 cycles/px (this document's arithmetic).
   - The gauge of step 2 needs a defocus scale per lens state. The one figure known, 0.0106 waves per
     unit, was fitted from the f/8 widths themselves, so f/8's reading of 1.0-1.1 is partly by
     construction. The lane gives no limit at which the gauge warns.
   - The calibration's aperture arms are 9 single RAWs in its tests. Whether they span a through-focus
     width (about 100 units at f/8) is not said.
   - Relief lengthens the width: on the sloped scarab of 2026-12-10 64 px tiles span about 83 units of
     slope and the widths read longer. The gauge wants a flat target or a slope correction.

**Acceptance.** Controls first.

- Coherent power: E1 must read zero or below in red and green (the clean case), the overexposed
  capture must read 2e-4 in green and 1.2e-3 in red and warn (the failing case). Proposed here as a
  plant: add a site-parity pattern of known power to both reference frames of a clean stack and
  require the gauge to return it.
- Aberration gauge: on the print sweeps it must return 1.0-1.1 at f/8, 1.2 at f/7.1 and 1.6-1.8 at
  f/5.6, and the two f/5.6 sweeps must agree. A plant of the lane's kind (a known wavefront through
  `optics/sa_model.py`) must return its width ratio.
- Masters byte-identical with and without the lines.

**Cost.** None at render (sums over spectra already held). The gauge of step 2 costs the calibration
no captures if its arms already span the width; UNVERIFIED.

**Risks.** A warning on a healthy stack (blue's tail; a cutoff taken too low). A gauge that reads
relief or an under-filled pupil as aberration and steers the owner to a smaller aperture.

**Falsified by.** (Proposed here; the lane gives none.) For step 1: clean stacks reading above 1e-4,
or stacks whose fit fails reading below it. For step 2: two sweeps of one lens state disagreeing by
more than the gap between f/8 and f/7.1 (1.05 against 1.2).

**Depends on / interacts with.** R1 (the physical cutoff; with step 7 of R1 the pattern can no longer
bend the fit).
[P4](before-the-fold.md#p4-the-four-shots-of-a-group-measure-where-they-landed-and-assemble-them-exactly),
[C1](capture.md#c1-expose-by-capture-time-base-iso-and-the-longest-shutter-the-night-allows) and
[C3](capture.md#c3-stillness-measured-from-raws-per-exposure): the site-scale pattern sits in
long-exposure reference frames, reaches the picture at 12-30 % of its power and is brightest where there
are bright samples. Its cause is theirs to find: member placement inside a group, which P4 measures, or
the exposure ladder's hand-over.
[C4](capture.md#c4-aperture-f8-stays-f71-is-tried-again-after-the-restoration-is-rebuilt): the aperture
comparison is where the aberration gauge is read. R2: the transfer itself is not identified by a sweep
and still needs the ladder.
