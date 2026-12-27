# Review of `qf-scarabfine`: why the green scarab draws its finest detail weaker than its shots

> **THE DIAGNOSIS IS SOUND.** The engine's own fold says the same as the author's copy: planes 5 to
> 40 away from the sharp one take the fine drawing, at glints, and only on the scarab. It shows.
> `STREHL_PYRAMID_ONE_EXPOSURE=on` mends the dense glints and costs nothing against today's recipe.
> **Against the pit cure it is a trade, not a gain:** every large glint nearer, more of the faint
> skin farther. The newest scarab already has the cure. So one whole scarab with `on` is worth
> rendering, as a trial and as the source of the glints, and not as the new picture by itself.

Independent of the author; one round. Reviewed: commit ba791606a. No engine code, no build, no new
place of a stack, no whole render. Program: main 016109183. The kept windows were filled by older
builds, so every fold is a look. All arms here are my own folds. Figures are MEASURED unless marked.
Windows: scarab-1, -2, -3 (182 planes), the beetle (131), the dragonfly (151).

- **today**: haze rule on relative contrast, the ring as a layer.
- **cure**: today with `STREHL_PYRAMID_PITS=two-reads` and `STREHL_GLINT_LAYER_CONSERVE=3`.
- **on**: today with `STREHL_PYRAMID_ONE_EXPOSURE=on`.

## 1. The measure: sound, with two names to mend

`pairs.py`, `measure.py`, `wave.py`, `rims.py`. My form: windows of 64 px, eight bands of wave length,
the product of picture and two sharp shots over the product of the two shots.

| Input | Reads | Wanted |
| --- | --- | --- |
| flat, with grain | 0.00 | 0 |
| one shot | 1.00 | 1 |
| the shots drawn 1.10 times as strongly | 1.10 | 1.10 |
| grain of a whole shot added | no change | no change |
| the next cell | 0.00 | 0 |
| blurred by 0.7 px, long waves to short | 0.99 .95 .91 .84 .73 .56 .36 .21 | falling |

Today's finished picture, middle cell, by wave length in px:

| | 6.2 to 8.3 | 4.5 to 6.2 | 3.3 to 4.5 | 2.5 to 3.3 | 2 to 2.5 |
| --- | --- | --- | --- | --- | --- |
| scarab-1 | .96 | .99 | .99 | .96 | .94 |
| scarab-2 | .97 | .97 | .97 | .94 | .87 |
| scarab-3 | .95 | .95 | .94 | .91 | .91 |
| beetle | 1.17 | 1.22 | 1.28 | 1.41 | not used |
| dragonfly | 1.10 | 1.16 | 1.21 | 1.14 | not used |

The direction holds. The loss in the middle cell is somewhat smaller than the author's 0.84 to 0.87.
All cells together scarab-3 reads .86 .85 .82 .74 .59: the strong cells lose most.

- **"A wave of about 10 px" is not the filter's peak.** The old band peaks at 0.146 cycles a px, a
  wave of 6.9 px, not at 0.10. Weighed by the drawing that is there, half of its power lies over
  about 9 px (scarab 9.1, beetle 8.2). So "about 10" is fair for what it weighed.
- **"Under 1" is not "under 3 px a wave".** Half of its shared power lies in waves over 4.5 px.
  "The finest size" should be said with its waves.
- **Fooled upwards** at 2 to 3.3 px by the shots' own noise, if the picture holds it: the mean of two
  reads gives 1.07 to 1.15 on the scarab and 1.84 on the beetle. That is why "not used" stands above.
- **Fooled upwards** by a pair off best focus. The planes one further out read .79 to .90 on
  scarab-1 and .53 to .60 on the beetle, whose step is coarser. So part of the beetle's lead is a
  softer reference. The author says so too.
- **Fooled downwards** by rims of blurred light. Cells of rims alone read .79 to .87 at 2.5 to 3.3 px.
  The author's table in section 1 holds them; from section 2 on they are out.
