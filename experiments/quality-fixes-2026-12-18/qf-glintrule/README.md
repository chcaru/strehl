# The merge rule and the glint layer's guard, together

A look ahead before both switches lie in one engine for good. No engine code was written. Written
2026-12-25. Every picture is a preview of a place: kept windows, finished by `strehl window --finish`.
No whole render was made.

**In short.** The two switches work together, and the guard mends what the layer does to lines. But a
first blind judge puts the rule WITHOUT the glint layer first on all three subjects, and the review's
second look sees arms 4 and 5 as alike. The rule lays veils into dark gaps on the dragonfly, with the
layer or without, and a haze over fine scales at one place of the beetle. So no arm with the rule can
be a default today. (Amended on 2026-12-25 after the review, `reviews/qf-glintrule.md`.)

## The arms

| Arm | Switches |
| --- | --- |
| 1 today | none |
| 2 today, guard | `STREHL_GLINT_LAYER_SPARE=vouched` |
| 3 rule | `STREHL_PYRAMID_ONE_EXPOSURE=on` |
| 4 rule, guard | both |
| 5 rule, no layer | `STREHL_PYRAMID_ONE_EXPOSURE=on`, `STREHL_GLINT_LAYER=off` |

"The guard" is the guard of round 1 (`c4f9c1e30`). It checks green light only, and its round 2 will
change that. The program is built from `bfd1f28c8`: the merge rule's branch with the guard's merged
in. On the sheets for the phone the rule is "new rule" and the layer is "glint patch".

## Three checks before anything was judged

1. MEASURED (`madebytes.py` of qf-joinblack): on three made stacks the program writes the bytes of the
   merge lane's own program, on card and processor.
2. MEASURED (`arms.py`): arms 1, 3 and 5 are the merge lane's arrays, 0 values off on the scarab and
   the dragonfly.
3. MEASURED (`arms.py`): arm 1, arm 2 and today without the layer are the glint lane's arrays, 0
   values off on all three. Arm 4 on the card is arm 4 on the processor, 0 values off on all three.

## Do the two switches agree in the code?

Yes. VERIFIED by reading. The guard keeps, for each site, the shot that shows the most of a thin lit
thing, and that shot's light. It reads each plane's green light and that plane's own noise. The rule
splits that noise in two for the merge's weights. On the card the guard's two steps are recorded
before the rule's step writes the noise anew. On the processor the rule writes its parts to its own
memory. So the rule changes nothing that the guard gathers. At the write the guard compares against
the merge's own light, and that is the light the rule made. So the guard then spares what the rule's
merge holds. That is what one wants.

## The measures

MEASURED: `table.py`, `cores.py`, `lost.py`, `veils.py`, `noise3.py`. Green light. The sharp shot is
one kept plane through the same finish without a layer. Last column: today without the layer, not
judged.

**Scarab** (311 glints)

| Measure | 1 | 2 | 3 | 4 | 5 | no layer |
| --- | --- | --- | --- | --- | --- | --- |
| Tops over the shot's, middle | 1.00 | 0.99 | 1.01 | 1.00 | 0.91 | 0.44 |
| Glints under 0.7 | 36 | 36 | 0 | 0 | 8 | 214 |
| 70 cores drawn at random, as shown: off the shot's colour, of 255 | 31 | 31 | 32 | 30 | 3 | 13 |
| Lost glint 4869,4976: light over the shot's | 0.28 | 1.03 | 0.28 | 1.02 | 1.02 | 1.03 |
| Price 4143,5224: soft spot over the shot's | 0.99 | 1.23 | 0.90 | 0.90 | 0.74 | 1.61 |
| Glint 4316,5044: top over the shot's | 1.01 | 1.01 | 1.01 | 1.01 | 0.35 | 0.14 |
| Places the layer spoils (`lost.py`) | 12 | 10 | 1 | 0 | none | |
| Single dark red px | 172 | 180 | 218 | 221 | 259 | 260 |
| Veils added / taken away | | | 0 / 31 | 0 / 32 | 0 / 27 | |

