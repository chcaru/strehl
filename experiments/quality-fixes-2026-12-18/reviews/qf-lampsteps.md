# Review of qf-lampsteps: light steps between frames (stage zero)

Independent review of lane `qf-lampsteps` ([../qf-lampsteps.md](../qf-lampsteps.md) on branch `impl/qf-lampsteps`,
head `421d79b7f`; read only, nothing there changed). Reviewer's branch `impl/qf-review-lampsteps` from main of
2026-12-20. Scripts, tables and captions in [qf-lampsteps/](qf-lampsteps/). Builds: candidate 22's package
(`strehl-cli.exe`, sha256 `e7049bc2...`) for every stack and the lane's `rv2` build (`c68b0b8b...`) for plane-window
judges, both as the lane ran them; the lane's `strehl-raw-archive` build for the copy route. Nothing built. Labels:
MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED. Plane numbers are the lane's (1-based, capture order).

## Verdict

**The gate holds, after both placebos (MEASURED).**
- With one gain of 0.78 on every frame (light relations kept, frames as mismatched to the noise model as the lane's
  pronotum planes), the eye's lift stays at today's: 0.564 / 0.489 / 0.333 / 0.256 at 16 / 24 / 32 / 48 px against
  today's 0.534 / 0.465 / 0.320 / 0.251.
- With the lane's gains and noise added to match the model, the lift equals the lane's arm to 0.001: 0.159 / 0.156 /
  0.070 / 0.039.
- So the fall is the light, not the noise. Read with judges at each arm's own light, the evenly lit eye keeps 30 /
  34 / 22 / 15 % of today's lift. The light step carries 66 to 85 % of the veil on night 11. The strict line ("under a
  third") misses at 24 px by 0.004.
