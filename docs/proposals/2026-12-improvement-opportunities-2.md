# Strehl: improvement opportunities, second survey, 2026-12-05

**Status:** Investigation. A second survey of what could be better across the whole of
Strehl, written to go past [the first](2026-11-improvement-opportunities.md) and not to repeat
it. Nothing here is implemented and no product code was changed.
**Date:** 2026-12-05.
**Origin:** the owner's request: the November brief again, with "you should go past that
list … don't duplicate … reach far past all of these … strehl can be avant garde".
**Written against:** `main` at `f4d89cf15` plus the specular-subject lane's uncommitted
working tree (read, not run); installed desktop `desktop-4c24c220cf1a732c`; the Pi host as
deployed.
**Evidence:** [the experiment folder](../../experiments/improvement-opportunities-2026-12-05/README.md):
today's rig session and the analysis of the green scarab stack (scripts, logs, numbers), and
seven reviews written for this document and kept whole under `reviews/` because they carry
the code citations, the sources and the long tail.
**Labels** as in `AGENTS.md`: MEASURED (today, by the script named in the record, unless a
source is given), CODE (the cited lines were read), DERIVED, ARGUED, UNVERIFIED. Effort: S
(days), M (a week or two), L (more).
Everything measured here is author-run, on one subject (the green scarab) in one staging, on
one evening, and has had no independent review.

**What is not in this document.** The roughly 250 items of the first survey (Q, N, R, W, H,
U, O, P, S, T) are not listed again: section 4 says where they stand and which of them the
new items depend on. The specular-subject plan
([2026-12-specular-subject-quality-plan.md](2026-12-specular-subject-quality-plan.md), items
GA to GU) is another lane's work in progress and is referred to, not repeated; where a
measurement made here bears on one of its items, the item is named.

**Identifiers.** New prefixes, chosen not to collide with either document: **I** instruments
(the studio measuring itself), **V** capture techniques, **L** light, **A** alignment and
optics, **E** merge and fusion, **C** capture host and driver, **X** desktop, **D** data,
outputs and the specimen record, **B** bench and environment, **Z** process. A, E, C and X
items 1 to 22, 1 to 13, 1 to 25 and 1 to 62 keep the numbers they have in the review files,
so a reader can go from an item here to its code citations there.

**To read it quickly:** section 1 is the short list; section 3 is what the rig and the
scarab stack showed; section 4 is the state of the first survey; sections 5 to 14 are the
new items by area; section 15 is an order of work and the decisions that are the owner's;
section 16 lists what was looked at and ruled out; section 17 says what is unverified.

## 1. The short list

The whole list is long by request (240 new items in sections 5 to 14). This is what I
would act on first, and why.

**Four things measured today that change what to do next.**

1. **Try f/7.1 or f/8.** On the scarab, one stop down gave 12 to 30 % more fine detail than
   wide open where diffraction alone predicts a loss, and 11 % more depth per plane; two
   thirds of a stop gave four fifths of that; best focus moved by up to two planes on the
   way (section 3.4: two runs that agree, controls passing). Part of the gain may be
   the mirror-like subject and not the lens; a matte target says which in ten minutes, and
   a test with the converter off says whether the converter is the cause. It is the largest
   quality lever found, it costs light and not hardware, and nothing in the product knows
   about it (V1, I5).
2. **The camera's own warmth moves the picture, not the lamp.** About 1 px a minute and 6 to
   12 ppm a minute after switch-on, 5 px in all with a six-minute time constant; ten minutes
   off undoes it and it returns. Focus creeps 0.25 unit a minute with the command unchanged,
   so half an hour later "the same position" is a plane away. A capture that begins soon
   after switch-on, which managed power invites, sits in the steepest part of this. Warm up,
   do not power-cycle between stacks that must agree, re-shoot three sentinel planes in
   every stack, and give the placement model the measured law (section 3.1; B1, V2, V3, V4,
   A25, A26).
3. **Every stopped-down frame is focused away from where the wide-open plane is:** 5 to 8
   units by f/7.1, 10 to 14 at f/8 and f/11. Guide frames and the specular lane's alignment
   sweep are affected today (V5, A29).
4. **On a quiet night the stand is not what limits sharpness.** The fast motion is about
   0.1 px rms, 2 to 5 % of contrast at the sampling limit; the slow vertical wander is
   larger and is what the rigid frame should remove (section 3.2; B5). The stack on disk
   and two short bursts are enough to score the frame before and after, and the "before"
   can only be taken while the old stand is up (B4, I11).

**Defects to fix before anything new.** A saved run with a long log cannot be opened at all
(X56); "shoot again with these settings" does not use that stack's settings (X57); a failed
render is a dead end with no reason shown (X2, X61); a highlight reaction that errors is
dropped with no record, and silences every later one (F2); a per-position shutter list with
error correction on stops the run on its first retake (F1); the Pi's RAM spool is half the
documented size (C12); the merge's weight clamp makes its own numerator subnormal by design
(E10). And two that are derived, not shown: the gate lets noise through on dark tone (E1)
and stops averaging in deep stacks (E2), which together would explain a mottled ground under
the ground key.

**The largest quality levers, in my order.** V1 (aperture). E1 with E2 (measure, then
change). E14 (glints fused as their own layer at their own depth: the physical form of what
the specular lane found). A23 (short-exposure members: stop fitting a free field to them).
V5 with A29. L12 (the two-dollar circular-polariser test on a scarab) and the first survey's
dome. A28 (one measured blur field, with an aperture axis, in place of three assumptions).
E15 (a layered fit where bristles cross).

**What would make it a better instrument to work with.** C1 (one capture program the host
runs: most of sections 5 to 7 are then a few lines each). V3 (sentinel planes). X1, X8, X15
and X17 (checks that stay visible, the capture's events following the stack, "why does this
pixel look like this", and a rig log that scores every change to the bench). Z8 (one
command for a rig evening).

**New kinds of result, where Strehl could lead.** Surface normals of a mirror-like cuticle
from how each glint slides when it defocuses, with no extra frame (V6, D7). Lighting kept
with the photograph and changed afterwards (L1 to L4). A reflectance cube from narrow-band
light and pixel shift (L14) and a wing-membrane thickness map (L16). Orthographic output
and metric depth (D1, D2). A studio that reads its own stand, lens, light and sensor
temperature from the frames it takes anyway (I1 to I13), and says so in the receipt.

## 2. How this was done

- **Read.** The engine, capture crate, host and desktop at the commit above, each by a
  separate review with the first survey and the specular plan in hand and the instruction to
  report only what neither holds: alignment, four-shot assembly, highlights, restoration and
  calibration ([engine-align-optics-review.md](../../experiments/improvement-opportunities-2026-12-05/reviews/engine-align-optics-review.md));
  the merge ([engine-merge-review.md](../../experiments/improvement-opportunities-2026-12-05/reviews/engine-merge-review.md));
  the capture host, bridge and transfer ([capture-review-2.md](../../experiments/improvement-opportunities-2026-12-05/reviews/capture-review-2.md));
  the desktop, driven offscreen through the control interface with screenshots
  ([ui-review-2.md](../../experiments/improvement-opportunities-2026-12-05/reviews/ui-review-2.md)).
  A fifth review went through all 251 rows of the first survey and recorded what became of
  each ([status-of-november-items.md](../../experiments/improvement-opportunities-2026-12-05/reviews/status-of-november-items.md)).
- **Read outside.** Two reviews of the outside world: commercial digital microscopes,
  museum digitisation, other stackers and expert practice
  ([external-systems-and-practice.md](../../experiments/improvement-opportunities-2026-12-05/reviews/external-systems-and-practice.md));
  and the research literature of computational imaging, microscopy and vision, each technique
  scaled to this rig's numbers with a verdict
  ([external-techniques.md](../../experiments/improvement-opportunities-2026-12-05/reviews/external-techniques.md)).
  The GPL and LGPL sources named in `AGENTS.md` were not opened.
- **Ran, on the rig** (camera and lamp through the product's host, `survey` captures that
  are never followed, stacked or listed): nineteen passes over the same ten focus positions
  spread over 65 minutes, with the lamp switched off for ten minutes and then the camera
  switched off for ten minutes (twin planes); four short-exposure focus sweeps at f/5.6
  (twice), f/8 and f/11; a series of twenty exposures at one position from 1/60 s to 2.5 s;
  four-shot groups at 1/60 s, 2.5 s and 1/1000 s; two sets of through-focus sweeps of the
  lit body with compensated exposure (f/5.6, f/8, f/11, f/5.6; then, wider, f/5.6, f/6.3,
  f/7.1, f/8, f/5.6); and single shots against four-shot groups at one position.
- **Analysed, from files already on disk:** the green scarab stack of 2026-12-02 (182
  planes, 91 highlight groups): 20,244 glint tracks through focus in the short exposures,
  and the glints' displacement between the four members of 43 highlight groups.
- **Not done.** No engine, host or desktop change; no render timings (the owner may be
  using the machine); no second subject; no independent review of any measurement here.
  Several ideas rest on one review's reading of code that I did not re-read; they are
  labelled CODE with the review named.

## 3. What the rig and the scarab stack showed

Everything in this section is MEASURED today unless it says otherwise, by the script named,
with the commands, inputs and full numbers in
[the record](../../experiments/improvement-opportunities-2026-12-05/README.md). Lens focus
positions are in the lens's own units (the scarab stack's planes are 7 units apart); "px" is
a photosite of the full frame (9504 x 6336).

### 3.1 The picture drifts because the camera warms, not the lamp

**Method** (`rig/twins.py`, `twin-register.py`): the same ten focus positions photographed
nineteen times over 65 minutes (2.5 s, f/5.6, single shots), each pass registered to the
first by phase correlation on 140 tiles and a similarity fit. Two frames of one position
differ by nothing but time, so the estimator has no defocus to confuse it. Control: a
similarity planted in one frame (150 ppm, 80 µrad, 0.40 and -0.25 px) read back as 148.9
ppm, 79.1 µrad, 0.398 and -0.248 px, residual 0.005 px. Two perturbations: the lamp off for
ten minutes (28.4 to 38.4 min), then the camera off for ten minutes (47.0 to 57.0 min). The
lamp had been on 2.2 minutes and the camera about 4.5 minutes when the first pass began.

| minutes | walk down, px | walk across, px | scale, ppm | roll, µrad | left after the similarity, px |
| --- | --- | --- | --- | --- | --- |
| 2.0 | -1.25 | -0.21 | 23 | 19 | 0.03 |
| 4.5 | -2.43 | -0.50 | 49 | 33 | 0.06 |
| 8.0 | -3.45 | -0.93 | 85 | 53 | 0.09 |
| 12.0 | -4.25 | -0.92 | 118 | 71 | 0.12 |
| 18.0 | -4.70 | -1.16 | 161 | 84 | 0.16 |
| 25.1 | -5.49 | -2.43 | 201 | 114 | 0.21 |
| 27.6 | -5.34 | -2.32 | 202 | 135 | 0.25 |
| *lamp off 28.4 to 38.4* | | | | | |
| 38.5 | -4.32 | -2.36 | 247 | 159 | 0.30 |
| 45.5 | -3.49 | -2.18 | 276 | 161 | 0.34 |
| 46.3 | -3.70 | -2.22 | 278 | 169 | 0.35 |
| *camera off 47.0 to 57.0* | | | | | |
| 57.2 | +2.76 | -2.20 | 224 | 148 | 0.23 |
| 59.2 | +0.80 | -2.50 | 237 | 150 | 0.25 |
| 61.2 | -1.03 | -2.72 | 249 | 159 | 0.27 |
| 64.2 | -2.26 | -2.92 | 265 | 166 | 0.28 |

What the two intervals did (`drift-model.py`, plain differences):

- **Lamp off, 10.9 minutes between passes:** scale +45 ppm (4.1 ppm a minute, against 4.6 a
  minute over the 7 minutes before), walk +1.0 px (it had already turned and was creeping
  back), roll +24 µrad. Neither trend changed.
- **Camera off, 10.9 minutes between passes:** walk +6.5 px, scale -54 ppm, roll -21 µrad,
  and the residue fell from 0.35 to 0.23 px. In the seven minutes after it came back the
  walk returned by 5.0 px (1.0 px a minute at first) and the scale by 41 ppm.

So the heat that moves the picture is the camera's own (or the lens's, which the body
powers). The lamp is not the cause, and a shield would not help.

**Three quantities, three time constants.**

- *The walk* is fast and reversible. After the camera came back it follows
  -4.3 + 7.3 exp(-t / 5.5 min) px (four passes, residual 0.12 px); the first warm-up fits
  the same law with a time constant of 6 minutes and the camera switched on 4.5 minutes
  before the first pass, residual 0.09 px over 21 minutes. After about 25 minutes it turns
  and creeps back by a third. It is almost purely vertical. A power cycle puts the picture
  several px away from where it was.
- *The sensor's temperature* is slower. The frames carry their own thermometer
  (`hot-sites.py`): 46 hot photosites on the unlit ground read a mean excess of 5.2 DN in
  the first minutes, 12.2 DN from 38 minutes on (their brightest tenth went from 18 to 58
  DN), and 6.5 to 8.1 DN just after the ten minutes off, rising again to 9.9 in seven
  minutes. Control sites 6 px away stayed at 0.0 ± 0.3 DN and the ground's level at 5.7 to
  6.4 DN. A factor of 2.4 in dark current is roughly 8 K (ARGUED from the usual doubling
  per 6 to 7 K). The walk does not follow this thermometer (it turned at 25 minutes while
  the sensor kept warming; correlation -0.44); the scale does (0.84).
- *The scale* is slowest and mostly not reversible in ten minutes: it rose for the whole
  46 minutes, lost a fifth with the camera off, and resumed.