**Dragonfly** (1,086 glints)

| Measure | 1 | 2 | 3 | 4 | 5 | no layer |
| --- | --- | --- | --- | --- | --- | --- |
| Tops over the shot's, middle | 0.95 | 0.95 | 0.95 | 0.95 | 0.94 | 0.94 |
| Glints under 0.7 | 29 | 26 | 13 | 10 | 20 | 90 |
| 70 cores drawn at random, as shown: off the shot's colour, of 255 | 9 | 7 | 9 | 8 | 5 | 6 |
| Hair 1820,5552: detail over the shot's | 0.32 | 0.82 | 0.20 | 0.81 | 0.85 | 0.82 |
| Ridge 3155,4707: the same | 0.04 | 0.84 | 0.04 | 0.84 | 0.84 | 0.84 |
| Lost glint 3274,3108: light over the shot's | 0.41 | 0.85 | 0.40 | 0.83 | 0.83 | 0.85 |
| Price 2398,4743: soft spot over the shot's | 1.09 | 3.19 | 0.51 | 0.51 | 0.43 | 3.65 |
| Glint 1809,2686: top over the shot's | 0.87 | 0.87 | 0.87 | 0.87 | 0.44 | 0.46 |
| Glint 2661,3770 | 0.83 | 0.83 | 0.83 | 0.83 | 0.56 | 0.42 |
| Glint 2906,3739 | 0.76 | 0.76 | 0.78 | 0.78 | 0.50 | 0.50 |
| Places the layer spoils (`lost.py`) | 3 | 0 | 3 | 0 | none | |
| Single dark red px | 36 | 31 | 30 | 26 | 38 | 42 |
| Veils added / taken away | | | 9 / 11 | 9 / 11 | 9 / 11 | |

**Beetle** (497 glints)

| Measure | 1 | 2 | 3 | 4 | 5 | no layer |
| --- | --- | --- | --- | --- | --- | --- |
| Tops over the shot's, middle | 0.97 | 0.97 | 0.97 | 0.97 | 0.95 | 0.93 |
| Glints under 0.7 | 14 | 9 | 6 | 2 | 3 | 85 |
| 70 cores drawn at random, as shown: off the shot's colour, of 255 | 10 | 9 | 9 | 8 | 3 | 4 |
| Lit edge 5294,3247: detail over no layer's (see below) | 0.52 | 0.92 | 0.50 | 0.91 | 0.98 | 1 |
| Places the layer spoils (`lost.py`) | 0 | 0 | 0 | 0 | none | |
| Single dark red px | 62 | 65 | 56 | 58 | 37 | 55 |
| Veils added / taken away | | | 1 / 0 | 1 / 0 | 1 / 0 | |

**The review counts dim glints and colour otherwise** (`table4.py`): over the whole core and not the
top of 3 x 3 px, and the colour in linear light over all glints, not as shown over 70 cores. By that
the scarab's arm 5 has 24 dim glints, not 8: the top alone hides dim cores.

| By the review | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| Scarab: cores under 0.7 | 39 | 38 | 1 | 0 | 24 |
| colour off in the middle; cores off by over 25 | 41; 243 | 40; 239 | 43; 256 | 39; 236 | 2; 0 |
| Dragonfly: cores under 0.7 | 34 | 28 | 18 | 13 | 21 |
| colour off; cores off by over 25 | 6; 52 | 5; 34 | 6; 48 | 5; 29 | 2; 10 |
| Beetle: cores under 0.7 | 14 | 12 | 6 | 4 | 2 |
| colour off; cores off by over 25 | 31; 288 | 28; 269 | 31; 290 | 27; 265 | 1; 1 |

**The lit edge 5294,3247 does not speak for the guard.** It is held here against the picture without a
layer. Against the sharp shot today is the nearest (0.92, 0.84, 0.92, 0.82, 0.73, the review), and the
shot has a broad patch where the merge has a thin edge.

