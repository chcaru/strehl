# Two chosen pictures, finished from the merges with the second read

> **Status, 2026-12-26: done.** Both new pictures are made and lie beside the chosen ones, which are
> untouched. They wait for the owner's word. Section 1 was written and committed before any new
> picture was made or looked at. One of its tests was blind and was changed (section 3), and one of
> its limits is not met at one place (section 5).

Lane `impl/qf-curefinals`. The black jewel beetle (B-deep) and the green scarab (A2) are finished
again from new merges: the beetle's arm "from 1" and the scarab's cure with the glint limit at 3
([record](qf-pitcard.md), [review](reviews/qf-pitcard.md)). Same scripts as the chosen pictures
([qf-refinish](qf-refinish.md)), same frame, size and names. "Old" is the chosen picture or its merge,
"new" the other. Places are x, y in px of the upright master. The scarab's picture px are x + 44, y -
181. 1 DN is 1/14,848 of full scale.

## 1. The lines, fixed before a new picture was looked at

**0. The way is right.** The same copies of the scripts, run on the old merge, give the chosen
pictures px for px. Must fail: the same comparison on the new merge.

**1. Every hand work is asked again.** For each fill, stroke and cover: is the thing still there in
the new merge? The THING is what is lit under and round it: light over the median of the ring 14 to 30
px outside by over 4 DN and over a third of that median, joined to the fill, within 12 px of it.

- THERE: its light over the ring is half or more of what it is in the old merge. Otherwise the fill
  goes.
- COVERED: the share of the thing's light that lies under the fill is not lower than in the old merge
  by over 0.05.
- Drawing that the new merge brings back under a fill is looked at by eye, master beside master, at
  every place.
- Must fail COVERED: each fill laid 12 px to the right.

**2. Old beside new.** At each place better, same or worse; against the single sharp shot where one is
kept (it passes through the same finish), else by form, and said so. No new fault at a place of hand
work.

- Places of the review, scarab (27): the five 3162,3633 3560,5666 3786,2437 2658,3344 3512,3254; newly
  torn 5864,4134 2254,4274 1913,7940; too light 1969,3017; false half 3741,2198; suspects 2818,1820
  3749,2007; not cured 2971,3034 3337,4389 2387,4061 2204,3407; legs 1853,7988; its sheet's rows
  3392,2172 2038,2806 3869,5334 3572,1984 3784,4459 3216,3228 3957,4722; and 3171,1985 4500,4720
  3889,5698.
- Places of the records, beetle (29): 4336,3152 4208,3504 5198,3032 3603,3811 3759,3168 4288,4104, and
  the review's blind look 5145,4433 4505,3073 5105,3593 3705,3713 3585,4073 4345,3913 4385,3233
  3785,3513 4576,4502 4083,3887 4462,4607 4298,3760 3602,3528 3947,3286 3764,4250 4971,4490 4179,3803
  4065,4033 4705,3273 4625,4153 4985,3113 3624,3825 5116,3446.
- By lot over the animal, 24 each, at least 150 px apart (`places.py`). Beetle, seed 26121: 356,5556
  1756,8484 1628,9100 2444,3284 2932,5140 692,5908 5700,6772 3188,5828 1396,3180 2292,5940 4348,5308
  2916,4372 5924,9148 3396,3268 3244,5628 3276,4460 4148,6148 2052,5044 1268,6788 3292,7068 972,7620
  5916,6132 5412,7892 5396,3884. Scarab, seed 26122: 4380,3468 4604,3916 3068,5564 5652,3948 3244,5556
  2692,6220 3156,4644 2396,2460 4148,4764 2980,4484 2012,5492 5204,4868 5468,3972 2588,4180 2708,5588
  4124,3812 1796,1604 4204,7572 3444,5796 3340,4252 2660,5140 3788,4884 3812,1924 3140,4132.
