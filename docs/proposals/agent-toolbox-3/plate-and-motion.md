# Plate and motion: what leaves Strehl

**Status:** Investigation. Nothing here is built into Strehl. Topic 6 of the round
`agent-toolbox-3-design-2026-12-23`. **Date:** 2026-12-23.
**Pictures, films, scripts:** [`experiments/agent-toolbox-3/plate-and-motion/`](../../../experiments/agent-toolbox-3/plate-and-motion/);
[`captions.txt`](../../../experiments/agent-toolbox-3/plate-and-motion/captions.txt) says how each was made.

Labels: MEASURED (a number from a run), VERIFIED (checked a second way), DERIVED (computed from measured
numbers), ARGUED (reasoning only), UNVERIFIED.

## 1. In short

Today one capture leaves Strehl as one picture in one frame. It could leave as a museum sheet, a drawer of
beetles at one scale, or a film. All three turn out to be **the same thing**:

> A sheet is a set of **views**. A view is any program seen through a frame, and it carries its own
> **ruler**. Everything with a size asks the ruler. Any number in the program may be a **track**, a number
> that changes with time. A film is a sheet with a track in it. A still is a film at one moment.

Six things were made from the owner's own stacks. Look at them in this order.

| Look at | What it is |
| --- | --- |
| [`weevil-plate.jpg`](../../../experiments/agent-toolbox-3/plate-and-motion/pictures/weevil-plate.jpg) | A museum sheet, 320 x 420 mm: the weevil ten times life size, its pronotum forty times from a second stack, height lines, a section, and the beetle as large as it is |
| [`weevil-phone.mp4`](../../../experiments/agent-toolbox-3/plate-and-motion/pictures/weevil-phone.mp4) | One film of 24 s: the beetle comes into being, turns, and is entered down to its single scales, with a scale bar that stays true ([stills](../../../experiments/agent-toolbox-3/plate-and-motion/pictures/weevil-stills.jpg)) |
| [`drawer.jpg`](../../../experiments/agent-toolbox-3/plate-and-motion/pictures/drawer.jpg) | Three beetles from three stacks at three magnifications, on one sheet at one true scale |
| [`weevil-paper.jpg`](../../../experiments/agent-toolbox-3/plate-and-motion/pictures/weevil-paper.jpg) | The same sheet on paper instead of black, from a stack that was only ever lit from the front |
| [`turn.mp4`](../../../experiments/agent-toolbox-3/plate-and-motion/pictures/turn.mp4) | The beetle turned 14 degrees each way ([crops](../../../experiments/agent-toolbox-3/plate-and-motion/pictures/turn-crops.png)) |
| [`pull.mp4`](../../../experiments/agent-toolbox-3/plate-and-motion/pictures/pull.mp4) | Focus drawn through the beetle and back; no stack at all, only planes as the camera took them |

## 2. The primitives

Eleven, in the round's vocabulary. The first five carry the topic.