- The residual (0.16 at 16 px) is not light left between the two sides: member 1's light on the lane's copy is
  equal on the pronotum's and the eye's planes within 0.4 %. It is the fold's election of the pronotum planes' defocus
  spill (ARGUED, bounded by v5's 0.04).

**The proposal is not sound as written; four things must change before a build (MEASURED or DERIVED as marked in
c, d and f).**
1. The dead band is on single steps. A 10 % drift in 0.5 % steps slips under it. Crossing it switches on the whole
   chain: a 3.1 % step changes gains by 5 to 12 %, a 2.9 % step by nothing. On member 1 the published captures already
   reach 2.14 %, not 1.70 %. The band must act on abrupt steps alone, with a ramp, and leave the slow trend.
2. One gain per plane leaves the lamp's colour: 3.7 % red to blue on night 11. The gain must be per colour. It fits
   the per-frame white-balance gains the fold already uploads, which also reach single-shot frames and companions;
   the members' inverse gains named in the proposal reach neither.
3. The existing noise route scales the whole variance. A light gain k needs the shot term scaled by k and the read
   term by k^2.
4. A gauge at the alignment reference cannot work while stacking during capture. Use a causal gauge there.

The closure check should compare chains of different link lengths (they agree within 1 %). It should not compare a
chain with the direct comparison, which is the biased one (5.66 % on the dragonfly).

**Claim 2 stands, but its instrument was nearly blind (MEASURED).** A 10 % light step in one member is divided out:
the master equals the identity within 0.01 %. Under `remosaic` a member's colour error becomes a plane-wide colour
change that the weave measure barely sees: 10 % in blue reads 0.38 % weave, while the master moves by +3.1 % in blue.

**Rule 57 (ARGUED by eye):** visible only brightened 4 stops in HDR. Not visible at the owner's display or Web size.

**Recommended scope, in order:**
1. Build the warning: the Checks sentence and the live line during capture, on member 1, threshold on abrupt steps.
   It is cheap, protects every future capture and would have saved night 11 (ARGUED).
2. Do not build the correction now. No published capture gains. (The lamp's bulb was reported failed; its
   replacement is not confirmed.) If a later capture needs it, build it behind a default-off switch with items 1
   to 4 above. Then show it on night 11 and the ladder, and show the five published byte-identical by render
   (ARGUED).

## a. The gate, and a causal placebo

**The copy route (VERIFIED on one frame, `scripts/route-check.py`, `tables/route-check-frame1.txt`).** Night 11's
frame 1 rewritten by the lane's route at one gain of 0.78, packed, then restored again by the archive tool and decoded
with rawpy (`raw_image_visible` copied inside the context), per CFA site: every photosite over black and under
0.95 of the range equals `rint(0.78 (old - 512)) + 512` exactly (15.1 to 15.2 M per site, 0 mismatched); the 561 to
11 170 photosites per site at or over 0.95 of the range are unchanged; photosites at or under black are unchanged.
The same check with the gain off by 0.01 reports 8.7 to 9.7 M mismatches per site (the failing input).

**The placebo (MEASURED).** The lane's arm moved two things at once: the light between planes (gains 0.74 to 1.00)
and each scaled frame's noise against the injected model (the model was not rescaled; the lane says so). The arm
that separates them keeps every light relation and changes only the level against the model: one gain of 0.78 on
every frame, site and tier (`scripts/uniform-gains.py`), by the lane's route, the lane's maps re-keyed
(`rekey-map.py`, placements byte-equal), the same build, switches and judges' route:

| Lift at 16 / 24 / 32 / 48 px (judge = its two halves' mean) | 16 | 24 | 32 | 48 |
| --- | --- | --- | --- | --- |
| today, today's judges | 0.534 | 0.465 | 0.320 | 0.251 |
| uniform 0.78 (`531c87d5`), judges rendered on the same copy (`b27edd8b`, `8fa3f6b1`) | 0.564 | 0.489 | 0.333 | 0.256 |
| lane's evenly lit (`476f49d2`), its matched judges | 0.159 | 0.157 | 0.070 | 0.038 |
| failing input: today x 0.78, against today's judges unscaled | 0.166 | 0.125 | -0.001 | -0.008 |

(`scripts/gate.py`, `tables/gate-u.txt`; the review's edge rule and lift, unchanged.) The placebo's level 100 to 150
px in is 0.782 of today's, its judges' 0.685 of today's (today's judges 0.878): a near-linear 0.78 throughout. **With
every light relation kept and the frames as quiet against the model as the pronotum's planes were in the lane's arm,
the eye's lift stays at today's (+0.03 at 16 px).** The global mismatch of noise (the gates, the restoration's budget,
the ensemble's averaging all seeing quieter frames) does not make the cure.

**A second placebo, noise-matched (MEASURED).** The uniform arm cannot see a differential effect: in the lane's arm
the pronotum's planes (scaled by about 0.78) are quieter against the model than the eye's (about 0.95), and the
fold elects on noise-corrected band power (`crates/strehl-core/src/pyramid.rs`, the band floor and its 2.0 x
margin), so an over-modelled frame loses elections it should not lose. The arm that removes it: the lane's own
gains, with Gaussian noise added to every scaled photosite so its variance is the model's at its new level,
`0.4 g S (1 - g) + 1.74 (1 - g^2)` DN^2 (`scripts/equalise-noise.py`; the ISO 100 terms of
`profiles/ilce-7cr.toml`). Checked on frame 41 (`scripts/noise-check.py`, `tables/noise-check-frame41.txt`): the
residual's variance matches the prediction in every signal bin (3.54 to 49.3 DN^2 against 3.53 to 47.9), mean 0
within 0.09 DN; read with another frame's gains (the failing input) it misses by up to 3 x.

| Lift at 16 / 24 / 32 / 48 px | 16 | 24 | 32 | 48 |
| --- | --- | --- | --- | --- |
| lane's evenly lit (`476f49d2`), the lane's matched judges | 0.159 | 0.157 | 0.070 | 0.038 |
| noise-matched evenly lit (`89fb8516`), the lane's matched judges | 0.159 | 0.156 | 0.070 | 0.039 |
| noise-matched evenly lit, its own judges (`7f9fce44`, `a08070d2`) | 0.155 | 0.158 | 0.072 | 0.038 |

The ensemble's measured noise over the model in band 0 (its two lines in each `stack.log`) shows each arm did what
it was built to do: today 0.352 / 0.347, the lane's arm 0.308 / 0.302, the uniform placebo 0.270 / 0.266, the
noise-matched arm 0.348 / 0.344. **Restoring the noise to the model's moves the eye's lift by at most 0.001.** Neither
the global nor the differential noise mismatch made the cure: the fall from 0.534 to 0.159 at 16 px (and 0.465 to
0.157, 0.320 to 0.070, 0.251 to 0.038) is the light.

**The gate, read with each arm against judges at its own light (MEASURED):** the evenly lit eye keeps 0.159 / 0.534 =
30 %, 0.157 / 0.465 = 34 %, 0.070 / 0.320 = 22 % and 0.038 / 0.251 = 15 % of today's lift at 16 / 24 / 32 / 48 px. The
line ("under a third at 16 to 48 px") passes at 16, 32 and 48 px and misses at 24 px by 0.004 (0.338). The lane's
ratios (0.26 / 0.30 / 0.18 / 0.13) divide by today's lift read against the evenly lit judges, which sit at the eye
planes' scaled light (0.94 to 0.97) and so inflate today's lift by about 0.06; today must be read against today's
judges. In substance the gate holds: the light step carries two thirds or more of the veil at every distance from
16 to 48 px on this capture (66 to 85 %), and no part of that is the noise mismatch.

## b. The judges, and the residual of 0.16

- **Which judges (DERIVED from the table above).** The lift is a difference against a judge, divided by the judge's
  level. A judge rendered from frames at another light reads the arm's level change as lift: `today x 0.78` against
  today's unscaled judges reads +0.166 at 16 px, against judges scaled the same way +0.534 (today's own). The lane's
  arm scaled the eye's planes by 0.94 to 0.97, so its "review's judges" row (0.107 at 16 px) is biased low by that
  change; the matched judges (0.159) are the right reference. The lane says the same.
- **The residual is not light left between the two sides (MEASURED from the lane's own member-1 data,
  `res/n11-m1.json` and `res/n11eq-m1.json`).** Member 1's level, planes 11 to 21 over planes 42 to 53: 1.2469 as shot,
  1.0039 on the lane's copy. Per plane on the copy, member 1 sits within 2 % of the eye's planes everywhere except
  planes 23 (0.954), 26 (0.958), 31 (0.982) and 32 (1.040). The 8.5 % range the lane kept lives in those four planes of
  the fall, not between the pronotum's planes and the eye's. An arm equalised on member 1 would therefore move the
  eye's edge by at most the share those four planes hold there (ARGUED: small). No new copy was made for this.
- **What the 0.16 is (ARGUED; the noise-matched arm removes noise as a cause, MEASURED).** The fold still takes coarse
  coefficients at the eye's edge from frames focused on the pronotum, now at the eye's light: their defocus spill is
  real light from the pronotum, placed on the eye. The seam prototype v5 reaches 0.04 at 16 px on today's light, so the fold's share is
  at most about 0.12 at 16 px and 0.15 at 24 px; the lane's reading stands.
- **What would separate it further.** Plane-window renders of planes 23 to 41 on the evenly lit copy against the
  same window from the noise-matched copy: if the residual follows the pronotum planes' blur radius it is spill
  the fold elects; if it follows 2^level px it is the join.

## c. The estimator

`scripts/deadband.py`, `tables/deadband.txt`, on the lane's block sums (read only), member 1 of each base plane,
the proposal's estimator (median over qualifying blocks and sites of the log ratio of consecutive planes).

- **Bias from focus between neighbours (MEASURED).** The chain was rebuilt from links of 2, 4, 8 and 16 planes
  (fewer links, more focus change per link). Over 99 to 205 planes the chains agree with the one-plane chain within
  0.18 % (butterfly) to 0.97 % (green scarab, links of 16). A per-link focus bias would grow with the focus change per
  link; it does not exceed 1 % over a whole stack. The direct comparison with the last plane, which the lane uses as
  its closure check, is the biased one: it disagrees with every chain by up to 5.66 % on the dragonfly while the
  chains agree within 0.90 %. The closure check should compare chains of different link lengths, not a chain with a
  direct comparison.
- **Single-step floor (MEASURED).** On member 1, the five published captures' largest steps are 2.14 % (green-gold
  scarab, plane 63; green scarab, plane 89), 1.24 % (dragonfly), 0.96 % (butterfly) and 0.81 % (glitter weevil). The
  lane's 1.70 % was on the member mean; member 1, the proposal's estimator, reads larger.
- **Colour (MEASURED, `tables/colour-step.txt`).** On night 11, planes 11 to 21 over planes 42 to 53 per site:
  R 1.2355, G 1.2423 / 1.2431, B 1.2813, joint 1.2469. One gain per plane leaves the eye's part 2.8 % short in blue and
  0.9 % long in red against the pronotum's: a 3.7 % red-to-blue step. The rig record's bright-over-dim (red 1.246,
  green 1.274, blue 1.308) gives 5 %. The proposal's text is one gain per plane ("the gauge level over the plane's
  light") with colour "corrected only at an abrupt step"; the routes it names (the members' inverse gains) carry one
  scalar per member, not per colour. It must carry a gain per colour.

## d. The dead band

The proposal's band is on the step between neighbours ("unless some base step of member 1's level reaches 3 %"),
and a capture that crosses it has its whole chain corrected (section 4a). Planted on each capture's own member-1
sums (MEASURED, `tables/deadband.txt`):

| Capture | Largest step | Drift 10.5 % in 0.5 % steps | One step 2.9 % | One step 3.1 % |
| --- | --- | --- | --- | --- |
| green-gold scarab | 2.14 % | not admitted | admitted (read 3.17 %), gains span 7.37 % | admitted, 7.58 % |
| green scarab | 2.14 % | not admitted | not admitted (read 2.71 %) | not admitted (read 2.91 %) |
| glitter weevil | 0.81 % | not admitted | not admitted | admitted, 7.36 % |
| dragonfly | 1.24 % | not admitted | admitted, 11.79 % whole chain (3.33 % abrupt only) | admitted, 12.01 % (3.53 %) |
| butterfly | 0.96 % | not admitted | admitted, 5.06 % | admitted, 5.26 % |

- A 10 % drift in steps of 0.5 % slips under the band on every capture.
- The band is discontinuous: a 3.1 % step on the glitter weevil changes every plane's gain by up to 7.36 % (the
  whole chain, its slow trend included), while 2.9 % changes nothing. The real steps already on a capture decide
  which side a planted step lands (2.9 % reads 3.17 % on the green-gold scarab, 3.1 % reads 2.91 % on the green
  scarab).
