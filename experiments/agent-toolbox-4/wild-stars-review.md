# Review of "the stack measures its own lens"

Independent review of [wild-stars.md](wild-stars.md) (lane W1, commit 9a1997ab8). Written by a reviewer who
had no part in it. Pass lines were fixed before any result:
[passlines.txt](wild-stars-review/passlines.txt). Programs beside it; everything they printed:
[results.txt](wild-stars-review/results.txt).

## Verdict

The main claim was attacked from the side most likely to break it, and it stood. Then a measure that uses no
glint at all, on two other animals, found the same lean.

| Claim | Verdict | Why, in one line |
| --- | --- | --- |
| 1. Glints give the lens's error with no chart | **holds** | uneven filling, a cut-off lamp, tails and drift give no false coma; an independent measure agrees |
| 2. Ratio 0.61 at f/5.6, 0.95 at f/8, mostly coma | **holds, with wider bars** | say 0.6 to 0.7 at f/5.6, and 0.85 to 0.97 at f/8; the coma is firm, the ratio less so |
| 3. A made lens comes back right | **holds, and now from the finding on** | put in 0.604, found 0.598 to 0.615 |
| 4. Sharpening tightens unseen glints, 43 to 58 %, lean 12 to 0 % | **holds for the lean, not for the gain** | the lean is mended on detail that is no glint; tightness is matched by the flipped lens, and grain rises |
| 5. Not ready: 2.1 % of lit pixels too dark | **holds, and is mild** | 2.1 % in the mean of the colours, but 4.4 % in green, and 5.8 % beside glints |
| 6. The middle pixel is known to 5.1 %, a floor | **holds with a change** | the noise is W1's own model on placed planes, not the engine's on the sensor's values |

**What it means for f/5.6 against f/8.** The physical reason for the owner's f/8 is real. But at the
scarab's distance f/5.6 also holds *less signal* than f/8 at every size of detail measured, so sharpening
can hardly make it win there. At the close-up it might. See the last two sections.

## 1. Uneven filling, the test done first

**Does the model carry the filling?** Yes, one for each glint: five numbers for the log of its light over
the iris (two slopes, three curves; VERIFIED in `lens.py`, `am`). The brief's fear was that it carried none.

**The attack.** 80 glints were made with a PERFECT lens by a program written from the optics up, sharing no
code with W1. They were laid into the scarab's 182 real planes. W1's own `find.py`, `pick.py` and `fit.py`
then ran, unchanged. The key was used only to tell made picks from real ones (`plant.py`, MEASURED).

| Filling of the made glints | Ratio (truth 1.000) | Coma, waves (truth 0) |
| --- | --- | --- |
| even | 1.000 | 0.000 |
| slopes of 0.65 stops, any way (lane W3's size); and twice that | 1.000 | under 0.001 |
| the same, plus 0.65 or 1.3 stops all to ONE side | 1.000 | under 0.001 |
| the lamp's image ends inside the iris: any side, or always one side | 1.000 | under 0.001 |
| patchy light, 0.65 stops | 1.000 | under 0.001 |
| a tail of light to one side of the glint | 1.000 | under 0.001 |
| planes laid down with a steady drift and jitter of 0.07 px | 1.000 | under 0.001 |
| each mirror with its own cubic bend, 0.05 waves SD | 0.992 | 0.010 |

The line for "breaks" was 0.05 waves or a ratio of 0.85. **Nothing came near.** The reason is W1's own:
uneven light swaps sides through focus and coma does not. The lamp-edge and patchy fillings lie outside its
model's shapes, so this is no gift. **Kinder than life:** made glints are explained to 0.95 to 0.999, real
ones to about 0.91.

**What it cannot exclude.** A cubic bend shared by all mirrors is the same thing as coma (DERIVED). Against
it: the patch of a mirror that feeds the lens is a few micrometres wide, so its cubic bend should be some
thousandths of a wave (ARGUED). And section 3 has no mirrors.

**Each real glint by itself:** with the ten errors free for each, all 60 of 60 lean the claimed way; median
coma -0.100, middle half -0.113 to -0.070 (`each.py`, MEASURED). It does not follow the glint's own light (r
= -0.16).

## 2. Known answer, from the finding on

A lens near the claimed one, with other small terms, ratio 0.604. **Found: 0.602 and 0.598; with lamps cut
off at one side, 0.611, 0.609 and 0.615.** Coma -0.103 to -0.106 for -0.105 (MEASURED, `plant.py known
knownedge`). *Share found:* 77 to 80 of 80 among all 854 picks, 36 to 43 among the first 60. They stood on
quiet places, so this is the best case.

**Far starts were a true gap.** From four wrong starts, two groups of the scarab's ten came back to 0.46 to
0.66 in six cases of eight. Two fell to 0.05 and 0.06, with a plainly worse fit (robust loss 8.16 against
7.59; `far.py`, MEASURED). On the butterfly one group fell to **0.22 from W1's ordinary start, and the fit
was hardly worse** (8.88 against 8.85 for the lens with 0.74; `again.py`). So one group of ten can lie
without a sign. Any tool must start from several lenses and refuse when they disagree.

