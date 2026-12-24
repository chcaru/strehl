# An agent develops the green scarab from its linear master

Three finished pictures of one stack, made at full size by one agent with its own Python, beside the best
picture that Strehl's own Develop gave from the same master. Nothing here is built into Strehl. No
generative model was used. Numbers are MEASURED on the finished files by `check.py` unless a line says
otherwise. Judgements of looks are ARGUED: they are one agent's eye on the files, and the owner chooses.
Pictures are in `pictures/`, programs in `programs/`. Places are (row, column) of the upright master.

| Picture | Aim | Size | Honesty word |
| --- | --- | --- | --- |
| ![A](pictures/scarab-A-2400.jpg) A | Only the captured light, toned. No place was set by hand. | 6699 x 9146 | mixed, toned |
| ![B](pictures/scarab-B-2400.jpg) B | The showpiece: one lamp over a round back, 24 crumbs covered | 6699 x 9146 | mixed, toned, light added, 0.24 % drawn |
| ![C](pictures/scarab-C-2400.jpg) C | The portrait: head, shield and forelegs at the master's own pixels | 3800 x 2850 | mixed, toned, light added, 0.68 % drawn |
| ![bar](pictures/scarab-bar-2400.jpg) bar | Strehl's Develop, the best of eight recipes tried | 6699 x 9146 | mixed, toned |

Everything starts as *mixed*, because the master is a restored stack. All pictures are turned by exactly 90
degrees and never resampled at full size. The whole-animal frame has one margin of 400 px on all four sides.
The master ends 83 px to the right of a claw, so the last 317 px on the right, and 45 px on the left, are
black that was added.

## The master, and what it depends on

- **The master depends on `STREHL_GLINT_LAYER_RING=layer`, which is off in the installed build today.** The
  render is the `ring-gs` render of the glint-ring lane (182 planes, 9504 x 6336, linear BT.709, SHA-256
  `9df55ba9dc52...`).
- The bar is developed from the same master, so the bar gains from it too.
- `renders-3x.png` and `renders-1to1.png` show the same glints in seven finished renders, each panel named.
- Why this one: today's layer leaves hard black pixels and square ends in the glints; the ring takes them away.
  Ring with rim rule differs from ring alone in 4.02 % of the pixels and adds small blue specks in the gold, so
  the ring alone was taken (`ring-or-both.png`).

## Why the first picture was soft at full size (the order is ARGUED)

1. **Its master.** VERIFIED: it is equal, pixel for pixel, to the render with the glint layer off. Its
   glints look about twice as wide as with the layer on (`renders-3x.png`, panels `bare1` and `off`).
   Nothing in its folder said so.
2. **Its size.** It was made at a third of the master's size. The finest net had gone before any toning.
3. Then a glow, a 75 % smoothing of colour, a dust fill over the pits and a 25 % sharpening (read from its
   program; their single shares were not measured).

**The anchor curve makes no steps at the light it was typed for, and flattens the net when the picture is
made brighter.** The same three crops of the same master went through the nine typed points and through A's
curve (`posterise.py`, `posterise.jpg`). Fine spread of lightness in the brightest gold, in L*, first crop /
second / third:

| Curve | Fine spread | Share of that gold on the flat part of the curve |
| --- | --- | --- |
| anchors, light as typed (median L* 55, 56, 43) | 8.2 / 8.2 / 11.0 | 63 / 62 / 44 % |
| anchors, lifted to A's median (73, 74, 64) | 5.2 / 5.4 / 6.6 | 86 / 87 / 78 % |
| A's smooth curve alone | 4.6 / 4.7 / 5.9 | |
| A: smooth curve, fine relief laid back | 7.2 / 7.3 / 8.3 | |

So any curve that lifts the dark skin flattens the gold. What saves the net is laying the fine relief back in
lightness after the curve. The first program's hand-laid light on the back is not in this test.

## What was done, in order

A new program, not the first agent's. Four ideas came from it: the red channel separates animal and ground,
light is set by lightness and not by exposure, a crumb is found by its paleness, and a smooth surface is
fitted through the depth.