- **New: in the finished picture the loss sits in the cells with clipped light.** At 2.5 to 3.3 px,
  cells without and with clipped px: 1.06 and .85, 1.08 and .79, .98 and .80.

## 2. The cause: it holds in the engine, and only on the scarab

`engine.py`: the ENGINE's own fold of chosen planes, three centres a window. The author's test was a
copy in numpy, in one window. (The copy is VERIFIED only from his log: 0.05 DN off at most.)
Waves of 4.5 to 6.2 px, before the finish, middle cell / all together:

| Planes folded | scarab-3, 144 cells | scarab-2, 136 cells | beetle, 398 cells |
| --- | --- | --- | --- |
| all | .68 / .28 | .79 / .39 | 1.03 / .90 |
| within 4 of the sharp one | .87 / .78 | .92 / .77 | 1.04 / .90 |
| 5 to 40 left out | .87 / .78 | .93 / .78 | 1.04 / .91 |
| 2 to 4 left out | .70 / .26 | .84 / .35 | 1.04 / .95 |
| over 40 left out | .68 / .28 | .77 / .38 | 1.04 / .90 |
| sham: as many, over 25 away | .68 / .28 | .79 / .39 | 1.03 / .91 |

The kill test does not kill it. The beetle, asked for by the brief, shows no such loss at all, so it
is no law of the merge. It is what happens under this light. The status block says "planes 4 to 40",
the body "5 to 40"; the second is right.

**The DERIVED part is confirmed.** The author derives that far planes win where the sharp one is
clipped. `on` acts on just that. Merge only, 4.5 to 6.2 px, cells with clipped light:

| | today | cure | on |
| --- | --- | --- | --- |
| scarab-3 | .21 | .32 | .85 |
| scarab-2 | .26 | .35 | .88 |
| scarab-1 | .31 | .50 | .89 |

Cells without clipped light stand at .92 to .96 in all three.

After the finish little of this is left in the middle cell (.92 .93 .93 on scarab-3): the glint layer
hides it. All together it still shows: .84 .89 .94, and .85 .89 .94 on scarab-2; scarab-1 is .96 in
all three. Anyone who reads the middle cell alone will think that `on` does nothing.

Not measured again: the caps, the kernels, the placement, and which levels of the pyramid lose it.

## 3. Does it show? Yes, at glints

**A deck can decide this pair.** The author left `judge` out because it cannot decide a sharpening.
These arms have the same finish, and `judge` finds today 0.99, the cure 1.00 and `on` 1.00 times as
strong as the shots.

I read four decks. I am **not a fresh reader**: I had seen six named places and knew what the
switches do. The author's eight places were kept out of the first deck. I passed all 44 hidden checks.
`on` nearer to the single shots / alike / farther; what was "alike by numbers" and not shown is
counted as alike:

| Deck | by lot | largest | flat dark | ground | picked |
| --- | --- | --- | --- | --- | --- |
| scarab-3, against today | 4 / 6 / 0 | 6 / 0 / 0 | 0 / 4 / 0 | 0 / 2 / 0 | 3 / 9 / 0 |
| scarab-3, against the cure | 1 / 8 / 1 | 6 / 0 / 0 | 0 / 3 / 1 | 0 / 2 / 0 | 0 / 7 / 5 |
| scarab-2, against the cure | 1 / 6 / 3 | 6 / 0 / 0 | 0 / 3 / 1 | 0 / 2 / 0 | 2 / 7 / 3 |

By lot a coin does as well in 12 %, 100 % and 62 % of cases. So the blind reading proves nothing by
lot. It proves the largest places: 18 of 18 nearer with `on`. All are dense glints, torn, ringed or
swollen without it. Picked dark skin was alike against today. Most losses against the cure are faint
points and threads on skin that are gone.

By the bench's numbers, cells nearer and farther by over a quarter of the noise:

| | all | without the cells that are mostly glint |
| --- | --- | --- |
| scarab-3, `on` against today | 394 and 43 of 1,845 | 226 and 30 |
| scarab-3, `on` against the cure | 154 and **594** of 1,844 | 88 and 559 |
| scarab-2, `on` against the cure | 280 and **500** of 1,452 | 169 and 439 |

A copy of every deck, unread, lies beside mine for a fresh reader.

## 4. The price of `on`: none against today, some against the cure

`arms.py`, `analyse.py`, `veils.py`, `sheets.py`, and the bench's `price`, in all three windows.

**The author's dark ring is an artefact of its reference.** His 2.5 to 3.6 % counts px under half of
today's merge before the layer. That merge holds the very glow that `on` takes away. Held against the
two sharp shots, px in the ring 3 to 8 px off a glint with under half the light of both:

| | today | cure | on |
| --- | --- | --- | --- |
| scarab-3 | .09 % | .02 % | .08 % |
| scarab-2 | .19 % | .09 % | .19 % |
| scarab-1 | .27 % | .05 % | .28 % |

And px there with over twice the light of both: .49 .21 .09 %, .99 .37 .07 %, .23 .10 .11 %.

- **Glints.** Light against the shots, today, cure, on: .952 .972 .987; .960 .979 .991; .987 .992 .990.
  Tenth lowest of the clipped px: .574 .702 .776; .535 .674 .773; .792 .801 .808. The cores come nearer.
- **Colour of glints: UNVERIFIED.** No way back from the master to the camera's red and blue is good
  enough: the author's is off by 25 % in red and 71 % in blue at the middle, mine by 3.6 and 10 %,
  since the finish holds colours at 0. Green is exact in both, so his figures stand.
- **Grain** in plain dark cells: .039 .036 .040; .037 .034 .037; .264 in all three. No price.
- **Dark skin's level.** Highest hundredth of the plain dark cells over today: +0.24 DN (scarab-3),
  +0.60 DN and 0.90 at most (scarab-2). The author's window is the mild one.
- **Black ground.** `price`: within the line of 0.1 DN on scarab-3 and -2. On scarab-1 +0.13 DN in blue
  at the edge. After Develop 0.02 of 255 at most, also when 2 stops brighter 0.04.

The bench's `price`, `on` against another arm:

| | cells lost / back / newly | new light, new dark | glints dimmer / brighter | dark rims |
| --- | --- | --- | --- | --- |
| scarab-3, today | 414 / 220 / 0 | 0, 2 | 0 / 609 | 2 |
| scarab-2, today | 319 / 223 / 0 | 0, 2 | 1 / 402 | 3 |
| scarab-1, today | 141 / 111 / 0 | 0, 2 | 0 / 138 | 4 |
| scarab-3, cure | 324 / 164 / 8 | 0, 7 | 71 / 540 | 39 |
| scarab-2, cure | 257 / 183 / 6 | 1, 8 | 27 / 366 | 18 |
| scarab-1, cure | 94 / 75 / 8 | 0, 16 | 17 / 115 | 32 |

**Slabs and veils.** No blue veil was found by eye. `on` lays almost nothing that today does not: one
piece of light over 60 px on scarab-3, one on scarab-1, none on scarab-2, 11 DN at most. But it
**keeps today's false patches**, which the cure takes away: 12, 20 and 6 pieces of light, up to 99
DN, and over 130 pieces
of dark a window. By eye, 2 stops brighter, they are flat yellow or grey slabs with hard edges on skin
between glints: scarab-3 at 4267,2700, 3471,2563 and 3972,2460; scarab-1 at 4328,5297 and 4520,4609;
scarab-2 at 2162,3120. Before the lift one has to look for them.

## 5. `on` against the pit cure, and "both by a mask"

Away from glints (over 10 px), distance from the shots in noises, today, cure, on: 2.57 1.96 2.55;
3.04 2.43 3.01; 3.29 2.17 3.23. The cure mends the skin, `on` leaves it as it is today. The cure costs
a little at waves of 2 to 2.5 px where nothing is clipped (scarab-2 .90 against 1.12).

