# Review of qf-glintshape: the glint-shape form of round 1

**Verdict: yes, worth a builder's time after a second round, but only if that round shows that the form
can take the place of the glint layer. As an addition beside the layer: no.** The form is real. It is no
trick of thirteen glints, and I rebuilt it from its page alone. But the lane judged it before the glint
layer, which is on by default and which does most of the same work.

**Corrected the same day** in [qf-glintlayer-hairs.md](qf-glintlayer-hairs.md): the second of the three
points below is wrong as written, and so are the counts of made hairs in answer 3. They come from a
measure that takes a swollen glint for a kept hair. In the engine's own masters the default layer cuts
no real hair through that I found, and blunts one. The first and third points stand.

Three things would sink it:

1. **Switches that exist come very near to it in the finished picture.** Round 4 of the pit cure, with
   `STREHL_GLINT_LAYER_RING=layer` and `STREHL_GLINT_LAYER_RADIUS=8`, gets 79.5 of 84 points on my blind
   sheet. Both rules together with the ring get 80.5.
2. **Hairs across a glint.** The glint layer cuts them today: of nine made hairs that the merge holds,
   three are left after it. The form alone keeps six. With the layer over it, two. So the form's best
   argument is lost if the layer stays.
3. **It merges by one plane over half the window.** That is inside the project's rule by the letter only
   (answer 7), it raises the grain, and it needs further reads of the stack. Nobody has looked at that
   cost.

2026-12-25. Reviewed: `impl/qf-glintshape` at `1a8841471`. Three kept windows, all in replay: no engine
was run, nothing was built. Labels: MEASURED (I ran it), READ, DERIVED, ARGUED. Scripts, logs, keys and
answers are in [`qf-glintshape/`](qf-glintshape/). Wherever "layer" stands below, it is the glint layer
as I wrote it from `glint-layer.rs`, without the restoration that follows it.

## 1. Do its figures hold? Yes (MEASURED)

`shape.py`, written from the section "The form" on the bench's replay. I had read the lane's scripts
before I wrote it.

| | The lane's | Mine |
| --- | --- | --- |
| scarab, green where it acts | | within 0.1 DN at the middle, 2.1 at 90 %, 40 at 99 % |
| A, thirteen areas, greatest | 1.30 | 1.30, and the same thirteen figures |
| B, least top over today's | 0.92 scarab, 0.94 beetle | 0.98, 0.94 |
| I, scarab and beetle | 3.6 %, 1.0 % | 3.4 %, 0.9 % |
| torn px at today's rims, scarab | 9.0 % (today 4.9) | 8.96 % (4.95) |

The page leaves four numbers out: the pedestals under its two logarithms (I took 20 and 10 DN), what
counts as "lit" (I took over 40 DN) and where a soft core ends (a quarter). "Lit" matters: on the beetle
my form acts on 0.42 of the sites, the lane's on 0.465. A builder needs these on the page. Commands:
`shape.py`, `cmpshape.py`, `lineb.py`.

## 2. A rule of the scene, or thirteen glints? A rule of the scene (MEASURED)

My glints: the brightest px of each 64 px cell over all planes, if over 8 times the lit middle. No test
of size, neighbours or clipping. None within 24 px of the thirteen. Area is what is joined to the top
over half of it.

| Window | Glints | Area over the sharp plane's, 50 and 90 %: today | Round 4 | The form | Over 1.5: today, form |
| --- | --- | --- | --- | --- | --- |
| scarab | 305 | 1.45, 10.6 | 1.50, 8.2 | 1.05, 1.36 | 49 %, 6 % |
| beetle | 421 | 1.00, 1.60 | 1.01, 1.38 | 1.00, 1.14 | 12 %, 1 % |
| dragonfly | 483 | 1.07, 1.56 | 1.07, 1.53 | 1.05, 1.26 | 11 %, 4 % |

The tops: none under 0.9 of today on the first two, one of 483 on the dragonfly (0.88). So line B's
failure is two neighbours in a list of 203, not a habit. Command: `judge.py`. All three windows were
seen by the lane; a fourth subject was not tried.

## 8. The glint layer: the answer that changes the others (MEASURED in replay, READ in `glint-layer.rs`)

The layer runs after the merge. It lays each glint over the picture from the planes that are sharp
there. I hold my version of it against the engine's own whole master of the scarab, kept by an earlier
lane and rendered with the haze rule and the ring switch, as mine here:

| Today's merge with the layer and its ring switch | My replay | The engine's master |
| --- | --- | --- |
| the thirteen areas | 1.07 3.07 1.06 1.05 1.09 1.08 3.00 1.30 0.86 1.11 1.34 0.85 1.05 | 1.00 3.59 1.05 1.05 1.06 1.04 2.97 1.16 0.91 1.30 1.82 0.81 0.88 |
| areas of my 305, 50 and 90 % | 1.06, 1.23 | 1.03, 1.22 |
| failing tiles near glints, elsewhere | 220, 343 | 221, 312 |