- **The five published stay at gains of exactly 1** under the proposal's own estimator on member 1 (largest step
  2.14 %, margin 0.86 points, not the 1.3 the lane derived from the member mean). Byte identity then follows only if
  the build's "off" path is taken whenever every gain is 1 (to be shown by render; not done here).

## e. Claim 2's failing input

`scripts/plant-member.py`, session 2's group g335 (0.2 % inside step), member 2 rewritten by the lane's route; each
rendered alone with candidate 22's package and the lane's switches (`batches/s2-plants.txt`).

| Arm | Engine's member-2 gain | Weave R / G / B (median) | Master over the identity copy, R / G / B (lit, median) |
| --- | --- | --- | --- |
| identity (route at gain 1) | 1.0012 | 0.21 / 0.18 / 0.21 % | master `dc1e71d0`, the lane's own |
| member 2 x 1.10, every site | 1.1010 | 0.21 / 0.18 / 0.21 % | 1.0000 / 1.0000 / 1.0001 |
| member 2 x 1.10, blue only | 1.0154 | 0.54 / 0.36 / 0.38 % | 0.9873 / 0.9855 / 1.0314 |

- A light step in one member is divided out (MEASURED): the engine reads 1.1010 for a planted 1.10 and the master
  equals the identity's within 0.01 %.
