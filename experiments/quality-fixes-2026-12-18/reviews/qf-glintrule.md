# Review of qf-glintrule: the merge rule with the glint layer and its guard

**Verdict: the record may merge after four mends of words. It holds no engine code. No arm with the
rule can be a default yet. That rests on the dragonfly alone: the "veil" of the beetle is no veil.**

2026-12-25. Read: `fc9ada2fe` on `impl/qf-glintrule`. Every picture is a preview of a place from one
kept window of each subject, never a whole render. Labels: MEASURED (I ran it), READ, ARGUED. Scripts,
logs and sheets are in [`qf-glintrule/`](qf-glintrule/). The finished arrays are the author's. The
arms: 1 today, 2 today with the guard, 3 the rule, 4 the rule with the guard, 5 the rule without the
layer. The guard is that of round 1, which reads green only.

## The recipe for each photograph today

| Subject | Arm | Look at these places |
| --- | --- | --- |
| Scarab | 5 | 4316,5044 (striped, dim); 4366,4817; 4201,5394 (a small glint mostly lost); 4299,4862 |
| Beetle | 5 | 5062,3605 (haze); 4185,3832 (a gleam too bright); 4267,3609 and 4851,3526 |
| Dragonfly | 2 | 2392,4741 (a yellow blob), and the boxes at 3131,3759 and 2960,3608 |

- **Scarab: arm 5 before arm 4, by little.** Three blind looks ask whether no layer is better than the
  layer under the rule: 13 to 4 (without the guard) and 6 to 2 for it, and mine 0 to 2 against it. Arm
  4 has no dim glint. Arm 5 has the right colour in the cores. The owner may well choose either from
  the sheet.
- **Beetle: arm 5 before arm 4, for the colour of the cores.** My judge saw them as alike at 16 of 17.
- **Dragonfly: arm 2 until the veils are cured.** Arm 4 or 5 wins at more places. But its veils are 30
  to 60 px wide, lie beside the brightest blue and can be seen at 100 %. This changes round 3's
  candidate for this subject. Arm 4 or 5 becomes the better recipe if somebody lays arm 2 back at the
  ten veil places and at the three lines of part B. ARGUED: that was not made.

## The claims

| Claim | Word | My figure |
| --- | --- | --- |
| Nine veils on the dragonfly | holds | nine by the measure, 4,297 px; one more place by eye |
| None on the scarab | holds | 0 added, 27 to 32 taken away |
| One on the beetle, 4345,4118 | **does not hold** | the rule is nearer the sharp plane there |
| Two weaker ones on the beetle | one of two | 5062,3605 is a haze; at 4042,3826 I see nothing |
| Three fine lines lost | holds | hair 0.80 to 0.49, beads 0.78 to 0.67, seam 0.31 to 0.22 |
| Arm 5 best by eye on all three | **not by my look** | arms 4 and 5 alike at 47 of 53, 1 to 5 |
| The rule better than today by eye | holds on two | scarab 14 to 0, beetle 10 to 0, dragonfly 8 to 6 |
| The layer costs the cores' colour | holds, stronger | part D |
| Beetle noise 0.39 to 0.57 | holds as a ratio | not the real noise, part E |
| Missing green at 2392,4741 | holds | part F |
| Three planes at 4316,5044 | holds | and the glint moves by one site between them, part F |

## A. The veils

`truth4.py` is round 3's `truth.py` with this lane's arrays, and each subject's own colours. All three
rule arms give the same picture of veils (MEASURED).

- **Beetle, arm 5: 16 patches. 12 nearer the sharp plane than today, 2 alike, 2 farther.**
- **4345,4118:** the rule is 25 of 255 lighter than the sharp plane, and the limit is 25. Today is 30
  darker, a flat dark hole where the shot has fine blue scales. Off the plane in all: rule 37, today 42.
  The single shot says "nearer". With the patch found by arm 3 or 4 the search counts no veil at all. My
  blind judge put the rule first there. So it is a haze in place of a hole.