The square at 3960,4561 and the combed glint at 4137,4517 are there in both. The master has besides a
pale thin outline in the cores, from the restoration after the layer (READ: the lane qf-glintring). No
arm of mine shows it.

- **With the layer at its defaults three of the thirteen areas are over 1.5, not thirteen.** Of my 305,
  4 % and not 49 %.
- **What the layer leaves is round the glint:** a square skirt, rings, dark px, flat skin.

Tiles of 24 px in which the fine marks do not follow the sharp plane (alike or strength under a half):

| Scarab, of 4289 to 4295 tiles | Near glints | Elsewhere | Beetle, both, of about 6100 |
| --- | --- | --- | --- |
| today + layer (its defaults) | 262 | 349 | 159 |
| round 4 + layer | 89 | 136 | 38 |
| round 4 + ring | 81 | 136 | 38 |
| round 4 + ring, radius 8 | 68 | 133 | 38 |
| the form + layer, no cure | 59 | 195 | 71 |
| both rules, **no layer** | 68 | 127 | 32 |
| both rules + ring | 59 | 128 | 35 |

So in the finished picture the pit cure takes away nearly two failing tiles of three, and the form takes
about 40 more of 4290 on the scarab, six on the beetle. With the existing ring and radius switches the
form's own part shrinks to 14 tiles on the scarab and 3 on the beetle. On the dragonfly, whose joint
replay I did not make: 263 for the form and 215 for round 4, both with the layer. Commands: `layer.py`,
`master.py`, `up.py`, `tiles.py`, `halo.py`.

What the layer does **to the form's glints**: it draws the core once more from much the same planes.
Areas stay (1.06 at the middle, 1.22 at 90 %), tops fall from 1.00 to 0.95 of the sharp plane's, loose
px at the rims fall from 9.0 to 7.1 %. It adds nothing that the form needs, and it cuts the hairs
(answer 3). See [finished.png](qf-glintshape/finished.png).

## 3. The hairs (MEASURED)

**Real lines are not lost, they are won.** Lines found in the shots only, held at half their contrast or
more:

| | Lines | Today | Round 4 | The form | Today + layer | Round 4 + ring 8 | Both + ring |
| --- | --- | --- | --- | --- | --- | --- | --- |
| scarab, 3 to 14 px from a glint | 478 | 199 | 238 | 321 | 293 | 319 | 322 |
| scarab, on a glint or within 4 px, 6 planes or more from it | 223 | 67 | 107 | 212 | 191 | 213 | 215 |
| beetle, beside | 698 | 365 | 409 | 411 | 401 | 410 | 411 |
| beetle, on | 254 | 233 | 244 | 249 | 232 | 244 | 249 |

The form loses 4 and 2 of the scarab's that today holds, 1 and 2 of the beetle's. Of real bright lines
on a glint it holds 19 of 23 (today 6). Many of the dark ones are gaps between glints and not hairs; I
did not sort them.

**(These counts are withdrawn, see the correction at the top.) Made hairs right across a glint,** the
lane's twelve, of which today's merge holds nine: my form holds six: the four dark ones that can be
measured, at 0.70 to 1.00, and two of the five lit ones, at 0.54 and 0.57. The lane told this line on an
earlier number set (reach 12, `far` 4), not on the form it hands in; the result is much the same. **But
the shipped layer is the worse loser:**

| Held at half or more | Merge alone | + layer | + ring | + ring, radius 8 |
| --- | --- | --- | --- | --- |
| today | 9 | 3 | 1 | 0 |
| the form | 6 | 2 | 2 | 2 |

See [cross.png](qf-glintshape/cross.png). The eighteen hairs beside and over glints tell the same: least
over today 0.58 for the form, 0.70 for today + layer, 0.04 for the ring, under zero for radius 8. So
lines C and L must be read after the layer too, and the ring switch owes this test before it becomes a
default. Commands: `thinon.py`, `kept10.py`, `plantlayer.py`, the lane's `cross.py` and `hairtell.py`.

## 4. Torn rims and weave: counted, and mostly in the shots (MEASURED)

- **Torn rims.** At the very same px the sharp plane itself is torn at 9.76 %. The form reads 8.96 %. Of
  its torn values 83 % stand so in a shot; of today's, 31 %. Torn px that **no** shot has: today 3.45 %
  of the rim, the form 1.82, round 4 1.83. On the beetle 1.90, 0.59, 0.79. The rise from 4.9 to 9.0 is
  the shots' own sparkle come back, not damage. What I saw blind: loose coloured or dark px at 7 of 33
  places in the form, 3 of 33 in the sharp plane.
