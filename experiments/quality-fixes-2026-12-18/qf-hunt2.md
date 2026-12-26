# The second defect hunt

> **Status, 2026-12-26: done. Thirteen faults: ten stand, three stand in part.** Six are made by the
> merge, five by the hand that finished the chosen pictures, and two are below what an eye sees at
> full size. Five hunters searched; one reader who had not hunted measured the finds again with
> scripts of its own. Nobody has reviewed those scripts. No render, no fold, no build.

Lane `impl/qf-hunt2`, from main `b61a041a1`. Places are x, y in px of the upright master; for the
chosen green scarab its own px are x + 44, y - 181, for the second jewel beetle x - 100, y - 604. A
code is one step of 255. Figures are MEASURED by the verifier unless a line says otherwise. "The
beetle" is the black jewel beetle.

**In short.**

- **Five of the merge's six faults look like one fault with five faces.** Beside a bright thing at
  another depth, the coarse sizes of detail come from shots far out of focus. Their sum is too light
  (balls of light, fog) or too dark (holes, things turned red or violet). Where it is too dark, the
  last clamp writes the darkest shot. That they share one root was put to three tests that could
  have refuted it. None did. It is not proved. The sixth, a net of 2 px, has a cause of its own.
- **A switch that exists takes most of it away.** `STREHL_PYRAMID_PITS=two-reads` with the haze rule
  leaves 7 to 35 % of today's faulty px, and nearly none of the net. It has a price (below).
- **The four-shot capture and its assembly are clean.** No zipper, no colour slip, no doubled hair was
  found that comes from the four shots.
- **The finishing hand did more visible harm to the chosen pictures than the engine** (ARGUED, by
  the order below). The worst find of all is a slip in one finishing script.

## What was searched, and how far to trust it

Kept windows of the beetle, the green scarab and the dragonfly, with every plane; the whole linear
masters of those and of the second jewel beetle; the three pictures that the owner chose. Each hunter
wrote its measure down and committed it before it looked, showed it a planted fault and a clean
control, and searched whole pictures. All five changed or added to a measure after a first look;
their pages say what and why.

Then 65 places were shown to the verifier without a word: 45 of the hunters' and 20 drawn by lot.

| | Places | Fault, seen at once | Fault, when looked for | The animal's own | Cannot tell |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hunters' places | 45 | 19 | 22 | 3 | 1 |
| Drawn by lot | 20 | 1 | 10 | 8 | 1 |

So only "seen at once" means anything here. The crops were doubled or tripled, which flatters small
faults.

## The finds, ranked by how much a person would mind them

The order is one eye's (ARGUED). M: made by the merge. H: made by the finishing hand.

**1. H. Wrong pieces in the chosen beetle.** [Row](qf-hunt2/verify/h1-2-scraps.jpg),
[second](qf-hunt2/verify/h1-2-bite.jpg).
- Seen: orange scraps in dark skin, dark scraps in the brown edge, bites out of bright scales, loose
  copies of glints. 601,5337 (about 50 x 310 px); 5663,5714; 5664,5340; 560,5485; 1095,4850.
