# Review of lane gate-windows (windows-first offsets for the default four-shot gate)

Reviewer: independent; I reviewed P4's prototype and exact assembly, not this lane. Branch `impl/gate-windows`, head
7cac02e59; my worktree `C:\strehl-scratch\impl\wt\review-gate` (branch `impl/review-gate`). Brief:
`briefs/gate-windows.md`; record: `gate-windows.md`. I changed no code.

Every render used the lane's own binary, read only:
`C:\strehl-scratch\impl\wt\gate-windows\target\release\strehl.exe`, SHA-256 `f7ad3ababda211f3...`, the record's
round-2 build; `strehl 0.1.0-alpha.6 (925a1d3ced1f-dirty)`. Renders went through the GPU queue (tickets
`...-review-gate.txt`) with the lane's `render.py` pointed at my scratch, each with a fresh private cache, exit 0.
The product pair had to be rendered twice, because a duplicated queue instance overwrote the first logs; same
bytes (`renders.txt`).

Every master the lane cites that I re-rendered came out with the same bytes:
- B5 and B6, isolated (restoration and refinement off) and end to end, both arms;
- the product stack, both arms;
- the butterfly and the ladder, today's arm.

Scripts and outputs are in `reviews/gate-windows/`. Scratch `C:\strehl-scratch\impl\review-gate\` is deleted at
the end.

## Verdict: REWORK of the two downstream fixes; the gate change itself is sound

1. **The gate** (`STREHL_PIXEL_SHIFT_OFFSETS=windows-first`): ACCEPT.
   - Its counts reproduce.
   - The groups it newly assembles look right at native pixels: no doubled edges, no colour error.
   - With the restoration and the refinement out of the way it halves the noise on 1 s stacks and keeps more
     detail that repeats between captures (question 1).
2. **Fix 1, the refinement's member-1 preview: REWORK.** Its fit is tighter on its own preview, but in the
   finished master it leaves more lateral colour than today on every stack I measured: red 63-74 ppm further
   from zero on B5, the butterfly and the ladder; blue +14 to +48 ppm. On the product stack, where the lane says
   today's fit failed, today's master has the smallest residual of all (question 3).
3. **Fix 2, the restoration on B5: REWORK.** It rests on restore-bright's first replan rule, which is being
   withdrawn. As it would ship today, windows-first loses the restoration on **both** 1 s stacks (B5 and B6:
   7 tiles of 8), not only on B5. The finished picture is then quieter but visibly softer than today: detail
   amplitude 0.93 / 0.84 / 0.83 / 0.69 of today's (question 7).

**Default after a timing? Not yet.** Two things must come first:
- the refinement must measure the kind of plane the master is made of;
- the restoration's go/no-go must stop depending on the assembly.

With both done, the gate is a strong default for 1 s stacks.

## Defects, in order of weight

| # | Defect | Case | Evidence |
| --- | --- | --- | --- |
| 1 | The member-1 preview measures one-shot planes, but under windows-first the master is mostly assembled planes, whose red sits about 70 ppm differently with the same profile. The fix therefore under-corrects the master. | Butterfly: only one group changes fate, yet its master changes by 5.4 % rms/level (median tile), and red residual goes from -9 to -74 ppm. Ladder: -126 to -189. B5: -33 to -107. | `lateral-masters.txt`: master-level estimator, control +300 ppm read at gain 1.00 (A) and 0.85 (B) |
| 2 | Fix 2 depends on the withdrawn replan, and B6 is lost too | B5 and B6 under windows-first, as shipped today: 7 tiles, NOT APPLIED | `renders.txt`, the logs of `B5-B-ship` and `B6-B-ship` |
| 3 | The record's claim that "today's product correction rests on a failure" is not borne out in the master | Product: today's master residual red -0.8, blue +7.8 ppm; the fixed arm +9.6, +37.9 | `lateral-masters.txt` |
| 4 | The planted refinement test's "gain of a half" is a property of the plant (resampling red's sparse lattice on aliased previews), not shown to be the fit's | The same kind of plant on the finished master reads 1.00 (A) and 0.85 (B) | `lateral_master.py` control |
| 5 | The record attributes the coarse-ring loss to the target; that is half the cause | See question 4 | `rep-s70.txt` |

## Questions

### 1. Is the gain real signal?

The lane's replicate reproduced from my own renders to the last digit (`rep-iso.txt`). B5 and B6 are two captures
of one plan; lit-texture tiles; B over A; rings 0.05-0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.50 cycles/px:

| Case | Noise power | Detail amplitude sqrt(C_B / C_A) | Detail over noise |
| --- | --- | --- | --- |
| Restoration and refinement off, both arms | 0.535 / 0.523 / 0.484 / 0.535 | 1.019 / 1.042 / 1.085 / 1.138 | 1.98 / 2.01 / 2.33 / 1.85 |
| Restored in both: the lane's end-to-end arms (B restored only through the withdrawn replan) | 0.503 / 0.497 / 0.415 / 0.475 | 0.976 / 0.983 / 1.021 / 1.084 | 1.97 / 2.06 / 2.10 / 1.83 |
| As above, A's B5 at B's restoration target (0.70 px) | 0.492 / 0.424 / 0.349 / 0.474 | 0.985 / 1.004 / 1.064 / 1.141 | 2.01 / 2.37 / 2.72 / 2.19 |
| **As it would ship today** (A restored, B not) | 0.456 / 0.369 / 0.261 / 0.370 | **0.931 / 0.838 / 0.825 / 0.693** | 1.96 / 2.16 / 2.64 / 1.74 |

- **The flat-ROI control is read first.** Smooth tiles: noise 0.445-0.679 in every case; detail amplitude 1.005
  and 0.959 where any shared detail exists.
- **The instrument's controls.** White noise added to one capture reads as predicted and leaves the cross power
  at 1.00. A [1 2 1] blur reads 0.862 / 0.469 / 0.183 / 0.033 against its squared transfer 0.783 / 0.424 / 0.135
  / 0.013. So the instrument compresses a softening towards 1: a loss of detail in B would be under-read.
- **"Detail over noise" is one quantity**, the ratio of the arms' per-tile C/N. It does not change under any
  filter common to signal and noise, so it is a signal-to-noise ratio at matched transfer. It is not two fooled
  numbers. It can be fooled in two directions:
  - C counts anything the pipeline makes the same way twice, such as a demosaic's borrowing of green into red.
    That favours A.
  - N counts what differs between the captures. The captures register to each other at 0.38-0.39 px rms in both
    arms, so that term is about equal.
- **The finest ring** has almost no shared detail in A (C/N 0.09 to 0.15). Its amplitude ratio (1.08 to 1.14) is
  a ratio of small numbers. I would not quote it as "fine detail +8 %".
- **Within-capture independent halves** were not built: the stack exposes no such halves. The two-capture replicate
  is the stronger form, with independent noise and independent sampling phase.

So with restoration off, or with both arms restored at one target, B halves the noise and keeps as much detail that
repeats, or more. MEASURED. As shipped today, B is quieter and softer, because it is not restored.

### 2. The groups that change fate, at native pixels

One-group renders (`STREHL_FRAME_PARITY=k-k`, restoration and refinement off), A against B, three places each
(the most detailed windows on the mean of both, chosen before looking), native 384 px, one display transform:

| Frame | Today | Windows-first | What is seen | Red against green at the three places, A / B (px) |
| --- | --- | --- | --- | --- |
| 23 (worst residual, 0.031) | rebuilt | assembled | the same scale rows; B slightly cleaner; no doubled edge or fringe | (0.06, -0.26) / (0, 0); (0.06, -0.08) / (0, 0.20); (0.14, -0.02) / (0.06, 0.14) |
| 16 (0.030; one shot today) | one shot | assembled | A grainy, B smooth; no doubling | A red 0.36-0.46 px off in y; B 0.00-0.18 |
| 12 (a member near half a photosite; assembled at about 0.45 with first-order compensation) | one shot (the witness's slip) | assembled | no visible error | A 0.08-0.28; B 0.00-0.10 |

`crops/f23-0.png`, `f16-2.png`, `f12-0.png`. Assembling these groups is right. The risk the lane names for groups
near half a photosite (first-order compensation at a residual of about 0.45, a known approximation) shows nothing
at native pixels on frame 12. The record's own measure against N11 reads 0.93 to 1.04. ARGUED small.

### 3. The refinement fix: right, or only tighter?

The independent reference is the **lateral colour left in the finished master**. Per 256 px tile, red's and blue's
Sobel-magnitude shift against green's; one radial scale and a translation over the frame (`lateral_master.py`).
Control: red magnified by a known +300 ppm in the master reads +299 on today's B5, +298 on the product and +253 on
windows-first's B5 (gain 0.85 on assembled content). I report ppm; 100 ppm is 0.25 px at 2500 px from the centre.

| Stack | Fit applied, A -> B (ppm, its own preview) | Residual red, A -> B | Residual blue, A -> B |
| --- | --- | --- | --- |
| B5, restoration and refinement off | - | +2 -> -73 | -34 -> -21 |
| B5 | +429 -> +453 | -33 -> -107 | +45 -> +93 |
| B6 | | -31 -> -88 | +40 -> +94 |
| Butterfly | +307 -> +365 | -9 -> -74 | +26 -> +40 |
| Ladder | +316 -> +375 | -126 -> -189 | -45 -> -39 |
| Product | +113 (scattered) -> +451 | -0.8 -> +9.6 | +7.8 -> +37.9 |

Reading:
- **With the profile alone, one-shot planes are right and assembled planes are not.** B5 isolated: A (mostly one
  shot) reads +2 ppm, B (mostly assembled) -73. The profile was measured on single shots.
- **A preview made of assembled planes corrects them.** On the butterfly, whose today's preview is mostly
  assembled, the master reads -9.
- **A member-1 preview does not.** It is a fit for one-shot planes, applied to a master of assembled planes. Wherever
  B's master is mostly assembled it lands 63-74 ppm further out in red: butterfly -74, ladder -189, B5 -107.
- On the butterfly and the ladder the master moves one-for-one with the applied fit (+58 and +59 ppm of fit give -65
  and -63 in the master). On the product it does not (+338 of fit, +10 in the master). That part is unexplained,
  and it is the refinement owner's to run down.

So the fix is tighter but not right for the planes it corrects. Today's product master, built on the "failed" fit,
has the least lateral colour of any stack measured.

The "recovers half a planted shift" remark means this for today's default and for this arm: it does not show that
either correction is half of what it should be. The lane's plant resamples red's sparse sites on an aliased
preview, which is not a pure translation of the scene. The same plant applied to the finished master is recovered
at gain 1.0. What matters is the master's residual above.

The cure is to measure the refinement on the kind of plane the master is made of: robustly on assembled previews.
The lane showed the plain assembled preview scatters (red from one member, green from two), so the fit needs a
measure that tolerates that. A member-1 preview is not the cure. Also worth running down for the engine's owner:
why assembled planes sit about 70 ppm differently from single shots under the same profile.

Visible? At the subject's most detailed places on the butterfly, no (`crops/bfly-0.png`). At 0.2-0.5 px toward the
frame's edges it can fringe on hard edges. Not inspected there.

### 4. The coarse-detail loss of about 2 %

Restored in both, A over B in the first two rings: 0.976 and 0.983. With A's B5 restored to B's 0.70 px target
(`STREHL_OPTICAL_RESTORE_SIGMA=0.70`) they read 0.985 and 1.004. The target explains the second ring and about 40 %
of the first.

The rest is the restoration's own measurement, made separately for each arm, the same mechanism as the p4b
review's finding B1:
- B6's B arm fits a sharper system (green cutoff 0.516 against A's 0.480), so it designs less lift at coarse
  scales: signal amplitude at 0.1-0.2 cycles/px x1.12 against x1.23;
- its noise gate opens less (mean weight 0.016 against 0.018).

With the restoration off the first ring is +1.9 %. So the gate causes no coarse loss. MEASURED (the target);
DERIVED from the logs (the rest).

### 5. Stacks where nothing should change

| Stack | Fates | Masters differ (rms of B - A over level, median / max tile) | Visible |
| --- | --- | --- | --- |
| Butterfly | 1 group changes | 5.4 % / 23 % (the darkest tiles, a 0.2 px luma shift) | not at the subject's detailed places (`crops/bfly-0.png`) |
| Ladder | 2 change | 1.7 % / 12 % | not inspected beyond the numbers |

Almost all of this change is the refinement's (defect 1), not the gate's.

### 6. The planted control's looser case

"No rule" is right for the picture. The move changes member 3's samples in the ninth by 0.27-0.28 sigma, where
there is no detail to double, and p4b's guard judges and passes it. What the case shows is that windows-first no
longer checks the whole frame's consistency. A cheap, non-gating answer: record the windows' disagreement with the
whole-frame fit in the group report, so a wrong member or swapped frame would be visible. It should not be a
fallback.

### 7. Restore-bright's replan, and the honest end-to-end cases

Fix 2 depends on exactly the part that is changing: the tile-count floor of the first replan.

| Case | B5 and B6 | Result (table above) |
| --- | --- | --- |
| Restoration off in both | true with `STREHL_OPTICAL_RESTORE=off`, or under restore-bright round 2 if the replan is on (both arms' masses 11.1-11.4 are under 12, so both refused) | noise 0.48-0.54, detail +2 to +14 % |
| Restored in both | true only with the withdrawn replan, or by a fixed target given to both | noise 0.42-0.50, detail 0.98-1.08 (0.99-1.14 at a common target) |
| As it would ship today | A restored at 8 tiles, B refused at 7, on **B5 and B6** | noise 0.26-0.46, **detail 0.93 / 0.84 / 0.83 / 0.69**: B visibly softer (`crops/b5-ship-0.png`: A's bead rims crisper, B smoother) |

**Can windows-first be the default while a one-cell difference decides the restoration?** No. The assembly changes
the depth map's confidence at the margin (the 63-of-128 cell, and B6's eighth tile), and that flips the restoration
on or off for the whole master.

The smallest sound cure is to take the restoration's plan, and its system fit, from data the gate does not change:
- plan the in-focus tiles from a depth map measured on member-1 planes, or on the preview the refinement already
  folds;
- fit the cutoff there too.

The gate then changes the planes but not whether or how hard they are restored. Moving the threshold is not a cure;
restore-bright's confident-mass rule only moves where the cliff is. I did not check the masses 11.1-11.4 and 11.22
or the thinning curve: no time, and they need restore-bright's build.

### 8. The pictures

Same places, native pixels, one transform, A = witness and B = windows-first: VERIFIED. Rendering the lane's
place-1 (iso and end to end) and place-4 from my masters with its transform matches its PNGs pixel for pixel,
except the drawn letters (rows 14-42, columns 9-34). The owner's end-to-end set shows B restored through the
withdrawn replan, which is not what would ship. An as-shipped pair is `crops/b5-ship-0.png`.

## Evidence labels

| Claim | Label |
| --- | --- |
| Counts and fates; off identical | VERIFIED (bytes) |
| Noise halved, detail kept, on 1 s stacks (restoration off or matched) | VERIFIED (replicate reproduced; matched-target run added) |
| Groups that change fate are assembled correctly | VERIFIED at native pixels on three frames |
| Refinement fix better than today | REFUTED at the master: more residual lateral colour on four stacks |
| B5 restored again by the replan | VERIFIED under a rule being withdrawn; as shipped, B5 **and B6** go unrestored |
| Coarse loss from the target | half; the rest is the restoration's per-arm fit (DERIVED) |
| Looser planted case harmless | VERIFIED as argued by the lane (0.28 sigma, the guard passes) |
| Pictures as stated | VERIFIED pixel for pixel |

Not done: within-capture independent halves; the masses and the thinning curve; why assembled planes sit about 70
ppm differently in red under the profile; edge-of-frame fringe inspection.

## Second pass (lane head ed89edf5c, round 3)

My renders used the lane's final binary, read only: `C:\strehl-scratch\impl\wt\gate-windows\target\release\strehl.exe`,
SHA-256 `a678ae0fb2bb31ad...` (the record's `strehl-r3d`). Scratch was `C:\strehl-scratch\impl\review-gate3\`; masters
were deleted after measuring and the scratch at the end. Outputs are in `reviews/gate-windows/round3/`. Six renders
(B5, B6 and case g, today and windows-first, plan log on, windows-first with the preview dump), every one
byte-identical to the lane's: `5b975253`, `5464cba4`, `4fda7045`, `6d714b46`, `327e359d`, `433ac528`.

### Verdict: ACCEPT. Windows-first can be the default after a rule 51 timing, with one change first

**The one change:** the windows-first render now runs today's whole path (gate, refinement preview, fold, depth,
near-clip test) as a planning pass before its own render, only to borrow today's restoration plan. That is a
second full render for every stack, not irreducible work (rule 51). Before default, the plan must come from data
the gate does not move and that the one render already has; the depth census of member-1 planes is one candidate.
Failing that, the owner has to accept the doubled cost explicitly after the timing.

Everything else now holds.

### Claim 1: right, and what follows from it

Right. The lane's probe (assembled and own-site red -384 to -498 ppm, Malvar single shot -15 to -22) agrees with:
- my round-1 measurement on single exposures (`lateral.py`, own sites, no demosaic): red -711 to -748 ppm, blue
  +217 to +233, control G1 against G2 -3 ppm. That method reads hue-biased edges, so its magnitude runs high, but
  it confirms several hundred ppm;
- the shipped profile, which was measured on neutral targets: red -464.6, blue +205.6.

It follows that **today's refinement has been measuring the profile against Malvar planes**. A single shot's red
already follows green through the demosaic, so the profile's correction shows up as a residual of +449 ppm
(465 less 16), which matches today's readings of +429 to +453 on one-shot previews. Adding it back cancels most of
the profile: the net applied red correction on B5 and g today is about -36 ppm.
- That is harmless for today's Malvar planes, which show no fringe because they borrow green's detail.
- It leaves the few truly assembled planes in such stacks nearly uncorrected: about -390 ppm, roughly 1 px at
  mid-field. DERIVED; not inspected.

Under windows-first the preview measures assembled planes, which carry the lens's real displacement. So the
refinement now corrects what it should.

**The right zero.** Camera colour, where the correction acts and where aligned channels mean no fringe.
- The output-colour reading I used in round 2 is not a clean measure of the correction. The matrix mixes channels,
  and the master's red is not the fold's red alone: colour carry, glints and the restoration's chroma filter act on
  it. The lane's forced-refinement test moves output red by only 0.30 ppm per ppm of camera correction.
- My round-2 finding was real as a change in the master. As a lateral-colour regression it was measured in the
  wrong space, and I withdraw it in that form.
- Camera colour is also the less noisy space: per-tile rms 0.06-0.16 px against 0.16-0.51 in output colour.

### Claim 2, judged in pixels: an improvement on the 1 s stacks, a wash elsewhere

Residual misregistration against green, mid-field (2500 px from the centre) / frame corner (5711 px), today A ->
windows-first B. B5, B6 and g are my measurements; B7, the product, the butterfly and the ladder are the lane's
(their A arms equal my round-2 numbers).

| Stack | Camera colour, red | Camera colour, blue | Output colour, red | Output colour, blue |
| --- | --- | --- | --- | --- |
| B5 | 0.04/0.09 -> 0.01/0.03 | 0.04/0.10 -> 0.00/0.00 | 0.08/0.19 -> 0.13/0.30 | 0.11/0.25 -> 0.01/0.03 |
| B6 | 0.03/0.06 -> 0.01/0.03 | 0.05/0.10 -> 0.00/0.01 | 0.08/0.17 -> 0.05/0.12 | 0.10/0.23 -> 0.01/0.02 |
| g | 0.03/0.07 -> 0.00/0.01 | 0.03/0.07 -> 0.00/0.00 | 0.04/0.09 -> 0.13/0.31 | 0.07/0.17 -> 0.01/0.02 |
| B7 | 0.00/0.01 -> 0.02/0.04 | 0.02/0.05 -> 0.02/0.05 | 0.13/0.30 -> 0.10/0.24 | 0.05/0.11 -> 0.05/0.11 |
| Product | 0.02/0.04 -> 0.01/0.03 | 0.02/0.03 -> 0.01/0.03 | 0.00/0.00 -> 0.03/0.07 | 0.02/0.04 -> 0.02/0.04 |
| Butterfly | 0.01/0.03 -> 0.02/0.04 | 0.05/0.11 -> 0.06/0.13 | 0.02/0.05 -> 0.03/0.06 | 0.06/0.15 -> 0.08/0.17 |
| Ladder | 0.24/0.54 -> 0.21/0.48 | 0.10/0.24 -> 0.11/0.25 | 0.32/0.72 -> 0.28/0.64 | 0.11/0.26 -> 0.15/0.35 |

- In camera colour windows-first is better or equal everywhere, except B7 red (+0.03 px at the corner) and the
  butterfly (+0.01 to +0.02 px). Both are far below anything visible.
- In output colour the worst change is case g's red, +0.22 px at the corner and +0.09 px mid-field, with blue
  0.15 px better at the same place. That is a wash at worst, and not a regression I would block on.
- The ladder carries about 0.5 px of red at the corners in both arms: a pre-existing matter for the refinement's
  owner, not this lane's.

### Claim 3: confirmed by the tile lists

`plans.py` on my B5, B6 and g logs (`round3/plans.txt`): today's plan, the plan the windows-first planning pass
logs and the plan its restoration uses are the same tiles, frames and near-clip verdicts: 8, 8 and 13 tiles, all
restored. The equality holds by construction, because the pass is today's path; the check confirms the
restoration really uses it. B7 not restored in both arms, the product, butterfly and ladder: the lane's logs, not
re-run.

### Claim 4: confirmed (`round3/rep-r3.txt`)

On textured tiles, B over A, rings 0.05-0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.50 cycles/px:
- detail amplitude 1.020 / 1.059 / 1.124 (1.368 in the finest ring, which rests on C/N 0.15 in A and is not a
  claim);
- noise power 0.569 / 0.522 / 0.394 / 0.554;
- detail over noise, the matched-transfer measure, 1.84 / 2.07 / 2.70 / 2.11.

Smooth tiles (the flat-ROI control): 1.008 / 0.978. The controls hold: noise plant as predicted, cross power 1.000,
blur 0.856 / 0.467 / 0.180 against its squared transfer 0.783 / 0.424 / 0.135; the blur still reads high, so
losses would be under-read. The coarse loss is gone.

### The pictures: honest

`crops-r3/place-1-b5.png`, `place-2-b5.png` and `place-3-g.png`, rebuilt from my masters with the lane's transform
(A's green 99.5th percentile, sRGB curve, native 400 px), match the PNGs pixel for pixel outside the drawn letters
(rows 14-42, columns 9-34). Same places as stated, A = today on the left, B = windows-first on the right, both
restored as shipped.

### Still unproven

- The rule 51 timing.
- The camera matrix inverted from a least-squares fit per stack: rows plausible and the same within 0.02 across
  stacks, but not the engine's own matrix.
- Today's uncorrected assembled planes in one-shot-heavy stacks, about 1 px: derived, not inspected.

## Third pass (lane head 4390a91f4, round 5: the plan from member 1)

The binary was the lane's, read only: `C:\strehl-scratch\impl\wt\gate-windows\target\release\strehl.exe`, SHA-256
`a9383abcee054a43...`, the record's final build. Four renders: the green scarab and the butterfly, today and
round 5, plan log on. All four are byte-identical to the lane's: `7b7dcaf4`, `964ea7c6`, `3b5c42fe`, `128a5203`.
Masters were deleted after measuring. Outputs are in `reviews/gate-windows/round5/`.

### Verdict: yes, fit for the rule 51 timing as the candidate default, after one small fix

The fix: the member-1 upload copies the whole frame on the fold's thread (question 3). Everything below holds
without further change.

### 1. Is the member-1 plan sound?

**Gate-independent: VERIFIED by construction.** Member 1 is the same file and placement whatever the gate decides,
and green is untouched by the refinement. The lane's forced all-assembled and all-one-shot runs give the same seven
tiles. I did not re-run those.

**No worse a basis than today's mixed planes, with one caveat.** Member 1 is one Malvar shot. It is a little
noisier and a little less detailed than the fold's luma, so its confidence runs a few cells lower: B5's marginal
tile reads 122 against today's 128. That flips decisions only where today sits at zero margin.

The swapped tiles on the large stacks were measured on the finished masters (`round5/ring-*.txt`: ring power of
round 5 over today on the 60 most detailed and the 60 flattest tiles):

| Stack | Restoration's own system measurement, today -> round 5 | Detailed tiles, green power, rings 0.05-0.50 | Flat tiles, green | At native pixels |
| --- | --- | --- | --- | --- |
| Butterfly (69 tiles swapped) | cutoff 0.632 -> 0.620, lift x1.19-1.24 -> x1.19-1.24 | 1.002 / 1.002 / 1.002 / 1.001 | 1.01 / 1.01 / 0.99 / 0.99 | identical (`round5/crops-bf-0.png`) |
| Scarab (sigma 0.70 -> 0.53) | system MTF at 0.2 0.32 -> 0.68 (blend transfer 0.50 -> 1.09); lift x1.79 / 1.74 / 1.42 -> x1.10 / 1.19 / 1.26 | 0.901 / 0.965 / 0.987 / 0.996 | 0.89 / 0.94 / 0.98 / 0.99 | near identical; round 5 marginally softer in the coarse band (`round5/crops-sc-0.png`) |

- **The scarab's smaller target is not a stronger restoration.** With 21 usable tiles instead of 37, the
  restoration measures the system as twice as sharp at 0.2 cycles/px, so it lifts less. The finished master loses
  about 5 % of coarse-band amplitude and as much noise. To the eye it is a wash.
- **Fragility of the restoration.** On this glossy, near-clipped subject (163 to 179 of 200 tiles refused), the
  restoration's system fit moves by a factor of two with the tile choice. That is the restoration's fragility, not
  the plan's, and the same tile sensitivity exists in today's arm.
- **Not re-measured here:** the ladder (sigma 0.59 -> 0.55) and the product (four verdicts).

### 2. B5 and B6: is "not restored" honest?

Yes, it is the more honest decision. Today restores them on the least evidence its own rule allows:
- 8 usable tiles, the eighth at exactly 128 of 256 confident cells;
- on B5, a system fit from those 8 tiles (green cutoff 0.572) that disagrees with the 33-tile fit of round 2 (0.488);
- restore-bright's evidence measure: 11.1-11.4 against 12.

A real lift is lost all the same. Round 3 restored them at +2 / +6 / +12 % detail amplitude over today, and round 5
reads 0.93 / 0.84 / 0.83. That is visibly softer at native pixels, but quieter.

**I would ship round 5** for such a stack: one render, an honest and assembly-independent decision. Round 3 bought
its restoration with today's coin-flip plan and a second render. The way to restore such stacks honestly is the
restoration's own item, not P4's: when a stack cannot measure its system, use the stored per-gear fit. That store
exists, but is consulted only when a fit fails, not when tiles are short.

### 3. The one device submission per frame and rule 51

- **The device work.** Malvar, four site gathers, luma, tile maxima, blurs and cell energies of member 1. It goes
  into the same queue before each frame's fold, so it adds device time per frame on the GPU fold's critical path.
  It is per-pixel work on the device where the fold already runs, which is the form rule 51 allows. It is
  proportional to a frame and must show in the timing.
- **One defect.** For a refused group, `GpuFold::member_plan_submit` (`strehl-gpu/src/lib.rs`, near line 4031)
  builds the upload with `bytemuck::cast_slice(m).to_vec()` and a resize: a ~120 MB host copy on the thread that
  feeds the device, per refused frame (B5: 7 of 32). That is a serial per-frame CPU stage, which rule 51 excludes.
  It is avoidable: write the cast slice directly, padding only an odd last sample. Fix it before the timing, or
  the timing measures a known waste.
- The rest is off the critical path: the CPU fold's extra member-1 gather runs on the preparing threads, and the
  decoder's park is a clone on the decoder thread.

### 4. Still open

- The rule 51 timing itself.
- Not journaling the windows estimator, so every render of a capture measures it again.
- The witness rerun at unchanged integer offsets (490 of 514 groups), which the lane proposes to skip. That
  changes the gate and needs its own review.

## Fourth pass (lane head 4e3a77f19, the cuts: witness on the device, three caches)

Lane head merged into `impl/review-gate` and built release (`strehl.exe` SHA-256 `1f76d887...`, "Compiling strehl-cli"
seen). Every render below is the green scarab of day 2 (`stack-1797014497191-1156`) unless named, in the lane's
render settings (`render.py`), windows-first unless "off", each with its own `STREHL_CACHE_DIR` under my scratch.
Masters were hashed (SHA-256 of the linear master) and deleted. Commands and logs: `reviews/gate-windows/pass4/`.
The cold windows-first master is `433ac528...`; cold off is `327e359d...`.

### Verdict: not yet. One stale picture, from a build change; the fix is a line in the plan key

### 1. The caches, and the first case that differs

| Cache | Key | Write |
| --- | --- | --- |
| Windows journal (`groups/<stack>.windows.jsonl`) | the four files' SHA-256, the noise, the window settings and residual, `GROUP_CHECK_VERSION`, `WINDOWS_JOURNAL_VERSION` | appended line |
| Refinement store (`ca-refinements/<key>.json`) | the running exe's SHA-256, args (outputs masked), every `STREHL_*` but six report switches, every RAW's SHA-256, every warp | tmp + rename |
| Member-1 plan (`member-plans/<key>.bin`) | `PLAN_STORE_VERSION`, domain, resampler, tile constants, the refinement's value, `STREHL_FRAME_PARITY`, per frame its SHA-256, adjusted warp and profile | tmp + rename |

MEASURED, warm against cold master, byte for byte:

| Case | Warm | Cold | Equal |
| --- | --- | --- | --- |
| Same cache, three warm renders | `433ac528` x3 | `433ac528` | yes |
| One RAW of a group replaced, same folder name at two paths, one cache (B7 copies) | A `65991461`, B `128a965c`, A again `65991461` | A `65991461`, B `128a965c` | yes |
| `STREHL_FIX_CA=off` on a warm cache | `4cb881ee` | `4cb881ee` | yes |
| `STREHL_DEPTH_PASS=prepass` on a warm cache (plan read) | `6c26cc4c` | `6c26cc4c` | yes |
| Plan store deleted; then refinements; then the windows journal | `433ac528` x3 | | yes |
| Render killed at 8, 25 and 45 s (mid-fold, after the fold), then two warm | `433ac528` x2 | | yes; no torn lines, no tmp left |
| **Build change: a variant build (plan confidence 5 -> 9) on the cache stock wrote** | **`433ac528`** (13 tiles, stock's plan) | **`0fcceea8`** (12 tiles) | **no** |

**The first case that differs is the build change.** The plan key has no build identity. The variant's
refinement missed (the exe is in that key), so it ran the preview, measured the same refinement, and so computed
the stock plan's key: `member-plans/f85a95ba3b3d5131` was read ("member 1 is not measured again"). The second
variant render read it again (`433ac528`). The desktop and a CLI built from another branch share one cache, so this
is reachable. A fixed version constant cannot be relied on to be bumped.

**Fix before default:** key the plan on the refinement key (or add the exe's SHA-256 and the `STREHL_*` set the
same way). The plan key also omits every other switch; I found none that changes the plan
(prepass, `FIX_CA` equal), but the omission is the same hole. The windows journal and the group journal carry no
build identity either; they follow the group journal's old convention (bump the version). DERIVED: a build
that changes the windows estimator without a bump serves stale offsets. Adding the exe's hash to `id` closes it, at
the cost of one cold measurement per install.

### 2. Two renders at once

MEASURED: two CPU-fold renders started 1 s apart on one empty cache, then two on the warm cache: all four
`433ac528`, and a warm render after `433ac528`. The windows journal took 40 lines for 20 records (both wrote), none
torn. ARGUED: `writeln!` on an unbuffered file is two writes, so an interleave can fuse two records into one
unparseable line; that line is skipped and measured again, never misread. A half-written record is never valid
JSON. The two stores share one tmp name per key (`<key>.tmp`), so concurrent writers can rename each other's
half-written tmp; the reader refuses a short file (length checks, JSON parse), and both write the same bytes. Use
a unique tmp name anyway.

### 3. The witness on the device

VERIFIED under `STREHL_GROUP_CHECK_VERIFY=1` (an assert, CPU against device bit for bit) on fresh caches, all eight
stacks (B5, B6, B7, the product, the butterfly, `stack-1796555766941`, the green scarab and day 2): every render passed; from the
counters, 487 witnesses at the windows' offsets plus every group check compared equal. Device off
(`STREHL_GROUP_CHECK_DEVICE=off`, the path a device failure takes for the rest of the process) gives
`433ac528`, the device's master. A real device loss cannot be injected (no hook for the witness): UNVERIFIED.

### 4. Across the switch

No. MEASURED: off on a cache holding all three windows-first caches gives off's cold master `327e359d` and runs its
preview; windows-first after it gives `433ac528`. The refinement and plan keys are `None` outside windows-first,
and the windows journal is read only by the windows estimator.

### 5. Why windows-first is faster warm

Off repeats, on every render, the preview (four folds over every fifth frame for the refinement) and the depth
measurement in the fold; windows-first reads the refinement and the member-1 plan. Off skips nothing it could
under its own design, but the refinement store's key does not depend on the gate; off could read it unchanged.
Not this lane's work.

### 6. Still open

- The plan key (above), the shared tmp name, and the journals' build identity.
- A device-loss injection for the witness.
- Run discipline: a duplicate runner of mine raced one B7 render (`runs2.log`, "already exists"); rerun clean.

## Fifth pass (lane head 0fc5bb920: build-keyed caches, unique temporary files, device loss)

Lane head merged and built at below-normal priority: stock `f22d85d7...` (Compiling strehl-cli seen). I also built
three variants, each from one edit made in the worktree and undone afterwards:
- `varP`: the plan's confidence 5 -> 9, my variant from the fourth pass;
- `varW`: the witness's `LOCAL_MIN_SITES` 64 -> 16;
- `varR`: +50 ppm on the applied refinement scale.

Hashes are in `pass5/builds.txt`. Case g (day 2) and B5, the lane's `render.py` settings, windows-first, a separate
cache directory for each case, masters hashed and deleted. Logs and scripts: `reviews/gate-windows/pass5/`.

### Verdict: yes, fit for a default, once the build identity is read at process start (one line) and the owner accepts the CPU fold's first-render cost

### 1. Variants on the stock build's cache (MEASURED)

| Build | On stock's cache | Cold | Equal |
| --- | --- | --- | --- |
| varP (plan confidence 9) | `0fcceea8` | `0fcceea8` | yes (was `433ac528`, stale, at 4e3a77f19) |
| varR (refinement +50 ppm) | `c00de538`; the preview ran again, nothing kept was read | `c00de538` | yes |
| varW (witness min sites 16), device off, g and B5 | `433ac528`, `ddec7534` | `433ac528`, `ddec7534` | yes, but varW did not change the picture, so it proves nothing |

The witness's own measurements live in the old group journal. That journal is versioned, not keyed on the build.
`measurement_bits_are_pinned_to_the_check_version` and its device twin guard it: they fail when the witness's
numbers move without a version bump. That guard stays a convention, not a key.

### 2. The binary's hash as the key

- **Update in place (MEASURED):** stock at `inplace/strehl.exe` rendered into one cache, then varP was copied over
  that same path. varP gave `0fcceea8`, its own cold master. Hashing the file's content does not depend on the
  path.
- **The file replaced while a render runs: stale (MEASURED).** I started stock from `inplace2/strehl.exe`. After
  1.5 s I renamed the running file away (Windows allows this) and copied varP to the same path. The process went on
  running stock's code. It wrote `433ac528`, keyed on varP's hash, because `build_identity` first reads the file at
  the first cache access, many seconds in. varP then rendered warm on that cache and read stock's plan:
  `433ac528` against its cold `0fcceea8`. The lane had ARGUED this case unreachable. A plain copy or a cargo build
  onto a running exe fails; a rename-then-copy updater does not.
- **Fix:** call `build_identity()` as the first statement of the engine's entry (`run_from`, both the CLI and
  `--engine-worker`). That shrinks the window to the ~50 ms the hash takes. To close it entirely, read the
  identity through a handle opened at start, or compile a per-build ID into the binary.
- **Cost (DERIVED):** one read and SHA-256 per process: `strehl.exe` 32 MB, about 35 ms; the desktop's `Strehl.exe`
  63 MB, about 50 ms (Python `hashlib` proxy, warm file cache). At 4e3a77f19 the refinement key already read and
  hashed the exe once per windows-first render, so the root's timings include it. Off never calls it.

### 3. Device loss (MEASURED, read and rerun)

The hook (`STREHL_GPU_LOSE_AT=N`) destroys the shared device when the fold has folded frame N. The witness runs
alongside the fold on the decoder threads. So the check the loss hits depends on timing. It is not targeted at the
witness, but the log names what it hit.

| Run | What it hit (log) | Master |
| --- | --- | --- |
| g, `=14` | "group check : on the CPU (group check wait: WrongSubmissionIndex)": a group check | `433ac528` |
| B5, `=12` | "the witness at the windows' offsets, and every later check, on the CPU": the witness | `ddec7534` |

Between my runs and the lane's, both a group check and the windows' witness were hit on each stack.

The fallback is compared, not assumed. The masters equal the device-off renders (`STREHL_GROUP_CHECK_DEVICE=off`).
Every per-group verdict, reason and position line of the log also equals the device-off render's (unique lines; the
lost pass prints its lines twice). The only difference was the highlight journal's reuse count. The lane's comparison
files were deleted with its scratch, so I reran rather than read them.

### 4. The rule 51 account

Each remaining first-render cost is the arm's own work, on a permitted thread:
- the windows estimator, on decoder threads;
- the witness at the windows' offsets, on the device or the decoders;
- the member-1 gather, on the preparing threads, or on the device on the GPU fold;
- the preview's colour carry, needed by round 3's review;
- the extra groups assembled.

Nothing listed is serial on the thread that feeds the device. The member-1 upload copy I found in pass 3 is fixed.

**For the owner:** "Making windows-first the default makes a capture's first render on the CPU fold 11 to 18 %
slower (case g 45 to 50 s, the product stack 90 to 106 s), because it measures every group's own position and
plans the sharpening from one shot; on the GPU fold the first render is 4 % slower to 15 % faster, and every later
render is faster than today on both folds. Do you accept that?"

### 5. Still open

- The identity read at start (above).
- The follower journaling the windows, which would take the estimator off the first render.
- A device-loss hook aimed at the witness itself, if a deterministic hit is wanted.

## Sixth pass (tip 47650b6d8, the flip; parent e35ff21e6)

Tip merged and built at below-normal priority: `strehl-tip` `6ffad926...`. I also built `varP` `1bbb3dee...` (plan
confidence 5 -> 9) from an edit made in the worktree and undone afterwards. The renders use the lane's tip
`render.py` with `STREHL_PIXEL_SHIFT_OFFSETS` unset unless named. Evidence: `reviews/gate-windows/pass6/`.

### Verdict: yes, the tip is fit to install

### 1. The identity through a handle opened at start

- **My swap case, at the tip (MEASURED).** A render started from `inplace2/strehl.exe` (the tip). After 1.5 s the
  running file was renamed aside and varP copied to its path. The rename and the copy both succeeded.
  - The render wrote `433ac528`, and its windows records carry the tip's hash (`6ffad926`), not varP's.
  - varP then rendered on that cache, ran its own preview and gave `0fcceea8`, equal to its cold render.
  - At the fifth pass the same case gave a stale `433ac528`. It is closed.
- **The owner's update in place is not blocked.** The install renames a running `Strehl.exe` aside before copying
  (install note), which is the step above: it works with the handle held. MEASURED.
  - The handle is opened with Rust's default share mode (read, write, delete), on the process's own image. A plain
    copy over a running exe, or deleting it, was already refused by Windows because the image is loaded; the handle
    adds no lock (ARGUED).
  - After the process exits, the renamed `old.exe` deletes (MEASURED).
- **A worker that outlives an update** is the swap case: it keys on the code it runs.
- **A worker launched after an update** starts from the path, so it runs the new file and hashes the new file:
  consistent.
- **One window remains (ARGUED):** the file is replaced between the worker's process start and the first line of
  `run_from` (milliseconds, before any work). A cache could then key old code on the new file. An update has to land
  in that instant; I accept it.

### 2. The flip commit alone (parent to tip)

- **What it contains:**
  - the default (`OffsetsMode` `#[default]`, `parse`, `from_env`), with `witness` as the off value;
  - the declared switch in `check-defaults.py` (`STREHL_PIXEL_SHIFT_OFFSETS`, `quality`);
  - `STREHL_CA_PREVIEW_MEASURE`'s stated default;
  - `docs/ARCHITECTURE.md`;
  - the switch's tests, and a new `tests/windows-first-default.rs` in its own process.
