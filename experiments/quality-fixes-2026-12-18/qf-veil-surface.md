# Lane qf-veil-surface: step 0 of the veil route (depth surface, matte, composite), outside the engine

Branch `impl/qf-veil-surface` from `bd91a8fc3`. Ledger row `quality-fixes-qf-veil-surface-2026-12-19`. Scripts,
points, hand readings and tables under [qf-veil-surface/](qf-veil-surface/); the owner pair in
[qf-veil-surface/owner-pairs/](qf-veil-surface/owner-pairs/) with `captions.txt`. Labels: MEASURED, VERIFIED,
DERIVED, ARGUED, UNVERIFIED. Research only: nothing here goes into the engine. No timings.

## In short

- **(a) The measure** is in the round's veil script (`qf-veil/scripts/veil_profile.py`, `common_edge`), with a
  driver that builds the reference from the near surface's own frames chosen by evidence. It fails today's fold
  (lift +0.21 / +0.24 / +0.30 / +0.42 / +0.50 / +0.62 at 80 / 64 / 48 / 32 / 24 / 16 master px) and a planted
  veil (reads its amplitude to 0.001); it passes the placebo (0) and the eye's own frame (+0.03 to +0.09).
- **(b) The surface passes on all three subjects**, the held-out one included: close-up 20 / 20 points and 5 / 5
  ground; scarab 15 / 15 and 4 / 4; the glittering weevil (held out, run once) 17 / 18 and 3 / 3. One weevil point
  sits on a bokeh ring 56 frames (2.3 T) in front; no point is more than 3 T in front. Two variants, the second
  after a ground failure on the close-up. Caveat: a raw evidence argmax also passes the points, so the points test
  depth, not coherence; coherence shows in the maps and in the matte.