1. `prep.py`: the master upright; a copy at a third for judging tone.
2. `matte.py`: the outline from colour alone. The ground has almost no red. The glow that bright rims throw on the
   ground is peeled off from outside (`outline.jpg`). This replaces every traced outline of the first picture.
3. `light.py`: wide light (90 px) is pressed a little, one curve that always rises gives lightness, and fine relief
   is laid back in the flashes. Colours outside sRGB are eased in, not clipped. Where a pure colour cannot be bright
   enough, it pales, as a flash on metal does.
4. `dust.py`: finds loose crumbs on plain skin and fills them from their surroundings. B and C only.
5. `form.py`: B: light on the back from a fitted surface, and three soft spots. C: one fall of light.
6. `make.py`, then `check.py`, which opens the finished files again.

`bars.py` makes the bar with the command line of candidate 26. **The bar's recipe starts from a copy of the
photograph's saved develop** (Adaptive, exposure +0.5). Changed: exposure +2.3, highlights -80, whites -40,
contrast 15, vibrance 25, Relief 0.6. The lift was chosen so that the bar is not beaten by brightness alone.

## Hands

All of them are in `hands.py`. The tone numbers of each picture are in `finals.py`.

- **A: no place, outline or stroke.** 15 tone numbers, the same everywhere in the picture, and the margin.
  The levels in `matte.py` were also set by eye on this animal until the outline looked right, so it is not
  free of judgement.
- **B:** the outline of the wing cases (22 points); a lamp direction and three numbers for how the back
  takes the light; 0.25 stops for all that is not the back; soft spots on the head (+0.45), shield (+0.2)
  and tail (-0.7); three outlines that keep the crumb finder off the eyes and the fringe; six numbers for
  what a crumb is. The steepness of the back is ASSUMED (48 degrees at the flank).
- **C:** the frame, one fall of light towards the lower edge (-1.7 stops), and the same crumbs.
- **Filled:** 24 crumbs, all found by the program. `filled-mask.png` shows them in red, a little widened.
  The full-size mask is with the full-size files. The fill is a guess of plain skin. The crusts at the
  joints and in the pits were left.

## Numbers

| | bar | A | B | C |
| --- | --- | --- | --- | --- |
| Ground at exactly 0, % | 98.59 | 100 | 100 | 100 |
| Largest ground value in the TIFF, of 255 | 221 | 0 | 0 | 0 |
| Largest ground value in the JPEG | 208 | 8 | 7 | 6 |
| Median lightness of the animal, L* | 20.1 | 38.6 | 33.6 | 39.2 |
| Animal with a channel at 254.5 or more, % | 1.44 | 0 | 0 | 0 |
| Fine relief in the brightest gold, L* | 9.37 | 7.57 | 7.32 | |
| Of that gold, a channel at 254 or more, % | 43.8 | 4.0 | 4.3 | |
| Filled, % of the animal in the frame | 0 | 0 | 0.24 | 0.68 |

How each can be fooled:

- *Ground at 0* is measured outside this program's own outline, so A, B and C pass by construction. It says
  nothing about what the outline wrongly cut. The bar's 1.4 % are the glow beside bright rims and a few hair
  tips. Its largest value is neither: it is a stray speck of the master (see the faults below).
- *Median lightness* rises with any lift, good or bad. *Clipped* counts only the last half step.
- *Relief in the gold* also counts noise, and hard edges at a clipped patch raise it. **The bar has the
  larger number**, with 44 % of that gold clipped in at least one channel. `crops-1.jpg` (row `flash`) and
  `crop-4x.jpg` show what the number hides: flat lemon patches with strong edges in the bar, single grains
  in A and B.

## Against the bar

ARGUED, from the files side by side (`whole.jpg`, the `crops-*.jpg`, `crop-4x.jpg`):

- **A beats it**, mostly at full size: the head and the legs are there, the gold has grains and its orange,
  and the hairs end cleanly on black. Shrunk to a small picture the lead is small, and the bar has the
  deeper shadows.
- **B beats it** as a whole picture too. The back is round and the light has a direction.
- **C has no real rival in the bar**, whose head is nearly dark. It holds best at 100 %.

## What is wrong in them