**The scale drift is mostly the focus creeping.** With the commanded position unchanged,
best focus moved +1.2 to +1.5 ± 0.17 units in 5 minutes on the glints (`sweep-compare.py`,
two short-exposure sweeps) and +2.0 ± 0.3 units in 8.3 minutes on the lit body
(section 3.4's two wide-open sweeps): 0.25 units a minute both times, an hour apart. At
this lens's 16 to 18 ppm of magnification per unit that is 4 to 4.5 ppm a minute, which is
the scale's rate at the in-focus positions (4.6 to 6). ARGUED from two MEASURED rates: the
lens's focus group, or the barrel, moves as it warms. Over a 30-minute stack that is 7 or
8 units: **a second pass over "the same positions" half an hour later is focused one whole
plane away.**

**What is left after the similarity** grows to 0.35 px rms in 46 minutes. It is largest at
the most defocused positions (0.58 px at the far end against 0.24 at the plane in focus)
and neither an affine nor a quadratic term removes it (`twin-residual.py`; its placebo, the
same fit on shuffled tiles, removes as much). ARGUED: it is the focus creep acting on
defocused glints, each of which moves sideways by its own amount when focus changes
(section 3.4), not a deformation of the rig.

### 3.2 The rig's motion, read row by row

Every exposure of the session, single or four-shot, used the electronic shutter (EXIF
`ShutterCount` stays at 2 through all of them), so a row is exposed later the further down
the frame it is, and the glints' displacement against row is a time trace of the picture's
motion during the readout. The readout time itself is not measured (section 17).

**In the scarab stack on disk** (`rolling-sway.py`, `rolling-sway-pool.py`; 43 highlight
groups at 1/30 s, members 0.75 s apart): between members the glints are displaced by an
amount that depends on the row and not on the column. Joint fit over the 22 groups with 400
glints or more: a slope of 0.25 px per frame height in the vertical displacement and 0.16
across, against 0.09 and 0.06 for the same fit along columns (errors 0.03 and 0.02).
Planted control: a 0.3 px sinusoid in row recovered. A small fixed roll between members
(8 to 21 µrad against member 1; at most 0.12 px at a corner) and no fixed stretch or shear.

**Today, at one focus position** (`rig/extra.py shutterab`; 40 single shots, 10 four-shot
groups, 40 single shots, all at 1/30 s, about 850 glints; `fixed-stretch.py`,
`row-trace.py`):

| | single shots | four-shot members | control (along columns) |
| --- | --- | --- | --- |
| slope between two exposures, vertical, px per frame height, rms | 0.81, 0.98 | 0.74 | 0.07 to 0.09 |
| the same, across | 0.36, 0.43 | 0.35 | 0.04 to 0.06 |
| motion about the mean inside the rows the glints cover (28 % of the frame), vertical, px rms | 0.047, 0.060 | 0.046 | 0.007 to 0.012 |
| the same, across | 0.024, 0.027 | 0.023 | 0.005 to 0.007 |

Controls: with the rows shuffled the trace reads 0.000 to 0.004 px; a planted 0.2 px
sinusoid reads 0.134 to 0.137 px rms (0.141 expected). Readings:

- **It is not the pixel-shift mechanism.** Single shots show the same row term as four-shot
  members.
- **The picture's position has a fast part and a slow part.** Fast: 0.08 to 0.10 px rms in
  both directions, uncorrelated between exposures 1.6 s apart. Slow, vertical only: the
  difference between two exposures grows from 0.15 px rms at 1.6 s to 0.33 px at 8 to 13 s
  (horizontal stays at 0.11 to 0.13 at every lag). The exposure-time series
  (`shutter-series.py`) agrees: 0.10 to 0.17 px rms vertically at every shutter time from
  1/60 s to 2.5 s.
- **The fast part is near one cycle per readout.** A single exposure's slope is 0.57 to
  0.69 px per frame height rms (the pair values over √2; successive slopes are independent,
  lag-1 correlation of the pair values -0.49). Against 0.09 px rms of fast position that is
  a characteristic frequency of about one cycle per readout time (ARGUED: it assumes a
  narrow band): about 10 Hz if the readout takes 100 ms, the figure published for this
  sensor in other bodies.
- **Consequences, DERIVED.** Inside a 2.5 s base member the motion is averaged: a blur of
  about 0.1 px rms, which costs 2 to 5 % of contrast at the sampling limit. The stand's
  vibration is therefore not what limits sharpness on a quiet night; section 3.4 is. In a
  1/30 s member the rows are displaced against each other by about 0.05 to 0.1 px rms, and
  the slope seen where the glints are must not be extrapolated: 0.6 px per frame height
  fitted over a quarter of the frame is a real local slope of an oscillation whose whole
  amplitude is about 0.13 px. The exposure-ladder record measured free member fields of
  0.96 px median at a corner and called them noise; they are a real local slope, wrongly
  extended (A23).
- **At 2.5 s the row term is gone:** the twin frames two minutes apart differ by at most
  15 ppm of stretch and 32 µrad of shear (0.1 and 0.2 px per frame height), as averaging
  predicts.
- **Not resolved:** whether the fast part is the stand or the sensor's own suspension (the
  stabiliser is off, but the sensor is still held by its servo), and its frequency in Hz.
  I3, B7 and B8 are the instruments.

### 3.3 The glints as a star test

A glint is the lamp's image in a small patch of cuticle: close to a point source. The
scarab stack's 91 highlight groups hold 20,244 glint tracks through focus
(`glint-cache.py`, `glint-track.py`, `glint-fit.py`; red and green photosites, each glint's
size fitted with a parabola in focus position; synthetic Gaussians of known size read back
within 11 % down to 0.45 px²).

- **In focus, a compact glint's variance is 1.8 px² (median of 765; quartiles 1.2 and
  2.3).** Diffraction alone at the measured effective aperture of f/13 gives about 0.7. A
  glint has a size of its own, so this is an upper bound on the lens's blur; the best
  twentieth read 0.46.
- **The disc grows 0.17 px in diameter per lens unit** (median; quartiles 0.14 and 0.21).
  This one number predicts the through-focus width of body texture measured independently
  in section 3.4: a disc of about 5 px halves the power at 0.1 cycles per px, which is 30
  units either side, 60 in all; measured 68 ± 4. The check A22 asked for passes.
- **No measurable astigmatism** to 0.65 of the half-diagonal: radial minus tangential best
  focus 0.5 ± 0.4 units, and a random-axis placebo reads the same (0.4 ± 0.4).
- **Vertical detail focuses 2.7 ± 0.5 units before horizontal,** and in focus the glints
  are 0.2 px² larger vertically (1.78 against 1.56). Small, and unexplained.
- **Glints are not a calibration of axial colour.** Red focuses 4.8 ± 0.3 units past green
  on glints where broadband texture reads 21 to 42 (first survey Q32). A glint is nearly one
  colour.

### 3.4 Stopping down: focus moves two planes, and detail gets stronger, not weaker

Two experiments, both with the exposure time compensating the aperture.

**On glints** (`sweep-glints.py`, `sweep-compare.py`, `aperture-flux.py`,
`sweep-stretch.py`; short-exposure sweeps of 36 positions 6 units apart at f/5.6 twice, f/8
and f/11; 258 to 846 compact glints, 274 to 283 matched between arms):

| | f/5.6 | f/8 | f/11 | expected from geometry |
| --- | --- | --- | --- | --- |
| best focus against f/5.6, units | 0 (repeat +1.2 to +1.5) | -13.3 ± 0.35 | -13.8 ± 0.6 | 0 |
| smallest size, px² | 1.55, 1.64 | 1.59 | 1.42 | 0.75, 1.45, 2.67 (diffraction) |
| disc growth against f/5.6 | 1 | 0.98 ± 0.01 | 0.60 ± 0.01 | 0.70, 0.51 |
| light per second, body | 1 | 0.47 | 0.22 | 0.49, 0.26 |
| light per second, glints | 1 | 0.56 | 0.31 | the same as the body |
| shear of the glint field per 6 units, px per frame height | 0.4 to 1.1 | 0.36 to 0.43 | 0.11 to 0.14 | 0 |
| apparent magnification per unit, ppm | 18.2, 17.9 | 15.8 | 11.9 | equal |

Controls: the repeat sweep read 1.00 (body) and 1.01 (glints) in light, and 0.03 px² in
size.

**On the lit body** (`rig/extra.py sharp` and `sharp2`, `aperture-sharpness.py`,
`aperture-sharpness-stack.py`). Two runs 45 minutes apart, on different parts of the
scarab: run 1, 21 positions 5 units apart at f/5.6 (2.5 s), f/8 (5 s), f/11 (10 s) and
f/5.6 again; run 2, 26 positions 10 units apart at f/5.6, f/6.3 (3.2 s), f/7.1 (4 s), f/8
and f/5.6 again. Contrast is read from the cross-spectrum of the two green lattices of each
single RAW, which noise does not enter, with glints masked and each tile's whole
through-focus curve fitted. Tiles of 256 px were used where both wide-open sweeps of a run
put the peak well inside the sweep: 10 in run 1 (7 of them in the stopped-down arms), 30 in
run 2 (28).

Amplitude of detail at best focus against wide open:

| cycles per px | 0.015 to 0.03 | 0.03 to 0.06 | 0.06 to 0.10 | 0.10 to 0.15 | 0.15 to 0.20 | 0.20 to 0.25 |
| --- | --- | --- | --- | --- | --- | --- |
| repeat at f/5.6 (control), runs 1 and 2 | 1.00, 1.00 | 1.00, 1.00 | 1.01, 1.00 | 1.01, 1.00 | 1.01, 1.00 | 1.01, 1.01 |
| **f/6.3** (run 2) | 1.00 | 1.02 | **1.05** | **1.08** | **1.10** | 1.10 |
| **f/7.1** (run 2) | 1.02 | 1.04 | **1.10** | **1.18** | **1.24** | 1.27 |
| **f/8**, runs 1 and 2 | 1.04, 1.03 | 1.07, 1.04 | **1.13, 1.12** | **1.22, 1.22** | **1.29, 1.31** | 1.34, 1.35 |
| **f/11** (run 1) | 1.08 | 1.06 | **1.14** | **1.22** | **1.27** | 1.27 |