- **One thing beyond the flip, and right:** `windows_first_in_force()`. The member-1 plan, the kept refinement and
  the preview's `band` now also require a four-shot render (`STREHL_PIXEL_SHIFT=remosaic`), so a single-shot render
  is unchanged whatever the switch. The desktop sets `remosaic`.
- **No byte-freeze row changes:** the registry has no four-shot row. The re-baselined masters live in the record.
- **Repeated at the tip (MEASURED):**

  | Render | Master | Lane's value |
  | --- | --- | --- |
  | g, unset | `433ac528` | equal |
  | g, `witness` | `327e359d` | equal |
  | B5, seeded store | `0be77f7a` | equal |
  | B6, seeded store | `08dde7c0` | equal |
  | B5, `witness` | `5b975253` | equal |
  | B6, `witness` | `4fda7045` | equal |

- **A stale note:** the switch's entry in `check-defaults.py` still says "Owner's yes required before this default
  merges". The owner has said yes.
- **`check-defaults.py` exits 1 at the tip, as on main** (`329bda483`: 30 undeclared, one dark quality switch). At the
  tip: 29 undeclared, none of them new against main (`STREHL_GROUP_CHECK_*` are Q13's, 659a1e342; `STREHL_GPU_*` are X1's).
  Also new at the tip: the partition counts 340 of 342 found. The two missing are restore-gear's
  `STREHL_RESTORE_MIN_TILES` and `STREHL_RESTORE_BLEND_PIN`: declared, but not partitioned. They arrive with
  candidate 3, not with this lane.

