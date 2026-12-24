# The look B-deep, for another animal

**The look.** Black lacquer: the skin falls to near black, the colour that is left stands pure, the mirrors keep
their relief, the outline can be followed against a ground of exactly 0. The owner chose this picture on
2026-12-24. This page replaces `look-b.md`.

**The files**, in the work folder and not in Git: `G:\strehl-work\agent-develop-sternocera\out\final\b-deep.jpg`
(6336 x 9504) and `b-deep.tiff` (16 bit, sha256 9e4e7145...). 2,400 px here: `third-master/b-deep-2400.jpg`.
**For looking, not for the library:** the master was made with
`STREHL_GLINT_LAYER_RING=layer STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast STREHL_SITE_HITS=reject`,
and these switches are not cleared for use.

**What is known to carry.** It has been put on one other beetle, a Cyphogastra, by another agent
(`../cyphogastra/README.md`, on that lane's branch). *Carried* and *changed* below are that agent's report.

## The steps, in order

Light is in DN of the sensor, 1.0 = 14,848. Levels are log2(DN + 3). The numbers stand in `code/hand.py`
(`SHOWPIECE_DEEP`), the arithmetic in `code/grade.py`.

| Step | Number here | What it is for | Whose | On a new animal |
| --- | --- | --- | --- | --- |
| 1. Outline | typed shapes, smooth curves for the sides | exact black round it | animal | Make it anew. The curves suit an animal cut by the frame; the whole beetle needed another way |
| 2. Haze off | all of 4.8 DN above row 1430, .3 of it on the body | black ground, skin not eaten | share: look; DN, row: animal | *Carried* (the share). Measure the haze on the ground |
| 3. Dust off, scraps cut | 29 places and 4 fields of grains filled, 6 cuts; then 2 fills and 3 cuts more | a clean shell | animal | Empty every list first: an old place is a false repair |
| 4. Patch mending, `mend.py` | 1.57 % of the animal | the merge's green patches | this master | Leave out. Only if the master shows such patches |
| 5. Light split in three | level of a part: 48 px at quarter size, edge 1.2 stops; grains: up to 3 px | each part gets its own gain, with no halo | look | *Carried* |
| 6. Curve of levels, `T` | 3 to 1.8, 5 to 3.7, 7 to 5.45, 9 to 7.0, 11 to 8.55, 14 to 10.55 | **the depth**: skin down, mirrors under white | form: look; numbers: animal | *Changed*: darker in the skin, lower in the mirrors. Judge by eye |
| 7. Shapes, `form`; dark ones, `deep` | 1.25; .45 | the body stays round in the dark | look | `form` *carried*; `deep` *changed* to .8 |
| 8. Relief in mirrors | 1.3, from level 8.5 to 11 | living mirrors | look; the levels: animal | *Changed* to 1.5, which then looked hammered; its later picture used 1.15 |
| 9. Bright grains, `spark` | .5 | glitter does not cover the skin | animal | *Changed* to 1: there the grains are the skin |
| 10. Light to lightness, `tone` | 3.8 to L* 5, 5.2 to 17, 6.7 to 38, 8.2 to 58, 11.4 to 86, 15 to 97 | the print | look | *Carried* unchanged |
| 11. Colour gain | 1.75, in the dark .75 of it | pure colour in what is left | look | *Carried*. Keep eyes, limbs and foot pads out of it |
| 12. Colour from neighbours | 2.5 px, half at 20 DN | no coloured noise in the dark | animal | *Changed*: fewer, where the glitter is coloured grain by grain |
| 13. Fade to white | from L* 84 to 98, .75 | brightest light looks like light | animal | *Did not fit*: rose mirrors turned to pale plaster. Use that lane's rule instead: each hue is held near the lightness where a screen shows it purest |
| 14. Rim light | .8 stops, 14 px at quarter size | the outline stays readable | look | *Carried* |
| 15. Dodge and burn | 7 ovals of -1.6 to .8 stops; limbs -.75 | evens the two sides; the limbs step back | animal | Set again, or none |
| 16. The end sinks | 1.5 stops from row 7400 on; points .9, shapes .75 of the way | hides the cut by the frame | this framing | *Did not fit* a whole animal. Leave out |

**So the look is:** steps 5, 7, 10, 11 and 14, the share of haze, and the *form* of 6 and 8. All the rest is this
animal, this framing or this master.

## What must be judged again, in this order

1. **The plain Develop, darker.** Render it first. On the second beetle it already held most of the depth. The
   look must beat it in relief, colour, ground and dust, or it is not needed.
2. **The mirrors**, by moving the right end of `T`: relief to be seen, no dead white, colour not faded.
3. **The skin**, by the left end of `T`. Aim at what was measured here, and trust the eye over it: median L* 7.3
   for the animal, 14 on the lit wing case, colour of 18 where the skin shows at L* 15 to 35.
4. **The outline** against the ground, then the rim light. Here 8.0 % of the animal is under L* 1.
5. **Crops at full size**: one mirror, skin, one leg, the darkest edge.

## Corrections to the first note

- It said to move `T` by the difference in stops between the two animals. On the second beetle that came out too
  dark. It is a first guess and no rule.
- It gave the 99th percentile of the light as 3,300 DN. That was read from the small copy, which `mask.py`
  cuts at 4,000 DN. In the master the median is 33 DN and the 99th percentile 4,760 (MEASURED, one pixel in
  16). 1.25 % of the animal lies above the cut, so the *level* of the brightest mirrors is flat here, and
  their relief comes from the pixel. Lift the cut on a new animal and set `T` after it.

## Running it

Copy `code/` to a scratch folder and put that folder's path into `where.py` and `hand_over.py`. Then, with
`MASTER=NAME` set: `prepare.py MASTER.tiff NAME`, `clean.py`, `mend.py`, `grade.py deep OUT.tiff`, `hand_over.py`.
`grade.py deep OUT.png x,y+x,y 400` shows places only. Without step 4, set `source='clean.npy'` in `deep.py`. The
master must be linear float, 9504 x 6336, lying on its side; any other size needs `grade.py` changed.