Bootstrap errors over tiles are 0.01 to 0.03 (0.05 for f/11's first ring). What diffraction
alone would give (N = 13.1 at f/5.6, 0.55 µm):

| cycles per px | 0.015 to 0.03 | 0.03 to 0.06 | 0.06 to 0.10 | 0.10 to 0.15 | 0.15 to 0.20 | 0.20 to 0.25 |
| --- | --- | --- | --- | --- | --- | --- |
| f/6.3 | 0.99 | 0.99 | 0.97 | 0.95 | 0.91 | 0.87 |
| f/7.1 | 0.98 | 0.97 | 0.94 | 0.89 | 0.82 | 0.73 |
| f/8 | 0.98 | 0.95 | 0.90 | 0.82 | 0.71 | 0.57 |
| f/11 | 0.94 | 0.88 | 0.77 | 0.61 | 0.39 | 0.15 |

| | f/5.6 again | f/6.3 | f/7.1 | f/8 | f/11 |
| --- | --- | --- | --- | --- | --- |
| best focus against f/5.6, units | +2.0, +1.0 | -5.5 ± 0.35 | -7.5 ± 0.35 | -11.0 ± 0.35, -10.3 ± 0.44 | -13.5 ± 1.1 |
| width of the through-focus peak against f/5.6 | 1.00 | 1.00 | 1.04 ± 0.01 | 1.11 ± 0.01, 1.12 ± 0.02 | 1.57 ± 0.04 |
| what geometry says for the width | 1 | 1.13 | 1.27 | 1.43 | 1.96 |

The peak of the 0.06 to 0.15 band is 68 ± 4 (run 1) and 71 ± 3 (run 2) units wide at f/5.6.
The "f/5.6 again" focus is the creep of section 3.1. Other controls: a planted blur lost
the expected power in every ring (0.93, 0.76, 0.40, 0.11, 0.012, 0.0007 against 0.92,
0.73, 0.36, 0.085, 0.008, 0.0003); the estimator's first two versions failed this control
or the repeat and were replaced (section 3.5).

**What is established.**

1. *Focus shifts with aperture, progressively:* 5.5 units by f/6.3, 7.5 by f/7.1, 10 to 13
   by f/8 (about two planes), little more by f/11; on glints and on body texture alike.
2. *On this subject, stopping down by a third of a stop to two stops does not cost detail
   contrast anywhere up to half the sampling limit; it adds up to 35 %,* more at finer
   detail, in two runs on different parts of the subject that agree within their errors.
   The loss diffraction predicts did not appear. Two thirds of a stop (f/7.1) brings about
   four fifths of f/8's gain.
3. *From f/8 to f/11 the lens behaves as geometry says* (width ratio 1.41 against 1.38);
   *from f/5.6 to f/8 it does not* (1.11 against 1.43; no change at all by f/6.3): wide
   open, the depth of the peak is that of about f/7.

**What is not established: how much of the gain is the lens and how much the subject.**
The focus shift and the width are properties of the lens (or of the body's handling of it)
and are the classic signature of spherical aberration in the outer zone of the aperture,
which fits a macro lens used behind a 2x converter; `docs/research/BUILD-SHARP.md` already
names the converter as a suspect. But the scarab's surface is a mirror in miniature: its
glints keep more of their light than the body does as the aperture closes (1.19 times at
f/8, 1.41 at f/11), and fine texture made of small glints would gain contrast for that
reason alone. The two cannot be separated on this subject. If f/11 were a perfect lens, the
table would put the wide-open lens at a contrast of no more than 0.35 at 0.125 cycles per
px (diffraction allows 0.70), where the glints' own size says 0.57 or better; so some of
the gain is the scene's. A matte target separates them in ten minutes (V1).

Either way the practical reading for a subject like this one is the same, and it is the
largest quality lever this survey found: **f/7.1 or f/8 is not a compromise here. One stop
gives 12 to 30 % stronger fine detail and 11 % more depth per plane; two thirds of a stop
gives most of it.**

**Three more things the glints show.**

- *The lamps under-fill the lens's cone.* The glints lose less light than the body on
  stopping down, so their light is concentrated toward the middle of the aperture (L27).
- *A glint's image moves sideways with focus,* by an amount set by where its light crosses
  the aperture: the shear in the table, which shrinks as the aperture closes. Glints are
  therefore a biased target for any similarity fit (A27) and a measurement of surface
  orientation (V6).
- *The fitted magnification per focus unit depends on what it is fitted on:* 18 ppm on
  defocused glints wide open, 12 at f/11.

### 3.5 What did not work

Kept, so that nobody repeats them.

- **The lamp's ripple and the sensor's readout time from 1/1000 s frames:** 0.35 counts a
  photosite; nothing to read.
- **Axial colour from glints:** the prediction that the red-to-green focus difference
  would grow with a glint's redness failed in sign.
- **A shutter comparison:** intended as single shots (mechanical) against four-shot members
  (electronic); the camera uses the electronic shutter for both, which the files say and
  the host cannot (C25).
- **Focus sweeps as a control for the row term:** the non-similarity terms between
  consecutive sweep frames depend on aperture (the glints' own geometry), so they say
  nothing about the shutter.
- **Two versions of the contrast estimator.** A hard-edged glint mask put the same
  broadband power into both green lattices (the planted blur read 0.69 to 0.77 where 0.0003
  to 0.36 was expected); a peak taken from three adjacent focus positions read the noise's
  curvature (a tile's best focus moved 14 to 20 units between two identical sweeps, and the
  "width" printed was 13 units where 68 is right). Both are described in the scripts.
- **A percentile on one noisy frame as a measure of body light** read 0.5 on the repeat;
  block means chosen on the sum of both frames read 1.00.
- **A hot-site list chosen at 12 DN on a ground assumed to be at zero** found nothing: the
  ground carries 5 to 7 DN of veil.

## 4. Where the first survey stands

From [status-of-november-items.md](../../experiments/improvement-opportunities-2026-12-05/reviews/status-of-november-items.md),
which gives every row its evidence. Of 251 rows: **39 built and on by default, 9 built
behind a switch, 29 partly built, 3 measured and rejected, 163 not built, 7 waiting on the
owner, 1 unclear.** Five of the "built" rows exist only in the specular lane's uncommitted
tree.

| | Q | N | R | W | H | U | O | P | S | T |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| built, on | 8 | 2 | 0 | 4 | 7 | 14 | 0 | 0 | 0 | 4 |
| built, off | 7 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| partly | 7 | 4 | 0 | 3 | 7 | 4 | 0 | 1 | 1 | 2 |
| rejected | 1 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| not built | 24 | 9 | 14 | 11 | 30 | 45 | 9 | 12 | 5 | 4 |
| owner | 0 | 1 | 3 | 0 | 1 | 0 | 0 | 1 | 1 | 0 |

### 4.1 First-survey items that still matter most, and what the new items need from them

These are not re-proposed; they are here because new items depend on them or because today's
measurements change their case.

1. **R11 (rigid frame), R1 and R3 (flash, more light).** Parts for the frame are ordered.
   Today adds two things: instruments to score the frame before and after (I2, I6, I11), and
   a caution that part of what looks like sway may be inside the camera and will not change
   with the frame (section 3.2).
2. **R10 (a dome) with the plan's GL1, GL2.** Unchanged, and still the cheapest untested
   lever on a mirror-like subject. Section 3.4 measures how far the glints under-fill the
   aperture with the present lamps, which is the dome's case in a number.
3. **N13, N15, N16 (the exposure ladder and the reaction)** are built and have never met the
   camera. F2 below (a reaction dropped in silence) should be fixed before they do.
   **Status 2026-12-06: N13 met the camera** on the green-and-gold scarab (1/15 then 1/125 s,
   135 planes, no retake): sites near the companion's pin 3,251,573 to 6; the fused ladder keeps
   highlight texture the 1/125 s group alone smears and tracks the base exposure where it is
   valid. Open defect: a two-column zipper on the dark side of bright edges. Cause found
   2026-12-06: the fold gives a colour's four site planes one weight map, in every four-shot
   stack; fix specified, not built: [site-lift fold spec](2026-12-site-lift-fold-spec.md). Record:
   [N13 section](../../experiments/opportunities-impl-2026-12-05/README.md#n13-on-the-camera-the-green-and-gold-scarab-with-a-1125-s-rung-captured-2026-12-06).
4. **N1 to N7 (guide frames) and the plan's GC3 (a stopped-down alignment sweep).** New
   dependency, measured today: the lens's best focus moves by about 13 lens units, nearly
   two planes, between f/5.6 and f/8 (section 3.4). A stopped-down frame taken "at the same
   position" is not focused where the wide-open plane is. V5 is the fix.
5. **Q35 (the lens's response measured once), Q32, Q38 (axial colour, blue's low
   contrast).** A17 (points through focus) and I4 (the star test on glints the stack already
   holds) are the measuring instruments these were waiting for.
6. **Q9 with GA5 (an independent magnification truth).** Section 3.4 gives a reason the
   wide-open scale track and a stopped-down one can disagree by half again (18 against
   12 ppm a unit): the first is read on defocused glints. It supports GC3 and says which arm
   to trust.
7. **Q17, Q14, Q20 (a surface-aware merge).** E14 (glints as their own additive layer at
   their own depth) is a different use of the same facts and has outside physics behind it.
8. **O1 (the depth map as a product)** is still written only by a switch the desktop strips;
   D1 to D6, X15 and E8 all need it.
9. **U24, U25, U22 (compare renders, leave planes out, checks that act).** Still the first
   desktop requests; X1, X8, X17 and X21 build on them.
10. **U51, S4, U15, U40 (optics profiles, measured scale).** I5's aperture record and I4's
    lens record want the same store, keyed by lens, converter and aperture (S3).
11. **H6 (faster live view), H11, H14, H17, H19 (long-capture robustness), H22b (commands
    accepted and not carried out), H44 (plugs without authentication).** All open; C21 and
    C24 give H22b a way to be reproduced.
12. **T2 (second-subject harness), T7 (independent review), a second specular subject.**
    Every default changed since November rests on one author's runs on three stacks. Nothing
    here changes that, and this document adds to the pile.
13. **N10 (sixteen shots on the bare lens).** The outside review corrects the expectation
    before the test: about half the fine contrast of converter plus four-shot for the same
    light, because a photosite covers twice the subject ([external-techniques](../../experiments/improvement-opportunities-2026-12-05/reviews/external-techniques.md) section 6, DERIVED there).

### 4.2 Open or owed in the records

Collected from the experiment logs by the status review (its section 4): the ladder has no
rig run; rebuilt highlight groups have no instrument beyond crops; N11's harness arm and
clean-stack half-stack difference are owed; H22b has no cause; "why four-shot yield fell
over 25 minutes at one position" is open (I1 and I2 are the instruments for it); 13
`strehl-cli` tests need private fixtures; `clippy --all-targets -D warnings` fails at HEAD on
other files.

### 4.3 Documents the code contradicts

Eleven, listed with evidence in the status review's section 5. The ones that can mislead a
reader or a build: the CI examples job cannot compile at HEAD (an example builds `Tone` with
four fields; it has five), read not compiled; `docs/a7cr-status.md` is a week behind three
default changes and still says the engine refuses non-ideal groups; the desktop README
describes retakes "on the spot, without moving focus", which the host no longer does; the
plan lists Display P3 export as unbuilt though Export has had it since October; the
milestone ledger has no row for seven recorded pieces of work; `docs/desktop-control.md`
does not name four agent commands that commits cite. Z1 asks for one pass over these.

## 5. Instruments: the studio measuring itself (I)

The camera, the lens and the lamp are all commanded, and the engine's estimators are good
to 0.02 px and 1 ppm on frames that differ only in time. So the studio can measure its own
stand, lens, light and sensor, as a matter of routine, from frames it takes anyway or from
a few extra ones. Section 3 is these instruments run once by hand. Each item says what it
reads, what it costs, its control, and what it feeds. Z2 asks that the scripts be kept;
X17 is where their numbers should accumulate.

- **I1. Twin planes: the drift instrument.** Photograph a focus position again later; the
  two frames differ by time alone. Reads the walk, scale, roll and what no similarity
  explains, to 0.005 px and 1 ppm (planted control, section 3.1). Three standing forms, in
  rising cost: superseded retake groups, which every error-corrected capture already holds
  (A2); *sentinel planes* (V3), three positions taken again at the middle and end of every
  stack; and the full schedule with perturbations (section 3.1) when something about the rig
  changes. Feeds A1, A3, A25, A26, B1, B2 and the stale-plan checks of the first survey.
  Effort S; the script exists.
- **I2. The row clock.** With the electronic shutter, each row of a short exposure is a
  later sample of the picture's motion. One 1/30 s exposure against another of the same
  position gives a velocity (the slope of displacement against row) and, where glints cover
  enough rows, the trace itself: today 0.05 px rms inside 28 % of the frame against a floor
  of 0.01 (section 3.2). It needs no hardware and no member agreement, takes two frames, and
  reads a band the existing slip check cannot (motion faster than a member). Control: the
  same fit along columns, and rows shuffled. Feeds C8 (wait for quiet on a velocity, not on
  a slip verdict), B4, A23. Any texture will do in place of glints with the tile estimator
  of I1 run on row strips. Effort S.
- **I3. Measure the readout time, once.** Every conversion of I2 into Hz or px per second
  rests on a figure published for other bodies. An LED on a Pi pin flashing at a known rate
  (500 Hz, say), out of focus anywhere in the frame, writes stripes; their period in rows is
  the row time. One frame per shutter mode, single and pixel shift. It also shows whether
  the exposure of all rows overlaps at a given shutter time, which L18 and L19 need. Cost:
  an LED and a resistor. Effort S.
- **I4. The glint star test, per stack.** Every stack with short-exposure groups holds
  thousands of near-point sources tracked through focus. From them, with no extra frame: an
  upper bound on the lens's in-focus blur, the defocus law in px per focus unit, astigmatism
  against a placebo, the difference between vertical and horizontal focus, and all of these
  over the field (section 3.3). A lens record per stack that would show a decentred
  converter, a tilted mount or a bad aperture setting the day it happens. What it cannot
  give: colour, a known source size, and the far skirt (A17 does). Effort S to keep, M to
  put in the receipt.
- **I5. An aperture record per lens setup.** Ten minutes: three through-focus sweeps of a
  small region at f/5.6, f/8 and f/11 (and f/16, f/22 for the guide frames) with compensated
  exposure, once on a matte target and once on the subject. Reads the focus offset per
  aperture (V5, A29), contrast by band against wide open (V1), depth per plane, light per
  stop for body and glints (I9), and magnification per unit. Today's run is the first row
  (section 3.4). Kept in the optics store the first survey asked for (U51, S3), keyed by
  lens, converter and magnification. The matte target is the missing piece: a scrap of
  fine abrasive paper or a sprayed speckle card is enough, since the estimator needs only
  texture that does not change with the cone of light. Effort S.
- **I6. A stillness figure for the stand.** Forty single shots of one position at 1/30 s,
  70 seconds: the fast part of the picture's position (today 0.08 to 0.10 px rms both
  ways), the slow vertical wander (0.33 px between exposures 10 s apart), and I2's velocity.
  Three numbers that say what a change to the stand did. The standing form costs nothing:
  the four members of every highlight group are four frozen samples 0.75 s apart, so every
  stack on disk already holds this record for its own evening. Feeds X17, B4, R11, R13.
  Effort S.
- **I7. Focus: repeatability, backlash and creep.** The lens reports the commanded number
  and nothing else (A4). The glints' best focus is a focus encoder good to about 0.2 unit
  from a short sweep (today's had 36 positions and some 270 glints; how few will do is not
  measured): it read a creep of 0.25 unit a minute with the command unchanged. Run as a test
  (approach one position from below and from above, ten times each) it gives repeatability
  and backlash; run at the sentinels (V3) it gives the creep of the stack in hand. D1's
  tilted slide then turns units into micrometres. Feeds A26, E8, V4. Effort S.
- **I8. The noise model checked on every capture.** A twin pair's difference holds twice the
  noise variance and no scene; binned by level it is a photon-transfer curve at tonight's
  sensor temperature, to lay against the injected model, which the working contract asks to
  be checked and which today is checked only when someone runs a campaign. E4 is the same
  idea inside one group. The twin frames of today are on disk until this survey's clean-up
  and were not used for this. Effort S.
- **I9. Pupil fill.** Two frames of one position at f/5.6 and f/11: the ratio of glint light
  to body light rose 1.41 times (section 3.4). One number for how far the light under-fills
  the lens's cone, to be taken again whenever the lighting changes: a dome or a larger
  diffuser should bring it toward 1. It is also the size of the scene's share in V1's
  contrast gain. Effort S.
- **I10. What is in the ground.** The owner wants the ground exactly black. In today's
  frames the unlit ground sits 5 to 7 DN above the black level at 2.5 s (section 3.1's
  control). Three frames say what it is: lamp off (dark current and offset), lamp on with
  the subject removed (the stand's own scatter), lamp on with the subject (veil from the
  lens, A14). Each has a different cure (C4; B13's light trap; a hood or A14's subtraction)
  and at present they are one pedestal. Effort S.
- **I11. A commissioning script.** One command (Z8) that runs I1 from a cold start for 30
  minutes, I6, I2 on short four-shot groups, four-shot yield over 50 groups, and I5's
  sweeps, each with its control, and writes one page and one row of X17. Run it now, so that
  the rigid frame has a "before" (B4), and after every change of stand, light, lens or
  firmware. Effort S after C1; M without it.
- **I12. A lamp record from the frames.** The exposure ratio of every long and short pair
  (A13) is the lamp's output against time at no cost; the ground's level against row in a
  short exposure is its ripple. One derived rule, DERIVED and worth a line in the ladder's
  planner: a halogen on 60 Hz mains ripples at 120 Hz, the readout is rolling, so a tier
  whose shutter time is a whole number of 1/120 s (1/30, 1/60, 1/15) sees the same light on
  every row and one that is not (1/1000, 1/50, 1/8000) is banded by the ripple, and its
  exposure ratio then varies down the frame. The size of the ripple is UNVERIFIED (the
  1/1000 s attempt was too dark to read it).
- **I13. A thermometer in every frame.** The hot photosites on the unlit ground brighten
  with the sensor's temperature: 2.4 times over today's warm-up, back by half after ten
  minutes off, with controls at zero (section 3.1). No hardware and no extra frame. It
  gives the drift model a covariate that tracks the scale (correlation 0.84) better than
  the clock does, says when a session is warm, scales a dark frame to the frame it corrects
  (C4), and dates a frame within a session. Forty-six sites passed a strict threshold; a
  list built once per body from a dark frame would hold thousands. Effort S.
- **I14. The specimen's own stillness.** Sentinel planes compared tile by tile, after the
  global fit is removed, separate a leg or antenna that relaxed under the lamp from the
  camera's drift, which no global fit can (V11). Effort S with V3.

## 6. Capture techniques (V)

What the host could do differently when it takes a stack, given section 3. C1 (a capture
program the host runs as one list) is the enabler for most of them.

### 6.1 From today's measurements

- **V1. Choose the aperture by measurement, and try f/7.1 or f/8.** On the scarab, f/8 gave
  12 to 31 % more amplitude than wide open between 0.06 and 0.2 cycles per px, 11 % more
  depth per plane, and half the light; f/7.1 gave 10 to 24 % for two thirds of a stop; f/11
  gave the same contrast as f/8 and 57 % more depth per plane than wide open, for a quarter
  of the light (section 3.4). The published argument for "wide open and more planes" assumes
  the lens is as good wide open as stopped down; here it is not, or the subject is not (both
  readings favour stopping down on a subject like this). Three steps, cheapest first. (a) I5
  on a matte target, with and without the converter: ten minutes each, and it says whether
  the lens or the subject makes the gain, and whether the converter is the cause. (b) One
  real stack of the scarab at f/7.1 (4 s members) or f/8 (5 s) against the f/5.6 stack on
  disk, same staging, judged on crops and on the engine's own restoration figures. (c) If it
  holds, the aperture becomes a planned quantity: Capture states the trade ("f/8: about a
  fifth more fine contrast, a tenth fewer planes, twice the exposure") from I5's record, and
  the default follows the record, not the lens's maximum. The time cost falls on the
  exposure, so this strengthens the case for more light (R1, R3) over a faster rail.
  Interacts with N9 (the aperture arm), Q35 and the restoration's cutoff, which is fitted
  per stack and would follow. Effort S for (a) and (b).
- **V2. A thermal protocol.** Warm the camera before the first plane and say so in Capture
  (B1); never power-cycle between stacks that must register (a cycle moves the picture by
  6 px and 54 ppm, section 3.1); record minutes since power-on (C15) and I13's reading in
  the journal; and treat "the camera was switched off and on" as a stale-plan condition
  beside the ones the first survey listed. Managed power works against this whenever a
  capture follows switch-on closely, so the rule is the owner's decision (section 15).
  Effort S.
- **V3. Sentinel planes.** Three focus positions (first, middle, last) taken again at the
  middle and at the end of every stack: nine frames. They give A3 its closing group, I1 its
  drift, I7 its focus creep, A13 its lamp record, I8 its noise check and I14 its watch on
  the specimen, for one more minute on a half-hour capture. The single most useful few
  frames a stack could carry. C2 is the host's side of it. Effort S.
- **V4. Follow the creeping focus.** Anything that returns to a position later is aimed at
  a place that has moved: a deferred retake by a tenth of a unit, a second pass half an hour
  later by a whole plane (section 3.1). Correct the command by the measured rate, and before
  any second pass re-find focus with a short sweep at one sentinel (I7). Bears
  on continued captures, re-shoot loops, the plan's GC3 and every multi-pass idea in
  section 7. Effort S.
- **V5. A focus offset per aperture for every stopped-down frame.** Guide frames (N1 to N7),
  the interleaved stopped-down stack (N8) and GC3's alignment sweep are taken at the
  wide-open plane's commanded position and are focused 5.5 units behind it at f/6.3, 7.5 at
  f/7.1 and 10 to 14 at f/8 and f/11. Take them at the position plus I5's offset for that
  aperture; the offsets at f/16 and f/22 are not measured and probably differ little from
  f/11's (the shift had nearly stopped by then). A29 is the engine's half. Effort S.
- **V6. Surface orientation from where a glint goes when it defocuses.** A glint's light
  crosses the aperture at a place set by the cuticle's local normal, so its image slides
  sideways as focus changes, in the direction and at the rate of that place (the shear of
  section 3.4; 0.4 to 1.1 px per frame height per 6 units wide open, a quarter of that at
  f/11). Every highlight group already holds each glint's centroid through focus. So the
  stack holds, for thousands of glints, two numbers that locate the reflected ray in the
  aperture: with the lamp's position that is a surface normal to a fraction of the lens's
  cone, a degree or two, with no extra frame and no moving light. A focal stack of a
  mirror-like subject is a slice of its light field, and nothing published uses it this
  way that the outside review found. Not tested beyond the pooled shear. Feeds D7, E14, L4.
  Effort M.
- **V7. Interleave what must agree.** Lighting channels, polarisation states and exposure
  tiers belong inside the plane, one after another, and not in passes: a pass half an hour
  later is a plane away in focus, several px away in position and 0.35 px away in ways no
  similarity removes (section 3.1). The highlight groups are already taken this way; L1 to
  L14 should be. The cost is a light switch per frame, which L17's switched emitters make
  free and a halogen on a relay does not. Effort with C1.
- **V8. Plan the step from the measured defocus law.** The through-focus width of a band is
  now a measured function of spatial frequency and aperture (68 units at 0.06 to 0.15
  cycles per px wide open; 0.17 px of disc per unit). The step that keeps the finest band
  the lens delivers within a stated loss follows from it, per aperture, in place of a rule
  from depth-of-field tables. At f/8 the same rule allows about a tenth fewer planes. The published
  test for the remaining judgement is decimation: one over-dense stack, render every Nth
  plane, keep the largest N without banding (systems 27); the engine can score the banding.
  The first survey measured that a finer step than today's gains nothing; this is the
  other direction. Effort S.

### 6.2 From outside practice

- **V9. A fused preview from a live-view focus sweep.** Run the focus motor for a few
  seconds in live view and keep each pixel where its focus measure peaks: ends, framing and
  a coarse depth map in seconds (systems 22). A third route beside the proof picture (N1)
  and the draft stack (W7); H6's faster live view helps. Effort M.
- **V10. A hand-moved overview mosaic.** Register live-view frames into a growing map while
  the owner slides the specimen: a navigation picture and a tile picker with no stage, the
  by-hand path for R14 (systems 23). Effort M.
- **V11. A watch for parts that move.** Dried specimens relax under a lamp and with
  humidity. I14 on V3's sentinels finds the part; the response is the owner's (wait,
  re-shoot from that plane, or mask it in E19). Systems 28. Effort S.
- **V12. A short symmetric bracket around a detected plane** for a levelled wing: a few
  planes centred on best focus, not a near-to-far sweep (systems 55). With V9 to find the
  plane. Effort S.
- **V13. Predict each tile's focus range from its neighbours** when tiling comes (R14): a
  sloping body needs a fraction of the planes per tile (systems 26). Effort S, later.

### 6.3 Ideas that follow, untested

- **V14. Two apertures, one stack.** If V1 holds, the natural split is fine detail from f/8
  and the photon-cheap coarse bands from f/5.6: alternate planes, or a sparse wide-open
  pass, merged band by band with the weights the engine already computes from noise. It
  recovers some of the stop of light where f/8's advantage is smallest (below 0.06 cycles
  per px it is 4 to 7 %). It needs V5's offset and V7's interleaving, and E21 uses the same
  pairs to find occlusion. ARGUED only. Effort M.
- **V15. A capture that knows how warm it is.** With I13 and A25, Capture can say "drift
  under 0.2 px a minute in about 6 minutes" at power-on, start by itself when it is, and
  order a multi-part job (calibration, guide frames, the stack, sentinels) so that the parts
  that must agree are closest in temperature. Effort S after V2.
- **V16. Row timing put to work.** Once I3 has measured the row time, a pulsed light (L19)
  can be placed inside the interval when every row is open, short tiers become
  global-shutter exposures with no row term at all (A23 disappears), and a deliberately
  early or late pulse becomes a way to measure the stand's motion at a chosen phase.
  ARGUED; rests on I3 and R1. Effort with L18 and L19.

## 7. Light (L)

The first survey treated light as hardware to add (R1 to R10). The outside reviews found
that the commercial systems and the best practitioners treat it as *data*: several lightings
of one geometry, recorded, chosen and mixed afterwards. Strehl is unusually well placed for
that, because its focus decision can be made once and replayed on every lighting, and
because its data are linear from RAW. Sources are in
[external-systems-and-practice.md](../../experiments/improvement-opportunities-2026-12-05/reviews/external-systems-and-practice.md)
(section 8, "systems n" below) and
[external-techniques.md](../../experiments/improvement-opportunities-2026-12-05/reviews/external-techniques.md)
("techniques n"). None of these was tried on the rig. Each needs lights the Pi can switch;
each also has a by-hand path (the app prompts "light position 2 of 4", the owner moves the
lamp), which is how every one of them should first be tried.

### 7.1 Light as recorded data

- **L1. Lighting kept with the photograph, and a light control in Develop.** Capture an
  all-on set and four to eight directional sets as registered channels of one picture; the
  election (which plane wins where) is made once, on the all-on set, and replayed on every
  channel; Develop gets a draggable light that blends the nearest channels. The look of an
  elytron is then chosen after the specimen is put away. Extends R7, which has the channels
  and not the stored model or the control. Source: Keyence multi-lighting (systems 1).
  Directional channels need not be four-shot: a single RAW per plane and channel, demosaiced
  under the all-on picture's detail, costs a quarter of the time. Effort L; M for a by-hand
  two-direction trial through the existing merge with a fixed index map.
- **L2. A relief plate.** Per pixel (A - B) / (A + B) of two fused stacks lit from opposite
  sides, coloured from the all-on plate. Pigment and structural colour cancel and slope
  remains: punctures, striae and wing corrugation read as if the specimen had been coated
  for an electron microscope. Glints break the ratio, so it wants highlight-fused or
  polarised channels (systems 2). Software on top of L1's capture. Effort S once two
  channels exist.
- **L3. Relief relit from any direction.** Two orthogonal pairs give two slope components;
  shade from any azimuth afterwards, with no cast shadows (systems 3). Effort S after L2.
- **L4. Normals from light directions, fused with the focus depth.** Depth from focus
  supplies the low frequencies (it is noisy plane to plane), normals from six to eight lamp
  positions supply the fine relief; the literature has the fusion rule (techniques 8). On
  matte and satin subjects only; mirror-like cuticle needs L7. Gives D3 (relief products)
  its fine scale. Effort M.
- **L5. A lighting scout before the long capture.** At one mid plane, cycle every light
  state in live view, score a drawn region per state (contrast, clipped share, shadow share)
  and propose the best (systems 4). Lighting is the costliest thing to get wrong on a
  forty-minute capture, and today nothing looks at it. Effort M with switched lights; S by
  hand as "take a test shot per lamp position and compare" using the existing test shot.
- **L6. A contact sheet of looks; the pick becomes the recipe.** Six to nine renderings of
  the scout plane (each light state, polarised or not, highlight-fused, two tone
  treatments); choosing among pictures is faster than setting parameters and fits the
  owner's "one button, then review" (systems 5). Software only for the tone and fusion
  variants. Effort M.
- **L7. A programmable screen as the light.** A phone, tablet or small HDMI panel beside the
  lens showing full, left-right and top-bottom gradients gives surface normals on
  mirror-like cuticle from four frames (the specular reflection of a gradient encodes the
  normal directly), where depth from focus has nothing to hold; the same panel is a soft box
  whose shape, size and dark gaps are software (techniques 5.4). This is the one technique
  that turns the green scarab's difficulty into signal. Under $100. Smallest test: a phone
  showing three patterns, one plane, by hand. Effort S to try, M to L as a capture mode.
- **L8. Region recipes: sectional lighting without moving anything.** Segment eye, elytra,
  legs and antennae; shoot each lighting recipe on one geometry; composite by region with
  seams on anatomical boundaries, holding one key direction and varying only softness, fill,
  rim and exposure (systems 12, from Levon Biss's method; the review's section 4.3 lists
  what breaks). The part of his three weeks that is lighting could be minutes of capture.
  Needs L1's capture and D4's masks. Effort L.
- **L9. Programmable dark gaps.** With a segmented surround, switch segments off to restore
  form: colour is clean where the mirror direction is dark, and a full dome gives the flat,
  lustreless look practitioners warn about (systems 10). The scarab needs dark exactly where
  its speculars point. Follows from L7 or L13. ARGUED from expert consensus, unmeasured.
- **L10. A rim-light channel fused only at the silhouette.** A diffused back-top light as a
  separate channel, admitted near the subject outline, so dark setae and edges do not vanish
  into a pure black ground (systems 11). One switched light; the outline is already known
  from the ground key. Effort M.
- **L11. Shadows from small lamps beside the lens, as a cue for what is in front.** Four
  stopped-down guide frames, each lit by one small LED 30 to 50 mm off the axis: a bristle
  casts a displaced shadow on the body behind it, which is a *signed* front-to-back order at
  exactly the crossings where focus alone is ambiguous (techniques 13.1). Diffraction limits
  it to setae from about 20 µm. Feeds E15. Four LEDs on Pi outputs, $10 to $30. Effort M.

### 7.2 Polarisation and wavelength

- **L12. Circular polarisation on scarabs: the two-dollar test.** The plan has it as GL2 and
  it is not repeated here; the outside review adds the reason it should work where crossed
  linear polarisers "made the whole wasp go black": scarab cuticle of the helicoidal kind
  reflects left-circular light almost exclusively, so one handedness shows the metallic
  green and the other removes it and shows what lies beneath (techniques 9.1, systems 13).
  Whether the owner's scarab is of that kind is what the test with cinema 3-D glasses
  answers. If it is, the two handednesses are two *channels* in the sense of L1.
- **L13. Switch polarisation without a second bank.** A liquid-crystal rotator on the light
  guide gives crossed and parallel frames with nothing moving (about EUR 890), or a
  stepper-turned polariser ($80 to $250); an analyser swept in 5 degree steps finds the
  angle at which metallic cuticle keeps its colour (systems 14). R5 needed two matched
  banks. UNVERIFIED extinction.
- **L14. Narrow-band channels with pixel shift: a reflectance cube.** Four to eight narrow
  LED bands; pixel shift gives a true sample of each band at every pixel in the colour
  planes it reaches, so structural colour becomes a measured spectrum per pixel and colour
  rendering can be computed for any illuminant (systems 19). About 420 to 680 nm through the
  camera's filter. Effort L; about $100 of emitters on L17's driver.
- **L15. Blue narrow-band light for detail.** Diffraction scales with wavelength: at 450 nm
  the cutoff is 1.2 times green's and the contrast at 0.4 cycles/px about 1.6 times
  (DERIVED in techniques 9.6), and inside one narrow band there is no axial colour. Two
  cautions from today: the scarab's glints carry almost no blue (blue over green under 0.02
  for 82 % of them, MEASURED), so on this subject a blue detail channel is a *body* channel,
  which may be exactly what is wanted; and section 3.4 suggests the lens wide open is not
  diffraction-limited, in which case the gain is smaller than the arithmetic. Test: slanted
  edge on the slide under a royal-blue LED against the halogen, four-shot. $15 to $40.
- **L16. A wing-membrane thickness map.** A thin membrane's reflectance oscillates with
  wavelength; three or four 10 nm bands at the lamp give thickness per pixel at 1.3 µm
  sampling where the literature has 240 µm (techniques 9.5). A product nobody else can make
  at this scale. $60 to $200 for a look. Effort L for the map.

### 7.3 Lighting hardware the Pi can drive

- **L17. Direct current, switched per emitter; no PWM.** One constant-current source and a
  transistor per emitter, intensity set by exposure time (systems 15). With an electronic
  shutter, PWM at 1.5 kHz gives row bands and frame-to-frame error; four-shot members must
  match far better than that. Under $150.
- **L18. The camera's flash-sync contact as the exposure clock.** Read the hot-shoe contact
  on a Pi input and advance the light state on each exposure (systems 16). It gives R2 its
  missing shared clock, lets light states change between pixel-shift members, and is also
  the cheapest route to I3 (the readout time). Whether the A7CR closes the contact in pixel
  shift with no flash configured is UNVERIFIED; about $20 to find out.
- **L19. Exposure tiers by pulse width under one shutter time.** (New.) Today a tier is a
  shutter time: the highlight tier is 1/30 s against 2.5 s, and that short exposure is the
  one the rolling readout shears (section 3.2), costs two shutter changes a plane (first
  survey H1, C10 below), and cannot be frozen by a flash because at 1/30 s there is never a
  moment when every row is open. With switched emitters in a dark room the shutter can stay
  at one long value for every tier and the *light pulse* sets the exposure: a pulse fired
  while all rows are open is a global exposure whatever the readout does, so the tiers are
  registered to each other by construction, differ only by a known pulse length, and a
  fourth or fifth tier costs nothing but its exposure. Needs L17 and L18 and enough light in
  a pulse of tens of milliseconds for the base tier, which the halogen cannot give and
  which is the same requirement as R1 and R3. ARGUED; the timing claim rests on the readout
  being shorter than the shutter time, so on I3.
- **L20. Choose emitters by measured rendering.** Daylight emitters of typical CRI 98, and
  an acceptance test that refuses any LED under 95: LEDs already in museum rigs measured 45
  to 82 (systems 17). R3 would replace the halogen; an ordinary white LED would make colour
  worse than the lamp it replaces.
- **L21. Or buy the segment light.** An eight-segment CRI 98 to 99 light on an analogue
  dimmer driven through a DAC (about EUR 1,360), or a ring controller over RS-232 (systems
  18). Direction channels in a week; dimming repeatability unknown.
- **L22. Coaxial light as a switched channel.** A 45 degree pellicle in front of the lens
  feeds light down the axis: it fills the dark reflection of the lens on mirror-like cuticle
  and eyes, and suits flat wings (systems 7). About $200; untested with this lens and its
  working distance.
- **L23. Fill the lens "black hole" with a lit ring at the lens front.** The cheap version
  of L22: a printed ring diffuser and one emitter, $20 to $60 (systems 8; shown on coins).
- **L24. Transmitted light as a pattern.** A small display or LED matrix under a wing:
  bright field, dark field, and two half-plane patterns whose difference shows membrane
  relief (systems 20; techniques 1.1). Extends R8 from a switch to a pattern. Fourier
  ptychography proper is a long shot on a staged wing (section 16). $15 to $60.
- **L25. Log the lamp's spectrum, not only its level.** A 14-channel sensor read per stack
  ($22, I2C): halogen colour moves with warm-up and voltage, and R4 logs level only
  (systems 21). The light's level per frame is better read from the frames (C7).
- **L26. Fringe projection with the focus stack.** About 1 µm depth noise on matte surfaces
  with no texture at all, from a small projector through a reversed lens at 30 degrees
  (techniques 2.3). It pays only if smooth-surface depth turns out to limit the depth
  products; $150 to $700 and a real build. Effort L.

### 7.4 Measured today, bearing on the above

- **L27. The lamps' cone against the lens's: a number, not a rule of thumb.** Closing the
  aperture one stop removed 53 % of the body's light and 44 % of the glints'; two stops, 78 %
  and 69 % (section 3.4). So the glints' light is concentrated toward the middle of the
  aperture: the lamps are smaller, as the cuticle sees them, than the lens's cone. Two
  consequences: every stop of stopping down costs about a quarter of a stop of
  highlight-to-body ratio (a guide frame at f/22 is far more glint-dominated than the
  working frames), and a larger source (R10, L7) lowers the ratio at the working aperture
  for the same reason. The practitioners' rule (systems 9: a source narrower than the lens's
  cone makes detail shift with focus) is also measured in section 3.4, as the shear of the
  glint field with focus. I9 makes this a standing check.

## 8. Alignment and optics (A)

A1 to A22 are from [engine-align-optics-review.md](../../experiments/improvement-opportunities-2026-12-05/reviews/engine-align-optics-review.md),
which gives for each the code lines, the test and the input that should make it fail. None
of them was measured by that review. Where today's rig session did measure one, the result
is stated. A23 on are new and come from section 3. Nothing here bakes scale drift or its
centre into a profile: lens properties are fitted per stack and compared across stacks only
as a check.

### 8.1 Time, drift and the lens's own motion

- **A1. Capture time in the placement model.** The in-focus solve's priors are smooth in
  focus position; `unix_ms` is on every journal event and has no reader; a deferred retake
  sits 21 to 34 s out of time order. Section 3.1 now gives the form the time term should
  take (A25) and its size: up to 1 px a minute. Effort S to test, M for the model.
- **A2. Superseded retake groups are free twin pairs.** The render reads only the last
  complete group; the one it replaced is the same focus target 21 to 34 s earlier, with the
  lens gone away and come back from below in between. The scarab has 8 such pairs, the
  November wing 63. Each gives a drift rate, a focus repeatability and the estimator's noise
  floor with no defocus difference, for every capture ever taken with error correction on.
  Today's twin frames show the estimator is good enough for it (0.02 px, 1 ppm; planted
  similarity read back). Effort S.