### 3. The GPU race

It is in the tests, and old. `tests/group-check-faults.rs` (fixes lane, e052b34da, 2026-12-07) has two tests that set
the process-wide idle time (`set_idle_release`: 60 s, and 300 ms). Run in parallel, they also share the slot pool, so
one test's release counts or waits can be the other's. Neither the file nor the slot or idle code changed in this
lane's diff (DERIVED from `git diff b488b85cd 47650b6d8`). The lane's witness test is in another test binary, another
process. Not a blocker. The fix is `--test-threads=1` for that file, or one test.

### 4. B5 and B6 with the seeded store, against round 3

Different, and stronger. MEASURED with the replicate instrument, seeded windows-first over today's restored render
(`witness`), on lit-texture tiles, rings 0.05-0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.50 cycles/px:

| Measure | Seeded windows-first (now) | Round 3 (the owner's preferred side; recorded run, same reference, first three rings) |
| --- | --- | --- |
| Detail amplitude | 1.07 / 1.18 / 1.35 / 1.80 | 1.02 / 1.06 / 1.12 |
| Noise power | 0.60 / 0.58 / 0.49 / 0.63 | 0.57 / 0.52 / 0.39 |

So it lifts more than the round the owner chose, at a little more noise, still half of today's. The instrument
counts a restoration halo as detail, and I made no crops. That the owner sees it the same way is UNVERIFIED.

### 5. Still open

- The worker-start window (ARGUED, milliseconds).
- `check-defaults.py`'s state, which is not this lane's.
- The faults tests' serial run.
- The follower journaling the windows.