- All: the bright rim of the wing cases is wider than in the bar and slightly scalloped at 100 %.
- All: a few hair tips and beads that stand free of the animal were cut off; two faint bristles at the left
  eye are gone. The tip of one hind claw ends early. Unsharp orange and olive patches stay beside the first
  joint of the forelegs.
- All: a 2 px mesh and single red or blue pixels show beside the glints at 100 %. They are in the master. The mesh
  was softened in the near dark only.
- All: the pale cores of the blue flashes are slightly blotchy at 100 %.
- A: the light is even, so the back looks flatter than in B. The crumbs are all there.
- B: the right flank is dark; the blue sheen there is mostly lost. That light was not captured.
- B and C: a few fills leave a small dark red speck; one interrupts the pale line behind the head (1647, 3685).
- C: the lower edge cuts the wing cases and both middle legs. The pale points on the head may be dust or its pits.

## Faults in the master

- Two coloured specks of about 3 px lie on the empty ground, at 759, 5203 and 5754, 4704. The bar shows them
  at 221 and 172 of 255. They look like sensor sites that were not mended (UNVERIFIED). A, B and C cut them
  with the ground.
- On the front edge of the head (1285, 2862) a bright crumb has a pure blue lower edge, where green falls
  below zero. All the pictures keep it. A fill named by hand was tried there and taken out again: it left a
  grey patch.
- The mesh and odd pixels beside glints on the shield (from 1330, 3050), and an unsharp red ground stain (7800, 2150).

## Running it on another master

```
set SCARAB_WORK=<a new empty folder>
python prep.py <master.tiff> <depth.tif>
python matte.py
python rim.py                       (from the addendum on; then delete wide-*.npy if the folder is used again)
python dust.py find fill
python outline.py
python bars.py full careful3        (needs the photograph's saved develop as published-recipe.json there)
python make.py A B C bar
python check.py
python mask.py
```

`locked.py` runs the heavy steps under the shared lock; it and the four comparison programs of renders name
folders of this PC. VERIFIED: `prep`, `matte` and `dust` in a second folder on the same master gave equal
arrays (tried just before one last width in `matte.py` was changed). `make.py` took 4.2 GB at most. The
master must have the same placement (9504 x 6336, head to the right). To be looked at again:

| Depends on the master's pixels: look again | Depends on the animal's shape only: stays |
| --- | --- |
| `matte.py`, first line of numbers: ground and glow levels. Look at `outline.jpg`. | `WINGS`, `NO_DUST` |
| `VEIL` and `quiet` in `light.py`: the ground's veil, the 2 px mesh. A haze rule changes both. | `LAMP`, `DOME_*`, `REST`, `SPOTS` |
| `DUST_*`: look at `look/dust.png` for what is taken | `PORTRAIT`, `FALL`, `MARGIN` |
| `ev` and `toe` in `finals.py`, if the dark skin gets darker or lighter | |

The depth fit runs again by itself; half of its cells must stay within a few planes (here 2.1).

## Friction

31 entries. No log was kept while working. The list was put together at the end from the record of the
session, so small troubles are missing and the count is a lower bound. By kind: finding the animal 7, seeing
6, dirt or animal 5, colour and tone 5, provenance 3, own arrays 3, shell 2.

- Finding the animal: glow beside gold rims taken in; blue legs and grey claw tips cut; a scalloped rim; a thin
  line left outside it; a red stain kept; a leg cut in two by the rule made for that stain.
- Seeing: no viewer for a float master, so every look is a script; a third-size view hides the net's flatness;
  no true side by side until it was written; labels kept by hand; specks found only through an odd number.
- Dirt or animal: the finder took 6.9 %, 8.8 %, 1.8 % and at last 0.2 % of the animal; pits shine like crumbs.
- Colour and tone: 11.7 % of the master has a channel below zero; gold went cream, then flat lemon; blue could not
  get bright; an evenly lifted animal looked like paint until the flashes were let go again.
- Provenance: the brief named another animal's folder; a render did not name its switches; seven renders to compare.
- Own arrays and shell: a stale stored field; a frame that moved; constants kept twice; quoting; an overflow.