- **A3. Centre of magnification against drift: one closing group makes it identifiable.**
  In a monotone sweep the lens's scaling centre and a constant drift velocity are the same
  column of the solve. The first plane taken again at the end separates them. Section 3.1
  adds what the drift term is (an exponential in time since power-on plus a slow creep), so
  the separation needs the closing group *and* a warm camera or A25. Effort S plus M.
- **A4. The fitted scale track is the only focus encoder.** `readback` is the commanded
  number on 182 of 182 planes; a step of zero or of twice the size is a lens fault that
  nothing sees. Today: the scale against position did *not* repeat between passes in time
  (it rose 4 to 6 ppm a minute at the in-focus positions), and section 3.1 reads that as the
  focus itself creeping about a quarter of a unit a minute. So the scale track encodes
  focus plus warm-up; with A26 it becomes usable as the review intended. Effort S to M.
- **A5. The in-focus masks are built from the map being replaced.** Where the ordinary map
  is wrong by more than a cell (it was wrong by 23 px on the scarab) the tiles that survive
  are the ones the old map already placed well. One more pass with the new placements.
  Effort S to M.
- **A6. Frame j's mask and glint weight are read at frame i's coordinates.** Corners and
  long spans only (7.7 px at the corner at span 32 against a 6 px mask dilation). Effort S.