- Hand work, beetle: every stroke and crumb of `hand.py` (S 14, C 15, DEEP_S 1, DEEP_C 1), what was
  cut at the outline (G 5 strokes on 3 things, GP 1, DEEP_GP 3), the grain covers in the 4 fields F,
  the green patches toned on the shield (`mend.py`), the soft glow and the things kept whole
  (6082,5065 33,5891 564,5192 4507,2066; 474,6454 446,8156 463,8116 918,3970), and what the last round
  paid (2334,1630 1910,2306 5460,5435 5960,4861).
- Hand work, scarab: the 10 filled crumbs, the 4 hairs given back, the rim's skirt, the dropped stain.

**3. Ground and flat skin.**

- No px that is pure black in the old picture is lit in the new, but where the animal's own outline
  has moved by the same rule; and no px of the ground over 24 px from the animal is brighter. Must
  fail: a matte grown by 30 px.
- Grain at four flat dark places a picture, 48 px wide: the spread of the finest structure (blur 0.8
  less blur 3 px) in the finished picture not over 1.1 times the old one's. Beetle 6168,5592 5592,3432
  4056,8808 840,7224; scarab 5256,5592 2760,8712 2184,648 1176,6216. They are the four cells with the
  least structure in the old merge. Must fail: the new picture with noise of a quarter of its own
  grain laid on.

**4. The whole picture at the owner's Web size,** 2,546 px on the long side: would anybody see a
difference?

**5. A reader** who did not write the scripts judges 40 pairs a picture, left and right by lot.

## 2. What was made, and that the way is right (line 0)

All of this section to section 6 is the author's own run, MEASURED unless a line says "by eye".

- `bash beetle.sh new`, `bash scarab.sh new` make the pictures. Every script ran under a guard of 2.5
  GB.
- On the old merges the same scripts gave the two chosen pictures: 0 px differ, both. Must fail, and
  does: on the new merges 40.4 million px of the beetle and 18.5 million of the scarab differ, nearly
  all that is lit. By over 1 % of full scale differ 5.8 million (14 % of the lit px) and 7.3 million
  (39 %).
- To stay under the guard, whole-frame arrays were worked in strips or laid in files. No px moved by
  it.
- Size, depth and packing are those of the chosen files. The colour profile differs in its date only.

## 3. The hand work (line 1)

| | asked | kept as it was | changed | dropped | new |
| --- | --- | --- | --- | --- | --- |
| beetle: fills on the animal (31), cuts at the outline (9) | 40 | 40 | 0 | 0 | 1 |
| scarab: crumbs filled | 10 | 10 | 0 | 0 | 0 |
| scarab: hairs given back | 4 | 4 | 0 | 0 | 0 |
| scarab: stain dropped | 1 | 1 | 0 | 0 | 0 |

- Two more were found by the scripts: covers for loose grains on the beetle, 707 before and 696 now
  (34 old ones have no new one in their place, 1 new one has no old), and green patches toned on its
  shield, 642,746 px before and 607,720 now.
- Every one of the 50 things is still in the new merge: its light over the ring is 0.98 to 1.04 of
  what it was.
- **The test COVERED of section 1 is blind and was thrown away.** It passed all fills, but it also
  passed many of the same fills laid 12 px off. `lies.py` took its place: the thing under each fill is
  matched, old merge against new. All 50, and the group of 1667,4568 below, lie at a shift of 0, 0
  with a likeness of 0.978 or more. The fills laid 12 px off fail, 51 of 51.
- The one new fill: a ragged green patch, about 16 px, at 2590,4091. Only the new merge has it,
  between two old fills.

Five things the scripts did by themselves on the new merge were wrong. They were seen and put right:

1. A fill looks for its own source near by. On the new merge 9 of 31 took another one, and two of
   these left a blot (2625,6819) and a green line (5136,7947). Now every fill takes the source of the
   chosen picture (`sources.json`).
2. The covers for loose grains bit into a blue line (5377,5073), a clump (5420,5899) and a flake
   (867,4928). Now a cover may lie only where the chosen picture has one.