- Wide: 131 clearly wrong pieces, about 20,000 px, in four filled fields (hunter's count).
- Cause: PROVED. The finishing script covers red grains with skin from a fixed shift of 41, 23 px. It
  wraps round the edge of its box and compares light but not colour.
- The test that would kill it: the odd px do not lie in the script's fill. They do, at all nine places.

**2. M. Balls, slabs and curtains of blurred light on dark wing.** Dragonfly.
[Row](qf-hunt2/verify/h5-1-ball.jpg), [under the switches](qf-hunt2/verify/arms-h5-1.jpg).
- Seen: a blue slab, an orange ball, a pale fish, a blob, with firm edges and no such thing in any near
  shot. 2628,2984; 1824,3471; 2212,4552; 3163,5371. 15 to 46 codes more than any shot in focus.
- Wide: 0.08 to 0.13 % of the window's dark px, some 11 to 19 places in 18 % of the frame (hunter).
- Cause: coarse sizes from planes 22 to 51 away. The stage is the fold. The place 2712,3636, also
  handed in, is something else: a soft glow made flat with a hard border.
- Kill: the light stays when only near planes are merged. Not run at these places.

**3. M. Bright facets hollowed out where two wings overlap.** Dragonfly.
[Row](qf-hunt2/verify/h5-2-hollow.jpg), [under the switches](qf-hunt2/verify/arms-h5-2.jpg).
- Seen: a blue patch that every near shot shows is a dark hole with crumbs. 2843,3018; 2828,3200;
  2800,3280; 2839,3122. 55 to 97 codes too dark.
- Wide: 0.1 to 0.3 % of the window (hunter), mostly in one strip along the overlap.
- Cause: the sum falls under every plane and the clamp writes the darkest: green lies on that floor in
  81 to 98 % of the hole's px. A fifth place, 2766,3722, has another cause, not known.
- Kill: the free sum is not under every plane there. Run: it is, in 77 % of the px.
- Nearest record: `qf-joinblack.md` names one such place in a line.

**4. H. Things at the beetle's outline are half removed.** [Row](qf-hunt2/verify/h2-5-half.jpg).
- Seen: a crumb cut by a straight line, a forked fibre, a hair with a stepped end, a glint cut in half.
  2334,1630; 1910,2306; 474,6454; 446,8156 (with 463,8116).
- Cause: PROVED for four, strokes and a polygon that the finishing hand marked as ground. A fifth
  place, the hair at 918,3970, is taken by the matte.

**5. H. The second beetle's wing case has a torn left rim.** [Row](qf-hunt2/verify/h2-1-torn.jpg),
[the hard grey step elsewhere](qf-hunt2/verify/h5-3-fringe.jpg).
- Seen: 20 to 32 px of dark skin are gone along about 1,000 px, the edge is ragged, glints hang loose.
  From 1950,5440 to 2165,6460.
- Wide: about 23,000 px, 0.13 % of the animal.
- Cause: the matte takes off up to 2 % of the brightest light near by as glow, and the dark skin holds
  less. This explains where the cut lies, to 4 px. The raggedness is open: the hunter saw a smooth line
  without the rule, the verifier could not make one.
- Nearest record: `qf-scarabfaults.md`, the cut belly.

**6. M. Dark things at the green scarab's outline turn violet and nearly go out.**
[Row](qf-hunt2/verify/h2-2-violet.jpg), [under the switches](qf-hunt2/verify/arms-h2-2.jpg).
- Seen: a strip of dark skin, beads and whole hairs in violet, in the merge and as developed. **The
  chosen picture does not have it.** 5025,5356; 5021,5496; 5007,5785; hairs 4989,5615 and 4990,5857.
- Wide: 4,599 px in 41 places at the outline (hunter).
- Cause: green and red on the clamp's floor in 78 to 100 % of the px, blue above it.
- Kill: as for 3. Not run for this fault: the count of violet over a whole window failed its check.
- Nearest record: the haze rule's cure is one line in `qf-hazerule.md`. New: it takes hairs.

**7. M. White, pink and grey things turn red.** Dragonfly and beetle.
[Row](qf-hunt2/verify/h1-1-red.jpg), [under the switches](qf-hunt2/verify/arms-h1-1.jpg).
- Seen: pink streaks and hairs as dim red dots, a crimson spot beside a cyan glint. Dragonfly 2778,3037;
  2812,3236; 2780,2924. Beetle 3603,3811; 4914,2962; 4904,3229, also as chosen.
- Wide: 0.006 to 0.018 % of the lit px (hunter). Small, but it sits on hairs and at glints.
- Cause: green and blue on the clamp's floor in 49 to 64 % of the px, against 19 to 33 % elsewhere. On
  the beetle this explains only part: five in six of its red px have near winners.
- Nearest record: `qf-pitfloor.md` has the same false colour, in pits only.

**8. H. Soft glow beside the beetle's body has become hard lobes.**
[Row](qf-hunt2/verify/h2-4-lobe.jpg).
- Seen: orange flaps like skin. 6082,5065; 33,5891; 564,5192; 4507,2066, up to 124 x 165 px.
- Cause: the tone lifts the glow about twice, then the matte cuts it within 4 px.

**9. M. A net of 2 px round glints of the green scarab.** [Row](qf-hunt2/verify/h3-1-net.jpg),
[under the switches](qf-hunt2/verify/arms-net.jpg). Found by two hunters apart.
- Seen: a mesh or comb, one px on and one px off, 20 to 40 px across. 3736,3134; 3345,2908; 2092,5490;
  3328,5463. It shows at full size at the worst places only.
- Wide: 0.13 % of the chosen picture's lit px, 0.04 % where it is plain, 0.24 % at the most.
- Cause: the fold makes it (0.01 to 0.03 % in single shots, 0.23 to 0.27 % after the fold) and the
  finish doubles it. It lies within 48 px of light that a shot took from its shorter exposure. The
  one-exposure rule takes it from 0.52 to 0.07 % of the lightened window (without the glint layer).
- Kill: a single plane that holds the net. Run by both hunters: none does. Not separated: a steep glow
  is always near such light too.
- Nearest record: `docs/proposals/2026-12-site-lift-fold-spec.md` section 8 and C13 of the hunt log
  held it to be not visible, and asked for a report if it ever is.

**10. H, in part. Fine hairs are gone from the chosen scarab.** [Row](qf-hunt2/verify/h2-3-hair.jpg).
- 3694,6550 (65 px long); 3602,6634; 4790,6806; 3870,6390. A fifth place may be dust.
- Cause: the matte. The hunter's cause was wrong. The step that keeps only what is joined to the body
  takes one hair, that step and the last one together take two, one is not explained.

**11. M. Fog on the beetle's black lacquer.** [Row](qf-hunt2/verify/h5-4-fog.jpg),
[under the switches](qf-hunt2/verify/arms-h5-4.jpg). 3759,3168; 3546,3873. Faint: 18 and 20 codes in the
merge where near shots have 3, less as chosen. Coarse sizes from planes 44 and 54 away.

**12. In part, below the bar: stripes in a veil.** Dragonfly 1650,3896. The veil is find 2.

**13. In part, below the bar: a violet line, 1 to 2 px, left of bright edges.** 2019,5255; 2921,1758. It
is in the scarab's single shots, before the program: blue lies 0.18 px left of green, and the distance
changes with focus. A lens cause is ARGUED.

## The merge's faults under switches that exist

Another lane (`qf-lostdrawing`) had folded the same windows by the engine under other switches. Its
arrays were read; its record is author-run. *Two reads* is `STREHL_PYRAMID_PITS=two-reads` with the haze
rule. Share of today's faulty px that is left, in %, and in brackets the px of new places of the kind:

| Fault | haze | two reads | one exposure |
| --- | --- | --- | --- |
| Red, dragonfly | 43 (425) | **35** (687) | 95 (317) |
| Red, beetle | 48 (95) | **7** (6) | 82 (117) |
| Balls and slabs, dragonfly | 35 (420) | **22** (672) | 77 (2,684) |
| Fog, beetle | **11** (28) | 13 (0) | 105 (0) |
| Hollow facets, dragonfly | 38 (24) | **27** (152) | 47 (212) |
| Hollow facets, beetle | 13 (0) | **10** (0) | 12 (0) |
| Net, scarab, % of lit px, today 0.43 | 0.23 | 0.03 | **-0.01** |

- **Two reads is best or near it in every row.** By eye it is not whole: a pale leaf stays at
  2212,4552, a dim ball at 3163,5371, half the fog. New with it: a dull red stain at 2797,3015, red
  veins at 2874,3578, and a black notch at 2836,3009 that a step after the merge makes.
- **One exposure cures the net but paints new cyan slabs on the dragonfly** (2819,3105; 2715,3508).
- **Do not just take the clamp away.** That gives 5 times the red and 11 to 32 times the holes. The cure
  must keep the sizes of one place in shots that agree.
- Its price, by that lane: the processor only, smooth green veils on the beetle, 0.15 DN more on the
  scarab's bare ground. No whole picture and no time was measured.

## What was not seen

- Faults of the merge outside the three windows: there is no single shot to hold it against.
- Banding in the ground: the measure for it found only 1 to 4 of 10 planted bands, so it clears nothing.
- Faults within 5 to 10 px of a near edge, nets under about 7 codes, single px, most green dots, HDR.
- The second beetle against its shots, and the net's width on any picture but the scarab.
- The dragonfly has no chosen picture here, so its faults were judged as developed at plain settings.

Known faults, wider than recorded: the glint layer's boxes are 12 of the dragonfly's 20 worst steps
(2687,2744; 1356,2853); tile edges of 8 px, listed for the scarab, are in the chosen beetle too
(2417,1896; 3312,1656); the scarab's belly is bitten at 4513,6865 as well. Hunters' figures.

## Where things are

The verifier: [page](qf-hunt2/verify/README.md), [blind answers](qf-hunt2/verify/blind-answers.csv).
Phone sheets by the verifier: [the finished beetle](qf-hunt2/verify/sheet-1-finished-picture.jpg),
[the merged dragonfly](qf-hunt2/verify/sheet-2-merged-dragonfly.jpg). The hunters: [false
colour](qf-hunt2/h1/README.md), [ground and outline](qf-hunt2/h2/results.md), [steps and
grids](qf-hunt2/h3/results.md), [four shots](qf-hunt2/h4/results.md), [depth
steps](qf-hunt2/h5/measure.md) (the measure; its finds are 2, 3 and 11 here). Where a hunter's page
and the verifier's differ, the verifier's holds. The loader that all of them used:
`qf-hunt2/scripts/mat.py`.