- **(c) The composite meets every pass line.** On the close-up the eye's lift on common edges falls to +0.03 /
  +0.04 / +0.04 / +0.07 / +0.07 / +0.08 (pass line a third of today's or 0.05); hairs 0.99 to 1.01; the ground,
  the bright side of the edge and the club unchanged. On the weevil and the scarab it changes almost nothing (no
  step there meets the matte's rule): no voids, hairs 1.00, ground unchanged. One change at another depth step on
  the close-up (a defocused seta's glow narrowed on one side) is flagged, faint at native scale.
- **Worth funding: yes, with two conditions** (below). Engine size about 8 days (7 to 10).

## Pass lines, written before any run of the surface or the composite

Committed in `90eaa067a` at 00:16 on 2026-12-19, before the first dump of this lane existed (00:19) and before
`surface.py` or `composite.py` had read any dump. Unchanged since.

**Held out: the glittering weevil (107MSDCF).** Tuning, if any, only on the close-up and the scarab.

**(b) The surface**, against single planes read by hand at points chosen before the surface was run (about 20 a
subject; categories: the near surface's margin at a depth step, hairs over deeper surfaces, glints, plain surface,
ground). Each point is read as a range of frames [lo, hi] that look sharp, from a montage of every n-th frame (n
is the montage step: 1 on the close-up, 2 on the scarab, 4 on the weevil).

- A surface point passes if the surface's depth lies in [lo - n, hi + n]. A subject passes if at least 80 % of its
  surface points pass.
- Ground points pass if the matte there is 0 (no near layer). All must pass.
- The weevil, the bokeh test: no point on the elytron (glints, plain, gaps) may have a depth more than 3 T in front
  (higher frame) of its hand reading, T the stack's measured depth of field in frames.
- The eye's margin on the close-up: the matte must mark the eye's side of the edge (alpha over 0.5) at the margin
  points, and the eye's depth there must lie in the eye's own range.

**(c) The composite**, read with the common-edge measure on dump rebuilds (the eye against the eye's own frames):

- The band: the composite's lift at every distance 16 to 80 master px at most a third of today's lift there, or
  0.05, whichever is larger.
- Hairs: band-pass contrast and ridge of every hair window at least 0.95 of today's.
- Glitter: no black voids round glints (eye, at 4x, on the weevil's arm-4 places), and the mean of the weevil's
  dark windows within 0.9 to 1.1 of today's.
- The ground: mean and 99th percentile within 1e-4 linear-equivalent of today's (unchanged where alpha is 0).
- No new edge along other depth steps: the bright side of the eye's edge within 0.95 to 1.05 of today's at 4 to 40
  master px, and no visible new edge in the crops of the other subjects' depth steps.

## Data

Region dumps with the engine's diagnostic (`STREHL_DEPTH_STEP_DUMP`, prototype off; this branch rebuilt, exit 0,
"Compiling strehl-core"), each with its master byte-identical to the plain render (`results/renders.txt`):

| Subject | Render | Fold | Regions (plane px) | Master |
| --- | --- | --- | --- | --- |
| close-up weevil, night 11 product stack | member-1, restoration off, CPU (dump) | 64 frames | eye and pronotum `200,1900,400,560`; antenna club `360,800,400,460` | `090726b8` (= the GPU render) |
| glittering weevil 107MSDCF (held out) | single shot, CPU (dump) | 299 frames | elytra `1790,1020,775,515`; tibia `620,1055,90,90`; tarsus `255,295,280,200` | `20e5e81d` (= base candidate 19) |
| green scarab `stack-1796268703331-23913` | member-1, restoration off, CPU (dump) | 182 frames | elytral rim over a leg and ground `2000,2100,600,450`; tibia with setae `3150,500,500,450` | `14b1de53` (= the GPU render `sc-m1-overview`) |
| close-up, owner's settings | four-shot, restored, GPU | | (for the pair only) | `9c4616c7` (= today) |

## (a) The measure

`veil_profile.common_edge(test, ref, ...)`: the edge is found per row on the **reference** only (the old rule:
largest rise, dark side left), both arrays are read at the same columns, and lift(d) = (test - ref) / ref's level
100-150 master px into the dark side, median over rows. The driver
[`measure_common.py`](qf-veil-surface/scripts/measure_common.py) builds the reference from a dump: the fold
rebuilt from the near surface's own frames, chosen from the evidence (every frame between the first and last whose
mean level-1 evidence over the near surface's interior reaches half its peak; on the close-up frames 40-55, peak
48). Controls (MEASURED, `results/measure-controls-closeup.txt`):

| Input | 80 | 64 | 48 | 32 | 24 | 16 | Must |
| --- | --- | --- | --- | --- | --- | --- | --- |
| placebo (reference against itself) | 0 | 0 | 0 | 0 | 0 | 0 | read 0: **pass** |
| planted veil 0.5 exp(-d / 20 px) | 0.009 | 0.020 | 0.045 | 0.101 | 0.151 | 0.225 | read 0.009 / 0.020 / 0.045 / 0.101 / 0.151 / 0.225: **pass** |
| today's fold (the defect) | +0.21 | +0.24 | +0.30 | +0.42 | +0.50 | +0.62 | **fails**, as it must |
| the eye's own frame 48 | +0.05 | +0.03 | +0.04 | +0.07 | +0.09 | +0.07 | near 0 (its own texture and noise): **passes** |

Later lanes are judged on dump rebuilds (luminance) with this driver: `python -I measure_common.py <dump> 0 2050
2125 350 380 <out.json> label=<arm.npz>`.

## (b) The depth surface

**The method** ([`surface.py`](qf-veil-surface/scripts/surface.py); constants generic, fixed before the first run):
the level-1 pooled evidence of every frame, compressed (log(1 + ev / 3)), aggregated over space (Gaussian sigma 3
level-1 px) and along focus (sigma 1 frame); depth = argmax over frames with sub-frame refinement; confidence =
peak minus the frame-wise median (a surface where it reaches 0.7); the stack's depth of field T measured as half the
median width of the confident peaks; an edge-aware weighted median (9 x 9, range sigma 0.35 in log luminance). The
matte: a surface pixel at least 3 T nearer than the deepest surface within 96 master px, **and** (variant 2) whose
own near frames are darker at level 1 than today's fold; opened, closed, feathered by 1 px.

**Variants: two.** Variant 1 passed every surface point on the close-up but failed a ground point (cu-G3): the blur
front of the pronotum's bright top edge, defocused, gave the black ground a confident "surface" at frames 55-63 and
a matte strip along the ground. Variant 2 adds the darker test (a veil only adds light; a blur front of a bright
structure is brighter than today's ground). Variant 2 was then run on the scarab (the second tuning subject) and,
once, on the held-out weevil. Nothing else was tuned.

**Points and hand readings** (`points/*-points.json`, `*-hand.json`): chosen from today's rebuild or master before
the surface ran on that subject; each read by eye from a montage of single planes (every frame on the close-up,
every 2nd on the scarab, every 4th on the weevil). Results (MEASURED, `results/score-*-v2.json`):

| Subject | Surface points | Ground (matte 0) | Unreadable | T (frames) | Worst point |
| --- | --- | --- | --- | --- | --- |
| close-up (tuning) | **20 / 20** | **5 / 5** (variant 1: 4 / 5) | cu-C7 | 9.0, 9.5 | all within the hand range |
| scarab (tuning) | **15 / 15** | **4 / 4** | sc-B6 | 17, 15 | all within the hand range |
| weevil (held out) | **17 / 18** (94 %) | **3 / 3** | none | 24, 22.5, 24 | gw-M1: 132 against [60, 76], on a glint's bokeh ring; 2.3 T in front, under the 3 T line |

The close-up's eye margin: cu-E1 / E2 / E3 at frames 36.8 / 48.8 / 45.7 against [30, 42] / [41, 52] / [40, 52],
alpha 1.0 at all three (pass). The eye's rim is deeper than its middle, as the review found: E1 lies 10 frames
behind E2.

**Controls of the score** (`control_surfaces.py`): one constant depth fails the close-up (7 / 20) and the weevil
(14 / 18, 78 %, under 80 %). A raw per-pixel argmax of the evidence, with no aggregation, passes the points too
(close-up 18 / 20, weevil 17 / 18, the same bokeh point failing). So the points test depth; they do not show
coherence. Coherence shows in the maps (crops `*-surface-and-matte-level1.png`): on the weevil the surface is one
smooth field over patches, gaps and the right elytron with a few small bokeh islands; 5.7 % of its region-0 depths
lie past frame 140 (in front of every elytron reading, 60-128) against 9.0 % for the raw argmax. The lane's arms'
"nearest peak" map put the candidate 35-46 bins in front on nearly every coefficient there (the review).

**Verdict (b): pass** on all three subjects by the pass lines; the held-out weevil passes; the bokeh line holds.
Weak points: the points do not separate coherent from incoherent maps; gw-M1 shows bokeh can still win at a patch
margin next to a dark gap.

## (c) The composite

[`composite.py`](qf-veil-surface/scripts/composite.py): the near layer is the fold rebuilt with level 2 and coarser
(base included) taken only from frames within T of the near depth at that coefficient (the near depth carried out
to 96 master px past the matte so coefficients beside the edge have one); levels 0-1 today's; output alpha x near +
(1 - alpha) x today at level 0, alpha the level-1 matte enlarged by 2.

| Pass line | Result | |
| --- | --- | --- |
| Band, common edges (80 / 64 / 48 / 32 / 24 / 16 px), at most max(today / 3, 0.05) | today +0.21 / +0.24 / +0.30 / +0.42 / +0.50 / +0.62; composite **+0.03 / +0.04 / +0.04 / +0.07 / +0.07 / +0.08**; lines 0.07 / 0.08 / 0.10 / 0.14 / 0.17 / 0.21 | **pass** |
| Hairs, band-pass and ridge at least 0.95 | close-up fringe 1.00 / 1.00, 1.00 / 1.00; hair over the eye 1.01 / 0.99; club setae and rim bristles 1.00; weevil tibia, tarsus, tarsomere 1.00; scarab setae over ground and spines 1.00 | **pass** |
| Glitter: no voids; dark windows 0.9-1.1 | weevil dark gap, pits, arm-4 blotch place, margin: 1.00 each; nothing changed past the change threshold (0.0 %); scarab glint windows 1.00 | **pass** |
| Ground unchanged | close-up 5 windows, scarab 3: mean and p99 identical | **pass** |
| Bright side of the eye's edge 0.95-1.05 (4-40 px) | 1.00 at every distance | **pass** |
| No visible new edge at other depth steps | weevil and scarab: no change to see; close-up: the defocused seta over the eye's lower part loses some glow on its upper side (crop `closeup-seta-band-...`), faint at native scale | **pass, flagged** |

Pixels changed: close-up eye region 6 %, club 0 %; weevil 0.0 %; scarab 0.05 %. The weevil and the scarab do not
test the composite's power: in their dumped regions no surface stands 3 T in front of a deeper one with darker
near frames, so the matte is nearly empty there. They show it does no harm on glitter, hairs and ground.

**The owner pair** ([owner-pairs/eye-edge-today-vs-composite-x560-y3960-400px.png](qf-veil-surface/owner-pairs/eye-edge-today-vs-composite-x560-y3960-400px.png)):
today's four-shot restored picture at the owner's settings against the same picture with the composite carried
over as a luminance ratio from the member-1 dump. The grey band on the eye's side is gone and the eye's texture runs
to its outline; nothing right of the edge changes (all changed pixels lie in master x 639-762). What differs from a
build: member-1, luminance only, ratio applied after the restoration, no ensemble blend or hull (captions.txt).

## Is the engine build worth funding?

**Yes**, on this evidence, with two conditions: (1) before building, half a day to find two more pictures from the
owner's library with a visible veil at a dark-near / bright-far step and run this lane's scripts on them (the
composite was exercised on one edge of one picture; the other two subjects only showed it is harmless); (2) the
seta-glow change at the close-up's lower left goes to the reviewer and the owner as a crop.

**Engine design, in three lines.** Pass 1 (the existing evidence pass, before the fold): per frame, blur the
compressed level-1 evidence in space and keep per level-1 pixel a running top-of-curve (max, its frame, the two
neighbours for sub-frame refinement, a running floor), plus the full curve on a sparse grid for T; at the end the
edge-aware median and the step rule give D and a candidate matte: about six level-1 float buffers (about 90 MB on
the close-up) and one small blur per frame, on the device where the fold runs. Pass 2 (the fold): where the
candidate matte is set (a few per cent of the coarse coefficients), each frame within T of D_near adds its weighted
coefficient to a second near-layer sum at levels 2 and coarser, gathered at the consumer like the rest (no aligned
volume); after the fold the near layer's own level-1 Gaussian against today's gives the darker test (no per-frame
luminance kept), and the matte composite runs once at level 0.

**Size: about 8 days (7 to 10).** Pass-1 surface on GPU and CPU, 2; matte and median, 1; near-layer sums in both
folds, 2; composite and darker test, 0.5; planted tests, 1; the two extra subjects, the four-shot check at the
owner's settings, rule-51 timings and the review, 1.5 to 3.

## Commands and exit codes

- Build: `cargo build --locked --release -p strehl-cli --bin strehl -p strehl-ui --bin strehl-ui` (lean
  environment, NASM on `PATH`), exit 0, "Compiling strehl-core".
- Renders (`scripts/render.py`; ticket and lock, start at 27 GB, stop at 10 GB, owner away; integration tickets
  pass first): seven lines in `results/renders.txt`, all exit 0 and input-unchanged except two refused while the
  quiet flag was up (rerun after it).
- Python, all exit 0, one process at a time, under about 1 GB while the flag was up: `measure_common.py`,
  `singles.py`, `montage.py` (per point), `surface.py` (variants 1 and 2), `score.py`, `control_surfaces.py`,
  `composite.py`, `measure_arm.py`, `crops.py`, `showsurf.py`, `pair.py`.

## Not done, and what a reviewer should attack

- The surface was judged on points whose reading is a range of about 10-36 frames; a raw argmax passes them too.
  Attack the maps, and choose points where a raw argmax fails (bokeh in dark gaps) before trusting coherence.
- The composite's power rests on one edge; the darker test may switch the matte off at real veils whose near
  frames are brighter at level 1 than the veiled fold (not met here).
- The 3 T step rule decides where the matte acts; on the weevil and scarab regions it never fired, so the rule's
  behaviour at moderate steps (1-3 T) is unknown.
- Member-1 and luminance only; the four-shot fold may select differently.

## Kept and deleted

In git: scripts, points, hand readings, small tables, crops and the pair (under 1 MB). Scratch
`C:\strehl-scratch\impl\qf-veil-surface\` (dumps, single-plane stacks, renders, npz, the executable) deleted at the
end after the numbers were recorded. The worktree's `target` is left for the root.

## Round 2 (after the review refuted step 0): where to act

The review (`reviews/qf-veil-surface.md`, `cf46989d0`, merged by fast-forward) found the composite acting in the
wrong places over the whole frame. One bounded attempt at the decision of where it acts, judged by the review's
audit scripts, run unchanged.

### The criterion, written before any code of this round

A veil is light from an **extended bright surface many planes behind** a **dark near surface that is itself in
focus**. A glint's halo comes from a small bright source next to small dark gaps on the same surface; foreground
that is never in focus has no interior focus in the stack. So the treatment acts only where all of these hold:

1. **In focus inside the stack.** The near pixel's surface depth lies at least T from both ends of the stack, with
   confidence C >= 0.7 (foreground never in focus peaks at an end or has no peak).
2. **A large dark near surface.** The connected component of step pixels (the step rule and the darker test, as
   before) covers at least R^2 = 576 level-1 px (a 96 x 96 master-px area). The dark gaps between glinting scales
   and pits are small.
3. **An extended bright far source.** Within R (96 master px) of the pixel, confident surface pixels at least S =
   3 T deeper than the near depth cover at least a quarter of the disc, and their mean level in today's fold is at
   least twice the near frames' own level at the pixel.
4. **Extent from the veil's reach, not a fixed R.** A qualifying component is grown over the same surface
   (confident pixels within 2 T of its depth, connected) out to the base level's reach (half the base cell: 64
   level-1 px, 256 master px), alpha 1 to three quarters of that and a linear ramp to 0 at the reach.
5. **Never darker than the near surface's own frames.** At level 1 the composite is held at or above the mean
   level of the frames within T of the near depth (the near frames' own picture of the place); the coarse-level
   swap may not push a pixel below what those frames show.

The near layer itself is unchanged (levels 2 and coarser from frames within T of the near depth).

### Pass lines (the reviewer's), and the targets, written before any run

- **No void on any subject**: `voids.py` (unchanged) counts 0 void pixels on the close-up, the scarab, the moth,
  the weevil and the harlequin.
- **Changes outside targets under 0.05 % of the frame**: from `audit.py`'s region list (unchanged), the summed
  area of regions outside the targets over the level-1 frame. Targets, fixed now: on the close-up, regions whose
  box lies inside master x 0-900, y 0-4690 (the eye above the defocused foreground, the review's "veil target" and
  "eye area" classes); on every other subject none.
- **The eye within 1.00 to 1.08 of its own frames from 8 to 200 master px, and no rise over 3 % across any 16 px**:
  `deep_profile.py` (unchanged) on the lane's rectangle.
- **Hair ridge 0.95 or more** in every window of `hairs-closeup-review.json` and the lane's close-up controls
  (`measure_arm.py`).
- Tuning only on the close-up, the scarab and the moth; held out until the final run: the weevil and the
  harlequin. Three variants at most, every one reported.

### What was run

The review's whole-frame dumps were made again with this branch rebuilt after the merge (the review's dump options;
`cargo build --locked --release -p strehl-cli --bin strehl -p strehl-ui --bin strehl-ui`, exit 0, "Compiling
strehl-core"); every master equals the review's (`results/renders.txt`). Per subject
([`run_subject.sh`](qf-veil-surface/scripts/run_subject.sh)): the review's `wsurf.py` **unchanged** (the surface,
the old matte, the near frames' level), then [`criterion.py`](qf-veil-surface/scripts/criterion.py) (the criterion
and the composite), then the review's `audit.py` and `voids.py` **unchanged**, [`outside.py`](qf-veil-surface/scripts/outside.py)
on the audit's region list, and on the close-up [`rect_composite.py`](qf-veil-surface/scripts/rect_composite.py)
(the same change on the lane's level-0 rectangle) for the review's `deep_profile.py` **unchanged** and the hair
windows (`measure_arm.py` with the review's `hairs-closeup-review.json` and the lane's controls). I do not believe
any of the review's scripts is wrong; one remark on `voids.py` under variant 2 below. Results in
[`results/round2/`](qf-veil-surface/results/round2/).

### The variants, every one, on the three tuning subjects (MEASURED)

- **Variant 1**: the criterion as committed. One slip: the code took half the base cell (32 level-1 px, 128
  master px) for the reach where the record says 64 level-1 px (256 master px).
- **Variant 2**: the registered reach (64 level-1 px); and the near layer and the floor take only frames from the
  near depth to T nearer (frames deeper than the near surface's focus see the far bright surface sharper and carry
  its spill).
- **Variant 3**: variant 2, and the growth stays on the dark near surface (its own frames' level at most twice the
  seeds' median; variant 2 grew across onto the brighter fringe at the same depth), and the treatment never
  brightens (a veil only adds light).

| | Voids (cu / sc / moth) | Changed, outside targets (cu / sc / moth) | Changed on target (cu) | The eye, 8-200 px (line 1.00-1.08, rise under 3 % per 16 px) | Hair ridge, worst window (line 0.95) |
| --- | --- | --- | --- | --- | --- |
| today | | | | 1.04-1.46; 1.38 / 1.46 / 1.42 at 8 / 16 / 24 px | |
| variant 1 | 0 / 0 / 0 | 0 / 0 / 0 % | 5 regions, 1 713 level-1 px | 1.03-1.12: **fails** at 8, 16, 144, 152, 168 px; a rise of **3.8 %** over 16 px where the 128-px reach ends | 0.978 |
| variant 2 | **4 px in 2** / 0 / 0 | **0.0054 %** (2 regions, brightened, on the fringe) / 0 / 0 | 21 regions, 2 719 px | 1.02-1.12: **fails** at 8 px (1.122); rise 1.3 % | 0.964 |
| variant 3 | 0 / 0 / 0 | 0 / 0 / 0 % | 12 regions, 1 460 px | 1.02-1.16: **fails** at 8 / 16 / 24 px (1.161 / 1.097 / 1.081); within the line from 32 to 216 px; rise 1.2 % | **1.00** (every window; the eye-margin strands 1.08) |

On the scarab and the moth no step pixel component meets criterion 3 (15 large dark components on the moth, 3 on
the scarab, none with an extended bright far source a quarter of the disc wide at twice their level): nothing acts,
in every variant. The criterion removes every wrong action the review found on these two and on the close-up (its
53 wrong regions: none left; the glint scales, the defocused foreground and the seta are untouched; bright side
1.00; ground untouched).

Variant 2's four void pixels sit 12-20 px inside the eye's edge, where today's level is twice the eye's own
frames' (590 against 275): the composite goes to the frames' own level, which `voids.py` counts as a void. I think
the line misfires there (a veil of more than 100 % at the very edge), but I did not edit it and count it as a fail.
Variant 3 has no void there because its growth rule leaves those edge pixels out.

**The tuning result: no variant passes every line.** Variant 3 passes the voids, the outside share, the hairs and
the eye from 32 to 216 px, and fails the eye at 8-24 px (it leaves +16 / +10 / +8 % next to the edge, against
today's +38 / +46 / +42 %). The last variant allowed is spent; the held-out subjects were run once with variant 3.

### Why a lift stays within 24 px of the edge (after the round)

V3 leaves the eye 16 / 10 / 8 % above its own frames at 8 / 16 / 24 px. Split by level on the lane's rectangle
([`edge_levels.py`](qf-veil-surface/scripts/edge_levels.py), `results/round2/cu-v3-edge-levels.json`, MEASURED):
the fine levels 0-1 that V3 keeps from today carry nothing there (-0.02 / -0.01 / 0.00); all of the excess (+0.18 /
+0.11 / +0.08) is in levels 2 and coarser. The near depth there is 41-43, so the near window (41-52) lies inside the
eye's own frames (40-55): the window is not the cause. The likely cause (ARGUED, not tested): coarse coefficients
centred just outside the eye, on the bright side, reach 8-24 px into it, and V3 leaves them as today's (its matte
and near depth stop at the eye's outline), so they still bring the far frames' light across the edge. Testing it
would take a fourth variant (near-layer coarse coefficients for footprints that overlap the matte), outside the
bound. Owner pairs of V3: `owner-pairs/eye-edge-today-vs-v3-x560-y3960-400px.png` (a thin light rim remains along
the outline) and `owner-pairs/glint-scales-today-vs-v3-x4100-y5540-320px.png` (identical to today).

### The held-out subjects, variant 3, run once (MEASURED)

| Subject | Voids | Changed outside targets | Large dark near components / with seeds | What acts |
| --- | --- | --- | --- | --- |
| glittering weevil | 0 | 0 % (0 regions) | 0 / 0 | nothing |
| harlequin beetle | 0 | 0 % (0 regions) | 33 / 1 (13 seed px, grown to 1 690 level-1 px) | a change below the audit's threshold (3 % and 0.2 % of the 99.9th percentile) everywhere: 0 regions |

Neither held-out subject offers a veil of the eye's kind, so they test harm only; there is none.

### The answer to the round

**Fail, plainly.** The criterion separates the veil from glint halos and from foreground never in focus on all five
subjects: no void and no change outside the target on any of them with variant 3, hairs at 1.00. But on the one
picture with a veil, the eye stays 16 / 10 / 8 % above its own frames at 8 / 16 / 24 px from the edge (line 8 %),
so the eye line fails next to the edge in every variant (the one that came closest there, variant 2, at 8 px only,
failed the voids and the outside line instead). Where the remaining excess next to the edge comes from is not
settled (UNVERIFIED): levels 0-1 are today's by design (hairs stay safe), but the first review's decomposition put
levels 0-2 at about zero in this band; the likelier source is the near window itself at the rim, whose surface depth
lies some frames deeper than the eye's own frames 40-55 that the measure uses. A fourth variant would be needed to
find out, outside the bound. What is reached: today's +38 to +46 % at 8-24 px falls to +8 to
+16 %, and from 32 to 216 px the eye sits within 1.02-1.07 of its own frames with no step where the treatment ends.

### The engine route, on paper

Both routes need the near surface's depth before, or alongside, the fold; the default path has no evidence pass
before the fold (the review, section 7). Figures for the close-up at the owner's four-shot settings (plane 4752 x
3168, 12 site planes, two half arenas), DERIVED from array sizes; no timings were taken.

| | (a) An extra read of the files first | (b) Depth-bin sums on the device during the one fold |
| --- | --- | --- |
| What runs | A pre-pass that reads, decodes, places and builds levels 0-2 of every frame to get the level-1 evidence and the coarse luminance; the surface, the criterion and the matte are made before the fold; the fold then adds near-layer sums only where the matte is set | The fold adds every frame's weighted coarse coefficients (level 2 and coarser, base included) into the sum of its depth bin (bins of T frames); a running evidence peak at level 1 gives the surface; after the fold the criterion picks the matte and each matte coefficient takes the bins within T of its depth |
| Device memory, on | surface buffers about 165 MB (six level-1 f32 buffers and a 5-frame window), near-layer sums only in the matte: at most one set, 130 MB | surface buffers 165 MB; bin sums (12 + 1) x 4 B on 1/12 of the level-0 coefficients, 65 MB a bin and half arena, 8-12 bins: 1.0-1.6 GB; the near frames' level-1 luminance for the darker test and the floor, 0.2-0.4 GB |
| Time, on | a second read and decode of every file (784 files on the close-up's four-shot): about the fold's own decode and placement cost again, whatever the picture holds | one extra accumulation of the coarse coefficients per frame (they are about a twelfth of the coefficients), one level-1 blur and peak update per frame, and a small post-fold step |
| Off | nothing runs | nothing runs, nothing allocated |
| Rule 51 | off is free; on is not in proportion: the whole second read is paid even where nothing qualifies, so it needs the owner's explicit acceptance ("extra files read") | off is free; on costs in proportion to the stack (one coarse accumulation per frame, bounded at about a twelfth of the fold's coefficient work) and to device memory (1.4-2.2 GB more than today's fold); it does not depend on the picture, but no extra file is read |

So (b) is the only route that can meet the rule without the owner's acceptance of an extra read; its price is
device memory. Size, if a criterion passes: the review's estimate, 12-18 days, holds for (b) (kernels for the
running peak and the bin sums in both arenas, the CPU mirror and parity test, the interaction with the ensemble
blend, hull, glint layer and site lift, a streaming stand-in for the frame-wise median, four-shot noise units), plus
2 days for the criterion's components, the disc statistics and the floor.

### The by-hand alternative

A Develop tool: the owner paints over the place where a dark near surface is veiled (the eye's margin); the engine
re-folds only that place. What it needs from the engine:

- the stack's depth at the marked place (from the depth map product, or a quick evidence read of the marked
  region's crop in every frame);
- a region re-fold: read the frames within T of that depth, crop the region plus the base level's reach (256
  master px), fold levels 2 and coarser from those frames only, keep levels 0-1 as the picture has them, and hand
  back the change at full resolution (no aligned volume: gather the crop at the consumer as the fold does);
- the floor (never darker than those frames' own picture), and a feathered composite inside the owner's stroke;
- a saved, non-destructive per-photograph edit (own file or tolerant loader, rule 56), redone on re-stack.

It reads only the frames and the crop it needs (in proportion), acts only where the owner says (no harm
elsewhere by construction), and the owner judges the result. Size: region re-fold in the engine 3 days, the Develop
tool (brush, preview, undo, saved edit) 3-4 days, tests and review 1-2: **7-9 days**.