3. The patches that `mend.py` tones on the shield: drawing has come back inside many of them, so the
   script no longer knew them, and smooth green spots were left between (5087,3471; 2085,2882;
   3785,3513; 2595,3102). Now less is asked of a place that was toned before, and a patch may only be
   made darker, never lighter. Left: 17 smooth spots, 2,402 px, that are lighter than in the chosen
   picture by 3 to 5 codes of 255 (the largest 3787,3122).
4. The outline let in soft light: a blurred lobe over the beetle's head (2975,1466, 2,193 px, up to 44
   of 255) and a yellow spur on the scarab's rim (4680,5091, 243 px, up to 139). Now the outline is
   held to the chosen one grown by 2 px (`ceiling.py`). Two places on the scarab are free of it, for
   things with an edge of their own: 4472,6891, a pale crook that was red in part and is whole now,
   and the specks at 1886,2444.
5. **Found by the reader, not by the author:** a dark patch, about 95 px wide, on the red edge of the
   right wing case (5940,6446). `showpiece.py` guesses from colour where the orange legs and feelers
   are and lays them 0.75 stops down. There the guess flipped a whole piece, and the light with it by
   1.6 stops. Now the chosen picture's map holds. The one place where it does not is a joint of one
   feeler, 4180,1335: there the chosen picture has the dark patch itself, and the new one is right.
   `steps.py` then looked in both pictures for smooth light that moves by over 0.35 stops where the
   merges' does not. It finds the patch in the picture as it was. In the last ones it finds 3 places
   on the beetle and 27 on the scarab. The eleven looked at, the largest, are the joint, a pale crook
   and things that the new merge mended.

The crumb finder also found an eleventh crumb on the scarab, 1667,4568. It is a pale group that the
chosen picture shows whole, so it was left alone.

## 4. Old beside new (line 2), by the author's eye

| places | better | same | worse | with a shot |
| --- | --- | --- | --- | --- |
| beetle, named | 20 | 9 | 0 | 29 |
| beetle, by lot | 2 | 22 | 0 | 3 |
| scarab, named | 19 | 7 | 1 | 21 |
| scarab, by lot | 13 | 11 | 0 | 6 |

Where there is no shot the word is by form only. At the places of hand work no new fault is left (all
looked at again on the last pictures).

- Beetle, better: 4336,3152 4208,3504 3603,3811 3624,3825 4288,4104 4505,3073 5105,3593 3705,3713
  3585,4073 4345,3913 4385,3233 4576,4502 4083,3887 4462,4607 4298,3760 3947,3286 4179,3803 4705,3273
  5116,3446 3602,3528; by lot 1396,3180 2292,5940. Same: 5198,3032 5145,4433 3764,4250 4971,4490
  4065,4033 4625,4153 4985,3113 3759,3168 3785,3513, and the other 22.
- Scarab, better: 3560,5666 3786,2437 2658,3344 3512,3254 3741,2198 3749,2007 3337,4389 2387,4061
  2204,3407 3392,2172 2038,2806 3869,5334 3572,1984 3784,4459 3216,3228 3957,4722 3171,1985 4500,4720
  3889,5698; by lot 4380,3468 3068,5564 3244,5556 3156,4644 2396,2460 4148,4764 2980,4484 2012,5492
  2708,5588 4124,3812 3444,5796 3788,4884 2660,5140. Same: 3162,3633 5864,4134 2254,4274 1913,7940
  1969,3017 2818,1820 2971,3034, and the other 11.
- **Worse: 1853,7988,** the edge of a leg. Two specks that the new merge brings back stand in a small
  violet halo, about 15 px wide. The halo is in the merge, not in the finish. It was left.
- **Worse, found by the reader:** scarab 440,4395, a violet haze about 100 px long beside the blue
  band of a foot; beetle 5274,3954, a grey-green blot in a pit is a pink one now, both wrong. Both are
  in the new merge.
