# The shape of a glint, round 2: with the pit cure, after the glint layer, and on mended planes

**No. The pair (the pit cure's round 4 and this lane's form) does not beat switches that exist already.**
On a blind sheet of 28 places round 4 with `STREHL_GLINT_LAYER_RING=layer` and
`STREHL_GLINT_LAYER_RADIUS=8` gets 81 of 84 points, the pair without the glint layer 79.5, today 46.5.
The plan said: stop there. So there is no page for a builder.

**What the pair does better is hairs across a glint:** it holds seven of the nine made hairs that today's
merge holds; the picture as shipped holds three, and round 4 with ring and radius 8 holds none.

2026-12-25. All in replay on kept windows, no engine code changed, no render. Plan:
[`round-2/plan.md`](qf-glintshape/round-2/plan.md), fixed first and changed once, after the
[review of round 1](reviews/qf-glintshape.md) and before the figures it bounds. Every figure is MEASURED
here unless marked. "Layer" is the review's numpy version of the glint layer, without the restoration.

| Name | What |
| --- | --- |
| T | today's merge + the layer as shipped |
| R | round 4 + the layer with ring and radius 8 |
| P | the pair, no layer |
| PL | the pair + the layer as shipped |

## 1. What a person would see

[glints-and-hairs.png](qf-glintshape/round-2/glints-and-hairs.png): the four glints of round 1 and two
real hairs beside glints. Today: a square skirt, a combed glint, flat skin, a hair nearly gone. R, round 1
and round 2 are all near the sharp shot. R is the cleanest: at the third glint round 2 leaves a green rim
and a dark px, and beside the fifth row's hair a yellowish veil lies on the skin.

[made-hairs.png](qf-glintshape/round-2/made-hairs.png): four made hairs right across glints. R rubs them
out. Round 2 keeps the dark ones best, but with gaps, and lets one lit hair shine through.

## 2. Mended planes (the join of a glint's shots, `STREHL_HIGHLIGHT_EDGE=long`)

The window is round 1 of that mend (`judge/store/scarab-long`). Scarab only. 305 glints by the review's
rule. "Sharp" is the mended sharp plane here; held against the kept window's sharp plane the figures
move by 0.02 at most in area at 90 %, for the sharp plane's own areas (559 glints) stay at 1.00 (0.96 to
1.04) and its tops at 1.00.

| | Area over half its own top: middle, 90 %, over 1.5 | Top over the sharp plane's, middle | Failing tiles near glints, elsewhere |
| --- | --- | --- | --- |
| kept planes: today's merge | 1.45, 10.6, 49 % | 0.47 | 920, 349 |
| kept: round 4 | 1.50, 8.2, 50 % | 0.63 | 445, 138 |
| kept: the pair, P | 1.09, 1.43, 7 % | 0.97 | 60, 125 |
| **mended: today's merge** | **2.19**, 6.8, 63 % | **0.38** | 298, 355 |
| mended: round 4 | 1.13, 3.3, 29 % | 0.82 | 57, 129 |
| **mended: the pair, P** | **1.08**, 1.33, 6 % | **0.97** | 58, 120 |
| kept: T; R | 1.06, 1.23, 4 %; 1.06, 1.22, 2 % | 0.94; 0.94 | 262, 349; 68, 132 |
| mended: T; R | 1.06, 1.23, 3 %; 1.06, 1.22, 2 % | 0.94; 0.94 | 190, 356; 59, 129 |

- **The join's review is right on both facts I could check.** In the middle the mended fold's glints are
  wider by this measure (1.45 to 2.19), and it is their tops: 68 of 305 lose over a tenth of today's top.
  Its measure at fixed levels I did not repeat.
- **Yes, the form gives the mended glints their tops back:** 0.38 to 0.97 of the sharp plane's, 0.90 at
  the lowest 5 %.
- The thirteen: 1.6 to 2.7 with today's merge on mended planes (2.6 to 4.5 on kept ones), at most 1.30
  with the pair, up to 2.76 with round 4.
- **How much of the form's gain is left on mended planes?** Before the layer: the glint's own shape and
  top, nearly all of it. The texture round glints is no longer its gain: round 4 alone does as well (57
  failing tiles for 58). After the layer: little. T and R have the shape and top already, and R has the
  same tiles. What stays are two of the thirteen that T leaves at 2.0 and 2.5, one that R leaves at 2.3,
  and the hairs (told on kept planes only).
- Line I (sum under all planes, whole window) on mended planes: today 35 %, round 4 6 %, the pair 0.6 %.
  At 3950,3940 the last clamp writes 88 % today, 36 % with round 4, 0.3 % with the pair. On kept planes:
  94, 91, 0.7 %.

## 3. The new form

What changed against round 1. The first is the find of this round.

1. **Today's weights are left out.** A plane counts by its share alone. The weights differ by powers of
   ten from sample to sample; they picked one plane anew at each, and that tore rims, cut straight edges
   and brought the grain. The same shares without weights: 4 straight edges for 30 (scarab, 559 glints).
