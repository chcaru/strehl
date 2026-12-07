# Drift lane, night of 2026-12-07: A25 and A26 as a placement prior

The drift lane of [the night's build](README.md): survey 2's A25 (a warm-up law as the translation
prior) and A26 (scale drift in time read as focus creep), `docs/proposals/2026-12-improvement-opportunities-2.md`
sections 3.1 and 8.6. The question was whether per-frame placement gets better when the solve knows
when each frame was taken, where image evidence is weak, and never worse where it is strong.

**Verdict: nothing to gain in per-frame placement on the four stacks on disk, so nothing was built
and no default moved.** With the evidence they have, the time law changes no frame's held-out census
beyond its noise and moves the whole-stack census by 0.0002 px at most. It acts only on frames taken
out of time order (retakes), and only where those frames are weak. There it helped on one stack (the
butterfly: featureless retakes 0.108 -> 0.085 px mean at the corner) and hurt on the other (the
green scarab: 0.045 -> 0.061 px, worse on 6 of 8). A frame with no tiles also cannot be checked by the
census, so no guard could tell the two cases apart at render time. No switch, no byte-freeze row,
no `check-defaults.py` row. Scripts and full outputs are in [drift/](drift/).

## Where placement is solved, and where time could enter

The default placement is the in-focus solve (`crates/strehl-cli/src/align-infocus.rs`, GA, default
since 2026-12-04). It measures each plane's member 1 at half resolution ("plane px" = 2 photosites).
Weighted Lucas-Kanade tiles on spans 1 to 32 feed one information-weighted least squares for
per-plane log scale and translation (rotation held at zero), with a variance inflation `kappa`,
Huber IRLS and **second-difference priors in commanded focus position**: 0.03 px per median step
squared on translation, 3e-7 on scale. The scale is then replaced by a Chebyshev cubic in position
when the held-out census allows; it did on all four stacks. The census fits even tiles, scores odd
tiles along each tile's best direction at spans 1, 2, 4 and 8, and picks between this map and the
ordinary ladder map. Capture time enters nowhere. Highlight companions are placed by
`highlight-fusion.rs`: their plane's placement plus a measured member-1 shift, or zero when the
shift fails its tests (56 of 182 planes on the green scarab, `specular-subject-impl-2026-12-04/results/gh1-shift-sizes.txt`).

In a monotone sweep at a steady cadence, time is a smooth function of focus position. Any smooth
law in time then lies inside what the position prior already allows: the cold-start walk's
curvature is about 0.005 px per step squared at a 13 s cadence, against the prior's 0.03. The
law therefore carries new information only where time and position disagree:

- **Retakes.** The render reads a plane's last complete group, which error correction takes 10 to
  58 s late.
- **The cadence step** that a retake leaves in every later plane.
- **The alternating 2 to 4 s** of highlight groups taken every second plane.
- **Highlight companions of a retaken plane,** taken 16 to 48 s before their base group.

## The stacks' clocks (MEASURED, `drift/timeline.py`, read-only)

| Stack | Planes | Minutes | Cadence | Camera power at start | Retakes: lag behind neighbours, s | Tiles per plane, min / median |
| --- | --- | --- | --- | --- | --- | --- |
| green scarab `stack-1796268703331-23913` | 182 | 49.0 | 17.4 s | not recorded (before C15) | 15: +36.0, 19: +36.3, 39: +36.5, 72: +10.4, 89: +36.2, 116: +10.6, 134: +10.3, 139: +36.1 | 27 / 266 |
| green-and-gold `stack-1796516720085-650` | 135 | 16.4 | 9.3 s | not recorded | none | 49 / 468 |
| ladder scarab `stack-1796555766941-2293` | 135 | 20.5 | 13.0 s | on 7.9 h (lower bound) | none | 52 / 477 |
| butterfly `stack-1796590004308-2293` | 99 | 16.5 | 13.4 s | on 18.1 min (known) | 0: -27.6, 1: +22.2, 58: +40.0, 60: +44.1, 63: +57.5 | 59 / 691 |

No plane of any stack rests on the prior alone. Every plane has at least 27 kept tiles.

## The instrument (VERIFIED)

`drift/tsolve.py` re-implements `solve_track` in numpy: the same whitening, `kappa`, Huber, priors
and track or Chebyshev models. It adds an optional time law. Fed the Rust report's own kept tiles
(`STREHL_ALIGN_INFOCUS_REPORT`, run by `drift/solve_report.py`, which stops after the solve), it
reproduces the Rust final track to 7.1e-6 px and 6.8e-10 in scale on all four stacks. Its census
uses numpy's `closest_observation` quantile, which is within 0.002 px of the Rust printout. Both
arms are scored by the same function.

Two forms of the law were tried, each with a prior on its shape and its parameters fitted per stack
(the shape is held, the numbers are not baked):

- **Full form.** `b_k = s_k + w(t_k)` with `w(t) = A exp(-t/tau) + v t` (A and v per axis), and the
  second-difference prior on `s`, not on `b`. tau = 5.75 min is the form (section 3.1: 5.5 and 6).
  The ridge on A is 3.65 px (7.3 photosites) times exp(-on/tau) when the power age is known; the
  ridge on v is 0.1 px/min.
- **Delta form.** Only the part of time that position does not explain: `b_k = s_k + rate(t_k) (t_k - t_hat_k)`,
  with `rate(t) = v + E exp(-(on + t)/tau)`. Here `t_hat` is a robust local line through the
  neighbours' times, so regular frames carry nothing. The ridges are 0.25 px/min on v and 3.65/tau
  on E.

## What was measured

Command: `python drift/analyse.py <tag> <capture> --withhold [--form=delta] [--plant-cold] [--scale-check]`.
The outputs are in `drift/results/`. Unless stated otherwise, the numbers are plane px.

**1. Full evidence: the law changes nothing that the census can see (MEASURED).**

| Stack | Census score, today | Full form | Delta form | Largest frame move | Frames worse beyond their SE |
| --- | --- | --- | --- | --- | --- |
| green scarab | 0.5229 | 0.5227 | 0.5228 | 0.081 (frame 15, a retake) | none |
| green-and-gold | 0.4013 | 0.4014 | 0.4015 | 0.010 | none |
| ladder scarab | 0.4139 | 0.4138 | 0.4138 | 0.002 | none |
| butterfly | 0.3209 | 0.3211 | 0.3210 | 0.019 | none |

The held-out medians on the out-of-order frames and their neighbours move by less than their
standard errors in both directions (`out-of-order frames` lines in the results).

**2. Do the retakes carry a time signal? (MEASURED, DERIVED rate)** This measures each frame's
departure from a cubic through its four neighbours in position, in the full-evidence track. On the
green scarab, retakes depart by an rms of 0.027 / 0.038 px (x / y) against 0.028 / 0.049 for
regular frames. The walk rate read from the retakes is x -0.028 +- 0.020 and y +0.033 +- 0.036
px/min, which is zero. On the butterfly, the three interior retakes depart 0.122 / 0.061 against
0.047 / 0.062. The rate is x -0.137 +- 0.034 px/min (4 sigma) and y +0.038 +- 0.045. That rate is
along x, three times section 3.1's warm-camera rate at 18 to 35 minutes (about 0.04 plane px/min,
vertical), and in the other axis. It is UNVERIFIED that this is the camera at all. The subject or
the stage settling would read the same. The rig lane's arms on the same unmoved butterfly can tell
them apart.

