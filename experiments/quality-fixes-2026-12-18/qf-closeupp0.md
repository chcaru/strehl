# Lane qf-closeupp0: a whole-depth close-up of the weevil, checked on the PC before any capture

Branch `impl/qf-closeupp0`, worktree `C:\strehl-scratch\impl\wt\qf-closeupp0`, based on main d96d55858.
Captures already on disk only: no rig, no build, no engine change. Scripts, batch files, tables and
crops are under [qf-closeupp0/](qf-closeupp0/). An independent review
([reviews/qf-closeupp0.md](reviews/qf-closeupp0.md), of b9e3bfa12) found it sound with changes; the
changes are made here and listed next. "The review" below means that one, and figures given to it are
its own. Labels: MEASURED (run here), DERIVED, ARGUED, UNVERIFIED. "Looks" always means my eye on native
crops.

## Corrections after review

The main answer stands. Six statements of the first version do not:

1. **The stop rule is withdrawn** (over 5 % of planes on the prior alone, or an in-focus score over
   0.6). It stops sound captures and passes a knocked animal. Part B has the open point that replaces
   it.
2. **"The gain comes from light" was wrong.** Light moves the detail measure little; the four sensor
   positions account for most of night 11's higher reading over the single shots. The equal-light
   figures in D and F are withdrawn with it.
3. **The pass line of 1.6 is withdrawn.** It does not test for four shots, and 2.07 against 1.55 is not
   a third more detail.
4. **The pairs did not use the published file's own recipe.** The recipe used lacks its Adaptive part.
   In the survey's pairs only the close-up lacks it; in the first pairs (G) both sides do.
5. **The bright specks do not follow from one shot a plane.** A four-shot group keeps part of them too.
6. **"One component each" was wrong for the survey, and the rotation from adding up neighbour pairs is
   withdrawn.**

The measurements and the tables in `tables/` are unchanged. One count is also corrected in part B: the
solves called sound have up to 5 planes on the prior alone, not 4.

## The answer

1. **The alignment holds to the planned range.** Night 11's survey, cut to 141 real frames over 55,837
   to 62,137, places every frame with a scale change of 11.2 %. A plant of 12.8 % is recovered to 0.63
   plane px (rms). A plant of 62 % is clearly worse on the maps and one of 234 % fails.
2. **A whole-depth close-up already exists.** Those 141 single test shots stack into a finished picture
   with the knee, leg, foot, antenna, eye, back and snout sharp together.
3. **At the owner's Web size I cannot tell it from night 11's four-shot close-up** where both are sharp.
   At full size night 11 is a little cleaner and crisper. A night would buy that, and colour in about
   750 small burnt-out spots (0.03 % of the frame). It would not buy a visibly more detailed Web
   picture, on this evidence. Night 11 reads higher on the detail measure (2.07 against 1.55), but at
   equal noise the two differ by only 6 % in drawn detail (review).

## Common to every run

- Command line: candidate 22, `C:\strehl-scratch\impl\integration\c22b\package\strehl-cli.exe`, sha256
  `e7049bc23f28778958391f7c37179673f7b90bb9f51cc0dbf15e436c0103fae4`, build `strehl 0.1.0-alpha.6
  (desktop-524da95a7efa3939)`.
- `scripts/run.py` runs the lines in `batches/b*.txt` with the desktop's environment for the capture,
  plus `STREHL_DECODE_THREADS=4`, `STREHL_READ_AHEAD_MB=2048`, `STREHL_PYRAMID_WORKERS=2`, GPU fold, one
  job at a time under the shared lock. Each arm solves its own map in a private `STREHL_CACHE_DIR`. No
  timings were taken.
- An arm is a scratch copy of the planes named, cut by `scripts/mkarm.py`. The runner compared each
  input listing before and after, and every one was unchanged. Single-shot arms drop
  `STREHL_PIXEL_SHIFT` and `STREHL_PIXEL_SHIFT_ASSEMBLY`, which the engine refuses there.