2. **A soft end.** The share over the greatest counts from a tenth on (round 1: from a half). Round 1
   needed the hard end only because of the weights. This is the third way the brief asked for.
3. **Averaging near the noise.** Outside cores a named plane's neighbours count with a width that goes
   from 0.7 to 1.2 planes as the light over the injected noise, v / sqrt(1.8 + 0.4 v), goes from 30 to 10.
4. **The site differences** as in round 4: the mean of all planes from 4 px up, at 2 px the smooth part
   taken away twice (its change C).
5. **A dip must also be dark in its own plane:** darker than the 9 x 9 samples round it, by 0.1 to 0.3 in
   the logarithm. Else the gap in focus between two glints reads as a hair.
6. **A hair across a core** (dark or lit): a plane 8 or more from the glint's own that is a top of evidence
   at 8 px, with 1.5 to 2.5 times what the glint's own plane has there.

**The four numbers that round 1's page left out:** the pedestal under the hair map's logarithm is 10 DN;
under the one of `lightest`, 20 DN; "lit" is today's green over 30 DN, and the lit middle is the median of
those; a soft core counts for the mask from a quarter, (c - 0.25) / 0.75.

Exact: `scripts/forms.py`, `T4(G, least=2, far=1, reach=16, a=.1, broad=1.2, inplane=(.1,.3),
rival=(1.5,2.5))` with power 0 in `scripts/pair.py`.

**Planes that count at 2 px,** middle, where the form acts outside cores: scarab 3.6 (today 3.8, round 1
1.1 by the review), beetle 2.8 (1.8). Drawn noise there over today's: 0.80 and 0.72. So the grain is under
today's now.

## 4. Both rules in one replay

- **My replay of round 4,** written from its page: 99 % within 0.097 DN of its reference (scarab), 37 of 5
  million px over 5 DN.
- **Where each acts.** The form acts on 0.62, 0.47 and 0.43 of the sites (scarab, beetle, dragonfly), the
  cure alone on a further 0.07, 0.08 and 0.06. Where both would act (0.55, 0.25, 0.20) the form's levels lie
  over the cure's, in full at the middle of its place.
- **The order matters.** Told on round 1's shares. The form over the cure: thirteen areas at most 1.32.
  The cure after the form, where the form's own sum still lies out of range: 2.89. The cure in today's places after the
  form: 3.02. The cure's planes undo the shape.
- **A flaw:** just outside the form's place the pair is not exactly the cure (99 % within 1.8 DN scarab,
  3.0 beetle, 11.6 dragonfly), for the coarse sizes of the form reach over the edge.

## 5. The lines

For P, before and after the layer where that differs. Bounds from the plan.

| Line | Bound | P | |
| --- | --- | --- | --- |
| P1 areas over 1.5, against T | not over T's | scarab **7 %** (T 4), beetle 2 (3), dragonfly 6 (6) | **FAIL** |
| P1 the thirteen | each 1.5 | 1.47 (T 3.67, R 2.83; PL 1.30) | PASS |
| P2 tops under 0.9 of T's | 1 % | **5.2, 1.2, 1.7 %** (PL 0, 0.2, 0.4) | **FAIL** |
| P3 nine hairs across a glint | over T's 3, at least 6 | 7 (R 0, **PL 0**) | PASS |
| P3 none that T holds under half | none | **one, lit: 0.51 to 0.42** | **FAIL** |
| P4 blind sheet over R | 3 points, more better than worse | **79.5 for 81; 2 better, 22 same, 4 worse** | **FAIL** |
| P5 failing tiles against R, near + elsewhere | not over | 60 + 125 (68 + 132), 5 + 28 (5 + 33), 49 + 143 (54 + 167) | PASS |
| K2 torn px no shot has | not over round 4's | 1.62 (1.83), 0.29 (0.79), 0.11 (0.32) % | PASS |
| J2 new weave the sharp plane has not | 1 % | 0 of 305, **5 of 421** (round 4 and T too), 0 of 483 | **FAIL**, by one |
| N1, N2 planes, noise | 2.5; 1.10, 1.50 | above; 1 px in 20: 1.19, 0.91; dragonfly not run (memory guard) | PASS |
| D2 drawn noise, darkest tenth | 1.10, 1.50 | 0.58, 0.88 scarab; 0.59, 0.78 beetle | PASS |
| A, B on the lane's list | 1.5; 0.9 | scarab 0.97; beetle **0.82** (1 of 317); dragonfly **0.74** (8 of 203) | **FAIL** B |
| C1 nine hairs, eighteen | 0.9 of today | **0.85** (hair 2: 0.76 to 0.64); 0.92 (round 1 0.58) | **FAIL**, PASS |
| C2 thin things | none under half, 5 % under 0.9 | **1 of 269; 9.7 %** (R 1; 4.8 %); beetle 0, 0 | **FAIL** |
| C3 real thin lines under 0.7 | 1 % | **1.5 %** (3 of 199; T and R 2.0); beetle 0.3 | **FAIL** |
| E straight edges, `edges.py` | 46 scarab, 38 beetle, 86 | 1 (R 3), 14 (R 12), 31 | PASS |
| I sum under all planes, where it acts | under 6 %; under today | 0.9, 0.4, 5.5 % | PASS |
| M1 the beetle's two pits | 0.9 | 1.00; **0.83** (round 4 0.94) | **FAIL** |
| M2 flat blocks mended | not under round 4 | 0.84 (0.59), 0.82 (0.81), 0.68 (0.54) | PASS |
| M4 ground | 0.1 DN | 0.072, 0.050; **R 0.204 on the beetle** | PASS |

