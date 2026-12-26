# A kept window carried to the finished picture

Ledger row `agent-toolbox-build-window-finish-2026-12-25`. The plan stands in this file's first commit.
DN are of 65,535 in the linear master, whose glints pass that by far. Edge: over 256 px from a cut side.

**W1: does a finished window equal the whole render's master there?**

- **Yes, to the bit, for a window that a render fills from now on,** given that render's own merge and
  its own numbers, which it leaves. MEASURED on made stacks, from 256 px off a cut edge on. Folded
  anew it was within 0.03 DN on mine and 0.25 on the reviewer's, from 896 px on. `.edge` says which.
- **For the three windows kept before, no, but nearly.** Their renders left no kernels. I worked them
  back out of the masters. The part of each place that was not used for that then agrees to 0.03 DN on
  99 % of values (dragonfly 0.055), and at worst to 0.14 DN on the scarab, 5 on the beetle and 37 on the
  dragonfly, on a glint.
- **So a crop from an older window is a preview of a place, made of kept shots.** Folded anew, today's
  arm missed the master by up to 23 DN on the scarab, 213 on the dragonfly and 11 on the beetle, at the
  places judged (the review, MEASURED).
- **Measured on the window alone, no.** One value in a hundred is wrong by 480 to 1,430 DN.

## What there is now

`strehl window KEPT --finish [--measured FILE | --alone] [--light FILE] [--camera NAME:ISO]` folds the
window and runs the engine's own glint layer, restoration and colour on it. In the bench it is
`finish(w, recipe)`, and `finish(w, light=array)` for a merge made in Python, marked `handed_in`. The
result stands in `fold.json` under `finished`: a window, which switches, whose numbers. Not cleared,
not timed, like `strehl window`. A fill now also writes `finish.json` and its SHA-256: gains, matrix,
stops, ceilings of the shorter exposures, noise, the subject's level, the three kernels as f32. A
changed, missing or foreign record is refused, and one that lacks `beyond` (what a window
cannot repeat), gains, matrix, subject or ceiling.
Tone, ground key and knee are of the whole picture and never touch the master; `look` and `develop`
take them from the photograph.

A render's bytes are main's. MEASURED: the made stack through main's build and this one, on the card and
on the processor: master, depth map and the photograph's pixels are the same.

## W1 and W2 on made stacks (MEASURED)

`cargo test --locked --release -p strehl-cli --test pits-whole`, and by hand its ignored test
`a_finished_window_inside_the_picture_is_the_master_there` (2816 x 2560, restoration on).