- Plane px are half-resolution green px: 1 plane px is 2 native px.
- "Placed" is the rms displacement over the frame between two maps, after the gauge (the middle plane)
  is made equal. "Step" is the same for the move from one plane to the next. The fold uses nearby planes
  together, so step is what sharpness feels; a slow bend only alters the geometry.

| Name | Capture | Used |
| --- | --- | --- |
| close tile | `stack-1795476520452-8651`, f/5.6, 153 planes, step 13, 62,800 to 60,830 | A, C, D |
| survey | night 11's calibration survey `A5-survey-stack-1797590217326-115392`, f/8, 1.3 s, step 45 | A, B, C, E, F, H |
| night 11 | `stack-1797591159745-115392`, f/8, four shots of 8 s, 64 planes, step 17, 60,000 to 61,071 | F, I |
| published weevil | `stack-1795460665629-8651` and the owner's two exported files | D, F, G |
| wing, day 12 | `stack-1795947971615-23060`; `day12\p4-pass1\stack-1797649662650-115392` | B's curvature |

## A. Placement on real frames (MEASURED)

`scripts/placement.py`, `compare.py`, `ownscore.py`; tables in `tables/placement`, `tables/own`,
`tables/thinned.txt`, `tables/survey-splits.txt`.

| Stack | Planes | Scale, in-focus map | Held-out score, in-focus / ordinary | Map chosen | Unplaced | Planes on the prior alone |
| --- | --- | --- | --- | --- | --- | --- |
| Close tile, whole | 153 | 3.21 % | 0.318 / 0.441 | in-focus | 0 | 0 |
| Close tile, step 26 (two offsets) | 77, 76 | 3.3 % | 0.401 / 0.503, 0.388 / 0.480 | in-focus | 0 | |
| Close tile, step 39 (three offsets) | 51 | 3.3 % | 0.401 / 0.390, 0.359 / 0.424, 0.357 / 0.473 | ordinary, then in-focus twice | 0 | |
| Survey, planned range | 141 | 11.19 % | 0.334 / 0.561 | in-focus | 0 | 4 |
| Survey, all 183 frames | 183 | | 0.342 / 0.569 | ordinary: the in-focus map was refused | 0 | 46 |

- **The solved graphs.** Close tile, in focus: one component, cycle rank 582 (734 pairs). Survey in the
  planned range, in focus: five components, the main one and four lone planes at the near end that hold
  nothing sharp; cycle rank 363 (499 pairs). Its ordinary graph is one component, cycle rank 495 (635
  edges).
- **Thinning.** Against the whole close tile, the in-focus maps move by 0.23 to 0.26 px placed at step
  26 and 0.21 to 0.49 px at step 39; steps by 0.27 to 0.46 px. All frames stay placed, but the graph
  thins fast: the whole stack keeps 27,154 tiles, step 26 about 6,300 to 7,000 and step 39 about 2,600
  to 3,500.
- **The survey thinned to step 90** still agrees with the whole one to 0.19 and 0.24 px placed, 0.09 px
  a step.
- **Where the fits get weak:** at the two ends of the range, where little is in focus. The first survey
  planes hold no usable tile and the last holds 20. Even and odd tiles solved apart agree to 0.18 to
  0.54 px.
- **An estimate that shares no code with the engine** (`ownscore.py`) leaves 0.14 to 0.26 px between
  neighbours on the in-focus map and 0.20 to 0.28 px on the ordinary one. It reads a known shift of 0.30
  px as 0.28.
- **Rotation.** The in-focus map holds it at zero. On the survey the review's feature matches, 8 to 32
  planes apart, differ from zero by 0.5 mrad or less, and its whole-range sum is -2.6 mrad: 1 to 3 mrad
  at most. My own sums over neighbour pairs (-8.0 mrad on the survey, -6.4 on the close tile,
  `tables/rotation.txt`) add up small errors and are withdrawn. The ordinary map turns the close tile by
  about 8 mrad; the review did not measure the close tile.