- **The weave measure is nearly blind in the product's mode (MEASURED).** A blue error left in one member (+8.3 %
  after the engine's luma gain) raises the weave only to 0.38 % in blue and 0.54 % in red, because with
  `STREHL_PIXEL_SHIFT=remosaic` a member error reaches the master as a plane-wide colour change (B +3.1 %, R -1.3 %,
  equal in all four parity classes), not as a 2 x 2 pattern. The lane's plant on a master's parity class (1.07 %) did
  not exercise the pipeline. "No mark" is right for a light step; the instrument that shows it is the master
  comparison, not the weave. The colour part of a member step is not removed: about a third of it remains as a
  colour change of that plane (here 4.5 % between blue and red for a 10 % blue error).
- The 24 % group (g580) was refused and rebuilt from measured positions, so it tests the rebuild, not the assembly.

## f. The proposal in the engine

Read on main of 2026-12-20 (its crates equal candidate 22's); DERIVED from the code unless marked.

- **The route named is too narrow and has no colour.** The members' inverse gains (`pixel_shift::assemble`,
  `inv[k]`; the device's `asm_at`, `p.g[j]`; `raw_group`'s `inv` in `merge_cmd.rs`) exist only for four-shot groups
  and are one scalar per member. A single-shot stack has no such scalar. The fold already uploads, per frame, three
  colour gains from that frame's own white-balance coefficients (`RawFrame::gain = wb_gains(&frame.wb_coeffs)` in
  `merge_cmd.rs`, for the base frame and for its highlight companion alike; `asm_sample`'s `p.f.y`, `p.f.z`, `p.f.w`
  on the device; `colour_gain` in `assemble`). A per-plane gain per colour multiplied into those reaches single-shot
  frames, four-shot groups, rebuilt groups and companions with no new per-pixel work and carries the lamp's colour
  (ARGUED: each consumer of `wb_gains` must be listed and checked to take the product, not re-read the coefficients).