| Finished | Values that differ | Greatest, DN |
| --- | --- | --- |
| Same light, the render's numbers, from 256 px on | 0 | 0 |
| Own fold, from 896 px on (the fold's own edge) | 928,356 | 0.031 |
| **Must fail:** `STREHL_GLINT_LAYER_RADIUS=8` | 183,625 | 4,275 |
| **Must fail:** red and blue kernels swapped | 10,725,054 | 2,132 |
| **Must fail:** measured alone, from 896 px on | 2,153,830 | 32 |

A render that cannot write the record, on a full disk for example, says so and still ends well: its
master is whole. The lib's tests fail as on main (13 by name); one more, on another test's setting,
failed in one run of four. On the small made stack the fold's own light gives 0 as well; the subject's
level times 40 gives 13,088.

## W1 and W2 on the three kept windows (MEASURED)

The masters are other lanes' whole renders of the same placing, today's switches. White balance and
matrix come from their logs exactly, the subject's level to one decimal. The kernels were solved with
the engine as the forward model, on the left part of a place and, where there is one, a master without
the glint layer. The right half only judges, though I saw its figures while I chose how many rounds to
run. The light is the render's own merge, `whole.f32`. Below, all of the place but its edge: middle /
99 % / greatest.

| Handed in | Scarab | Dragonfly | Beetle |
| --- | --- | --- | --- |
| **Recovered kernels** | 0.0001 / 0.009 / 0.2 | 0.0005 / 0.024 / 37 | 0.0004 / 0.059 / 5.4 |
| Judged half only | 0.0001 / 0.008 / 0.14 | 0.0005 / 0.055 / 37 | 0.0002 / 0.027 / 5.1 |
| Measured alone | 12.9 / 1,433 / 26,973 | 6.0 / 746 / 175,017 | 0.9 / 479 / 54,650 |
| Must fail: radius 8 | 0.01 / 1,165 / 901,009 | 0.002 / 148 / 219,216 | 0.01 / 70 / 147,958 |
| Must fail: red, blue swapped | 0.8 / 119 / 4,880 | 3.6 / 225 / 48,858 | 0.7 / 523 / 65,347 |
| Must fail: restoration off | 2.2 / 1,798 / 120,898 | 6.1 / 991 / 325,073 | 2.5 / 1,521 / 131,506 |
| Another subject's level | 0.0001 / 0.012 / 333 | 0.0005 / 0.029 / 369 | 0.0005 / 0.93 / 1,025 |

The level's wrong value shows in one value in a hundred at most: 99 % misses it, the greatest does not.

**An arm, not only today.** Two whole renders of the scarab and two of the dragonfly exist with the ring
switch and with the layer off. The window, under today's numbers, was held against them:

| Whole render of | The window misses it by | The arm itself moved today's by |
| --- | --- | --- |
| scarab, ring | 0.0001 / 0.010 / 0.2 | up to 492,590, 26 % of values over 1 |
| scarab, layer off | 0.0001 / 0.012 / 0.4 | up to 1,044,622, 20 % |
| dragonfly, ring | 0.0005 / 0.025 / 48 | up to 370,915, 14 % |
| dragonfly, layer off | 0.0005 / 0.026 / 57 | up to 2,528,843, 9 % |

So for a switch of the glint layer the window says what the whole render says. An arm that changes the
merge (pit cure, join) would measure slightly other kernels in a whole render: not tested.

**The edge.** With the light handed in, differences over 1 DN reach 110 px inwards on the scarab.
256 px is stated. A fold of its own has the fold's wider edge too: see `fold`'s page.

**Card and processor** give the same values, to the bit, from the edge on, on the scarab and the
dragonfly (MEASURED, `card.py`, `card2.py`). At the peak 6.3 GB private, 2.3 GB in memory, on the card.
Folded anew, not handed in, today's scarab is within 0.9 DN of the master from 700 px on (99 %: 0.012),
the dragonfly within 37 (1.8). From 256 px on, the fold's own edge shows: 99 % 20 and 41 DN.

Commands, in the lane's scratch: `w1.py SUBJECT PROGRAM ROUNDS`, `w2.py PROGRAM SUBJECT...`, `depth.py`,
each a call of `strehl window STORE --finish --measured RECORD --light whole.f32 --camera ILCE-7CR:100`.

## First use: four arms on the green scarab

`window-finish/`: native size, then three times as developed at the owner's settings, 2.5 stops darker
and 2 stops brighter. Folded on the processor, all under today's numbers. The first column is one sharp
shot of the place, through the same restoration without a layer. Ten places are the brief's, in its
order: six of the glint-shape lane, four of the join's review. The eleventh is the review's.

**"Pit cure" is two switches here and in every sheet:** two reads (`STREHL_PYRAMID_PITS=two-reads`) and
the haze evidence (`STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast`). "Ring, 8" is the glint layer
with its ring switch and radius 8.

![Pit cure: two reads and the haze evidence](window-finish/scarab-three-places.png)

Light in green within 12 px, as a share of the sharp shot's (MEASURED), and what is seen:

| Place | Today | Pit cure | Cure, ring, 8 | Join mended | Seen |
| --- | --- | --- | --- | --- | --- |
| 3960,4561 | 0.76 | 0.88 | 1.02 | 0.76 | today and cure: a square halo of rings round the blue glint |
| 4137,4517 | **0.16** | 0.27 | **1.00** | 0.41 | today: glint gone, crumbs and a violet speck |
| 3889,5698 | 0.99 | 1.00 | 1.00 | 0.98 | black teeth at the green glint's left, not with the ring |
| 4143,4786 | 0.98 | 0.99 | 1.00 | 0.99 | today half of the pale disc is painted olive |
| 4240,4515 | 0.85 | 0.86 | 0.90 | 0.85 | the cure brings back the hair and specks on the pit's floor |
| 4266,4286 | 0.98 | 0.98 | 0.99 | 0.94 | join: grey teeth on the glint's left |
| 4263,5029 | 0.99 | 1.00 | 1.01 | 1.01 | alike |
| 4100,4904 | 0.98 | 0.99 | 1.00 | **0.60** | join: the glints' tops are flat and eaten |
| 4595,4212 | 0.94 | 0.98 | 1.00 | **0.36** | join: ragged core; today and join lose the specks |
| 3835,5157 | 0.77 | 0.99 | 1.01 | 0.91 | today dark crumbs above the glint |
| 4869,4976 | 0.55 | 0.53 | 0.65 | 0.54 | **a small gold glint is gone in every arm** |

- **The pit cure with the ring switch and radius 8 is the nearest to the sharp shot, or level, at
  the first ten.** By the distance of the roots within 12 px. At 3889,5698, 4143,4786 and 4263,5029 all
  are close.
- At 4869,4976 every arm loses the glint, and that arm lies farthest from the shot (0.46, the others
  0.41): it paints a pale brown disc there. With the layer off the glint stands (the review: 3,831 DN
  at most, 586 under today's layer). It is a fault of the glint layer.
- The pit cure alone helps the ground and the pits, but leaves the broken glint and the halo.
- The join's mend with today's layer repairs 4137,4517 in part and breaks 4100,4904 and 4595,4212.

One sharp shot is a fair judge of a glint and its near ground, not of ground that lies deeper. It was
chosen for its sharp glint, and the ring switch takes a glint from such shots. So this judge favours
that arm. The two places nearest to a cut side lie 222 and 251 px from it. At all ten, today's fold is
within 3.3 DN of the whole render's master in the middle and 212 at 99 %, beside glints of 460,000 and
more (MEASURED, `atplaces.py`). Nothing of that can be seen in the crops.

**What the restoration changes in the judgement: nothing in the order.** Each fault of the merge is
there after it (`scarab-before-and-restored.png`). It sharpens faults with the rest: the rings round
the blue glint and the grey teeth of the join stand out more after it, not less. It hides none.

## First use: four harms on the dragonfly

`dragonfly-four-places.png`, Strehl's plain settings: no settings of a person were found for it. The
merge is today's in every column. The sharp shot of the hair is plane 54; an earlier sheet showed plane
47, which is sharp on the glint and not on the hair. The last two places are the review's. How much of
the layer-off picture's fine structure each arm holds within 6 px (MEASURED, a projection):

| Place | Today, before and restored | Ring, 8, before and restored |
| --- | --- | --- |
| 1820,5552, the blunted lit hair | 0.37, 0.40 | 0.33, 0.37 |
| 3155,4707, the ridge painted flat | 0.04, 0.05 | 0.00, 0.01 |
| 2794,3190, a dark fold beside a teal glint | 1.01, 1.01 | 0.36, 0.35 |
| 2836,2718, a small glint and its ground | 0.37, 0.56 | 0.11, 0.17 |

**The restoration brings none of them back.** The hair stays a blunt block. Today a disc of about ten
pixels lies on the ridge. With the ring and radius 8 the paint is far larger, with straight sides, and
the ridge is gone for some 40 px. With the layer off both are whole. At 2794,3190 the ring with radius
8 smears the fold away. At 2836,2718 it lays a pale round haze that no shot shows. So the arm that is
best at ten of the scarab's places does the most harm here. It is not ready to be a default on this
evidence.

## Limits

- One set of numbers serves all arms, so that only the arm differs.
- The beetle's ceiling of 60 is a guess: its log does not say it. A wrong one, 7.9, was plain to see.
- Recovered kernels fit this place's light. They are no measurement of the lens.
- The kept windows were filled by an older build: their finishes are marked for a look only.
- A second render into a kept window rewrites `finish.json`. A setting outside the window's key, such as
  the photograph's exposure, is then the last render's. Said on the page of `finish`, not mended.
- Refused: a render with region repair, a guide tone, calibrated fusion or the measured chroma filter.
- Not done: whole renders, fills or joins of real stacks, timing.
