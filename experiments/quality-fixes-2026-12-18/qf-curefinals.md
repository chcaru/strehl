# Two chosen pictures, finished from the merges with the second read

> **Status, 2026-12-26: started.** Section 1 was written and committed before any new picture was made or looked at.

Lane `impl/qf-curefinals`. The black jewel beetle (B-deep) and the green scarab (A2) are finished again from new
merges: the beetle's arm "from 1" and the scarab's cure with the glint limit at 3 ([record](qf-pitcard.md),
[review](reviews/qf-pitcard.md)). Same scripts as the chosen pictures ([qf-refinish](qf-refinish.md)), same frame,
size and names. "Old" is the chosen picture or its merge, "new" the other. Places are x, y in px of the upright
master. The scarab's picture px are x + 44, y - 181. 1 DN is 1/14,848 of full scale.

## 1. The lines, fixed before a new picture was looked at

**0. The way is right.** The same copies of the scripts, run on the old merge, give the chosen pictures px for px.
Must fail: the same comparison on the new merge.

**1. Every hand work is asked again.** For each fill, stroke and cover: is the thing still there in the new merge?
The THING is what is lit under and round it: light over the median of the ring 14 to 30 px outside by over 4 DN and
over a third of that median, joined to the fill, within 12 px of it.

- THERE: its light over the ring is half or more of what it is in the old merge. Otherwise the fill goes.
- COVERED: the share of the thing's light that lies under the fill is not lower than in the old merge by over 0.05.
- Drawing that the new merge brings back under a fill is looked at by eye, master beside master, at every place.
- Must fail COVERED: each fill laid 12 px to the right.

**2. Old beside new.** At each place better, same or worse; against the single sharp shot where one is kept (it passes
through the same finish), else by form, and said so. No new fault at a place of hand work.

- Places of the review, scarab (27): the five 3162,3633 3560,5666 3786,2437 2658,3344 3512,3254; newly torn 5864,4134
  2254,4274 1913,7940; too light 1969,3017; false half 3741,2198; suspects 2818,1820 3749,2007; not cured 2971,3034
  3337,4389 2387,4061 2204,3407; legs 1853,7988; its sheet's rows 3392,2172 2038,2806 3869,5334 3572,1984 3784,4459
  3216,3228 3957,4722; and 3171,1985 4500,4720 3889,5698.
- Places of the records, beetle (29): 4336,3152 4208,3504 5198,3032 3603,3811 3759,3168 4288,4104, and the review's
  blind look 5145,4433 4505,3073 5105,3593 3705,3713 3585,4073 4345,3913 4385,3233 3785,3513 4576,4502 4083,3887
  4462,4607 4298,3760 3602,3528 3947,3286 3764,4250 4971,4490 4179,3803 4065,4033 4705,3273 4625,4153 4985,3113
  3624,3825 5116,3446.
- By lot over the animal, 24 each, at least 150 px apart (`places.py`). Beetle, seed 26121: 356,5556 1756,8484
  1628,9100 2444,3284 2932,5140 692,5908 5700,6772 3188,5828 1396,3180 2292,5940 4348,5308 2916,4372 5924,9148
  3396,3268 3244,5628 3276,4460 4148,6148 2052,5044 1268,6788 3292,7068 972,7620 5916,6132 5412,7892 5396,3884.
  Scarab, seed 26122: 4380,3468 4604,3916 3068,5564 5652,3948 3244,5556 2692,6220 3156,4644 2396,2460 4148,4764
  2980,4484 2012,5492 5204,4868 5468,3972 2588,4180 2708,5588 4124,3812 1796,1604 4204,7572 3444,5796 3340,4252
  2660,5140 3788,4884 3812,1924 3140,4132.
- Hand work, beetle: every stroke and crumb of `hand.py` (S 14, C 15, DEEP_S 1, DEEP_C 1), what was cut at the outline
  (G 5 strokes on 3 things, GP 1, DEEP_GP 3), the grain covers in the 4 fields F, the green patches toned on the shield
  (`mend.py`), the soft glow and the things kept whole (6082,5065 33,5891 564,5192 4507,2066; 474,6454 446,8156
  463,8116 918,3970), and what the last round paid (2334,1630 1910,2306 5460,5435 5960,4861).
- Hand work, scarab: the 10 filled crumbs, the 4 hairs given back, the rim's skirt, the dropped stain.

**3. Ground and flat skin.**

- No px that is pure black in the old picture is lit in the new, but where the animal's own outline has moved by the
  same rule; and no px of the ground over 24 px from the animal is brighter. Must fail: a matte grown by 30 px.
- Grain at four flat dark places a picture, 48 px wide: the spread of the finest structure (blur 0.8 less blur 3 px)
  in the finished picture not over 1.1 times the old one's. Beetle 6168,5592 5592,3432 4056,8808 840,7224; scarab
  5256,5592 2760,8712 2184,648 1176,6216. They are the four cells with the least structure in the old merge. Must
  fail: the new picture with noise of a quarter of its own grain laid on.

**4. The whole picture at the owner's Web size,** 2,546 px on the long side: would anybody see a difference?

**5. A reader** who did not write the scripts judges 40 pairs a picture, left and right by lot.