## B. Planted scale change (MEASURED)

`scripts/plant.py`, on the survey's 141 real frames. The planted curvature comes from the wing, the
close tile and day 12. Night 11 was held out and agrees with it to 0.81 to 1.02 of the fitted slope by
quarter.

| Plant | Scale change | Recovered | Placed, in-focus | Step | Prior alone | Score, in-focus / ordinary | Result |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Night 11's range (control) | 2.07 % | 2.17 % | 0.76 px | 0.46 px | | 0.394 / 0.604 | passes |
| The planned range | 12.82 % | 12.80 % | 0.63 px, 2.6 at one end | 0.46 px | 4 | 0.461 / 0.533 | passes |
| Four times | 62 % | 61.7 % | 2.12 px | 0.62 px | 17 | 0.835 / 0.542 | degraded; ordinary map chosen, 10.05 px |
| Ten times | 234 % | 238 % | 15.8 px, 64 at the end | 1.19 px | 45 | 0.892 / 0.763 | fails; ordinary map chosen, 49.8 px, 160 at the end |

The planted walk moves by 0.26 and 0.68 px rms a step along the two axes, against 0.13 and 0.31 px in my
own pair readings of night 11 and 0.07 px in the survey's solved map
(`tables/plant/walk-roughness.txt`). The solve smooths it, so the 0.46 px step should be an upper figure
for a quiet rig (ARGUED). **Limit:** the plants sit on the engine's own base map of these frames. They
test range, not whether that base is true; the engine-free estimate in A is the check on that.

### Open point: the failure is silent

**First failing input:** the ten-times plant (`tables/plant/target-10.json`; arm rebuilt by
`scripts/plant.py`). The chosen map is up to 160 plane px off and the engine still reports 141 of 141
frames placed and 0 refused.

