# Why the green scarab draws its finest detail weaker than its own shots

> **Status, 2026-12-27: diagnosis, reviewed ([the review](reviews/qf-scarabfine.md)): the diagnosis
> is sound, with corrections. No engine code, no build, no new place of a stack, no whole render.**
> Figures marked *review* are the reviewer's.
>
> The loss is in the merge, and the finish hides part of it. In the merge, planes 5 to 40 away from
> the sharp one take part in the two finest sizes. On this subject they win where the sharp plane is
> clipped, at glints. The finish then lifts the scarab by 2 % where it lifts the beetle by 14 %. It
> shows at native scale: dense glints are smeared into rings. `STREHL_PYRAMID_ONE_EXPOSURE=on` gives
> them back. **Against the pit cure, which the newest finished scarab already has, it is a trade and
> not a gain.**

What the review corrected, each mended below:

- The old "finest band" peaks at a wave of 6.9 px, not at about 10.
- The loss in the middle cell is somewhat smaller than the 0.84 to 0.87 of section 1.
- Part of the beetle's lead is a softer reference.
- The planes that cost are 5 to 40 away, not 4 to 40; and it holds in the engine's own fold, not
  only in the numpy copy.
- The dark ring in the price of `on` came from its reference. Against the shots there is none.
- `on` against the cure: the largest glints nearer to the shots, more cells of skin farther.
- `on` lifts some plain dark cells more than scarab-3 showed.
- "Both by a mask" works if the mask keeps to glints and off hairs.
- `judge` can decide these arms, and four calls of section 8 were there already.

Lane `impl/qf-scarabfine`, row `qf-scarabfine-2026-12-26`. Scripts and crops: `qf-scarabfine/`.
Figures are MEASURED by the command beside them unless marked. Places are upright px of the full
picture. Program: main 016109183, never built here. The kept windows were filled by older builds, so
every fold is a look and no proof of that build. The scripts hold the paths of the kept windows and
write to G:.

Windows: `scarab-1`, `-2`, `-3` (182 planes), `beetle` (131), `dragonfly` (151). `scarab-3` was
filled with the recipe of today's whole render, so most arms were run there. "Today" is that recipe:
haze rule on relative contrast, ring as a layer, site hits rejected. The scarab's newest finished
picture has the pit cure on top of this.

## 1. The measure, and what makes it fail

In each 40 px cell the two neighbouring planes that share most drawing are the reference. A
picture's strength is its product with the two over the product of the two with each other, in light
where the noise is 1 everywhere. Noise that the picture has alone falls out. 1 means "draws as
strongly as a single shot". Two figures: the middle cell, and all cells together (the strongest
cells rule that one).

**The names of the sizes matter.** The "finest band" of the 0.91 to 0.95 that began this lane, here
the *old band*, peaks at 0.146 cycles a px, a wave of 6.9 px (*review*; this record said 10).
Weighed by the drawing that is there, half of its power lies in waves over about 9 px (*review*). It
is not the finest detail. The other bands are named by the blur in px that takes them away, and not
by a wave: *1 to 2* peaks at a wave of 5 px, *2 to 4* at 10 px. *Under 1* is all that is finer, and
half of its shared power still lies in waves over 4.5 px (*review*). The scripts call the old band
`review`.

`python -B shots.py <window>`, `first.py <window>`: the old figures again, middle cell, whole
render's finished master, all real cells.

| | under 1 | 1 to 2 | 2 to 4 | old band |
| --- | --- | --- | --- | --- |
| scarab-1 | 0.87 | 0.92 | 0.94 | **0.93** |
| scarab-2 | 0.84 | 0.91 | 0.95 | **0.93** |
| scarab-3 | 0.85 | 0.92 | 0.96 | **0.93** |
| beetle | 1.21 | 1.11 | 1.05 | **1.09** |
| dragonfly | 1.05 | 1.05 | 1.04 | **1.04** |

So the three old figures are repeated. In *under 1* the scarab is weaker still, but this table holds
cells that are rims of blurred light, which read too low. Without them, by wave length, today's
picture at the middle cell (*review*):

| Wave, px | 6.2 to 8.3 | 4.5 to 6.2 | 3.3 to 4.5 | 2.5 to 3.3 | 2 to 2.5 |
| --- | --- | --- | --- | --- | --- |
| scarab-1 | .96 | .99 | .99 | .96 | .94 |
| scarab-2 | .97 | .97 | .97 | .94 | .87 |
| scarab-3 | .95 | .95 | .94 | .91 | .91 |
| beetle | 1.17 | 1.22 | 1.28 | 1.41 | |
| dragonfly | 1.10 | 1.16 | 1.21 | 1.14 | |