How far from the nearest cut edge: scarab 4869,4976 514 px, 4143,5224 559, 4316,5044 732. Dragonfly
hair 284, ridge 858, 3274,3108 739, 2398,4743 862, 1809,2686 273, 2661,3770 1,125, 2906,3739 1,107.
Beetle lit edge 369. The drawn places lie at least 499 px inside.

**Must-fail arms.** Glint cores cut to half: tops 0.74, 0.71 and 0.72. Twelve veils laid on today's
picture by hand: 12 of 12 found on each subject. `lost.py` gives the glint review's own counts, 3 and
0, 12 and 10, 0 and 0. Twice the noise by hand reads 3.7 to 4.2 times.

**The single dark red px** are most in arm 5. The review of the merge rule looked at them: they are
the grain of the sharp plane, and no eye finds them.

### Noise

Two folds of disjoint planes were asked for (`noise.py`, `noise2.py`). On the beetle they read 100
times a plane's noise in every arm, plain ground too. They read focus: its fine texture sits on few
planes. So `noise3.py` folds all planes twice, each time with fresh noise added by hand. 1 is the
noise that the injected model gives one plane. The noise that is really there is 0.43 of it on the
beetle (the review, `planenoise.py`): the figures compare arms and are not the picture's noise. Middle over the sites, before the finish, MEASURED:

| | core of a glint | filled from a shorter exposure | beside it | plain bright |
| --- | --- | --- | --- | --- |
| Beetle, today | 0.55 | 0.39 | 0.97 | 0.78 |
| Beetle, the rule | 0.56 | 0.57 | 1.35 | 0.79 |
| Scarab, today | 0.05 | 0.04 | 1.46 | 0.37 |
| Scarab, the rule | 0.46 | 0.53 | 1.72 | 0.37 |
| Dragonfly, today | 0.25 | 0.12 | 0.86 | 0.35 |
| Dragonfly, the rule | 0.35 | 0.42 | 1.29 | 0.35 |

The rule is noisier where a shorter exposure filled, and stays under one plane's noise. That is its
purpose: there it takes the sharp plane and not a mean of blurred ones. The layer changes nothing in
the merge. After the finish the figures of arms 3 and 5 lie within 30 % of each other, arm 5's mostly
lower.

## The blind judge

A fresh agent that knew no arm names saw 18 places a subject: single shot, and arms 1, 4 and 5 in a
hidden order. The places were drawn at random from those where the three differ by over four noises
(`places.py pick`, seed 1225; 91, 730 and 568 places). Its words: `judge-answers.json`; the count:
`pairs.py`.

| | rule, guard against today | no layer against today | no layer against rule, guard |
| --- | --- | --- | --- |
| Scarab | better 6, worse 2 | better 9, worse 2 | better 6, worse 2 |
| Dragonfly | better 5, worse 0 | better 7, worse 0 | better 5, worse 0 |
| Beetle | better 1, worse 0 | better 9, worse 1 | better 9, worse 1 |

The rest are alike. None of the 54 places lies on a veil, so these counts do not weigh the veils
against the gain. **The review's second blind look, 53 other places drawn by a rule, veils among them**
(`reviews/qf-glintrule/blind4-told.txt`), does not put arm 5 before arm 4:

| | arm 4 against today | arm 5 against today | arm 5 against arm 4 |
| --- | --- | --- | --- |
| Scarab, 16 | better 14, worse 0 | better 14, worse 0 | better 0, worse 2 |
| Beetle, 17 | better 11, worse 0 | better 10, worse 0 | better 0, worse 1 |
| Dragonfly, 20 | better 7, worse 5 | better 8, worse 6 | better 1, worse 2 |

So arm 5 against arm 4 is better at 1, worse at 5 and alike at 47. On the dragonfly today wins at all
four veils that were drawn. What the layer costs, in the first judge's words: glints tinted green or cyan that are
pale in the shot, edges swollen to square blocks. What arm 5 costs: scarab 4841,4459, a green glint
dimmed and split; scarab 4463,4444, a glint torn; beetle 4851,3526, a green speck shrunk and gone
orange-brown.

