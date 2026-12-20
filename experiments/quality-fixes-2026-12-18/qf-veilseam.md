# Lane qf-veilseam: how the coarse levels join at a depth step (a model study)

Branch `impl/qf-veilseam`, worktree `C:\strehl-scratch\impl\wt\qf-veilseam`, base main `33d7e543d`.
A model study in Python. Nothing in the engine was edited, built, rendered or timed. Scripts, tables and
two crop strips are under [qf-veilseam/](qf-veilseam/) (`scripts/`, `tables/`, `crops/` with
`captions.txt`). Each claim carries one of five labels (MEASURED to UNVERIFIED, as the rules sheet sets).
"px" means master px unless it says plane px (1 plane px = 2 master px).

## In short

- **The picture (MEASURED on today's master, with a stand-in for the engine's data).** A post-fold
  replacement of the eye side's coarse level removes the veil beyond about 16 px from the eye's edge.
  Today's lift is +0.60 / +0.48 / +0.44 / +0.30 of the eye's level at 16 / 24 / 32 / 48 px. The form leaves
  +0.02 / -0.01 / -0.01 / -0.00, with +0.10 at 8 px. The bright side keeps 0.997 of its light. The eye
  frames' own render stands in for the engine's near-depth bin, so the coarse part of this reading is close
  to circular. The harm it shows is not: where that stand-in has the wrong depth, it punches dark holes
  beside bright granules. A 5 x 5 median on the coarse difference plus a floor removes the holes. It costs
  some of the gain at the edge: +0.11 / +0.22 at 16 / 8 px.
- **In the finished picture, as an upper bound (MEASURED, section 10).** The product's own Web and HDR
  exports were made at the owner's preset and sizes. The cured form takes out 38 to 60 % of today's light
  on the eye at 16 to 48 px. The bright side loses 0.13 %, the ground stays black and nothing far from the
  step changes. No hole beside a bright granule appears, because this picture acts only where its line is
  right.
- **The model is reproduced (VERIFIED):** 0.00350 / 0.00787 / 0.01177 at 3 / 5 / 7 levels, with a hard
  truth of 0.00367.
- **The engine's filters give the same excess (MEASURED):** 0.01186 against 0.01177 in the same crop. The
  model differs from the engine in its crop and grid, not its filter. Read pointwise in the engine's form
  (plane grid, 7 bands), the model carries 87 % of the real band lift. The "missing third" comes from the
  reviewer's metric: the model lifts its own 100..150 px baseline about twice as much as the real render.
- **A rule that holds on every planted control: the post-fold form at plane level 2 (MEASURED, plants).**
  On the eye-like rim plant it cuts the lift from +0.11 / +0.21 / +0.24 to -0.01 / -0.01 / -0.02 at
  16 / 12 / 8 plane px. It changes nothing with no step, no brightness step or a forced label on a slope.
  The ground stays black, and a hair keeps its depth. With no label it is today. It needs one thing the
  window cannot give: the near side's depth, taken from the near side's interior. With the band's
  "between" depth, the veil returns within 16 plane px.
- **Recommendation: build a CPU prototype behind a default-off switch.** It should take its label and near
  depth from the fold's own data and run on the close-up and on the five published pictures. Do not build a
  GPU form until that prototype shows the gain on a finished picture without holes (rule 57).

## Inputs and identities

The renders come from the depth window's review scratch,
`C:\strehl-scratch\impl\qf-review-depthwin\work\<name>\master.tiff`, opened read only. Each is 9504 x 6336 RGB f32 (722 614 979 bytes). SHA-256 prefixes:

| Name | What it is (the reviewer's) | SHA-256 (16) |
| --- | --- | --- |
| Coff | the close-up, window off (today) | CC01F466981193A7 |
| Cwin | the close-up, depth window on | A2F42D4C715EBA7C |
| P41to52 | frames 41..52 only (the eye's frames) | DD62189836C6CF7D |
| P10to20 | frames 10..20 (the pronotum's frames) | D10FEA2C8A358093 |
| P47 | plane 47 alone | D4E5C488B34F872A |

The stack is night 11's close-up weevil, `stack-1797591159745-115392`. The brief calls the subject "the
dragonfly"; the reviewer's data and this lane's are the weevil's eye beside its pronotum. Python 3.12.10,
numpy 2.4.4, scipy 1.17.1. The plants are synthetic, 1024 x 1024 plane px, with 32 frames at depths
0, 2, .., 62. Their noise sigma is 0.0015.

## 1. Reproducing the reviewer's model (VERIFIED)

The reviewer's `veilblend.py`, `veilabs.py` and `regveil.py` were copied into this lane's scratch unchanged
and run by `scripts/repro.ps1`. Tables: `tables/repro-*.txt`.

- veilblend n3 / n5 / n7: 0.00350 / 0.00787 / 0.01177. Hard truth 0.00367; the bright side alone 0.01173.
  These equal the review's figures.
- veilabs: Coff excess 0.01769, Cwin 0.01597, P41to52 at (+10, -4) 0.00582. These equal the review.
- **Not reproduced:** P47 at (+25, -6) reads 0.00947, not the review's 0.0059. The reading moves with the
  edge column. UNVERIFIED which is right.
- regveil, P41to52 against Coff, gives (+17, -5) over the default region and (+18, -4) on three eye regions
  (peaks 0.19 to 0.29). The review used (+10, -4). This lane's real-data form uses (+18, -4).

## 2. The engine against the model

The engine's pyramid is `crates/strehl-core/src/pyramid.rs`, with the same taps in
`crates/strehl-gpu/src/fold.wgsl`:

- REDUCE is [1,4,6,4,1]/16 with replicated borders. EXPAND has an even phase [1,6,1]/8 and an odd phase
  [1,1]/2.
- 7 bands on plane px (`DEFAULT_BANDS`).
- The base is the coarsest band's weight, REDUCEd once.
- The exponent ladder is 8, 8, 8, 8, 7.84, 5.6, 4.

`scripts/seam_lib.py` carries both operator sets. `scripts/seam_real.py` and `seam_real2.py` give
`tables/seam-real-1.txt` to `-5.txt`.

- **The same filter, the same excess (MEASURED).** In the reviewer's 400 x 512 crop at 7 levels: engine
  0.01186, reviewer's Gaussian 0.01177.
- **What does differ (MEASURED).** The reviewer's crop truncates the coarse levels to a 4 x 4 base. The engine
  folds 7 bands on plane px, which is 8 levels of reach in master px. On a 2560 px crop: master grid n7
  0.01325, n8 0.01025; plane grid, the engine's form, 0.01010.
- **Read pointwise, the model carries most of the real lift (MEASURED, DERIVED share).** On edges found once
  on the eye render and used for all arms, in the engine's form, against the hard two-truth target:

| Arm | band (16..32 px) minus hard | deep eye minus hard | bright side, mean / min |
| --- | --- | --- | --- |
| model, engine form | +0.01276 | +0.00644 | 0.964 / 0.879 |
| today (Coff) | +0.01471 | +0.00258 | 0.907 / 0.833 |
| window (Cwin) | +0.01357 | +0.00317 | 0.913 / 0.848 |

  So the model carries 87 % of today's band lift and 94 % of the window's. It lifts the deep eye twice as much
  as the real renders do. The reviewer's metric subtracts that lifted baseline, which is where its "remaining
  third" comes from (DERIVED). The model's lift, as a share of the eye's level, is +0.58 / +0.63 / +0.66 /
  +0.75 at 48 / 32 / 24 / 16 px, and +0.18 at 200 px.
- **How the metric is fooled.** The excess metric moves with the edge column and with its own baseline.
  Read on each render's own edges, today's excess is 0.0356; on common edges it is 0.0158. Pointwise
  readings against a fixed target were used for the comparisons above.

## 3. The rules tried

Each rule was tested in two places:

- **The two-truth model.** This is the reviewer's model on real data. Selection follows the true side, so it
  acts as a perfect window and tests only the joining rule.
- **The plants.** This is a Python fold close to the engine: the engine's operators, 7 bands, pooled
  evidence, the floor, the exponent ladder, the weighted base, the mean fallback and the hull clamp. It
  omits the ensemble gate, four-shot, the glint layer and restoration.

The arms:

1. **Side-restricted operators from level K.** These are an edge-stopping, normalised REDUCE and EXPAND: a
   coarse cell takes its centre's side and averages only samples of that side. They are used in both
   decomposition and collapse, so a lone image reconstructs exactly.
2. **The one-sided form.** Only the near side's operators are restricted.
3. **A cap on pyramid depth.** In the two-truth model a cap at K equals the side rule from K (VERIFIED
   numerically: K4 and K5 equal n4 and n5).
4. **The window plus either of these.** The window is selection limited to frames within +-6 of the depth
   map, as in qf-depthwin.
5. **The post-fold form (new).** The fold runs as today, and every frame's level-K Gaussian is added into a
   depth bin. After the fold, near-side cells within reach of a step take the mean level-K Gaussian of the
   frames within +-6 of the near depth. The weight is full to 128 plane px and ramps to 0 at 192 px. Today's
   finer levels are collapsed on top, then the hull clamp. The far side is left as today. In the two-truth
   model this is the cap with a per-side remainder.

### In the two-truth model on real data (MEASURED, `tables/seam-real-5.txt`)

| Arm | band minus hard | bright side mean / min |
| --- | --- | --- |
| model (today's joining) | +0.01276 | 0.964 / 0.879 |
| side K0 / K1 / K2 / K3 | -0.0002 / -0.0003 / -0.0004 / -0.0003 | 1.000 / 0.999 / 0.989 / 0.962 (min 0.828 at K3) |
| side K4 = cap n4; K5 = cap n5 | +0.0007; +0.0065 | 0.947; 0.952 |
| one-sided K2 | -0.0007 | **0.914 / 0.758** (darkens the bright side) |
| post K2 (plane level 2) | +0.00003 | 0.957 / 0.827 |

- Side K2 removes the lift beyond 4 to 8 px.
- The label misplaced, side K2. Negative means into the eye:
  - -8 to +4 px: the band stays at 0;
  - -16: a residue of +0.15 / +0.48 at 16 / 8 px;
  - +8: the eye picks up +0.001;
  - +16: back to about today (+0.0115).
- Post K2 with its label misplaced:
  - -16 px: a residue near the edge (band +0.0018);
  - +8 / +16 px: the band stays clean, but the bright side darkens to 0.927 / 0.906 (min 0.72 / 0.69).

### On the plants (MEASURED, `tables/plant-*-2.txt` to `-5.txt`)

The plants:

- **rim:** the eye-like case. A dark near surface (0.02) lies in front of a bright far one (0.10), with a
  0.24 rim at the step.
- **step:** the same without the rim.
- **ground:** a bright near surface over a black far ground.
- **nostep:** a depth step with no brightness step.
- **slope:** a smooth out-of-focus gradient with no step.
- **hair:** a thin dark line.

The near lift is a share of the near level, at 16 / 12 / 8 / 4 / 2 plane px from the step:

| Arm | rim | step (8..16 px abs) | ground: far side at 1 / 2 / 4 px (abs) |
| --- | --- | --- | --- |
| today | +0.107 / 0.209 / 0.238 / 0.253 / 0.394 | +0.0008 | +0.0130 / 0.0007 / -0.0006 |
| window | +0.153 / 0.221 / 0.270 / 0.308 / 0.372 (wn) | 0.0000 | **+0.062 at 1, +0.031 at 8, +0.011 at 16** |
| side2 alone | +0.08 to +0.22 (side2/f) | **+0.74 / +1.31 of the level at 16 / 8 px** | +0.019 / +0.016 / +0.009 at 1 / 8 / 16 px |
| win + side2 | +0.012 / -0.003 / +0.029 / +0.185 / +0.278 | clean | as the window (lights the ground) |
| wn + near2 | +0.002 / -0.022 / -0.025 / +0.068 / +0.239 | -0.0003 | +0.0131 / 0.0008 / -0.0006 |
| **post2** | **-0.008 / -0.005 / -0.020 / +0.129 / +0.316** | +0.0007 | +0.0126 / 0.0003 / -0.0006 |
| post3 | -0.033 / -0.003 / +0.006 / +0.101 / +0.283 | | |

What each rule harms, from the plants:

- **Side-restricted operators without a window make a veil of their own.** With the step cut out of the
  near side's coarse coefficients, the far frames' optical blur ramp becomes the strongest coarse energy, so
  it is selected. The joining rule cannot be separated from the selection.
- **The window lights the black ground (FAIL).** The far side's own frames carry the near object's defocus
  glow. For a bright near object the near frames are right for the far side; for a dark near object they
  are not. A two-sided rule cannot know which case it is in. The fix is to act on the near side only: wn
  (the window on near cells only) and post.
- **wn + near2** is clean on rim, step and ground. But it needs the window's depth before the fold, and its
  label cannot err into the bright side. At +4 px the rim reads +0.156 at 16 px and +0.04 at 64 px, worse
  than today.
- **post2** is clean on rim, step and ground. Its label tolerates errors into the far side on the rim and
  the step (@+4, @+8: +0.11 / +0.24 at 4 / 2 px). On the ground, @+4 lifts the ground at 1 to 2 px:
  +0.0184 / 0.0047 against today's +0.0130 / 0.0007. An error into the near side leaves a residue at the
  edge: @-4 gives +0.21 at 4 px, @-8 gives +0.20 at 8 px. So the label must sit on the edge or slightly into
  the near side by one level-K cell.
- **A wrong near depth (post2/bad):** the near cells within 16 plane px read depth 30, the "between" depth
  that the preview map reads in the close-up's band. This gives +0.18 / +0.47 / +0.80 at 12 / 8 / 4 px,
  worse than today near the edge. winbad is worse still: +1.34 / +2.49 at 4 / 2 px.

## 4. The controls

Each control was defined before the looks. Each lists its failing input, and each failing input was run.

| Control | Pass rule | Failing input (exercised) | post2 result |
| --- | --- | --- | --- |
| flat interiors first | residual high-pass rms and texture correlation unchanged | (shared by all) | unchanged to 4 decimals on every plant (MEASURED) |
| no step, no brightness difference (nostep) | max change small against noise | a real step (rim): changes 0.016 | max change 0.0100, low-pass 0.0046 against 0.0046: PASS |
| smooth gradient (slope) | low-pass of the error unchanged | the label forced to split at x 512 | with no label: identical (0.00000); forced: low-pass 0.00042 against 0.00030, max change 0.0037: PASS |
| planted step, known truth (step, rim) | near lift under 0.05 beyond 8 plane px | the near depth wrong (/bad) | rim -0.02..-0.005 beyond 8 px: PASS; /bad +0.47 at 8: fails as designed |
| bright side | no lost light, no dark rim | the label pushed into the bright side | plants: far side within 0.002 of today; real data: 0.997, but 0.976 / 0.941 at +8 / +16: label must not err that way |
| depth wrong or missing by a few px | degrades towards today | shifts of -8..+8, no label | no label = today exactly; @-4 / @-8 return today's lift near the edge only |
| black ground | ground stays black | the label into the ground (@+4); a wrong real label | plant: +0.0054 more at 1 px; real, wrong label: +0.0022 at 0..16 px with K3, +0.0001 with K4M5 floorG |
| hair (thin feature) | its depth kept | (none planted) | ratio 0.884 against today's 0.867: no harm |

How each reading can be fooled:

- **Near lift.** It reads only along rows through the step's middle third, so a harm in the corners would
  not show. It is also a ratio to a dark level, which magnifies small absolute changes.
- **Bright side.** It averages +4..+40 px, so a thin dark line would hide in it. The min is reported for
  that reason.
- **Voids.** The count only finds holes deeper than half of today's value.
- **Ground.** Pixels are kept only where today's 15 px local maximum is under 0.012, so lifts right at the
  subject are not counted.

## 5. On today's real master (MEASURED, with a stand-in)

`scripts/post_real.py` applies the post form to today's master (Coff, luma). The eye frames' render P41to52,
registered (+18, -4), stands in for the engine's near bin, at master K = 3 (8 px cells = plane level 2). The
label is per-row edges found on the eye render, rows 4060..4320, and held outside those rows. Readings are
over rows 4100..4250 (`tables/post-real-1.txt`, `voids-1.txt`, `voids-2.txt`, `ground-1.txt`):

| Arm | lift at 48 / 32 / 24 / 16 / 8 px | bright side | void px (rows 3600..4060 / 4060..4800) |
| --- | --- | --- | --- |
| today | +0.303 / 0.436 / 0.482 / 0.604 / 0.669 | 1.000 | 0 / 0 |
| window | +0.325 / 0.438 / 0.463 / 0.569 / 0.593 | 1.001 | (17 total) |
| post K3 | -0.001 / -0.007 / -0.005 / +0.023 / +0.104 | 0.997 | 2246 / 263 |
| post K3, 5 x 5 median | -0.002 / -0.009 / -0.004 / +0.113 / +0.221 | | 348 / 31 |
| post K3, median + floor | as above | | 0 / 31 |
| post K4, median + floor | -0.007 / +0.054 / +0.084 / +0.194 / +0.280 | | 0 / 0 |

- **The coarse reading is close to circular (DERIVED).** Where the weight is full, the form sets level 3 to
  the stand-in's level 3. So the lift beyond 16 px is near 0 by construction. What the reading does show is
  that today's finer levels, laid on top, add only +0.02 at 16 px and +0.10 at 8 px.
- **The voids are the real finding.**
  - Above row 4060 the held label is wrong: the eye's rim meets the black ground there, not the pronotum.
  - The stand-in is also defocused at the eye's rim; the review placed the rim at frames 36 to 39, not 41
    to 52.
  - Today's sharp granules are therefore laid on too low a coarse level, which leaves dark holes beside
    them (crop `variants-upper`, tile 2).
  - This is the plants' /bad failure, seen on real data.
  - A 5 x 5 median on the level-K difference removes most holes, because a granule's mismatch spans a few
    cells and the veil's spans many. A floor at half the near bin's expanded level removes the rest.
  - Both give back part of the gain near the edge.
- **Ground under the wrong label (MEASURED):** +0.0022 at 0..16 px from the subject with K3 (today's ground
  is 0.0052). K4 with the median and floor gives +0.0001.

## 6. The depth information the rule needs

1. **A near/far label at strong depth steps, on level-K cells (plane level 2).** It must sit on the edge or
   one cell into the near side.
   - An error of 4 to 8 px into the near side leaves today's lift within 8 to 16 px of the edge; the rule
     then degrades towards today.
   - An error into the far side darkens a bright far side on real data (0.976 at +8 px) and lifts a black
     ground slightly.
2. **The near side's depth, to +-6 frames, taken from the near side's interior.** The band's own cells read
   "between" depths (the first veil record: the depth map named frames 30 to 41 there). With that depth,
   the veil returns within 16 plane px.
3. **Which side is near.** The fold knows each frame's index, so the side whose interior has the nearer
   depth is near.

Where the engine could get them:

- **The fold's own weighted depth (ARGUED).** This is a sum of w x frame index over a sum of w at the finer
  bands, accumulated per level-K cell. It costs two scalar accumulators and is available after the fold. It
  is a regularised mean, not an argmax, so it is not used as a merge reference: it only places a label and a
  near depth, and selection is unchanged.
- **Step detection.** A jump of more than T frames across 1 to 2 cells is a step. The label then snaps to
  the luminance edge and is eroded one cell into the near side.
- **The near depth.** It is the median weighted depth of near cells 32 to 96 cells from the step, carried to
  the band by the distance transform's nearest index.
- **The preview pass is not needed.** Where the preview finds a depth (about 55 % of smooth cells), it could
  check the label. Whether the eye's dark, smooth parts give a stable weighted depth is UNVERIFIED.
- **No first pass, no second fold, no second read.**

## 7. The engine form and its price (DERIVED)

**During the fold**, for each frame, add its level-2 Gaussian into the bin for its depth. The fold already
builds that Gaussian when it builds the frame's pyramid.

- **Bins.** A bin is 4 frames wide; a 64-frame stack has 16 bins.
- **Cost.** One add of 1/16 of a plane per plane per frame: small against the pyramid build. On the GPU it is
  one more dispatch per frame, with no per-site lists, sorting or uploads.
- **Memory.** Level 2 of a 4752 x 3168 plane is 1188 x 792 cells, 3.8 MB in f32. The plane count was not
  confirmed (UNVERIFIED): 12 for the four-shot gives 16 bins x 12 planes = about 720 MB of device memory; 4
  for a single shot gives about 240 MB. Level 3 needs a quarter of that, but on the plants it gives more
  residue near the edge.
- **The depth accumulators.** Two more level-K planes: Σ w·z and Σ w.

**After the fold**, before the hull clamp and before restoration:

- Detect steps, then compute the label and its distance transform on the 0.94 M-cell grid. Find each near
  cell's depth and the mean of the bins covering +-6 frames.
- d = a x (G_near - G_today_K), then the 5 x 5 median and the floor.
- Expand d K times and add it to the collapsed output.
- The cost is a fraction of one collapse, once per run. It fits the GPU or the CPU.

**What it keeps:**

- u16 CFA storage and f32 arithmetic.
- No aligned-frame volume: bins are sums, not frames.
- Selection is unchanged, so the noise-gated averaging stays as it is. The near bin is a plain mean of the
  frames within +-6 of the near depth; frames in that range are no sharper than one another at level 2.

**Interactions not modelled (UNVERIFIED):**

- **Ensemble gate.** A rejected frame must not enter a bin. The gate's decision must therefore be known when
  the frame is added.
- **Four-shot and site lift.** Bins are per site plane. Whether site lift's shared weights matter here is
  unknown.
- **Glint layer.** Glints pasted after the fold would sit on the new coarse level; the void rule says to
  look there first.
- **Restoration.** It runs on the result.

## 8. What is not established

- **Rule 57 is not met.** No finished picture exists, at the owner's settings or export sizes. The real
  reading uses a stand-in for the near bin, and the whole-frame audit for other steps (glints, hairs, the
  ground) was not done. That needs an engine prototype.
- **The plant fold is not the engine's.** It has no ensemble gate, four-shot, site lift, glint layer or
  restoration. Its noise and blur model is simple: sigma 0.5 + 0.4 |dz| plane px with layered occlusion.
- **The eye's truth is unknown.** P41to52 is defocused at the rim. The two-truth target's hard edge is a
  model.
- **The review's P47 figure (0.0059) was not reproduced.**
- **The plane count and the stack's frame count** used in the memory price were not read from the engine.
- **Nothing on colour.** All real readings are luma.

## 9. Recommendation

Build a CPU prototype behind a default-off switch, in the following form:

- Bins of the level-2 Gaussian.
- The fold's weighted depth for the label and the near depth.
- A 5 x 5 median and a floor on the coarse difference.
- The near side only.

Judge it on the close-up's eye and on the five published pictures. The first look is whether holes appear
beside granules and glints; then measure the bright side and the ground. Do not build a GPU form until
that prototype passes rule 57.

The case for it: it is the only rule tried that is clean on every planted control, and it costs one
level-2 add per frame. It does not touch selection.

The case against it: on real data, the sign of a wrong near depth is dark holes, and that depth is exactly
what the band makes hard to know.

## 10. Rule 57: the finished picture, an upper bound (added on the root's request)

Everything here is an **upper bound**: the cured masters take the eye's coarse light from a render of the
eye's own frames (P41to52), not from the depth bins a fold would keep. Files: [qf-veilseam/rule57/](qf-veilseam/rule57/)
(`pairs/` with `captions.txt`, `tables/`); scripts `make_masters.py`, `build_catalog.py`, `desk.py`, `pairs.py`
and `hole_where.py`.

**Which picture.** Night 11's close-up of a weevil, `stack-1797591159745-115392`, master Coff (the depth window
reviewer's render, SHA-256 `cc01f466...`).

- It is **not** the published dragonfly, and it is in no published picture: the owner's catalogue (scratch
  copy) does not hold it, so it has no edits of its own.
- **Develop settings, chosen thus:**
  - the owner's GlitterWeevil develop preset (the weevil preset, as the aperture review used for the close-up);
  - applied through the control interface of a headless scratch desktop of candidate 22, as `set_adjustments`
    with its adjustments, then `adaptive_develop` at strength 1, balance;
  - the desktop measured the adaptive look on today's master and seeded the ground key when the photograph
    opened (pedestal 0.00074);
  - that saved recipe (`tables/today-recipe.json`) was copied to both cured runs, and the desktop's recipe was
    checked equal, field by field, before each export.

**The masters (MEASURED, `tables/make-masters.txt`).**

- Each is a byte copy of Coff, patched in place. "cured-plain" is the K3 form; "cured" adds the 5 x 5 median
  and the floor.
- They act only in rows 4060..4320, where the eye/bright line is known, with a 64 px taper. Changed pixels
  lie in rows 3990..4394 and columns 322..806. Outside the crop each is equal to today.
- SHA-256: today `cc01f466...`, cured-plain `c605b717...`, cured `e7b78cf9...`.

**The exports (MEASURED).**

- **Route.** Candidate 22's `Strehl.exe` (headless, never the installed one) ran on a scratch catalogue of
  three runs, with the owner's develop and export presets copied beside it. From the export presets the
  per-subject destinations and file names were dropped, so the files landed in scratch.
- **Environment.** Scratch LOCALAPPDATA and a dead-end Capture settings file. Each export was made under the
  render lock with a queue ticket, with the owner away (idle_s at least 14,000, wow 0) and 43 to 50 GB
  available. The lowest reading was 43.4 GB.
- **Presets.** `export_ticked_presets` with the owner's ticked Web and HDR presets as they stand.
- **Capture.** The capture folder listing was unchanged.
- **The first attempt** shut the desktop down before the queued batch started. It made no file and was
  fixed.

| Export | File (scratch) | SHA-256 (16) |
| --- | --- | --- |
| today HDR / Web | `veilseam close-up-result-HDR.avif` / `-Web.avif` | `73b0a8b40908ba08` / `53685c32b5d09a43` |
| cured-plain HDR / Web | `... HDR (2).avif` / `... Web (2).avif` | `696d373e6221cfb9` / `83aac58ef2255767` |
| cured HDR / Web | `... HDR (3).avif` / `... Web (3).avif` | `714eee26b3da9b01` / `740ebfa0a77b77a6` |

**Read from the decoded exports (MEASURED, `rule57/tables/exports-measured.txt`).** Luminance is in nits.
Values are taken along rows 4100..4250, at the given distance into the eye from the eye/bright edge (mean over
d +- 4 px, median over rows).

| Export | today at 16 / 24 / 32 / 48 px | cured | today over cured |
| --- | --- | --- | --- |
| HDR | 2.94 / 2.52 / 2.05 / 1.68 | 1.83 / 1.68 / 1.34 / 1.22 | +0.60 / +0.50 / +0.53 / +0.38 |
| Web | 3.15 / 2.69 / 2.10 / 1.83 | 2.13 / 1.78 / 1.43 / 1.34 | +0.48 / +0.51 / +0.47 / +0.37 |

- **What the cure removes.** It takes out 38 to 60 % of today's light in the band at 16 to 48 px. Without the
  median and floor it reads 1.80 instead of 1.83 nits at 16 px.
- **Deeper in the eye.** The cure also darkens the eye by about 0.27 nits at 96 px (about 20 % of the eye's
  level). There the eye frames' render is darker than today. This is either today's deep veil (the model
  gave +0.18 at 200 px) or the stand-in's own defocus. UNVERIFIED which.
- **Bright side:** 17.513 to 17.490 nits (HDR) and 19.362 to 19.338 (Web), +4..+40 px beyond the edge: 0.13
  % lower. In window 3, which includes 40 px of eye, the mean is 0.34 % lower. No dark rim was seen.
- **Ground:** the three ground corners are at code 0 in every channel in all six files, as today. The fourth
  corner is subject.
- **Nothing changed far from the step.**
  - HDR: outside the changed box plus 64 px, 14,686 pixels differ by at most 6 codes, all within rows
    3968..4479 and columns 320..959. This is the AV1 coding of neighbouring blocks.
  - Web: 22,933 pixels differ by at most 6 codes, all within rows 3822..5013 and columns 0..1190 in master
    px. This is the resize, the sharpening and the coding reach.
  - The far window (5) is equal.
- **Holes.**
  - The rule "under half of today, today above its 20th percentile" flags 337 px (cured) and 858 px
    (plain) in the HDR export. The largest component lies in the band itself, 20 px into the eye, where
    today's 2.2 to 2.8 nits become 1.0 to 1.3. Today's peak within 8 px there is 4 to 5 nits, so this is
    the haze removed, not a void beside a granule. A 96 px look at 4x (`look_hole.py`, scratch only) shows
    a smooth darker gap, with no edged hole.
  - Beside bright features (26 to 48 nits): plain two 4 px spots, cured none.
  - The granule voids of section 5 came from acting above row 4060, where the held line is wrong. This
    picture does not act there, so it cannot show them. The model-study crops in `crops/` show them.

**Pairs** (`rule57/pairs/`). Windows were chosen by rule on the HDR exports before looking:

- 1 and 2: the eye beside the step, the two halves of the acted rows;
- 3: the bright side;
- 4: the darkest change, cured and plain;
- 5: far from the step;
- 0: the whole step, Web only.

Each AVIF holds today's decoded codes on the left and the cured export's on the right, with an 8 px black
gap. They are at native pixels, losslessly re-encoded (CICP 9/16/0; round trip checked equal). Each PNG uses
one display transform (white at 20 nits). Seen: in windows 1, 2 and 0 the grey haze over the dark eye beside
the pronotum is gone and the granules are unchanged; windows 3 and 5 look alike.

**What is still not real:**

- The near light comes from the eye frames' render.
- The line was drawn from that render.
- Only 260 rows of the step are cured.
- No other capture was audited.

## Prior art cited

- **M87:** occlusion at depth steps.
- **ORCH-veiling 15.3:** the base from the gated mean.
- **Fact 1984:** the weighted base and pooled evidence removed glow.
- **BUILD-BLEND and BUILD-HALO:** multiresolution blending and halos.
- **The first veil record and its review** ([qf-veil.md](qf-veil.md),
  [reviews/qf-veil.md](reviews/qf-veil.md)): two thirds of the veil comes through the base, and the band's
  depth reads between the surfaces.
- **The veil-surface review** ([reviews/qf-veil-surface.md](reviews/qf-veil-surface.md)): voids at glints
  when coarse levels come from other frames than the fine ones. This lane's voids are the same mechanism.

`scripts/research.py search` and `experiments/ORCH-drift-check/prior_art.py` also flagged V-SPEED-HALO,
M121, M166, M13, M6 and BUILD-ELECT; none changes the result above. No GPL source was opened.

## Commands (run from `C:\strehl-scratch\impl\qf-veilseam\scripts`; the outputs are in `tables/`)

```text
powershell -File repro.ps1                                     # repro-*.txt
python -I seam_real.py ; python -I seam_real2.py ..\tables\seam-real-5.txt
powershell -File run-plants-2.ps1 / run-plants-3.ps1 / run-plants-4.ps1   # plant-<name>-2..4.txt
python -I plant.py slope ..\tables\plant-slope-5.txt today post2/forced
python -I post_real.py ..\tables\post-real-1.txt ..\look\post
python -I voids_look.py ..\tables\voids-1.txt ..\look\post
python -I voids2.py ..\tables\voids-2.txt ..\look\post
python -I ground_check.py ..\tables\ground-1.txt
```

`extract.py` made the luma crops (rows 2900..5460, columns 0..2560) that the real-data scripts read;
`post_real.py` adds the registered eye render. `veilblend.py`, `veilabs.py`, `regveil.py`, `veil_profile.py`
and `window.py` are the depth window reviewer's scripts, copied unchanged. Each plant run took 10 to 40 s per
arm, single process (not a timing).