- **A7. Explain kappa: decompose the tile residual field.** The formal variance is about 50
  times too small on the scarab, so residuals are structure. Four regressors with four
  remedies: radius cubed times span (distortion changing with focus), span alone (the wrong
  centre), time (drift), glint cover (the estimator). Section 3.4 adds a fifth with a
  measured size: on glint-rich tiles the field *shears* with focus because each glint's
  light takes its own path through the aperture (A27). Effort S.

### 8.2 Four-shot groups

- **A8. Motion blur inside a base member, from the two exposure tiers.** Short members are
  frozen samples, base members are averages; the difference of their position variances is
  the variance of the motion inside a base exposure. Today's reading of the short members
  alone: positions scatter 0.07 to 0.10 px rms between members 0.75 s apart, and today's
  burst of single shots reads 0.08 to 0.10 px rms of fast motion in both directions (section
  3.2), so the motion that a 2.5 s member averages is of that order and costs 2 to 5 % of
  contrast at the sampling limit (DERIVED): small. The outside review's proposal to fuse the
  short and long groups as a blurred and noisy pair (techniques 5.1) is, at this level, in
  its own table's "not worth doing" row; it stays useful as the instrument. Effort S.
- **A9. Member sharpness is never compared, and the reference member is exempt.** If member
  1 is the smeared one, every other member is judged against it and it keeps full weight.
  Measure the four members' relative transfer per axis; weight by it. Effort S to M.
- **A10. Pool member fits across the stack: the shift mechanism's fixed part.** Today, on
  the highlight tier only, pooled over 27 groups: a fixed *roll* between members of 8 to
  21 µrad (member 3: 0.134 ± 0.036 px per frame height, so about 0.12 px at the corner)
  and no fixed stretch or shear; the three steps read 0.95 to 0.97 px by glint centroid,
  which was not validated against a planted one-photosite step and is a pointer, not a
  finding. The review's split-half test on the base tier is still the decisive one.
  Effort S.
- **A11. The witness keeps z² and drops the signed green difference.** A non-zero mean is
  systematic (a flux change between the two members that supply green, or a response
  difference between the two green photosites) and separating the two is free. Effort S.

### 8.3 Highlights

- **A12. The per-colour exposure ratio is computed and dropped.** The three colours see one
  shutter and one lamp, so the ratios must agree; a difference is a black-level or linearity
  problem and puts a hue step on the hand-over ring. Effort S.
- **A13. The ratio series is a lamp and shutter record, kept nowhere.** A smooth `k(t)` is
  the fallback when a pair's fit is refused, and Q21's flux gain. Effort S.
- **A14. The exposure pair measures how far light spreads from a glint.** Glints at 8 to 40
  times full scale over a body at half a per cent: a spread of one part in ten thousand of a
  glint's light is as bright as the body. Fit a broad kernel from the short exposure (true
  sources) to the long one (faint surround) and subtract the predicted veil, in place of a
  constant ground pedestal. This is in-plane scatter in lens, converter and sensor; it is
  not the plan's GS4 veil. Effort S for the regression, M for a correction.
- **A23. Give short-tier members a bounded row-time term, not a free field.** (New;
  MEASURED basis.) Between the members of a 1/30 s highlight group the glints are displaced
  by an amount that depends on the row and not on the column: a slope of 0.25 px per frame
  height in the vertical displacement and 0.16 across, against 0.09 and 0.06 for the same
  fit along columns (43 groups), and 0.6 to 0.7 px per frame height in today's single
  shots (section 3.2).
  The exposure-ladder record measured these members' free fields at 0.96 px median at a
  corner and concluded they were "read from noise". They are not noise, and they are not
  right either: the slope is real where the glints are, and it is the local slope of an
  oscillation of about 0.1 px rms with a period near the readout time, so an affine field
  extended to the corners overstates the motion several times over. Two better models, to
  be compared on the rebuilt groups: a translation alone (wrong by at most the 0.05 to
  0.1 px rms the rows move against each other), or a displacement that is a smooth function
  of the row only, bounded by the measured amplitude. Rebuilt highlight groups
  (first-survey N11's path) and highlight fusion both consume these members. Effort S to
  compare, M for the row model.
- **A24. Register a short group to its long partner knowing what differs.** The long
  group's rows all average the motion; the short group's rows each sample it. The pair
  therefore differs by the fast motion itself, about 0.1 px rms, row by row, and by nothing
  an affine fit should chase. Outside source for the mechanism: techniques 11. Effort with
  A23.

### 8.4 Restoration and the lens

- **A15. Split the cutoff fit by direction and by field before trusting one number.** One
  radial spectrum, one cutoff, free slope and amplitude per channel: an omitted blur biases
  the cutoff low and over-restores. Today shrinks the review's main suspect (motion inside
  a member is about 0.1 px rms, A8; the slow part of it is vertical only) and adds a larger
  one: the lens wide open (section 3.4), which depends on field and aperture, not on
  direction. The split is still the right first measurement. Effort S.
- **A16. Spectra measured on linear data, filter applied on its square root** (reader-
  located, not re-read): across a 10:1 edge the same kernel sharpens the dark side more.
  Synthetic test. Effort S.
- **A17. Point sources through focus: one small capture for six unknowns.** A strip of
  glass-bead tape or a ball bearing under the lamp, shot as a normal stack with a short
  group on every plane: the transfer in both directions, its change over the field,
  per-channel best focus, astigmatism, field curvature, the glare skirt. Section 3.3 is this
  experiment run on the scarab's own glints and answers three of the six on this lens (no
  measurable astigmatism; a through-focus law; an in-focus size bound). What glints cannot
  give, and the capture can: colour (a glint is near one colour), a known source size, and
  the skirt. Effort S to capture, M to analyse.
- **A18. Is blue's low contrast the axial offset?** Predict each channel's contrast at
  green's best plane from its own through-focus curve; if it matches the restoration's
  measured deficit, give the model a defocus term per channel in place of a free slope.
  Needs A21. Effort S.
- **A28. A measured blur field as the lens profile.** (New here; techniques 13.4.) One
  smooth point-spread model over field position and focus, fitted once per lens setup from
  the slide stacks on disk or A17's points, and used by restoration, by E15's layered fit
  and by Z3's plants, in place of three unrelated blur assumptions. Section 3.4 says the
  model must have an aperture axis: best focus and in-focus size both change between f/5.6
  and f/8. Effort M.

### 8.5 Colour, levels and calibration

- **A19. Read Sony's own tables from one A7CR file.** Shading, lateral colour (32 samples)
  and distortion tables are parsed for the A7C II and refused for the A7CR. Is the maker's
  colour curve linear in radius like the engine's one-scale model; how large is distortion;
  is the shading table non-zero with this lens and converter. Effort S.
- **A20. One black level, three different zero clamps.** Green luma clamps at zero, the
  four-shot gather keeps negatives, the carried channels round and clamp: a clamp lifts a
  signal-free sample by 0.4 sigma, differently per path, and the owner wants a ground that
  is exactly black. Flat control first. Effort S.
- **A21. `focus-step` computes a per-tile peak map and drops it.** Written per channel and
  per direction it is tilt plus field curvature on the flat slide, axial colour over the
  field, and astigmatism. The Calibrate step already takes this sweep. Effort S to M.
- **A22. One defocus number should tie band widths, glint discs and step advice.** The
  advised step inherits the texture of the median tile; a slope in px per focus unit is a
  property of the aperture. Today measures it: a compact glint's disc grows 0.17 px per
  lens unit in the scarab stack and 0.15 in today's sweeps, at f/5.6 and f/8 alike, and
  0.10 at f/11 (sections 3.3, 3.4). It already predicts the through-focus width of body
  texture within 12 % (60 units against 68 measured). Whether it predicts the depth guide's
  printed band widths is the remaining one-line check, and V8 is its use. Effort S.

### 8.6 New, from today's measurements

- **A25. A warm-up law as the translation prior.** One exponential in time since the camera
  was switched on, time constant about 6 minutes, amplitude about 7 px vertically, fitted
  both warm-ups today with 0.09 to 0.12 px residual (section 3.1), plus a slow creep. Fit
  the amplitude per stack; hold the form. It turns A1's "smooth in time" into two numbers
  and gives A3 its drift term. Needs C15's minutes-since-power-on. Effort M.
  *Measured 2026-12-07 as a placement prior, not built:* on the four stacks on disk the law
  moves no frame's held-out census beyond its noise; it acts only on retakes, helped one stack's
  featureless retakes and hurt the other's, and a smooth law in time is the same column as the
  lens's motion in a monotone sweep ([night record](../../experiments/night-2026-12-07/drift.md)).
  The warm-up rule in Capture is the remedy; a law fitted to sentinels or a closing group is open.
- **A26. Read scale drift in time as focus creep.** At the in-focus positions scale rose 4.6
  to 6 ppm a minute while the glints' best focus moved 0.25 ± 0.04 units a minute, which at
  the lens's 16 to 18 ppm a unit is 4 to 4.5 ppm a minute: most of the "scale drift" is the
  focus moving with the commanded number unchanged (ARGUED from two MEASURED rates). One
  number per session, units per minute, corrects plane positions (E8) and tells a continued
  or multi-pass capture where focus now is. Effort S after C2.
  *For placement, nothing to gain (DERIVED 2026-12-07):* a 36 s retake is about 3 ppm off,
  0.009 px at the plane corner ([night record](../../experiments/night-2026-12-07/drift.md)).
- **A27. Glints out of every similarity fit, with the size of the error they cause.** In the
  short-exposure sweeps, where glints are all there is to register, the frame-to-frame field
  is not a similarity: it shears by 0.4 to 1.1 px per frame height per 6 lens units at
  f/5.6, 0.36 to 0.43 at f/8 and 0.11 to 0.14 at f/11, and the fitted scale per unit reads
  18 ppm wide open against 12 at f/11 (section 3.4). The cause is geometric: each glint's
  light crosses the aperture off-centre, by an amount set by the local surface normal, so
  defocus moves its image sideways. The plan's GA masks glints already; this is the
  measured reason, the reason a stopped-down sweep (GC3) is the cleaner magnification truth,
  and a warning for any alignment run on the highlight tier.
- **A29. A focus offset per aperture, wherever apertures are mixed.** Best focus moved 13.3
  ± 0.3 lens units between f/5.6 and f/8 and 13.8 ± 0.6 between f/5.6 and f/11, on the same
  274 to 283 glints (section 3.4): nearly two of the scarab's planes. Guide frames (N1 to
  N7), the interleaved stopped-down stack (N8) and GC3's sweep all combine frames across
  apertures by lens position. V5 takes the frames at the corrected position; this item is
  the engine's side: carry the offset in the guide record and apply it when a guide frame is
  compared with a plane. Whether the offset is the lens (zonal aberration) or the body
  compensating in firmware is not established, and does not matter to the correction.
  Effort S.

## 9. Merge and fusion (E)

E1 to E13 are from [engine-merge-review.md](../../experiments/improvement-opportunities-2026-12-05/reviews/engine-merge-review.md)
(code lines, derivations, tests with flat controls first). None was run. E14 on come from
the outside reviews and from section 3.

### 9.1 The gate on dark tone and in deep stacks

- **E1. The 1 DN² clamp on the noise unit opens the gate on dark tone from band 1 up.**
  DERIVED from the logged gains and the A7CR profile: where a band's noise unit falls below
  the clamp, pooled evidence and floor no longer cancel, and pure noise reaches its floor.
  For assembled planes that is the ground in band 1, under about 60 counts in band 2, 270 in
  band 3, 1,100 in band 4. There the weights are raw noise energy to the power 5.6 to 8, so
  the noisiest frame wins. The scarab's main pass reports a sub-gate share of 67 %, 1 %, 0 %
  on a picture whose subject is 30 % of the frame. One constant, CPU and shader; bytes
  change wherever tone is dark. Mechanism confidence high, benefit medium (the exponent
  ladder was commissioned with the clamp in place). Effort S.