- **Two real faults of the rule on the beetle.** 4184,3832, 28 px: 108 off, today 45. 5062,3604, 39 px:
  38 off, today 24. In linear light the rule has twice the green of the sharp plane at 5062,3605, and
  today 0.6 of it (`holds4.py`).
- **Dragonfly, arm 5: 53 nearer (10,715 px), 27 farther (5,760 px), 22 alike.** 2776,3206 counts as the
  ninth and is no veil by eye. 2722,2874 is one by eye and reads 20.
- **One more place, by eye only: dragonfly 3240,5550,** some 350 px from a cut side. Every rule arm lays
  white light with a purple rim over a bay that is dark in plane 72. Today has a green patch there, so
  the two are both wrong. The search does not list it.

![Plane 72, today, arm 4, arm 5](qf-glintrule/one-more-place.png)

## B. Lines

`thin.py` was fixed before any result: thin lit and thin dark things, the strongest of all kept planes
as the reference, lost when today keeps 0.6 of it and the arm under 0.3. Twelve lines were blurred by
hand in today's picture. It found 12, 11 and 12 of them.

| Against today | arm 2 loses, wins | arm 3 | arm 4 | arm 5 |
| --- | --- | --- | --- | --- |
| Dragonfly | 0, 5 | 10, 154 | 10, 155 | 16, 154 |
| Beetle | 0, 0 | 0, 56 | 0, 56 | 2, 58 |
| Scarab | 0, 0 | 2, 99 | 2, 98 | 3, 99 |

I looked at all of the lost ones but one, a neighbour of one that I saw. **None is a new loss of a
line through the rule.** Most are the torn edge of a glint or a scale in today's picture.
The three places that the author names are real, by eye in the sharp plane and by share (`three.py`). My
search does not list them, for its limits are coarser. Arms 3, 4 and 5 lose the same. So the rule does
it, and not the layer. The seam is already weak today.

![The three lines, then four that are not lost](qf-glintrule/lines-dragonfly.png)

**One more price of arm 5, not in the record: white glints turn thin and red also at 2960,3608 and
2981,3663.** The merge's own fault shows when the layer goes. The record's 2970,3611 is the neighbour.

## C. The blind look

The rule for the places was written first (`blind4.py`, seed 2512): from the veil search, from the
other patches of that search, from the lists of lines, from where arms 4 and 5 differ, and from all
glints. A fresh agent saw arms 1, 4 and 5 in a hidden order beside the sharp kept plane. 53 places and
6 checks. It found the three pictures that I had blurred and gave the same answer at the three repeats.

| Better, alike, worse | 4 against 1 | 5 against 1 | 5 against 4 |
| --- | --- | --- | --- |
| Scarab, 16 | 14, 2, 0 | 14, 2, 0 | 0, 14, 2 |
| Beetle, 17 | 11, 6, 0 | 10, 7, 0 | 0, 16, 1 |
| Dragonfly, 20 | 7, 8, 5 | 8, 6, 6 | 1, 17, 2 |

At all four dragonfly veils that were drawn, today wins. At 2744,2820 too. **Two limits.** My search
does not print the veils that the rule takes away. So the veil share holds added ones only, four of the
eight there are, and the dragonfly's count leans against the rule. And repeats could be recognised.

**Arms 2 and 3.** They would not change the order. Arm 3 is arm 4 with the layer's own harm left in:
ridge 0.06 for 0.91. Arm 2 is arm 1 with five things given back and one blob. So 4 stands over 3, and 2
over 1.

## D. The table, by my own measures

`table4.py`: kept is the green over the shot's own core px, not the top of 3 x 3 px. Colour is the
core's shares of red, green and blue in linear light, off the shot's, times 255. Cores cut to half and
red doubled by hand are both seen.

| | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| Scarab, 311: kept, middle | 1.00 | 1.00 | 1.01 | 1.00 | 0.91 |
| under 0.7 | 39 | 38 | 1 | 0 | 24 |
| colour off, and cores over 25 | 41, 243 | 40, 239 | 43, 256 | 39, 236 | 2, 0 |
| Dragonfly, 1,087: under 0.7 | 34 | 28 | 18 | 13 | 21 |
| colour off, and cores over 25 | 6, 52 | 5, 34 | 6, 48 | 5, 29 | 2, 10 |
| Beetle, 497: under 0.7 | 14 | 12 | 6 | 4 | 2 |
| colour off, and cores over 25 | 31, 288 | 28, 269 | 31, 290 | 27, 265 | 1, 1 |
| Ridge 3155,4707 | 0.06 | 0.91 | 0.06 | 0.91 | 0.91 |
| Hair 1820,5552 | 0.30 | 0.36 | 0.39 | 0.52 | 0.74 |
| Beetle edge 4671,3003 | 0.70 | 0.97 | 0.70 | 0.97 | 0.97 |
| Beetle edge 5294,3247 | 0.92 | 0.84 | 0.92 | 0.82 | 0.73 |

What differs from the record:

- **Scarab, arm 5: 24 glints under 0.7, not 8.** The top alone hides dim cores.
- **Beetle: the layer changes the colour of most glint cores**, 288 of 497 by over 25. The record reads
  10 of 255 at 70 cores, as shown. Its table should say that this is the display.
- **The hair is not whole with the guard**, by my measure: 0.36 and 0.52. Only arm 5 gets near.
- **5294,3247 does not speak for the guard.** The record holds it against the picture without a layer.
  Against the shot, today is the nearest. By eye the shot has a broad patch there and the merge a thin
  edge. 4671,3003 speaks for the guard, and so does the gold glint 3332,4087: plane 88 shows it.

## E. The beetle's noise

The method is sound for a ratio. It lays noise of the model's size on every plane twice and reads what
comes through. That is the injected model's noise, not the noise that is there. Three words of care:

1. **The real noise is 0.43 of the kept noise on the beetle**, in planes with their own shorter
   exposure and in planes that borrow, in filled light and elsewhere (MEASURED, `planenoise.py` of
   round 3, 13 pairs each). And the kept noise is the same for both, 8.0 times the long exposure's
   (`borrowed.py`). So the borrowed planes are not noisier. "About five times the model" is a scatter
   between two exposures, with shift and level in it, as in round 3.
2. The added noise lies on top of the noise already there. The fold chooses between planes that are
   noisier than in life. So the figure leans high.
3. When the choice flips, the difference holds focus too. That leans high as well.

**The rule does not take noise for detail on the beetle (MEASURED, `winners4.py`, with my own build).**
At filled sites the winner of the finest size lies over three planes from its neighbours at 5.3 % today
and at 0.5 % with the rule. Over five planes from the sharpest plane: 6 % and 3 %. A pull to noise
would scatter the winners. The winner borrows at 0.63 of these sites, and that looked bad. But the
sharpest plane borrows at 0.61 to 0.63 of them too: it is where the scales lie. On the scarab the rule
borrows at 0.27 to 0.32. So 0.57 is the price of taking the sharp plane.

## F. The two explanations

**2392,4741 (MEASURED, `holds4.py`).** Middle over a disc of 5 px, in the picture's colours: the rule
has green 508 DN, arm 5 432, today 1,265. The planes within 15 of the sharp one hold 1,477 to 4,760.
Red and blue stay near today's. So the green is missing and no near plane has that purple. The record's
54 is the worst of it: a 5 x 5 px mean falls under zero there. Its words hold.

**4316,5044 (MEASURED, my own build).** Holds. At the finest size plane 140 wins at the two brightest
sites, 134 beside and above them, 136 at the left. 138 comes two sites off. At the other sizes 134 and
136 win. The sharp plane 136 holds 54,565 and 29,228 DN there, noise 946. **One thing the record does
not say: in plane 140 the glint's top lies one site higher.** Detail of 140 laid at the core of 136 is
a slope where a top should be. So the stripes need two faults: the wrong plane, and light that moves
with focus. That it loses through six times the noise stays ARGUED.