- **The noise route named is wrong for a light gain.** `demoted_noise::frame_model` scales the model per colour
  through `NoiseModel::with_plane_variance_scales` (`noise.rs`), which multiplies `gain_dn_per_e` by s and divides the
  read noise in electrons by sqrt(s): the whole variance scales by s at every level. A frame scaled by k has variance
  k^2 (a S + r^2) at the level kS, where the model at kS says a k S + r^2: the shot term needs k and the read term k^2.
  The correct form is `gain_dn_per_e` x k with the read noise in electrons unchanged (the model of a camera at another
  gain). One variance scale is wrong by up to k at read-limited levels: 25 % in variance for k = 0.8 or 1.25, the
  eye's dark levels included. A new method is needed, composed with the assembled planes' `noise_scales`. Today's
  member gains (0.870 to 1.15) already skip the noise model entirely, which is tolerable at that size and not at 1.3.
- **Clip levels (UNVERIFIED in full).** With a gauge at a middle plane, gains above 1 are normal. The device's
  assembly multiplies `(sensel - black) x gain` with no clip test in `asm_at`; the highlight blend's pin and ramp are
  stated as fractions of the raw pin and read the companion's raw samples (`hl_pin_max`). Each test that reads a
  gained value must be found and moved to raw DN before a gain above 1 ships; the proposal says so and leaves it open.
