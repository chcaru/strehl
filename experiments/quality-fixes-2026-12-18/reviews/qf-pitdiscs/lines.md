# The reviewer's pass lines, fixed before any cured picture was opened

Known when this was written: the lane's three blind sheets and their key, its sections 1 to 5, its
scripts and today's merge. Not opened: its section 6 and later, its cured crops, `far.png`, its kept
cured arrays. The lines below are not bent afterwards. What is found out later is written as a finding.

"Sharp plane" of a block: the plane with most weight at the 32 px size under the haze rule, kept only
where a second pick agrees within 5 planes (the pair of neighbours with most common grain over their
own light, among planes whose light is at most 1.5 times the least). The share that agrees is told.
"Light" is green, DN over black. "Fine detail" is a blur of 0.8 px less a blur of 3 px.

## B. The cause

- **B1, count.** Blocks of 24 px, lit, at least 300 px off the window's cut edge, with grain in the
  sharp plane. *Flat*: strength under 0.5 or alike under 0.5 against the sharp plane, and the lower
  clamp wrote over half of it. From the cause alone the predictor is G: the greatest light of any plane
  more than 8 planes off the sharp one, over the sharp plane's light. HOLDS if 70 % of the flat blocks
  have G of 2 or more, the flat share at G over 3 is 5 times that at G under 1.5, and the area under
  the ROC curve is 0.8 or more. Fails on: the same G with the blocks shuffled.
- **B2, by the engine's own fold of edited windows.** (a) The planes that hold the rim are taken out:
  both pits must then pass the lane's texture measure (0.5, 0.5); with as many other planes taken out
  they must still fail. (b) A made glint with its light cone is put beside a textured floor that has no
  disc: a disc must come. The same light spread without a rim must not make one.
- **B3, the split by size.** The engine's own winners at 2, 4 and 8 px: over half the first pit's disc
  more than 8 planes from the sharp plane; at 16 px and up over half within 5. And the sum built from
  the engine's winners with another pyramid (OpenCV's) falls below zero at both discs.

## C. The replay

Today's merge, replay against the engine's fold of the same window: 99 % of the values within 0.5 DN,
no value off by over 5 % of its light and 1 DN in the two discs or in the ten calm cells, and every
texture figure within 0.02. Fails on: the replay with the averaging gate left out.

## D. Noise and seam

- **N1, from the weights.** Weights held fixed; noise of the window's own variance is drawn into every
  plane and carried through both merges before the last clamp. In the lit skin where cure 2 acts
  (mask over 0.5): median of cure over today 1.15 or less, and at most 5 % of the pixels noisier than
  the one sharp plane is there. The same in 40 calm cells by lot: median 1.15, none over 1.5.
  Fails on: a cure whose two finest sizes are multiplied by 1.5.
- **N2, between separate exposures.** The window's even planes and its odd planes are merged apart,
  each with its own weights: neighbouring planes are separate exposures of nearly one focus. Noise is
  the spread of half the difference. In the ten cells of the lane and 40 more: median of cure over
  today 1.15 or less, none over 1.5. Beside it the part common to both halves is told: what is common
  is scene. Fails on: noise of half a plane's strength added to each cured half.
- **Seam.** Along the half value of the mask in arcs of 16 px: the median of the 3 px inside less the
  median of the 3 px outside, less the same in the reference (the sharp plane at the two pits, cure 3
  elsewhere), over the arc's light. An arc with light over 3 times its median within 6 px is dropped,
  whichever picture has it, and the number dropped is told. PASS: median over arcs within 5 %, and the
  90 % point within 15 % or within 1.25 times that of the same contour moved 8 px in and out,
  whichever is more. At each pit, and over 1,000 arcs by lot. Fails on: 8 % of light added inside the
  mask with a hard edge.

## E. Cure 2 unchanged, and its numbers

- The beetle again: the lane's figures within 0.02 (texture), 0.01 DN (ground), 0.02 % (foreign light).
- Texture at all flat blocks of B1: both 0.5 or more in two thirds of them. Of the blocks that today
  pass, at most 1 % may fall under 0.5.
- The scarab: ground within 0.1 DN in every ring; foreign light not over today's; N1 and N2 as above;
  cells of 48 px whose kept grain falls by over 0.1 at most one fifth of those where it rises.
- The placebo (24 planes on) fails texture.
- One step of each number up and down: a plateau if both pits still pass texture and no line of ground,
  foreign light or noise changes its verdict. A peak otherwise, and which number makes it is told.

## F. Where it must fail

Thin near things: bright ridges at most 6 px wide whose own sharp plane is 8 or more planes from the
one that the 32 px size names there. Forty by lot in each window, and the worst by hunting. Measured:
height over the surround, against today and against the thing's own sharp plane. PASS: at most 10 % lose
over a tenth of today's height, and none falls under half of today's where the sharp plane has it.
Fails on: the placebo.

## G. My own blind sheet

Twelve places by lot. PASS: cure 2 is judged worse at most once.

## I. The verdict

A prototype is worth it if B2 (a), texture, N1, N2 and the seam pass on the beetle and ground, foreign
light and noise pass on the scarab. A failure at F does not refuse it: it becomes the first line that
the prototype is judged by, with its places named.