**Second failing input (review, MEASURED):** the animal knocked once, between planes 75 and 76 of the
survey (the review's `scripts/knock.py`). For a move of (12, -7) plane px with a turn of 6 mrad, the
chosen in-focus map is 16.0 plane px wrong at the knock and scales are doubled where the parts meet. The
engine reports 141 placed, 0 refused, score 0.367 and 4 planes on the prior alone, which looks sound.

So "placed" must not be used as a pass, and **none of the numbers the log prints now can replace it:**

| Number in the log | Solves here called sound | Sound captures that contradict a limit | Four times | Ten times | Knock |
| --- | --- | --- | --- | --- | --- |
| Planes on the prior alone | 0 to 5 of 141 (up to 3.5 %) | published weevil 24.1 % (review); full survey 25 % | 17 (12 %) | 45 (32 %) | 4 |
| In-focus held-out score | 0.28 to 0.46 | night 11's four-shot stack 0.899, its 11 and 12 plane parts 0.615 and 0.704 (review) | 0.835 | 0.892 | 0.367 |
| Components of the in-focus graph | 1 to 6 | full survey 47 | 18 | 47 | not read |

**Open point for the engine (from the review):** print the largest disagreement between its two maps
from one plane to the next, and the plane where it is. Over the solves on disk (the review's
`tables/stepgap.txt`):

| Solve | Largest step between the two maps, plane px |
| --- | --- |
| Sound real captures | 0.3 to 1.75 |
| Sound plants | 2.3, 2.5 |
| Knocks | 2.3, 10.8, 15.6 |
| Four times, ten times | 2.75, 6.3 |

**Its limit:** small knocks are missed. The smallest one reads 2.3, the same as a sound plant, and the
four-times plant is not set apart either. It is a figure to print and look at, not a tested limit.

## C. The rendered frame (MEASURED)

| Stack | Coverage | Area kept | Native px kept |
| --- | --- | --- | --- |
| Close tile | 0.9800 | 96.0 % | 9313 x 6208 |
| Close tile at step 39 (ordinary map) | 0.9717 | 94.4 % | |
| Survey, planned range | 0.9444 | 89.2 % | 8975 x 5983 |
| Survey, ordinary map | 0.9371 | 87.8 % | |
| Plant of 12.82 % | 0.9358 | 87.6 % | 8893 x 5929 |

The engine shrinks the field until every frame covers it, then enlarges back to 9504 x 6336. For the
planned range that costs about 11 % of the area and a 1.06 times enlargement. No corner shows a hole or
a seam: `crops/valid/*-{tl,tr,bl,br}.png`, 400 px, origins in the `.txt` beside each.

Thinned to step 39, the close tile loses 6.5 % of its fine contrast power at 0.1 to 0.2 cycles/px and
9.5 % at 0.2 to 0.3 (`tables/tilecmp.txt`; a planted 0.5 px blur costs 14 % and 35 %). At its softest
tile the two look alike (`crops/valid/closetile-softest-2112-2624.png`).

## D. The picture test's control (MEASURED)

`experiments/tiled-step0-2026-12-17/scripts/detail.py` on half-stacks with the restoration off: the
frequency at which signal is ten times noise, close-up over published capture, in subject units.

| Input | Ratio | Range |
| --- | --- | --- |
| Flat areas, run first (signal over noise above 0.3 of Nyquist) | medians 0.003, 0.013, 0.022 | |
| **Close tile over the published capture** | **1.76** | 1.65 to 1.84 |
| The same, sharpened | 1.77 | no gain read |
| The same with 2 % noise, 5 % noise | 1.40, 1.07 | |
| The same, reduced and enlarged again | 1.19 | 1.17 to 1.21 |
| The same, blurred 0.8 px | 1.27 | |
| At equal light per area of subject | withdrawn, see F | |
| By region | 1.21 to 1.90, median 1.75 | |
| The control again, engine's default restoration left on | 1.93 | 1.86 to 2.04 |
| The same with 2 % noise | 1.51 | 1.37 to 1.59 |

- **1.96 is not reproduced.** It came from one hand-drawn region in each picture. Moving such regions
  about gives 1.0 to 3.1, median 1.76, and 38 % of the choices read 1.9 or more
  (`tables/regions-d.txt`). The earlier lanes' 1.64 to 1.80 agree with 1.76.
- **How it can be fooled.** Upwards by lower noise and less false fine texture without as much more
  drawn detail (four sensor positions raise it 25 to 36 %, 6.2 times the light 3 to 12 %; review), and
  by anything that repeats in both halves. Downwards by poor registration of the halves (1.37 without
  the shift correction). It is blind to sharpening after the noise is fixed.
- **It does not survive a change of region or of render setting unmoved.** Regions run from 1.21 to
  1.90. With the restoration on, the control rises to 1.93 and its 2 % noise copy to 1.51, so readings
  compare only with the restoration off on both sides.

## E. What it means

**Does the alignment hold to the planned range?** Yes, on real frames at 11.2 % and on a plant at 12.8
%, as long as the end planes hold something in focus.

**What to watch in the first minutes.** Light level plane to plane, and that the first planes are not
empty. Not the "placed" count, and no limit on the score: a limit of 0.6 would have stopped night 11's
own stack. A knock of the animal does not show in the log at all today (part B).

**Setting the marks.** The in-focus map is refused when more than a quarter of the planes rest on the
prior alone.
- The survey can set the marks by itself (`scripts/marks.py`, `tables/marks-night11.txt`,
  `tables/marks-day12.txt`). Frames with at least one usable tile run from 56,107 to 62,137 or beyond on
  night 11 and from 56,077 to 62,154 on day 12, so the two days agree to 30 units at the near end, under
  one survey step.
- Proposed rule: first and last survey frame with a usable tile, plus one survey step at each end. The
  planned 56,086 to 62,410 then holds at most about 8 empty planes of 187 (4 %). The far end was not
  bracketed on night 11: a survey must run one step past the last sharp frame.
- With shuffled frames the finder puts the marks at the survey's own ends, so it cannot say "nothing
  there" by itself.
- If the refusal happens anyway, little is lost. The survey on the ordinary map differs by up to 12
  plane px, slowly, and 0.24 to 0.30 px from plane to plane. Fine contrast power falls 2.5 % at 0.1 to
  0.2 cycles/px and 5 % at 0.2 to 0.3, and the crops look alike (`crops/maps/`). The frame loses 1.4
  points of area. `STREHL_ALIGN_CHOICE=infocus` or dropping the empty planes recovers it in a re-stack,
  with no new capture.

**The pass line: withdrawn.** I had proposed 1.6 for a four-shot capture.
- It does not test for four shots: one shot of 8 s a plane would read about 1.76 and pass (DERIVED in
  the review).
- It was set from the captures it was meant to judge. The plan's 1.4 has the same fault: the single-shot
  survey reads 1.55.
- **What the measure can show:** that a capture has lost signal over noise or sharpness against another
  one read the same way. Spoiled copies fall (1.07 to 1.40 from 1.76), and sharpening afterwards does
  not raise it.
- **What it cannot show:** how much more detail is drawn, whether the gain came from light, sensor
  positions or magnification, or whether a picture looks better. 2.07 against 1.55 must not be read as a
  third more detail.
- The review suggests reading contrast against a single member of the same stack instead. That needs its
  own test on a second subject.

## F. Night 11 against the published weevil (MEASURED)

| Input | Ratio | Range |
| --- | --- | --- |
| Night 11, all planes, 56 tile pairs | **2.07** | 1.92 to 2.17 |
| Planes 0 to 22, before the lamp fell, 12 tile pairs | 2.23 | 1.95 to 2.37 |
| Sharpened; 2 % noise; reduced and enlarged | 2.07; 1.34; 1.29 | |
| At equal light per area of subject | withdrawn | |

- **As shot, 2.07** is what that capture reads. It is a ratio of signal over noise by scale, not of
  drawn detail.
- **Light does not explain it.** The first version gave 0.67 at equal light and concluded that the gain
  comes from light. That assumed that light sets the reading. The review measured it on night 11's slab:
  6.2 times the light raises the reading by 3 to 12 %.
- **Night 11 over the single shots:** four sensor positions raise the reading by 25 to 36 %, mostly by
  removing the false fine texture that one shot leaves. At equal noise the difference in drawn detail is
  6 % [5, 7] (review, MEASURED).
- **Night 11 over the published capture:** both are four-shot, so positions do not explain 2.07 either
  (ARGUED). Magnification, aperture and the new mounting are not separated here. It reads above the
  predicted 1.7 to 1.9 and does not confirm that figure.
- **The lamp.** It fell during night 11 (31 % by the review). Since light moves the reading so little,
  the effect is small; my derived 1.97 is withdrawn.

**The survey picture itself (MEASURED).** Its two halves (every second frame, step 90) read **1.55**,
range 1.46 to 1.59, against the published capture on 74 tile pairs. Sharpened 1.55, with 2 % noise 1.30,
reduced and enlarged 1.20, open ground 0.005; by region 1.28 to 1.67. The equal-light figure for it is
withdrawn too. It was read on tiles that are sharp in night 11, so it speaks for that slab only. The
halves are twice as widely spaced as the picture, so 1.55 should understate it (ARGUED). The
defocused-area control is not valid in this reading: it uses night 11's depth map, and those areas are
sharp in the survey.

## G. The owner's first pairs

`crops/pairs/`, captions in `captions.txt`. At Web size and the same framing the finest bands (0.3 to
0.5 cycles/px) hold 1.7 to 2.1 times the published picture's contrast, the coarser ones 1.0 to 1.3. Both
sides were developed here with the same global settings and without Adaptive (`crops/pairs/pairs.json`),
so the comparison is like for like, but the right side is the published weevil's master developed again
and not the owner's finished file. Making the owner's Web file from the owner's HDR file by this route
differs from the real one by 0.0003 PQ at the median; a one-pixel shift reads 0.028.

## The survey as a finished picture

`crops/survey/`, captions in `captions.txt`. **The recipe.** The published side is the owner's own file,
which has Adaptive in it. The close-ups were developed with the global settings of
`tables/recipe-published.json`, which lack Adaptive, so the capture is not the only difference. Applied
to the published master, that recipe is 0.23 stops brighter than the owner's file at the median and up
to 0.69 in the middle tones (4 to 16 nits), so the close-ups look a little lighter there (review,
MEASURED). With the owner's saved edits the comparison between the two close-ups comes out the same
(review). The folder name `same-recipe/` is kept only because the paths are in use. The ground key was
set to this stack's own ground (0.000136, threshold 0.000285, from the engine's print); night 11's key
is five times too high here and cuts into the eye and the black body.