**So the loss in the middle cell is somewhat smaller than 0.84 to 0.87.** The strong cells lose
most: all together scarab-3 reads .86 .85 .82 .74 .59 (*review*).

Controls, scarab-3 (`first.py`), sizes in the same order:

| Input | reads | wanted |
| --- | --- | --- |
| flat, no drawing | 0.00 0.00 0.00 0.00 | 0 |
| flat, grain of a whole shot | 0.00 0.00 0.00 0.00 | 0 |
| master and grain of half, of a whole shot | 0.85 0.92 0.96 0.93, both | as without |
| the mean of the two shots blurred by 0.4 px | 0.94 0.97 0.99 0.98 | less |
| by 0.7 px | 0.59 0.81 0.93 0.87 | less |
| by 1.0 px | 0.38 0.67 0.86 0.76 | less |
| the next cell | 0.00 0.00 0.00 0.00 | 0 |

**How it can be fooled.**

- Upwards, by the reference shots' own noise if the picture holds it: one shot alone reads 1.01 on
  the scarab, 1.09 on the beetle at the finest size.
- Upwards, by a pair that is not at best focus. The planes one further out read 0.80 on the scarab,
  0.62 on the beetle and 0.89 on the dragonfly at the finest size. DERIVED: a merge that took the
  true peak could read up to 1.03, 1.06 and 1.015 there. So part of the beetle's lead is its coarser
  step, which makes a softer reference. The review finds the same: .53 to .60 there on the beetle,
  .79 to .90 on scarab-1.
- Upwards, by any sharpening. It says how strongly, never how well.
- Downwards, by the rims of blurred light, which look sharp: such cells alone read .79 to .87 at
  waves of 2.5 to 3.3 px (*review*). From section 2 on, cells are left out whose shared drawing 10
  planes away is still a quarter of the best. That moves scarab-3 from 1,279 to 1,063 cells.
- **It cannot see the gather.** The kept planes are past it, and they are the reference. What the
  gather costs is common to both sides. The resampler acts there too, so no resampler could be
  tried.

## 2. Which step loses it

**The steps in order**, middle cell (`arms.py`, `score.py`):

| Old band, but for the second | scarab-3 | -3, under 1 | scarab-2 | beetle | dragonfly |
| --- | --- | --- | --- | --- | --- |
| a sharp plane alone | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| the merge | 0.89 | 0.82 | 0.83 | 1.01 | 0.96 |
| and the glint layer | 0.93 | 0.85 | 0.93 | 1.00 | 0.96 |
| and the restoration: today | **0.95** | 0.89 | 0.95 | 1.14 | 1.06 |

All together, the scarab's merge has 0.41 of the drawing and the finished picture 0.88: in the
strong cells, those with glints, the merge loses more than half, and the glint layer gives most of
it back. Cells that the layer does not touch are few on the scarab (21 of 1,063) and stand at 1.00
today.

**In the merge it is the far planes at the fine sizes.** `near.py scarab-1`, a copy of the merge in
numpy that is within 0.0005 DN of the engine at 99 % of the values and 0.05 DN at most. Planes far
from the cell's sharp one are taken out. Merge only, before the finish, 320 cells:

| Planes kept | under 1 | 1 to 2 | 2 to 4 | old band | old band, all together |
| --- | --- | --- | --- | --- | --- |
| all, as today | 0.71 | 0.77 | 0.81 | 0.79 | 0.44 |
| within 40 | 0.72 | 0.78 | 0.83 | 0.80 | 0.44 |
| within 16 | 0.80 | 0.85 | 0.89 | 0.85 | 0.47 |
| within 8 | 0.86 | 0.90 | 0.93 | 0.91 | 0.74 |
| within 4 | 0.91 | 0.94 | 0.96 | 0.95 | 0.87 |
| the sharp two only | 1.00 | 1.00 | 1.00 | 1.00 | 0.94 |
| within 8, at samples of 2 and 4 px only | 0.86 | 0.91 | 0.93 | 0.92 | 0.76 |
| within 8, from samples of 8 px up only | 0.72 | 0.77 | 0.81 | 0.79 | 0.44 |

**It holds in the engine.** The reviewer folded chosen planes with the engine itself, in three
windows. Waves of 4.5 to 6.2 px, before the finish, middle cell / all together (*review*):