- **E2. The ensemble gate keeps almost nothing averaged in a deep stack.** The coherence
  ratio for a component common to all N frames grows as N; its thresholds are fixed
  percentiles of a noise null. Same stack, same build: the 23-frame preview averages 55 %,
  38 %, 11 % of bands 1 to 3, the 182-frame main pass 1 %, 0 %, 0 %, although 37 to 40 % of
  the frame is flat ground (ARGUED from logs; not separated from the preview's wider
  spacing). With E1 the plain ground of a deep stack selects at every band above 0: coarse
  mottle the ground key then hides, and worse as stacks deepen. Measure the averaged share
  on the ground for random subsets of 23, 46, 91, 182 planes first. Effort S to measure, M
  to change.
- **E3. Report the stack's measured noise unit per band in every render, and scale the floor
  by it.** On null-like coefficients the mean band energy in model units should read 1.0; a
  dump read 0.27 for assembled planes. The gate runs near four times the true noise power on
  the default path and no render says so. Needs E1 first. Effort S to report.
- **E4. The green pair is a noise-only twin of the election luma, and assembly discards
  it.** The half-difference of the two green samples at each site has the noise's variance
  and correlation and no scene: carried through one pyramid it is the measured noise floor
  of that plane at that place and band, with no model, no probe gain, no clamp. Excess
  energy in it marks member motion per tile (the per-tile demotion Q26 wanted). Today used
  the same idea at a smaller scale: the two green lattices of a single RAW as two pictures
  with independent noise (section 3.4's estimator; its ground control reads zero). Effort M.
- **E5. The weight is computed from the coefficient it multiplies.** The 5 x 5 energy has a
  14 % centre tap and is raised to a power up to 8: a frame's own noise raises its own
  weight. The project measured this bias on the old focus operator and never on the
  pyramid. Stronger arm on four-shot data: elect on one green of each pair, apply to the
  other. Effort S in the unit harness.

### 9.2 Outputs of the merge

- **E6. A per-pixel reliability map from the half-stacks the render already finishes:**
  their local half-difference is the empirical noise and instability of the result at that
  place (selection flip-flop, a moving speck, a misplaced plane), for one subtraction. Feeds
  X15, Q45, a restoration strength mask and retouch hints. Effort S to M.
- **E7. Write the in-render half-stacks for the harness,** so every merge-side measurement
  is one render per arm, not three. Effort S.
- **E8. Depth, priors and peak fits use plane index where positions are known.** A refused
  frame, a retake elsewhere or an uneven ladder breaks uniform spacing. With A26 the
  positions themselves gain a small time correction. Effort S to M.
- **E9. Make a cropped fold exact by keeping what the full render measured** (three
  threshold pairs, per-frame band gains and floors, degrees of freedom), so "render this
  region again" matches the full picture. Decode and upload are 70 to 82 % of the fold and
  do not shrink with the rectangle; the partial row decode is the piece to reuse. Effort L.
- **E12. Compress `result.tiff`.** 361 MB uncompressed, 68 % of it exactly black on the
  scarab; deflate with the horizontal predictor on parallel strips. Rule 51 applies to the
  write. The disk is 96 % full. Effort S.
- **E13. Merge facts for the receipt that exist nowhere else:** sub-gate share and ensemble
  blend per band, thresholds, per-frame band gains, half-stack noise, the memory plan, fold
  identity, and the clamped fraction (never computed). The desktop reads human log lines by
  prefix, so a wording change breaks a check silently. Effort S.

### 9.3 Robustness

- **E10. The weight clamp makes the numerator subnormal by design.** `exp(-80)` times a
  small coefficient is below the smallest normal f32 for every coefficient under 43 counts;
  a device that flushes subnormals changed 3.5 % of samples by up to 6,213 counts. A clamp
  of ±60 without the 65,536 scale keeps both sums normal for 1,000 frames. Effort S.
- **E11. The device self-test covers a third of the kernels the default path runs,** and a
  failed device convolution falls back to the CPU without a line. Mutation check per kernel.
  Effort S to M.

### 9.4 New formulations

- **E14. Glints as their own additive layer, at their own depth.** A glint on smooth cuticle
  is the lamp's image formed by the surface as a mirror; it lies half a radius of curvature
  behind a convex surface and in front of a concave one: 0.5 mm, nine depths of field, for
  a 1 mm radius (techniques 5.2, from the specular-geometry literature; no paper found that
  treats it in focus stacking). So the highlight is never sharp in the plane where the
  cuticle under it is sharp, which is the plan's finding that glints are drawn at the wrong
  depth. Specular and diffuse light add. Hence: fuse the body from the long groups with
  glint sites censored; fuse the specular layer from the short groups at *its* best focus;
  add them. Develop then has a physical glare layer with its own tone curve (the plan's
  "Glints dial" acting on real data), the depth map is masked or corrected at glints, and
  D7 falls out. Today's support: 4,912 glints on the scarab tracked through focus in the
  short groups with a parabola each; they are compact, their discs grow at a rate that is
  known (A22), and their best focus is measurable to a fraction of a lens unit. The plan's
  GS4 (glint tracks as data) is the same lane and should own this; what is new here is the
  two-layer statement and its physics. Effort L.
  **Status 2026-12-06: premise refuted on the green-and-gold scarab, not built.** Measured by the
  same fine-detail criterion, glints come into focus +1.1 planes (se 0.2) from the surface around
  them, with no spread beyond the measurement's own; the sheen's detail and the texture beside it
  peak at the same plane. Its highlight damage is clipping in the 1/15 s group (1.45 % of the
  subject), which the exposure ladder addresses. Record:
  [E14 section](../../experiments/opportunities-impl-2026-12-05/README.md#e14-glints-as-their-own-layer----premise-refuted-on-the-green-and-gold-scarab-not-built).
  **Status 2026-12-07: refuted on the green scarab and the butterfly too, not built.** Same
  criterion: +1.16 planes (se 0.05, n 1,949) and +0.39 (se 0.02, n 4,034), spreads at the null's,
  no growth with glint size. The green scarab's render draws glints as defocused discs about twice
  their own-focus area at every offset alike: a selection defect, for which the record recommends
  the specular plan's GS3 with the surface's depth. Record:
  [glints lane](../../experiments/night-2026-12-07/glints.md).
- **E15. A tile-wise layered fit at bristle crossings.** Where a bristle crosses textured
  cuticle no single plane is right and selection leaves a halo. Fit two or three layers
  with opacity to a 512 px, 40-plane tile under a measured blur (A28), with the stopped-down
  guide frame as the opacity prior and the judge, and L11's shadows as the order cue
  (techniques 3). The only published route to the correct central view; whole-image
  inversion is out of reach (section 16). A29's focus offset applies to the guide frame.
  Effort L; GPU time only for the first tile.
- **E16. Suppress weakly supported nearer picks, in units of noise.** A pixel whose winning
  plane is in front of its surroundings but has little focus support is the halo signature;
  test the support against the injected noise (systems 31, from another stacker's release
  note; unmeasured). The mirror image of first-survey idea 23. Effort M.
- **E17. Front-priority and back-priority renders** as a first step to two layers: admit
  every plane above a noise floor and let order decide; a unimodality test along the focus
  axis routes pixels (systems 32). Two usable pictures of a wing over a body sooner than
  O5's full separation. Effort M.
- **E18. Merge settings by contact sheet on a region:** a handful of setting combinations on
  a chosen crop, merged and depth tiles side by side, click to adopt (systems 33). The
  first survey's quality switches become visible choices. Needs E9. Effort M.
- **E19. Per-plane exclusion masks before fusion:** mark a pin, a mote or a flare in the
  planes where it appears and keep it out of the merge (systems 29). Cheaper than
  retouching the result. Effort M.
- **E20. One election, replayed over several lightings.** L1's engine side: write the
  election so that another set of frames of the same planes can be folded with it. Today
  adds the constraint that decides how the capture must be ordered: frames of one position
  taken 46 minutes apart differ by a non-similarity residue of 0.35 px rms after the best
  similarity (section 3.1), so lightings must be interleaved plane by plane (V7), not taken
  as passes one after another. Effort M to L.
- **E21. Aperture consistency as an occlusion detector.** Where a nearer object partly
  covers the cone, intensity changes with aperture beyond what diffraction explains; on
  low-passed data that is a map of see-through (techniques 3, 4). The first survey's
  aperture series is on disk. Today's caution: glints change with aperture too (L27), so
  they must be masked. Effort S to look.


## 10. Capture host, bridge and transfer (C)

All from [capture-review-2.md](../../experiments/improvement-opportunities-2026-12-05/reviews/capture-review-2.md),
which has the code lines, a test for each and what was deliberately not proposed again.
CODE unless marked. Today's rig session used the host for four hours through
`capture_positions` with per-position shutters and found it dependable; the three places it
got in the way are C1 (a list cannot reverse, so every twin pass was a separate run with its
own approach), C13 (no exposure times, so member timing had to be taken from fetch times)
and C21 (nothing on the host says who is driving).

### 10.1 What a commanded lens allows

- **C1. One "shot list" op in place of four special cases.**
  `capture_list{steps: [{position, shots, shutter, iso, f_number, role, repeat}],
  validate_only}`, where `role` is base, highlight, shadow, guide, reference, dark or probe
  and is written to the manifest and to each file; several monotonic runs in one journal
  with the approach move between them; a dry run that answers with the expanded list, the
  time and the bytes. Today a list cannot reverse, shots, ISO and aperture are run
  invariants, a positions run drops highlight groups and labels every shutter `base`, and
  guide frames and calibration are desktop command sequences over Wi-Fi. C2, C3, C4, V1 to
  V5, I1, I5 and I11 are each a few lines of list once the host takes one. Extends W8, N8,
  N9, H3. Effort M to L.
- **C2. Come back to a reference plane during the run** (every N planes and at the end).
  Section 3.1 is this experiment done by hand: it is how the drift's cause was found. About
  10 s a visit. Testable today with `queue_retakes`. Effort S to M.
- **C3. Interleaved passes: odd planes, then even planes.** Drift in time then shows as a
  step between neighbouring planes, which no optical law produces, and pass A alone is a
  complete draft stack at half the time (W7 at no extra cost). Section 3.1 says what the
  step would be: after a cold start, pass B would sit 3 to 5 px and about 100 ppm from pass
  A, so this is only sound after warm-up (V2) or with A1's time model. Effort S to test.
- **C4. Matched dark frames at the end of every run.** Lamp off, wait for 0 W, a few frames
  at the run's shutter and ISO: a hot-site map and a black level at the sensor temperature
  the run ended at, for the one injected noise model. Extends H35. Effort S after C1.
- **C5. A magnifier raster in calibration.** At 9.3x a live pixel is close to a sensor
  pixel, so a focus peak measured there is as narrow as the RAW's; it may settle the 27 to
  30 unit offset between live and RAW focus (first review item 37). Effort M.

### 10.2 The engine in the loop

- **C6. Verdicts that ask for more than a retake.** `infill{position}`, `extend{count}`,
  `stop_after{plane}`, `pause{reason}`, bounded and journalled. Nothing today can make a run
  longer or denser; running out of focus at the far end is found after forty minutes.
  Extends W14, W15. Effort M plus M.
- **C7. Photometry on the Pi for every RAW.** While the Pi reads each file to hash it:
  count of sites at the white level, mean of fixed patches, the frame's mean, journalled per
  member. A flux reading per frame with no photodiode (Q21), the N16 reaction decided at
  once on the Pi, and "this plane is dark" caught before the next 150 are. Effort M.
- **C8. Wait for quiet.** When slip verdicts pass a rate, pause, probe every half minute and
  resume when one passes. 0.37 retakes a plane with the owner walking against 0.13 in a
  quiet house; a robot can wait. With I2 the probe can be one short group read for motion
  during its readout, which needs no member agreement at all. Extends R13. Effort S to M.
- **C9. Capture without the PC, to a durable spool** on an SSD on the Pi, drained when the
  PC returns. A scheduled stack at night must survive the PC sleeping (X12) or restarting.
  Effort M and the price of the SSD.

### 10.3 Speed

- **C10. Write the next shutter at the last arrival, as the lens position is.** Up to about
  0.5 s a highlight plane, more per ladder rung. A shutter write at that instant is
  UNVERIFIED. Extends H1, H2. Effort S to M. (L19 would remove shutter changes entirely.)
- **C11. Use the second radio or switch it off.** Two interfaces on one subnet; a candidate
  for the spread in upload speed. Effort S, confidence low to medium.
- **C12. Size the RAM spool to the board.** 1 GiB measured against 2 GiB documented; at
  1 GiB a full queue leaves 27 MB. Effort S.

### 10.4 Time and telemetry

- **C13. A time for every exposure, from the camera's own events,** monotonic and wall, in
  the group's reply. With each member's time to 10 ms the engine can fit motion against time
  inside a group, and I2's row clock gets an absolute time base. The lab logs already hold
  the events. Effort S.
- **C14. Clock discipline.** A monotonic count and a boot id on every journal event; the
  Pi's time in the state; refuse a schedule when the clock is known to be unsynchronised.
  Effort S.
- **C15. One health row per plane:** Pi temperature and throttle flags, free RAM, Wi-Fi
  signal and rate, USB link speed, the plugs' watts, the light's age, and (new, from section
  3.1) **minutes since the camera was powered**, which is the variable the drift follows.
  Effort S.
- **C16. `strehl run-report <run>`:** one table, a row per group, joining the journal, both
  receipts, the follow journal and C15. Every investigation so far, this one included,
  rebuilt that join by hand. Effort S.
- **C17. Temperature, from the files first.** Whether the RAW's maker notes carry a sensor
  or body temperature (tag numbers are facts; no GPL source needs opening), then a small I2C
  sensor on the lens barrel and one on the camera's base. Section 3.1 says where to put
  them: the camera, not the lamp. Extends H37, R12. Effort S.
- **C18. A witness camera** on one of the Pi's free camera connectors, looking at the stage
  from the side: a still with every run and on request. Is the specimen still on its pin, is
  the diffuser in place. Also D11's overview picture. Optional hardware. Effort M.

### 10.5 Light, clients, observability

- **C19. Watch the lamp for the whole run** (the cached plug reading before each group), not
  once before the first exposure. A failed bulb turns the rest of a stack black and the
  checker does not call a dark group a slip. Extends H34. Effort S.
- **C20. A dead-man for the lamp:** arm the plug's own flip-back timer and re-arm it every
  plane, so a stopped Pi cannot leave 174 W on. UNVERIFIED that the plug takes a timer on
  its switch call. Effort S.
- **C21. Say who is driving.** A `client` name on every request; `controller{client, since,
  last_command}` and a ledger of the last commands with outcomes in the state; an explicit
  `take_control`; 409 for anyone else while a run is in flight. The desktop, the phone, a
  schedule and agents now share one rig, and H22b (commands accepted and never run) was
  measured with two clients. Effort S to M.
- **C22. Scoped keys, a brake on guessing, a careful dump:** an observe key beside the
  operate key, a count of failed authentications, and the camera's text properties (which
  can hold an owner's name) left out of the property dump unless asked. Extends H44. Effort S.
- **C23. A tail of the run's events over HTTP** (`GET /api/events?since=`): exact, ordered,
  cheap progress for any client. Effort S to M.
- **C24. A standing simulator, and replay.** A second instance with `--demo`, always up, and
  a simulator camera that plays back a recorded journal's replies with their timings: new
  ops can be exercised while the owner shoots, and every past fault becomes a test. Extends
  H43. Effort S and M.
- **C25. Name the camera's properties by difference.** The owner changes one menu item at a
  time (shutter type, silent, SteadyShot, anti-dust); a script prints which of the 428
  properties moved (23 are named today). Twenty minutes at the camera, and it answers a
  question section 3.2 raises: which property says whether the stabiliser is holding the
  sensor. Extends H29, H31. Effort S.

### 10.6 Fragile spots found by reading (none was run)

| | What | Confidence |
| --- | --- | --- |
| F1 | A `positions` run with per-position `shutters` and error correction on: a retake is taken with the base tier's shutter expectation while the camera holds the last position's shutter, and the group check stops the run ("ShutterSpeed changed during the run") | Medium |
| F2 | A highlight reaction (N16) whose verdict errors or does not come in 15 s is removed with no journal event; after one missed base verdict no later plane registers a reaction either, also silently | High |
| F3 | A positions run with `shutters` labels every group `base`; a consumer that reads `tier` as "the run's exposure" mixes exposures | Medium |
| F4 | The spool measured 1 GiB where provisioning and the document say 2 GiB | High, as of 2026-11-20 |
| F5 | The service user has password-less sudo (first review item 66; listed so it is not lost) | High |

## 11. Desktop (X)

All from [ui-review-2.md](../../experiments/improvement-opportunities-2026-12-05/reviews/ui-review-2.md):
the installed desktop driven offscreen through its control interface on the scarab, the
weevil and a 1,444-plane run, with the code read beside it. That file has the call sites,
the screenshots' names and, for X41 to X55, how often each cost is paid. Nothing below was
timed; under the owner's rule every smoothness item needs a before and after measurement
before it is called a fix.

### 11.1 Defects (fix first)

- **X56. A saved run whose log exceeds the replay limit cannot be opened at all.** The
  1,444-plane run has a 1.26 GB log; the Stack station refuses it. Long stacks are the
  product's point.
- **X57. "Shoot again with these settings" does not use that stack's settings.**
- **X2, X61. A failed render is a dead end and shows no reason.**
- **X58. The Highlight groups check drops minus signs and prints underscores.**
- **X60. Four-shot check: "(1 other reasons)", and the plane is not named.**
- **X59. Export history: the scroll bar sits on the file names.**
- **X62. The Library's rig strip is titled "Capture" for a capture into a new subject.**
- **X34. The top-bar error is cut and cannot be read.**
- **X40. The finished capture's rail still shows planes "to come"** (unverified).

### 11.2 Flow

- **X1. Checks never leave the Stack inspector.** A stack's verdicts (alignment census,
  highlight groups, restoration source) are visible only while that run is open; the
  Library, the subject page and Export do not carry them. X8, X17 and X21 need them stored.
- **X3. An open calibration review is invisible to pre-flight; X4. what a lens finds stays
  inside the lens.** Findings should reach the place where the next decision is made.
- **X5. The app does not remember the session** (which subject, which station, which
  region) across a restart.
- **X6. Away from Capture during a capture the app says less than it knows; X7. on a long
  capture the events drown; X8. the capture's events do not follow the stack into Stack.**
  One event model, kept with the stack, filtered by importance.
- **X9. Coming back in a month: the journal is a derived list,** not a record that can be
  searched or annotated.
- **X10. A render does not say which engine made it.** With defaults changing weekly (six
  since November) a saved photograph cannot be traced to a build. With Q40's receipt and E13.
- **X11. The end of a subject's life has no step** (archive, compact, export the record,
  free the disk); the disk is 96 % full today.
