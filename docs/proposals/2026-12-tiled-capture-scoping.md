# Strehl: tiled capture, scoped (what can be shown by hand, and what waits for the XY stage)

**Status:** Investigation. Nothing here is built, and nothing was shot on the rig for it.
**Date:** 2026-12-16. **Corrected in place** the same day after an independent review; section 9 lists
every change, so nothing is rewritten silently.
**Origin:** the owner's question of the same day, verbatim: "tiled capture, sure, but how will this work
without the new rig built and the stage 2 XY plane? I would make this last if there isn't a clear path
without it. all the parts are still being delivered for the new rig stage 1 and I haven't ordered all
stage 2 parts. so there is a good amount of work left to get there..."
**Ledger row:** `frontier-tiled-capture-scoping-2026-12-16`.
**Written against:** main at `b9f826343`. First version `b89762d9e`.
**Review:** `experiments/tiled-capture-scoping-2026-12-16/review.md` on branch `impl/review-tiled-scoping`
(`385647474`), with its scripts `review/extent_check.py` and `review/recheck.py` and their outputs. Its
verdict: "The answer stands, with corrections." Items E1 to E12 below refer to it.
**Evidence:** [experiments/tiled-capture-scoping-2026-12-16/](../../experiments/tiled-capture-scoping-2026-12-16/):
`subject_extent.py` (the weevil's extent and tile counts, read from a finished picture; output
`subject-extent.txt` and `subject-extent-t008.txt`), `tile_budget.py` (the planning arithmetic, revised
after the review; output `tile-budget.txt`) and `doc_check.py` (this file's structure check).
**Labels:** the repository's. MEASURED (with where), VERIFIED, DERIVED (arithmetic on measured numbers),
ARGUED, UNVERIFIED.

## How to read this

Section 1 answers the owner's question. Section 2 says what tiling buys with this lens and what it costs,
with one table for a phone. Section 3 lists the hard parts, each with what is known, what must be measured
and the experiment that measures it. Section 4 is the by-hand path on today's rig. Section 5 is what the XY
stage must do, so stage 2's parts can be checked before they are ordered. Section 6 is prior art, section
7 the staged plan and the owner's decisions, section 8 what is not known, section 9 what the review
changed.

"Today's rig" is the printed B10 enclosure with its camera lift and the specimen on a printed pedestal
base. "Stage 1" is the rigid aluminium frame whose parts are being delivered; "stage 2" is the THK KR20 XY
stage and its batch 2 plates.

## 1. The answer

**Without the stage, one thing is cheap and clear: step 0.** One f/8 stack of part of the weevil at the
lens's closest focus, with no move, shows in your own crops whether the expected 1.7 to 1.9 times finer
detail is there (DERIVED; the one measurement, at f/5.6, read about twice). With the single-shot arm that
decision Oneshot recommends it needs about 2 to 3 hours of rig (1.1 to 1.7 hours without it), 36 to 71 GB
of disk (D: must be cleared first: it had 56 GB free), about 15 minutes of your time, and the shutter set
by hand near 2.5 s rather than the calibration's choice, which would be about 13 s at that magnification.

**If step 0 convinces, a three-tile join moved by hand can follow.** It is an attended late evening of
about 5 to 6.5 hours, with about an hour of your hands-on time in five touches of the rig, and up to about
190 GB. It answers how big the parallax between tiles is, whether the tone and the seams hold, and how
much the glints change. It is an experiment, and its result can be a 2 to 4 tile detail inset beside
today's whole-animal picture. It is not a way to make whole pictures.

**A whole weevil at closest focus stays last, with or without the stage.** It is 14 to 16 tiles, about 8
to 29 hours of capture alone, which is about 10 to 39 hours of rig with the holds' settles, and 0.4 to 1.5
TB as captured per picture (DERIVED, section 2.3 and the review). A motorised stage
removes the hand moves; it does not remove the hours, the disk, or the heating holds (one hold gives
about 75 minutes of capture). Whole-animal tiling waits for the stage **and** for answers on light,
storage and capture time.

If step 0's crops do not convince, stop: "not yet" becomes "not with this lens", and stage 2 is judged on
other grounds.

## 2. What tiling buys with this lens

### 2.1 What has been measured

The close-tile test of 2026-11-23
([results-close-tile.md](../../experiments/subject-highlights-detail-2026-11-23/results-close-tile.md),
section C1; [object-detail.txt](../../experiments/subject-highlights-detail-2026-11-23/evidence-close-tile/object-detail.txt)):

- **Magnification.** The weevil's scale lattice repeats every 42.7 px at the lens's closest focus against
  15.1 px in the morning's whole-weevil stack: 2.83 times (MEASURED). Sony specifies 2.8x for this lens with
  the 2x converter ([Sony](https://www.sony.co.uk/electronics/camera-lenses/sel100m28gm/specifications),
  [B&H](https://www.bhphotovideo.com/c/product/1924425-REG/sony_fe_100mm_f_2_8_macro.html/overview)), so the
  morning framing was about 1.0x and a closest-focus tile is about 12.6 x 8.4 mm on the subject at 1.33 um
  per photosite (DERIVED). The same 1.33 um is quoted for the razor at closest focus
  ([razor.md](../../experiments/fixes2-2026-12-09/razor.md), line 133).
- **Detail.** In both stacks half-stack signal fell to one half-stack's noise only at 0.500 cycles/px, the
  photosites' limit (MEASURED, object-detail.txt). Read as signal over noise power at one detail size on the
  subject, the close tile has 15.7 at 12 cycles per scale spacing and 3.7 at 16; the whole-weevil stack runs
  out of pixels at 7.5. At a signal over noise power of 10 the close tile reaches about 13.5 cycles per
  scale spacing against about 6.9: **1.96 times** (DERIVED by the review from the same table). The record's
  caveat: half-stack signal counts sensor pattern and election-made detail.
- **Conditions.** Both stacks were shot at f/5.6, 1/4 s (results.md, "Rig state afterwards"). At f/5.6
  the lens is aberrated at closest focus: it delivers 0.32 to 0.62 of diffraction against 0.83 to 0.93 at
  f/8 (MEASURED, [frontier capture.md](2026-12-image-quality-frontier/capture.md), C4 mechanism 1). The
  close tile also lost about two thirds of its vertical fine detail to a 0.5 px sway (MEASURED, C5), which
  later rig work no longer sees at closest focus: on 2026-12-09, 1/8 s to 1 s kept the same B1 and B2 as a
  frozen 1/30 s group, members 0.10 to 0.18 px rms (MEASURED,
  [fixes-2026-12-09/rig.md](../../experiments/fixes-2026-12-09/rig.md), section 3).
- **Aperture at closest focus.** f/8 is the best aperture there for B1 and B2: +79 % and +75 % contrast
  power over f/5.6 on a matte target (MEASURED, same record, section 2).
- **The pronotum tile's depth.** It spanned focus 62800 to 60830, 1970 units, 153 planes at step 13. At
  0.88 to 0.96 um of subject depth per focus unit at closest focus (DERIVED by the review from the
  restoration's defocus scale, restoration.md) that is about 1.9 to 2.1 mm.

No stack of a specimen at the closest focus at f/8, with today's defaults, was found in the records read
for this document (UNVERIFIED absence). That is step 0.

### 2.2 What is derived at f/8

`python experiments/tiled-capture-scoping-2026-12-16/tile_budget.py` (output `tile-budget.txt`). Inputs
and their sources are constants at the top of the script. DERIVED throughout; the chain is:

- Green diffraction cutoffs at f/8: 0.632 cycles/px for the weevil at about 1x (night 7's product render,
  its log line "G: cutoff 0.632", an engine fit) and 0.382 at closest focus. The 0.382 is the optics lane's
  physical value, not an engine fit; the restoration review reads it as 0.38 to 0.40 ("may be up to 5 %
  low", restoration.md). The 1x engine fit may itself be up to about 10 % high (frontier summary, item 5).
- From them: working f-numbers 11.1 and 18.4, object-side apertures 0.045 and 0.077. Between the two a
  pupil model N(1 + m/p) with p = 2.38 (fitted to both ends; the two ends give 2.57 and 2.18).
- **Detail.** With a cascade of diffraction and the photosite aperture taken to a transfer of 0.1, the lens
  at 0.83 to 0.93 of diffraction and a closest-focus cutoff of 0.38 to 0.40, detail ends **1.74 to 1.88
  times** finer on the subject at 2.83x than at 1x; 1.9 to 2.0 if the 1x engine cutoff is 10 % high
  (DERIVED, the review's `recheck.py` 1). The model is not checked against any measurement at f/8. The
  first version's simpler rule (0.8 of the cutoff or the pixels' limit) gave 1.73; the 1.7x and 2x rows of
  the table still use that rule (1.39 and 1.53) and are probably slightly low.
- Planes per millimetre of depth grow with the square of the object-side aperture if the planner keeps
  today's step against the depth of field: x2.93 at 2.83x. Exposure for the same brightness grows with the
  square of the working f-number: x2.74.

The 1.96 of 2.1 and the 1.7 to 1.9 here are not in conflict: f/5.6 has a higher cutoff, and at f/5.6 the
life-size stack was pixel-limited too. Step 0 measures the f/8 figure.

### 2.3 Tiles, time and disk per finished picture

**Tile counts** are DERIVED from a MEASURED pixel extent on the owner's whole-weevil picture of 2026-11-23
(the 199-plane render in the owner's Pictures folder, `strehl-1795462016034-76572-0\result.tiff`, read
only): `python experiments/tiled-capture-scoping-2026-12-16/subject_extent.py <result.tiff>`. The subject's
bounding box, set by leg tips at every threshold, is 9048 x 6048 px, 34.0 x 22.7 mm at the DERIVED 1.0x
(VERIFIED by the review's independent `extent_check.py`). On a grid over the bounding box at 25 % overlap,
14 tiles touch the subject with the grid centred, 15 with it anchored at a corner, 16 with the grid turned
(VERIFIED, same script). The body alone, legs and antennae removed, is 14.8 x 15.9 mm (the review's
measurement).

**Planes** are counted from the tool's own ends for the whole weevil at 1x: Start 24018, End 25021, step
8, 126 planes (MEASURED, rig-day8.md, part 1; night 7 gave 121). The owner said on night 7 "i'd rather have
the tool find the subject's ends". The first version used his older marks (171 planes), which make every
plane, hour and terabyte 1.36 times larger. "Planes a tile" depends on how much of the animal's depth a
tile spans, which is not measured: the middle figure assumes 60 % of the whole depth, the range 30 % to
100 %. The pronotum close tile (about 2 mm deep, about 141 planes at today's f/8 step of 14) sits between
the low and the middle figure.

**Everything else** is DERIVED by `tile_budget.py`, at the owner's own exposure style scaled for the
magnification (1 s base at 1x with highlight groups every second plane at 1/20 s and 1/200 s, as on the
host on night 7; 2.5 s, 1/8 s and 1/80 s at 2.83x), the planner's step held to the depth of field, a
four-shot group costing 4 T + 3.1 s (MEASURED, frontier summary item 3), a move and settle of 1.27 s a
plane (fitted to G1 on rig day 8: 31 planes in 884 s; the model predicts 32.7 s a plane for night 7's P
against 33.8 s measured, VERIFIED by the review), 0.129 GB a four-shot group (G1: 8.11 GB for 63 groups)
and two groups a plane on average.

| Magnification | Tiles | Finer detail than today | Planes a tile | Capture a picture | Disk a picture (as captured) |
| --- | --- | --- | --- | --- | --- |
| 1x (today) | 1 | 1 | 126 | 0.4 h | 32 GB |
| 1.7x | 4 to 6 | about 1.4 times | 144 (72 to 239) | 2.2 h (1.1 to 3.7) | 0.15 TB (0.07 to 0.25) |
| 2x | 8 to 9 | about 1.5 times | 172 (86 to 287) | 6 h (3 to 10) | 0.4 TB (0.2 to 0.67) |
| 2.83x (closest) | 14 to 16 | 1.7 to 1.9 times | 222 (111 to 369) | 15 h (8 to 29), capture only; about 10 to 39 h of rig with the holds | 0.8 TB (0.4 to 1.5) |
| 2.83x, one shot, same shutter (a quarter of the light, twice the noise) | 14 | not measured | 222 | 6 h | 0.2 TB |
| 2.83x, one shot, equal light (four times the shutter) | 14 | not measured | 222 | 13 h | 0.2 TB |

Notes on the table:

- **At the calibration's exposure** (5 s base for this weevil at 1x on night 7 and rig day 8, MEASURED;
  13 s at 2.83x) capture times are about 3.5 times longer: 27 to 89 hours a picture at 2.83x.
- **Holds.** One heating hold gives about 75 minutes of capture: the 90-minute cap counts from the first
  hold-on, includes the 15-minute settle, and is not reset by a stack that adopts the hold (MEASURED by the
  review from `frontier-impl-2026-12-10/session-hold.md`; rig-day8.md, G1 held 13:36, cap 15:06). That is
  about 250 planes at 2.5 s, or about 72 at the calibration's 13 s. A longer tile is split across holds,
  with a furnace run and a new settle between them.
- **Compacted** (the calibrated compact keeps about 0.36 of the captured size, round 4) the disk figures
  fall to about a third: 0.3 TB for the middle 2.83x case.
- **Render.** A 52-plane product stack renders in about 43 s on the GPU fold (MEASURED, frontier-impl
  README, "The final timing"). Scaling by planes is an upper bound: the 196-plane scarab first rendered in
  41 to 45 s (improvement-opportunities, section 11). Peak private memory runs 29 to 43 GB from 16 to 196
  planes, so the plane count is not the main driver, but night 7's P (41 planes with two highlight groups a
  plane) left 1.1 GB of memory available. A 200-plane tile with highlight groups (about 1,800 frames) is
  untested on this PC's 61.6 GB (UNVERIFIED; a step 0 risk).
- **The mosaic.** 14 tiles at 25 % overlap make about 30,900 x 20,600 px, 636 MP. Its linear master is
  7.6 GB in 32-bit float, its 16-bit picture 3.8 GB, at the classic TIFF limit (DERIVED).
- **The single-shot rows** are options, not measurements. A single-shot group costs about T + 1.6 s
  (MEASURED, results.md Q5). At equal light it saves 16 % of the time (14.8 s a plane against 17.7 s) and
  three quarters of the disk. At 2.83x detail ends at 0.29 to 0.31 cycles/px; one shot samples red and blue
  at 0.25, so fine colour detail would alias (ARGUED). Four-shot still gives full colour at every photosite.
  Whether a single-shot tile is visibly worse at native scale is an arm of step 0 (section 4).

### 2.4 What this says

- The gain is real but moderate at f/8: about 1.7 to 1.9 times finer detail at the closest focus, about
  1.5 times at 2x. It shows only where the picture is seen large. The owner's web preset is 2,546 px wide
  (MEASURED, [c4-pair.md](../../experiments/frontier-impl-2026-12-10/c4-pair.md), section 7); today's
  9,504 px picture is already reduced 3.7 times for it, so a tiled picture adds nothing there (DERIVED). It
  shows at full size, in prints and in zoomable views.
- The cost is set by depth, not by area. Each tile is a deeper stack in planes than the whole animal is
  today, because the depth of field falls faster than the field shrinks. That, the light, and four-shot are
  what make whole-animal tiling most of a day of capture and most of a terabyte, with or without a stage.
- 2x costs about two fifths of the time of 2.83x (6 against 15 hours) for about 1.5 rather than 1.7 to 1.9
  times the detail.
- An inset of 2 to 4 tiles at 2.83x is 1.1 to 7.3 hours and 60 to 380 GB as captured (DERIVED from the
  same rows: 33 to 109 minutes and 29 to 95 GB a tile). Two or three shallow tiles are within reach by
  hand in one evening.

## 3. The hard parts

Each part says what is known, what must be measured, and the experiment. "The pilot" is section 4.

### H1. Parallax between tiles on a deep subject

- **Known.** The lens is not telecentric. Each stacked tile is a central projection from the lens's
  entrance pupil. A sideways move of s between tiles shifts a point lying dz off the reference plane by
  s dz / D against that plane, D being the pupil's distance from the subject (DERIVED, geometry; the
  repository's October proposal,
  [multi-stack original-proposal.md](../../experiments/multi-stack-2026-10-28/original-proposal.md), "The
  focal-plane argument" and Part B). **D is not measured.** The October proposal gives distances for D of
  120 to 260 mm, for another camera body; that range is an assumption here (ARGUED). On that assumption, at
  25 % overlap (a step of 9.45 mm across and 6.3 mm down), the parallax is **27 to 59 px across and 18 to
  39 px down per millimetre of depth**, and features in one overlap of a weevil 3 to 6 mm deep can disagree
  by **80 to 350 px** (ARGUED, from the assumed D; the weevil's depth is DERIVED at 1x from a depth of
  field of about 0.26 mm per 57.5-unit sharp width, itself uncertain by a factor of 1.5).
- **Which motion.** Moving the subject and moving the camera give the same parallax: only the relative
  position matters (ARGUED, geometry). Only a turn about the entrance pupil removes it; the October proposal
  rejected that for specimens (a 5 mm deep subject tolerates 0.3 to 1.4 mm of pupil error, and internal
  focusing moves the pupil). Telecentric optics remove it by placing the entrance pupil at infinity
  ([Edmund Optics](https://www.edmundoptics.com/knowledge-center/application-notes/imaging/telecentric-design-topics/));
  that is a different lens.
- **What it means.** No single shift or similarity registers two stacked tiles. The join needs a warp that
  depends on depth, which each tile's own depth map gives: the engine writes `result.depth.tif` (a focus
  index for every 16 px cell, with its contrast; schema `strehl-depth-map-v1`, MEASURED by reading night 7's
  P render). At depth edges (a leg over the body) one tile sees surface the other does not; the seam must go
  round them.
- **The size of the depth term.** At 0.88 to 0.96 um of depth per focus unit at closest focus (DERIVED by
  the review), a 7.6 mm move and D of 120 to 260 mm, the shift per focus unit is k = 0.021 to 0.046 px, about
  0.3 to 0.65 px per plane at a step of 14 units (DERIVED).
- **To measure.** D in the shooting configuration, without focus units, and k on the subject.
- **Experiment (in the pilot).** (a) A step target: two matte cards with a step of 1 to 2 mm measured with
  calipers, at the pronotum's height, shot before and after the same move. D = s h / (difference of the two
  levels' shifts), with s the measured move and h the step; no focus units are needed. (b) On the subject,
  fit over textured overlap blocks: shift = translation + scale and rotation + k x focus index. Gates in
  section 4.4.

### H2. The lights and the glints when the subject moves

- **Known (ARGUED, geometry).** A glint sits where the surface bisects the directions to the lamp and to the
  pupil. A tile step changes the view direction by s / D, 2.1 to 4.5 degrees across on the assumed D. If
  the specimen moves under lights fixed to the enclosure, the light direction also turns, by s / L for a
  lamp L away; the heads' distance is not recorded here (UNVERIFIED). On a curved surface of 2 mm radius, a
  3-degree view change moves a glint by about 50 um, about 40 px at 2.83x (DERIVED, for illustration). The
  owner's crossed polarisers leave "few" glints (night 7, owner's words); diffuse light reduces the effect.
- **Carrying the lights does not remove it.** With lamps 100 to 250 mm away and D of 120 to 260 mm,
  carrying the lights with the specimen removes only 0.32 to 0.72 of the glint shift; the view change
  remains (DERIVED by the review, `recheck.py` 9). Moving the camera instead of the specimen has the same
  effect as carrying the lights.
- **What it means.** In an overlap, the two tiles disagree about where the glints are, and a seam must take
  each glint from one tile. Diffuse shading also changes slightly.
- **To measure.** Glint mismatch in the overlap with the specimen moved under fixed lights.
- **Experiment (in the pilot).** Count glints over 4 times the local body level (the engine's own glint
  threshold, render log "split at 4 x the local body level") in each overlap, matched within 8 px between
  tiles after the warp. Report the unmatched share and the diffuse gain ratio outside glints. The pilot has
  no arm with the lights moved, so it measures the size of the problem, not the remedy.

### H3. Registering and joining on low-texture surfaces

- **Known.** The ground is black and carries nothing to register on. Smooth cuticle carries little. The
  engine's within-stack placement already demotes groups as "offsets unmeasurable (too little scene
  structure)" (MEASURED, rig-day8.md, replay table). The repository's earlier free-framing mosaic work
  produced no qualified real mosaic: its October pilot found zero reciprocal matches on sparse focus guides
  (MEASURED, [pilot-01-diagnosis.md](../../experiments/multi-stack-2026-10-28/completion/mosaic/pilot-01-diagnosis.md);
  [checkpoint](../../experiments/multi-stack-2026-10-28/completion/mosaic/checkpoint-2026-10-29-night.md)).
  A known grid on finished stacks is the easier case.
- **Prior art.** ASHLAR scores each overlap's phase correlation against a permutation null of non-adjacent
  tiles and falls back on the recorded stage positions where an overlap is uninformative; MIST estimates the
  stage's repeatability from the pairwise translations and searches within it (section 6).
- **To measure.** The share of overlap blocks that pass a null, on the weevil and on a smooth beetle.
- **Experiment (in the pilot).** 128 px blocks with normalised cross-correlation, admitted only above the
  99th percentile of a permutation null (blocks from non-overlapping places). By hand, the ruler position
  (plus or minus 1 mm, about 750 px) is the prior; with a stage, the commanded position.

### H4. Depth: each tile's focus range and reference

- **Known.** The camera height is fixed for all tiles, so the highest point of the animal must lie at or
  beyond the lens's closest focus, and every tile stacks from its own top downward. Each tile needs its own
  Start and End. The product's whole-travel search finds them: "53 positions in 63 s" (MEASURED, night 7);
  a full calibration pass takes 414 to 455 s (MEASURED, night 7 and day 8). The lens's image scale changes
  by 12 to 18 ppm per focus unit, depending on what it is fitted on (MEASURED,
  [improvement-opportunities-2](2026-12-improvement-opportunities-2.md), section 3.4), so two tiles whose
  references sit at different focus positions differ in scale. The best-focus position moves with aperture
  (48 units at f/8 against f/5.6, MEASURED, fixes-2026-12-09/rig.md, section 2), so a tile's range must be
  found at the aperture it is shot at.
- **To measure.** Per-tile depth span in planes (this sets the table's middle column), and the scale
  difference between tiles.
- **Experiment (in the pilot).** Run the range search per tile at f/8; record planes per tile. Fit a scale
  per tile in the join and compare it with 12 to 18 ppm times the difference of the tiles' reference
  positions. One calibration sets the aperture for all tiles; the range is searched per tile, and the
  exposure is set by hand (section 4.1).

### H5. Tone and exposure agreement between tiles

- **Known.** One shutter for every tile. The lamp holds 0.1 to 0.3 % when settled and 1.7 % for some minutes
  after an off-on cycle (MEASURED, frontier summary). The restoration's fitted cutoff varies between repeat
  stacks of one band with one plan: G1 0.696 against G3 0.756 (rig-day8.md), F1 0.724 against F2 0.672
  (rig-night7.md), all MEASURED; restored sharpness would then differ across a seam. The develop places
  white, black and the ground key per picture, so separately developed tiles would not match (ARGUED from
  the render log's tone lines). Vignetting near tile edges, where the overlaps lie, is not measured at
  closest focus (UNVERIFIED).
- **What it means.** Restore every tile with one stored cutoff, join linear masters, develop once.
- **Experiment (in the pilot).** Gain ratio of the two tiles over diffuse overlap areas, as a function of
  position in each tile (this reads the fall-off). Pass line in section 4.4.

### H6. Settling after a move, and the house

- **Known.** By hand, the owner touches the rig between tiles. With managed power on (the owner's setting)
  every Start after a stack pays the camera's warm-up, 12 to 13 minutes (MEASURED, rig-day8.md, G2 and G3).
  With the furnace running every frame is smeared; frames read still about 10 minutes after it stops
  (MEASURED, rig night 4). One hold gives about 75 minutes of capture (section 2.3); each Start under a kept
  hold skips the settle (MEASURED, rig day 8 step 2) but shares the same 75 minutes. Every render reports
  the stack's stillness ("base members 0.093 / 0.044 px rms across / down", night 7's P), so settling is
  read from the data at no cost.
- **What it means.** Up to about 75 minutes of capture fits one hold (about 250 planes at 2.5 s); a longer
  tile is split across holds, with a furnace run and a new settle between them. Rig captures run late,
  after the house is asleep, and the house is held at the low set-point for most of those hours.
- **To measure.** Stillness of the first groups after a hand move.
- **Experiment (in the pilot).** Read the stillness line and the smear report for each tile's first ten
  groups against its last ten.

### H7. File sizes, export formats, and the desktop at several hundred megapixels

- **Known.** Sizes in 2.3. The desktop previews an export whole only up to 40 Mi px and falls back to its
  development tiles above that (MEASURED by reading `crates/strehl-ui/src/photo-export.rs`, line 23).
  Smoothness at 200 to 640 MP, AVIF export at that size, the develop's float buffers (7.6 GB each at 636 MP)
  and the Library's handling are not measured (UNVERIFIED).
- **To measure.** Only once a joined picture exists: interaction smoothness before and after, as AGENTS.md
  requires for desktop changes.
- **Experiment.** Not in the pilot: the pilot's inset is 2 to 4 tiles (about 90 to 190 MP), handled by the
  prototype outside the desktop.

### H8. Where in the pipeline the join belongs

Three places, in order of cost:

| Place | What it gives | Against | Label |
| --- | --- | --- | --- |
| Developed pictures | Nothing to build | Tone, white, ground key and restoration differ per tile (H5) | ARGUED |
| Linear masters, restored with one cutoff, then one develop | Joins what the engine already writes, with its depth maps; the prototype can do it | A second resampling of finished pixels, against ARCHITECTURE section 7's single resampling | ARGUED |
| Every frame folded once into one canvas through a depth field | One resampling; the pyramid blends seams (the October design) | Large engine work; the fold must work in spatial tiles to fit memory | ARGUED |

Recommendation: the prototype joins linear masters. The canvas fold is built only if the pilot shows seams
or softness the masters' join cannot remove.

### H9. Capture time, disk and heat: the practical blockers

Not about joining at all, and not solved by a stage (2.3): a whole-animal picture at the closest focus is
most of a day of capture and most of a terabyte as captured. Levers, none measured for tiling: more light
(the flash research of 2026-11-28; nothing bought), single-shot tiles (2.3; 16 % less time at equal
light), the measured-step planner (86 planes instead of 121 on night 7, MEASURED, behind a switch),
compacting during capture, a lower magnification (2x is two fifths of the time of 2.83x for 1.5 rather than
1.7 to 1.9 times the detail, DERIVED), and insets instead of whole animals.

### H10. Highlight groups per tile

- **Known.** One calibration plans the highlight ladder from one view (night 7: "the brightest subject site
  reads 22.4 times the 1.3 s full scale"). Each tile sees different glints, larger in pixels at 2.83x.
- **What it means.** A ladder planned on one tile may clip on the next. Plan it on the brightest site
  across all tiles, or let each tile's reactive group catch it (ARGUED).
- **Experiment (in the pilot).** Report clipped subject sites per tile after the ladder.

### H11. Dust

Each time the enclosure is opened, dust can settle on the felt and the subject, and it shows more at 2.83x
(ARGUED). The pilot opens it five times. Inspect the joined crops for specks that appear between tiles; the
product's dust tool exists for the result.

## 4. The by-hand path on today's rig

### 4.1 Step 0: one tile, no move

- **What.** Lower the camera on the B10 lift until the top of the weevil's pronotum is in focus at the
  lens's closest focus. Run the product's calibration at f/8 for the aperture and the range, then **set
  the shutter by hand** to 2.5 s with a ladder of 1/8 s and 1/80 s (the owner's 1 s style scaled by x2.74),
  and Start over a region of the head, pronotum and the base of a leg (a depth edge). No move, no new
  software.
- **Why not the calibration's exposure.** On this weevil the calibration chose 5 s at about 1x (MEASURED,
  night 7 and day 8): about 13 s at 2.83x, 62 s a plane, 2 to 4 holds for one tile. Thirteen-second
  four-shot groups also last about 55 s each, and the frontier found the shots of a group land further from
  their places the longer it lasts (summary item 2).
- **Single-shot arm (decision D5).** The same region again as single shots at four times each shutter
  (equal light: 10 s, 0.5 s and 1/20 s).
- **Disk first.** Captures land on D:, which had 56 GB free (MEASURED, rig-day8.md, part 0). Free D: or
  point the receiver at a drive with room before step 0.
- **Owner.** About 15 minutes to restage.
- **Rig.** About **2 to 3 hours with the single-shot arm** that decision D5 recommends (DERIVED). Without
  it: warm-up 13 minutes, hold settle 15, calibration about 7, the stack 33 to 66 minutes (111 to 222
  planes, one hold): 1.1 to 1.7 hours (1.3 to 2.1 hours with the owner's older marks, the review's
  figure). The single-shot arm adds about 0.5 to 1.2 hours and may need a second hold.
- **Disk.** **36 to 71 GB** with the single-shot arm: 29 to 57 GB for the four-shot tile plus 7 to 14 GB
  for the arm (DERIVED; 40 to 77 GB for the tile alone on the older marks).
- **Risk.** Render memory with about 1,800 frames (2.3, "Render").
- **Analysis (agent, half a day).** The C1 method of 2026-11-23 at f/8: half-stack signal over noise power
  by cycles per scale spacing, against a 1x f/8 stack of the same region (night 7's P or rig day 8's G1 if
  the region is inside their bands, otherwise a 1x band shot the same night, about 15 minutes). Native crops,
  384 px, one display transform, of the tile against the same region of the 1x picture enlarged 2.83 times
  with Lanczos, and the two at the web preset's 2,546 px. The single-shot arm the same way against the
  four-shot tile.
- **Pass line (declared before).** At a signal over noise power of 10, the tile reaches at least **1.4
  times** the cycles per scale spacing of the 1x stack (prediction 1.7 to 1.9; f/5.6 read 1.96), **and** the
  owner sees the difference in the native crops. Below 1.4 it fails; there is no grey zone. **Positive
  control, first:** the same analysis must reproduce the f/5.6 reading of 1.96 on the 2026-11-23 close tile
  and whole-weevil stack before the f/8 tile is read. **Failing input that must trip it:** each half-stack
  of the f/8 tile, separately, reduced 2.83 times and enlarged again with Lanczos must read about 1.0 and
  fail. Rule 57 is met by exactly this picture: a finished tile at the owner's settings
  against today's finished picture, at native scale and at the export sizes.

### 4.2 Step 1: the pilot (only if step 0 passes)

- **How the specimen moves.** The pedestal base (B100 or B150, a flat square plate with the felt on it)
  slides on the enclosure floor against a straight edge taped along the sensor's long axis, with a steel
  rule beside it. The felt moves with the specimen, so the ground does not change. The lights stay where
  they are (H2 measures what that costs). The camera does not move. The pads "provide a resting surface,
  not a clamp" (the owner's pedestal README), so a slide can tilt the specimen: 0.5 degrees shifts points
  by 6.6 px per mm of their height at 2.83x, 11 to 24 % of the assumed parallax (DERIVED by the review).
  The move-and-return null below measures it.
- **The moves.** Overlap 40 % for the pilot, to leave room for parallax and hand error: tile B is tile A
  moved 7.6 mm along the long axis; tile C is tile A moved 5.0 mm along the short axis (DERIVED from 12.6 x
  8.4 mm tiles). Hand accuracy is taken as plus or minus 0.5 mm (ARGUED), well inside the 5 mm overlap.
- **Stacks, in order.**
  1. A: the step 0 tile, if done the same night, or shot again.
  2. B, after the first move; range searched at f/8.
  3. A-return, the null: the base slid back to A's marks and a 40-plane band through the middle of A's
     range shot again. It tests a hand move and return, and the returned translation read against the
     ruler gives the hand's repeatability.
  4. C, after a move from A's position along the short axis.
  5. T1 and T2, the step target: the specimen lifted off, a target of two flat matte cards with a step of 1
     to 2 mm (measured with calipers) put on a stem at the pronotum's height, 10 planes at each level,
     before and after the same 7.6 mm move. Its flat levels are also the flat control: at the tiles' height
     and magnification they read the lens's distortion at the tile edges.
- **Owner.** About 15 minutes to restage, then five touches of about 5 minutes each (A to B, B back to A,
  A to C, specimen out and target in, target moved), and 15 minutes with the crops. **About an hour of
  hands-on work, spread over 5 to 6.5 hours of a late evening.**
- **Rig.** With managed power on, every Start pays the 13-minute warm-up; a tile over the 75-minute hold
  window needs a new settle. Three tiles of 33 to 66 minutes, each with about 34 minutes of warm-up, settle
  and range search, three short stacks with their warm-ups (about 57 minutes), and 35 minutes at the
  start: **about 4.9 to 6.5 hours** (DERIVED; the review's 4.5 to 6.7 hours counted the older marks and no
  extra arms).
- **Disk.** About 100 to 190 GB as captured (DERIVED; 130 to 250 GB on the older marks). Move each tile
  off D: before the next Start.

### 4.3 The prototype (outside the engine)

Python under this experiment's folder, reading only each render's `master.tiff` (linear, 32-bit float,
pre-tone, BT.709) and `result.depth.tif`. Renders use the installed CLI with every setting at its default,
except one stored restoration cutoff for all tiles.

1. Coarse placement by phase correlation on binned green, inside the window the ruler gives.
2. Block shifts (128 px, normalised cross-correlation) in the overlap, each block tagged with its median
   depth index and contrast; blocks admitted against the permutation null (H3).
3. Fit: shift = translation + scale and rotation + k x depth index, Huber-weighted. Report k, its standard
   error, and the residual.
4. Warp tile B into A's frame with the fitted field at each pixel's own depth (the depth map, interpolated);
   gain-match over diffuse overlap areas; choose the seam by least difference through the overlap, round
   depth edges and glints; feather a few pixels in linear light.
5. Develop the joined master once with one fixed tone for inspection, and cut native crops at every seam.
   The prototype's develop is for looking only; it is not the product's develop.

Controls before any reading: plant a known shift and a known depth term into a copy of A and recover both;
run the fit on A against A-return and on T1 against T2.

### 4.4 Pass and fail lines (declared before the pilot)

| Gate | Pass | Fail input that must trip it |
| --- | --- | --- |
| Parallax, step target | The two levels' shifts differ by more than 5 standard errors; D = s h / difference reported with its error (expected 33 to 71 px for a 1.5 mm step on the assumed D) | Two windows on the same level must give a difference within 2 standard errors of 0 |
| Parallax, subject | k on the moved pair exceeds 5 standard errors (expected 0.021 to 0.046 px per focus unit) | A planted depth term of known size in a copy of A must be recovered within 10 % |
| Registration | After the depth-aware fit, textured overlap blocks misregister by at most 0.3 px rms and 0.7 px at the 95th percentile | The same blocks with the depth term removed must read over 1 px rms on the moved pair, or the depth term is not shown to matter |
| Null, move and return | A against A-return: k within 2 standard errors of 0, residual at most 0.2 px rms; the returned translation reported against the ruler | A planted 0.5-degree tilt (6.6 px per mm of height) must be read as a depth term |
| Flat levels | T1 against T2, each level alone: residual after a similarity at most 0.3 px rms, else the excess is the lens's distortion and must be modelled | A planted radial term on T2 must be read |
| Tone | Diffuse overlap gain within 1 % after a single gain per tile; fall-off profile reported | A planted 3 % gain step must be found |
| Glints | Unmatched glints in overlaps reported; seams cross no glint | A glint copied into the other tile 20 px away must be counted unmatched |
| Seams | No seam visible to the owner in native 384 px crops at every seam, one display transform | A seam forced through a depth edge must be visible in the same crops |
| Costs | Planes, minutes, GB per tile, render seconds and peak memory per tile recorded | A tile without its journal times is an incomplete record, not a zero |

The subject's k and the step target's D are not compared as a gate: the comparison needs micrometres per
focus unit, which is only DERIVED (0.88 to 0.96 um). Their agreement within 30 % is reported as a check.

### 4.5 A better surface for moving by hand

Sliding a printed base on a printed floor is the crudest by-hand route. Stage 1, once built, puts the
subject over an aluminium deck (at the bottom of the camera's travel, closest focus puts the subject about
14 mm above it, the frame README), which is flatter and stiffer. A manual micrometer XY stage under the
pedestal is another by-hand route (ARGUED; not priced). Either would serve the by-hand path for insets
later; neither is needed for the pilot.

### 4.6 What the pilot does not show

- That a grid of 14 tiles can be shot unattended (it needs the stage).
- Repeatable positions, stage settling and stage heat.
- Whether carrying the lights fixes the glints (no lights-moved arm).
- The desktop at several hundred megapixels.
- Any whole-animal picture.

## 5. What the XY stage must do

So the owner can check stage 2 before ordering. Requirements are DERIVED from section 2 unless marked; the
KR20 column quotes the owner's notes (`Documents\macro-rigid-frame\v3-no-shield\README.md`, "Batch 2
against THK's catalogue", and `shopping-list.md`, section 3).

| Requirement | Value | Why | KR20 pair as noted |
| --- | --- | --- | --- |
| Travel, the weevil | 28.4 x 18.9 mm | The 4 x 4 grid at 2.83x and 25 % overlap spans 41.0 x 27.3 mm; travel is three steps (VERIFIED by the review's extent check) | 130 mm rated (plus or minus 65) |
| Travel, the largest specimens | 75 x 50 mm | A 70 mm specimen framed in 87.5 x 58.3 mm (the owner's pedestal README), less one tile | 130 mm |
| Move per tile | 9.45 mm across, 6.3 mm down; resolution 0.05 mm or better | Tile step at 25 % overlap | 1 mm lead, 0.9-degree motor: 2.5 um a full step (DERIVED) |
| Repeatability | 0.1 mm or better, approached from one side | A search window of about 75 px inside a 3.1 mm overlap; the images close the loop (MIST, ASHLAR) | 0.01 mm repeatability, 0.02 mm backlash (normal grade) |
| Holding still during a tile | No added drift or vibration over 33 to 110 minutes: RAW stillness with the stage fitted no worse than 0.10 to 0.18 px member rms at closest focus (MEASURED baseline, 2026-12-09) | The stack is long; sway was once the largest loss at this magnification | Not specified; the stack of plates above the deck is the risk (ARGUED) |
| Heat | Motors off or at reduced current during exposures | Camera heat, not the lamp, drives drift ([improvement-opportunities-2](2026-12-improvement-opportunities-2.md)); a warm motor beside the specimen would add to it (ARGUED) | Ball screw, 1 mm lead: holds position unpowered when level (ARGUED, to verify) |
| Height change over travel | 20 um or less over 30 mm | About a quarter of the 90 um depth of field at f/8 and 2.83x (DERIVED: 0.535 um / 0.077 squared); each tile's range search absorbs more, at a cost in planes | Running parallelism not specified; the owner's notes ask for tooling-plate risers |
| Orientation | X along the sensor's long side within about 1 degree, measured by image | 1 degree over 9.45 mm is 165 um, about 124 px of cross-shift that eats overlap | Set at assembly; calibrate by image (survey item R15) |
| Load | Specimen, pedestal and plate: under 1 kg; more if the lights ride on the stage | Sets nothing hard; listed so the light mounts are counted | 6,300 N static per block |
| Lights | Mounting holes for light arms on the specimen plate, so lights can ride with the specimen later | Carrying the lights removes 0.32 to 0.72 of the glint shift, not all of it (H2); the pilot does not test it | Batch 2 plates are to be redrawn after the KR20s arrive and are measured (the owner's README); the holes can be added then |
| Settling after a move | About 60 s or less to the stillness the warm-up rule accepts (ARGUED) | Small against a 33 to 110 minute tile | Not specified |
| Command | The Pi moves, waits, and confirms before each tile; homing on end stops; motors disabled during exposures; positions recorded in the capture's manifest | The images use the recorded position as the prior (ASHLAR); the camera's USB-C trigger conflict keeps any rail on the Pi (2026-11-25 rail research) | Drivers, end stops and controller not chosen (shopping list, section 4) |
| By hand | The same plan runs with no driver: the desktop says "move 7.6 mm along X" and waits for Continue | The owner's rule for equipment features: an automatic path, a by-hand path, optional parts | Not a stage property: software only |

The KR20 pair exceeds every positional requirement by a wide margin. What decides stage 2 is not
positioning but stillness, heat and height change over travel. Nothing in this document is a reason to
change the stage 2 order beyond what the owner's README already says (redraw the plates once the KR20s are
measured); adding light-arm holes then is cheap.

## 6. Prior art and products

Papers and vendor documentation; read for method only, no source code was opened.

- **Microscopy grid stitching.** MIST (Chalfoun et al., Scientific Reports 7, 2017) computes pairwise
  translations, estimates the stage's repeatability from them and constrains each pair's search to that
  window ([PMC5504007](https://pmc.ncbi.nlm.nih.gov/articles/PMC5504007)). ASHLAR (Muhlich et al.,
  Bioinformatics 38, 2022) aligns overlap strips by phase correlation after a Laplacian filter, rejects
  pairs whose score falls below a permutation null of non-adjacent tiles, solves positions over a minimum
  spanning tree and fits an affine model against the recorded stage positions; where overlaps are
  uninformative it relies on the stage positions; its benchmark overlap is 2 to 3 %
  ([PMC9525007](https://pmc.ncbi.nlm.nih.gov/articles/PMC9525007)). Both assume a translation per tile,
  which holds for thin samples under microscope objectives and does not hold for a deep subject under this
  lens (H1).
- **Tiles with extended depth of focus.** ZEISS ZEN acquires a z-stack per tile, merges each into an
  extended-depth image, then stitches; it notes the acquisition time "increases considerably" and offers a
  focus correction for uneven samples
  ([ZEISS knowledge base](https://knowledge.zeiss.com/rms/en/zen-core/toolkits-modules/acquisition-toolkits/tiles-positions/acquiring-a-tile-image-with-extended-depth-of-focus)).
  Thin samples, so no answer to parallax.
- **Telecentric optics.** An object-space telecentric lens has its entrance pupil at infinity, so a sideways
  move gives no parallax
  ([Edmund Optics, telecentric design](https://www.edmundoptics.com/knowledge-center/application-notes/imaging/telecentric-design-topics/)).
- **Panorama software.** PTGui's viewpoint correction joins images taken from different positions only where
  the subject is about flat; objects above or below the plane still show parallax
  ([PTGui tutorial](https://ptgui.com/examples/vptutorial.html)). Helicon Focus lists "Creating a
  micropanorama" from several microscope or camera images among its features
  ([Helicon features](https://www.heliconsoft.com/features)); the October proposal read its help as
  aligning by shift only.
- **Insect digitisation.** DISC3D (Ströbel et al., ZooKeys 759, 2018) turns each view's focus stack into an
  extended-depth image with a calibrated pinhole model and joins the views by structure from motion, noting
  that commercial stacking software did not handle the camera position well
  ([PMC5968080](https://pmc.ncbi.nlm.nih.gov/articles/PMC5968080)). Its answer to parallax is a 3-D model,
  not a flat mosaic.
- **Plane plus parallax and seam blending.** Sawhney (CVPR 1994) and Burt and Adelson (1983), as cited in
  the October proposal; the engine's pyramid already is the latter.
- **The lens.** 2.8x maximum with the 2x converter, minimum focus 0.26 m from the sensor
  ([Sony](https://www.sony.co.uk/electronics/camera-lenses/sel100m28gm/specifications)).
- **The stage.** THK KR catalogue figures as quoted in the owner's notes (section 5).

## 7. Staged plan, costs and the owner's decisions

| Stage | What it proves | Owner | Rig | Agent | Needs the stage |
| --- | --- | --- | --- | --- | --- |
| 0. One f/8 tile, no move, plus a single-shot arm | The gain at native scale (rule 57); planes, time, disk and render memory of a real tile; whether one shot is enough | 15 min | about 2 to 3 h and 36 to 71 GB with the single-shot arm (1.1 to 1.7 h and 29 to 57 GB without it) | half a day | no |
| 1. By-hand pilot, only if step 0 passes | Parallax size (step target) and the depth-aware fit; hand repeatability; glints under fixed lights; tone; seams; a joined inset | about 1 h over 5 to 6.5 h | 4.9 to 6.5 h, 100 to 190 GB | 2 to 3 days, then an independent review | no |
| 2. By-hand insets in the product | A guided "move by" step in the desktop (generic, no driver needed), a tile queue, the join behind a default-off switch | per inset: a few moves | 1.1 to 7.3 h an inset | 1 to 3 weeks (ARGUED) | no |
| 3. Stage-driven tiling | Pi stage driver, a tile plan from an overview, per-tile range search, compacting during capture, whole-animal mosaics | assembly of stage 2 | acceptance nights | 2 to 4 weeks (ARGUED) | yes, plus answers on light and storage |

Each stage stops if its own gate fails; nothing later is started on an argued gain.

**The owner's decisions**, each a one-word question with a recommendation:

- **D1. "Step0?"** Shoot one f/8 closest-focus tile of the weevil, no move, with the shutter set by hand
  near 2.5 s and D: cleared first. Recommended: **yes**.
- **D2. "Pilot?"** Run the by-hand pilot of section 4, only if step 0 passes its line. Recommended: **yes,
  if step 0 passes**.
- **D3. "Insets?"** Aim first for 2 to 4 tile insets of chosen regions, not whole-animal mosaics.
  Recommended: **yes**.
- **D4. "Holes?"** When the batch 2 plates are redrawn (after the KR20s arrive, as the owner's README
  already says), add mounting holes for light arms on the specimen plate. Recommended: **yes** (ARGUED:
  cheap, and it keeps the option; carrying the lights removes only part of the glint shift). The first
  version asked to hold the plates until the pilot; the review showed the pilot cannot answer the light
  question, so that recommendation is withdrawn.
- **D5. "Oneshot?"** Add a single-shot arm at equal light to step 0. Recommended: **yes**.
- **D6. "Storage?"** Buy 2 to 4 TB for whole-animal tiling now. Recommended: **no**, not before stage 2
  is in use.

## 8. What is not known

- The gain at f/8 at the closest focus on a specimen: derived (1.7 to 1.9 times), not measured. Step 0.
- The entrance pupil's distance in the shooting configuration, and how far it moves through a stack. The
  120 to 260 mm used here is an assumption. The pilot's step target measures it.
- Micrometres per lens focus unit: only DERIVED at closest focus (0.88 to 0.96 um) and at 1x (about 4.6 um,
  uncertain by 1.5 times).
- How much of the animal's depth one tile spans: the table's middle column rests on an assumed 60 %.
- The light heads' distance from the specimen, and so how far the light turns at a tile step.
- Vignetting at the tile edges at the closest focus.
- The engine's render memory with about 1,800 frames, and the desktop's smoothness at 200 to 640 MP.
- How a specimen settles, and how far it tilts, after a hand move on the printed base.
- Whether the calibration at 2.83x would really choose about 13 s (the x2.74 scaling is this document's).
- Whether the measured-step planner and the light from a future flash change the time per tile enough to
  make whole-animal tiling a one-night job.
- Whether single-shot tiles are visibly worse than four-shot tiles at the closest focus.

## 9. After the review

The independent review (`385647474`, `experiments/tiled-capture-scoping-2026-12-16/review.md` on
`impl/review-tiled-scoping`) found the answer sound and listed twelve errors. Every one is accepted and
corrected in place; none is disputed. What changed:

| Item | First version | Now |
| --- | --- | --- |
| E1 | Step 0 ran the calibration and costed the owner's 1 s style | The shutter is set by hand near 2.5 s with a 1/8 s and 1/80 s ladder; the calibration's choice (about 13 s, 62 s a plane, 2 to 4 holds) is stated (4.1) |
| E2 | "One hold covers 90 minutes"; a 45 to 90 minute tile fits one hold | About 75 minutes of capture a hold, shared by every stack that adopts it; longer tiles split across holds (1, 2.3, H6) |
| E3 | Disk to be moved "before the next session" | D: (56 GB free) must be cleared before step 0; each pilot tile moved off D: before the next Start (4.1, 4.2) |
| E4 | Pilot 3 to 5.5 h, step 0 about 1.2 h, three owner touches | Pilot 4.9 to 6.5 h on the tool's ends (the review's 4.5 to 6.7 h on the older marks), step 0 1.1 to 1.7 h (1.3 to 2.1 h), five touches with the move-and-return and the target, about an hour of hands-on time over a late evening (4.1, 4.2) |
| E5 | Weevil travel 18.3 x 12.2 mm (pixels taken for millimetres) | 28.4 x 18.9 mm; the largest-specimen travel (75 x 50 mm, from the pedestal README) was not affected; the KR20 conclusion stands (5) |
| E6 | Parallax gate through 1/k to D, which needs unknown focus units; fail input that could not trip; D range labelled DERIVED | D range ARGUED; a step target of measured height gives D without focus units; k given a size (0.021 to 0.046 px per unit) and a 5 standard error gate (H1, 4.4) |
| E7 | Flat card on the base, far below the tiles' focus | The step target's flat levels at the pronotum's height serve as the flat control (4.2) |
| E8 | Null without a move | A move-and-return null with the hand's repeatability; tilt on the pads quantified (4.2, 4.4) |
| E9 | Step 0 pass "signal above noise", which passes almost anything; gap between 1.4 and 1.2 | Threshold at a signal over noise power of 10, one line at 1.4, and a failing input (the tile reduced and enlarged) (4.1) |
| E10 | 1.73, with an error said to run the other way | 1.74 to 1.88 (1.9 to 2.0 if the 1x fit is high), not checked against an f/8 measurement (2.2) |
| E11 | Single-shot row at the same shutter, unlabelled | Labelled "a quarter of the light, twice the noise"; an equal-light row added: 16 % less time, not 60 % (2.3) |
| E12 | Tile counts called MEASURED; planes from the owner's older marks; render scaled linearly; "a third of the time"; the pronotum tile "at the low end" | Counts DERIVED from a MEASURED extent (14 to 16 by grid placement, VERIFIED); planes from the tool's ends (126), every figure about 0.74 of before; render time an upper bound; "two fifths"; the pronotum tile between the low and middle figures (2.3, 2.4) |

Added from the review's list of missing parts: render memory as a step 0 risk (2.3); highlight groups per
tile (H10); dust (H11); a better by-hand surface (4.5); ZEISS tiles with extended depth of focus (6);
export and float buffers at 636 MP (H7). Decisions: D2 is now conditional on step 0; D4 "Hold" (hold the
batch 2 plates until the pilot) is withdrawn as beyond the evidence and replaced by "Holes"; the
single-shot arm (D5) moved from the pilot to step 0.