| Planes folded | scarab-3 | scarab-2 | beetle |
| --- | --- | --- | --- |
| all | .68 / .28 | .79 / .39 | 1.03 / .90 |
| within 4 of the sharp one | .87 / .78 | .92 / .77 | 1.04 / .90 |
| 5 to 40 left out | .87 / .78 | .93 / .78 | 1.04 / .91 |
| over 40 left out | .68 / .28 | .77 / .38 | 1.04 / .90 |
| sham: as many, over 25 away | .68 / .28 | .79 / .39 | 1.03 / .91 |

The beetle has no such loss. So it is no law of the merge, but what happens on this subject under
this light.

So the weights at the two finest levels lose it, not the coarse ones (the levels by the copy only).
Planes 5 to 40 away take 0.16 of the 0.21, planes 2 to 4 away the rest. A plane more than 40 away
does nothing. The last clamp is a small part: without it the merge of scarab-3 gains about 0.02, and
draws 23 % that no shot has.

**The other arms**, scarab-3, finished as today; how much of the missing 5 % (old band) each
gives back. The last column leaves every glint out, 10 px round it (`skin.py`, 351 cells, all
together).

| Arm | under 1 | 1 to 2 | 2 to 4 | old band | all together | of the 5 % | skin, together |
| --- | --- | --- | --- | --- | --- | --- | --- |
| today | 0.89 | 0.94 | 0.97 | 0.95 | 0.88 | | 0.45 |
| pit cure, two reads | 0.89 | 0.95 | 0.98 | 0.96 | 0.92 | a fifth | 0.61 |
| one-exposure rule (`on`, `untied`) | 0.89 | 0.94 | 0.97 | 0.96 | 0.95 | a fifth | 0.93 |
| glint caps at 16 | 0.90 | 0.96 | 0.98 | 0.97 | 0.90 | two fifths | 0.45 |
| glint caps at 64 | 0.95 | 0.98 | 0.99 | 0.98 | 0.92 | three fifths | 0.45 |
| pit cure and caps at 64 | 0.97 | 1.00 | 1.00 | 1.00 | 0.97 | all | 0.61 |
| the rule and caps at 64 | 0.98 | 1.00 | 1.00 | 0.99 | 0.99 | four fifths | 0.93 |

(The two rows "glint caps" alone are of 1,279 cells; today reads 0.87 0.93 0.97 0.95 there.)

- `on` and `untied` read the same here to 0.01.
- **The middle cell hides what `on` does**, for the glint layer covers the loss there. At waves of
  4.5 to 6.2 px today, cure and `on` read .92 .93 .93 at the middle cell of scarab-3, and .84 .89
  .94 all together (*review*).
- **Skin has two figures that disagree.** All together the rule is far better, for the strong cells
  beside glints rule that sum. By count of cells the cure is better (section 2, end). The review's
  figure goes with the count: over 10 px from a glint the cure lies nearer to the shots, and `on`
  leaves the skin as it is today (1.96 and 2.55 noises, today 2.57). Take 0.93 for no gain on skin.
- **No effect, within 0.01:** the noise gate of the restoration, the fold's noise gate, its noise,
  the site lift, the layer restored whole, the haze rule off (sums a little lower).
- **Placement** (`placement.py`; a move of 0.30, 0.20 px reads back as 0.32, 0.19). The two sharp
  planes lie 0.08 px apart at the middle cell of scarab-3, 0.21 at the worst tenth. Beetle 0.11 and
  0.21, dragonfly 0.07 and 0.18. A mean of two such planes loses 1 % or less at 0.4 cycles a px, and
  nothing in the old band. **Placement does not explain it.** One thing is odd: the plane after
  the pair lies 0.3 px to one side on all three. ARGUED: slanted light through a blurred lens, not a
  bad placement.
- **The kernel.** The scarab's own fit of the lens ran into its limit, so a stored one is used, and
  most test tiles were near clipping: 21 were usable. Its green gain at 0.1, 0.2, 0.3 and 0.4 cycles
  a px is 1.06 1.15 1.24 1.31; the beetle's 1.18 1.30 1.39 1.58 (`kernels.py`, which makes the
  logged kernel again to within 0.04). With the beetle's kernel the scarab reads 0.98, with it and
  caps at 64 1.09. With the design of `crisp` 0.95: the finest gain rises, and on glints the cap
  throws it away.

**Why the beetle and the dragonfly come out above 1.** The same finish works harder there. Their
merge stands at 1.01 and 0.96, and the restoration adds 0.14 and 0.10. On the scarab it adds 0.02.
Three causes, all of the subject under this light:

1. 988 of the scarab's 1,063 cells hold glints, against 956 of 1,471 and 430 of 2,650. Over 4 times
   the body the finish does not sharpen.
2. Its kernel is weaker (above).
3. Its sharp planes are clipped at the glints. The lane `qf-joinblack` found why that costs weight:
   a filled px has the short exposure's noise, some 40 times larger, and detail is weighed over
   noise. **Confirmed** (*review*): in cells with clipped light the merge of scarab-3 stands at .21,
   with the cure at .32, with `on` at .85. Cells without clipped light stand at .92 to .96 in all
   three.

**What stays unexplained.** With the pit cure and caps at 64 nothing at 1 px and up; 2 to 3 % at the
finest size. On skin without glints today's middle cell stands at 0.94, but a quarter of the cells
is under 0.7. The rule leaves 23 % of them there, the cure 15 %, and the better of the two in each
cell 12.5 % (`better.py`). Those last are not explained.

## 3. Does it show?

**Yes, at native scale, in places.** The first list is by my own eye, not blind. All crops: one
display for a row, two neighbouring single shots first. `crops/native.jpg` is 300 px at 1:1,
`crops/three-times.png` is 100 px at 3:1.

- **3140,2690 and 4060,2600: dense glints.** The shots have separate small glints. Today draws rings
  and swirls, the blurred discs of far planes. The cure keeps them. **The one-exposure rule gives
  the glints back.** This is the plainest gain, and it shows at 1:1. `crops/for-the-owner.png` shows
  it at 4:1.
- **3340,2540.** A torn ring at the right edge today; whole with the cure and with the rule.
- **3140,1580 and 3180,1600: dark skin.** The faint scratches between the glints are gone today and
  with the rule. The cure brings part of them back. At 1:1 one has to look for it.
- **4020,2460: hairs at the top right.** All arms alike. The hairs were not at fault.
- **The caps.** At 1:1 I see a crisper glint only where glints are large and green (3140,2690). Else
  an eye cannot tell. At 3:1 the cores show a mottle, at 64 more than at 16.

On the screen (`shown.py`, 8 bits, one white) the cure moves a tenth of the px by over 8 of 255 in
14 % of the cells, the rule in 7 %. Caps 16 on top of the rule move it in 15 %.

**Read blind** (*review*; 44 hidden checks passed, but the reader knew the switches). `judge` can
decide these arms, which this record denied: they share one finish, and it finds them 0.99 to 1.00
times as strong as the shots. `on` nearer to the shots / alike / farther:

| | by lot | largest |
| --- | --- | --- |
| scarab-3, against today | 4 / 6 / 0 | 6 / 0 / 0 |
| scarab-3, against the cure | 1 / 8 / 1 | **6 / 0 / 0** |
| scarab-2, against the cure | 1 / 6 / 3 | **6 / 0 / 0** |

By lot it proves nothing. The largest places are all dense glints.

## 4. The price

`price.py scarab-3 f-today ...`, `cores.py scarab-3 ...`. Grain: scatter of the finest size in 378
plain cells at 13 DN. Today's is 0.12 of one shot's, and one shot's 0.38 of the noise model's unit
for one photosite.

`on` and `untied` are the two forms of the one-exposure rule.

| | today | cure | `on` | `untied` | cure, caps 16 | `on`, caps 16 | `on`, caps 64 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| grain, times today | 1 | 0.91 | 1.00 | 0.88 | 0.91 | 1.00 | 1.00 |
| plain dark cells, DN over today, middle | | 0.00 | 0.00 | **+0.21** | | 0.00 | 0.00 |
| the same, highest hundredth | | 0.00 | +0.22 | **+1.83** | | +0.22 | +0.22 |
| dark ring round a glint (1), no price | 2.5 % | 3.0 % | 3.6 % | 3.6 % | 3.0 % | 3.6 % | 3.6 % |
| ring 3 to 8 px off, under both shots | 0.52 % | 0.45 % | 0.51 % | 0.51 % | 0.45 % | 0.51 % | 0.51 % |
| px brighter than both shots near by | 1.39 % | 0.94 % | 0.80 % | 0.80 % | 0.95 % | 0.81 % | 0.82 % |
| px darker than both | 1.96 % | 1.47 % | 1.91 % | 1.91 % | 1.48 % | 1.92 % | 1.92 % |
| light of the glints, times today | 1 | 1.02 | 1.02 | 1.02 | 1.04 | 1.04 | 1.06 |
| detail on glints that no shot has | 0.08 | 0.06 | 0.06 | 0.06 | 0.06 | 0.06 | 0.07 |