- **X12. The PC can sleep under a render** (and under a capture's receiver).
- **X13. Time estimates do not learn, and have no "up to".**
- **X14. Every view of a specimen repeats five steps** (leads to X19).
- **X23. Continue a stopped capture; undo what the rig forgets.** "Continue from plane 62"
  when the lens position and a stillness check say nothing moved; one step of undo for "New
  capture", which today tells the host to forget marks, box and survey. Section 3.1 adds a
  condition: after a camera power cycle the picture sits several px and tens of ppm from
  where it was, so a continued capture must re-register against its last planes (a twin
  frame of the last plane is the cheapest check).

### 11.3 Concepts

- **X15. "Why does this pixel look like this": a provenance column.** For a pinned region,
  a ruled stack of rows read top to bottom, one fact and one action each: capture (planes in
  play, one-shot or rebuilt, the highlight group used), placement (local residual), merge
  (the leading plane, the share filled by the fallback average), restoration (the cutoff and
  whose it was), develop (which adjustments act here). The owner's questions have this form
  ("why are the weevil's scales soft") and each has cost a research round. No stacker
  explains a pixel. Needs part of O1 and E13. Effort M to L.
- **X16. A loss budget per stack:** one ruled bar, "where the detail went", in one unit:
  diffraction at the working aperture, the lens, motion inside a plane, placement between
  planes, step coverage, noise, and what restoration gave back. The review's caution stands:
  these are not commensurable as the engine reports them today, and the budget needs an
  engine-side definition first. I2, I4, I5 and A8 supply three of the terms as measured
  widths. Effort L.
- **X17. A rig log: quality across stacks, before and after a change.** Small ruled charts
  over time (retake rate, members' agreement, drift per minute, held-out alignment error,
  planes per minute) with the owner's hand entries ("2026-12-12: rigid frame"). The owner is
  building a frame and choosing a flash and a rail; each is an experiment on the rig and the
  studio is the instrument that could score it. I1, I2, I4 and I6 are its best rows. Effort
  M after X1 and X8.
- **X18. A keeper among stacks of one view;** superseded stacks are what X11 compacts first.
- **X19. A session sheet:** tonight's views of this specimen, each with its plan, total time
  and disk against what is free.
- **X20. The specimen as a record** (label photo, taxon, locality, provenance, preparation,
  "on the stage now"); Export's description fills from it. With D11 to D15.
- **X21. "What would improve this picture."** One panel, three ranked actions with cost and
  expected gain: render again with a changed setting, re-shoot planes 44 to 47, re-shoot the
  stack at another step, or "nothing: this is at the lens's limit". The app has the
  measurements to rank them and leaves the ranking to a research agent. Effort L.
- **X22. Optics explained with this stack's numbers,** where the decision is made: working
  aperture and diffraction, what four shots buy, why highlight groups. Section 3.4 gives it
  a first measured figure worth drawing (sharpness against aperture for this lens).
- **X24. A glance off the PC:** a read-only page served by the desktop (no key in the URL)
  with checked planes, time left, "worth a look", then the photograph; a push when either
  changes.
- **X25. A keyboard path through a whole capture and a whole check.**
- **X26. A capture on a time axis:** a second rail mode by clock time, with retakes,
  pauses, light changes and stillness. Section 3 is what that view would have shown without
  an analysis: the walk after power-on, the slow turn, the quiet and unquiet minutes.
- **X27. Treatments: one recipe from capture to export** ("Iridescent beetle, black
  ground"), chosen at New stack, with what was changed by hand marked at every station.
- **X28. Events out, hooks in:** an events stream, user hooks ("after export, run …") and
  rules, for the owner's own publishing pipeline and for agents that today must poll.

### 11.4 Craft

X29 (the core sample's colliding captions and a sentence that says nothing), X30 (a saved
render's activity reads as engine output), X31 (the old theatre is what the user meets at
the worst moments), X32 (survey auto-outline: stock sliders and raw parameters), X33
(Develop's histogram on a black ground; the ground as a stated fact), X35 (check rows still
speak engine), X36 and X37 (minimum window collisions; a large window where nothing grows),
X38 (schedule sheet wording), X39 (subject page order and dates).

### 11.5 Smoothness risks (CODE; none timed)

Work found on the UI thread or repeated per frame. Each is a candidate, to be measured with
the U63 harness before and after: X41 (source identities recomputed on every frame in which
a recipe control changed), X42 (`Catalog::save` validates, re-reads, serialises all and
syncs, from many clicks; scales with runs times planes), X43 (`reset_document` blocks on the
pending save), X44 (`verify_completed` canonicalises every RAW once per finished capture),
X45 (every Capture surface deep-clones the connection snapshot every frame), X46 (the
activity queue is saved with `sync_all` on any change), X47 (every finished Develop preview
clears every tile), X48 (straighten and backdrop drags serialise the whole recipe per step),
X49 (view models rebuilt several times a frame), X50 (a GPU buffer and bind group per photo
layer per frame), X51 (a presenter poll that spawns a thread every 750 ms, so the app never
idles), X52 (Stack checks formatted twice a frame), X53 (lens memory read from disk every
frame of the Plan inspector), X54 (the agent revision hashed every frame with no agent
attached), X55 (the Library clones every stack draft per catalog revision).

## 12. Data, outputs and the specimen record (D)

Sources: "systems n" and "techniques n" as in section 7. The first survey's O items (depth
map, stereo, relief, layers) and U45 (metadata) are the base; these go past them. Most need
O1 (the depth map written by default) or S4 (a measured scale), neither of which exists
yet.

### 12.1 Geometry and measurement

- **D1. Orthographic output and metric depth.** A lens-focused stack keeps one centre of
  projection, so the fused picture is a true perspective view, and a subject 5 mm deep is
  wrong in scale by about 3 % from near to far (DERIVED in techniques 12 for a pupil
  distance of the order of 150 mm, which is UNVERIFIED). Re-projection `X = x (1 - z / L)`
  with the engine's own depth map removes it; a 20 µm depth error moves an edge point under
  a pixel, so the map the engine already measures is good enough. What is missing is L and
  the axis. The review's point, which today's numbers support: the alignment's scale law is
  not L, because part of it is the lens breathing; L has to come from a ruled slide tilted
  at a known angle, which gives micrometres per focus unit, backlash and repeatability in
  the same sitting. Effort M after O1.
- **D2. Sub-micron depth on textured surfaces.** Three independent estimates put 0.3 to
  1 µm within reach from a fitted focus peak per tile (techniques 8). Test: a tilted flat
  textured target; residual against a plane, flat control first. Today's glint tracks are a
  proof of the method's precision on point features: best focus to a fraction of a unit per
  glint (section 3.3). Effort M.
- **D3. Form removal on the depth map.** Fit and subtract a plane, sphere or cylinder; the
  residual is the fine relief. An elytron is roughly a cylinder and its microsculpture is
  the interest (systems 34). Effort S after O1.
- **D4. Masks and measurements as standard outputs:** body mask, pin mask, a
  transparent-ground variant, and length, width and area in micrometres (systems 42). The
  black ground and the depth map make the mask nearly free; these are what trait pipelines
  consume. Effort S to M after S4.
- **D5. A difference view between two registered plates:** left wing against the mirrored
  right, before and after cleaning; brightness and hue difference in colour (systems 35).
  Extends U24.
- **D6. Pin and mount removal as a proposal.** A pin is straight, uniform and present at
  every depth: detect it, mask it, propose the fill for the owner to accept (systems 30).
  Every pinned subject needs it; U36 covers dust only. Effort M.
- **D7. A glint map as a product.** Every tracked glint yields the depth at which it is
  sharp, the local radius of curvature (twice its offset from the surface, with sign: convex
  or concave) and the direction its light takes through the aperture (V6). A sparse
  curvature and normal map of a mirror-like cuticle, from frames the stack already holds
  (E14, section 3.3). Nobody publishes this for insects. Effort M after E14.

### 12.2 Colour and calibration that others can check

- **D8. Two reflectance standards and a chessboard scale in one calibration frame per
  session.** Normalise the linear data to reflectance; a dark standard (2 to 10 %) for dark
  beetles. One frame makes colour defensible and keeps charts out of the black ground
  (systems 38). $50 to $400.
- **D9. A uniformity figure per magnification** from the flat field, against the 5 % target
  collections recognise (systems 39).
- **D10. Resolution reported on the subject, with a target fine enough:** MTF in cycles per
  millimetre from the chrome-on-glass slide already owned; the usual museum targets cannot
  test 1.3 µm per pixel (systems 40). With section 3.4's method this becomes a figure per
  aperture.

### 12.3 The record

- **D11. Overview and side pictures kept with every stack** (C18's camera): a
  whole-specimen picture for the Library, a side view showing lens-to-specimen clearance
  (systems 24).
- **D12. Labels read on the pin and transcribed.** A low-magnification camera takes angled
  views; labels are found, flattened and merged; a language model transcribes to Darwin Core
  for the owner to check (systems 43). Fills X20 without typing or unpinning.
- **D13. A code in the frame binds stack to record:** a 5 x 6 mm Datamatrix read by the
  overview camera names the subject (systems 44).
- **D14. The exact Audiovisual Core mapping, and its gap.** Orientation as an IRI, one
  `ac:derivedFrom` per source, a hash per variant, and a custom field for micrometres per
  pixel because the standard has none (systems 41). Makes U45 concrete.
- **D15. Export the methods:** a manuscript paragraph, a Markdown reproducibility report,
  JSON records and BibTeX from the capture and render records (systems 45). A $47,000
  competitor advertises this; Strehl records far more and exports none of it.
- **D16. A wing export built for landmark tools:** flat, scale-tagged, about 3,000 px, with
  lighting recorded (systems 46).
- **D17. Replay a capture from any saved photograph.** Every export carries the full rig
  state (focus ends and step, aperture, exposure ladder, light pattern, scale); "open and
  replay" restores it for the next specimen of a series (systems 6). Extends O9 from record
  to action; with X27.

## 13. Bench and environment (B)

The first survey's R items are hardware to buy or build. These are about what today's
measurements say to do with the bench as it is, how to commission the rigid frame when its
parts arrive, and what the outside practice adds.

### 13.1 From today's measurements

- **B1. Warm the camera before the first plane, and keep it powered between the stacks of a
  session.** MEASURED (section 3.1): the picture walks about 1 px a minute and grows 6 to
  12 ppm a minute in the first minutes after the camera is switched on, and it is the
  camera that does it: ten minutes off undid 6.5 px of walk and 54 ppm of scale, which then
  returned at the same rates; ten minutes with the lamp off changed neither trend.
  Managed power switches the camera on for a capture and off after it, so a stack begun
  soon after switch-on sits in the steepest part of that curve. (The setting was off when
  this session began; how warm the camera is at the first plane of the owner's usual
  session is not known, and I13 would say for every stack on disk.) A stated warm-up (a
  clock in Capture: "camera on 14 min; drift now under 0.2 px a minute") costs nothing. The
  cost of leaving the camera on is a warmer sensor: the hot sites were 2.4 times brighter
  after 40 minutes (section 3.1), which C4's dark frames answer. Effort S.
- **B2. Find which state of the camera makes the heat.** Live view streaming, the tether,
  the stabiliser holding the sensor, the lens's focus motor holding its group: each can be
  switched, and one twin-pass run per state (C25 names the properties) says which matters.
  If it is live view, the host can stop streaming between planes; if it is the lens's motor,
  nothing can, and the model of A1 is the answer. Effort S, rig time only.
- **B3. Is the walk the stabiliser's zero?** ARGUED: the walk is almost purely vertical (5.5
  px against 2.4 across), it is far larger than any plausible expansion of the mount in six
  minutes, and the sensor is a floating mass held against gravity by coils and position
  sensors that warm with the body. If so the walk is a pure translation of the sensor, which
  is the easiest kind to model, and the rigid frame will not change it. One more piece of
  evidence: the walk does not follow the sensor's temperature as the hot sites read it (it
  turned back at 25 minutes while the sensor went on warming), so whatever moves the picture
  settles faster than the body does. Test: B7's outside witness, or the same run with the
  body rotated a quarter turn (the walk should follow gravity, not the frame).