- **The exposure ladder.** The blend measures each base-to-companion ratio (`exposure-ratio.rs`; up to 0.25 EV from the
  commanded ratio, hand-over sites within 3 %, `highlight-fusion.rs`), so a step between a base and its own companion
  is absorbed today and a step over 0.25 EV refuses the companion (night 11's planes 7 and 8). A companion borrowed
  from the next plane sees that plane's light; the measured ratio absorbs that too. With one per-plane gain applied
  to a base and its companion alike, the ratio is untouched; a gain per tier, as the lane's arm used, changes it, and
  the plan journal's cached ratio fits must then be keyed on the gains (the lane says so).
- **Rule 51.** The block sums are one pass over member 1, a frame the decoder already holds, on the decoder
  threads: no serial per-frame work on the device's feeding thread, provided the gains are complete before the fold
  starts. That holds for a finished capture if the member-1 pass (`member_plan`, the windows-first plan) runs before
  the fold (ARGUED from its comment, not traced). It does not hold for stacking during capture: there the gauge must
  be causal (the first plane), or a plane folded before a later step is known keeps the wrong gain. The proposal's
  gauge at the alignment reference conflicts with live stacking.

## g. Rule 57: the pairs in `crops/n11`

Viewed at native scale with the lane's transforms (one per file; ARGUED by eye):

- **HDR, T1 (the owner's display: nits / 203, sRGB).** Windows 1 and 2: the eye is near black; I see no difference
  between today and the matched arm in the eye's edge band.
- **HDR, T2 (+4 stops).** The grey-blue haze along the eye's edge, 16 to 48 px from the pronotum, is visibly
  lighter in today's panel than in the matched one in both windows; the haze is weaker, not gone. Granules and
  scales are unchanged; the bright side matches.
- **Web size, T1 and T4 (+2 stops)** (this review's crops, `qf-lampsteps/crops/n11-web-t1/`, the lane's Web exports
  decoded by its `crops.py`): the whole step at 1:1, and the eye's edge at x2. I cannot tell today from the matched
  arm at either transform.
- **The measured size** (the lane's numbers on the same exports, HDR): the eye's excess at 16 px falls from 0.85 to
  0.31 nits on a level near 1.9 nits. That is a large relative change in a region shown at about code 25 of 255 at
  T1: visible on an HDR display side by side in a dark room at best, not at the Web size.

**For the owner (prepared, not sent):** `n11-HDR-1-eye-strongest-T2-462-4000-320-T2z2.png` and
`n11-HDR-2-eye-second-T2-463-4132-320-T2z2.png` from the lane (labelled as brightened 4 stops: they show what changed
and where), with this review's `n11-Web-0-step-overview-80-991-320-T1z1.png` (the same place at the owner's Web size
and display, where the change does not show). Captions in `qf-lampsteps/crops/n11-web-t1/captions.txt`.

## h. Value

- **Which captures gain (MEASURED by the proposal's own estimator, section d).** Only those with a failing or
  switching lamp: night 11 (largest member-1 step 9.48 %), the 12-06 ladder (11.32 %), rig sessions 1 and 2. None is
  published. The five published captures stay at gains of 1. The lamp was unsteady on night 11 and stopped
  giving light on 2026-12-20; its bulb was reported failed, and its replacement is not confirmed.
- **What the correction would buy on night 11 (MEASURED, ARGUED for visibility).** The eye's veil at 16 to 48 px
  falls by 66 to 85 % in the lift; in the finished files that is invisible at Web size and faint in HDR (g).
- **What the warning buys (ARGUED).** Night 11's light fell in ten steps over about ten minutes before the bulb
  failed. A live line during capture ("the light dropped 10 % between planes 23 and 24") would have let the owner
  stop and re-shoot with a sound lamp, which no correction equals: a re-shoot also restores the shot noise of the
  lost light and the colour. It costs no shutter and reads frames the desktop already decodes. It is worth more than
  the correction, and it carries none of the correction's risks (noise model, clip tests, colour, the band's
  discontinuity, live gauge).

## Not checked

- No arm equalised on member 1 (no copy made for it; section b argues it is not needed for the eye's edge).
- The placebos' exports: no HDR or Web export of the uniform or noise-matched arms was made; the gate is read on
  masters only.
- The five published captures were not rendered with any gain; their "gains of 1" is the estimator's output, and
  byte identity depends on the build.
- Every clip test's input (gained or raw) was not traced; nor whether `member_plan` runs before the fold.
- The estimator's cost (no timings: rule 51 and the owner's use of the machine).
- The cause of the weave measure's attenuation was argued from the master comparison (a plane-wide colour change
  under `remosaic`), not traced in the code.
- Session 2's and the ladder's highlight rungs, and any capture with a dark ground and no light over 300 DN.
