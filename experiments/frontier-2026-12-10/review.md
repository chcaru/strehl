# Independent review of the frontier research round of 2026-12-10

Written 2026-12-10, 05:01 to 05:33, by a reviewer that took no part in any lane, with three
sub-reviewers it started (claims 1 and 10; claims 2 to 5; claims 6 and 7) and its own share (claims 8,
9 and 11). The task was the review the repository's rules ask for: challenge the estimator, the
reference, the arm, the null and the defaults behind each headline claim, not only the arithmetic, and
say what a plan may lean on.

**Limits kept.** CPU-only Python on data already on disk. No rig, no capture host, no thermostat, no
engine render, no GPU, nothing written under `D:\StrehlCaptures`, no lane record and no file under
`docs/` edited, nothing committed. This file is the only file created in the repository. The reviewers'
scripts lived under `C:\strehl-scratch\frontier\review\` and are deleted; every re-run below says what
its script did so it can be rebuilt, and gives the lane's own command where one was used. One limit was
not kept to the letter: each sub-reviewer ran one Python process at a time, and the parent's own short
checks (about ten runs, each under three minutes and under 1.5 GB) ran beside them, so at moments the
review had four processes, not three.

**What the review could not do.** Most lanes had deleted their inputs before the review began (the
fusion lane's plane crops, the resample lane's master, the census and rendering masters, the optics
dumps). Where the pixels were gone the review re-derived from the result JSONs, built a planted stack
with the lane's own estimator code, or used what was left: tonight's RAWs, the rig reductions, and the
product master of tonight's scarab, which no lane record had measured. The reviewers' own measurements are
labelled as theirs. They are author-run too: nobody has checked them.

**Records changed under the review.** `exposure.md` was edited at 05:03 and `fusion.md` gained sections
3.9 and 5.10 at 05:23. The review follows the text on disk when each part was read; fusion 3.9 and 5.10
are not reviewed. The draft plan under `docs/proposals/2026-12-image-quality-frontier/` was being
written at the same time and already carries some of what is found here (the second copy of the
black-hole rule; tonight's picture going 2.26 stops darker under the body rule; the body default kept
off). Where that is so the section says it.

## Verdicts

| # | Claim | Verdict | In one or two sentences |
| --- | --- | --- | --- |
| 1 | The fold wastes half the planes' worth | OVERSTATED as a headline. Finest band, 2.0 times: STANDS WITH A STATED CAVEAT. B2 2.3 and B1 2.9 times: OVERSTATED. "Half at every density": STANDS WITH A STATED CAVEAT. "1.7 to 2.8 of 5.7 planes": OVERSTATED. | Below 0.30 cycles/px the half-stack split measures how much two half-stacks differ, not noise: sensor noise is 3.5 % (B1) and 9 % (B2) of it, and a planted stack returns the same ratios with the noise removed. The score cannot see bias; on the plant the one-pass matched form is 2 to 6 times worse than the election against the true scene below 0.30 cycles/px and better above. |
| 2 | Exposure by capture time | "4T + 3.1 s": STANDS WITH A STATED CAVEAT. "0.96 / 0.97 / 1.00 in 2.55 times the time": STANDS WITH A STATED CAVEAT. "1.2 to 1.4 times at equal time": OVERSTATED as a gain in the picture. | The unit is summed contrast over a modelled noise term, so the measured content is only that contrast per plane survives the longer shutter (0.99 / 0.98). The third figure of every triple is an alias band, not B3. With measured noise the gain is 1.1 to 1.3, and the one full-resolution reading of B3 (noisy) is 0.73 per plane. The engine pair the root rendered during the review is not reviewed; its arms disagree in sign. |
| 3 | The furnace is the disturbance | STANDS WITH A STATED CAVEAT | The drop at the start is real and is not a drift, with or without the three excluded groups (B2 0.910 or 0.925). The reference is seven groups taken within 150 s of a long focus move, and no series holds a stop. A second start at 1 s, run by the root during the review, reads 0.97 / 0.89 against a level reference: a shorter shutter is not spared. |
| 4 | Sensor | Gain switch: STANDS. Read noise 3.3 and 1.4 e-: STANDS WITH A STATED CAVEAT. Dark pattern: STANDS WITH A STATED CAVEAT. | The DN figures reproduce from the RAWs. The ISO 400 gain is interpolated. The dark pattern is the same pattern after 2.7 hours but about 15 % larger, so "unchanged" is wrong. |
| 5 | The lamp | The five figures: STAND. "Follows switch-on": OVERSTATED. "Managed power puts every stack inside the unstable period": NOT SUPPORTED. | Twenty-five minutes after a switch-on read 1.9 % once and 0.18 % once. The first episode began before any off-on cycle, and the December stacks lit from cold read 0.3 %. |
| 6 | Restoration | Cutoff too high: STANDS WITH A STATED CAVEAT (about 10 %). Designed rise x5.5: STANDS. Detail does nothing: STANDS. "Same sharpness at x1.6 to 2.1": OVERSTATED. O3 as specified: NOT SUPPORTED. | The saving is design arithmetic on a deleted dump, scored by a sharpness measure that stops at 0.30 cycles/px, with a negative ring four times today's. O3's ring bound of 1.5 % rejects its own "safe" and "crisp" designs; the design that passes is 10 % lower in contrast at 0.2 cycles/px than today. |
| 7 | Red focuses elsewhere | Offset 47 to 51 units: STANDS (neutral targets, focus 61,700 to 62,700). 0.77 / 0.65: STANDS. "x1.11 to 1.27 from a per-cell blend": OVERSTATED as worded. The 12 to 16 % loss: the number STANDS, the reading NOT SUPPORTED. | The offset is the lens's on neutral targets. The gain quoted is the fixed shift on neutral crops; on the scarab it is x1.05 to 1.10 and x1.03 to 1.06 after the colour finish. The crop that lost lies before the stack's first plane: with an end rule it reads 1.02, and nine other scarab crops gain. |
| 8 | Black holes | Defect, count, cause: STANDS. The fix: STANDS WITH A STATED CAVEAT. | 793 holes on a ninth picture, all with non-positive luminance. The new norm removes them only while the gamut knee is active (802 remain with the knee at identity), the rule exists in two places, and an unkeyed ground gains lone coloured pixels. |
| 9 | Body placement | OVERSTATED | 4.18 times is what any exposure increase of that size gives on the darkest subject (+3.4 stops against today's placement; the Exposure control reads 4.30). The rule darkens tonight's scarab by 2.26 stops. The ground is black only outside the key's matte: the margin reads 15.9 codes on the scarab and the remedy is not built. |
| 10 | The gather | 14 %: STANDS WITH A STATED CAVEAT. O-MOMS removes most of it: STANDS WITH A STATED CAVEAT, as a prediction. "Four fifths averaged out": OVERSTATED. | The restoration's gain is flat across B3, so it does not inflate the 14 %. About a third of one plane's modulation survives the fold, not a fifth. O-MOMS has run on one real plane and on emulated folds, never in the engine. |
| 11 | No veil | Lens tail beside an edge: STANDS. Size: STANDS WITH A STATED CAVEAT. "The ground's light is the velvet's own": NOT SUPPORTED as a general statement. | On tonight's scarab the same colour test gives the scene's colour: the ground is B/G 0.30 against the scene's 0.227 and the old velvet's 0.62, at 0.2 to 0.3 % of the frame's mean. The refusal of veil work can lean on that size, not on the cause. |

The sections below give, for each claim, the reasons, what was re-run and the number it gave, the wording
a plan should use, and the cheapest experiment that would settle what remains.

## Claim 1. The fold wastes half the planes' worth

**What could be re-run.** The fusion lane's plane crops (`C:\strehl-scratch\frontier\fusion\crops`,
`raw\bfly`, `raw\dense8`) and the resample lane's master and decoded groups were already deleted when
the review started. No table of fusion 3.4, 3.5, 3.7 or resample E1-E5 can be re-run from pixels any
more. What was done instead:

- every headline ratio re-derived from the result JSONs, which keep ring sums per estimator
  (`support-a/claim-01-json-rederive.py`, and the lane's own `decim.py`);
- the plane split compared with the sites split on the same stack, from the same JSONs
  (`support-a/claim-01-sites-vs-planes.py`);
- a planted stack built with the lane's own estimator code (`core.spatial_estimates`, `em_smooth 3`,
  window 8 planes, no registration) to test the scoring itself (`support-a/claim-01-plant.py`;
  outputs `support-a/out-plant*.txt`);
- the gather's phase transfer derived again with no code shared with `resample/kern.py`
  (`support-a/claim-10-kernel-check.py`).

The support files sit beside this section in `C:\strehl-scratch\frontier\review\sections\support-a\`
and go when the review scratch is deleted. The plant in two sentences, so it can be rebuilt: 8 green
crops (384 px, contrast 0.2-0.7) of an engine single-plane render of tonight's scarab
(`fusion\member\sB32-def-p0.npy`) scaled to 229 DN are the scenes; 41 planes are made with a Gaussian
through-focus transfer of the butterfly's measured widths (`s_ring` of `bfly-raw-sites-step1.json`), a
smooth random depth surface (Gaussian field of 24 px, 2.5 planes rms) or the lane's 2-plane tilt,
0.03 px placement jitter and 0.4 % flux wander per plane, and the lane's noise model times 0.05. That
factor puts one plane's one-green noise-to-signal at 13e-4 / 101e-4 / 0.44 (B1 / B2 / B3) against the
butterfly's 8.1e-4 / 100e-4 / 0.33, and the plant then reproduces the record's delivered power of the
energy-matched estimate against the election (1.06 / 0.76 / 0.65 against the record's 0.99 / 0.73 /
0.64) and its sites-split ratio (0.36 / 0.50 / 0.53 against 0.52 / 0.58 / 0.48). Command:
`python claim-01-plant.py <noise> <jitter px> <flux wander> <tiles> <relief rms, 0 = tilt> <matched levels>`.
The fusion lane deleted that scene file at 05:24, after these runs; their outputs are kept, and
`claim-01-plant-synthetic.py` (one more argument, the exponent of a random texture's amplitude
spectrum) is self-contained.

The fusion lane also added sections 3.9 and 5.10 to `fusion.md` at 05:23, while this review ran. They
are not reviewed here; 3.9 is cited once below.

Overall: **OVERSTATED as a headline; its core STANDS WITH A STATED CAVEAT.** About a factor of two in
sensor-noise power in the finest band is supported from four directions, on the tiles chosen. The B1 and B2 figures of 3.5
are not noise. And the score behind every figure cannot see bias, which on a planted stack is larger
than the noise gained below 0.30 cy/px.

### 1a. "2.0-2.3 times the noise power in B3/B2 and 2.9 times in B1 (engine's own planes, butterfly, 63 tiles, half-stacks)" (3.5)

**Verdict.** B3, 2.0 times: STANDS WITH A STATED CAVEAT. B2 (2.3) and B1 (2.9): OVERSTATED; these two
are ratios of half-stack disagreement, not of noise power.

**Reasons.**

- *The arithmetic is sound.* "Noise at matched MTF" is a reference-noise-weighted mean of per-ring
  signal-to-noise ratios. It does not matter which of the two spectra is matched (0.35 / 0.43 / 0.50
  either way), the median over rings gives the same (0.35 / 0.45 / 0.50), and the ratio is flat across
  the rings of each band (0.34-0.38 in B1, 0.36-0.50 in B2, 0.47-0.52 in B3). Dividing by the delivered
  signal is fair as far as a ring-by-ring linear filter goes.
- *The estimator is not noise in B1 and B2.* "Noise" in 3.5 is what an even-plane fold and an
  odd-plane fold do not share. On the raw route of the same stack the JSONs let the two splits be set
  side by side. Noise-to-signal of the prototype election, B1 / B2 / B3: sites split at the
  half-stack density (one green) 4.0e-4 / 51e-4 / 0.183, so a two-green half-stack fold should read
  2.0e-4 / 25.5e-4 / 0.092 if sensor noise were all; the plane split reads 57e-4 / 278e-4 / 0.131.
  Sensor noise at fixed weights is therefore 3.5 % / 9 % / 70 % of what the plane split calls the
  election's noise (7 % / 14 % / 88 % for the energy-matched estimate). The same holds for a single
  plane against its neighbour: 142e-4 / 606e-4 / 0.22 where the sensor gives 4e-4 / 50e-4 / 0.17. In
  B1 and B2 the split measures how much pictures made from disjoint plane sets differ (relief inside
  the tile, placement, defocus by one plane, lamp level), nine tenths or more of it. The lane's own
  late section 3.9 agrees in kind: two engine planes of a still scene at the SAME focus position
  differ by 1.4 to 2.8 times their sensor noise as placed (3.2 s, gate-assembled pairs).
- *The missing placebo.* On the planted stack with the noise cut a hundredfold, the true noise of the
  election (two complete stacks, independent noise, own weights) falls to 0.02e-4 / 0.11e-4 / 4.5e-4
  of the signal, while the plane split still reads 3.5e-4 / 18e-4 / 53e-4 and still returns
  "energy-matched 0.25 / 0.27 / 0.40 of the election". The headline's ratio appears with the effect
  removed. A fold that selects must disagree between even and odd planes because the planes it can
  select are different ones; a full stack has no such term.
- *Defaults.* The B1 figure is the most favourable of the lane's own three runs: 0.35 as placed with
  a window of 8 planes, 0.43 after local registration, 0.70 with planes 24..44 and a window of 6
  (`bfly-eng-asplaced.json`: 0.70 / 0.60 / 0.52). B1 runs from 1.4 to 2.9 times and B2 from 1.7 to 2.3
  with the author's choice of window; B3 stays at 1.9-2.0.
- *Reference.* The same split says the engine's fold is "noisier than the prototype election"
  (0.59 / 0.74 / 0.87) and the record calls 3.4 conservative by that factor. The factor is largest
  where the split is not measuring noise and is unexplained; it cannot be carried over to the sites
  tables.
- *What stands.* In B3 the plane split is mostly sensor noise, and 2.0 times agrees with the derived
  2.13 for exponent 8, with the sites split (0.48 on the butterfly), and with the planted stack scored
  the honest way: two complete stacks, independent noise, independent weights give 0.28 / 0.45 / 0.52
  (sites split on the same plant 0.36 / 0.50 / 0.53, plane split 0.33 / 0.46 / 0.67). The sites split is
  a fair, slightly conservative stand-in for true noise when the lane's model holds: weight noise
  adds 30 % to the election's B1 noise on the plant and nothing to the matched estimate's.
- *Tiles.* Subject tiles are those with no clipping, B1 signal-to-noise above 50, a single narrow
  through-focus peak, and the largest B2 signal (`rawstack.choose_tiles`). That is the best case for
  energy-read weights: one surface, strong weight band. Weak texture, two layers and glints are
  outside every table (the record says so, 3.8).
- *Direction it can be fooled.* Towards any estimator that averages planes: averaging removes
  half-stack disagreement whether or not it removes noise. By this score the plain mean of the
  planes in the window is "quieter than the fold in every band" (0.79 / 0.58 / 0.68), and on the dense
  stack nearly as good as the matched filter (0.57 / 0.55 / 0.44 against 0.51 / 0.45 / 0.43).

**Re-run.**

- `python fusion/decim.py fusion/results/bfly-eng-asplaced-lag8.json`: energy-matched 0.352 / 0.433 /
  0.501 of the engine fold, i.e. 2.84 / 2.31 / 2.00 times. Record: 0.35 / 0.43 / 0.50.
- `python claim-01-json-rederive.py fusion/results/bfly-eng-asplaced.json`: 0.70 / 0.60 / 0.52
  (51 tiles, window 6). Record: the same, in a sentence under the table.
- `python claim-01-sites-vs-planes.py bfly-raw-sites-step2.json bfly-raw-planes-step1.json`: election
  4.01e-4 / 51.1e-4 / 0.183 (sites) against 57.2e-4 / 278e-4 / 0.131 (planes). Not in the record.
- `python claim-01-plant.py 0.0005 0.03 0.004 8 2.5 3` (placebo) and `... 0.05 0.03 0.004 8 2.5 3`:
  numbers above.

### 1b. "About half the election's noise at every plane density from 6 to 48 units" (3.7)

**Verdict.** STANDS WITH A STATED CAVEAT.

**Reasons.** The table reproduces exactly. It is a sites-split statement: noise at fixed, shared
weights, prototype against prototype, 14 hand-listed bright tiles of one subject, pooled as sums. The
figure quoted is the best matched form on that stack (window at the tile's depth): 0.51 / 0.45 / 0.43
at 6 units to 0.59 / 0.61 / 0.57 at 48. The one-pass energy-read form, which is the one specified,
reads 0.52 / 0.54 / 0.59 at 6, 0.50 / 0.55 / 0.61 at 12, 0.51 / 0.58 / 0.63 at 24 and 0.57 / 0.69 / 0.72
at 48: half to seven tenths. Above 0.15 cy/px the record's own table shows that what the two greens
of a 1 s plane do not share is 1.6 to 4.6 times the sensor model (the four shots of a group are not
registered in this route), so in the two upper bands 38 to 78 % of the "noise" is member placement,
which the engine may already remove. The planted stack supports the split as a noise measure (1a). What it
cannot support is "planes are photons" above 0.2 cy/px at 1 s, which the record itself withdraws
(3.7, point b).

**Re-run.** `DECIM_BANDS=0.06:0.15,0.15:0.23,0.23:0.30 python fusion/decim.py
results/dense8c-sites-step1.json ...step2.json ...step4.json ...step8.json`: election 1 / 1.508 /
2.385 / 3.662 (first band) and matched, ring widths, 0.507 / 0.747 / 1.218 / 2.174; ratios 0.51, 0.50,
0.51, 0.59. Record: the same.

### 1c. Plan brief: "the election reaches 1.7-2.8 of 5.7 planes' worth in the finest band"; "a third to a half of the planes"

**Verdict.** OVERSTATED. It is a Monte Carlo of a scalar model (`theory.py mc`, second block), run
with the audit's through-focus width. The record replaced that width by the coherent one (4.1 planes,
3.3) and re-ran it: 1.5-2.1 of 4.2 (1.4). Nothing measured says "a third"; that is the B1 half-stack
figure of 1a.

### 1d. What the score cannot see: bias (reviewer's finding, not in the record)

**Verdict on the implied reading "the same picture with half the noise":** NOT SUPPORTED below
0.30 cy/px on bright texture; supported in the finest band and on noise-limited subjects, on a plant
only.

Signal in every table is what two estimates of the same estimator share. A repeatable error (local
gain that follows local texture strength, haze from blended planes, a veiled second layer) counts as
signal, and "matched MTF" then scales it up with the rest. The record's controls check the noise of
the matched forms against the bound on a plant; none checks an estimator against the planted scene.
On the reviewer's plant, error against the planted in-focus scene after the best gain per tile and
ring (noise and bias together), relative to the election's, B1 / B2 / B3:

| Plant | election, error over signal | energy-matched (one pass) | depth-window matched | election law, exponent 1 | true noise ratio, energy-matched |
| --- | --- | --- | --- | --- | --- |
| butterfly-like noise, random surface 2.5 planes rms | 5.2e-4 / 28e-4 / 0.075 | 4.05 / 2.02 / 0.59 | 0.98 / 1.26 / 1.29 | 3.00 / 2.36 / 0.68 | 0.28 / 0.45 / 0.52 |
| the same, the lane's control conditions (2-plane tilt, no jitter, no wander) | 3.5e-4 / 22e-4 / 0.068 | 6.29 / 2.57 / 0.62 | 0.41 / 0.39 / 0.48 | 4.38 / 2.96 / 0.71 | 0.28 / 0.45 / 0.52 |
| the same surface, noise a hundredth (bias alone) | 3.2e-4 / 11e-4 / 0.006 | 6.37 / 4.29 / 1.59 | 1.31 / 2.20 / 8.09 | 4.59 / 5.03 / 2.40 | (0.42 / 0.64 / 0.76) |
| the same surface, noise twenty times (a dark subject), one gain for all tiles | 138e-4 / 628e-4 / 2.8 | 0.30 / 0.42 / 0.30 | 0.15 / 0.28 / 0.29 | 1.18 / 1.29 / 0.90 | 0.19 / 0.36 / 0.33 |

- The one-pass form has a bias floor of about 21e-4 / 49e-4 / 114e-4 of the signal power (4.6 % / 7 % /
  11 % of the band's amplitude), 6 / 4 / 1.6 times the election's own, with or without relief. It is
  a local gain that depends on local energy (its normaliser and its gate are read from the data). In
  B3 the noise is far larger and the form wins (0.59-0.62); in B2 and B1 of a bright subject the
  signal is hundreds to thousands of times the noise and the form loses by a factor of 2 to 6.
  Confining it to the two finest levels, as section 5 specifies, does not change this (3.41 / 2.02 /
  0.63 with one gain for all tiles): level 1 reaches into B1.
- The depth-window form keeps its gain against the scene on a gentle surface (0.41 / 0.39 / 0.48) and
  loses it on a rough one with the lane's raw per-pixel depth (0.98-1.29; 1.6-1.8 at 5 planes rms).
  That agrees with the record's own conclusion that the depth must be a regularised surface.
- **The factor of two is a property of the scene, not a constant.** On a dense random texture
  (amplitude f^-1.5 with a lens-like roll-off, band noise-to-signal 3.7e-4 / 88e-4 / 0.28, close to the
  butterfly's) the same code gives a true noise ratio of 0.50 / 0.85 / 0.92 with the lane's 2-plane
  tilt and 0.51 / 0.85 / 0.91 on the random surface (sites split 0.57 / 0.87 / 0.92), and an error
  against the scene of 4.5 / 1.6 / 0.94 times the election's. There the election's weight band has
  its energy at the low end of its octave, where focus is held over more planes, so exponent 8 is
  not as narrow as the derivation assumes and the election already holds most of what the band
  has. The real tiles measured (48 + 18 + 14, chosen as in 1a) gave 0.43 to 0.73; how much of a
  whole subject behaves like them is not known.
- Limits of this plant: one scene source, a Gaussian through-focus law, one opaque surface, white
  noise. It is kind to averaging (no haze from far planes, no occlusion) and says nothing about the
  engine. It shows that the lane's score reads "half the noise" for an estimator whose total error
  is larger, so the score alone cannot be an acceptance measure.

**Wording a plan should use.**

> On sensor noise in the finest band (0.30-0.50 cy/px) a matched estimate over the planes carries
> about half the noise power of the fold's election: 2.13 derived for exponent 8; 0.43-0.73 measured
> at fixed weights on chosen tiles of three subjects, prototype against prototype; 0.50 on the
> butterfly's engine half-stacks; 0.52 on a planted stack with independent noise and independent
> weights. The factor depends on the scene (0.9 on a planted dense texture) and is not measured in
> the engine's geometry, on weak texture, or on two layers. Below 0.30 cy/px the
> half-stack figures (1.4 to 2.9 times, depending on the window) measure how much two half-stacks
> differ, not noise; a planted stack returns them with the noise removed, and the fold's signal there
> is already hundreds to thousands of times its noise. The one-pass energy-read form changes local
> gain with local texture; on a planted stack its error against the scene at the same delivered
> spectrum is 2 to 6 times the election's below 0.30 cy/px and 0.6 to 0.9 times above (0.3 to 0.4
> times in every band on a noise-limited plant). Matched fusion is specified for the finest band and for
> noise-limited regions first, and is accepted on error against a reference, not on noise between
> two estimates alone. The election holds about half of the 4.1 planes' worth the finest band has
> (1.5-2.1 by Monte Carlo), not "a third to a half of 5.7".

**Cheapest experiment that settles what remains.** One Python run on tonight's dense stack
(`dense-f8`, 121 planes at 6 units; its RAWs are deleted at the end of the round and the lane's
decoded crops are already gone, so either must be kept): a third split in `run.py`, two sub-stacks
at today's density (every fourth plane) offset by ONE dense plane, each with its own weights. That is
independent noise and independent weights at the shipping step with a quarter-step focus offset
instead of a whole one (repeat at offsets 2 and 3 and extrapolate the mismatch to zero). The same run
gives the fidelity control for free: per ring, `1 - X(matched_A, election_B)^2 / (X(election_A,
election_B) X(matched_A, matched_B))` is the part of the two estimators' difference that is not noise.
No render, no engine change, about the lane's 3.7 run time.

## Claim 2. Exposure by capture time (exposure.md sections 3 and 4)

**Verdict, by part**

- "A four-shot group costs 4T + 3.1 s": STANDS WITH A STATED CAVEAT (good to 0.2 s from 0.4 s to 3.2 s; the table beside it has two wrong rows).
- "The same light cut into four times the planes holds 0.96/0.97/1.00 and takes 2.55 times as long": STANDS WITH A STATED CAVEAT (drop the third figure; "within 4 %" should be "within about 8 %"; the unit makes it close to a tautology).
- "3.2 s at step 13 against 1 s at step 6 at equal capture time holds 1.2 to 1.4 times as much; signal per plane 0.99/0.98/1.02": the signal-per-plane part STANDS (B1, B2 only); the 1.2 to 1.4 STANDS WITH A STATED CAVEAT as light per capture second and is OVERSTATED if a plan reads it as a gain in the finished picture at equal time.

**Reasons**

- Cadence. 3.1 s is not a fit. It is read from a table of `period - 4T`, the period being the median time from one group's `focus_intent` to the next in the host journal (start-up and gaps between chunks excluded, transfer included). `cadence.py` does print a fit, over every four-shot run including the 0.1 s ones, and it says 3.80 s + 3.69 T, which the record does not quote. The overhead is not constant: it falls from 3.65 s at 1/4 s to 3.0 s at 3.2 s. Two rows of the record's table disagree with tonight's journals: (1) the 1/4 s row quotes 5.65 s from earlier product stacks and the text says the camera "sets a floor near 5 s a group" below 0.4 s, but tonight's own 1/4 s stack ran at 4.64 to 4.66 s a group (duty cycle 0.215, not 0.18), and section 4a of the same record uses 4.64 s; (2) in one of three 0.4 s series (`stillB-800-0.4`) two of the six groups took 7.1 and 7.4 s (the capture phase 2.3 s longer than its neighbours'), so that series' median is 7.09 s; the rule is the typical group, not every group, and the table leaves that series out. The 0.78 s a shot "is about the time one RAW takes to reach the host" is ARGUED, not measured.
- What "holds" is. The unit is the sum over planes of one member's lattice cross-spectrum over a noise term. With the replacement noise term (the sensor model, a function of the tile's level only) the result is the measured ratio of summed signal contrast times a modelled noise ratio. So 0.96/0.97 says "summed contrast is the same and read noise is small"; 1.41 says "3.09 times the light per plane on 0.463 times the planes in 0.98 of the time". The only measured content is that contrast per plane survives the longer exposure. That is worth having, but it is not a measurement of noise or of a picture.
- The third figure of every triple is not B3. `bands.lattice_powers` works on a half-resolution lattice (Nyquist 0.25 cycles/px); its "B3" is the diagonal corner 0.30 to 0.354 cycles/px and the audit's own note says it "reads only aliases (ignore it)". 1.00, 1.02 and 1.37 should be dropped.
- The finest band is not measured, and the one reading available goes the other way. The reductions also hold the pair-assembled unit (the two greens of a nominally assembled group at full resolution, so B3 is real and member misplacement counts). On the author's tiles, signal per plane kept at 3.2 s against 1 s reads 0.996 (B1, 0.980 to 1.012) and 0.974 (B2, 0.965 to 0.982), which agrees with the record, and in B3 a pooled 0.83 whose interval runs from -1.8 to 3.0, per-tile median 0.73, with more near-focus planes reading negative (31 % against 23 %). A 0.73 would cancel the whole equal-time gain in B3 (0.73 x 1.41 = 1.03). The engine compensates member offsets and may recover it; that is the record's own UNVERIFIED. For the quarter pair the same unit reads 1.07 (B1) and 1.09 (B2) per plane in favour of the short shutter and a per-tile median of 1.33 in B3 (pooled value undetermined). So in the band the round cares most about, "planes are photons" and "the long shutter holds more" are both open.
- The signal term is biased toward the darker stack, the same direction as the noise term the author withdrew. Far from a tile's focus (250 lens units or more) the quarter-shutter stack reads more cross-spectrum than the 1 s stack in 34 of 45 tiles (B1) and 37 of 45 (B2); on the darker half of the tiles the excess is 0.9 % (B1) and 3.1 % (B2) of the tile's near-focus signal, and near-focus signal per plane reads 1.036 / 1.079 against 1.003 / 1.008 on the brighter half. The long pair shows the same sign (the darker 1 s stack reads more in 23 of 29 tiles). The record names this bias for the bracket (the footnote under the 2c table) and does not carry it into section 4. It is the unexplained 4 to 8 % by which 0.96/0.97 sits above the model's 0.92. So "holds the same to within 4 %" should be "0.92 to 0.97".
- Tile selection. The sentence says tiles are "lit"; the code has no level threshold. Chosen on the 1 s stack the rule happens to pick lit tiles. Chosen on the quarter stack by the same rule it admits 114 tiles, some near black, and the pooled ratio explodes (hundreds). On the 34 tiles both stacks choose the result is 0.961 / 0.968, so the headline survives. For the long pair, choosing on the long stack (28 tiles) gives 1.446 / 1.433 before the time factor against 1.438 / 1.426: it survives. Read noise 2.8 e- in place of 3.3 moves either result by under 1 %. The stacks cover the same span of focus (56140 to 56860; the long one stops at 56855); in the quarter pair the planes sit at the same positions.
- The 1.2 to 1.4. 1.41 is the model. With the noise measured on defocused planes the record gets 1.33 / 1.24 from a median noise ratio; taking each tile's own measured noise and then pooling I get 1.30 / 1.13 per capture second. The long stack's planes are 6 to 12 % noisier than photon statistics and the cause is not separated. If that excess is a fixed response pattern it does not average over planes the way photon noise does.
- What it predicts for a picture. Three limits, all outside this unit. (1) It is a matched-estimate ceiling; the shipping fold elects. (2) The equal-time trade (step 6 to 13) is free only because this subject's finest-band width is 43 to 45 units (exposure.md as corrected at 05:03). The record's own correction in section 3 says product stacks are already stepped at the limit (20 units here, 8 on the butterfly), so for a product stack the honest statement is "3.2 times the light for 2.2 times the capture time", not "the same time". (3) The unit reads one member and cannot see member placement, which the record's last paragraph says limits a 1 s plane above 0.2 cycles/px. No render of the two stacks was compared.
- One subject, one night, heater off, 29 and 45 tiles of 888.

**Re-run**

- `python rig/cadence.py C:\strehl-scratch\frontier\review\c\cadence-rerun.json` (the author's script, tonight's full index, 30 four-shot runs). Overhead `period - 4T`: 0.25 s 3.64 to 3.66 s (record: 4.65 s); 0.4 s 3.29 / 3.34 / 5.49 s (record: 3.3 s); 0.5 s 3.20 s; 0.8 s 3.07 to 3.09 s; 1 s 3.13 to 3.20 s; 3.2 s 2.99 to 3.04 s (record: 3.0 s). Script's fit: 3.80 s + 3.69 T.
- `planphotons.compare(out, 'dense-f8', 'dense-f8-quarter', 4, 1)` and `planphotons.compare(out, 'dense-f8', 'dense-f8-long')` called from a reviewer script with the output JSON under the review scratch (same as `python rig/planphotons.py compare <out.json> dense-f8 dense-f8-quarter 4 1` and `... dense-f8 dense-f8-long`). Got: quarter over 1 s, model noise, 0.958 / 0.967 / 0.999 (record 0.96 / 0.97 / 1.00); seconds 569 over 223 = 2.55; long over 1 s per second 1.408 / 1.397 / 1.370 (record 1.41 / 1.40 / 1.37); summed signal 0.458 / 0.453 / 0.474 over planes ratio 0.463 = 0.99 / 0.98 / 1.02; defocused-plane noise 0.34 / 0.36 / 0.36 against model 0.32. All reproduce.
- Reviewer variants on the same loaded arrays (script deleted; it re-used `planphotons.load`, `every`, `pooled`): tiles chosen by the author's rule on stack B, on both, on either; read noise 2.8 e-; per-tile measured defocused noise in place of the model. Numbers as quoted above.
- Bias check (script deleted): per selected tile, the peak position from the mean of the two stacks' through-focus curves (so neither stack's noise selects the planes); "near" planes within 60 units, "far" planes 250 units or more away; medians over tiles of B/A near, and of (B far - A far) over A near. Numbers as quoted above.
- Pair-unit check (script deleted): the same tiles and the same `pooled` bootstrap, with `pair_cross` summed over planes in place of `lat_cross`, divided by the planes ratio. Long over 1 s: 0.996 / 0.974 / 0.83 (B3 interval -1.8 to 3.0; per-tile median 0.73). Quarter over every fourth 1 s plane: 1.074 / 1.085 / undetermined (per-tile medians 1.04 / 1.07 / 1.33).

**Wording a plan should use**

"From 0.4 s to 3.2 s a four-shot group takes 4T + 3.1 s (within 0.2 s, host journals, tonight's link); at 1/4 s it took 4.65 s. In a quiet house a 3.2 s exposure keeps 0.98 to 0.99 of the per-plane signal contrast of a 1 s exposure below 0.25 cycles/px (one member, one subject). It follows from the duty cycle that the longer shutter collects 1.4 times the light per capture second; a matched estimate could turn that into 1.1 to 1.4 times the signal-to-noise power, measured noise against modelled. What the shipping fold delivers from either stack, above 0.25 cycles/px, and with member placement, is not measured. Where a stack is already stepped at the limit the trade is 3.2 times the light for 2.2 times the capture time."

**Cheapest experiment that settles what remains**

Render the two stacks that already exist (`dense-f8` and `dense-f8-long`, same subject, same span, equal capture time) through the engine at desktop settings and compare half-stack noise and delivered B1 to B3 on the same tiles, with the pair-assembled unit. No new capture. It answers the question the plan actually asks (does the finished picture gain) and includes member placement.

**Late evidence, added by the root while this review ran (`rig/enginepair.py`, `rig/results-engine-pair.json`, 05:28; not reviewed).** The root rendered the pair named above through the engine as even and odd half-stacks, in four arms. Read from the JSON, long over dense, signal-to-noise power in B1 / B2 / B3: fold only with the default four-shot handling 2.06 / 1.44 / 2.29 on 11 tiles and 1.45 / 1.20 / 2.99 on 99; restoration on 3.32 / 3.65 / 2.59 and 1.95 / 2.74 / 2.74; every group folded as its first shot alone 0.54 / 0.39 / 0.39 and 0.59 / 0.40 / 0.31. Two things a plan should know before it quotes these. The arms disagree in sign, so the answer turns on how the engine handles the four shots of a group at each shutter time, which is the part exposure.md's unit cannot see. And the noise is a half-stack split with the halves 12 units apart in one stack and 26 in the other; claim 1 shows that below 0.30 cycles/px this split measures the difference between plane sets more than noise. If the default arm holds, an electing fold gains more from the longer shutter than the 1.2 to 1.4 of the matched unit, as one would expect of a fold that does not average the extra planes.

## Claim 3. The furnace is the disturbance (exposure.md 2c, 2d)

**Verdict**: STANDS WITH A STATED CAVEAT. A drop at the furnace start is real and is not a drift. Its size is 0.91 to 0.93 in B2 depending on a choice, its persistence rests on a short reference, and the evidence is one start with no stop.

**Reasons**

- The number reproduces, and the conclusion does not need the exclusion of the first three groups. It only moves the size: 0.977 / 0.910 with groups 3 to 9 as reference, 0.982 / 0.925 with all ten.
- A drift of focus does not explain it. A line in time plus a step at the start fits a rising trend (+1.6 % a minute in B2) and a step of -14.5 % (standard error 2.7) in B2 and -4.1 % (0.75) in B1; a line alone fits twice as badly (residual sum of squares 0.078 against 0.037). The series rises before and after and drops at the start. The start was scheduled by the script (heater restored at +163 s), not observed by chance, which helps.
- It behaves like blur, not like level or focus. The lamp is not in it (the unit divides by the tile mean; the level of the tiles is constant to 0.13 % rms over the series). 43 of 45 tiles lose in B2 (median 0.922, quartiles 0.900 to 0.935). The B1 and B2 losses agree with one Gaussian blur of 0.23 to 0.24 px. In the assembled-pair unit the loss is the same for detail varying along y and along x (0.934, 0.924).
- What the data cannot separate. (1) Furnace state and time: the 19 furnace-on groups all follow the furnace-off groups and the furnace never stopped inside the series. The sharp drop of the first 95 s is tied to the start. The sustained level after it (0.92 to 0.94) is measured against 7 to 10 groups taken in the 150 s after a 33,000-unit focus move, whose settling the record itself sees in the first three; if that plateau was not yet level the sustained loss is smaller or larger. (2) Mechanism: the loss is isotropic and the members' displacement did not change (0.27 px off, 0.22 px on), which is not the stand's usual vertical sway. "Blur inside the exposure while the furnace runs" is supported; vibration through the stand, moving air at the subject or lens, and the start-up sequence are not separated. (3) Shutter time: only 3.2 s was measured through the start. Series C, which the record sets aside, is the only data on a short shutter with the furnace surely running. Its 0.4 s frames read 2.3 % (B1) and 8.5 % (B2) below the 1 s and 3.2 s frames that followed (0.882 / 0.826 against 0.903 / 0.903 on the series B reference), the same two-band signature as series D's furnace loss at 3.2 s. They were also taken at most two minutes after a long focus move, where series D shows a settling of the same size, so this is a hint and not a result. If it is the furnace, a shorter shutter does not escape it, and the response is to pause or not to heat, not to shorten the exposure.
- "That is the whole of the difference between 2a and 2b" is ARGUED: the furnace state during series A was not recorded.
- The standard errors in the record treat groups as independent; the furnace-on groups are not (two more dips at groups 21 and 24).

**Re-run**

Reviewer script on `rig/results-furnace.json` (the 30 per-group rows) and on the `stillD-100-3.2` reductions through `rig/still.py` and `rig/single.py` (script deleted; ratios of group means, bootstrap of groups within each state, least squares of level + slope + step with group 10 left out, per-tile ratio of mean signal on over off).

| Reference | B1 on/off | B2 on/off | record |
| --- | --- | --- | --- |
| groups 3 to 9 (the record's) | 0.977, 95 % 0.971 to 0.983 | 0.910, 95 % 0.889 to 0.930 | 0.977 / 0.910 |
| all ten furnace-off groups | 0.982, 0.974 to 0.989 | 0.925, 0.899 to 0.951 | 0.9815 / 0.925 |
| groups 1 to 9 | 0.979, 0.972 to 0.986 | 0.918, 0.895 to 0.940 | |
| later 13 on-groups over all ten | 0.987, 0.979 to 0.994 | 0.939, 0.911 to 0.966 | |
| trend removed (step over the level at the start, all groups) | 0.960 | 0.865 | |

Per-group B2 recomputed from the reductions for groups 3 to 12: 1.087 1.062 1.047 1.058 1.075 1.073 1.072 1.033 0.919 0.858 (matches the JSON). Per tile, B2 on over off: median 0.922, quartiles 0.900 to 0.935, 2 of 45 tiles above 1. Level of the tiles per group over the series mean: rms 0.13 %. Series C figures read from `rig/results-single-member-CB.json`.

Cross-check by the parent reviewer with a separate inline script on the same JSON (ratio of the mean of the 19 groups marked furnace-on to the mean of the reference groups): 0.977 / 0.910 with groups 3 to 9, 0.982 / 0.926 with all eleven groups marked furnace-off. The same rows show what limits the claim: the furnace-off groups 3 to 9 read 1.05 to 1.09 in B2, the first three read 0.98 to 1.03, and the furnace-on groups after the first two read 0.94 to 1.05, the level of those first three.

**Late evidence, added by the root while this review ran (series E, `rig/results-furnace-1s.json`, exposure.md 2d; not reviewed beyond one ratio).** A second series through a second scheduled start, at 1 s: 16 furnace-off groups, level to 0.9 % in B2 (1.07 to 1.10), then 28 furnace-on groups. Inline re-derivation from the JSON: furnace-on over furnace-off 0.971 (B1) and 0.885 (B2), bootstrap over groups 0.858 to 0.910 in B2; the record's table says 0.972 / 0.886. This answers two of the caveats above: there are now two starts, and the second has a level reference. It also turns the hint into a result: a 1 s exposure loses as much as a 3.2 s one, so the furnace is not an argument about shutter time. Still no stop inside a series.

**Wording a plan should use**

"In one series through one scheduled furnace start, the signal power of a 3.2 s exposure fell to 0.98 (B1) and 0.91 to 0.93 (B2) of the preceding minutes' level (0.89 to 0.95 over groups), 0.88 in the first minute and a half. One start, no stop; whether a shorter exposure is spared is not measured and the one hint says it is not."

**Cheapest experiment that settles what remains**

One series of about 20 minutes, started at least 3 minutes after any long focus move, alternating a 0.4 s ISO 800 group with a 3.2 s ISO 100 group, with the heater switched by schedule so the furnace starts and stops twice. It gives reversibility (state against time) and the shutter dependence in one run.

**Correction (2026-12-11, from the implementation's reviews).** The blur of "0.23 to 0.24 px" reads low: the two green lattices fold detail above 0.25 cycles/px, and with the folds modelled the same groups give 0.251 px (0.298 in the first six, 0.227 later), keeping 0.900 of the fold-free B2 spectrum ([c3c2.md](../frontier-impl-2026-12-10/c3c2.md), "What this changes in the research round's numbers"; checked in [reviews/c3c2.md](../frontier-impl-2026-12-10/reviews/c3c2.md), second review, question 6; MEASURED). The experiment above was run on the afternoon of 2026-12-10 (the rig lane's `C-hold` series, heater off, on, off, on): at one shutter against the settled heater-off phase the running furnace kept 0.90 +- 0.03 of B2 at 3.2 s and 0.88 at 0.4 s, so a shorter shutter does not escape it, and after the furnace stopped the stand took about eight minutes to come back ([reviews/c8b.md](../frontier-impl-2026-12-10/reviews/c8b.md), "Step 6 after rework", questions 2 and 3; one stop, MEASURED).

## Claim 4. Sensor (exposure.md section 1)

**Verdict, by part**

- "Low-noise conversion gain switches on between ISO 320 and 400": STANDS. It is model-free: a dark site's noise in raw DN falls (3.83 to 2.30) while the ISO rises.
- "Read noise 3.3 e- at ISO 100, 1.4 e- at ISO 400": STANDS WITH A STATED CAVEAT (the DN figures reproduce from the RAWs; the green gain is good to about 2 %; the ISO 400 gain is interpolated, not measured; the figure is an rms that includes the swinging sites).
- "The dark pattern the frames share is 0.34 to 0.36 DN rms and unchanged after 2.7 hours": STANDS WITH A STATED CAVEAT: it is the same pattern (correlation 1.0, not only an equal rms), but it is about 15 % larger in the later set, so "undiminished" is right and "unchanged" is not.

**Reasons**

- Estimators are the right ones. Temporal noise is from differences of consecutive frames (not the spatial deviation of one frame), four frames per setting. Nothing clips at black: the lowest raw values sit 41 to 141 DN under the black level of 512. The shared pattern is the covariance of two disjoint half-means after a 33 x 33 high-pass, which temporal noise cannot inflate, and the cross-set figure is a covariance too.
- The electron scale, and something the record does not mention. The same photon-transfer fits that give 0.400 DN/e- for both greens give 0.392 for red and 0.362 for blue at ISO 100, and blue is 8 to 10 % low at all four ISOs measured. One readout chain cannot have three gains. I looked for the cause in the RAWs and found it (MEASURED: pairs of the lit defocused field at ISO 100, two crops of the frame, placebos beside it). It is not the gain. **In one blue row in three (one sensor row in six) the blue sites are not plain measurements**: their noise variance over twice their level is 0.29 to 0.34 where the other blue rows read 0.396, and their noise is shared with the greens beside them (correlation +5 %) and above and below them (+4 %), where ordinary blue rows share nothing with the green beside them (+0.1 %). Photon noise cannot be shared between sites, so those values have been computed from their neighbours somewhere before the RAW file. The period (two different special rows in every twelve sensor rows) is what phase-detect rows whose sites the camera fills in would look like; that reading is ARGUED, not checked against any document for this body. A second, smaller effect is in every row: a site shares about 1 % (correlation) of its noise with the site directly above or below it in the same 2 x 2 cell (blue with the green above, red with the green below), and nothing with the site beside it. Outside the special rows the slopes agree: blue 0.396, red 0.397 to 0.400, green 0.403 to 0.406. Consequences: the green gain is right and the electron figures stand; blue's fitted 0.362 is the average of two kinds of row and must not be used as a gain; and one blue row in three carries values with a fifth less noise than the noise model gives them and with green's noise mixed in. The intercept of the fit misses the darks by 40 % at ISO 100 (1.07 DN^2 against 1.83), which the record says.
- rms includes the swinging sites; the bulk of sites is quieter (central 98 % of differences: 2.9 to 3.2 e- at ISO 100 if Gaussian). The record says 2.8 from the veil lane. For noise power in a sum the rms is the right figure.
- A disagreement inside the round. `plan-brief.md` still carries "read noise 2.6 e- as at ISO 100; 0.96 e- from ISO 800": both the withdrawn column and the old switch point. The record's own sections 3 and 4 use 3.3 e- (r^2 = 11) and "from ISO 400", consistently.
- The dark pattern. Between the sets the covariance exceeds the earlier set's own shared variance (0.104 to 0.119 against 0.084 to 0.105 DN^2), so the later pattern is the earlier one scaled by about 1.2 in amplitude. A stored map would need a fitted scale. The pattern is nearly independent of exposure time (0.27 to 0.30 DN at 0.4 s against 0.29 to 0.32 DN at 3.2 s, same minute), so it is mostly an offset pattern, not dark current; that makes keeping over hours plausible. One camera session; days and other temperatures are unverified, as the record says. The darks are lamp-off, not capped; the high-pass makes that harmless.

**Re-run**

- From the stored bins in `exposure/results/flat-iso*.json` (inline script, plain unweighted line fits of variance against level over 50 to 12000, 300 to 6000 and 1000 to 12000 DN): green gain 0.4026 to 0.4032 at ISO 100 (record 0.400), 1.284 to 1.287 at ISO 320 (1.287), 3.283 to 3.301 at ISO 800 (3.286), 13.07 to 13.17 at ISO 3200 (13.16). Blue: 0.364 to 0.368, 1.153 to 1.159, 2.98 to 3.00, 12.2 to 12.8. Red: 0.396 to 0.397, 1.25 to 1.26, 3.25, 12.9.
- From RAWs, own statistics on a centre crop of 2000 x 3000 photosites, the lane's decoder only (`python -X faulthandler dark_check.py`, script deleted): standard deviation of the difference of two dark frames over root 2, per CFA plane. ISO 100, 3.2 s: 1.27 to 1.36 DN (record 1.31 to 1.35), 3.2 to 3.4 e-. ISO 320, 1 s: 3.62 to 3.83 DN (record 3.83). ISO 400, 0.4 s: 2.19 to 2.29 DN (record 2.30), 1.33 to 1.39 e- at 1.645 DN/e-. ISO 800: 4.14 to 4.32 DN (record 4.29).
- Shared noise between sites (scripts deleted): `flat-iso100`, consecutive 3.2 s frames in pairs, a crop of 2000 x 3000 photosites; per CFA plane the difference A - kB with that plane's ratio of means, 33 x 33 high-pass; correlation coefficients of the residuals of adjacent sites, and the residual variance over twice the level, by row.
  - Whole crop, two pairs: blue with the green beside it +0.0170 / +0.0167, with the green above or below +0.0185 / +0.0168; red with the green beside it +0.0003 / -0.0005, above or below +0.0042 / +0.0047; green with green diagonally +0.0003 / +0.0006; red with blue +0.0010 / +0.0001. Placebos: same colour two sites apart -0.0011 and -0.0027 / -0.0007 and -0.0010; blue with a green four rows away +0.0005 / +0.0017.
  - Folded by row period (four pairs): the blue-green shared part by blue row modulo 3 reads 112 DN^2 in one class against a median of 14; no column period (largest z 2.9 against 44 for rows); over rows the shared part and the blue variance correlate at -0.90.
  - By blue row modulo 3, centre crop (origin row 2168, column 3252), two pairs: blue slope 0.396 / 0.314 / 0.396 (modulo 6: 0.292 and 0.337 in the two special classes); blue with the green beside it +0.001 / +0.050 / +0.000; blue with the green above +0.011 / +0.043 / +0.012; red with the green below +0.010 / +0.009 / +0.008; red with the green beside it +0.001; green slopes 0.402 to 0.406, red 0.397. Upper-left crop (origin row 600, column 800): the same, blue slope 0.396 / 0.397 / 0.313.
- Same dark script, the shared pattern: odd and even half-means streamed per set, 33 x 33 high-pass, sites over 20 DN set aside. 04:30 set (12 frames, 2.5 s): 0.115 to 0.128 DN^2, 0.34 to 0.36 DN (record 0.118 to 0.130). 01:50 set (4 frames, 3.2 s): 0.084 to 0.105 DN^2, 0.29 to 0.32 DN (record 0.30 to 0.32 DN). Between the sets: 0.104 to 0.119 DN^2 (record 0.106 to 0.120); as a correlation of the shared patterns 0.99 to 1.06. Placebos: one set mirrored left to right -0.0003 to +0.0001 DN^2; shifted 16 sites within 0.0003. 01:50 set at 0.4 s: 0.070 to 0.093 DN^2.

**Wording a plan should use**

"Read noise 1.3 DN rms at ISO 100 and 2.3 DN at ISO 400; about 3.3 and 1.4 electrons with the green photon-transfer gain of 0.40 DN/e- (blue fits lower because one blue row in three holds values computed from their neighbours, not because the gain differs; ISO 400 gain interpolated). The low-noise range starts at ISO 400. A per-photosite dark pattern of 0.3 to 0.36 DN rms is common to frames taken 2.7 hours apart (correlation 1.0) and grew about 15 % in amplitude as the camera warmed; a stored map needs a fitted scale." And correct `plan-brief.md`'s 2.6 / 0.96 e- and "from ISO 800".

**Cheapest experiment that settles what remains**

Twelve capped darks at ISO 100 on another day with the camera cold, compared with tonight's 04:30 set by the same covariance (the frames are deleted at the end of the round, so keep the 04:30 mean frame). That is the only test of whether a stored map is worth building. For the special blue rows no capture is needed: map the rows from tonight's flat pairs over the whole frame (which rows, whether every site in them or some, whether the red rows have a counterpart) before the frames are deleted, and check one finished master for a twelve-row period in blue.

## Claim 5. The lamp (exposure.md section 1; photometric.md sections 2 and 5)

**Verdict, by part**

- The five figures (1.9 %, 0.10 %, 1.7 %, 0.24 %, 0.18 % rms): STAND. They reproduce exactly and the estimator is sound. (exposure.md's table still shows the fifth series as pending; its result file exists and reads 0.18 %.)
- "The wander follows switching the lamp on": OVERSTATED. The data support "unsettled twice, the second time starting at the instant of a re-light and over within 7.5 minutes". They do not support time since switch-on as the cause or the predictor of the first, much longer episode.
- Consequence (2) of the record, "managed power puts every stack inside the unstable period": NOT SUPPORTED by the round's own numbers.

**Reasons**

- The series are comparable: the same field (focus 23055), 0.4 s, ISO 800, f/8, 60 frames over 120 s each. The rms is about the series median over two minutes, slow drift included; with a line removed the five read 1.37, 0.07, 1.62, 0.23, 0.16 %, the same order. It is not flicker aliasing: a 0.4 s exposure averages 48 cycles of the 120 Hz ripple, and the six-frame sets show the same percent-level steps at 3.2 s and 1 s. It is the source, not the iris or the shutter: colour moves with the level in every series (photometric.md), and the f/5.6 chunks with no iris to re-stop wander the same (photometric.md section 2).
- The same time after switch-on gives two answers. 25 minutes after the 01:51 re-light the lamp read 1.9 %; 25 minutes after the 04:30 re-light it read 0.18 %. The first episode was already present at 01:46 to 01:48, 9 to 11 minutes after the cold start and before any off-on cycle (the six-frame flats; photometric.md's table), ran for about 100 minutes and ended between two consecutive chunks at 03:19. The second lasted between 2 and 7.5 minutes. A rule "wander follows switch-on" has to explain a factor of 13 or more in duration and does not.
- The round's own earlier stacks contradict the cold-start reading. The December 2 to 7 product stacks were lit from cold by managed power at the start of each capture and wander 0.26 to 0.31 % (photometric.md section 2), which that lane calls the lamp's quiet state. If switch-on from cold produced tonight's first episode they would show 1 to 2.6 %. So managed power does not put every stack inside an episode like tonight's.
- What is supported for the second episode. 0.10 % at 04:15; lamp off at 04:28:29 and on at 04:30:17; the series that starts one second later reads 1.7 % with jumps of 6 % and little memory from frame to frame (lag-1 0.36, where the first episode has 0.83: a different character); 0.24 % 7.5 minutes later. The onset is tied to the re-light. It is one event. The 0.24 % and 0.18 % that follow are equal within what a two-minute window gives (first and second halves of those two series read 0.30 / 0.17 and 0.22 / 0.11 %), so the "decay" is one bad sample and two calm ones.
- photometric.md's alternative (the lamp follows its supply; another load ran until 03:19) explains the first episode's abrupt end and its length better than a warm-up does, and is itself UNVERIFIED. It does not explain the onset at 04:30:17. The two records also disagree on the lamp's history (one off period 01:49 to 01:51 in exposure.md; "off and on four times between 01:48:34 and 01:50:24" in photometric.md).
- Not excluded for the residual 0.18 to 0.24 % against 0.10 %: the furnace ran from 04:34:35 to 04:37:13 and from 04:44:41, so both later series follow furnace running on the same house supply.

**Re-run**

Inline script on `exposure/results/lamp-series*-lamp.json` (G1 level of each frame over the series median; standard deviation; the same after removing a line; first differences; lag-1). Got rms 1.89 / 0.10 / 1.70 / 0.24 / 0.18 % for series 1 to 5 (record 1.9 / 0.10 / 1.7 / 0.24 %, and 0.18 % in the brief); neighbour step rms 1.11 / 0.06 / 1.94 / 0.15 / 0.10 %; lag-1 0.83 / 0.84 / 0.36 / 0.81 / 0.84. Start times from `captures.json`: 02:16:35, 04:15:27, 04:30:18, 04:37:51, 04:55:07. Independent of the lamp series: the plane-to-plane level step of the selected tiles in the dense stacks (from the `rig/m` reductions) reads 1.45 % rms for `dense-f8` (02:55 to 03:10), 0.25 % for `dense-f8-quarter` (03:36 to 03:46) and 0.15 % for `dense-f8-long` (04:00 to 04:15), which confirms the first episode was still running 64 to 79 minutes after the re-light.

**Wording a plan should use**

"The lamp was unsettled twice tonight: 1 to 2.6 % rms from at least 01:46 to 03:19 (cause not established; it began before any off-on cycle and ended within three minutes), and 1.7 % for less than 7.5 minutes straight after an off-on cycle at 04:30. Otherwise it holds 0.1 to 0.3 %. Do not switch the lamp during a session (cheap, and supported by the second episode). Measure the lamp's steadiness before a stack rather than assume a warm-up time. Correct each plane's level in software, which is needed in either case."

**Cheapest experiment that settles what remains**

One continuous series of single RAWs (0.4 s every 2 s, defocused field) for about 40 minutes with the lamp calm at the start, through three scheduled off-on cycles with off times of 10 s, 2 minutes and 20 minutes, with the plug's power reading written beside each frame. It gives the transient's length against off time three times over, and says whether the plug's power follows the level (supply) or not (lamp).

## Claim 6. Restoration at closest focus (optics.md 1.1, 1.4, 1.7, 4.1-4.3, O1-O3)

Scripts read: `optics/r1_transfer.py`, `r1_model.py`, `target_e1.py`, `delivered.py` (results in
`optics/results/`), core `optical-restore.rs` (`fit_cutoff` :389, `fit_cutoff_joint` :437,
`choose_sigma` :878). The lane scratch is deleted (renders, masters, the nine restoration dumps), so
only what `optics/results/` holds could be re-derived.

**Verdict, by part**

- "The cutoff is 12-14 % too high (0.428-0.436 against 0.382, N_eff/N = 2.30)": **STANDS WITH A STATED
  CAVEAT.** The direction stands. The size is about 10 % (7 to 14 %), and 2.30 is one lens state.
- "The default's designed noise rise in 0.30-0.50 is x5.5": **STANDS** as the engine's own design figure
  for one capture (E1). It is not a measurement of noise in the picture.
- "The Detail control does nothing there": **STANDS.**
- "The same sharpness is available at x1.6-2.1": **OVERSTATED.** Design arithmetic only, on a
  sharpness measure that cannot see what is given up, and outside two guards that O3 itself sets.
- O3 as specified: **NOT SUPPORTED as written.** Its ring bound, its acceptance thresholds and its
  "working Detail control" cannot all hold. Serious for the plan's item R3, not for R1.

**Reasons**

1. *How 2.30 was measured.* `r1_model.py` fits a straight line to the cube root of the f/11 arms'
   pooled in-focus ring power and takes its zero. One print target, one night, focus 62,600-62,774,
   green, 416 tiles. The ISO 100 arm's fit uses four rings (0.15, 0.17, 0.19, 0.25): rings 0.21 and
   0.23 fail the trust rule and the weakest ring, 0.25, passes and pins the line. The zero moves from
   0.251 to 0.275 with the choice of rings in that arm (0.265 to 0.271 in the ISO 400 arm). The record
   calls this "measured without a model", but it has no plant. Planted (a perfect lens, the record's
   object exponent, the same rings, the same line) it reads 1.6-2.3 % low: a reading of 0.270 is a
   cutoff of 0.277. Scaled to f/8 that is 0.392. The f/8 arm's own zero (0.385 in the record) reads
   0.365 to 0.402 by the span of rings and, through the same plant, stands for 0.39-0.42. The record's
   own table points the same way: with 0.382 the f/8 lens reads 1.17 times diffraction at 0.33
   cycles/px, which no lens does (the cutoff is higher or the extrapolated object is off); with 0.40 it
   reads 0.81, in line with the rings below it. The engine's own model-free reading on E1 and M1 is
   0.397 and 0.404. So the physical green cutoff at f/8 and focus 62,700 is 0.38-0.40, most likely
   0.39-0.40, and N_eff/N is 2.2-2.3.
2. *What "too high" compares, and whether the fit is a cutoff.* The engine's fit has two shape
   parameters, the cutoff and the object's exponent, and they trade: in the record's emulation the
   exponent runs to its limits (0.40 or 2.50) while the cutoff sits on the grid floor, and on E1 the
   fit takes an exponent of 1.83 where 1.2 is measured. The 0.428-0.436 is the joint fit over three
   channels. Red cannot go under the grid floor of 0.40 (verified in source, lines 396 and 447) and
   blue's short-wave tail pulls up. Green's own fit in the same logs is 0.404-0.408. The error is in
   the joint constraint and the grid floor, not in green. Lowering the floor (part of O1) may remove
   most of it; that arm was not run.
3. *A channel has no single cutoff.* Green passes roughly 500-590 nm. A planted band reads the same
   zero as its centre, but its signal ends 7 % higher (about 0.41 at f/8), which is where E1's dump
   shows green ending (0.39-0.41). A hard zero at 0.382 removes a small real tail. The design script
   itself used 0.39, not the 0.382 the specification states.
4. *Does one number transfer?* No, and the record says so: 2.30 at 62,700, about 2.12 at 56,300
   (derived by dividing three estimators by their over-read at closest focus, so not independent),
   1.39-1.51 at 22,660 (three estimators, none checked). Only the first is measured without the fit.
   The scarab on the rig sits at 56,500. The November figure (N_eff 13.1 at f/5.6, the coin stack near
   61,700) came from a spectrum fit wide open, the case this record shows to be unstable (0.460 and
   0.540 on two sweeps of one lens). It is weak support, not an independent check.
5. *x5.5.* The render log says x5.57 for E1 (x7.79 M1, x4.19 the overexposed capture). The only
   measurement in the picture is x4.2 on the 40 darkest tiles, which are not flat (E1 has no ground),
   so signal is counted as noise there. From the lane's own gain file the picture's mean power gain
   over the band on the usable tiles is 3.54. Direction it can be fooled: either way.
6. *"Same sharpness."* The functional is the designed MTF at 0.1 / 0.2 / 0.3 and the line-spread
   width, scored on the same lens table the design was made with. Today's noise in 0.30-0.50 comes
   from gain between 0.30 and 0.43. A measure that stops at 0.30 cannot see that gain go, so any
   design that cuts it reads "same sharpness, less noise". What is given up is the 0.32-0.38 band,
   where the merged signal-to-noise is 6 falling to 1. Of the two figures, x1.6 (g 0.77) is not the
   same sharpness (0.94 / 0.98 / 0.90 of today's MTF, line spread 2 % wider); x2.1 (g 0.72) is. Both
   carry a negative ring of 2.1-2.7 % against today's 0.64 %, on subjects whose glints are 40-50 times
   the body. Nothing was rendered or viewed. The one engine arm in this direction (physical cutoffs,
   Gaussian 0.85 px) measured 16 % less band power where the design said 26 %, and "cannot be told
   from the default by eye".
7. *O3's bounds against O3's predictions.* O3 skips any candidate whose ring exceeds 1.5 %. From the
   record's own table: g 0.85 has 1.48 %, g 0.77 has 2.14 %, g 0.72 has 2.66 %. So "safe" (predicted
   g 0.77) and "crisp" (g 0.64, ring 3.5 %) are both skipped, and both land on g 0.85-0.86: one design
   for both words, which is today's fault again. That design delivers 0.90 / 0.90 / 0.75 of today's
   MTF at 0.1 / 0.2 / 0.3 and a line spread 4.5-5 % wider, so it fails O3's own acceptance (width
   within 3 %, MTF at 0.2 at least 0.95 of today's, crisp and safe different bytes). The second guard,
   counting the band past the cutoff as the picture receives it, leads to the same place: 56 % of the
   0.30-0.50 band lies past 0.40, the default's measured power gain there is 1.17, so the leak alone is
   x0.66 of the budget's 1.7 and "safe" then picks g 0.87 (the record's own row for a rise of 1.0:
   0.90 / 0.89 / 0.73 of today's MTF, line spread 6 % wider). At the gain the record reports past the
   cutoff in the physical-cutoff arm (1.2-2.0 in amplitude) the leak alone is x0.9-2.5 and no
   candidate may meet "safe". How serious: the three statements "same sharpness", "ring at most 1.5 %"
   and "Detail works again" cannot all be true. The plan must choose: a ring bound near 2.7-3.5 % with
   a guard at glints, or a softer default (about 10 % less contrast at 0.2 cycles/px) with far less
   fine noise. And the leak past the cutoff must be explained before any budget is written.

**Re-run**

- `python C:\strehl-scratch\frontier\review\sections\claims-06-07-scripts\opt_check.py` (reads `optics/results/r1-transfer.json`
  and `r1-model.json`, imports `r1_model.py` and `target_e1.py`; CPU, one process).
  - f/11 cube-root zero: 0.2712 and 0.2689 (record 0.2712, 0.2689: reproduced). Other ring ranges
    from 0.15 up: 0.251-0.275 (ISO 100), 0.265-0.271 (ISO 400).
  - Plant, a perfect lens at 0.270 through the same rings and line: reads 0.2656 and 0.2639. A band of
    500-590 nm centred on 0.270: reads 0.2644, true support ends at 0.289.
  - f/8 own zero: 0.385 with the last five rings (record 0.385), 0.402 with three, 0.365 with nine. A
    plant at 0.382 reads 0.371 through the last five rings; a plant at 0.400 reads 0.384.
  - f/8 lens over diffraction by ring: 0.83-0.93 then 1.17 at 0.33 with a cutoff of 0.382; 0.69-0.91
    then 0.81 with 0.400.
  - O3 family re-made with `target_e1.py`'s own `design` and `score` on a dump synthesised from the
    record's printed signal-to-noise (the real dump is deleted): MTF, ring and width reproduce (g 0.85:
    0.712 / 0.433 / 0.158, ring 1.55 %, 2.55 px, record 0.711 / 0.433 / 0.159, 1.48 %, 2.55; g 0.72:
    ring 2.73 %, 2.43 px, record 2.66 %, 2.42). With the 1.5 % ring bound, safe and crisp both pick
    g 0.86: MTF 0.709 / 0.429 / 0.155, which is 0.90 / 0.90 / 0.75 of today's, line spread +4.5 %.
  - The noise rise itself did NOT reproduce on the synthetic dump (today's design x2.66 against the
    log's x5.57; g 0.77 x0.92 against x1.64). The ratios agree roughly (0.35-0.44 of today's against
    the record's 0.30-0.38). The absolute x1.6-2.1 is **not verified**: it needs the deleted dump.
- From `optics/results/delivered-e1.json` (ring gains, area-weighted): the default's mean power gain
  over 0.30-0.50 is 3.54, of which 0.66 comes from rings above 0.40 (56 % of the band, mean power gain
  1.17) and 0.46 from rings above 0.42, where the design is zero.
- `grep -n -i "crisp\|designed rise\|sha256" optics/results/render-log-extracts.txt`: the default
  and the crisp render of E1 both say "target 0.70 px chosen ... designed rise x5.57 -- even the widest
  target exceeds the budget" and both masters hash to `d53c9a0f...`. Source: `choose_sigma` takes the
  widest candidate when none fits.

**Wording a plan should use**

"At the lens's closest focus (62,700; one print target, one night, green) the cutoff the engine uses
is about 10 % above the physical one (7 to 14 %; physical 0.38-0.40 cycles/px at f/8, N_eff/N 2.2-2.3
at that focus position only). The default's designed noise rise in 0.30-0.50 cycles/px is x5.6 on E1
against a budget of 1.7 (x4.2-7.8 on three captures), and Detail safe and crisp give the same bytes.
By design arithmetic, not yet rendered, a target on the aperture's own curve keeps today's contrast up
to 0.30 cycles/px and today's line-spread width at roughly a third of today's designed band noise. It
gives up 0.32-0.38 cycles/px and its negative ring is four times today's (2.7 % against 0.64 %).
Under a 1.5 % ring bound the design that passes is 10 % lower in contrast at 0.2 cycles/px and 25 %
lower at 0.3 than today, and safe and crisp coincide. The ring bound and the leak past the cutoff are
open decisions; the item is not ready to build as specified."

**Cheapest experiment that settles what remains**

One unrestored master of the scarab's f/8 product stack (it has black ground and real glints; one
render with `STREHL_OPTICAL_RESTORE=off` and the dump), then the candidate responses (today's,
g 0.72, g 0.77, g 0.86) applied to its green in Python. Read three things at native crops under one
transform: noise power in 0.30-0.50 on flat ground including the band past the cutoff, the dark ring
3-8 px outside glints, and the crops side by side. That settles "same sharpness", the ring bound and
the leak in one CPU pass. The cutoff's last 4 % needs no experiment if the taper is set by measured
signal-to-noise, as O3 already proposes.

## Claim 7. Red focuses elsewhere (colour-focus.md)

Scripts read: `colour-focus/measure_rgb.py` (estimator), `analyse_rgb.py`, `fold_arms.py`,
`extract_crops.py`, `register_crops.py`, `cube_offsets.py`; per-tile fits in `colour-focus/results/`.
Tonight's dense f/8 scarab stack was re-cut and re-folded with the lane's own scripts.

**Verdict, by part**

- "At closest focus red's best focus is 47-51 lens units from green's": **STANDS**, as a property of
  the lens and the red channel under this lamp, on neutral targets, at focus 61,700-62,700.
- "Red keeps 0.77 / 0.65 of its B1 / B2 power at green's plane at f/8": **STANDS** (one stack, M1).
- "A per-cell blend toward red's own plane returns x1.11-1.27 on neutral targets": **OVERSTATED as
  worded.** x1.11-1.27 is the fixed shift, in an emulated fold, before the carried-colour finish. The
  blend returns less. On the scarab the fixed shift returns x1.05-1.10 / x1.03-1.10 and, after the
  finish, x1.03-1.06 in B1 and nothing in B2.
- "A blind fixed shift lost 12-16 % on one scarab crop": the number **STANDS** (reproduced to the
  third digit). The reading drawn from it, "a lens offset applied blindly is not safe on this
  subject", and with it the two-candidate blend as "the form to build", is **NOT SUPPORTED**: the
  loss is the start of the stack, not the scarab.

**Reasons**

1. *Lens or subject?* The two stacks that give 47-51 are neutral: M1 (PLA print and razor) has a raw
   R/G level of 0.478 (5-95 % of tiles 0.469-0.492) and the coin 0.451. Inside M1 the offset does not
   move with tile colour, red contrast share or brightness (50.0 to 52.9 units over nine sub-groups of
   236 tiles), no tile reads under 10 units, and red's peak lies 1.7-2.2 half-widths inside the run, so
   the fit is not an extrapolation. Ga against Gb reads zero and a planted three-plane shift reads back
   within 6 %. So on neutral targets the offset is the lens's. Two limits. (a) It is the offset of the
   red CHANNEL, a mixture of bands, under this lamp. (b) "Closest focus" means 61,700-62,700. At
   56,500, where the scarab sits, the offset is +33 to +37 units and is known from that coloured
   subject alone (38 tiles, R/G 0.31, 16-84 % spread 22 to 54 units in B1). The folds below show that
   the scarab's red does follow it.
2. *0.77 / 0.65.* The estimator is the cross-power of adjacent planes (noise is independent between
   planes, so it is signal only), the same for every colour, read at green's fitted focus over red's
   own peak on the same tile. The floor matters little (C/A about 2.5 %): with the floor left in, which
   is what a fold pays, the figures are 0.79 / 0.68. An independent path agrees: the engine's fold-only
   master of M1 delivers red at 0.745 / 0.676 of green's delivery. Fooled low if the run ended near
   red's peak (it does not on M1).
3. *x1.11-1.27.* In `fold_arms.py` the "shifted" arm's weights come from green plus one global offset,
   so nothing is selected on red's data, and the score is the cross-power of two folds of disjoint
   planes (even, odd), so noise and selection noise do not count. The adaptive blend's alpha is
   computed separately inside each half, so its score is not inflated by shared selection either. The
   reversed-offset placebo falls to 0.67-0.72 / 0.52-0.56, which is what the frames predict for twice
   the offset. This part is sound. What the sentence gets wrong: 1.11-1.27 is the fixed shift on five
   neutral crops of two stacks. The blend as specified (cell 16 px, power 16) was scored on three
   crops, one of them neutral (1.15 / 1.23), and its two constants were picked on those same crops. At
   power 4 the blend reads 1.10-1.11 / 1.14-1.18. After the default finish (red = green plus the 1 px
   smoothed difference) the shift reads 1.08-1.13. The fold is an emulation without pooled evidence,
   ensemble gate, hull clamp or site lift, and the registration removes one similarity per crop and
   arm, which is the part the engine would have to get right.
4. *The scarab crop that lost.* The record lists four candidate causes and settles none. It is the
   fourth, the stack's range, and it can be shown. The crop is at (2560, 7680). In 44 of its 64 blocks
   of 64 px, green's detail energy is largest on the first three planes of the stack: the surface
   there lies before the first plane (the tile fits fall about 1.5 units per pixel along that row, which
   puts the crop's right half below 56,140). There green's
   weight sits on plane 0 and the shift hands it to red's plane 2.7, further from a focus the stack
   never reached. The reversed placebo is clamped to plane 0 and so reads as today's. By quadrant: the
   one in range gains 1.08 / 1.07 with the placebo at 0.77 / 0.65; the three pinned to the first plane
   lose 11 to 38 % with the placebo at 0.94 to 1.19. The crops 256 and 512 px to the left, in range,
   gain 8-10 %; the crop 256 px to the right, wholly out of range, loses 26-33 % while its placebo
   gains. With an end rule on the shift (no shift for weight on the end plane, rising to the full
   shift over three planes) the same crop reads 1.02 / 1.02 and in-range crops are unchanged.
5. *What follows.* (a) CF1's "never worse than today at either end" is false at the start of the
   stack in the emulation's rule, which is the specification's rule. (b) The two-candidate blend was
   made "the form to build" because of this crop. On every in-range scarab crop the plain shift
   beats the blend at power 4, by 1 to 4 %. The blend costs four more red pyramids and is a selector on
   red's own energy. The evidence asks for the fixed shift with an end rule; the blend is a fallback
   arm. (c) On eight of the nine in-range scarab crops the R-G "fringe" measure RISES 3-8 % with the shift,
   where it fell 6-31 % on neutral targets: on a coloured subject it counts real colour detail, so it cannot be an acceptance
   measure there. (d) After the default finish the scarab gains x1.03-1.06 in B1 and x0.98-1.04 in
   B2: the owner will see little at 56,500.

**Re-run**

- `python C:\strehl-scratch\frontier\review\sections\claims-06-07-scripts\cf_check.py` (reads the six `colour-focus/results/*.json`
  per-tile fits; applies the record's validity rules again; CPU).
  - M1 red offset +51.1 / +52.0 units, 709 / 721 tiles (record +51.1 / +52.0, 709 / 721). By R/G
    third +50.6 / +50.8 / +52.1 (B1). Coin f/5.6 +46.9 / +46.6 (record the same).
  - M1 kept: fit 0.768 / 0.651, data with the floor out 0.776 / 0.666, data with the floor in 0.788 /
    0.677 (record 0.77 / 0.65). Implied amplitude gain 1.13 / 1.22 (record's shifted arm 1.14-1.17 /
    1.19-1.27).
  - Dense scarab f/8: +37.4 / +32.6 units, standard error 4.2 / 4.3, 38 / 37 tiles.
- Tonight's dense f/8 scarab stack (`dense-f8`, four chunks, 61 planes 12 units apart as the lane's
  cube), eleven 512 px crops. `extract_crops.work` called serially (a 30-line driver; restored RAWs in
  the review scratch, deleted at once), then per crop
  `python colour-focus/register_crops.py <crop folder> <cube.npz>`,
  `python colour-focus/cube_offsets.py <cube.npz> --share-r 0.09 --share-b 0.09 --block 128`,
  `python colour-focus/fold_arms.py <cube.npz> <out.json> --dr 2.7 --db 0.55`. Red amplitude against
  shared, B1 / B2:

  | Crop (y0, x0) | Registration residual, px | Shifted | Placebo | Adaptive, power 4 (alpha) | Shifted after the colour finish |
  | --- | --- | --- | --- | --- | --- |
  | (2560, 7680), the lane's upper crop | 0.27 | 0.879 / 0.843 (record 0.88 / 0.84) | 0.949 / 0.912 (0.95 / 0.91) | 0.998 / 0.985 (0.29) | 0.896 / 0.968 |
  | (3584, 7680), the lane's lower crop | 0.18 | 1.093 / 1.097 (record 1.09 / 1.10) | 0.760 / 0.663 (0.76 / 0.66) | 1.060 / 1.059 (0.63) | 1.050 / 0.997 |
  | (2560, 7424) | 0.19 | 1.078 / 1.063 | 0.773 / 0.689 | 1.048 / 1.034 (0.56) | 1.040 / 0.994 |
  | (2560, 7168) | 0.19 | 1.095 / 1.084 | 0.753 / 0.661 | 1.061 / 1.050 (0.57) | 1.056 / 0.997 |
  | (1536, 6272) | 0.29 | 1.050 / 1.097 | 0.808 / 0.664 | 1.044 / 1.058 (0.51) | 1.029 / 1.004 |
  | (3072, 7552) | 0.19 | 1.089 / 1.070 | 0.759 / 0.674 | 1.055 / 1.037 (0.62) | 1.048 / 0.992 |
  | (4480, 7936) | 0.17 | 1.056 / 1.032 | 0.774 / 0.688 | 1.030 / 1.007 (0.58) | 1.034 / 0.983 |
  | (3584, 7936) | 0.19 | 1.072 / 1.043 | 0.773 / 0.700 | 1.041 / 1.020 (0.54) | 1.033 / 0.989 |
  | (5760, 6144), weak signal | 0.61 | 1.073 / 1.094 | 0.760 / 0.627 | 1.044 / 1.054 (0.27) | 1.060 / 1.039 |
  | (2560, 6912), weak signal | 0.39 | 1.053 / 1.068 | 0.708 / 0.628 | 1.030 / 1.039 (0.40) | 1.036 / 1.007 |
  | (2560, 7936), nothing in focus | 0.71 | 0.740 / 0.672 | 1.040 / 1.025 | 0.979 / 0.965 (0.11) | 0.782 / 0.968 |

  Both of the lane's crops reproduce exactly, so the pipeline is the lane's.
- The upper crop taken apart (`C:\strehl-scratch\frontier\review\sections\claims-06-07-scripts\cf_ends.py`: per 64 px block the
  plane where green's band-passed energy is largest; then `fold_arms.py` on each 256 px quadrant).
  Blocks peaking on the first three planes: 44 of 64. Quadrants (blocks on the first planes; shifted;
  placebo): lower left 2 of 16, 1.079 / 1.070, 0.768 / 0.647; upper left 11 of 16, 0.888 / 0.848,
  0.972 / 0.938; lower right 15 of 16, 0.672 / 0.618, 1.012 / 1.025; upper right 16 of 16 (nothing in
  focus), 0.783 / 0.822, 1.093 / 1.185.
- The end rule (`cf_endrule.py`: `fold_arms.py` with `shift_weights` replaced so that green plane j
  moves by d x min(j / ceil(d), 1)). Upper crop 1.018 / 1.017 (was 0.879 / 0.843); its quadrants
  1.078 / 1.070, 1.004 / 1.008, 0.994 / 0.976, 0.960 / 0.881 (the last has no signal); the lane's
  lower crop 1.093 / 1.097 and (2560, 7424) 1.078 / 1.064, both unchanged.
- How these can be fooled: all crops are one stack of one beetle at one focus distance, cut where the
  tile fits found focus, in an emulated fold; the registration residual is 0.17-0.29 px a plane.

**Wording a plan should use**

"On neutral flat targets at the lens's closest focus (61,700-62,700) the red channel is sharpest 47-51
lens units from green and keeps 0.77 / 0.65 of its B1 / B2 power at green's plane at f/8 (one stack;
the engine's fold-only master agrees). At 56,500 the offset is +33 to +37 units (the green scarab). In
an emulated fold a fixed shift of green's weights returns x1.11-1.17 / x1.19-1.27 in red amplitude on
five neutral crops at closest focus and x1.05-1.10 / x1.03-1.10 on nine in-range crops of the scarab;
after the default colour finish x1.08-1.13 and x1.03-1.06 / x0.98-1.04. The shift loses, by 11 to
38 %, only where the subject lies before the stack's first plane; an end rule removes that loss in the
emulation. The first arm to build is the fixed shift with the end rule; the two-candidate blend is a
fallback. Nothing is measured in the engine."

**Cheapest experiment that settles what remains**

The same emulation with the end rule on six crops of a stack that covers its subject front to back
(the scarab's f/8 product stack, before its RAWs go), shared against shifted against reversed, scored
after the colour finish. If every crop reads at least 1.00 and the placebo falls, the blend leaves the
first build. What then remains is the engine's own alignment over three planes, which only the engine
arm can answer.

## Claim 8. Black holes (census.md 3.2, R1)

**Verdict.** The defect, the count and the cause: STANDS. "One line fixes it" and "cannot brighten the ground": STANDS WITH A STATED CAVEAT (three of them, below).

**Reasons.**

- The count is a fair estimator. A pixel counts when the developed picture is exactly (0, 0, 0) and the master's largest channel is over 5 % of the tone white. The input that would fake it is a bright speck that the ground key removed; the record's own control answers that (the counts are the same without the key and in the engine's photograph, and every hole has a non-positive luminance in the master, none is in gamut).
- The path is reachable in every default output (VERIFIED by reading). `DisplayBaseline::place` (`crates/strehl-edit/src/image.rs:92-102`) returns `[0.0; 3]` when `luma(v).max(0.0) <= 0`. It is called by `display_linear` (image.rs:426), which the SDR export uses (`export-pipeline.rs:193`), and by `developed_sample` (image.rs:385), which the HDR export uses (`export-pipeline.rs:208`). The owner delivers HDR, so the holes are in the delivered files too.
- Caveat 1, a second copy. The engine's photograph does not call `place`. It has its own `Tone::gain` (`crates/strehl-cli/src/image_out.rs:1389-1398`, used at line 1520) with the same `if l <= 0.0 { return 0.0 }`. R1 names only the strehl-edit function. The fix is two places, not one line.
- Caveat 2, the fix depends on the gamut knee. After placement the colour still has a non-positive luminance. `gamut_map` (strehl-edit `gamut.rs:114-132`, strehl-cli `image_out.rs:1440-1465`) blends toward a grey of `luma(v).clamp(0, 1)`, which is 0 for such a colour, with t = 1: black again. Only the knee before it rescues the pixel. The knee is the identity when the picture's limit is 1 or less (`gamut.rs:57-60`) and absent when the switch is off (`image_out.rs:1545`). The record's emulation (`holefix.py`) used a stand-in knee with a fixed limit of 1.6 on two crops, so it could not see this. The per-picture limit did not move under the new norm on tonight's master (1.4402137 both ways, no lattice sample entered or left the visible set): `lattice_limit` skips samples whose placed luminance is under 1/512, and the holes stay non-positive. It can move in principle, because the gain of an out-of-gamut sample with a small positive luminance changes too, and a moved limit would change in-gamut saturated colours through the knee; the acceptance check "every in-gamut byte equal" would catch it.
- The draft plan's item D1 (`docs/proposals/2026-12-image-quality-frontier/finish.md`, written while this review ran) already names both copies of the rule. It does not have the knee dependency. Its acceptance (holes to 0 on the eight pictures) would show it only if one of the eight has its knee at identity, and does not run with the knee switched off.
- Caveat 3, the ground. A fully keyed pixel is exactly zero under either norm (the desktop multiplies the sample by `1 - membership` before placement, `neighbourhood.rs:485-511`; the engine keys the finished photograph, `image_out.rs:1993`). Where the key is off, not measurable (the PLA scenes) or partial (its feather), ground noise with a non-positive luminance and one positive channel changes from black to a faint colour. The record lists this as a risk to measure; nobody measured it. "No in-gamut pixel changes" is true and does not cover these pixels (they are out of gamut by definition).
- Not checked, masters deleted: s2293 and s650 are two captures of one scarab and both read exactly 209 holes and 26 per million. Equal to the pixel on two captures is either a coincidence or one tag read the other's file. The lower end of "209 to 10 255" rests on it.
- Direction it can be fooled: the count rises with any lone out-of-gamut pixel (a blue or red photosite hit has a negative luminance too), so on a picture with few holes some are hits, not lights.

**Re-run** (reviewer's `check89.py A`: the rendering lane's Python twin `rl.py` over the whole of tonight's product master `C:\strehl-scratch\frontier\rig\out\product\master.tiff` against its `result.tiff`, a ninth picture that no lane counted; placement with the present rule and with `n = max(luma, 0.0722 max)`, then shoulder, knee, grey blend, code).

| Quantity | Number |
| --- | --- |
| Holes in the engine's photograph (bright in the master, exactly black) | 793, all with non-positive luminance, 0 in gamut |
| Emulated present chain | 793 holes; 0.29 codes rms against the photograph on 46.8 million in-gamut pixels |
| New norm, this picture's knee (limit 1.440) | 0 holes |
| New norm, knee at identity (limit 1 or less, or knee off) | 802 holes |
| In-gamut pixels the new norm changes | 0 of 60.2 million |
| The picture's knee limit, present norm and new norm (reviewer's `limit_check.py`, the product's lattice of 940 896 samples) | 1.4402137 and 1.4402137 |
| Unkeyed ground (9.85 million pixels that the key blackens) | 2 080 pixels leave black; 170 of them over 4 codes; largest 50; mean code 1.6791 to 1.6797 |

Record: 209 to 10 255 holes on eight pictures; emulation 0 holes and 0 in-gamut changes on two crops.

**Wording a plan should use.** "Pixels of exactly (0, 0, 0) inside saturated blue and violet lights: 209 to 10 255 on the eight pictures counted, 793 on a ninth. Cause: the placement gain is zero for a colour of non-positive BT.709 luminance, in `DisplayBaseline::place` and in the engine's `Tone::gain`. Placing by `max(luma, 0.0722 max)` in both removes them only while the gamut knee is active; with the knee at identity or off, the grey blend returns the same pixels black, so the blend's grey target needs the same norm. Fully keyed ground stays exactly zero. Unkeyed ground gains about 20 lone coloured pixels per million over 4 codes; its mean does not move."

**Cheapest experiment.** A branch with the three edits (`place`, `Tone::gain`, the grey target in both `gamut_map` copies); `strehl develop` one master with the knee on and with it off; `holes.py` must read 0 both times, every in-gamut byte equal, and the keyed ground's exact-zero share unchanged. An hour, no rig.

## Claim 9. Body placement (rendering.md 2, 3a, 3d, 3j, R1; census.md 3.3)

**Verdict.** OVERSTATED. The number 4.18 is right for one subject. The sentence around it is not: the gain is what any exposure increase gives, the rule darkens the third subject it was tried on, and the ground is held black only outside the key's matte.

**Reasons.**

- Estimator. "Codes per stop" is the slope of the display curve at the pixel's level: display codes per stop of a planted texture. It rewards gain and nothing else. The record's own row B (the Exposure control the owner has today, raised to the same level) reads 4.30x in the dark zone, more than the proposal's 4.18x. So 4.18x measures "+3.4 stops against today's placement on a subject that sits in the toe", not the proposed chain. The planted texture is noise free and the master's noise is lifted by the same factor, which the measure cannot see.
- The headline leaves out the cost in the same table: the bright zone falls to 0.43x and the glints to 0.26x of the default (7 % and 2 % of the subject).
- Subject selection. 4.18x is the granulate scarab, the darkest opaque subject in the corpus (+3.01 stops in master units, +3.41 against today's placement). The butterfly is 2.0x (+0.62 and +1.50 stops). The record says two more subjects were withdrawn for lack of a render lock.
- Defaults. The target 0.08 on the subject's median is the author's choice from two subjects (the record says so). On tonight's scarab (bright, evenly lit, 84 % of the frame, no dominant glints) the default already puts the subject's median at code 169, and the rule asks for 2.26 stops less than today's placement. The guard (-1 to +4.5 stops in master units) does not stop it (-0.91 in master units). Planted texture falls to 0.34x, 0.42x and 0.58x of the default in the dark, mid and bright zones. An automatic rule that can darken a correctly exposed picture by two stops is not a default. The draft plan's item D2 reports the same -2.26 stops from the same master, adds a guard (never darker than today's rule) and keeps the default off; this run reproduces its figure independently and adds the texture figures.
- "Subject median at code 1 to 47" (census.md 3.3). The low end is two pictures of a transparent wing, where the median "subject" pixel is membrane over the velvet. On opaque subjects the range is 12 to 47, and 169 on tonight's.
- The ground. In the prototype the ground is black because the picture is multiplied by the product's own matte (key-on over key-off). That holds exact zero outside the matte, as today, on the two subjects. Inside the matte's margin it holds nothing: the record's own section 3d reads the band 3 to 24 px outside the silhouette at 15.9 codes median with 99 % of it over 4 codes on the scarab (default 1.65), the same as a plain exposure raise (17.0). The record argues this band is what got the earlier body lift refused. The remedy (R1b) is not built, its best case is 8.2 codes (variant C, velvet removed everywhere), and the acceptance line "at most 9 codes" was set just above that best case. A band of 8 codes round the whole silhouette is not a pure black ground.
- A disagreement between two lanes on the same master. rendering.md says "the two masters here hold no such subject pixel" (non-positive luminance; `results/nonpositive.json`: 0 of 18.9 million on the scarab). The census counts 10 255 on that master. The cause is the rendering lane's matte: it is the ratio of two exports in which those pixels are both black, so `matte.py` returns 0 and classes every hole as ground. The proposal pictures multiply by the same matte, so they keep the holes whatever the chain does.

**Re-run.**

- Re-derived from `rendering/results/plant-transfer-scarab-c0.60.json` and `pedestal-ab-scarab.json`: A dark 7.06, B dark 30.37 (4.30x), N dark 29.69 (4.21x against 7.06; the record's 4.18 is 29.7 / 7.1). The six tiles hold 43 / 46 / 9 / 1.5 % dark / mid / bright / glint; the "56 %" in the headline is the whole subject's share, not the tiles'.
- Reviewer's `check89.py B` on tonight's product master (same construction as `pedestal_ab.py` variant N and `rim.py`; matte = the keyed engine photograph over the twin's unkeyed one; six tiles with the most subject): subject median 0.1500 master units, placed 0.383, photograph code p5 / p50 / p95 = 34 / 169 / 197; body gain to 0.08 = -0.91 stops in master units = **-2.26 stops against today's placement**; codes per stop default / proposed: dark 9.6 / 3.3, mid 36.5 / 15.5, bright 58.7 / 34.0. Ground outside the matte: median code 0.00 from 24 px out. The band 3 to 24 px out reads 3.41 codes median in today's photograph of this subject (29 % over 4 codes) and 0.65 under the proposal, because the proposal is darker here: the band follows the gain.

**Wording a plan should use.** "Putting the subject's median at 0.08 is +3.4 stops against today's placement on the granulate scarab, +1.5 on the moth and -2.3 on tonight's scarab. Displayed fine contrast in the dark zone moves by 4.2x, 2.0x and 0.34x with it, as a plain exposure change does; bright tones and glints lose (0.43x and 0.26x on the scarab). The ground outside the key's matte stays exactly zero. Inside the matte's margin the scarab's lift raises the velvet from 1.65 to 15.9 codes median; the remedy is not built and its best case is 8 codes. Body placement is a control with a suggested value, not a default, until the margin is solved on the scarab and the rule cannot lower a picture below today's placement."

**Cheapest experiment.** One lattice pass per master over the owner's library (no render): print the automatic Body gain against today's placement for every picture. The sign and spread of that column decide whether a median target can be a default at all. The band needs R1b built, which is not cheap.

## Claim 10. The gather

"The shipped butterfly master's B3 power is 14 % lower where the Catmull-Rom gather's sub-pixel phase
is a half; cubic O-MOMS on prefiltered planes removes most of it." (resample.md E3, E1, E4, E5)

**Verdict.** First half: STANDS WITH A STATED CAVEAT (one restored master, one subject, the textured
half of the single-plane blocks). Second half: STANDS WITH A STATED CAVEAT as a prediction; it is
measured on one real plane and on emulated folds, never on a master or in the engine. The side
statement "about four fifths of one plane's modulation is averaged out" is OVERSTATED: about two
thirds.

**Reasons.**

- *Is a restored master the right evidence?* For the existence and the origin of the pattern, yes. A
  restoration that is one filter for the whole frame cannot make a pattern that sits at the gather's
  predicted origin, flips sign at half phase, vanishes at quarter offsets and vanishes under the
  placement of plane k + 9. Those two controls are the right placebos and they pass. For the size,
  the worry was that the restoration's gain rises across B3 and deepens the pattern. It does not: on
  this stack the restoration's power gain is flat across B3 (1.35-1.38 in every 0.02 ring from 0.31
  to 0.49, from the fusion lane's fold-only and restored half-stack spectra), and one plane's
  predicted loss at phase (0.5, 0.5) weighted by the master's own ring spectrum is 0.519 with either
  spectrum. So 14 % is the fold's figure as well as the shipped one, provided the restoration is
  spatially uniform. A noise gate that keys on local detail could still deepen it; the fold-only
  master that was withdrawn is the check.
- *What "14 %" is.* The median `B3 / B1` power of 32 px blocks in the phase bin 1/3-1/2 on both axes
  against the bin 0-1/6: 0.858 (0.84-0.87 across the lane's block selections). Blocks are those with
  one in-focus plane in the depth map and B1 power above the median: where the pattern is least
  diluted. It is 7 % of amplitude at a period of 147 px, and the record says it cannot be seen in the
  two crops it saved. B3 block power is signal plus grain; the grain's modulation is deeper than the
  signal's, so the figure is an upper reading for detail on blocks where B3 is noise-limited.
- *The reference for beta.* The regression's predictor assumes a band spectrum of f^-2 (or flat).
  The butterfly's B3 spectrum is far steeper, so one real plane loses less at half phase than the
  predictor says at exact half phase: 0.52 of its power weighted by the master's own spectrum, and at
  least 0.48 on the real plane of E1 (T = 0.692 in amplitude), against 0.367 (f^-2) or 0.310 (flat).
  In log power the predictor is 1.4 to 1.5 times too deep, so the master carries about 0.30-0.34 of one real plane's
  modulation, not 0.22. This weakens "the engine mixes much more than the emulation" (the plant that
  calibrated the estimator at 0.83 has a 2 x 2 binned scene with another slope) and moves the
  acceptance threshold of S7.1 (0.22 to at most 0.08) by the same factor. It does not change the
  14 %.
- *Was the candidate tested on real planes?* Partly. E1 is one real butterfly plane resampled at
  known phases (O-MOMS 0.925 of B3 amplitude at half phase against 0.692) and one tile that turned
  out to be ground. E4 is nine real planes through an emulated fold, used for amplitude uniformity
  only (block ratio p10-p90 0.905-1.01 against 0.727-0.943). Every signal-to-noise or fidelity figure
  (0.30-0.76 against 0.96-1.05) is from a plant with a scene an octave coarser and an emulated fold
  that elects 1.2-1.8 planes, which the record calls an upper bound. No master, no engine render, no
  developed crop exists for O-MOMS; the pin guard, the probe change and the restoration's refit are
  untested where the two earlier kernel rounds failed.
- *"Most of it".* An independent derivation of the two kernels gives O-MOMS 0.24 to 0.35 of
  Catmull-Rom's log-power modulation between phase 0 and (0.5, 0.5), for band spectra from f^-6 to
  flat. So between two thirds and three quarters of the pattern goes on any content; "a fifth
  remains" (S7.1, "about fivefold") is E1's one tile, and on grain about a third remains. Applied
  to the master, 14 % would become about 4-5 %.
- *Direction it can be fooled.* The lock-in can only under-read through a wrong plane in the depth
  map (the plane scan bounds that) and over-read where B3 is grain. The candidate's benefit is read
  off a plant that bounds it from above; in a master that already averages two thirds of the pattern
  away the visible gain is a pattern nobody has yet seen at 100 %, plus a derived 5-7 % of B3
  signal-to-noise power.

**Re-run.**

- `python claim-10-kernel-check.py` (own derivation of `H_p(f)`, uniform band weight): Catmull-Rom
  B3 amplitude 1.000 / 0.792 / 0.557 at (0,0), (.5,0), (.5,.5); O-MOMS 1.000 / 0.911 / 0.814. Record
  (`kern.py 0`, re-run here too): 1.000 / 0.791 / 0.556 and 1.000 / 0.910 / 0.812.
- The same script, one plane's B3 power at (.5,.5) weighted by the measured ring spectrum of the
  butterfly master (fusion lane's `bfly-eng-asplaced-lag8.json`): 0.519 fold only, 0.519 restored;
  restoration power gain per ring 1.35-1.38. Not in the record.
- From `results/master-phase-bfly-def.json`: extreme bin 0.858, so 14.2 %; beta 0.219 [0.174, 0.267];
  wrong plane 0.021. `master_phase.py` itself could not be re-run (master deleted).

**Wording a plan should use.**

> In the default butterfly master the fine band's power is 14 % lower (7 % in amplitude) where the
> gather's phase is near a half than where it is near zero, on textured blocks drawn from one plane;
> the pattern has a period of about 150 px and has not been seen by eye. About a third of one
> plane's modulation survives the fold. Cubic O-MOMS on prefiltered planes is predicted to remove two
> thirds to three quarters of what survives and to return a few per cent of fine-band
> signal-to-noise; this is measured on one real plane and on emulated folds and has not been run in
> the engine, where two sharper kernels were stopped before.

**Cheapest experiment that settles what remains.** Two default renders and no code:
`master_phase.py` on the fold-only butterfly master (`STREHL_OPTICAL_RESTORE=off`, the render that
was withdrawn) and on one scarab master, with the predictor weighted by each master's own B3 ring
spectrum instead of f^-2. It says whether 14 % belongs to the fold, whether a noise-limited subject
shows it at all, and what the acceptance threshold for the O-MOMS arm should be. The second half of
the claim is only settled by arm A1 in the engine.

## Claim 11. No veil (veil.md 1.1 to 1.7)

**Verdict.** Split. The short-range result (the lens's tail 5 to 40 px beside a sharp edge is at or under diffraction) STANDS on the one subject measured. "The ground's light is the velvet's own" is true for that subject and NOT SUPPORTED as a general statement: on tonight's scarab the same test gives the scene's colour. The refusal of veil work can lean on the size (about a quarter of a percent of the frame's mean), not on the cause.

**Reasons.**

- The colour test is sound for what it can see: light that carries the frame's own colour. It was run on one subject (the old scarab, 31 % of the frame, frame mean 219 DN, ground 7 to 12 DN, so the ground is 2 to 5 % of the frame mean and any scene-proportional light of a few tenths of a percent is hidden under it).
- The record's own second subject does not fit and is set aside in one sentence. Butterfly ground B/G 0.38 to 0.42 against velvet 0.60 and scene 0.277 is a scene-coloured share of 56 to 68 % by the record's arithmetic (16 to 28 % by R/G).
- The two ratios disagree on the first subject too. At 64 to 128 photosites B/G gives a scene share of 9 % and R/G gives -3 % (0.396 against 0.401 far, scene 0.591). The "9 %, 5 %, 1 %" shares rest on one ratio.
- The test cannot see a veil of the lamp's colour (light from outside the frame). The record says so. Only a black trap in the frame can.
- The bound in 1.5 (far ground 0.24 % of the frame mean on tonight's defocused frames) is used as "at most". Three subjects read together say it is closer to a measurement: on the old scarab 0.24 % of 219 DN is 0.5 DN, the size of the scene-coloured 0.5 to 1.1 DN the record found within 500 photosites of that subject; the butterfly has more; tonight it is most of the ground.
- Direction my own check can be fooled: defocused parts of the animal inside the "ground" blocks would also carry the scene's colour, and so would velvet lit by the beetle. So the cause on tonight's subject (lens veil, defocused subject, or scene-lit ground) is not separated. A black error moves B/G here: I give it with and without the record's own -0.49 DN.

**Re-run.**

- `python veil/lit_offset.py C:\strehl-scratch\frontier\caps\stack-1796895967525-8919 --scratch <review scratch>`: far ground over frame mean 0.00242, 0.00235, 0.00240, 0.00249, 0.00245, 0.00248 on the six long frames (record 0.24 %); black error -0.490 +- 0.060 DN (record -0.49 +- 0.06). Reproduced.
- Reviewer's `ground3.py` and `ground3b.py`: the construction of `veil/ground_colour.py` (16 x 16 photosite block means per colour, ground = green under 2.5 times the 2nd percentile, rings by distance from blocks over 4 times it) on single RAW frames of tonight's scarab, f/8, 3.2 s, ISO 100 (`stack-1796904022337-8919` planes 28 and 1; one flat frame of `stack-1796895967525-8919`; frame flux colour from a 0.25 s frame; a lamp-off 3.2 s frame over the same blocks reads +0.3 DN in every colour).

| Frame | Frame mean green, DN | Scene R/G, B/G | Far ground R / G / B, DN | Ground R/G, B/G | Far ground over frame mean |
| --- | --- | --- | --- | --- | --- |
| In focus, plane 28 | 2566 | 0.339, 0.228 | 2.23 / 7.43 / 1.96 | 0.301, 0.264 | 0.29 % (0.42 % at 32 to 128 photosites) |
| In focus, plane 1 | 2581 | 0.339, 0.227 | 2.11 / 7.09 / 1.94 | 0.297, 0.274 | 0.27 % |
| Lens far from focus | 4033 | 0.361, 0.227 | 2.09 / 8.13 / 2.22 | 0.257, 0.273 | 0.20 % (0.51 % near) |
| Old scarab, record 1.2 | 320 (HDR) | 0.591, 0.149 | 2.88 / 7.17 / 4.43 | 0.401, 0.618 | 2.2 % (3.6 % near) |

  With 0.49 DN added to every colour the in-focus ground's B/G is 0.31. Against a velvet of 0.60 that is a scene-coloured share of 78 % (91 % without the black term). The ground falls from 11.9 to 6.2 DN green between 32 and 2048 photosites from the subject: a floor with a glow near the subject.
- Reviewer's `ground3c.py`, the same blocks on the exposure bracket at one position (`stack-1796898880610-8919`, f/8, ISO 100), where half a DN of black error matters less: far ground at 15 s 12.20 / 37.74 / 10.92 DN (R/G 0.323, B/G 0.289); at 4 s B/G 0.273; at 1 s 0.129 raw. With 0.49 DN added the three times agree: B/G 0.30, 0.31, 0.30 and green 2.5 to 2.6 DN per second, which is 0.29 % of the frame's 873 DN per second (0.40 % near the subject). So the ground's colour on this subject is B/G 0.30 against the scene's 0.227 and the old velvet's 0.62: about four fifths scene-coloured. The agreement across times also supports the record's -0.49 DN black error of lit frames.
- How much of tonight's body it could touch, if it lies over the body: the far ground's 7.4 DN is over 10 % of the local level on 1.9 % of subject blocks, over 5 % on 3.2 %, over 2 % on 6.2 %, under 1 % on 91 %.

**Wording a plan should use.** "The lens's tail beside a sharp edge is at or under diffraction from 5 px out (one subject, f/5.6). A smooth light of 0.2 to 0.3 % of the frame's mean lies on the ground far from the subject and 0.4 to 0.5 % near it (three frames of tonight's scarab; 0.24 % on the flat frames). On a small subject on open ground it is under the velvet's own light (old scarab: velvet 7 DN, this light about 0.5 DN, 2 % of the darkest third of the body). On a subject that fills the frame it is most of the ground's light and has the scene's colour; whether it is lens veil, defocused subject or scene-lit ground is not separated. If it lies over the body it exceeds 5 % of the level on the darkest 3 % of tonight's body and is under 1 % on 91 %. Veil subtraction stays unbuilt on size. The black point of the subject is not closed: the rendering lane withdrew its ground subtraction on the strength of the old scarab alone."

**Cheapest experiment.** A black trap in the frame beside a frame-filling subject (a hole into a closed velvet-lined box, or a card with a hole over a dark cavity), one four-shot group with the lamp as usual. The trap reads the veil directly, in colour, against the velvet beside it. The record's own reopening line (over 1 % of the frame mean) can stay.

## What a plan may lean on as it stands

Each with the limit stated in its section.

- The black holes: the defect, its cause in source, and the counts (claim 8).
- Read noise 1.3 DN at ISO 100 and 2.3 DN at ISO 400, the green gain of 0.40 DN/e-, and the low-noise range starting at ISO 400 (claim 4).
- A four-shot group takes 4T + 3.1 s from 0.4 s to 3.2 s on tonight's link, and a 3.2 s exposure in a quiet house keeps 0.98 to 0.99 of a 1 s exposure's contrast per plane below 0.25 cycles/px (claim 2).
- The five lamp figures, and "do not switch the lamp during a session" (claim 5).
- A drop of signal power at the furnace's start, at 3.2 s and, in the root's late series, at 1 s (claim 3).
- On neutral targets at closest focus red is sharpest 47 to 51 units from green and keeps 0.77 / 0.65 of its power at green's plane; a fixed shift with an end rule gains on every in-range crop tried, a little on the scarab (claim 7).
- The engine's cutoff is about 10 % above the physical one at closest focus, the default's designed fine-band rise is x5.6 against a budget of 1.7, and Detail safe and crisp give the same bytes (claim 6).
- The fold's election carries about twice the sensor-noise power of a matched estimate in the finest band on bright single-surface texture (claim 1).
- The gather prints a 14 % fine-band power pattern in the default butterfly master (claim 10).
- The lens's tail beside a sharp edge is at or under diffraction, and smooth stray light is about a quarter of a percent of the frame's mean (claim 11).

## Outside the claims

1. **Blue sites in one sensor row in six are not plain measurements** (found under claim 4). Their noise is a fifth to a quarter below photon statistics and is shared with the greens beside and above them; ordinary blue rows share nothing. The period fits phase-detect rows that the camera fills in before it writes the RAW (ARGUED, not checked against any document for this body). No record in the round knows of them. It touches the noise model for blue, blue detail in a four-shot group, every per-site statistic (hits, noisy sites, a dark map) and any lane that reads blue apart from green. Blue's fitted gain of 0.362 is an average of two kinds of row and is not a gain.
2. **Two lanes disagree about one master.** rendering.md says the scarab and butterfly masters hold no subject pixel of non-positive luminance; census.md counts 10 255 and 1 875 on the same masters. The rendering lane's matte is the ratio of two exports that are both black at those pixels, so it classes every hole as ground (claim 9).
3. **The black point of the subject is not closed.** The rendering lane withdrew its ground subtraction because the veil lane found velvet light on the old scarab. On tonight's scarab the ground's light is mostly scene-coloured (claim 11). Which it is can be read per picture from the ground's colour against the frame's.
4. **The fusion lane's score cannot be an acceptance measure alone.** Signal there is whatever two estimates of one estimator share, so a repeatable error counts as signal. By that score the plain mean of the planes in the window beats the fold in every band (claim 1).
5. **Two colour-focus statements to take out of a specification.** "Never worse than today at either end" is false at the start of a stack under the specified shift rule. The R-G fringe measure rises 3 to 8 % with the shift on eight of nine scarab crops, where it fell on neutral targets: on a coloured subject it counts real colour detail and cannot be an acceptance measure (claim 7).
6. **Copies that went stale inside the round.** `plan-brief.md` still has read noise "2.6 e- as at ISO 100; 0.96 e- from ISO 800", an overhead of "4.0 to 4.7 s", and "1.7 to 2.8 of 5.7 planes' worth". exposure.md's cadence table has a 1/4 s row (5.65 s, "a floor near 5 s") that tonight's own 1/4 s stack contradicts (4.65 s), and its lamp table still shows the fifth series as pending. rendering.md says white is placed on "the subject's 99th percentile"; the source has 99.9.

## Keep before tonight's captures are deleted

The cheapest experiments named above need data that the round's protocol deletes.

- `dense-f8` (four chunks from `stack-1796900092655-8919`) and `dense-f8-long` (`stack-1796904022337-8919`, `stack-1796904475001-8919`): claims 1, 2 and 7.
- The product stack `stack-1796903300319-8919`, with `rig\out\product\master.tiff` and `result.tiff`: claims 6, 7, 8 and 9.
- The mean frame of the 04:30 dark set (`stack-1796905771911-8919`): claim 4, the only test of a stored dark map.
- The bracket `stack-1796898880610-8919` and the flat frames `stack-1796895967525-8919`: claim 11. Small.

## Other statements to handle with care

Next after the five at the end, in no strict order.

- "3.2 s at step 13 holds 1.2 to 1.4 times as much at equal capture time", if read as a gain in the picture (claim 2). It is light per capture second through a matched-estimate ceiling; the finest band is not in the unit.
- The furnace's size and persistence, and any step from it to a shutter-time rule (claim 3). The 1 s series added during the review lost as much (0.97 / 0.89), so shutter time is not the remedy.
- "A lens offset applied blindly is not safe on this subject", and the two-candidate blend as the form to build (claim 7). The losing crop lies before the stack's first plane.
- "N_eff/N = 2.30" as a constant across focus positions (claim 6). One row measured, to about 4 %; the others derived or unverified.
- "The engine's fold is itself noisier than the prototype election, so 3.4 is conservative by that factor" (claim 1). Same split, largest where it is not noise.
- "About four fifths of one plane's modulation is averaged out" (claim 10). About two thirds.
- "One line, emulated: 0 holes" (claim 8). Three edits, and only with the knee active.
- "Default develop puts the subject median at code 1 to 47" (claim 9). 12 to 47 on opaque subjects; 169 on tonight's.
- The lower end of "209 to 10 255" holes (claim 8): two captures with exactly 209 each, not checked.

## Not reviewed

- fusion.md 3.6 (glints, two layers), 3.9 and 5.10 (added during the review), and the engine exponent arms' dark lift.
- resample.md E2 (glint ringing) beyond reading it, and the prefilter taps of S2.
- census.md beyond the holes and the tone table: the depth-edge study (D1, D2), the layered inversion, photosite hits.
- learned.md; photometric.md outside sections 2 and 5; veil.md part 2 except the black error; rig.md.
- rendering.md 3b, 3c, 3e to 3i (local Laplacian, hue, HDR, resize order, noise, camera colour, dither).
- optics.md beyond 1.1, 1.4, 1.7, 4.1 to 4.3 and O1 to O3 (the aperture comparison, the field map).
- The results the root added while the review ran: the engine pair (`rig/results-engine-pair.json`), the 1 s furnace series (`rig/results-furnace-1s.json`) and a sixth lamp series, beyond the ratios quoted under claims 2 and 3.
- No reviewer judged a picture by eye beyond one hole crop, and none looked at an HDR display.

## The five statements trusted least

Ranked by how unlikely the statement is to hold as written, then by how much of the plan stands on it.

1. **"The shipping fold carries 2.3 times (B2) and 2.9 times (B1) the noise power of a matched estimate", and the reading that goes with it: the same picture at half the noise** (fusion.md 3.5 and its result in short; plan brief point 2). Nine tenths or more of that "noise" is disagreement between disjoint plane sets. A planted stack returns the ratio with the noise removed. The lane's own windows give 1.4 to 2.9. No estimator was scored against a scene, and on a planted stack the one-pass form's error is 2 to 6 times the election's below 0.30 cycles/px. Only the finest band's factor of two survives.
2. **"The same sharpness is available at x1.6 to 2.1 of the noise", with O3's acceptance set** (optics.md 4.1, O3). Design arithmetic on a dump that is deleted, a sharpness measure that stops at 0.30 cycles/px, a negative ring four times today's on subjects whose glints are 40 to 50 times the body. O3's own 1.5 % ring bound rejects the designs that give the saving; the design that passes is softer than today and makes safe and crisp the same again. The one engine arm in this direction delivered 0.6 of the predicted saving.
3. **"The lamp's wander follows switch-on", and "managed power puts every stack inside the unstable period"** (exposure.md section 1). Twenty-five minutes after a switch-on read 1.9 % once and 0.18 % once. The long episode began before any off-on cycle and ended within three minutes. The December stacks, lit from cold by managed power, read 0.3 %.
4. **"Placing the body's median at 0.08 with the ground held black", as a default** (rendering.md R1). The rule is +3.4, +1.5 and -2.3 stops against today's placement on the three subjects measured. 4.18 times is what the Exposure control gives. The ground is black only outside the key's matte; the margin reads 15.9 codes on the scarab, the remedy is not built, and its best case is 8 codes. This is the failure the owner refused once.
5. **"The ground's 7 to 12 DN is the velvet's own light", as a general statement** (veil.md 1.2; rendering.md 3j leans on it). True on the old scarab, where the velvet outshines everything else on the ground. On tonight's scarab, which fills the frame, the same test reads the scene's colour (B/G 0.30 against 0.227 and the velvet's 0.62), at 0.2 to 0.3 % of the frame's mean. The cause there is not separated, and the measurement is the reviewer's own, unchecked.
