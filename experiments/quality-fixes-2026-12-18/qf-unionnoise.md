# Lane qf-unionnoise: why three passes joined are no quieter than one

State: done on 2026-12-22, not reviewed. Nothing was built and nothing here ships. What was not done is at the end.

## What this changes

- **The dark body's coloured speckle is the animal, not noise.** It is in one raw four-shot group, dot for dot, in three separate
  captures, before any fold or sharpening (section 6).
- **No averaging work is proposed for this beetle.** Averaging three finished passes takes 23 % off the noise figure in the darkest class and
  the eye hardly finds it (section 5).
- **The union buys nothing in the dark body.** Its finished figure equals one pass's (section 1).
- **One lead stands, for very dim scenes.** With planted truth, averaging three neighbouring planes before the fold leaves a quarter of
  today's error in coarse detail and less than half in middle detail (section 4).
- **"1.5 to 2 times as noisy as the published scarabs" compared surfaces, not noise.** The measure behind it cannot tell this
  beetle's fine sparkle from noise.
- **More light:** two more stops (25 s against 6 s) do not make the finished dark body look cleaner. A brighter lamp would mostly buy
  shorter groups with less movement in them, and weaker hot sites, not a visibly cleaner dark body (section 7).

**The case.** Three captures of one jewel beetle (Cyphogastra javanica), 107 planes each at focus step 45, were joined
into one stack of 321 planes at step 15. The finished picture's dark body came out as noisy as one
capture's (lane qf-javanicafinish, part 5).