**What a night would add.** Night 11 had 25 times the light a plane, but its four sensor positions
matter more (part F). The survey holds 0.71 of night 11's contrast power at 0.10 to 0.15 cycles/px, near
the limit of Web size, and 0.41 at 0.25 to 0.30 (`tables/shared.txt`; the coherence falls to 0 for
wrongly paired tiles). Part of that is the optical restoration, which the engine gives only to four-shot
stacks. Crops: `three-ways/web-2150-4100.png`, `three-2800-4800.png`, `three-1300-2300.png`,
`highlight-2449-5340.png`. Night 11 covers the back and the knee only, so the foot, antenna and eye have
no such comparison.

**Two pointers from the review, not derived again here.**
- On night 11's slab, four shots of 1.3 s reach 97 % of the detail reading of four shots of 8 s
  (MEASURED there, on the bright textured tiles only; dark parts are not covered). That would cut a
  night's exposure by about 84 minutes (DERIVED there).
- The upper leg's deep blue comes out a dull blue-green in both close-ups. Night 11 shows the same
  balance, so it is the new mounting and light and not single shots (ARGUED there).

**Brightness (MEASURED).** With the recipe above the published picture is brighter: by 0.83 stops at the
median over the cells of the animal lit in both, 0.92 on the summed light (`scripts/level.py`,
`tables/level.txt`; the close-up against itself reads 0). By part it runs from 0.59 on the foot to 1.20
on the outer antenna. At 0.9 stops more exposure the sums agree to 0.06 stops and the colour saturation
is the same (0.55 and 0.57). The outer antenna stays about 0.4 stops darker, so there the lighting
differs and not only the exposure. The gain does not lift the ground at 300 px and more from the animal:
99.8 % or more stays exactly black. The single-shot stack holds up: at full size a slight blue speckle
shows in the dark knee scales, and the scales stay separate and textured. The review gets 0.91 stops
from the masters. Crops: `matched/`, beside `same-recipe/web-whole-published.png`.