| Name | In, out | What it does to a picture | Needs | Cost | Honesty |
| --- | --- | --- | --- | --- | --- |
| **Ruler** | Stack or slide, to a Fit: um a pixel at a depth, um a plane, each with its error | Nothing by itself. It makes every size on the sheet true, and says how true | Magnification at the focus position; section 5 | instant once fitted | chosen |
| **View** | any program, a frame, a turn, a box on the sheet; to a Field with a Ruler | Shows a part, at a size asked for in words such as "ten times life size" | The program evaluated for a region at a scale | region, under a second | chosen |
| **Track** | a time, to a number (or a point, a colour, a whole program's handle) | Makes any handle move, with an easing, and close in a loop | Nothing. Any number in a program accepts one | as what it moves | as what it moves |
| **Carry** | a Field, a height Field, a Mask, an angle; to a Field | Turns the subject. A near place hides a far one | Heights in um, the matte | 0.3 s a film frame on the processor | moved |
| **Join** | two Stacks or pictures of one subject; to a Fit: where each place of the one lies in the other, and the gain and saturation that match them | Lets one picture continue in another | Features, then a local refinement | seconds, once | moved, tone |
| **Reel** | a Stack, a View; to the placed planes at that view's size | The stack made small enough to play with | Decoder, warp map | 115 s once for 796 RAWs, then in memory | mixed |
| **Fold** | a Reel, a window of planes, a placement for each, a way to choose; to a Field, at any moment while it runs | The stack at film size: running, sheared, or a slab of it | The engine's own fold on a Reel | 26 s for 199 planes at 1080 x 1350, processor | mixed |
| **Matte** | a Stack or picture, some answers; to a Mask: how much of what stands behind is hidden | Lets the ground be something else | Light from behind, for a true one | seconds; a retake for a true one | chosen |
| **Ground** | a colour, a Field, a paper; under a Matte | What stands behind | Matte | instant | added |
| **Mark** | a rule, bar, line, frame, square, word, contour, anchored to a place on the **subject** (x, y, height) | The label stays on its place when the view moves | Fonts, a shaper, outlines | instant | drawn |
| **Sheet** | width and height in mm, views and marks; to pixels at a print density, a PDF, a film | Lays out | Encoders, section 7 | seconds | chosen |

What makes these general rather than a list of effects:

- **A view takes any program**, not a photograph. The height map, a section, one plane, another beetle, the
  difference of two renders: each is a view. The relief and the section on the sheet are two such.
- **A mark is anchored to the subject, not to the page.** The frame on the pronotum was not drawn by eye.
  The inset's four corners were carried through the join. If the inset moves, the frame follows.
- **No size is ever typed in pixels.** An agent writes `times=10`, not a zoom factor. It cannot make a
  small beetle look large by accident, because the sheet asks each ruler.
- **A track goes anywhere a number goes**: focus, angle, zoom, exposure, a mask's edge, a bar's length, the
  mixture of two looks. That is why there is no list of film effects below.

## 3. What the agent types

This is close to what the probes run. The whole sheet is about this long.

```python
beetle  = look(stack("weevil"), "published")
near    = look(stack("weevil-close"), like=beetle)          # its tone matched where the two overlap
there   = join(near, beetle)                                # 9,495 matched points

s = sheet(320, 420, ground=black)
a = s.view(beetle, box=(24, 24, 180, 372), at=body, times=10, up=axis)
b = s.view(near,   box=(220, 70, 80, 80),  at=pronotum, times=40, up=axis)
s.frame(b, on=a, through=there)                             # where the inset stands on the beetle
s.view(contours(height(beetle), every=0.5*mm), box=..., times=3)
s.bar(a, 5*mm); s.bar(b, 0.5*mm)
s.label(a, scutellum, "scutellum")
s.write("weevil.tif", ppi=360); s.write("weevil.pdf")
```

A film is the same text with a track in it:

```python
z = track(0*s, times=1, to=times(27), over=10*s, ease=smooth)   # screen size, whole beetle to single scales
f = sheet(film(1080, 1350, fps=30))
v = f.view(beetle, at=toward(spot, z), times=z).into(near, through=there, when=sharper)
f.bar(v)                                                    # picks its own round length at every moment
f.write("dive.mp4", under=3*MB); f.stills("dive.jpg", 8)
```

## 4. Compositions

**1. "Make me a plate I can hang."** Section 3, first text. *Built.* What goes wrong: labels that cross the
animal, two leaders on one line, a caption that no longer fits. My first layout had the relief run over the
text. An agent sees that only by looking at the sheet, so the sheet needs a cheap small render (30 s here for
the full print, which is too slow; a 1600 px one should be a second, ARGUED).

**2. "Take me into it."** Section 3, second text. *Built; this is the one I know no stacking program can do.*
A film that starts with the whole beetle, 31 mm of view, and ends on 1.1 mm. It crosses from one stack into
another on the way, and the bar goes from 10 mm to 0.2 mm. What goes wrong: a join good to 2.7 px over the
whole pronotum is not good enough where the two pictures cross; you see double scales. Fitted again near the
spot (ECC, affine), the agreement went from 0.827 to 0.973 (MEASURED) and I see no double scales. And the
close stack is sharp on the crown of the pronotum only, so the far stack must stay outside it. A faint soft
band still shows by the pronotum's rear rim for about half a second.

**3. "Turn it, let me see it is a body."**
`film: view(carry(beetle, height, matte, angle=track(sin, 14*deg)))`. *Built.* What goes wrong: the sides of
the body were seen at a grazing angle, so they stretch when turned toward us, and the edge between wing case
and leg wavers. Shine does not slide over the surface as it would on the real beetle. On the weevil's matt
scales the eye accepts it. On the mirror-like green-gold scarab it would look painted on (ARGUED).

**4. "Let it come into being."** `film: view(fold(reel, planes=(26, track(26, 171))))`. *Built.* The legs come
sharp, then the head, then the back rises out of the blur, and what is sharp stays sharp. Every frame is the
true running stack. What goes wrong: nothing much; the last frame is the small stack and not the render, so a
finished piece needs a short fade to the render at the end.

**5. "The same plate on paper, like an old engraving."**
`matte(beetle, answers=[head: beetle, eye stripe: beetle]) over paper`. *Built, and partly wrong.*
Section 6 has the failure.

**6. "All my green ones in one drawer, true to size."**
`for each stack: view(look(stack), times=6)`. *Built with three.* What goes wrong: each ruler has its own
error, so the sizes on this sheet are good to about 6 in 100 (DERIVED). Seventy-five beetles would work the
same way, and would be a poster.

**7. "A card that turns in the hand."** A lenticular print:
`weave([carry(beetle, angle=a) for a in -14..14 step n], pitch=lens.lpi, ppi=printer)`. *Not built.* With 60
lenses an inch at 720 dots an inch there are twelve views, and `carry` makes one in 0.3 s. The weave is an
index into columns (known art). What goes wrong: the true pitch of a sheet has to be measured with a test
print, which is an **Ask** to the owner.

**8. "Morning on the jewel beetle."** `view(master, exposure=track(-8, 0))`: first only the brightest points,
then the body. *Not built.* It is tone only, and it needs an HDR film (section 7) to be worth doing.

## 5. The ruler: how a true scale was found

There is no magnification in any record of these stacks, so today's scale bar cannot be drawn on them. The
scale was recovered from what exists. This chain is a result in itself.

1. **The slide.** One stack is of a printed chart of known reduction. Twelve groups of its bars, across and
   down, agree to 0.24 % (standard deviation). **2.2373 um a pixel at focus position 43383** (MEASURED,
   `slidemeas.py`). The chart's reduction, 55.0, was worked out from the [maker's published line
   counts](https://sites.google.com/view/film4ever/vtt) (DERIVED, 0.3 %).
2. **The join.** The close weevil is 2.9137 times the whole weevil, from 9,495 matched points (MEASURED,
   `regclose.py`).
3. **The lens's end.** The lens and converter stop near 2.8 times life size (its data sheet; 2.72 measured
   earlier on another camera, `docs/captures-needed.md`).