**Inputs.** Under `C:\strehl-scratch\impl\rig\caps\`: pass 1 `javanica\stack-1797937805213-651`, pass 2
`...1797942814101-651`, pass 3 `...1797948399444-651`, the union `javanica-union\passes-1-2-3`. All four shots, 6 s, ISO 100,
f/8. Every listing (name, size, time) was the same before and after each run. Program: candidate 23,
`C:\strehl-scratch\impl\integration\c23\package\strehl-cli.exe`, sha256 54092a1e55f27006. Other lanes were working on
the PC throughout; there are no timings here.

## 1. Is it true, and what kind of noise is it?

### How it is measured

- **One pixel grid.** The passes and the union are drawn on the same pixels: each pass gets the union's own solved placements
  for its planes (joined plane = 3 x (plane - 1) + pass), and the coverage scale is off in all four
  ([mkmaps.py](qf-unionnoise/scripts/mkmaps.py), [render.py](qf-unionnoise/scripts/render.py)). The map's digest rule was
  written again in Python and gives the union's and pass 1's known digests.
- **What differs between two passes is noise that averages.** What two passes show at the same place is the animal, or
  a pattern that stays put. [noise.py](qf-unionnoise/scripts/noise.py) takes the light finer than 1 px, in 32 px blocks, and splits it that
  way. The blocks are chosen by brightness and by how flat they are in pass 3, which is not in the
  figure.
- **A pattern fixed on the sensor counts as noise that averages here.** The same sensor site lies 2 to 10 px apart in the three
  passes' pictures (DERIVED from the maps), so it cannot stay put.

### Result on the linear masters

MEASURED, robust deviation over the light, the flattest tenth of the blocks
([split-masters-unregistered.txt](qf-unionnoise/tables/split-masters-unregistered.txt) and its JSON in scratch):

| Finished brightness | One pass | of it, differs between passes | Average of three passes | The union |
| --- | --- | --- | --- | --- |
| 0.4 to 1 nits | 5.3 % | 4.4 % | 4.0 % | **5.4 %** |
| 1 to 3 nits | 5.1 % | 3.5 % | 4.1 % | **5.0 %** |
| 3 to 10 nits | 4.7 % | 2.7 % | 4.1 % | 4.6 % |

- **The finding is true and the finish lane's estimator is not at fault.** In the flattest blocks of the dark body most of what it reads
  is noise that averages (4.4 of 5.3; in squares, 70 %). The rest, about 3 % of the light, is the same in both passes:
  texture, for the most part.
- **The union makes no use of its extra planes there.** Three independent pictures averaged read a quarter less there.
- By plain variance instead of the robust figure, texture and flakes rule: 28 % for one pass, 26 % for the average of three. A
  measure that is not robust cannot see this noise at all.

**With the passes laid on each other first** (MEASURED, [split-masters-reg.json](qf-unionnoise/tables/split-masters-reg.json)),
the same split reads:

| Finished brightness | One pass | Differs between passes | Repeats between passes | Average of three | The union |
| --- | --- | --- | --- | --- | --- |
| 0.4 to 1 nits | 5.4 % | 4.6 % | 2.8 % | 4.4 % | 6.0 % |
| 1 to 3 nits | 5.2 % | 3.4 % | 4.0 % | 4.5 % | 5.3 % |
| 3 to 10 nits | 4.8 % | 2.4 % | 4.1 % | 4.4 % | 4.7 % |

"Repeats" is the square root of the difference of the squares (DERIVED).

**The union's own alignment leaves the passes apart.** Pass 2 lies 0.53 px and pass 3 0.60 px off pass 1 in the median tile, 0.68 and
0.78 px in the 90th percentile. The offset changes with depth: for pass 2 from (0.0, -0.6) px at the first planes to (0.5, 0.0) px at the
last ([shifts.py](qf-unionnoise/scripts/shifts.py)). In the planted test of section 4 a slip of 0.5 px takes away all that more planes give.
So part of what the union could have gained in fine detail is lost in its alignment (ARGUED; not tested on the beetle).

### Result in the finished pictures

The finish lane's recipe, key and noise measure, each picture on its own blocks
([finished-noise.json](qf-unionnoise/tables/finished-noise.json)). MEASURED:

| Brightness | Pass 1 | Pass 2 | Pass 3 | The union | Average of three, laid on each other |
| --- | --- | --- | --- | --- | --- |
| 0.4 to 1 nits | 6.8 % | 6.9 % | 6.9 % | **7.1 %** | 5.2 % |
| 1 to 3 nits | 6.2 % | 6.3 % | 6.4 % | **6.1 %** | 5.4 % |
| 3 to 10 nits | 6.5 % | 6.4 % | 6.7 % | 6.3 % | 6.0 % |

On the same blocks for all pictures the first row reads 5.7, 5.5, 5.4, 5.6 and 4.3 %. An earlier figure of this lane, 7.1 %
for the union against 5.6 % for one pass, came from a comparison that chose its blocks in pass 3 and moved the pictures
onto each other. It is withdrawn. The union's finished dark body is as noisy as one pass's, not noisier.

### Controls

Planted into the real union picture: noise in each pass, a pattern that stays, one that moves by (2, -1) px, nothing, and a shift.

MEASURED on the masters' light, flattest tenth, 1 to 3 nits, noise finer than 1 px
([control.json](qf-unionnoise/tables/control.json)):

| Planted | It must read | It reads |
| --- | --- | --- |
| Noise in each pass, 7.45 % | 7.45 % differs | 7.54 % |
| A pattern that stays, 7.69 % | nothing differs | 0.00 % |
| Noise 7.52 % and a pattern that stays, 5.03 % | 7.52 % differs | 7.36 % |
| Noise 7.44 % and a pattern moved by (2, -1) px, 4.70 % | 8.80 % differs | 8.62 % |
| Nothing | 0 | 0.00 % |
| A shift of 0.2 px | 0 | 1.8 % (up to 2.5 % at 0.4 to 1 nits) |

A left-over shift therefore reads as a little noise, so "differs" is an upper figure where the texture is strong. On open ground the texture of
the planted picture is glow and dots, and the figures there are not used.

## 2. What the fold does with extra planes

VERIFIED by reading `crates/strehl-core/src/pyramid.rs`; the GPU fold runs the same formula
(`crates/strehl-gpu/src/fold.wgsl`, `select_weight`).

- **The weight.** For each place and band: r = (the plane's local detail energy less a floor) / floor / 64, raised to a power. The floor is
  twice the modelled noise. The power runs 4, 6, 8, 8, 8, 8, 8 from the coarsest to the finest band. A plane
  with twice the energy gets 256 times the weight: nearly winner-take-all.
- **One vote.** Green light alone votes, and one weight map serves all twelve colour planes of a band.
- **The ensemble gate** puts the plain mean of ALL planes in place of the choice, but only where the whole stack looks like
  noise: no plane stands out, neighbours in depth do not agree, and the typical level is low. That mean takes in planes
  far out of focus. An average over just the planes in focus does not exist in the default fold.
- **It does allow for the number of planes.** The limit for "one plane stands out" comes from noise folded with the same number of
  planes, and the two "planes agree" limits grow with N / 17 (`STREHL_ENSEMBLE_N_REF`, `depth_scaled`).
- **What goes wrong in a dark place with faint texture.** The gate rightly says "there is detail", so the choice stands. But each
  plane's energy there is mostly noise, so the choice goes to the plane whose noise is loudest. Three
  times the planes give three times the tries.

**What the log line counts.** "ensemble band 0 : x % of coefficients averaged" is the share of all places of the finest band,
over the whole frame with its open ground, that go wholly to the mean of every plane. It says nothing about
how many planes share the weight elsewhere, and nothing about the dark body. In the final folds it reads 26.3 % (one pass) and
21.4 % (union); on the common grid 25.0 to 26.3 % and 21.7 %. The first report's 41.6 and 27.8 % were the quick
preview's.

**What sets the restoration's strength.** After the fold one filter sharpens the whole picture (`optical-restore.rs`). Its gain in a band is
`target x S / (S + N)`, where S and N are read from the odd and even half-stacks **on the sharp, in-focus tiles**.
More planes lower N there, so the filter pushes harder: a designed noise rise of 8.1 in the union against 5.8, 5.1 and 6.6 in the
passes (VERIFIED in the logs). That is right for the tiles it was measured on. But it is one filter for the whole frame,
and on the dark body the noise did not fall, so there the noise is only pushed up more.

**Not separated on the beetle:** how much of the union's figure comes from the fold and how much from the restoration. The runs without
restoration were stopped when the speckle turned out to be the animal.

## 3. What was tried before

| Earlier work | What it found | What differs here |
| --- | --- | --- |
| Ensemble gate, 2026-11-02; N / 17, 2026-12-05 | shipped; cured the many-tries error on open ground | the dark body passes that gate |
| `frontier-2026-12-10/fusion.md` | the fold carries about twice an ideal average's noise; more planes do lower it on textured bright skin; not where one plane's detail is about as weak as its noise | that weak case is this beetle's dark body |
| Power 1 or 2 in every band | noise down, but dark areas 3.6 to 9 % lighter and fine detail lost | tried again below against the planted truth: the same loss |
| A8, F-A (`matched-fusion.md`) | refused by the planted truth: they soften bright texture | the proposal below leaves the choice and its powers alone |
| `STREHL_FUSION=depth`, `surface`, `calibrated` | haze, beads, lifted darks; CPU fold only | not used |
| Hunt log: repeats averaged per plane | noise falls as it should and detail is kept | the same idea, with neighbouring planes as the repeats |

## 4. A planted truth: what three times the planes could give

[plant3.py](qf-unionnoise/scripts/plant3.py) uses the harness that refused A8 (`plant2.py` and the test `plant_fold` of branch
`impl/matched-fusion`, 3dc8bcaa9; the engine's own `BandMerge`). The scene, the through-focus law, the faults and the score are its own.
The branch's `pyramid.rs` holds all of today's lines and only adds switches. One change to the test: its powers can be set
([harness-edit.py](qf-unionnoise/scripts/harness-edit.py)).

Error against the planted scene over one pass's, for detail of 0.06-0.15 / 0.15-0.30 / 0.30-0.50 cycles a pixel. MEASURED; smaller is
better. The whole table: [plant3.txt](qf-unionnoise/tables/plant3.txt).

| Arm | Bright (noise x 0.1) | Butterfly (x 1) | Dim (x 3.16) | Very dim (x 10) |
| --- | --- | --- | --- | --- |
| All planes, today's fold | 0.99 / 1.06 / 0.67 | 0.50 / 0.45 / 0.46 | 0.58 / 0.57 / 0.72 | **0.82 / 0.86 / 0.97** |
| Average of the three finished passes | 0.97 / 1.04 / 0.67 | 0.48 / 0.43 / 0.44 | 0.38 / 0.38 / 0.56 | 0.43 / 0.60 / 0.92 |
| **Three neighbours averaged, then the fold** | 1.00 / 1.13 / 0.73 | 0.47 / 0.41 / 0.42 | **0.30 / 0.29 / 0.46** | **0.22 / 0.36 / 0.81** |
| All planes, power 2 | 8.7 / 6.3 / 1.5 | 1.92 / 0.97 / 0.41 | 0.35 / 0.28 / 0.39 | 0.68 / 0.76 / 0.96 |
| All planes, power 1 | 33 / 18 / 3.1 | 6.2 / 2.5 / 0.58 | 0.61 / 0.36 / 0.39 | 0.63 / 0.71 / 0.95 |
| One pass blurred by 0.5 px (must fail) | 3.2 / 2.3 / 1.3 | 1.41 / 1.15 / 1.01 | 1.02 / 1.01 / 0.99 | 1.00 / 1.00 / 1.00 |
| The best linear sum (a bound) | 0.22 / 0.45 / 0.34 | 0.16 / 0.23 / 0.29 | 0.12 / 0.16 / 0.33 | 0.05 / 0.13 / 0.56 |

- **The beetle's finding comes out of the plant.** On bright or fairly noisy texture the fold turns three times the planes into
  half the error. The dimmer the place, the less it does, and in the very dim row next to nothing.
- **Averaging three neighbours first is the best arm wherever noise matters**, and better than averaging finished
  pictures in the dim rows. Its detail is 0.97 to 1.00 of the full stack's in the two coarser bands and 0.95 to 0.98 in the finest.
- **On bright, clean texture it is level with today's fold.** One planted scene reads 0.73 against 0.67 in the finest band, two
  others 0.29 against 0.30 and 0.69 against 0.68.
- **Both halves of it are needed.** At x 10, telling the fold a third of the noise without averaging gives only 0.52 / 0.68 / 0.96.
  Averaging without telling it is no better than one pass (1.2 to 1.3 / 1.0 / 0.96).
- **Lower powers fail as before**, by 6 to 33 times on bright texture.
- **Alignment comes first.** With passes 2 and 3 drawn 0.5 px off, every way of joining is worse than one pass in the two coarser bands
  (at the butterfly's noise 28 / 11 / 2.2 for the average). The score holds the first pass's position fixed, so part of
  that is a plain displacement; the detail it delivers falls from 0.92 to 0.86 and from 0.78 to 0.63.

## 5. The average of the three finished passes, as a picture

[average.py](qf-unionnoise/scripts/average.py) averages the three linear masters, once as they lie on the common grid and once with
passes 2 and 3 laid on pass 1 first. [dev.py](qf-unionnoise/scripts/dev.py) develops both with the finish lane's recipe.

- **The noise falls by 23 %** in the darkest class (6.8 to 5.2 %), 14 % in the next and 8 % in the third (table in section 1).
- **Averaged as they lie, the passes lose 2 to 7 % of the finest detail.** The union's map leaves passes 2 and 3 0.53 and 0.61 px
  off pass 1 (medians over textured tiles).
- **Laid on each other first they keep it**: 0.99 to 1.01 of pass 1's detail, with 0.01 px left. The step is cheap: a smooth shift field
  fitted in tiles. Its control, a smooth 0.795 px shift planted in a crop of the real union, reads 0.800 px.
- **By eye the gain hardly shows.** At native size, two stops up, the fine coloured speckle of the dark body is there in pass 1,
  in the average and in the union, dot for dot. I would not replace pass 1's picture for it. All three
  pictures contain pass 1, so this look alone does not prove that the speckle repeats; section 6 does.

Crops ([crops/](qf-unionnoise/crops/), pass 1, average, union from left to right, 400 px a panel, places in
[captions.txt](qf-unionnoise/crops/captions.txt)).

**What the product would need for several sessions of one subject:** the same framing; one shared alignment solve, or a
registration of the finished pictures to each other; one gain a pass (0.968 and 0.953 here, for the 3.4 and 5.7 % step). Each
pass had its own highlight groups put in before the average. Burnt glints were not checked separately.

## 6. The animal, the sensor or the program?

**The test.** Three captures of the same ten focus positions: pass 1's planes 68 to 77 and the two arms of the exposure test of 22
December, at 6 s and at 25 s (`stack-1797966867078-651` and `stack-1797968031987-651`; f/8, ISO 100, all four shots). 40 places of
256 px on the dark pronotum. Each raw group is put together with no demosaic, no fold and no sharpening
([armsraw.py](qf-unionnoise/scripts/armsraw.py)). The captures share no photon. On the sensor the animal lies about 9 px apart in them, so
a pattern of the sensor cannot repeat at the animal's place.

MEASURED, light finer than about 2 px, per cent of the light, held within 3 robust sigmas a place
([armsraw-all.json](qf-unionnoise/tables/armsraw-all.json)):

| One raw group | Pass 1, 6 s | Arm A, 6 s | Arm B, 25 s |
| --- | --- | --- | --- |
| The animal: what repeats | 27.7 | 26.3 | 23.6 |
| Everything else | 11.0 | 9.3 | 7.5 |
| Noise the sensor model expects | 9.4 | 9.0 | 4.2 |

- **The animal is about three times the noise** in one raw group at 6 s.
- **Not the program.** Nothing but the four shots' own samples is in these figures.
- **The sensor's own pattern is small.** Night 11's dark groups at 8 s hold 0.28 DN of it through the same filter (0.33 with 0.3 DN a site planted;
  0.35 with hot sites; null 0.00; [darkgroup.py](qf-unionnoise/scripts/darkgroup.py), [dark8.json](qf-unionnoise/tables/dark8.json)). That is about
  0.8 % of the 27 DN of light here at 6 s (DERIVED; other day, other warmth).
- **The column "sensor" in the tables is not used.** At this offset the skin's regular grain repeats on itself, so that figure is not
  zero for the animal alone.
- **Controls.** A made-up beetle, sensor pattern and noise read back right in all three scripts. The neighbouring-plane test
  ([speckle.py](qf-unionnoise/scripts/speckle.py)) passed its made-up test and was not run on the beetle; the three captures answer its question.

Look at [raw-group_p1-6s-25s_plane6](qf-unionnoise/crops/raw-group_p1-6s-25s_plane6_x3101_y2237_320.png) and
[plane7](qf-unionnoise/crops/raw-group_p1-6s-25s_plane7_x3750_y2757_320.png).

**The defect hunt's halves.** It found the speckle alike in two halves of the shots (0.84 to 0.96). Its script averages shots 1 and 2, and 3 and 4,
as they lie on the sensor, so a sensor pattern would repeat in both halves too. That test rules out frame-to-frame noise
only (VERIFIED by reading its `raws.py`).

**Between passes in the finished pictures** the same holds in the quietest blocks: 4.0 % repeats against 3.4 % that differs at 1 to 3 nits (section 1).
That measure looks between the dots, so its figures are smaller than those above.

## 7. What more light would change

**The finished pair, 6 s against 25 s** (MEASURED). Ten planes each, the same focus positions and settings, each with its own alignment, the
25 s master brought to the 6 s arm's light before the development ([arms.py](qf-unionnoise/scripts/arms.py)). All ten planes are used. In the 6 s arm
two groups slipped and one moved, in the 25 s arm eight slipped (the rig lane's table); the program rebuilds them. Dark
pronotum, [arms-split.json](qf-unionnoise/tables/arms-split.json):

| | 6 s | 25 s |
| --- | --- | --- |
| Finish lane's noise figure, all ten planes | 10.1 % | 10.8 % |
| The same where planes 6 and 7 are sharp (both arms pass there) | 10.8 % | 11.2 % |
| Fine detail that pass 1 shows too, 6 s = 1, planes 6 and 7 | 1 | 1.08 and 1.10 |
| The same, planes 1 to 10 | 1 | 1.05 to 1.16 |

- **By eye: the same skin with the same dots, the 25 s side a touch crisper, not cleaner.** At
  [normal light](qf-unionnoise/crops/dark-mid_a6-b25_x2985_y2190_400.png), [two stops up](qf-unionnoise/crops/dark-mid_a6-b25_x2985_y2190_400_2ev.png), and
  [a darker place two stops up](qf-unionnoise/crops/dark-mid-2_a6-b25_x3086_y3207_400_2ev.png).
- The noise figure does not fall because it reads the animal's own sparkle.
- The noise alone in these two finished pictures has no clean figure here: what the arms do not share also holds small differences in
  movement and sharpness.
- Why the finished 25 s picture shows more fine detail is not known. The restoration's gain is nearly the same in both (2.35 and 2.41 in green at
  0.3 to 0.4 cycles a pixel, from the logs). Its noise gate for single samples may let more through at 25 s (UNVERIFIED).

**What movement inside a 25 s group costs** (MEASURED, one plane alone as the program builds it, restoration off,
[arms-one.json](qf-unionnoise/tables/arms-one.json)):

| Plane | 6 s group | 25 s group | Fine detail, 25 s over 6 s | Red against green, blue against green, at most |
| --- | --- | --- | --- | --- |
| 9 | passes | slipped, rebuilt | 0.89 | 0.06 px, 0.02 px |
| 7 | passes | passes | 0.91 | 0.12 px, 0.02 px |

- **About half of that loss is the measure.** It holds values within 3 sigma of a block, and the quieter 25 s arm is cut lower. With noise added to
  the 25 s raw groups until they match the 6 s arm, their ratio goes from 0.89 to 0.95
  ([control](qf-unionnoise/tables/armsraw-all-noise-added.json)). So the movement costs about 5 % of the fine detail of one group.
- **A rebuilt group is hardly worse than one that passes** (0.89 against 0.91), and no colour edge shows
  ([plane 9](qf-unionnoise/crops/plane9_6s-25s_x3118_y3470_400.png), [plane 7](qf-unionnoise/crops/plane7_6s-25s_x3790_y2498_400.png)). One plane of each kind was looked at.

**What a lamp three stops brighter would do for this beetle:**

| | Now, 6 s | Lamp three stops brighter, 6 s | The same lamp, 3 s |
| --- | --- | --- | --- |
| Noise of one raw group, % of the light (DERIVED, sensor model) | 9 | 3 | 4 |
| The sensor's own pattern (DERIVED) | 0.8 | 0.1 | 0.1 |
| The animal's sparkle (MEASURED at 6 s) | 26 | 26 | 26 |
| Hot sites against the picture (DERIVED) | 1 | an eighth | an eighth |
| Movement by the fourth shot, photosites (ARGUED) | 0.30 | 0.30 | 0.2 to 0.25 |
| Groups refused, of 107 (ARGUED) | 16 to 26 | 16 to 26 | 3 to 14 |

- **In the finished dark body the change would be hard to see.** The 25 s arm is the test for two stops. The average of three passes, three
  times the light, took the darkest class from 6.8 to 5.2 % and the eye hardly found it.
- The movement figures come from 0.30 photosites at 6 s (28.5 s a group) and 0.60 at 25 s (105 s a group), carried to a group of 14 to 17 s. The share of
  refused groups assumes that the size of the movement scales and its spread keeps its form. The same rule gives 7 of 10 for the 25 s arm;
  it had 8.
- **Not known:** the sensor pattern at 6 and 25 s on the sensor as it is now; the cleaner look, if any, in the deepest shadows, which the raw
  groups show and the finished pair does not; other subjects. A smooth dark animal has less sparkle to hide the noise and would gain more (ARGUED).

**Hot sites against light** (MEASURED, by-product). Median excess in DN of the sites mapped in pass 1:

| In pass 1 | Sites | Arm A, 6 s | Arm B, 25 s | B over A, 10 to 90 % |
| --- | --- | --- | --- | --- |
| 5 to 20 DN | 2,070 | 10.0 | 38.0 | 3.4 to 4.1 |
| 20 to 80 DN | 24 | 32.8 | 81.0 | 1.4 to 3.7 |
| 80 DN and more | 12 | 91.5 | 298.0 | 1.4 to 3.7 |

The light rose 3.96 times. So a longer exposure leaves hot sites where they are against the picture. They shrink only when the light
grows and the shutter does not. All of this is from before the camera's manual pixel mapping of 22 December.

## 8. Averaging three neighbours before the fold: the argument

- **Depth of field.** At step 15 two neighbours are a third of a step apart. The plant puts the price at 1 to 5 % of the finest
  detail; the beetle's own through-focus curve was not measured.
- **Scale.** The picture's scale changes by about 0.08 % a plane of a pass (DERIVED from the map: 0.962 to 1.044 over 107
  planes), so about 0.026 % a joined plane: 1.2 px at the frame's edge. The planes must be averaged after they are aligned, never as raw files.
- **Brightness.** Pass 2 is 3.4 % and pass 3 5.7 % brighter. Three neighbours always hold one plane of each, so the step cancels
  by itself.

## 9. The glow outside the lower eye

The finish lane saw more orange glow there in the union. On the common grid there is none: 20 to 40 px out, red
light is 963, 1,107 and 1,069 in the passes and 837 in the union (units of 1e-6 of white; MEASURED,
[glow.py](qf-unionnoise/scripts/glow.py)). So more planes do not cause it. The finish lane's two pictures used different alignments, which I suspect
(UNVERIFIED). No run was spent on it.

The defect hunt found a second effect to keep in mind there: beside bright things the finished picture can hold the least light over
all planes, which wipes the skin's texture in patches 40 to 400 px wide. Any averaging of dim planes needs care near bright things.

## 10. State

- **Done:** the split of the masters, the average of three as a picture, the planted truth, the code reading.
- **Not built:** averaging three neighbours before the fold. The planted gain is real in dim places, but the average of
  finished passes shows that the visible gain on this beetle would be small.
- **Not done:** the union and pass 3 without restoration; the beetle's through-focus curve; dark frames at 6 and 25 s (planned for the
  coming night); burnt glints in the average.
- **Caveats:** all figures are this lane's own and nobody has repeated them. The exposure test has one take an arm. Arm A's light is 6.5 % over
  pass 1's (rig lane); every figure here is taken over the light.
- **Kept in scratch** (`C:\strehl-scratch\impl\qf-unionnoise\`): `runs\p1`, `p2`, `p3`, `u`, `avgr`, `a6` and `b25s` (masters and finished
  pictures), the logs of `b25`, `maps`, `tables`, `batches`, `work` (logs and `armsraw.npz`), `view`, `ledger.txt`. The rest is deleted; the scripts
  and batch files make it again.
