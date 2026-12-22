# Lane qf-javanicafinish: the jewel beetle, finished

> **Later findings, 2026-12-22:** the dark body's coloured speckle is the animal's own, not noise
> ([qf-unionnoise.md](qf-unionnoise.md), not reviewed). The defect hunt on this picture and its haze finding
> are in [qf-javanicahunt.md](qf-javanicahunt.md).

> **Status, 2026-12-22: finished, not reviewed.** Pass 1's picture is the finished one. Three passes are no
> better. The two repair programs were tried on the three passes, and both do what they should.

Branch `impl/qf-javanicafinish`, based on main 36d40d881. No code, no build, no capture. Nothing was
published, and nothing was written into the owner's library, captures or settings. Scripts, tables, the
recipe and the crops are under [qf-javanicafinish/](qf-javanicafinish/). Scratch is
`C:\strehl-scratch\impl\qf-javanicafinish\` (`W` below). "Looks" means my eye on crops.

## 1. The picture from pass 1

**Input (VERIFIED).** *Cyphogastra javanica*, `caps\javanica\stack-1797937805213-651`: 107 planes, four
6 s shots a plane at f/8 and ISO 100, focus step 45, and a group of four 0.6 s shots on every second
plane. 644 frames. sha256 of the first frame's archive 8ca4ceb67a3f9b1c..., of the last
c54000745e25aa79.... The folder's listing was the same before and after every stack.

**Program (VERIFIED).** Candidate 23's `strehl-cli.exe`, sha256 54092a1e55f27006..., build
`desktop-86ea3d4578ae6eba`, GPU fold. Every run with its settings and hashes is in
[tables/ledger.txt](qf-javanicafinish/tables/ledger.txt); the environment is in
[scripts/render.py](qf-javanicafinish/scripts/render.py).

**Stack (MEASURED).** 107 planes placed, none refused. 94 groups were assembled from their four shots and
13 rebuilt from measured positions. The master is d8cc0d6c4dcadf16.... A second run with the saved
alignment gave the same bytes.

**Develop.** The published green-gold scarab's edits (contrast 20, vibrance 50, saturation 10 and its
Adaptive settings), Adaptive measured again on this master, exposure +0.5, ground key seeded on this
master. The recipe is [recipe/recipe.json](qf-javanicafinish/recipe/recipe.json). The exposure is my
choice, between trials at 0 and +1.

| File in `W\runs` | Size | sha256 |
| --- | --- | --- |
| `p1-Web.avif` | 6.4 MB | cd278fb893185896... |
| `p1-HDR.avif` | 9504 x 6336, 67 MB | b131eeaf96f87504... |

**Faults seen in it (looks).**

- Two dashed lines, a red one at the right edge, (9190, 1195) to (9500, 1060), and a green one on the
  left wing case, (1260, 5000) to (1455, 4901). They are **hot sensor sites**, traced by the speck
  review, whose work this is. A fixed site is drawn once a plane while the alignment changes the scale.
  They are left in every picture here.
- A fibre, some crumbs and two white flakes on the pronotum. They are on the animal.
- A soft patch at the front of the head near (8570, 2480). It probably lies outside the captured depth
  (ARGUED).

**The eye (MEASURED).** Its brightest broad area, 50 px square at (7324, 1319), is **258 nits**, a quarter
of the export's 1000 nit limit and a little over its reference white of 203. The largest single channel
anywhere in the eye is 679 nits, so nothing in the eye reaches the limit. The PNG crops clip at 203 nits,
which is why the eye looks flat there. A tone-mapped version lies beside each plain crop.

**Noise in the dark body (MEASURED,** [scripts/darknoise.py](qf-javanicafinish/scripts/darknoise.py)**).**
Fine noise over light in the flattest tenth of the blocks, in the finished full-size pictures:

| Brightness | This picture | Green-gold scarab, published | Green scarab, published |
| --- | --- | --- | --- |
| 0.15 to 0.4 nits | 4.2 % | 3.9 % | 3.3 % |
| 0.4 to 1 nits | 6.5 % | 3.4 % | 2.9 % |
| 1 to 3 nits | 6.3 % | 4.1 % | 3.4 % |
| 3 to 10 nits | 6.7 % | 5.9 % | 6.7 % |

Between 0.4 and 3 nits the dark body is about 1.5 to 2 times as noisy as the published pictures at the
same brightness. Darker and brighter than that the difference is small. Fine
texture counts as noise here, and this animal is textured everywhere, so the figures are upper limits.
Control: 5 % added noise raised the reading as it should (6.5 to 8.5 %).

### The ground key on the animal

Correction: the first report said the key blackens 5.6 % of the animal. That was wrong. The mask of the
ground had missed two pockets of open ground at the top edge. The mask now used was checked by eye.

| Share of the animal (MEASURED) | This picture | Green-gold scarab |
| --- | --- | --- |
| exactly black | **0.76 %** | 0.07 % |
| black or darkened by the key | 5.1 % | 0.14 % |

So the fault is about ten times larger on this animal, but small. It lies on the darkest blue of the wing
cases. The worst 400 px window, (1745, 3189), is 29 % black. The green scarab has none, but its published
ground was made with another key setting.

**Was detail recorded there? Yes, faintly (MEASURED).** In the master the holes hold 2.8 times the light
of the open ground, and are blue. Structure 4 to 8 px wide is 9 times what the open ground shows. Structure
under 1 px is only 1.2 times, so the finest detail there is noise.

**The smallest change in settings.** Computed from the master with the engine's rule
([scripts/keyholes.py](qf-javanicafinish/scripts/keyholes.py)), which agrees with the export on 99.96 % of
the pixels:

| Threshold | Animal black | Black or darkened | Ground not black, over 12 px from the animal |
| --- | --- | --- | --- |
| 0.000393, as measured | 0.76 % | 5.1 % | 0.07 % |
| x 0.85 | 0.42 % | 3.6 % | 0.12 % |
| x 0.70 | 0.20 % | 2.2 % | 1.51 % |
| x 0.50 | 0.05 % | 0.8 % | 5.85 % |

The ground comes back below about 0.85. A lower key therefore halves the holes and cannot remove them: the
darkest wing case is as dark as the lightest ground. Softness 0 would also remove the darkening round the
holes (DERIVED from the rule). The recipe has no setting that ties the key to the subject mask or to a
distance from the animal (VERIFIED in `recipe-finishing.rs`: threshold, softness, pedestal, on or off).

**What it looks like (looks, crops `key-wing-*`, `key-antenna-*`).** At normal light the holes cannot be
found, with the key on or off. Two stops up they are plain black with round edges, and with the key off the
same place is an even, very dark blue with a few faint specks. At 0.85 there is little to see of the gain.
With a hard edge (softness 0) it looks worse: the holes get sharp round borders. **So no setting is worth
changing for this picture.** An exactly black ground with an untouched animal needs a key that knows
where the animal is, and that is not in the settings.

## 2. With and without the 0.6 s highlight groups

The same stack with `STREHL_HIGHLIGHT_FUSION=off`: master 7f7ebc09f9ff3357.... White level differs by
0.023 stops between the two masters, and the exposure was corrected by that much.

**The groups bring back the colour of the small burnt glints. They also make the two large white flakes too
dark, and draw a thin dark line round the brightest edges.**

- **Burnt places (MEASURED).** Without the groups, 127 spots (8,142 px) of the master reach 0.8 of white.
  72 of them are neutral white at their brightest pixel. With the groups, none of the 127 is.
- **Is the colour true? (MEASURED against the 0.6 s raws,**
  [scripts/witness.py](qf-javanicafinish/scripts/witness.py)**).** At 33 coloured places burnt in the 6 s
  shots, the hue differs from the 0.6 s shots by a median of 6 degrees with the groups, and by 21
  without. The seven brightest glints, all on the green rim of the wing case, are within 12 degrees with
  the groups; without, they turn blue, violet or pink. Control: at 39 places not burnt, the 6 s and 0.6 s
  raws agree to 1.3 degrees.
- **The flakes are too dark (MEASURED against the raws,**
  [scripts/flakelight.py](qf-javanicafinish/scripts/flakelight.py)**).** See the table. The two exposures
  agree with each other in the raws, so the ratio between them is not the cause. On darker ground away from
  glints both pictures are right (0.055 against 0.056).
- **Dark line (looks).** 1 to 2 px wide, with a pale line outside it, round the two flakes and parts of the
  wing case's rim. It is not there without the groups. At 100 % it shows round the flakes. On the rim
  near (2040, 1150) there are also small violet and blue patches that do not belong. The cause is
  looked for in another lane.
- **Does it show? (MEASURED,** [scripts/seen.py](qf-javanicafinish/scripts/seen.py)**).** Of the 127 burnt
  spots, 122 differ visibly at full size and 125 at Web size (more than 3 units of delta E ITP).

| Flake, no burnt site | 6 s raw | Without groups | With groups |
| --- | --- | --- | --- |
| (3310, 5075) | 0.875 | 0.894 | **0.589** |
| (3265, 5030) | 0.738 | 0.712 | **0.546** |
| (3250, 5115) | 0.603 | 0.651 | **0.480** |
| (3260, 5170) | 0.655 | 0.676 | **0.585** |
| (3245, 5145) | 0.538 | 0.590 | **0.501** |

Green light over the 6 s pin. The raw is the best single plane, over a disc of 3 px. All places are in
[tables/flakelight.txt](qf-javanicafinish/tables/flakelight.txt).

Crops, all tone-mapped alike: `groups-*.png`, listed in
[crops/captions.txt](qf-javanicafinish/crops/captions.txt).

## 3. The highlight colour roll-off

**With the groups it does nothing (MEASURED).** The master with `STREHL_HIGHLIGHT_KNEE=off` is
**byte for byte the same**, d8cc0d6c4dcadf16..., and so is the HDR export. The groups raise the level at
which the roll-off starts for the whole picture, and it then changes no pixel of this one. The switch does
work: without the groups it changes the master (b233c42ed6b9bf7e...).

**Without the groups it takes colour from glints that are not burnt, and the picture is better with it off
(MEASURED and looks).** It changes 9,762 px of the master by more than 0.01. At a limit of 0.05 there are
149 spots; 148 could be measured, one lies at the frame's edge.

| Spots changed | Number | Pixels | Saturation, 0.6 s raws | Roll-off on | Roll-off off |
| --- | --- | --- | --- | --- | --- |
| no burnt site within 5 px, in any 6 s shot of the 54 planes checked | 75 | 398 | 0.64 | 0.43 | 0.49 |
| a few burnt sites | 47 | 733 | 0.86 | 0.40 | 0.74 |
| many burnt sites | 26 | 7,497 | 0.94 | 0.38 | 0.76 |

- **Hue against the 0.6 s raws.** Not burnt: about 12 degrees off either way. Badly burnt: 33 degrees with
  the roll-off, 20 without. The light does not change, only the colour.
- **Visible.** At full size 61 of the 75 unburnt spots and all 73 others differ visibly; at Web size 62 and 72.
  At Web size the unburnt ones differ by a median of 7 units and the burnt ones by 38, so the eye
  finds mostly the burnt ones.
- **Is anything worse with it off?** No hard edges come (the steps inside the changed spots get a little
  smaller, 128 against 140). One pixel reaches the 1000 nit limit, against none. A few burnt cores show
  small violet or cyan patches where they were white (looks: the hair, the rim, the larger flake). They
  are seen enlarged, not at 100 %.
- **Looks.** On the rim of the wing case the picture without the groups and with the roll-off off is the
  cleanest of the three: green to yellow, no white band, no dark line, no violet patches
  (`rolloff-rim-tone_x1950_y1050_400x1.png`). Its hue in the burnt cores is less true than with the groups.

These are medians. The 0.6 s raws exist on every second plane only. Colour differences of single pixels
also hold coding noise of the two exports, so spots were counted from 4 px up at full size.

## 4. Square outlines round glints

**Not a visible fault here.** The counter of lane qf-glintsquares passes its controls, then marks 24 of
4,757 glints, on the masters with and without the groups alike (MEASURED). I looked at all 24 at 6 times.
One, (1494, 2341), has a pale ring round its core. The others are round or uneven glints, or parts of the
bright rim. Fine rings about 2 px apart lie round many of them, for example (2929, 6214). They are not
square. Two crops: `outline-candidate-*.png`.

The counter does not see the dark outline of section 2.

## 5. One pass against all three

**Three times the frames do not make a visibly better picture of this animal.** Detail and noise stay as
they were. The hot-site lines get wider and the black ground needs help. Pass 1's picture stays the finished
one.

**Input (VERIFIED).** `caps\javanica-union\passes-1-2-3`: 321 planes, focus step 15, 1,936 frames, the
three passes woven together. Pass 2 is 3.4 % and pass 3 5.7 % brighter than pass 1. The folder's listing
was the same before and after every stack.

**Stack (MEASURED).** Candidate 23, same settings. 321 planes placed, none refused; 264 groups assembled
from four shots, 57 rebuilt from measured positions. Master
8770b257f62362b7.... The alignment on in-focus tiles failed here (2.55 px at a span of 4 planes, against
0.16 for the ordinary map), and the program took the ordinary map; on pass 1 it was the other way round.
The passes lie about 2 px apart and the map follows that. No doubling is seen in any crop.

**Same light, same key.** The exposure was matched by the light of the two masters (0.506 stops). The union
is cropped 1 % tighter, so places were moved by a map fitted to the pictures (median error 0.56 px,
[scripts/register.py](qf-javanicafinish/scripts/register.py)). All numbers are in
[tables/union-plain.txt](qf-javanicafinish/tables/union-plain.txt).

| Question | Answer |
| --- | --- |
| Noise in the dark body | **Not lower** (MEASURED). Table below. |
| Detail | None gained. Fine bands 0.95 to 1.00 of pass 1's on the body, 0.89 to 0.95 in the pits and the eye. The noise band falls alike, so this may be noise or a little detail. |
| Banding from the brightness step | None (MEASURED). Light by pass differs by 0.02 %; the null's limit is 0.19 %, and the real step planted reads 5.7 %. |
| Six-plane pattern of the highlight groups | None: 0.2 % round the flakes, null limit 0.8 %; 3 % planted is found. |
| Levelling of planes in the product | The pyramid path has none (VERIFIED in the log and the command's own refusal of `--photometric`). Nothing here asks for it. |
| Hot-site lines | Not fainter. A line becomes a band of two or three rows of dots (looks). |
| One-shot hits, six places | Two about the same, three brighter, one gone (brightest pixel). |
| Dark line round the flakes, violet patches on the rim | The same (looks). The flakes are as dark as before, one of them darker. |
| Glow beside the eyes | Below the lower eye, 20 to 40 px out, 0.74 to 0.26 nits against 0.50 to 0. The upper eye shows no such gain. |
| Cost, one run each, other work on the PC | 3 min 27 s against 1 min 28 s; peak memory 33.6 against 30.9 GB. |

| Fine noise over light, flattest tenth | One pass | Three passes |
| --- | --- | --- |
| 0.15 to 0.4 nits | 4.2 % | 4.4 % |
| 0.4 to 1 nits | 6.5 % | 6.8 % |
| 1 to 3 nits | 6.3 % | 6.0 % |
| 3 to 10 nits | 6.7 % | 6.2 % |

Averaging three times the frames would give 1.7 times less. That did not happen. **The cause is not shown.**
The fold's log gives a hint (section 8): in the finest band it averages 21.4 % of the places in the union and
26.3 % in one pass; at the others it leans on one plane. Fine texture counts as noise in this measure, so part
of the figure could never fall.

### The ground: why the union opens without a black ground

**Finding for the product (MEASURED).** On the plain union, `develop --seed-ground-key` says "no background
region: the largest dark flat region at any floor is 1.82 % of the frame (needs 4 %)". The desktop uses the
same rule, so it would open this stack without a black ground (DERIVED). No rule was changed here.

- **It fails the test of flatness, not of darkness.** My copy of the rule
  ([scripts/groundfit.py](qf-javanicafinish/scripts/groundfit.py)) gives the engine's own numbers on pass 1
  (11.6 % of the frame, pedestal 0.000142, threshold 0.000392) and its 1.82 % on the union.

| Largest region of 32 px blocks | Dark enough | Flat enough | Both |
| --- | --- | --- | --- |
| One pass | 15 to 17 % | 8.07 % | 8.07 % before it is grown |
| Three passes | 13 to 15 % | 1.82 % | 1.82 % |

- **Main cause: hot sensor sites.** A fixed site is drawn once a plane, so three times the planes draw three
  times the dots. Dots over 8 deviations rise from 1,644 to 4,672 a megapixel of open ground. On ground
  that carries light, the blocks flat enough fall from 93 % to 75 %. With the dots filled in they are 94 %
  again, which is the control for the cause.
- **Why sites and not strikes (MEASURED,** [tables/dotlines.txt](qf-javanicafinish/tables/dotlines.txt)**).** A fixed site
  is moved by the scaling, so its dots lie in a line that points away from the middle of the frame. In pass
  1, 39 % of the dots have two neighbours in one direction, against 13 % in the other directions. Dots scattered at
  random give 13 and 9 %. In all ten of the fullest tiles that direction is the one away from the middle, to
  within 4 degrees. About 30 % of the dots lie on lines that show by this count; short lines and single dots are not
  counted, so it is a lower limit for sites. In the union the dots are too dense for this count: it barely finds
  lines planted there. There the hot-site program is the test (section 6).
- **Not veil.** Close to the animal the union's ground is darker (15 to 30 px away: 160 against 212, light
  x 1e6), far from it a little lighter (left edge 272 against 218).
- **Not the brightness step between passes**, as far as this test sees: the light does not follow the plane
  number modulo 3 more than in pass 1, which has no such step (spread 0.029 against 0.055).

**A second finding: the band beside the animal is crushed to zero (MEASURED).** Restoration leaves a band
of ground beside the animal with almost no light. In the union it is wider and deeper: 7.4 % of the open
ground's blocks lie at or under zero, against 0.7 %. Such a block can never pass the test of flatness, which
compares with its own median. In the finished picture the band cannot be seen, because the key makes all
of the ground black. Pair, light x1267 on both sides:
`ground-crushed-band_master_x8850_y3700_400x1.png`; there 25.7 % of the pixels are at or under zero, against 13.0 %.

**The key used for the pictures.** The rule's own arithmetic, on pass 1's ground moved to the union, gives a
threshold of 0.000892, because the dots raise it. That would turn 6.33 % of the animal exactly black and
darken 16.5 %. Pass 1's own threshold, 0.000392, turns 0.72 % black (pass 1: 0.75 %) and leaves 0.18 % of the
open ground not black (pass 1: 0.06 %). The second was used
([recipe-union.json](qf-javanicafinish/recipe/recipe-union.json),
[tables/keyholes-union.txt](qf-javanicafinish/tables/keyholes-union.txt)).

## 6. The union with the hot-site program

Program of lane qf-hotsites, sha256 80c98ecc485af917..., `STREHL_HOT_SITES=stack`, the rest as in the plain
union. Master 2bdc6d11a6f9cd11.... It solved its own alignment and got the plain union's. All MEASURED on the
masters ([scripts/hscompare.py](qf-javanicafinish/scripts/hscompare.py),
[tables/union-hotsites.txt](qf-javanicafinish/tables/union-hotsites.txt)).

- **It takes the union.** 3,263 sites found in eight groups, 77 of them at 20 DN or more; 4,429,917 samples
  repaired in the fold. The frames' excess was 0.82 to 1.54 of the map's.
- **The ground key works again, by the program's own word:** "seeded on opening: background 6.8 % of the frame,
  pedestal 0.000147, threshold 0.000533". The largest flat region is 4.58 % where 4 % is needed, so it
  passes narrowly. That threshold is higher than pass 1's and turns more of the animal black, about
  1.9 % (measured on the plain union at 0.000535).
- **The lines on the animal are gone.** 96 to 99 % of their light is taken out. Most lines on the ground are
  gone; at least one strong one stays, near (9200, 4650).
- **The animal is left alone.** 0.29 % of its pixels change. Over 4 px from a changed place the change is
  0.002 % of the light in the median, 2.2 % at the 99.9th percentile. Under the strong track across the
  detailed front corner of the pronotum, no scar is seen (`hotsites-union_master_x2450_y1100_400x1.png`).
- **In the finished picture** both named lines cannot be found (`unionh-red-line_*`, `unionh-green-line_*`). The
  body's noise is that of the plain union (6.8, 6.0 and 6.2 % from 0.4 to 10 nits), so hot sites are not why
  three passes are no quieter
  ([tables/union-hotsites-finished.txt](qf-javanicafinish/tables/union-hotsites-finished.txt)). Export: `W\runs\u3h-HDR.avif`, 40b08c6ab4d15843....
- **Cost.** 3 min 30 s against 3 min 27 s, peak 33.7 against 33.6 GB; one run each.

| Open ground | One pass | Plain union | Union, hot sites corrected |
| --- | --- | --- | --- |
| Dots over 8 of its own deviations, a megapixel | 1,644 | 4,672 | 3,344 |
| Dots over a fixed level (light x 1e6 over 150), a megapixel | 1,312 | 4,124 | 2,471 |
| Flat blocks on ground that carries light | 93.2 % | 75.2 % | 92.4 % |
| Finest noise, light x 1e6 | 14.2 | 17.7 | 12.8 |
| Blocks at or under zero | 0.7 % | 7.4 % | 7.0 % |

About three fifths of the added dots are gone. The rest still lie on lines more often than scattered dots do (22
against 10 % over chance), so weaker sites stay
([tables/union-hotsites-ground.txt](qf-javanicafinish/tables/union-hotsites-ground.txt)). The crushed band is as wide
as before: that is another cause, and it now holds the flat region close to the limit (ARGUED).

## 7. The union with the flake fix

Program of lane qf-glintsquares, sha256 c4b434aa7e8d7b71..., `STREHL_HIGHLIGHT_VARIANCE=rank`, the rest as in
the plain union. Master 2bde824ed89d6381.... It solved its own alignment and got the plain union's. MEASURED
([scripts/flcompare.py](qf-javanicafinish/scripts/flcompare.py),
[tables/union-flakefix.txt](qf-javanicafinish/tables/union-flakefix.txt)).

**The flakes get their light back.** Where nothing is burnt, the union without the 0.6 s groups shows what the
6 s shots hold, on the same grid. The fix agrees with it.

| Green light at (place on pass 1) | Plain union | With the fix | Without groups |
| --- | --- | --- | --- |
| (3310, 5075) | 0.588 | 0.901 | 0.907 |
| (3265, 5030) | 0.386 | 0.517 | 0.516 |
| (3250, 5115) | 0.544 | 0.821 | 0.832 |
| (3260, 5170) | 0.631 | 0.731 | 0.756 |
| (3245, 5145) | 0.605 | 0.732 | 0.761 |
| (3290, 5050), burnt | 0.818 | 1.148 | 1.072 |

- **Bright places that are not burnt** lie 0.076 stops under the 6 s shots in the median of the plain union, and
  0.010 with the fix. In the worst tenth it is 0.70 and 0.19 stops, so some darkening stays.
- **Pale patches on dark places beside bright ones: none** of 40 px or more within 60 px of bright light.
  Twenty were planted and twenty found.
- **Hue** at 32 burnt coloured glints, against the 0.6 s raws: a median of 6.5 degrees off with the fix,
  7 in the plain union, 15 without the groups. One dull glint, (8069, 767), turns further away than before.
- **Reach.** 0.07 % of the frame changes by over 5 %: 35,231 px brighter, 10,681 darker.

- **Looks** (`flakefix-union-*.png`, left plain, right with the fix). The dark line and the pale line round both flakes
  are gone. The edge is soft, with a thin pink and violet fringe left. On the rim the dark and violet patches
  near (1990, 1090) are gone or pale, and the yellow and green run through. Nothing looks worse beside bright
  places at normal light or two stops up. Enlarged four times, two faint green dots show in the dark that
  are fainter in the plain union, at (3312, 5060) and (2044, 1126). At Web size the change is barely seen.

## 8. For the lane that looks for the cause of the noise

Folder `W` is `C:\strehl-scratch\impl\qf-javanicafinish\`.

**The log lines.** Each log holds the line twice. The first is the program's quick preview, the second the
final fold. My first report quoted the preview's 27.8 and 41.6 % by mistake.

| Log | Line | Text |
| --- | --- | --- |
| `W\runs\p1\render.log` | 1039, preview, 14 frames | ensemble band 0 : 41.6% of coefficients averaged, mean selection 0.547, measured noise 0.321 of the model |
| `W\runs\p1\render.log` | **4740, fold, 107 frames** | ensemble band 0 : **26.3%** of coefficients averaged, mean selection 0.711, measured noise 0.314 of the model |
| `W\runs\u3\render.log` | 1971, preview, 41 frames | ensemble band 0 : 27.8% of coefficients averaged, mean selection 0.695, measured noise 0.318 of the model |
| `W\runs\u3\render.log` | **12869, fold, 321 frames** | ensemble band 0 : **21.4%** of coefficients averaged, mean selection 0.754, measured noise 0.317 of the model |

The gate's own line (`averaged :`) reads 30.5 % (p1, line 4731) and 24.0 % (u3, line 12860) in its finest band.

**"The flattest tenth of the blocks"** ([scripts/darknoise.py](qf-javanicafinish/scripts/darknoise.py) `<HDR avif
or .npy> ...`). Input: the full-size HDR export, luminance in nits. The blur of 1 px is taken off. In blocks of
32 px with no black pixel: the robust deviation of the rest (1.4826 times the median distance from the
median) over the block's median light. Blocks are sorted into brightness bands by that median light; the figure is the 10th
percentile of a band's blocks. It is not the same blocks in both pictures. It reads the developed
picture, so contrast, Adaptive and the key are in it. Texture raises it; blur lowers it.

**Masters.**

| Picture | File | sha256 |
| --- | --- | --- |
| One pass | `W\runs\p1\master.tiff` | d8cc0d6c4dcadf16882fdef67fd627ff7429d618a27bbdda00788db399a1f56a |
| Plain union | `W\runs\u3\master.tiff` | 8770b257f62362b742c6ca647289553c2fc3c0f795037458efbaa12f29e2bea1 |
| Union, hot sites | `W\runs\u3-hs\master.tiff` | 2bdc6d11a6f9cd11036314ff4832e370be4be1b58ec164bcfa34e1e1f81c48f0 |
| Union, flake fix | `W\runs\u3-fl\master.tiff` | 2bde824ed89d638128d442747c9c44bbf1986db7b74d419debba1909e5d2eeb8 |

Beside each lie `result.depth.tif` (page 0 is the plane index, one value per 16 px),
`result.four-shot-groups.json` and `render.log`.

**Warp maps to reuse** (`MAP_FROM=` in a `render.py` batch, or `STREHL_WARPMAP` on a copy). The private cache
folders were deleted after every run, so there is no cache to reuse; only the maps were kept.

- Pass 1: `W\maps\p1-infocus.warpmap.txt` (sha256 cd6ecfb95424d803...). A run from it gave the same bytes.
- Union: `W\work\u3\passes-1-2-3-b0a44189ec1a148e.warpmap.txt` (sha256 d6de98ec4c996775...). Its header says
  "ordinary map chosen", and the placements read in it and in the file beside it start alike. A run of the
  union from a saved map was not tried.
- Pass 1 to union, for the same place in both: `W\work\reg-u3.json`.

**One command per picture.** `EXE` is `C:\strehl-scratch\impl\integration\c23\package\strehl-cli.exe`. The
scripts take the render lock themselves.

```
stack    python -I scripts/render.py <batch>, one line in the batch:
         stack p1 C:/strehl-scratch/impl/rig/caps/javanica/stack-1797937805213-651 <out folder>
         stack u3 C:/strehl-scratch/impl/rig/caps/javanica-union/passes-1-2-3 <out folder>