4. Those three allow two laws for magnification against focus position. They give 3.74 and 3.99 um a pixel for
   the whole weevil. I use **3.87, good to about 4 in 100** (DERIVED). The sheet says so in its own text.

**Heights** needed one more step. A sharp surface, seen some planes away, is the same surface blurred by a disc
the size of the lens's opening. Fitting that disc on eight depths of the weevil leaves 1 to 7 % of the detail
unexplained for shifts of 40 to 90 planes, and the disc grows in proportion: 0.228, 0.233 and 0.238 film
pixels a plane at 40, 60 and 90 planes (MEASURED at plane 140, `depthscale.py`). At 120 planes the fit
hits the end of my search and is not to be used; it shows as 16 to 26 % unexplained. The result is **57.5 um a
plane, good to about 10 in 100** (DERIVED; it leans on the nominal f/5.6 and on the ruler above). The weevil's
back then stands about 6 mm above its feet. My rough reckoning before measuring was 17 um, which would have
drawn a beetle as flat as a coin. The section on the sheet is the check that a person can make.

So **two numbers are missing from every capture Strehl makes**, and one frame of a slide at each of five focus
positions would supply both for all captures to come. That is the best **Ask** in this note.

## 6. Matte: the ground that is not black

[`ground-whole.jpg`](../../../experiments/agent-toolbox-3/plate-and-motion/pictures/ground-whole.jpg) shows three
guesses. The light alone (left) keeps every hair, and lets paper through each black part of the beetle. The
depth map's outline (middle) is a cut-out with a black border. The third takes the light at the rim and fills
closed dark places inside. That left two holes in the head, in the gloss between the pale stripes, where up to
63 % of the pixels are exactly 0, just as the ground is (MEASURED, 80 px squares). Two answers mended them.