What would have removed the three worst:

1. **An outline of the animal as a file, with soft hairs, beside the master.**
2. **A viewer that shows a float master and two pictures at one place, one scale, and any lift.**
3. **Crumbs named by the stack**, which knows heights: a crumb stands on the skin, a pit's light lies in it.
   The depth file at 16 px a cell cannot tell them apart.

# Addendum, 2026-12-24: the same program on a better master

The master is now `ring-floor`: the glint layer's ring and the rule of relative evidence with its contrast floor
(`STREHL_GLINT_LAYER_RING=layer STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast`, SHA-256 `1fe001dcd322b175...`).
**These switches are not cleared for use: the rule has not been checked on the processor's fold. The pictures are
for looking, not for the library.** The bar comes from the same new master. Comparisons: `pictures/ring-floor/`.

## What needed a hand again

The first run was the unchanged program, start to end. All steps ran without an error.

- `hands.py` and `finals.py`: **nothing**. No outline, spot, frame or tone number was touched. The depth file is equal
  to the old one, byte for byte.
- **One judgement.** The outline kept a loose piece of the red ground stain (7793, 2116; 761 px) that it had left out
  before. `rim.py` now drops loose pieces that are faint and coloured. It was found by looking at `outline.jpg`.
- **Looked at, nothing done:** the fills. 23 crumbs are the same, two are new, and the one false fill is gone.
- **Handling:** the bar's recipe had to be copied into the new folder; `locked.py` wrote its logs over those of the
  first run; the frame moved by 3 rows and 1 column with the outline, so two finished files do not lie on each other.
  `compare.py` had to be written for that.

## What the new master changes

MEASURED by `compare.py` on the finished files, same program for both: 14.4 % of the animal's pixels in A move by more
than 2 L*, 2.8 % by more than 10. ARGUED from `old-new.jpg` and the places where the two differ most:

- **Better, seen at full size in A, B and the bar: the hind claw** (8604, 2651). Its tip was cut or lay under grey haze.
  It is now whole, dark red and sharp. This was one of the known faults, and the master mended it.
- **Better in all: the seam and the hollows of the gold** (2786, 3073; 5279, 3496). A yellow haze lay over the dark
  seam and between the grains. It is gone, and the seam's edge is clean.
- **Better in B and C: the pale line behind the head** (1647, 3685) is whole, since the false fill is not made.
- **No change seen:** the grain on the crests of the gold, the glints on the shield with their mesh, the dark skin
  of the head. The two specks on the ground have the same values as before.
- **Worse:** nothing found in the four places of A and B that differ most, nor in the four of C.

| | bar old / new | A old / new | B old / new |
| --- | --- | --- | --- |
| Fine relief in the brightest gold, L* | 9.37 / 9.61 | 7.57 / 7.48 | 7.32 / 7.22 |
| Of that gold, a channel at 254 or more, % | 43.8 / 42.1 | 4.0 / 3.9 | 4.3 / 4.2 |
| Median lightness of the animal, L* | 20.1 / 19.1 | 38.6 / 37.7 | 33.6 / 33.0 |

The numbers hardly move, because they are read on the crests, and the change is in the hollows. The lower median fits
less haze in the dark parts; a plain darkening would give the same number. At 2,400 px only the claw is easy to see.

## The rim, mended by the program

`rim.py` is new. The rim's light runs on for about 12 px beyond an 8 px core, and the old outline kept it. The light is
now read inwards from each point of the outline, and where it climbs to a bright rim of the same colour the edge is
set at 16 % of the rim's light and evened along the outline. It names no place. It moved 2,085 of 75,487 outline px,
all but a few on the wing cases, and took off 0.06 % of the animal. The rim is thin and smooth (`rim.jpg`, before and
after on the new master). The first try tore holes in the rim; the second cut bristles until colourless light was
left out. The six numbers at the head of `rim.py` hang on the master.

Still wrong: two faint bristles at the left eye, small dim patches beside the first joint of the forelegs, a dark
ring or red speck in a few fills. The old pictures in this record were not made again with the new rim.

# Addendum 2, 2026-12-24: the captured light, in three steps