**"Both by a mask" is honest, and it works, but not for nothing.** `mix.py` lays `on` over the cure
where a glint stands and the two part, with a soft edge, on 4 to 5 % of the window:

| Scarab-3 / scarab-2 | cure | on | both | the mask moved by 200 px |
| --- | --- | --- | --- | --- |
| clipped cells, together, 4.5 to 6.2 px | .89 / .89 | .94 / .94 | .94 / .94 | .89 / .90 |
| their distance from the shots, mean | 11.2 / 12.5 | 9.9 / 11.0 | 9.7 / 10.6 | 11.3 / 12.1 |
| other cells, the same | 2.30 / 2.43 | 2.45 / 2.59 | 2.32 / 2.38 | 2.30 / 2.42 |

Blind, scarab-3, both against the cure: largest 6 / 0 / 0; by lot 0 / 10 / 0; at the eight worst
places of the mask's own edge 2 / 4 / 2. I saw no line along the edge. The two losses are what the
mask brings over from `on`: a hair turned violet with flat holes (3185,2315) and a small false patch
(3832,2517). So the danger is not the seam but the mask's reach: it must keep to glints and off
hairs. The bench's `seam` could not tell: over half of the edge lies beside bright light and is left
out. By numbers 144 cells nearer, 144 farther. The mask was made and judged on the same windows.

## 6. The hand-written list: calls missed

- `price(w, before, after)` exists. The author asks for it by that name.
- `fold(w, planes=...)` is the engine's arm for `near.py`, and its page says so.
- `sheet(..., w=w)` lays planes and merges in one light: `crops.py`.
- `noise_in` reads grain.
- `judge` can decide these arms.
- `drawing` takes such pictures in the camera's colours, but has one band.

Truly missing: strength by wave length, glints left out, the finish without its restoration, the
restoration's gain, shifts between planes, many arms in one call. I missed most: strength by wave
length, a way back from a master to the camera's light, and a `seam` that can read among glints.

Prior evidence that the record does not cite: `qf-joinblack.md` ran the same rule on 24 places of the
scarab: 13 better, none worse, single dark px in red from 172 to 218.

## 7. Should a whole scarab be rendered with `on`?

**Yes, one, as a trial for this photograph**, with today's recipe otherwise. Untimed, never a default.
Do not put it in place of the picture with the cure: it would give back the dense glints and lose
faint skin over more cells than it mends. Lay it over the cure by a mask at glints, and compare the
three.

What to look for in it:

1. Dense glints: separate, without rings, and white in the core.
2. Hairs beside glints: violet, or with flat holes.
3. Flat yellow or grey patches with hard edges on skin and in gaps, 2 stops brighter.
4. Blue veils in dark gaps, seen on the dragonfly by another lane. None in these three windows.
5. Faint points and threads on dark skin, against the cure.
6. The bare ground at the outline, in blue.
7. Dark rims round glints, against the cure.

## 8. What is unverified

- The colour of glints. The whole picture. A developed and exported print at the owner's sizes.
- A fresh reader's answers. All blind counts are mine.
- `on` on the beetle and the dragonfly.
- The author's figures on caps, kernels and placement, and "unsharpened over 4 times the body" as the
  reason for the finish's small lift. My clipped and unclipped cells agree with it.
- The resampler and what the gather costs. No kept window can show it.

## 9. Run it again

From `qf-scarabfine/` beside this file (the reader's `probes/`), with `OPENBLAS_NUM_THREADS=4` and `OMP_NUM_THREADS=4`. `rv.py` holds the paths.
`pairs.py`, `measure.py`, `wave.py` and `rims.py` give section 1, `engine.py` section 2, `arms.py`
then `analyse.py` and `veils.py` section 4, `mix.py` section 5. `decks.py` and `deckmix.py` make the
decks, `read1.py` to `read4.py` hold my answers. `sheets.py` makes `faults-*.png`. The logs lie in
`out/`. The large arrays were deleted; `pairs.py` and `arms.py` make them again.