**3. Featureless frames: the case the law is for (MEASURED, a synthetic withholding).** Each retake
and eight random regular frames in turn had every tile that touches it removed. The withheld frame
was then solved by today's prior and by the law. The error is measured against the frame's
full-evidence placement, as displacement at the plane corner. Means:

| Stack, form | Retakes: today -> law (better / worse by > 0.005) | Regular frames: today -> law |
| --- | --- | --- |
| green scarab, full | 0.045 -> 0.063 (1 / 6) | 0.113 -> 0.113 |
| green scarab, delta | 0.045 -> 0.061 (0 / 6) | 0.113 -> 0.114 |
| butterfly, full | 0.108 -> 0.102 (3 / 2) | 0.105 -> 0.100 |
| butterfly, delta | 0.108 -> 0.085 (3 / 1) | 0.105 -> 0.100 |
| green-and-gold, delta | no retakes | 0.043 -> 0.048 (3 / 4) |
| ladder scarab, delta | no retakes | 0.027 -> 0.026 (0 / 0) |

On the green-and-gold, the law fitted a rate of about 0.2 px/min to the alternating 2.3 s cadence
of its highlight groups. A thermal walk cannot alternate, so this is a spurious rate, and its
effect is the noise in the last row but one.

**4. The failing input: a cold camera planted (MEASURED on a plant).** The section 3.1 walk was
planted into the tiles' measured shifts as if the camera had been switched on at the journal's
start: `-3.65 i (1 - exp(-t/5.75 min))` px, up to 0.63 px/min. The truth is then exact:
unplanted full evidence plus the plant.

- **Butterfly.** Today's prior misplaces featureless retakes by 0.262, 0.138, 0.172, 0.194 and
  0.078 px (frames 0, 1, 58, 60, 63). The delta law gives 0.219, 0.081, 0.093, 0.099 and 0.107:
  better on 4 of 5.
- **Green scarab.** The weak retakes (15 and 19, with 31 and 24 tiles) read today 0.073 and
  0.070, and the law 0.124 and 0.091. That is worse, as were frames 39 and 89.
- **Full evidence.** The butterfly's retakes (about 350 tiles each) follow the plant to 0.005 px
  without any law. The green scarab's weak retakes keep about half the planted jump (0.08 of
  0.17 px), because there the position prior outweighs about 30 tiles, and neither law recovers it.