The owner chose A's captured light over B's computed lamp, and C's other framing got in the way of comparing. So there
are now three pictures in one frame of 9143 x 6698 px, to flick between: `pictures/captured-light/`.

The master is `ring-floor-hits`: the last one with particle strikes rejected as well (`STREHL_GLINT_LAYER_RING=layer
STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast STREHL_SITE_HITS=reject`, SHA-256 `83008e04edfc50a1...`). **The
switches are not cleared for use; the pictures are for looking.** MEASURED: 524 px differ from the last master by
more than 0.001, 64 px of the animal by more than 5 % of their light. The two specks on the ground are gone.

- **A1**: A as it was, same settings. *Captured* light on all of the animal, *toned*; nothing *drawn*.
- **A2**: A1 cleaned, nothing relit. *Captured* and *toned* the same; *drawn* 0.14 % of the animal (ten crumbs filled,
  `filled-mask.png`). The rim's skirt (0.06 % of the animal) and the red ground stain are cut to black.
- **A3**: A2 with a plain gain, no lamp and no shape from the depth: +0.5 stops on all that is not the wing cases and up
  to +0.5 more in one soft spot on the head, so +1.0 there. *Drawn* 0.14 %, as in A2; the gain is *toning* by hand.

| MEASURED by `sheet-a.py`, median L* | animal | head | wing cases | all but the wing cases |
| --- | --- | --- | --- | --- |
| A1 and A2 | 37.7 | 20.3 | 49.2 | 24.7 |
| A3 | 40.3 | 30.2 | 49.2 | 31.1 |

MEASURED on the finished files: A1 and A2 differ on 1.06 % of the animal, all of it within 40 px of a fill or of the
moved outline. A3's gain fades out inside the edge of the wing cases, mostly in the outer 100 px and not at all beyond
300 px, so two thirds of the back are equal to A2 bit for bit. No channel clips. The ground is 0 in all three, more
than 12 px from the outline. ARGUED from the pictures: A3 is the one to offer. The head no longer sinks into the
ground, the legs read, and the back keeps its light. The flashes there are brighter too, and the dark skin greyer.

**New hands** in `hands.py`: `DUST_LEAVE`, 15 places the finder took for crumbs that look like the animal's own
(lights in pits, a spine, a scar), and `DODGE`, the gain of A3. Another animal needs both named again.

**The fill was written again.** The old one left dark rings and red specks. Each crumb now takes the wide light of its
surroundings and its grain from one clean place beside it, with the grain's colour held back. All ten were looked at
at double size (`fills.jpg`): no dark ring; the fill at 977, 4595 keeps a small dull red mark, and the one at 2030, 1911
is smoother than the skin around it.

**Still wrong:** two faint bristles at the left eye, dim patches at the first joint of the forelegs, crusts at the
joints left as they are, the blue edge of the crumb on the head. A stain by the hind leg shows in A1 only.

To keep the record small, the four finished pictures of the first addendum were taken out of `pictures/ring-floor/`;
commit b204c715c has them. C was made again on this master and is not in the record. The run list above is corrected.

# Closed, 2026-12-24: the owner chose A2, "a2"

- **A2 is** the captured light, toned, with ten crumbs filled (0.14 % of the animal, drawn), the rim's skirt and the red
  ground stain cut to black, and nothing relit.
- **Against A1:** the same tone and light; A1 still has the crumbs, the wide stepped rim and the stain.
- **Against A3:** A3 adds +0.5 stops on all but the wing cases and up to +1.0 on the head. The owner did not take it, though
  this record would have offered it: the dark head is the captured light, and stays.
- **Final files**, 6698 x 9143 px, not in the record: `G:\strehl-work\agent-develop-scarab\hits\out\scarab-A2.jpg` (11 MB,
  SHA-256 `032700b77003f88c...`) and `scarab-A2.tif` (16 bit, 102 MB, `6e610e386a0706b9...`). That is a scratch folder:
  they must be moved before it is cleaned. Small version: `pictures/captured-light/scarab-A2-2400.jpg`.
- **For looking, not for the library.** Its master was made with three switches that are not cleared (named in Addendum 2).