What is still wrong is in
[`ground-claw`](../../../experiments/agent-toolbox-3/plate-and-motion/pictures/ground-claw-2700-9300.png): the claw
tips are chewed (84 % exactly 0 there), and one hind foot is cut from its leg. **A black beetle on a
black ground does not hold the answer** (ARGUED: two different scenes give the same frames). The world does. One extra frame at each of a few
depths, with a lit sheet behind and the front light off, is a photograph of the matte itself, hairs included.
It needs a lit sheet behind the subject, which the rig does not have (UNVERIFIED that it works).

## 7. Formats

| For | Format | State |
| --- | --- | --- |
| A print shop | TIFF, 16 bit, profile inside, with the real print density | Built. Strehl writes such a TIFF but gives no size in mm (VERIFIED in the qf-plates file: resolution 1 by 1, no unit) |
| A print shop, sharper type | PDF with type and rules as outlines and the picture without loss | Built, hand-written, 43 MB. Opened by a second program: 320.0 x 420.0 mm, 1 picture, 4,533 paths (VERIFIED) |
| A phone | H.264, BT.709, 8 bit | Built. 0.8 to 2.4 MB a film. A frame read back differs from what went in by about 1 code in 95 (MEASURED) |
| A phone with an HDR screen | HEVC or AV1, 10 bit, PQ | Not built. The weevil's glints are what HDR is for, and a film in which they flare as focus passes needs it (ARGUED) |
| A page | animated AVIF; a still first frame | Not built. `avif.rs` sets `still_picture = true` |

The ground stays exact black: 72.22 % of the black sheet is code 0 in all three channels (MEASURED), and films
are dithered only above that.

**Type.** The sheet uses two families under the SIL Open Font License, EB Garamond for names and Barlow
Condensed for facts, so a product could ship them. Strehl's scale bar takes Bahnschrift from Windows
(`scale-bar.rs`), which it could not. Shaping used HarfBuzz (MIT).

## 8. Carry against the sheared stack

There is a known way to look at a stack from the side: move each plane sideways by an amount that grows with
its depth, and stack again. I built both, on the same planes.