develop  EXE develop <master> --recipe <recipe> --seed-ground-key --without-side-files --out <out.avif>
             --export-presets W/owner/export-presets.json --preset HDR      (or --preset Web)
```

| Picture | Recipe, in `qf-javanicafinish/recipe/` | Exposure | Key: pedestal, threshold |
| --- | --- | --- | --- |
| One pass | recipe.json | 0.5 | seeded by the program: 0.000142, 0.000393 |
| Plain union | recipe-union.json | 0.5058 | in the recipe: 0.000142, 0.000392 |
| Union, hot sites | recipe-union-hotsites.json, `EXE` of lane qf-hotsites | 0.5060 | seeded: 0.000147, 0.000533 |
| Union, flake fix | recipe-union-flakefix.json | 0.5080 | in the recipe: 0.000142, 0.000392 |

**Scratch.** Keep for that lane: `W\runs\p1`, `u3`, `u3-hs`, `u3-fl`, the `*-HDR.avif` and `*-Web.avif` of those four,
`W\work\{p1,u3,u3-hs,u3-fl}`, `W\maps`, `W\work\reg-u3.json`, `W\work\recipe-*.json`, `W\owner`, `W\ledger.txt` and `W\view`. Lane
qf-glintsquares also reads `W\runs\p1-nohl` and `W\work\p1-HDR.npy`. The rest of `W` may go. The masters of the arms
`p1-map`, `p1-kneeoff`, `p1-nohl-kneeoff` and `u3-nohl-kneeoff` were deleted; the ledger has their settings and hashes.

## Repeat it

```
python -I scripts/render.py <batch>            stack p1 <capture> <out>, and the arms with MAP_FROM=<map>
python scripts/adaptive.py make <master> <recipe> 0.5 <recipe out>
python scripts/dev.py <batch>                  preset p1-hdr <master> <recipe> HDR <out.avif>
python scripts/keyholes.py ...                 tables/keyholes-*.txt
python -I scripts/witness.py raw ... ; hue ... tables/hue-places.txt, tables/hue-knee.txt
python scripts/glints.py top ... ; burnt ...   tables/burnt.txt
python ../qf-glintsquares/detect.py controls ; count ...
python scripts/match.py <p1 master> <recipe> <union master> <recipe out>
python scripts/register.py <p1 HDR> <union HDR> <json> ; groundfit.py ... ; groundlook.py ...
python scripts/part5.py u3                     tables/union-plain.txt and the union-* crops
python scripts/hscompare.py ...                tables/union-hotsites.txt
python scripts/flcompare.py ... ; witness.py hue ...   tables/union-flakefix.txt
python scripts/locked.py <tag> <GB> <log> <command>    any of these under the render lock
```