**5. Why the full form misleads (MEASURED; the cause ARGUED).** On the green scarab, the full form
fitted A = -4.06 px vertically with no plant, while the retakes depart from their neighbours by
only 0.03 to 0.07 px. The amplitude came from curvature of the track in position that the law could absorb, because in a monotone sweep
a smooth law in time and the lens's own position-dependent motion are the same column (A3). With
the cold walk planted, the fitted A moved by 3.61 px (to -0.45), about the plant's 3.65 px: the law
takes the plant on top of a lens curvature it had already absorbed. Section 3.1
measured the walk on twin frames at one focus position. A stack cannot separate it from breathing
without out-of-order frames, a closing group or sentinels.

**6. A26, scale (DERIVED; MEASURED bound).** At 4.6 to 6 ppm/min, a 36 s retake is about 3 ppm
off. At the plane corner (about 2860 px from the centre) that is 0.009 px, far under the census's
0.1 to 0.2 px medians. The per-plane scale track departs from its neighbours by 0.00 to 0.02 ppm
at the retakes. The scale prior (3e-7 per step squared) is too stiff to show it. The data could not
resolve it either (ARGUED: about 300 tiles across the field, at 0.1 px each, give roughly 4 ppm per
frame). The value of
A26 is E8's plane positions and a continued or multi-pass capture, not placement.

**7. Highlight companions (DERIVED, not built).** A companion is taken 4 to 8 s after its base
group. At the butterfly's measured 0.137 px/min that is 0.01 to 0.02 plane px. The cold-start worst
case is 0.63 px/min x 0.073 min = 0.05 plane px (0.09 photosites), inside the "about 0.1
photosite" that the zero-shift fallback assumes. Only a retaken plane's companion is far in time
(40 to 48 s on butterfly planes 58 and 60), and there a fast walk would move it 0.1 plane px. That
is two planes in four stacks.

## What would change this

- **A cold start.** It costs at most about 0.1 to 0.26 px on featureless or weak retakes (item 4),
  and nothing on frames with evidence. The capture lane's warm-up clock and rule (C15's power age,
  shown in Capture) remove the cause for every frame, including those the census cannot see. That
  is the better remedy. The rig lane's IDLE and CAPTURING arms measure whether merely being on
  warms the camera.
- **Out-of-order frames by design.** Sentinel planes, a closing group (A3) and superseded retake
  groups (A2) would give the solve time-separable evidence. A law fitted only to them, with the
  census able to score the frames it moves, is the form to try if a capture is ever run cold. The
  green scarab shows that eight retakes of 24 to 330 tiles are not enough to fit even a rate.

## Rig results: the IDLE arm (read 03:52 from `C:\strehl-scratch\night\shared\rig-results.json`)

The rig lane's IDLE arm ran on the unmoved butterfly: camera plugged in from cold, connected, live
view at about 6 fps, nothing captured but the probes, 40 minutes. Its fits (MEASURED by the rig
lane; full-frame photosites, t in minutes since the plug went on):

- **The fast walk.** ty = -4.97 + 8.33 exp(-t / 1.96), residual 0.28. Merely being on walks the
  picture as far as capturing does (section 3.1: about 7 photosites), and faster (tau 2 min
  against 5.5 to 6). By 7 minutes it is over: -5.09, -5.15, -5.15 at 7, 10 and 13 minutes, then a
  creep back of about 1 photosite over the next 27 minutes.
- **The slow drift across.** tx = -2.78 + 2.71 exp(-t / 26), residual 0.13.
- **Scale and focus.** Scale is about 2.4 ppm/min. Focus creeps 0.35 units/min (from the probes),
  and the sweeps read 9.1 +- 0.8 units at 22 minutes and 14.4 +- 1.2 at 40.

**What this does to the result above (DERIVED from those fits).** After 10 minutes on, the two walk
terms together move under 0.08 photosites/min (0.04 plane px/min), falling to about 0.03 plane
px/min by 30 minutes. At those rates:

- a 36 s retake is under 0.025 plane px off its neighbours;
- a highlight companion 4 to 8 s from its base group is about 0.005 plane px off at most;
- the 1.4 ppm of scale over a 36 s retake is 0.004 px at the plane corner.

A warm-up of about ten minutes with the camera merely on is therefore enough to remove the walk the
law would model. The verdict stands: the time law has nothing left to place in a warm capture, and
the warm-up is the remedy for a cold one.

The butterfly's own retakes read x -0.137 +- 0.034 plane px/min at 18 to 35 minutes (item 2),
which is 5 to 10 times the idle law's 0.01 to 0.03 there. Either capturing heats the camera more
than idling does, which the rig lane's CAPTURING arm measures, or the subject or stage settled
(UNVERIFIED either way). Neither reading changes the placement verdict: at that rate the
law helped the butterfly's featureless retakes by 0.02 px on average, and it cannot be checked
on frames that have no tiles.