The twelve largest differences between arms 4 and 5 were looked at by me, with the names in sight:

- Scarab: arm 5 nearer the shot at 4081,4922 and 4367,4877 (a line of white px with the layer) and
  4441,4613 (an edge cut square). Arm 4 nearer at 4141,4500, 4299,4862 (small glints striped in arm 5)
  and 4201,5394 (a small glint lost in arm 5). Alike at the other six.
- Dragonfly: arm 5 nearer at 3131,3759; 3060,3488; 2836,3014 and 2831,3108 (boxes and steps with the
  layer). Arm 4 nearer at 2246,3707 (a red pattern goes flat pink in arm 5), 2048,4863 and 2176,4571
  (dark px in a white glint) and 2970,3611 (thin and red). Alike at four.
- Beetle: arm 5 nearer at 3898,3573 (steps), arm 4 at 4323,3273 (a ragged edge). Alike at ten.

## Three places that the guard's review added

MEASURED (`added.py`), by the measure of the lines: fine structure over the sharp shot's.

| Place | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| Beetle 4925,3714, blue line, in blue | 1.37 | 1.36 | 1.36 | 1.35 | 0.97 |
| Beetle 4671,3003, lit edge, in green | 0.32 | 0.93 | 0.32 | 0.93 | 0.93 |
| Dragonfly 3332,4087, gold glint, in green | 0.56 | 1.29 | 0.56 | 1.29 | 1.29 |

The layer overdraws the blue line and neither the guard nor the rule helps: the guard reads green
only. Without the layer it is right. The edge and the gold glint come back with the guard, with the
rule too. They lie 738, 443 and 681 px from a side. The review's harm search counts 3 to 0, 12 to 10
and 0 to 0 places for the guard under today's merge. Under the rule it is 3 to 0, 1 to 0 and 0 to 0.

## The veils

`veils.py` is a copy of the reviewer's `round3/truth.py`: the same limits, for three arms and three
subjects. The truth is the plane with the most fine detail at the place. One thing differs: the
colours of a plane are fitted on each subject's own shots. On the scarab his count is 2 patches worse
and mine is 4. The places and sizes on the dragonfly are his.

- **Dragonfly: nine veils in each arm with the rule, 4,297 px.** Eight are the review's: 2720,3514;
  1670,1956; 2826,3564; 2726,3584; 2824,3484; 1706,2590; 2690,2874; 2814,3428. The ninth is 2776,3206,
  and by eye it is no veil but a scale's edge that moves. The review's 2722,2874 reads 20 of 255 over
  the sharp plane here and falls under the limit of 25; it is a veil by eye. The layer and the guard
  change none of them.
- **Beetle: none that holds.** The measure lists one, 4345,4118 (200 px, 1,033 px from a side): 25 of
  255 lighter than the sharp plane, on a limit of 25, where today is 30 darker. **It is no veil** (the
  review): off the sharp plane in all the rule is 37 and today 42, the single shot says "nearer", and
  a blind judge puts the rule first there. The rule brings back fine scales that today smears flat,
  with a little too much haze. Its real faults on the beetle are 5062,3605, a turquoise haze (38 off,
  today 24), and 4185,3832, a gleam too bright (108 off, today 45). At 4042,3826 I saw a green smear;
  the review sees nothing.
- **Scarab: none**, and 27 to 32 of today's go.

| Off the sharp plane, of 255 | 1 and 2 | 3, 4 and 5 |
| --- | --- | --- |
| 2720,3514 | 13 | 50 |
| 1670,1956 | 18 | 55 |
| 2826,3564 | 16 | 54 |
| 2824,3484 | 25 | 51 |
| 2726,3584 | 11 | 60 |
| 2722,2874 | 17 | 42 |
| 1706,2590 | 31 | 65 |
| 2690,2874 | 26 | 58 |
| 2814,3428 | 33 | 64 |
| 2392,4741 | arm 1 13, arm 2 69 | 3 and 4 53, 5 57 |

