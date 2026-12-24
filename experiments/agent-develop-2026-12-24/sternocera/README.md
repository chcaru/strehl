# An agent develops one stack: the black jewel beetle

Row `agent-develop-1-2026-12-24` of the milestone ledger. One finished stack, developed by programs
written for this picture alone. Nothing here is built into Strehl. The owner chooses between the
versions; no choice is recorded here.

## The pictures

| File (2,400 px here) | Aim | Honesty |
| --- | --- | --- |
| `bar-2400.jpg` | Strehl's own Develop at the best settings found: what has to be beaten | mixed, toned |
| `a-tone-only-2400.jpg` | captured light, toned by one rule everywhere; every pixel keeps its place | mixed, toned |
| `b-showpiece-2400.jpg` | black lacquer: deep skin, strong hues, dodge and burn, dust off, the cut end sinks into black | mixed, toned, drawn |
| `c-full-light-2400.jpg` | as if lamps stood all round: the hues of the skin can be read from rim to rim | mixed, toned, drawn |

Every picture starts as *mixed*, because the master was restored for lens blur. Full size is 6336 x
9504. The 16-bit TIFFs and full JPEGs are in the lane's work folder
`G:\strehl-work\agent-develop-sternocera\out`.

## The master

The master was made with the switch `STREHL_GLINT_LAYER_RING=layer`, which is off in the installed
build. It was compared with the stock master at eight glint crops, at full size and four times, and was
equal or better at each. The bar is made from the same master.

The frame cuts the animal: the antennae at the top, the legs at the sides, the wing cases at the bottom.
Nothing was invented to complete it. The whole width of the frame is kept.

## The bar

Exposure +4.5, Highlights -100, Whites -100, Shadows +30, Blacks -20, contrast 20, vibrance 50,
saturation 10, Adaptive measured, ground key seeded. Six recipes were tried. One more stop of exposure
gave a brighter skin and large dead white patches in the mirrors.

## What was done, in order

1. The master was turned upright. Samples were copied, not resampled.
2. The outline was found by fine structure, because the shell near its rim is darker than the haze of
   the ground (1 to 7 against about 4.7 units of the sensor). The sides of the body were drawn as smooth
   curves through what was found.
3. The haze was taken off. Light was split into the level of each part, its shapes, and its small bright
   grains. The split keeps edges, so there is no glow round a speck. Each has its own gain; one curve
   goes from light to lightness.
4. Colour is the pixel's own where there is light. In dark places it is averaged with its neighbours
   (about 2.5 px), so dark colour is softer than dark light.
5. The mirrors are held under white and fade towards it, so their relief stays.
6. B and C only: dust off (`clean.py`), dodge and burn, the lower end burnt down, and the merge's faults
   on the shield toned towards their surroundings at half strength. At full strength that cure left
   black holes worse than the fault.

`python make.py MASTER.tiff NAME` does all of it. It was run once from the master file to the end, and
gave the same samples as the pictures looked at.

## The hands

Every number set by hand stands in `code/hand.py`, except the thresholds that find the merge's faults
and the orange limbs, which stand in `code/showpiece.py`.

| Hand | A | B | C |
| --- | --- | --- | --- |
| Outline: 3 shapes added, 2 cut, 9 gaps and 11 points on the rim (`masks/outline.png`) | yes | yes | yes |
| End of a mouthpart, out of focus, that looked past the head: **taken away** | yes | yes | yes |
| Curves and gains, chosen by eye | yes | yes | yes |
| Dodge and burn: ovals, stops | none | 5 | 3 |
| Legs and antennae held down; the lower end burnt down | none | yes | yes |
| Dust, fibres, crumbs and loose grains (`masks/b-and-c-drawn.png`) | none | 0.645 % of the animal | the same |
| Faults of the merge toned (`masks/*-toned-faults.png`) | none | 1.47 % of the animal | 1.75 % |

A filled place holds a piece of shell from near by. It is **drawn**: it is not what lay under the dust.
The two pale crusts on the shoulders are tufts of the animal's own hairs, and stay. Scratches stay.

## Numbers