## 3. Another instrument: no glint at all

Two pictures of one scene through two irises share the scene. In their cross spectrum its phase drops out,
and focus and spherical error have none. What is left is the lean of the lenses. Glints were masked, and a
shift taken out, tile by tile. Green straight from the RAWs: no merge, no placement, no W1 fit (`phase.py`,
MEASURED).

| Phase in degrees, f/5.6 against f/8 | 0.11 | 0.15 | 0.19 | 0.23 | 0.27 | 0.32 cycles/px |
| --- | --- | --- | --- | --- | --- | --- |
| **Butterfly, along rows** (1,385 tiles) | 8.1 | 15.9 | 24.5 | 33.1 | 42.9 | 54.5 |
| foretold by the scarab's lens, and the same glass stopped down | 7.1 | 13.1 | 19.8 | 27.1 | 35.7 | 46.9 |
| foretold without coma | 0 | -0.1 | -0.1 | -0.1 | -0.1 | -0.2 |
| across columns | 1.7 | 2.9 | 4.5 | 5.9 | 7.0 | 7.4 |
| **Weevil at the close-up, along rows** (67 tiles) | 14 | 24 | 38 | 51 | 70 | 87 |
| foretold the same way, smaller iris | 13 | 22 | 32 | 44 | 59 | 80 |
| Null: weevil, f/8 against f/8, two rounds | 0.4 | 1.0 | 0.5 | 1.9 | 0.4 | 0.6 |

**Coma without a glint: -0.114 waves (butterfly) and -0.118, -0.123 (weevil, two rounds). W1: -0.105.**
Errors 0.001 and 0.006 from drawing tiles again. Moving f/5.6 two planes off either way keeps the sign
(-0.135). Every line fixed for this test was met. This is the strongest evidence for claim 2, and W1 did not
have it.

**The strength agrees as well.** Signal of f/5.6 over f/8, best plane, butterfly: 0.97, 0.89, 0.85, 0.83,
0.83, 0.87, 0.96 from 0.05 to 0.40 cycles a pixel. W1's lens foretells 0.91, 0.86, 0.83, 0.83, 0.87, 0.98,
1.22; two perfect lenses 1.05 to 2.03 (`truth.py`, corrected by 1 to 5 % for the plane between, `small.py`).
It parts only above 0.30, where f/5.6 has less than the lens promises.

## 4. The other challenges

- **One animal at two apertures** (T4: passes). It existed: the butterfly, f/5.6 and f/8, the same staging,
  equal light. Its glints, picked anew in each stack, give **0.70 to 0.74 at f/5.6** and **0.85 to 0.97 at
  f/8** (four groups of ten each; `fitraw.py`, `again.py`, MEASURED). Coma falls from -0.082 to -0.036; the
  same glass stopped down should leave -0.028. The scarab's lens stopped to f/8 gives 0.947 (DERIVED); W1
  measured 0.950 on the other beetle. So animal and aperture are now parted. But "+/- 0.01" at f/8 is the
  spread within one stack, not the lens's.
- **Two sides of focus** (T3: half passes). W1's lens gives lane W2's table with a miss of 0.048 rms; a
  perfect lens 0.080; the two wings differ from each other by 0.053. Of 22 differences between the sides, 19
  have the right sign, and turned round only 3. The line asked for half the miss; it is 0.6. W1's spherical
  part alone does as well (0.048, 22 of 22), so this checks the spherical error, not the coma
  (`twosides.py`, MEASURED). Both stacks: f/5.6 by EXIF.
- **Where in the frame** (T5: "a part off axis"). Scarab, four corners, 14 glints each from raw greens: coma
  on rows -0.095, -0.097, -0.111, -0.113; ratio 0.67, 0.65, 0.59, 0.57. Butterfly by phase, top, middle,
  bottom: -0.108, -0.115, -0.116. **Steady in size and direction over the frame.** A smaller part changes
  sides, left to right: +0.007 to -0.034 on columns in the scarab. That looks like the design's own. It does
  not follow the lamp: phase knows no lamp, and three animals agree. Which element is off, or whether it is
  the converter, is UNVERIFIED.
- **Colour** (T8: half passes). W1 fitted the placed planes, where each site has all three colours measured
  by the four shots; no demosaic lies between. At f/5.6 coma is 61, 56, 49 nm in red, green, blue, within 15
  %. But the blue ratio in W1's log (0.67 in the middle) is reckoned at green's wavelength; at its own it is
  0.59. The three are then 0.62, 0.61, 0.59. Blue's fitted iris is 0.89 of green's where 1.15 is due, so the
  model is wrong there (`small.py`, MEASURED).

## 5. The gain, on detail that is no glint

**First, W1's held-out figures** come back to the last digit (`heldagain.py`, VERIFIED).

**The lens is right for ordinary detail too.** One plane of the butterfly at f/5.6 was sharpened with the
*scarab's* lens and held against the same scales taken at f/8, another capture with its own noise. Glints
masked, 1,385 tiles (`truth.py`, MEASURED). Likeness (1 is the same):