**Dragonfly 2392,4741 is one place with three faults.** Today without the layer has a pale glow there,
52 lighter than the sharp plane. Today's layer covers it. The guard gives it back, 45: the yellow
blob. The rule takes the glow away and leaves purple. MEASURED (`holds.py`): the sharp plane, 61,
holds green 1,390, red 0.43 and blue 0.51 of it. No plane from 40 to 76 has green under 960. The
rule's picture has green 54. So the purple is green that is missing, not light that a plane has.

**Where a veil comes from** (`gaps.py`, MEASURED). At two of four veils looked at, a plane far out of
focus wins at a middle size. At 2826,3564 it is plane 48 at the fifth size: 10,860 DN there, 68 % of
it filled from a shorter exposure, against 944 in the sharp plane 81. At 1670,1956 it is plane 40 at
the fourth: 2,387 DN against 580 in the planes near focus. At 2720,3514 such a plane wins at the
finest size only (130: 9,131 DN, 62 % filled). At 2722,2874 there is none so plain. ARGUED: today the
large noise of the shorter exposure keeps such planes out. **The rule does not set a plane's noise
under the model on these stacks.** Its code would (VERIFIED by reading: `times_over` has no floor at
1). But the most frequent noise of every one of the 464 kept planes is 1.00 of the model's. The 0.43
of the review is the noise that is really there, not the noise the code is told. So a floor at the
model changes nothing here.

## Fine lines that the rule loses

Not asked for, found by `lost.py` with today's merge without a layer as the reference (MEASURED), then
looked at. Seven spots on the dragonfly read as lost with the rule. By eye four are better, not worse
(2705,3649; 2667,2587; 2949,4811; 2246,5251). **Three are real losses, in every arm with the rule:**
the thin white hair at 1844,5569 breaks up into red dashes (308 px from a side), an upright row of
beads at 2727,2656 fades, and the dark seam between two scales at 2745,2831 is gone. All three lie
beside bright light. The scarab has 26 to 32 such spots. Four were looked at, and the rule is the
better picture at each: the reference is torn there or holds a glow. The beetle has none.

## The square boxes

By eye the layer frames glints on the dragonfly in steps and boxes: 3131,3759; 3060,3488; 2836,3014;
2970,3611. Arms 1 to 4 all have them, arm 5 has none. The rule and the guard do not help. My figures
for it (`boxes.py`, and the ring in `cores.py`) do not see them, because they read the smallest glints
and the boxes stand round middling ones. So this price rests on the eye alone.

## The stripes at scarab 4316,5044

`winners.py`, MEASURED. The sharp plane is 136. Its core is two sites wide on the merge's half-size
grid: 54,565 and 29,228 DN. With the rule planes 134 and 136 win round it at every size, but at the
finest size plane 140 wins at the two brightest sites, plane 134 beside them and plane 138 next to
that. Fine detail from planes up to six apart lies in one glint: those are the stripes. The merge
keeps 18,760 DN of 54,565. Why plane 136 loses there is ARGUED: the core is filled from the shorter
exposure, so six times that noise is taken off its detail, and on two sites too little is left.

## K1 to K6

**K1. With the rule, what do the layer and the guard add over no layer?** The last tenth of the tops,
and three things less broken. Scarab tops 1.00 against 0.91 of the shot's, glints under 0.7 none
against 8; dragonfly 10 against 20, and three white glints keep their colour (1809,2686; 2661,3770;
2906,3739); beetle 2 against 3. They cost the colour of glint cores (30, 8 and 8 of 255 off as shown, 70 cores, against 3,
5 and 3) and boxes round glints. MEASURED (`table.py`, `cores.py`). By the blind judge no layer is
better at 6, 5 and 9 of 18 places and worse at 2, 0 and 1. ARGUED: so on none of the three does the
layer pay for itself.