**The bright dots on the ground (MEASURED).** The dot at (2690, 128) is light in one frame only: frame
107 of 141 has 633 DN on one sensor site, with 70 and 25 DN on two neighbours. The same site reads 4 DN
or less in the frames before and after, and its excess has a median of 0 over the capture
(`scripts/dots.py`, `tables/dots.txt`). So it is not dust, which would follow the subject through many
frames, and not a hot or stuck site, which would be bright in every frame. The likely cause is a
particle striking the sensor (ARGUED). Two fainter ones, at (8011, 583) and (9181, 5457), behave the
same.

- **How many:** three in the 11 million px of open ground read, so about 16 over a whole frame (DERIVED
  from three; the 95 % range is 3 to 48). Those on the animal pass for glints. The brightest is a purple
  speck about 4 px wide.
- **The engine does not remove them.** Its defect map is off by default, and it corrects fixed sites
  from a calibration, so it would not catch these. The sensor has only 3 fixed sites over 40 DN here.
- **Four shots a plane do not remove them either.** The first version said they follow from one shot a
  plane. In the review's plants a four-shot group keeps 40 to 47 % of a speck on green sites and about 1
  % on red and blue. Lane `qf-specks` has this now.
- The desktop's dust-dot clearing should remove the few that show (UNVERIFIED).

