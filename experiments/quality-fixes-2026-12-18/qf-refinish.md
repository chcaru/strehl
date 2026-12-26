# The three chosen pictures, finished again

> **Status, 2026-12-26: done; for the owner to choose.** Five faults that the finishing scripts had
> made were mended and the three pictures finished again from the same masters. The chosen files are
> untouched. No render, no engine, no card. A reader who had written none of it looked and measured, and
> would replace all three.

Lane `impl/qf-refinish`. The faults are finds 1, 4, 5, 8 and 10 of [the second hunt](qf-hunt2.md).
Places are x, y in px of the upright master. The green scarab's own px are x + 44, y - 181; the second
beetle's are x - 100, y - 604. 1 DN is 1/14,848 of full scale. Figures are MEASURED with
[checks.py](qf-refinish/checks.py) (author-run) unless a line says otherwise.

**In short.**

- First the old scripts were run again unchanged. All three chosen pictures came back px for px, TIFF
  and JPG. So every difference below comes from the mends.
- Black jewel beetle: 0.74 % of the px differ, 0.29 % by more than 1 % of white. Second beetle:
  0.05 %. Green scarab: 0.014 %. **No px differs that a mend does not explain.**
- Old left, new right: [beetle](qf-refinish/beetle-old-new.jpg) (wrong pieces; flake; soft glow),
  [second beetle](qf-refinish/second-beetle-old-new.jpg) (rim),
  [scarab](qf-refinish/scarab-old-new.jpg) (hairs).

## The mends

| | Fault | Old | New | Px changed (over 1 %) |
| --- | --- | ---: | ---: | ---: |
| 1 | Beetle: covers of a wrong colour | 145 of 854 | 29 of 707 | 308,556 (128,187) |
| 1 | Beetle: px fetched round the edge of a box | 11,709 | 0 | in the line above |
| 4 | Beetle: lit things cut at the outline | 45 | 11 | 29,486 (22,313) |
| 5 | Second beetle: left rim strays, px | 9.1 | 2.5 | 28,233 (19,056) |
| 5 | Second beetle: right rim strays, px | 9.6 | 2.0 | in the line above |
| 8 | Beetle: soft light cut hard, px of outline | 636 | 280 | 61,357 (24,302) |
| 10 | Scarab: fine hairs lost, of the four named | 4 | 0 | 1,449 (831) |

The tone curve reads the light round each px. So another 45,637 px within 18 px of a beetle mend moved
(2,443 of them by more than 1 %), and 7,123 px within 50 px of a scarab hair (none by more than 0.17 %).

**1. Wrong pieces in the beetle.** [clean.py](qf-refinish/beetle/clean.py),
[grains.py](qf-refinish/beetle/grains.py).
- Cause: loose red grains were covered with skin from one fixed shift of a whole box. `np.roll` brought
  the far side of the box round. Only light was compared, never colour. Any px that looked red went, so
  the warm side of a pale scale went too.
- Mend: each cover is judged (colour, light, bites out of light things, px from round the box). What
  fails is covered anew from clean skin at most 86 px away, with the wide light and colour of its own
  surround. A bitten light thing comes back from the master. What was right stays to the px.
- Check: the hunters' own measure. A cover fails if both the step across its outline and its colour are
  over what 95 of 100 places on bare skin show, and it is light enough to see. By the same limits bare
  skin itself gives 10. Seven of the nine named places failed before and are clean now. At 560,5485 and
  5727,4923 the measure sees nothing in the old picture either; there only the eye can say.

**4. Things at the beetle's outline, half removed.** [outline.py](qf-refinish/beetle/outline.py).
- Cause: two. The matte let a thing outside its mask in by its light over a blur of 9 px, and only near
  the mask. The hand's strokes and polygons went through things.
- Mend: a thing is followed by its own light to its end and is whole or gone. The crumb at 2334,1630 and
  the forked fibre at 1910,2306 are gone; the hand had marked them as dust. The flake at 474,6454, the
  glint at 449,8116 and the hair at 918,3970 are whole.
- Check: px where a shown and a hidden part of one lit thing meet: 73, 42, 83 and 43 at four
  named places before, none now. Of the flake 64 % was hidden and of the hair 64 %; now 10 and 12 %,
  their soft
  outer edge. The light that counts as the thing was raised once after a first reading (30 and 33 %).
  The
  limit of 5 % is still missed, though the crops show both whole.

**5. The torn rim of the second beetle.** [rims.py](qf-refinish/second/rims.py).
- Cause: the matte takes 2 % of the brightest light near by off the ground, as glow. Beside the bright
  line on the rim that is more than the dark skin outside it has, so skin went px by px.
- Mend: the edge is read from the red light of the skin in the same master, as a running median over 41
  rows, and smoothed. The right rim, where glow had stayed in lumps, is evened the same way. Grains and
  hairs that stand out stay.