(1) Under half of today's merge before the glint layer and the restoration, as GR1 measured. **This
row is no price of `on` or of the cure:** that merge holds the very glow that they take away. Held
against the two sharp shots, px of the ring under half the light of both are, today, cure, `on`: .09
.02 .08 % on scarab-3, .19 .09 .19 % on scarab-2, .27 .05 .28 % on scarab-1 (*review*). So `on`
darkens no ring; the cure clears some.

**`on` against the cure is a trade** (*review*). Cells nearer to the shots and farther, by over a
quarter of the noise: 154 and **594** of 1,844 on scarab-3, 280 and **500** of 1,452 on scarab-2.
Against today it is 394 and 43 of 1,845. What the cure has and `on` has not: faint points and
threads on dark skin, and today's false patches of light taken away. `on` keeps those patches, flat
slabs with hard edges, as at 4267,2700.

- **`untied` lifts the dark.** 58 % of 421 plain dark cells gain over 0.1 DN, a third over 0.5, up
  to 2 DN at 4220,1900. The lane `qf-second` saw 0.23 DN at the edge of another beetle. `on` does
  much less: at the highest hundredth +0.24 DN on scarab-3 and +0.60 on scarab-2, 0.90 at most
  (*review*). The ground must stay black, so for this photograph the form is **`on`**.
- **No price in grain on skin.** The gate holds what the kernel adds there. Without the gate the
  grain is 1.25 times today's and nothing is gained.
- **No new dark rings from the caps.** GR1 chose the cap of 4 because 8 darkened the ring. That
  kernel reached further; today's has a radius of 4 px, and the change ends within 3 px of the
  glint. The beetle's kernel has a radius of 32: there the caps do darken the ring (15 % of its px
  by over 2 %, though hardly any to under half).
- **With the beetle's kernel and caps 64** the scarab's ring goes from 2.5 to 3.3 %, held against
  the same reference (1), and the edges both ways go up. It is measured for another lens state and
  is not proposed.
- Whether these plain dark cells are bare ground or dark animal was not told apart here. On bare
  ground `on` stays within 0.1 DN on scarab-3 and -2, and adds 0.13 DN in blue at the edge on
  scarab-1. After Develop that is 0.02 of 255 at most (*review*).
- From other lanes, not measured again: `on` lays blue veils in dark gaps of the dragonfly, which
  `untied` cures. None was found by eye in the three windows of the scarab (*review*). A whole
  scarab with `on` has to be looked through for them. The cure adds 0.15 DN to the scarab's bare
  ground, which does not show after Develop.

## 5. What could be done

**A recipe for this one photograph could name today**, all of them switches that exist, all UNTIMED,
none as a default:

- `STREHL_PYRAMID_ONE_EXPOSURE=on` in place of `STREHL_PYRAMID_PITS=two-reads`. **A trade against
  the newest scarab, not a gain:** dense glints whole, faint skin lost over more cells than are
  mended. Worth one whole render as a trial and as the source of the glints, not as the new picture
  by itself. None was found.
- Or both: render each once and lay `on` over the cure by a mask at glints. No engine work. The
  reviewer made it on two windows, on 4 to 5 % of the px. The clipped cells read .94 all together,
  as with `on`, and the others stay with the cure. Blind against the cure: largest 6 / 0 / 0, by lot
  0 / 10 / 0, the worst places of the edge 2 / 4 / 2. No line shows along the edge. **The mask must
  keep to glints and off hairs:** it brought over a hair turned violet (3185,2315) and a small false
  patch (3832,2517). By count it is even, 144 cells nearer and 144 farther (*review*).
- `STREHL_GLINT_LAYER_SPLIT_CAP=16` and `STREHL_RESTORE_GLINTS_CAP=16` beside either. About half of
  what is missing in number, little for the eye. Both are needed: either alone does nothing. I would
  not go to 64.

**Engine work, by what it would give:**

| What | Gain | Risk |
| --- | --- | --- |
| cure and rule in one merge | dense glints whole; weak skin cells 15 to 12.5 % | tuned apart; veils |
| far planes held down at the finest two levels | merge 0.79 to 1.00 at best | which plane is sharp |
| caps by the kernel's radius | 2 to 3 %, little to see | mottle; rings with a wide kernel |
| a lens fit that works among glints | about 3 % | a wrong fit sharpens too much |