- **B4. Commission the rigid frame with a fixed script, before and after** (I11): twin
  passes from a cold start for 30 minutes, a fixed-position burst, the row clock on short
  four-shot groups, four-shot yield, each with its control, written to X17. Run it now on
  the present stand so the "before" exists. The parts are ordered; the "before" can only be
  taken while the old stand is up. Effort S.
- **B5. What the frame should and should not be expected to fix.** DERIVED from sections 3.1
  and 3.2: it should cut the slow vertical wander (0.15 px rms between exposures 1.6 s
  apart, 0.33 px at ten seconds) and whatever part of the fast motion (0.1 px rms) is the
  stand's. It will not change the walk after power-on, the scale drift, the focus creep, or
  motion that comes from inside the camera. And since the fast motion costs only 2 to 5 % of
  contrast at the sampling limit, the frame's gain will show in four-shot yield, in retakes
  and in the walking-about case, more than in the sharpness of a stack taken on a quiet
  night. Knowing this beforehand keeps a good frame from being judged a failure.
- **B6. No lamp shield is needed for drift.** The owner's v3 design drops the shield; the
  lamp-off interval supports that for drift. Heat on the *specimen* (drying, relaxing parts)
  is a separate matter and is V11's.

### 13.2 From outside practice

- **B7. A global-shutter camera as an independent sway meter:** mounted on the camera side,
  watching a fiducial on the subject carrier at 60 frames a second or more (systems 56;
  about $60). It measures camera minus subject without the Sony, so it separates the stand's
  motion from the camera's own (B3, section 3.2), gates exposures on quiet moments (R13) and
  is the reference I2 needs.
- **B8. A laser pointer on the subject mount with the lens defocused** turns relative tilt
  into speckle translation: whether the sway is the camera pitching or translating
  (techniques 11). A few dollars.
- **B9. If isolation is ever needed, hang it; never buy a 1.5 to 3 Hz isolator.** Pneumatic
  and most bench isolators amplify at the stand's recorded 2.6 Hz; a hung platform at 0.5 Hz
  transmits about 4 % (systems 57).
- **B10. Act on the tilt advice.** W6 predicts 212 planes falling to about 60 on a levelled
  wing and stays advice. By hand first: the app states the tilt in degrees and direction
  from the scout's best-focus plane, the owner shims, the scout repeats. Motorised: a
  two-axis goniometer with the specimen at the pivot, $600 to $4,100, and a check that it
  does not add sway (systems 25).
- **B11. Log temperature and humidity per stack and let the specimen equilibrate** (systems
  48; a sensor under $15, with C17).
- **B12. Static and clean air between stacks:** an ionising blower before staging; a
  filtered-air flush switched by the Pi between captures (systems 49). Dust that lands
  during a capture cannot be blown off mid-stack.
- **B13. A flocked light trap for the ground, and a measured ground level** with no subject
  in place (systems 50). The ground must render pure black; the key hides what a trap would
  remove at the source, and A14's veil is easier to measure against a ground that is dark.
- **B14. Preparation cards and timers in Capture:** the wash, dip and dry sequences of the
  museum laboratories, a freshness timer for relaxed specimens (systems 47). Dust and matted
  hair are the practitioners' named time sink, and no software removes what washing
  prevents.
- **B15. An immersed mode** for wet or loose specimens: a coverslip sandwich under ethanol
  removes surface glints and holds unpinned material; interference colours will not survive
  it (systems 51).
- **B16. Optics beyond this lens,** for the record and after the frame: a 10x/0.28 objective
  on a tube lens for detail tiles (2.3 times the linear resolution; about 1,020 planes per
  5 mm; needs a subject axis with 2 to 5 µm steps and sway under 0.1 µm), which agrees with
  the project's close-tile conclusion that objectives pay only from 10x (systems 52); and
  oblique views by a rotating mirror so a fragile pinned specimen stays still (systems 54).

## 14. Process (Z)

- **Z1. One pass over the documents the code contradicts** (section 4.3), with the status
  page regenerated from the code's defaults so it cannot fall a week behind again. Effort S.
- **Z2. Keep this survey's instruments.** A handful of today's scripts answered questions
  that had been open for weeks (what drives the drift; whether the highlight members' fields
  are noise; what the lens does through focus; what stopping down does; how still the stand
  is). As one-off Python they
  will be rewritten by the next agent. As `strehl measure drift | sway | glints | aperture`,
  each with its planted control, they are the rows of X17 and the steps of a Lens page.
  Effort M.
- **Z3. Plants that carry what was measured.** The working contract asks that synthetic
  alignment plants carry measured curvature. Today gives numbers for a much more faithful
  plant: glints as images at another depth whose discs grow 0.15 px a lens unit and whose
  centres shear with focus, a picture that walks an exponential after power-on, short
  frames sheared by the readout, a best focus that moves 13 units with the aperture. A
  merge or alignment change that passes on that plant has met the scarab's actual
  difficulties. Effort M.
- **Z4. Halo test stacks with ground truth:** composite real sharp photographs with
  matting-based defocus so the true all-in-focus picture is known, and score bristle edges
  against it (systems 36). The engine's hardest defect has no reference. The plant must
  carry this lens's blur (A17, I4).
- **Z5. Identical-blur pairs as the alignment estimator's truth.** Two frames at one focus
  position differ by motion alone; today they registered to 0.02 px and 1 ppm with a planted
  similarity read back (section 3.1). Superseded retake groups supply such pairs in every
  capture taken with error correction (A2). A unit of truth the test suite lacks.
- **Z6. The scientific community's bounds as house metrics:** independent halves,
  correlation thresholds, re-blur consistency (techniques 7). The half-stack harness is the
  first of these already; the other two guard any restoration or learned step.
- **Z7. An outside RAW corpus and a speed figure outsiders recognise:** 94 bursts of 30
  Bayer frames with documented failures of another stacker (licence not stated: ask first),
  and fusion throughput in megapixels a second on a fixed in-memory stack (systems 37).
- **Z8. A "rig evening" command:** one command runs B4's script unattended and files the
  result, so that commissioning a change to the bench does not take an agent session.

## 15. An order of work, and what is the owner's to decide

### 15.1 Order

Each step is useful by itself and none needs the one after it.

0. **An evening at the rig, no code.** I5 on a matte target with and without the converter;
   one scarab stack at f/7.1 or f/8 (4 or 5 s members) beside the f/5.6 stack on disk; an
   LED on a Pi pin for I3; B4's "before" on the present stand (the scripts in the record run
   as they are); L12's circular-polariser test if a scrap of 3D-cinema filter is at hand.
1. **Days: the defects** (X56, X57, X2 and X61, F2, F1, C12, E10), V5's offsets handed to
   the specular lane before its GC3 sweep, and the warm-up clock in Capture (B1) once the
   managed-power decision is made.
2. **A week or two: the host.** C1 (a shot list), C2 with V3 (sentinels), C13 and C15
   (times and minutes since power-on), then I1, I6 and I13 written into the receipt and A2
   (retake twins) read from stacks already on disk.
3. **The gate, measured before it is changed:** E3's report, then E1 and E2 with flat
   controls first and a second subject; E5 in the unit harness.
4. **Short-exposure members:** A23's three arms (free field, translation, bounded row term)
   on the rebuilt groups; A5 and A6.
5. **The time model and the lens model:** A25, A26, then A28 with its aperture axis, and the
   restoration follows.
6. **Glints as a layer:** E14 with the specular lane's GS4, then V6 and D7.
7. **Light,** in the order test, record, hardware: L12, L5, I9; L1; then the choice among a
   dome, switched emitters and a flash.
8. **The desktop:** X1, X8, X15, X17, and D1's outputs.

### 15.2 The owner's decisions

1. **Aperture.** Whether to run step 0's two tests, and, if the gain holds on the matte
   target, whether the default follows the measurement. The cost is two thirds of a stop to
   a stop of light: 1.6 to 2 times the exposure until there is more light.
2. **The converter.** If the test without it shows the loss is the converter's, the choice
   is between magnification by the converter and magnification by tiling at the lens's own
   closest focus (the close-tile result of 2026-11-23) or by a second optic (B16).
3. **Managed power.** It switches the camera on for a capture and off after it, so a stack
   can begin a few minutes after switch-on, in the steepest part of the walk. The
   alternatives: a stated warm-up before the first plane (about 10 minutes for the walk to
   fall under 0.2 px a minute), or the camera left on for the session, whose cost is a
   warmer sensor (hot sites 2.4 times brighter after 40 minutes; C4's dark frames answer
   it).
4. **Sentinel planes in every stack:** nine frames, about a minute.
5. **Small purchases:** an LED (I3), a matte target (I5), circular-polariser film (L12,
   about $2), a hot-shoe contact reader (L18, about $20), a global-shutter camera as an
   outside witness (B7, about $60), flock for a light trap (B13).
6. **The light.** Today's measurements bear on it in three ways: the lamps under-fill the
   lens's cone (a larger source lowers the highlights at the working aperture); a pulsed
   light makes short tiers free of the row term but needs I3 first; and a halogen on mains
   constrains which shutter times are safe (I12).
7. **Whether the survey's instruments become part of the product** (Z2, Z8, X17) or stay
   scripts in an experiment folder.
8. **What goes to the specular lane.** V5, A27 and A29 touch its GC3 and guide frames; E14
   and V6 touch its GS4. I have not changed its files.
9. **Depth and geometry as products** (O1, D1 to D7): still written only by a switch the
   desktop strips.
10. **A second subject and an independent review.** Everything measured here is one
    scarab, one evening, one author.

## 16. Looked at and ruled out

Each with its reason, so that it is not proposed a third time.

**By physics at this rig** ([external-techniques.md](../../experiments/improvement-opportunities-2026-12-05/reviews/external-techniques.md), DERIVED there):

- **Fourier ptychography on opaque specimens** (reflective or camera-scanning): does not
  apply to three-dimensional subjects. Under a flat-mounted wing it is a long shot (L24
  keeps the useful part, the patterned transmitted light).
- **Super-resolution from sub-pixel motion at 2.8x:** the lens passes no detail beyond what
  four-shot sampling already holds, so there is no aliased signal to recover.
- **Fourier burst accumulation at 1 s and longer:** every frame carries the same blur.
- **Structured-illumination sectioning:** at NA 0.1 the slice is no thinner than the native
  depth of field; it becomes interesting only if the stacking axis ever moves the subject.
- **Confocal stereo** (an aperture series on every plane): its hair-level depth is undone by
  diffraction at the small apertures it needs.
- **Whole-image inversion of the focal stack, radiance fields and splats:** out of reach at
  60 megapixels by 200 planes, and a single view. The tile-wise form at flagged crossings is
  E15.
- **Colour-based highlight removal:** fails on metallic and structural colour, which is the
  case that matters; polarisation does that job (L12).
- **Hyperchromatic depth of field, tunable and acoustic lenses, light-field optics, coded
  apertures, wavefront coding:** each trades light or resolution for depth of field, and
  this rig is photon-limited with time to spare.
- **Multiplexed (Hadamard) lights:** no gain when photon noise dominates.
- **Telecentric optics:** cannot be added to this lens, and D1's re-projection is exact for
  an opaque surface with a depth map. (The practitioners' front-converter trick, systems 53,
  holds at one focus setting only.)
- **Coaxial deflectometry.** The screen form survives as L7.
- **"Wide open with many planes" as a question:** under the published theory it is provably
  the light-efficient choice, and steps under about a third of the depth of field gain
  nothing (techniques 4), which matches the first survey's measured rejection of a finer
  step. Section 3.4 qualifies the premise, not the theorem: the theory assumes the lens is
  equally good at every aperture.

**By earlier measurement in this project** (re-checked by the reviews, not re-run): a
variance-stabilised election; an orientation-split or complex-wavelet election (today's
glint test finds no astigmatism to split for, section 3.3); temporal smoothing of energy;
an inverse-variance sub-gate mean (6 % in noise power, DERIVED); a tighter hull; a stored
breathing prior (retracted in the decision record and barred by the working contract);
lateral colour as a function of focus inside one stack (0.02 px at the corner); a longer
settle; ISO in place of exposure; live view to time the settle; a proof from camera
previews; highlight groups only where the glints are; Sony's focus metadata as a prior; a
longer pixel-shift interval.

**By today's measurements:**

- **The lamp as the cause of the drift.** Ten minutes with the lamp off changed neither the
  walk's nor the scale's trend; ten minutes with the camera off reversed both (section 3.1).
- **A lamp shield, or thermal mass in the stand, as a cure for drift.** Same evidence.
- **Astigmatism as a cause of soft detail, to 0.65 of the half-diagonal.** Radial and
  tangential best focus agree within 0.5 to 1.4 lens units, the same as a random-axis
  placebo (section 3.3).
- **Glints as a calibration of axial colour.** They read red 5 units past green where
  broadband texture reads 21 to 42 (first survey Q32 and the A7CR full-potential record),
  and the prediction that the difference would grow with a glint's redness failed in sign.
  A glint is close to a single colour; it measures the lens at that colour only.
- **The lamp's ripple and the sensor's readout time from 1/1000 s frames.** Under-powered at
  0.35 counts a photosite; a flashing LED in the frame (I3) is the instrument.

## 17. Not verified, and the limits of this survey

- **One subject, one staging, one evening, one author.** Every MEASURED figure in section 3
  is from the green scarab on the present stand on 2026-12-05, with the controls stated
  there and no independent review. The drift's cause rests on one lamp-off and one
  camera-off interval of ten minutes each. The aperture result rests on two runs of 7 to
  10 and 28 to 30 tiles of 256 px, and does not separate the lens from the subject.
- **The readout time of the A7CR's electronic shutter is not measured.** 100 ms is the
  published figure for the same sensor in two other bodies. Every conversion of section
  3.2's "px per frame height" into px per second, and every frequency, rests on it.
- **Micrometres per lens focus unit are not measured.** Where a depth is given in
  micrometres it is DERIVED from the magnification and the nominal aperture and could be
  wrong by a factor of 1.5. D1's tilted slide is the measurement.
- **The glint measurements are upper bounds on the lens.** A glint has a size and a shape of
  its own; an earlier experiment in this project (`experiments/highlight-spread`) declined
  to read two glints as point spreads, rightly. The figures here are statistics over
  hundreds to thousands of tracks, with the smallest taken as the bound.
- **Code read by one reviewer.** Items marked CODE cite lines a review read; I re-read none
  of them. E1 and E2 in particular are derived from logged numbers and code, not from an
  experiment, and their benefit is unproven.
- **Outside sources.** The web-search allowance ran out twice during the literature pass;
  "nothing published" is weak evidence. Many papers were read as abstracts; prices are
  mostly from memory. Each review file says which of its statements are which.
- **Not covered at all:** a second camera body or lens; the phone page served by the Pi;
  print output; colour management beyond what the reviews touch; accessibility; packaging
  and release.
