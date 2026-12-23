# qf-plate: a plate in Develop (crop and straighten grown up)

Lane `impl/qf-plate`, based on main 33fcbfb4c (candidate 24 merged); ledger row
`quality-fixes-qf-plate-2026-12-23`. The design, written before the code, is
[qf-plate/design.md](qf-plate/design.md). The question came from the six trial plates of the same day:
an insect upright, centred, on black, could not be made in Strehl without a step outside it.

## In short

- **An insect can be made upright, centred and on black inside Develop**, with one click on the end that
  is the head. Done on the three trial photographs; pictures of the weevil:
  [before](qf-plate/shots/weevil-open.png),
  [after the click](qf-plate/shots/weevil-head.png),
  [in Export](qf-plate/shots/weevil-export.png); and of the green scarab, about a quarter turn:
  [after the click](qf-plate/shots/green-head.png). The byte checks below use the trial's own angles and
  frames, given as numbers, so that the two can be compared.
- **The plates are the trial's.** At the trial's own geometry the framing agrees within 0.0001 px on all
  three (MEASURED).
- **A photograph that does not use it is unchanged.** All three published photographs, HDR and Web, are
  the same whole files as candidate 24's (MEASURED).
- **The desktop and the command line write the same bytes** for all three plates, HDR and Web
  (MEASURED).
- **The added black does not change the animal** where the photograph's edge is upright in the frame: 0
  pixels differ. A tilted edge is an exception of one pixel, with its number below; it is not mended.