**K2. Does the guard's price shrink with the rule?** Yes. The soft spot's light over the shot's falls
from 1.23 to 0.90 on the scarab, and the spot is gone by eye. On the dragonfly it falls from 3.19 to
0.51: the yellow blob is gone, and the rule's own purple patch is there in its place. MEASURED
(`table.py`). What the guard gives back is the merge's own light, and with the rule that light is
sharp. The places that the layer spoils against its own merge fall to 0 on all three with the guard,
from 1, 3 and 0 (`lost.py`).

**K3. Does the rule harm the beetle?** At two places, with the layer and without: a turquoise haze
over fine scales at 5062,3605 (today has a dark smear there, neither is right), and at 4185,3832 a
patch of 27 px that is 68 lighter than the sharp plane, today 32. 4345,4118, which the measure lists
as a veil, is not one: the rule is nearer the plane and the shot than today. The noise where a shorter
exposure filled goes from 0.39 to 0.57 of the model's for a plane, beside it from 0.97 to 1.35. MEASURED
(`veils.py`, `noise3.py`). No spot loses its fine structure (`lost.py`), and the judge saw arm 4 as
worse than today at no place and arm 5 at one of 18 (4851,3526).

**K4. One arm for all three?** No. By the first blind judge arm 5, the rule without the layer, loses
least on all three; by the review's second look arms 4 and 5 are alike (1 better, 5 worse, 47 alike),
and on the dragonfly today wins at the veils. The first judge: it is best or equal best at 9, 7 and 9 of 18 places, and alike to the others at 7, 11 and
8 places. Against arm 4 arm 5 still loses: on the scarab a tenth of the tops, 4316,5044, 4366,4817,
4463,4444 and 4841,4459; on the dragonfly the colour of the three white glints and dark px in white
glints (2048,4863; 2176,4571); on the beetle the speck at 4851,3526. Against today it loses the veil
places and three fine lines of the dragonfly. **By K6 it is no candidate for a default.** Of the arms
without a veil, arm 2 is better than arm 1 at the lines, the lost glints and the places the layer
spoils, and worse at its two soft spots, 2398,4743 and 4143,5224. The judge did not see arm 2.

**K5. What must a whole render show before arm 4 or 5 can be a default?** No veil added anywhere, on
every subject, by `veils.py` over the whole picture: today it would fail. Then: no line cut and no
glint lost (`lost.py`), no more glints under 0.7 than today, a subject that nothing was tuned on, the
owner's look at 100 %, and rule 51 times and memory. The one render that says most is the **dragonfly
with the rule and no layer**: its nine veils are there, and the ridge, the hair and the three glints
that are the price of no layer. ARGUED.

**K6, added by the root after the review of the merge rule and before these results were told: an arm
that adds a veil anywhere cannot be the candidate for a default.** Arms 3, 4 and 5 each add nine on
the dragonfly (MEASURED, `veils.py`). So none of them can. The one that the measure lists on the
beetle does not hold. Each can be one
photograph's recipe, with these veil places listed: dragonfly 2720,3514; 1670,1956; 2826,3564;
2824,3484; 2726,3584; 2722,2874; 1706,2590; 2690,2874; 2814,3428, the purple at 2392,4741, and the
lost lines at 1844,5569, 2727,2656 and 2745,2831; beetle 5062,3605 and 4185,3832.

## Owed

- Whole renders, rule 51 times and memory: none was made here.
- The veils (round 4 of the rule). The guard's round 2 with all colours: arms 2 and 4 again with it.
- A subject that nothing was tuned on. The guard was tuned on places in these windows.
- Smooth ground near glints: no window shows it far enough from its cut edges.

## Files

`fin.py` arms and places, `arms.py` the checks, `shots.py` sharp shots, `table.py`, `cores.py`,
`boxes.py`, `lost.py`, `added.py`, `veils.py`, `gaps.py`, `holds.py`, `winners.py`, `noise.py`,
`noise2.py`, `noise3.py`, `places.py` the draw and the sheets, `pairs.py` the judge's count,
`phone.py` the sheets in `pictures/`. Each has its command in its first lines. They read kept windows
and masters on this PC.