- **The weave.** By the same measure the sharp plane carries it at 230 of my 305 glints on the scarab,
  today at 229, the form at 242. New against today 24, and 20 of these are in the sharp plane too. In no
  crop did I see a weave.
- **So round 2's line K ("torn rims not over today") is a wrong line:** a perfect picture fails it.
  Bound instead the torn px that no shot has. The same for J, the new weave. Commands: `tornreal.py`,
  `weaveown.py`.

## 5. Two blind sheets (MEASURED; one judge, who had seen the lane's four crops)

Single crops of 64 px by lot, marks 1 to 3, answers in `who10.py` and `who11.py` before the key.

**Before the layer,** 33 places, 132 crops:

| Places | Sharp plane | Today | Round 4 | The form |
| --- | --- | --- | --- | --- |
| the thirteen (39) | 37 | 16.5 | 21 | 35 |
| ten glints by lot (30) | 28.5 | 22.5 | 24.5 | 27.5 |
| five lines near glints (15) | 11.5 | 9.5 | 11.5 | 14.5 |
| five plain places (15) | 15 | 14 | 15 | 14.5 |

Against today the form is better at 20, worse at one (by half a point, a plain place). At one glint a
stray thin yellow line stands beside it (4377,4897), which round 4 has not.

**After the layer,** 28 places, 112 crops: the thirteen, ten where the two best arms differ most, five
by lot.

| | Today + layer | Round 4 + ring | Round 4 + ring, radius 8 | Both + ring |
| --- | --- | --- | --- | --- |
| of 84 | 52 | 72.5 | 79.5 | 80.5 |
| the thirteen, of 39 | 21.5 | 32.5 | 36.5 | 38.5 |

Both rules beat radius 8 at three places (5107,5279, a clear win; 3915,4628; one on the beetle), lose at
two, and are the same at 23.

## 6. With the pit cure, or in its place? With it. The joint replay (MEASURED)

I agree with the lane, and its open point is settled: I ran both rules in one replay with round 4's own
sizes, not its finished picture (`joint.py`).

- **They do not fight.** Glint areas stay as with the form alone (1.04, 1.36). Failing tiles elsewhere
  on the scarab: 349 today, 195 the form, 138 round 4, **127** both. The beetle: 119, 66, 29, **27**.
- **The bad foreign light of the lane's stand-in (1.35 %) is not there:** near glints 0.17 % (today
  0.84), elsewhere 0.24 (0.33); the beetle 0.01 and 1.07 (0.01 and 1.18). It came from the stand-in.
- **I did not measure the ground and the beetle's two pits again** for the pair.

What round 2 must show, and its plan does not say:

1. Every line told **after the glint layer** as well, and with the layer **off** for the pair.
2. A fifth arm: round 4 + ring + radius 8. If the pair does not beat it by eye, stop.
3. The pair **without the layer** against today with it: glint shape, tops, the nine hairs. This is
   where it can win.
4. What the restoration does to such glints without the layer's split. This is the largest unknown. It
   needs a render.
5. K and J against the shots, not against today.

## 7. The project's rules (READ, MEASURED, ARGUED)

`AGENTS.md`: "A regularized selector is still a selector. Do not use raw per-band argmax as a merge
reference ... Keep the noise-gated averaging requirement"; ledger rule 4, with the owner's amendment:
the ban binds the engine that everybody gets.

- **By the letter it does not break them.** The gate stays in the formula. The core's plane is named
  under a blur, with four tests, and no plane is taken by a raw greatest at one size.
- **In effect it is a merge by one plane.** Planes that count at 2 px (one over the sum of squared
  shares), at the middle: in cores today 2.2, the form 1.0; where it acts outside the cores 3.8 and 1.1
  on the scarab, 1.9 and 1.0 on the beetle. The gate stands at 1 there in nearly every sample, so it
  averages nothing.
- **In a glint's core that is harmless** (ARGUED): the light stands far over the noise, and blurred
  discs are no second reading of a glint.
- **Outside the cores it is the rule's own subject.** 55 % of the scarab's window. The lane's grain of
  1.41 times today's, and line D2's failure, are this.
- **So for everybody's engine:** the core's rule may stand. The rest needs either an averaging of the
  named plane with its neighbours where the light is near the noise, or the owner's word. As a switch
  for one photograph it is allowed now.

## Not checked

The engine, the card's fold, time and memory of an engine; the restoration, Develop and the owner's
sizes; the dragonfly by my own form or as a pair; the lane's C1 on the nine hairs, C2, D2, E and G; the
ground and pits for the pair; how far the numbers can be moved before it breaks; a fourth subject; the
layer's level of the whole picture (mine is the window's). Radius 8 with the ring was never rendered:
this is a replay of the layer without what follows it. `thinon.py` counts gaps between glints as lines.
The made hairs were told on the scarab only.

Python's greatest peak was 3.58 GB, under the guard of 5.7. Three times a small job of some seconds ran
beside a longer one.