- **Turning is about as smooth as before**, with the photograph now moving instead of the frame. One pause
  of about 50 ms in the first gesture after opening comes in both builds; on one photograph it came more
  often with the new one. See [Smoothness](#smoothness).

## What the tool does

It is the same tool on the same key (C), not a second one.

- **Turns.** Left, right and half turns copy pixels and lose nothing. Any angle can be typed; beyond 45
  degrees it becomes quarter turns and a small angle. A small angle uses the export's present kernel
  once.
- **A frame past the photograph.** The added area is exact zero where the ground key's black is exact
  zero, so the two stay equal at any exposure. Ground not keyed: the frame extends all the same, the
  added area is black, and the tool says that the edge may show and offers to measure the ground
  ([picture](qf-plate/shots/weevil-unkeyed.png)). Nothing is blocked.
- **Shapes and numbers.** 2:3, 4:5, 1:1, the photograph's own shape or free, upright or wide; typed
  sides and centre. A frame is limited to four times the photograph's area.
- **One choice for the head.** The outline comes from the photograph's own ground key, or from the
  capture's saved outline; there is no second detector. Its long axis is drawn with a square at each
  end. The tool never says which end is the head. Clicking an end turns it up and places the frame so
  that the outline with legs and antennae fills 84 % of it in the tighter direction. That one number and
  the shape are kept for the next photograph. Everything suggested can be dragged or typed over.
- **By hand.** With the suggestions switched off, or without any outline, all the rest works.
- **The command line** reads the same file (`develop --side-files`); the agent has `set_plate` and
  `place_plate`.

Choices of this lane: a frame that sits where the outline and the margin put it follows a turn or a
change of shape; one moved by hand does not. A frame inside a photograph whose ground is not keyed is
made smaller when it turns, as before; with a keyed ground it keeps its size and takes black. Split is
not drawn while the tool is out.

## Changed on purpose: the frame stands, the photograph turns

Until now the frame turned over a still photograph. Now the frame stays upright and the photograph turns
beneath it.

- **Why:** the finished picture is what is judged. A frame that lies on its side, or at 60 degrees,
  cannot be judged for balance, and an upright plate is exactly that case.
- **What else changes with it:** the straighten number is now the picture's turn, clockwise. The same
  saved crop that showed -20.0 shows 20.0. The saved file is unchanged.
- **The pair:** [today](qf-plate/shots/pair-today.png) and [now](qf-plate/shots/pair-new.png), the same
  photograph, crop and angle. The first is main's own code with one line changed so that the tool is
  open at the start.
- There is no setting to switch it back.

## The added black must not change the animal

The question: the same photograph at the same place in the frame, once with the frame ending at the
photograph's edge and once extended by a wide black margin. Are the photograph's pixels identical?

**At first they were not.** The output sharpening and the resize read across the edge and took the black
in (made failure, kept as the test's control: the first pixel was 18,662 instead of 22,637 of 65,535).
Both now end at the photograph's edge, as they do for a frame that ends there.

**Edge upright in the frame: 0 pixels differ (MEASURED).** Two cases, each plain, sharpened, and reduced
to a third and sharpened, 16-bit:

- the green scarab, whole photograph with a quarter turn, with and without 600 and 900 px of black on
  each side. Weak evidence alone, because its ground is already black at the edge;
- the weevil's photograph cut through its body, so that animal lies along the whole edge (median code
  30,090 of 65,535 in the edge column), ending there or extended by 1,200 px.

**The exception: a tilted edge.** With a small angle the photograph's edge runs across the pixel grid.
No frame can end there, and the resize and the sharpening do see the black. To give it a number the cut
weevil was turned 20 degrees and compared with the uncut photograph in the same frame, which is the
truth. Difference in codes of 65,535 (MEASURED, median and 99 %):

| Distance from the edge | tilted, plain | tilted, sharpened | upright edge, sharpened |
| --- | --- | --- | --- |
| 0.5 to 1.5 px | 83, 822 | **632, 4,932** | 0, 1,071 |
| 1.5 to 2.5 px | 0, 519 | 0, 573 | 0, 552 |
| 2.5 to 4 px | 0, 530 | 0, 530 | 0, 552 |

So the exception is the first pixel: about 1 % of full scale at the median and 7.5 % at worst places.
From 1.5 px inwards a tilted edge is no different from an upright one. (The values further in are not
the edge: the cut photograph differs from the uncut one by as much everywhere.) Reduced to a third, the
first pixel is off by 783 at the median against 406 for an upright edge, and at most 122 codes of light
reach past the first pixel into the black. Native crops, 384 px: [added
black](qf-plate/crops/tilted-edge-cut.png), [the truth](qf-plate/crops/tilted-edge-uncut.png). I see a
clean cut and no rim (ARGUED, one viewer).

It needs lit animal at the photograph's own edge to matter. The three plates have 0, 0 and 149 lit
pixels within 8 px of it (green-gold, weevil, green scarab; MEASURED).

## An older Strehl and the plate's file

The plate is in its own file, `<name>.strehl-plate.json`. The edits file stays the bytes an older build
writes, because an older build refuses a file with a field it does not know. A frame that today's crop
can hold is still saved as that crop.

**Tested with candidate 24, the installed build's own files** (the package copy, a scratch copy of the
green-gold scarab's folder; MEASURED):

1. This build saved a plate. The edits file stayed byte for byte the published one.
2. Candidate 24 opened the photograph without an error or a notice and showed it whole and unturned. Its
   exposure was changed and it saved. **The plate's file was not touched** (same SHA-256): not lost, not
   rewritten.
3. This build opened it again: the plate is there, and so is the new exposure.

If the older build also adds a crop, this build shows the plate, says that a crop is there too, and
Reset brings that crop back (test). An older command line, given the edits file, renders the whole
photograph and does not mention the plate; this one stops and names the file unless told to read or
leave it. A saved version, a recovery record and a queued stack carry the plate; a queued stack still
loses Relief, an older gap that this lane did not touch. The margin and the shape live in `studio.json`;
an older build drops them when it saves that file, and they go back to 84 % and 2:3.

## Proofs

Command line `10f103e14943c1a9`, desktop `347843bb1f11bf38` (first 16 of the SHA-256), built from
156285ce5; candidate 24's from its package. All MEASURED; every number is in
[qf-plate/results.json](qf-plate/results.json).

**No plate.** Published edits, the owner's HDR and Web presets, this build against candidate 24: six
whole files equal, two for each photograph.

**Plates.** The trial's geometry given by `set_plate`, the published develop, HDR and Web from the
desktop and from the command line: six pairs of whole files equal. Then the 16-bit file against the
trial's plain plate:

| | Shift, largest of 24 tiles | Lit pixels identical | 99 % within, codes | Largest |
| --- | --- | --- | --- | --- |
| Green-gold scarab | 0.0001 px | 61.0 % | 47 | 1,256 |
| Glitter weevil | 0.0000 px | 72.9 % | 129 | 1,606 |
| Green scarab | 0.0000 px | 64.9 % | 151 | 1,077 |

The rest differ by a little because the trial stored its frame in single precision on a larger canvas,
which moves a sample by up to about 0.001 px, and laid the Adaptive field out on that canvas (DERIVED;
not separated).

**The suggestion against the trial's hand-made choice.**

| | Turn suggested, trial | Frame suggested | Trial |
| --- | --- | --- | --- |
| Green-gold scarab | -0.5, -0.7 | 6734 x 10101 | 6762 x 10143 |
| Glitter weevil | -60.6, -61.7 | 7314 x 10971 | 7302 x 10953 |
| Green scarab | -88.8, -89.0 | 7010 x 10515 | 7020 x 10530 |

## Smoothness

Same input script, main's code (tool open at the start) against this build, two photographs, four counted
launches of each build on each, order today, new, new, today, twice. Idle PC, checked before and after;
processor load before each launch 0.2 to 4.8 %, graphics device 0 to 1 %. Offscreen at 1680 x 1050, paced
at 60 frames a second. All sixteen counted launches are valid (MEASURED).

Time from the pointer's movement to the finished frame, ms; median of four launches:

| | Weevil, today | Weevil, new | Green-gold, today | Green-gold, new |
| --- | --- | --- | --- | --- |
| Slider turn, median | 13.6 | 13.8 | 13.6 | 13.7 |
| Slider turn, 99 % | 19.3 | 18.0 | 21.7 | 18.3 |
| Slider turn, worst of all four | 45.4 | 22.8 | 50.9 | **59.5** |
| Turn by hand, median | 13.6 | 13.8 | 13.6 | 14.0 |
| Turn by hand, worst | 18.4 | 18.4 | 18.1 | 18.4 |
| Moving the frame, median | 13.8 | 13.7 | 13.7 | 13.6 |
| Moving the frame, worst | 18.3 | 18.7 | 18.0 | 18.1 |
| Zoom, median | 9.0 | 9.0 | 8.9 | 8.5 |
| Zoom, worst | 16.4 | 16.6 | 16.6 | 17.0 |

`check-smoothness.py compare` finds no regression in any of the eight pairs (its limit is 10 % and 1 ms at
95 and 99 %; it does not look at the single worst frame).

**Worse than today, said plainly:**

- **One late frame in the slider turn on the green-gold scarab: 51 to 60 ms in all four launches**, against
  two of four before (51 ms each; the other two 22 ms). On the weevil it is the other way round: 44 to 45
  ms in all four before, none now. It comes once in a launch, 0.2 or 1.3 s into the first gesture, never
  later. The time does not go into drawing: in every one of the new build's cases that frame's own work is
  1.2 ms and the pause lies between two frames, with no large upload. What holds the loop there is not
  separated (UNVERIFIED). It is not mended.
- **A frame costs about 0.1 ms more** (median 1.2 against 1.1 ms while turning), and the slowest 1 % of the
  zoom's frames 2.0 against 1.3 ms, spread over layout, painting and the device. A frame has 16.7 ms.

**Not covered:** a real window with its display, and full-resolution detail that arrives after a gesture.
Numbers of every launch: [qf-plate/smoothness.json](qf-plate/smoothness.json).

## Tests

On 156285ce5 (MEASURED):

- strehl-ui: 2,079 passed, 0 failed, 66 ignored. One of the ignored ones needs a graphics device and was
  run by itself: a turned photograph paints the same pixels in their new places. It passed.
- strehl-edit: every test passed. The added black, the lossless turns, the plate's file and its refusals
  are here.
- strehl-cli: 754 passed, 13 failed, 37 ignored. The 13 are the ones that fail on candidate 24's head as
  well.
- `scripts/test-check-smoothness.py` passed. Clippy with warnings as errors is clean for strehl-edit and
  strehl-ui; for strehl-cli it stops only in files that this lane did not change.
- **Not run:** `byte-freeze`. It pins stacking renders, and no stacking code was changed.

## After the review

The independent review found the tool fit to join, and fit to install after one change. Made on
0416ea375:

- **A word of doubt.** When the outline reaches the photograph's edge (within 6 px on a full-size
  photograph), or is under 2 % of the picture, the panel says so in orange above the choice of the head:
  "Do not trust this suggestion yet: ...", with the reason. Nothing is taken away; every control still
  works. Seen on the review's two photographs, [the jewel beetle](qf-plate/shots/doubt-beetle.png) and
  [the dragonfly's wings](qf-plate/shots/doubt-wings.png). The good
  [green-gold scarab](qf-plate/shots/doubt-none-green-gold.png) shows no such line (VERIFIED, one
  screenshot each). The path at the top of the beetle's screenshot says "dragonfly" because the
  check borrows that stack's record.
- **A word when a crop goes.** If a new frame removes the crop that an older build left beside the plate,
  the tool says that it was removed and that undo brings it back. After the undo it says that the crop is
  there again.
- **Six tests, one for each break the review asked about.** Each fails on the review's own break and
  passes on the head (MEASURED): the angle of a straightened crop as saved, the direction of the slider,
  the fade across a tilted edge, and the plate in a saved version, in an archive and in a new stack. The
  tests of the new words also fail when the words are taken out.

On the head (MEASURED): strehl-edit, every test passed; strehl-ui, 2,086 passed,
0 failed, 66 ignored. Without a plate the green-gold scarab,
HDR and Web, is again the same whole files as candidate 24's (command line `ae432e0c7060a6bb`).
The example `lightwarn-read` of strehl-cli does not compile on this base. That is not from this lane, and
it was left alone.

Not done: the review notes that the capture's own outline would be a better source where the key's is
doubtful. Today the key's still wins.

## Limits

- **The word of doubt is a rule of two numbers.** An outline that is wrong but clear of the edge and large
  enough still gets no such word.
- **The suggested axis is a start, not a verdict.** On the weevil it is 1.1 degrees from the trial's
  angle, and the seam between the wing cases asks for a little more still. Type the angle over it.
- In all three photographs the first end happened to be the head. That is chance; the tool says nothing.
- The tilted edge, above.
- Two facts of the file, not of the picture, can differ with a black margin: the average light level
  written into an HDR file, and lossy coding near the edge.
- Today's tool dims the picture along a line that does not follow its own turned frame (seen in the
  pair). The new drawing replaces that code.
- Move and the tools that work on the photograph itself show it whole and unturned; Export shows the
  plate.

## Later, not built

Turning a finished picture costs about 20 % of the contrast in the finest detail (2 to 2.8 px), 7 % at
2.8 to 4 px and nothing above (MEASURED by the trial). A quarter turn costs nothing. Turning inside the
render would remove the loss; what it would take and what it is worth is in the design note.

## To repeat

The breaks: `breaks.py`; the words on real photographs: `after.py`. Scripts in
[qf-plate/scripts/](qf-plate/scripts/), run on scratch copies with a dead-end capture
setting: `run.py same`, `place`, `plates`, `edge` and `old`; `against.py` for the trial; `tilt.py` for
the lit and the tilted edge; `shots.py` for the pictures. They import the lane's lock helper, which is
not kept here, and the paths of the library and the published files are blanked.
Smoothness: `smooth.py` and `smooth-sum.py`, with `turn-script.json`; only on an idle PC.