- **Sheared stack.** [Crops](../../../experiments/agent-toolbox-3/plate-and-motion/pictures/angle-head-440-190.png)
  at 0, 3.3 and 9.9 degrees. The lens took in light over a cone of 3.3 degrees each side (DERIVED: f/8.6 on
  the beetle's side). At that edge a one-sided glow already stands beside every outline. At three times that,
  the pronotum is streaks. It takes about 20 s a frame (DERIVED from the fold's time).
- **Carry.** 14 degrees, four times past the cone, with edges and hairs intact, 0.3 s a frame. It costs
  honesty: the light is moved, not seen from there.

So the sheared stack is the right word only inside the cone, and there it earns its place for what `carry`
cannot do: places where two surfaces share a pixel. The film of it is not in the pictures: I stopped it
unfinished after 17 minutes on a busy machine. Its two ends are the
[stereo pair](../../../experiments/agent-toolbox-3/plate-and-motion/pictures/pair-crossed.jpg).

## 9. What Strehl has, and what it must expose

Has (read in the code):

- `plate.rs` (`Plate`, `Plate::from_view`, `PlateMap`): one frame over one photograph, at any angle, with black
  past its edge. This is a View without a ruler and without neighbours.
- `plate-outline.rs` (`subject_outline`): the hull and the axis. This is `up=axis`.
- `scale-bar.rs` (`burn_scale_bar`): one bar and its label in a corner, given um a pixel.
- `catalog-subjects.rs` (`ScaleCalibration`): a ruler of one number, for one subject, with no depth, no error.
- `export-pipeline.rs`: develop, size, sharpen, bar, encode, in the right order and in linear light.
- `STREHL_DEPTH_MAP`, `STREHL_WARPMAP`, `--linear-master`: heights, placements and light, as files.

Must expose, most useful first:

1. **`develop(program, frame, size)` into memory**, for any frame at any output size. Every view, inset and
   film frame is this one call. Today it is a file for each, through a program start.
2. **A Reel**: the engine's decoder and placement, binned to a size, kept in memory or in one file. My scratch
   program does it in 63 lines around `strehl_raw::decode_serial`. The engine reads every one of these RAWs
   already on a render and could leave the reel behind for almost nothing (ARGUED).
3. **The fold on a Reel**, with a placement for each plane handed in, and readable while it runs. On the
   device this should be well under a second a frame (ARGUED from 26 s on six processor threads at 1.5 Mpx).
4. **The ruler in the capture's record**: focus position is there already; the lens's law from a slide is not.
5. **A matte from the ground key.** The key already knows which places it set to 0, and by what margin. My
   matte had to guess that back from the picture.
6. **Outlined type and a page writer.** Sheet, views, marks, type, TIFF and PDF are 269 lines in the probe
   (`sheet.py`).

## 10. Known, and new

Searches were short. "New" below means that I know no stacker that does it, not that nobody has.

- **Rocking and stereo from a sheared stack: known.** [Zerene Stacker](https://www.zerenesystems.com/cms/stacker/docs/syntheticstereo)
  does it, documents the angle and warns of transparent edges.
- **Turning a height model with the picture on it: known.** Helicon Focus makes 3D models for its
  [3D Viewer](https://www.heliconsoft.com/focus/help/english/Helicon3DViewer.html). Here it is one word inside a
  program, in true degrees, with hairs kept by the matte.
- **Focal sweeps and refocus: known** from research, for example
  [Dynamic Image Stacks](https://research.nvidia.com/sites/default/files/pubs/2014-06_Dynamic-Image-Stacks/DynamicImageStacks.pdf).
- **Scale bars and sheets with several panels: known** in microscopy, for example
  [OMERO.figure](https://openmicroscopy.org/omero/figure) and
  [QuickFigures](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8577749/). Focus stackers place a bar whose
  length the user works out ([Helicon's forum](https://forum.heliconsoft.com/viewtopic.php?p=3156)).
- **Lenticular weaving: known**, many patents and tools.
- **Depth from the size of a blur disc: known** as depth from defocus. Used here the other way round, with
  depth in planes known and the plane's size asked for.
- **Not known to me in any stacker:** a film that crosses from one stack into a closer one with a live bar; a
  sheet whose insets, frames and bars all come from measured joins and rulers; the running stack as a film; one
  text for sheet and film.

## 11. Honest limits of the pictures

- All of it is one capture session of three beetles. Heights, paper and turning were done on the weevil only.
- The developed files are the owner's published looks, made by candidate 24 (`qf-plates`). A product build
  would give the same beetle on the sheet. The inset would differ a little: its look is one gain and one
  saturation fitted to the whole, not a develop.
- The films use a small fold of my own at film size. Beside the render it looks alike at that size (compared by
  eye and placed to 0.07 px, MEASURED), with slightly deeper blue. The engine's own fold would be better at
  edges.
- "Glitter weevil", "green scarab" and "green-gold scarab" are the project's names. No species is claimed.
- The part names on the sheet were placed by me, not by an entomologist.
- No print has been made. Nothing here says how the sheet looks on paper.

## 12. Hardest unknown, and the first step

**Hardest unknown: the edge.** Everything that puts something new behind, beside or across the beetle (paper,
turning, a card in the hand) stands or falls with one soft mask at hairs and black claws. This stack does not
hold it. Whether a few frames with a lit sheet behind give it, registered to the stack at a hair's width, has
not been tried. It needs the owner's hands once.

**First step, within days.** The drawer. It needs no engine change: a ruler from one short slide capture at
five focus positions, `Sheet`, `View`, `Mark` and `Bar` as a small library over developed files, and the
print TIFF. The owner gets a poster of his own beetles at one true scale, and each new beetle joins it by one
line. The second step is `develop(program, frame, size)` in memory, which turns the same library into films.