**Inputs that must fail, run:** today without the layer (P1 49 %), the cure alone (P2 163 of 305), R (P3),
T (P4, P5), today (K2 3.45 %), columns turned by 6 % (J2 53 of 305), the noise at 1.5 times (D2 1.46). **Not
run:** line M3 (comb), line N (a second lot of made hairs) with its failing input, M4's placebo. I stopped
at P4's verdict.

**Hairs across a glint, one by one** (share kept: today's merge, T, R, P). Dark: 0.97, 0.26, 0.26, 0.94;
0.85, 0.44, 0.44, 0.93; 0.99, 0.77, 0.44, 0.88; 0.79, 0.25, 0.12, 0.89. Lit: 0.91, 0.27, 0.27, 0.54; 0.93,
0.87, 0.48, 0.58; 0.94, 0.51, 0.16, 0.42; 0.97, 0.23, 0.23, 0.52; 0.82, 0.13, 0.13, 0.13. So three of five
lit hairs are held, all of them just over the half. In the last one's own plane the hair has 0.15 of the
glint's evidence: nothing in this form can name it.

**The dragonfly.** Round 1's faults there are nearly gone: foreign light 0.961 % (today 0.960), clumps
0.19 (0.28), torn rims 0.77 (1.35), straight things 530 (528). Two of these are over today by a hair, so
line G fails by its letter. What stays wrong are tops in a row of small glints at 2732,3231, one
behind the other within 12 px, where one core takes its neighbour's light. See
[dragonfly.png](qf-glintshape/round-2/dragonfly.png).

## 6. Tried and dropped

- **A map of thin lines,** lit or dark, by contrast across in one plane: 148 straight edges, areas 1.64,
  and fewer hairs held (5). A blurred glint's rings are lines too.
- **Evidence at 8 px as a second test on named planes:** one glint at 2.74, lit hairs 0.32 to 0.41.
- **The rival plane without the core's limit:** 97 straight edges. At 4 planes' distance: 2.74.
- **Site differences limited to a share of the light, or left out:** new weave at 16 to 27 glints. The
  shots own these px, so there is nothing to cure (the review's point).
- **Lines J and K as first bounded.** A perfect picture fails them.

## 7. Open, and what would settle it

1. **The restoration after the merge.** No engine can render the pair, so no render settles it today. What
   can be rendered is the arm that won: **the scarab, whole, two masters**, both with the pit cure:
   (a) the layer's defaults, (b) `STREHL_GLINT_LAYER_RING=layer STREHL_GLINT_LAYER_RADIUS=8`. That shows
   whether ring and radius 8 hold after the restoration. The pair would first need a hook that hands a
   merged sum to the restoration with `STREHL_GLINT_LAYER=off`.
2. **R's own two debts,** before it is a default: it rubs out hairs across glints (0 of 9; the nine
   others, not over glints, fall to 0.40 of today), and it lifts the beetle's ground by 0.204 DN.
3. **If the form comes back,** the place for it is the hair map alone, used to keep the glint layer off
   hairs: dark hairs are held at 0.88 to 0.94. ARGUED, not tried.
4. **What a first read would have to leave beyond `PitRead`** (ARGUED): the brightest plane under a blur of
   one sample and which it is, the lit median, the darkest named light at 16 px, and the hair map with its
   plane. `now` at 64 px and `most` at 8 and 16 px are there. The hair map and the greatest share need the
   glint's plane first, so I see one read more than the cure has, with nine planes of light and evidence at
   hand. Today's weights are not needed.

## 8. How far to trust this

- One judge for the blind sheet, who had seen crops of the thirteen before. The marks were written to a
  file before the key was opened. R over P by 1.5 points is no difference; "P is not better" is what holds.
- The form was chosen on the scarab, on lists the review also used. Beetle and dragonfly were told once.
- Commands: `round-2/runs/c11.sh` to `c14.sh`, run from `scripts/`; tables in `round-2/tables/`. The
  review's scripts ran from a copy with only their paths changed.
- Python stayed under the guard of 5.7 GB, which ended two jobs of mine on the dragonfly.