| Cycles a pixel | 0.10-0.15 | 0.15-0.20 | 0.20-0.25 | 0.25-0.30 | 0.30-0.35 | 0.35-0.40 |
| --- | --- | --- | --- | --- | --- | --- |
| as taken | 0.95 | 0.89 | 0.81 | 0.71 | 0.59 | 0.47 |
| round lens | 0.95 | 0.88 | 0.77 | 0.65 | 0.54 | 0.46 |
| **measured lens** | 0.95 | **0.91** | **0.85** | **0.80** | **0.73** | **0.67** |
| flipped lens | 0.95 | 0.85 | 0.66 | 0.44 | 0.27 | 0.18 |

Above 0.15 the measured lens beats the flipped one in 96 to 98 % of tiles. This is a better witness than
glints. It is fooled by an f/8 lens that leans; f/8's small lean was taken out with the same lens. It says
nothing of strength or of pits.

**But the finished window is not shown to be better than today's** (T7: fails its line). Almost no skin in
the scarab's window is free of glints: 342 tiles of 32 px, 2 % of it. Flat skin first, then texture, at 0.2
to 0.3 cycles a pixel, over the plain merge (`gain.py`, MEASURED):

| | Grain, green | Detail, green | Detail over grain: green, mean of colours |
| --- | --- | --- | --- |
| engine today | 0.65 | 0.96 | 1.47, 1.47 |
| round lens | 1.06 | 1.52 | 1.44, 1.43 |
| measured lens | **1.39** | 2.18 | 1.56, 1.58 |
| flipped lens | 1.36 | 2.17 | 1.59, 1.52 |

W1 says flat grain is 1.09 and the engine's 1.28. On flat *skin* it is 1.37 against 0.92 (mean of colours).
At equal grain the gain over today is 6 to 7 %, from 34 flat tiles: not established. In red the engine is
well ahead (2.6 against 1.6). The flipped lens scores the same, so such a score cannot see the lens at all:
it is fooled by any amplifier. **Black pits:** 5.8 % of lit pixels near glints and 0.7 % away from them; the
engine 1.0 and 0.0 (green).

## 6. The error bars

- **Not quite "the engine's one noise model".** `noise.py` draws it itself: 0.366 DN an electron and 1.6
  electrons, laid on the *placed* planes with a cubic's grain (VERIFIED by reading). The engine's profile
  for this camera is about 0.40 with 1.33 DN. So the drawn variance is some 10 % low (DERIVED), inside the
  20 % that W1 states.
- **Eight draws** give a single pixel's spread to about 27 % (DERIVED). W1 says "8 draws, evened over 1.5
  px" but gives no figure. After the evening it is about 7 %, from two sets of four (`bars.py`, MEASURED).
- **5.1 %** comes back as 5.2 %; one in ten is worse than 10 % (MEASURED). Over 40 DN: 3.2 %.
- The noise is added to planes that already have theirs. The merge chooses, so that is not quite the same
  error (ARGUED). "A floor" is the right word.

## What could not be judged

- The ratio itself without a glint: the phase sees the coma only, and strength sees both lenses at once.
- Which part of the lens or converter leans, and whether it stays when the converter is remounted.
- The engine's own cutoff as a check: for the scarab it ran to its limit (0.900) and a stored 0.768 was
  borrowed. W1's iris is 0.77. That agreement proves little.
- A razor's edge: the kept one is serrated and was refused by its own record. No finished picture was
  rendered.

## The question behind it, and the one capture

*Would f/5.6, restored with the measured lens, beat f/8 as merged today?* Claims 1 and 2 must hold (they
do), and claim 4 in its form for ordinary detail (it does, for direction). A third thing must hold that W1
does not name: **f/5.6 must hold more signal than f/8.** Sharpening cannot make signal.

- **At the scarab's distance it does not:** 0.83 to 0.97 of f/8's at every size to 0.40 cycles a pixel, at
  equal light. The best to hope for is a draw, at half the shutter time (DERIVED, one animal). No capture
  needed.
- **At the close-up it does, in the finest detail:** 1.06 times f/8's at 0.25 to 0.30 and 1.47 times at 0.30
  to 0.35 ([aperture-closeup.md](../quality-fixes-2026-12-18/aperture-closeup.md), read, not re-measured).

**The capture:** one matte animal with some glints, at the close-up, untouched between runs. Four full
four-shot stacks in the order **f/8, f/5.6, f/5.6, f/8**, equal light in the RAW (f/5.6 needs about 9 % more
than its name says), the same planes 15 units apart. Merge all four. Restore f/5.6 with the lens measured
from its own glints and checked by phase; f/8 as today, and also with its own lens. The two repeats of each
aperture give signal and noise of the *finished* pictures, with no model and no glint. **f/5.6 wins if** its
signal over noise is 1.1 times f/8's or more from 0.25 to 0.35 cycles a pixel, and no less than 0.97 below,
and if the pits are gone when the owner compares crops blind. Before that: a restoration that makes no pits.