- Check: 90 % of rows lie within so many px of a straight run (table). Rows with a jump of over 3 px:
  left 24 to 7, right 6 to 2; those left were not looked at one by one. A stretch lower down that was
  not touched reads
  2.6 px in both.

**8. Soft glow cut to lobes in the beetle.** [outline.py](qf-refinish/beetle/outline.py).
- Cause: the mask has one hard edge everywhere, also where the light behind it has none.
- Mend: where the light has no edge and falls away beyond the cut, the matte follows it down to the
  ground. A haze that does not fall away belongs to something else; there the ground stays black.
- Check: the share of the matte that falls within 12 px at 6082,5065, 33,5891 and 564,5192: 0.93, 0.89
  and 0.97 before; 0.38, 0.36 and 0.40 now. 4507,2066 is a little softer in the crop, but the check's
  rule finds no place there. 54,8658 is as good as unchanged: too faint.

**10. Fine hairs of the green scarab.** [hairs.py](qf-refinish/scarab/hairs.py).
- Cause: the matte keeps only what is joined to the sure animal px by px, and drops loose thin pieces.
  A hair with a dark root is not joined.
- Mend: hairs are found by shape, light on a line, in the whole picture, and let in by their own light.
  No place is named in the script. It finds four, the four of the hunt.
- Check: median cover on the hair 0, 0, 0 and 11 % before; 97, 100, 95 and 65 % now. 2402,8178 is dust
  by this rule and stays away.

## The ground

Px of pure black: beetle 32.91 % before, 32.83 % now; the other two the same to 0.01 %. A first version
gave light to 593,000 px of the beetle's ground, most of it a faint haze. It was refused and the rule
narrowed (mend 8). No body lift, no change of tone or colour.

## What is not better, or has a price

- **More that is pale is seen on the beetle.** Bites are healed, so light specks are whole again. A pale
  clump near 5460,5435, which patchwork had half hidden, shows as it is in the master.
- 29 covers still read as unlike their surround, 3,453 px (20,669 before). The largest lies at 769,4915.
- At 6005,5010 a little red of a clump is left, less than before.
- 11 small things are still cut at the beetle's outline, and 280 px of soft outline are still hard, at
  1182,3330, 6237,5597, 472,7142, 6307,8645, 293,8832 and 37,9343. A few faint dots off the edge went.
- The crumb's place is black with the shape of the crumb's edge against the light skin.
- The covers are drawn. They are not what lay under the grains.

## The reader

A fresh agent drew places by a rule of its own and judged 89 pairs of crops, left and right in random
order, before it read the key. It had read what each mend claims, so the look was half blind.

| Places | New better | Old better | Same | Cannot tell |
| --- | ---: | ---: | ---: | ---: |
| Named | 25 | 0 | 5 | 4 |
| Changed, drawn by lot | 14 | 0 | 10 | 1 |
| Outline or body, drawn by lot | 0 | 0 | 30 | 0 |

By its own measures (MEASURED by the reader):

- **1 is true, not complete.** The likeness of fine drawing to the master rose at all nine places (0.09
  to
  0.42 before, 0.17 to 0.56 now). Skin never covered reads 0.64 to 0.90. So a cover is still no real
  skin.
- **4 is true by eye.** **5 is true**: roughness left 4.4 to 1.1 px, right 5.1 to 0.8 px.
- **8 is true at three places, slight at 4507,2066 (steepest edge 7.5 to 6.1 codes a px), and not done
  at
  54,8658.** 6237,5597 is still hard.
- **10 is true.** Three hairs are back, one is longer. They are faint, 8 to 12 codes.
- The ground is pure black; nothing is lit more than 100 px from an animal.

What it found worse, all on the beetle but the last:

- The crumb left a black notch with a flat top and a square corner at 2334,1630: the most visible price.
- With the glint at 446,8156 a dull smudge of glow came back, to 390,8175, and a small square step
  above.
- The orange-white clump at 5460,5435 draws the eye. Smaller ones: 795,4860, 4383,8562 and 5521,5866.
- A violet strip of outline went with the fork at 1910,2306. A faint red chip is back near 5960,4861.
- Some specks at the right outline, rows 5888 to 7680, are trimmed or dimmed (about 360 px over 25
  codes).
- The right rim of the second beetle is harder than before: 8 px of faint haze were cut off.

At the size of a whole picture nobody sees a difference in any of the three. The gain is at full size.
Nothing was changed after the reader's look.

## Files

Scripts: `qf-refinish/`, whole copies with the mends in them. `beetle/clean.py` and `grains.py`, then
the
old `mend.py`, then `outline.py`, then `grade.py`; `second/rims.py` after the old `matte.py`;
`scarab/hairs.py` after the old `rim.py`. Paths in them point to the scratch folder. `checks.py fill`
also writes the mask of old covers that failed as seen, which `clean.py` reads.

New pictures: `G:\strehl-work\finals-2026-12-26\`, under the old names. Old ones:
`G:\strehl-work\finals-2026-12-24\`, untouched. Sheets: `G:\strehl-work\qf-refinish\sheets\`.