## G. The idea for round 4 (not built)

`fourth.py` asked the kept planes. Detail counts when it is over twice the noise.

1. **At the finest size alone it parts them well.** Glint cores and the filled light of planes in focus
   show detail at 99 to 100 % of sites on all three subjects. Three veil planes show it at 12 %, 6 %
   and none.
2. **With the second size too it says yes everywhere.** In bright light any slope is over the noise.
   The test must use the finest size only, or hold detail against light.
3. **The null of 311 scarab glints is not fair alone.** They are small and steep. It needs the
   dragonfly's wide scales, the beetle, and the 27 veils that the rule takes away.
4. **What fools it:** other detail in the same far plane. In plane 48 as a whole half of the filled
   light passes. The speckled rim where filling begins, and a borrowed exposure 1 px off, can pass too.
5. **It cannot cure 2720,3514**, where the record finds the far plane at the finest size and no other.

## H. K4, K5 and K6

K4: no one arm for all three. K5: the record's list stands. The render that says most is the dragonfly
in arm 5, then the beetle: it must show the hazes of part A counted over the whole picture. Smooth
ground near glints cannot be judged in any window. K6 stands on the dragonfly.

**What changes elsewhere.** Round 3's verdict on the code and on the default stands. Its candidate for
the dragonfly changes from arm 5 to arm 2. The guard's verdict stands: one photograph's recipe, not a
default.

## Beside the brief: the fine drawing of the wing is missing in all five arms

At dragonfly 2960,3570 planes 99 to 108 show veins, hairs and scales. Every arm has a smooth blotchy
field there, and so has the whole render: it differs from the window by at most 1 of 255. MEASURED
(`master4.py`): fine structure 45 DN in plane 102, model noise 9, today 16. No arm changes it.

![The whole render, the window, six kept planes](qf-glintrule/wing-in-every-arm.png)

How much of the picture is so is only bounded. In squares of 32 px with real structure, today holds
under a quarter of the sharpest plane's at 9 % on the dragonfly, 13 % on the beetle, 25 % on the scarab
(`wiped.py`). That counts the edges of blurred light too, so it is an upper bound. The haze rule was
made for a fault of this kind. Whether it gives this place back was not tried.

## The sheets

The author's are true pixels: 96 crops developed again, 18 of a million values apart. The scarab's is
fair. The dragonfly's lacks two lost lines and the boxes. The beetle's is unfair to the
rule: it ends on 4345,4118 as "the largest veil". Mine, for the owner:
[scarab](qf-glintrule/scarab-for-the-owner.png), [dragonfly](qf-glintrule/dragonfly-for-the-owner.png),
[beetle](qf-glintrule/beetle-for-the-owner.png).

## Mends to the record

1. **The beetle's veil.** "In short", K3 and K6 must say: nearer than today by the plane and by the
   shot. Probe: `truth4.py beetle "rule, guard" own` prints `veils {}`.
2. **"Arm 5 best on all three"** needs the second look beside it. Probe: `blind4-told.txt`, arm 5
   against arm 4: 1 better, 5 worse, 47 alike.
3. **Core colour and dim glints:** say "as shown, 70 cores", and give the linear counts. Probe:
   `table4.py`: scarab arm 5 prints 24 under 0.7, beetle arm 1 prints 288 cores.
4. **5294,3247 is held against no layer, and noise 1 is the model's noise, not the real one.** Probes:
   `table4.py`, last lines; `planenoise.py beetle` prints 0.43.

## Not checked

No whole render, no times, no memory of a finish. Engine peaks of the four folds for the winners: 1.3 to
2.5 GB, on the processor. The guard's round 2. Smooth ground. The author's own
finish was not run again. The judge saw 3 times size, so a price of 1 px may be missed.