**Opening it in the desktop** (read from the source at this base, UNVERIFIED in a running desktop).
Library, "Add folders...", one stack per folder. The folder must hold the 141 frames alone: night 11's
survey folder also holds empty planes and shots at other exposures. That needs a permanent copy of about
4.6 GB, which `scripts/mkarm.py` can cut (`svp` in `batches`); the `.ARW.straw` archives are accepted as
they are. The owner would then stack it once in the desktop, which also gives it its own ground key and
lets Adaptive measure it. Nothing was written to the library.

## H. Spill round near parts (MEASURED)

- At f/8 a glint out of focus grows by 0.090 native px a unit (`tables/disc-growth.txt`, read to 450
  units; the plan review derived 0.11). That is about 270 px at 3,000 units and 570 px over the whole
  depth (DERIVED).
- **The stacked picture does not show halos of that size.** From four edges against open ground the
  light falls under 0.0005 of the master's scale within 36 to 54 native px (`tables/spill.txt`; open
  ground reads 0). At the root of the leg, where it stands far over the back, it is about 2 % of the
  body's level 60 px out. The published weevil has it there too.
- **The ground.** The master's far ground is about 0.00011, and a band of about 200 to 600 px round the
  animal falls to 0. The ground key removes both: four hand-drawn areas of open ground are 99.90 to 100
  % exactly black (`tables/ground.txt`; 0.1 nits added everywhere reads 0 % black). Worst place:
  `crops/survey/ground-worst-2500-3560.png`.
- The planned depth is the depth of this survey, so this is what it would look like at one shot a plane.
  Four-shot planes add the restoration and the glint layer, which were not seen over this depth.

## I. Highlight groups on every second plane (MEASURED)

Night 11 at step 34 with highlight groups on every plane, against the same with the groups off every
second plane. All four-shot base groups are kept: 384 shots become 256, and the ones saved are the short
ones (1.3 s and 1/8 s against 8 s). The time saved was not measured, and it does not halve a night.

- Fine contrast is equal at the median (1.000 in all four bands); single tiles run from 0.64 to 1.39.
  Bright px (green over 1) read 0.997 at the median, 10 % of them under 0.83 to 0.93
  (`tables/tilecmp-rungs.txt`).
- In the six places viewed the two look alike (`crops/rungs/`).
- **Before relying on it:** one subject, one slab of 32 planes, one lens. It needs a search of the whole
  frame for the worst highlights rather than six places, a range where focus moves faster between
  planes, a second subject, and a timed run.

## A fault seen in the engine, not traced

Night 11's four-shot master shows pale square frames round some bright glints, clearest at (3185, 4540)
and (2278, 4366); the survey shows none there (`crops/squares/places-x8.png`). Lane `qf-glintsquares`
has it.

## What could not be established

- Whether the engine's base map, on which the plants sit, is true beyond what the engine-free estimate
  can see.
- The rotation along the close tile's range. The survey's is settled at 1 to 3 mrad at most (part A).
- Any four-shot result over the whole depth: only single shots exist there.
- The Adaptive part of the GlitterWeevil recipe on the survey: it is measured by the desktop, which was
  not run.
- One commit (e71779d56) carries the previous commit's message; it holds the thinned and own-score
  tables.
- What makes 2.07: magnification, aperture and mounting were not read apart.

## Kept on disk

`C:\strehl-scratch\impl\qf-closeupp0\runs\svpf\`: the survey's `master.tiff` (sha256
`8bfc410b934c3deb...`), `render.log`, and its HDR files (`pub-own.avif` at the published file's global
settings, without Adaptive, `lifted.avif` 0.9 stops brighter, `gw-own.avif` GlitterWeevil). Arm records
and render logs are kept beside it. The other masters and every scratch copy of a capture are deleted.