The first is refused by the engine today. It is the engine work I would do, for the mask can only
choose between the two, and here one merge would hold both.

## 6. Limits

- Author-run and reviewed once. The reviewer did not measure again: the caps, the kernels, the
  placement, and which levels of the pyramid lose it.
- No fresh reader has read the blind decks.
- **The colour of glints is unverified.** The way back from the finished picture to the camera's
  colours that these scripts use is off by 25 % in red and 71 % in blue at the middle (*review*).
  Green is exact, and every figure here is of green. The single shots in `native.jpg` and
  `three-times.png` have their colour by a fit; in `for-the-owner.png` by the engine's own finish.
- Prior evidence: `qf-joinblack.md` ran the same rule on 24 places of the scarab, 13 better and none
  worse; single dark px in red went from 172 to 218.
- The near-planes arm is one window (scarab-1, 320 cells) and a copy of the merge. The review's
  folds by the engine agree (section 2).
- Its sharp plane comes from the reference shots themselves, so "the sharp two only" is 1.00 by
  making.
- The caps, the cure and the rule were chosen and judged on the same window. Scarab-2 gives the same
  for the cure (0.96) and the cure with caps 64 (1.00). `on` gives 0.96 there; `untied` was not run.
- **To try a resampler** one new fill of scarab-3's place (2560,544, 2816 x 2650) with the other
  resampler is needed, and to see what the gather costs, the raw shots beside it.
- Nothing was judged in a developed, exported picture at the owner's sizes, and no whole render was
  made.

## 7. Run it again

From `qf-scarabfine/`, with `OPENBLAS_NUM_THREADS=4` and `OMP_NUM_THREADS=4`:

    python -B shots.py scarab-3            python -B first.py scarab-3
    python -B arms.py scarab-3 merge post  python -B both.py scarab-3
    python -B skin.py scarab-3             python -B score.py scarab-3
    python -B price.py scarab-3 f-today b-pits b-one b-untied b-one-caps-16
    python -B cores.py scarab-3 f-today b-pits b-one b-untied b-one-caps-16
    python -B shots.py scarab-1            python -B arms.py scarab-1 today neither "no restoration"
    python -B skin.py scarab-1 m-today     python -B near.py scarab-1
    python -B kernels.py make scarab-3     python -B placement.py scarab-3 beetle dragonfly

`crops.py` has its own line at the top; its calls are

    python -B crops.py scarab-3 crops/native.jpg 300 f-today,b-pits,b-one,b-one-caps-16 \
      3140,2740 3140,1580 3340,2620 4020,2460
    ZOOM=3 python -B crops.py scarab-3 crops/three-times.png 100 \
      f-today,b-pits,b-one,b-one-caps-16,b-one-caps-64 \
      3140,2690 3180,1600,84 3340,2540,125 4060,2600
    python -B owner.py 3180,2660 131 crops/for-the-owner.png

In `for-the-owner.png` all three panels are finished lights before Develop and without hand work:
plane 131 through the same restoration without the glint layer, `b-pits` (the cure, glint limit 3),
and `b-one`.

## 8. Written by hand, and what the bench has for it

**Calls that were there, and that I missed** (*review*):

| What | Lines | The call |
| --- | --- | --- |
| grain, ground, rims, glints (`price`, `cores`) | 55 | `price(w, before, after)` |
| grain alone (in `price.py`) | | `noise_in` |
| planes near the sharp one only (`near.py`) | 40 | `fold(w, planes=...)`, by the engine |
| shots and arms in one display (`crops.py`, `shown.py`) | 40 | `sheet(..., w=w)` |

**Calls that are missing:**

| What | Lines | The call wanted |
| --- | --- | --- |
| strength by size (`common`, `shots`, `first`, `score`) | 185 | `drawing(w, picture, waves=...)` |
| the same with glints left out (`skin.py`) | 65 | `drawing(..., without_glints=True)` |
| many arms, light in the camera's green (`arms`, `both`) | 120 | `arms(w, {...})`, `.camera_green` |
| the restoration off | 5 | `finish(w, without='restoration')` |
| the restoration's gain, other kernels (`kernels.py`) | 75 | `.gain(size)`, `finish(w, kernel=...)` |
| shift between planes by cell (`placement.py`) | 35 | `shifts(w)` |
| the better of two arms by cell (`better.py`) | 10 | none |

`drawing` takes such pictures in the camera's colours, but has one band. It should take finished
ones and say each size in px a wave.

Searches of the bench that found nothing fitting: "how strongly the merge draws", "restoration off",
"modulation by band".
