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
- `renders-3x.png` shows the same glints in seven finished renders, each panel named; `renders-1to1.png`
  shows them at the master's own pixels. `ring-or-both.png` compares today's render, the ring alone, and the
  ring with the rim rule.
- Why this one: with the glint layer off the glints are about twice as wide and carry rings and dark pixels.
  Today's layer makes them small but leaves hard black pixels and square ends. The ring takes those away.
  The ring with the rim rule differs from the ring alone in 4.02 % of the pixels and adds small blue specks
  in the gold, so the ring alone was taken.

## Why the first picture was soft at full size

1. **Its master.** VERIFIED: it is equal, pixel for pixel, to the render with the glint layer off. Its
   glints look about twice as wide as with the layer on (`renders-3x.png`, panels `bare1` and `off`).
   Nothing in its folder said so.
2. **Its size.** It was made at a third of the master's size. The finest net had gone before any toning.
3. Then a glow, a 75 % smoothing of colour, a dust fill over the pits and a 25 % sharpening (read from its
   program; their single shares were not measured).

That order is ARGUED.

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

So any curve that lifts the dark skin flattens the gold. What saves the net is laying the fine relief back
in lightness after the curve. The typed light in this test leaves out the first program's hand-laid light on
the back, so its real picture stood somewhere between the first two rows.

## What was done, in order

A new program, not the first agent's. Four ideas came from it: the red channel separates animal and ground,
light is set by lightness and not by exposure, a crumb is found by its paleness, and a smooth surface is
fitted through the depth.

1. `prep.py`: the master upright, as float32; a copy at a third for judging tone.
2. `matte.py`: the outline from colour alone. The ground has almost no red. Bright rims throw a glow on the
   ground; it is peeled off from outside. `outline.jpg` shows the line over the master six stops up. This
   replaces every traced outline of the first picture.
3. `light.py`: light is parted into wide (90 px), middle (10 px) and fine. Wide light is pressed a little,
   one curve that always rises gives lightness, and fine relief is laid back in the flashes. Colours outside
   sRGB are eased in by distance, not clipped. Where a pure colour cannot be bright enough, it pales, as a
   flash on metal does.
4. `dust.py`: finds loose crumbs on plain skin and fills them from their surroundings. B and C only.
5. `form.py`: light on the back from a fitted surface, and three soft spots. B only. C has one fall of light
   instead.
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
- *Median lightness* rises with any lift, and says nothing about whether the lift is good.
- *Clipped* counts only the last half step. A flat patch at 250 would pass, so the spread below stands
  beside it.
- *Relief in the gold* also counts noise, and hard edges at a clipped patch raise it. **The bar has the
  larger number**, with 44 % of that gold clipped in at least one channel. `crops-1.jpg` (row `flash`) and
  `crop-4x.jpg` show what the number hides: flat lemon patches with strong edges in the bar, single grains
  in A and B.

## Against the bar

ARGUED, from the files side by side (`whole.jpg`, `crops-1.jpg`, `crops-2.jpg`, `crops-c.jpg`,
`crop-4x.jpg`):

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
- All: a 2 px mesh shows beside the glints in dark skin at 100 %. It is in the master. It was softened in
  the near dark only.
- All: glints on the shield carry single red or blue pixels at 100 %, from the master.
- All: the pale cores of the blue flashes are slightly blotchy at 100 %.
- A: the light is even, so the back looks flatter than in B. The crumbs are all there.
- B: the right flank is dark; the blue sheen there is mostly lost. That light was not captured.
- B and C: two or three fills leave a small dark red speck, and one takes a piece out of the pale line
  between head and shield (1994, 3640). They show at 100 % when looked for.
- C: the lower edge cuts the wing cases and both middle legs. Many small pale points on the head look like
  dust and may be the light in its pits; they were left.

## Faults in the master

- Two coloured specks of about 3 px lie on the empty ground, at 759, 5203 and 5754, 4704. The bar shows them
  at 221 and 172 of 255. They look like sensor sites that were not mended (UNVERIFIED). A, B and C cut them
  with the ground.
- On the front edge of the head (1285, 2862) a bright crumb has a pure blue lower edge, where green falls
  below zero. All the pictures keep it. A fill named by hand was tried there and taken out again: it left a
  grey patch.
- Glints on the shield have a 2 px mesh and pixels of a foreign colour beside them (from 1330, 3050 on).
- An unsharp red stain lies on the ground near 7800, 2150.

## Running it on another master

```
set SCARAB_WORK=<a new empty folder>
python prep.py <master.tiff> <depth.tif>
python matte.py                     (then delete wide-*.npy if the folder is used again)
python outline.py
python dust.py find fill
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

The fit through the depth file runs again by itself; half of its cells must stay within a few planes (here
2.1).

## Friction

31 entries. No log was kept while working. The list was put together at the end from the record of the
session, so small troubles are missing and the count is a lower bound. By kind: finding the animal 7, seeing
6, dirt or animal 5, colour and tone 5, provenance 3, own arrays 3, shell 2.

- Finding the animal: glow beside gold rims taken in; blue legs cut by the first peel; scalloped rim; grey
  claw tips cut; a thin line left outside the rim; a red stain on the ground kept; a leg cut in two by a
  rule made for that stain.
- Seeing: no viewer for a float master; every look is a script and a file; a third-size view hides the net's
  flatness; no true side by side at equal place and size until it was written; labels in the crops had to be
  kept by hand; the specks on the ground were found only because one number (221) looked odd.
- Dirt or animal: the first finder took 6.9 % of the animal, the second 8.8 %, the third 1.8 %, the last 0.2
  %; pits that shine and crumbs that shine look alike.
- Colour and tone: 11.7 % of the master has a channel below zero; gold went cream; gold went flat lemon;
  blue could not get bright; an evenly lifted animal looked like paint until the flashes were let go again.
- Provenance: the named folder held another animal; a render without its switches in its name; seven renders
  of one stack.
- Own arrays: a stored wide field that had to be thrown away by hand after each new outline; the frame moved
  with a new outline while the bar still had the old one; two programs with the same constants.
- Shell: quoting, and an integer overflow in a memory probe.

What would have removed the three worst:

1. **An outline of the animal as a file, with soft hairs, beside the master.** Seven entries, the most of
   any kind.
2. **A viewer that shows a float master and two finished pictures at one place, one scale, and any lift.**
3. **Crumbs named by the stack**, which knows heights: a crumb stands on the skin, a pit's light lies in it.
   The depth file at 16 px a cell cannot tell them apart.