- Not cured, only less: 2387,4061 (a false pale piece), 2971,3034 and 3889,5698 (doubled edges at
  bright glints).

## 5. Ground and flat skin (line 3)

`ground.py`. Px that are pure black in the chosen picture and lit in the new one:

| | all | over 1 of 255 | over 8 of 255 | over 24 px from the animal | pieces over 60 px |
| --- | --- | --- | --- | --- | --- |
| beetle | 10,109 | 721 | 117 | 1 | 0 |
| scarab | 8,592 | 2,649 | 473 | 0 | 5 |

The ground passes for the animal's outline moving by 2 px, but the line's hard form, no px brighter,
does not hold: the px above are the outline itself. The five pieces are the two free places and the
soft light along three side hairs. Must fail, and does: a matte grown by 30 px puts 215,020 and
396,789 px over 24 px from the animal.

Grain, new over chosen, limit 1.1: beetle 1.00, 0.99, 0.99, 0.99; scarab 1.02, **2.45**, 0.98, 0.99.
**The scarab's 2760,8712 fails the line as it was fixed.** The place, on a leg, is no longer flat:
blue structure of the skin is there now where the old merge had a smooth veil (by eye, no shot is kept
there). The other seven hold. Must fail, and does: with noise laid on, 1.11 to 1.21 at those seven.
The noise was 0.6 of the picture's own grain, not a quarter as section 1 has it: a quarter, added as
noise adds, would lift the grain by 3 % only and could not have failed.

## 6. At the owner's Web size (line 4)

`web.py`: both pictures at 2,546 px, sharpened as the preset does (a bicubic resize, not the engine's
own). By eye: **shown whole, one beside the other, nobody would see a difference.** Flicked at double
size one sees that a few red and magenta flecks in the beetle's pits are gone, and that the scarab's
grain is a little finer. The middle colour distance on the animal is 0.4 (beetle) and 0.7 (scarab);
over 5 lie 3 % and 16 % of its px. The gain is for large prints and for zooming in.

## 7. A reader who did not write the scripts (line 5)

Its counts, not the author's. 40 pairs a picture, left and right by lot, the rule and the verdicts
saved before the key was opened. Its two trials passed: a patch laid 12 px off was seen, and a pair of
twins was called the same.

| | new better | same | chosen better |
| --- | --- | --- | --- |
| beetle, all 40 | 24 | 16 | 0 |
| scarab, all 40 | 29 | 11 | 0 |
| of these, by lot on the animal and its outline (12 each), beetle | 3 | 9 | 0 |
| the same, scarab | 4 | 8 | 0 |

- 28 of the 40 places lean to where a change was known or likely. The last two rows are the fair
  sample.
- Likeness of the fine structure to the single shots, in the px that changed: beetle 0.69 before and
  0.84 now, scarab 0.58 and 0.72. It rose at 26 of 27 and at 26 of 26 shots.
- It then hunted for faults with open eyes and found the dark patch of section 3. The patch was mended
  after the blind count. The reader looked again: gone, no new step or edge. The blind count was not
  made again.
- Worse in the new pictures, by its word: the beetle's pink blot (5274,3954) and one small hair by the
  head, softer and fatter (3038,1478); the scarab's violet haze (440,4395).
- At Web size, fitted on a screen: no difference to be seen, in either picture.
- Its last word: both new pictures should replace the chosen ones.

## 8. Files

- Pictures: `finals-2026-12-26-second-read` on the work drive, two TIFFs and two JPGs under the names
  of the chosen ones.
- Sheets, made by the reader: [the beetle](qf-curefinals/beetle-sheet.jpg), [the
  scarab](qf-curefinals/scarab-sheet.jpg).
- Scripts: `qf-curefinals/`; only those that differ from [qf-refinish](qf-refinish.md)'s are kept in
  `beetle/` and `scarab/`.
- The second beetle was no part of this: no merge of it with the second read exists. It would take one
  whole render on the card, a review of that merge, and then the same finish with the same questions.