MEASURED by `code/measure.py` and `code/toned_mask.py` on the finished 16-bit files, opened again.

| | bar | A | B | C |
| --- | --- | --- | --- | --- |
| Ground exactly 0, more than 50 px from the outline | 99.895 % | 99.999 % | 99.999 % | 99.999 % |
| Largest value left on that ground, of 255 | 158.7 | 1.5 | 1.5 | 1.7 |
| Median lightness of the animal, L* | 5.7 | 29.7 | 15.7 | 37.4 |
| Animal under L* 1 | 4.1 % | 1.1 % | 13.4 % | 0.8 % |
| Animal with all three channels burnt | 0.34 % | 0.00 % | 0.00 % | 0.00 % |
| Animal with one channel at its end | 0.47 % | 0.59 % | 0.85 % | 0.97 % |
| Brightest mirrors: burnt | 23.3 % | 0.0 % | 0.0 % | 0.0 % |
| Brightest mirrors: L* from 5 % to 95 % | 47.1 | 32.7 | 32.5 | 31.3 |
| Where the bar is burnt: L* from 5 % to 95 % | 0.0 | 6.0 | 4.6 | 6.0 |

How each can be fooled:

- **Ground**: an outline cut too tight scores perfectly while it eats hairs. Only the crops show that.
- **Median lightness**: a grey veil raises it. An earlier C had more of it and was worse.
- **Burnt**: a mirror pressed to flat grey scores zero.
- **Spread in the mirrors**: the bar wins this one, and part of why is that a quarter of its mirrors is
  dead white beside dark. The versions do hold less contrast there. The last row asks only where the bar
  has nothing, so it favours the versions.

## The hard places

`crops/`: bar, A, B, C side by side, same place, 400 px at full size; number 6 is 100 px at four times.
The file name gives the centre in upright pixels. To the eye of the lane: the limbs, the flash and the
leg against the body are better than the bar in all three. On the wing surface the bar has the calmer
skin.

## What is wrong

All three:

- The merge left **flat green patches** beside the pits of the shield, x 2100 to 2500, y 2700 to 3100,
  and near (3800, 3130) and (4150, 2460). The bar hides them in the dark; lifting the skin shows them.
  Worst in A, which does not treat them.
- The merge left **red and purple crescents** at the lower rims of the same pits. Crop 7, centre (2500,
  2900), shows both.
- Hard block edges stand in the green mirror near (2250, 5500).
- The front of the shield is black between the pits. Less light came from there than from the haze, so
  there was no skin to show.
- Some bristles at the rim float as separate dots where their feet are darker than the haze.

A: loose grains and fibres show more than in the bar. The skin of the lower wing cases is slightly grey.

B: 13 % of the animal is black. The lower wing cases end as a field of bright points without a surface.
The burn is a choice to hide the cut, and looks like one.

C: the least like the animal in the hand. The skin has a slight veil in the lower corners, and dark
blots edge the green patches on the shield at full size.

## On a better master

The places in `hand.py` hold for any master of this capture on the same map. To look at again:

- `m/NAME/mask-proof.png`: the outline, if the haze has changed.
- The filled places: whether grains were found that are not grains.
- `CURE`: set it to 0 first. If the patches are gone from the master, the treatment must go too.
- The curves `T`: the skin could be lifted further once the shield is clean. The patches are what
  limited C.
- Crop 7, for the crescents. No remedy for them was known when this was written.

## Friction

19 entries in `friction.md`: seeing 3, dust 3, shell 3, animal 2, bar 2, master 2, speed 1, colour 1,
halo 1, lock 1.

The three worst, and what would have removed them:

1. **The outline.** Light cannot find a shell darker than its haze. An editable outline, started from
   structure or depth, with points that can be moved and a proof at high exposure.
2. **Dust.** Every place was read off a contact sheet and typed. A heal tool that takes a point and a
   size, shows the result at full size, and keeps the mask by itself.
3. **Seeing.** The whole and the crop have to come from one renderer, and a view must say what it was
   made from. Two faults (the glow round specks, a nick in the rim) were invisible in the whole, and
   three times an old picture passed for a new one.
