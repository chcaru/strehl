# Why the green scarab draws its finest detail weaker than its own shots

> **Status, 2026-12-26: diagnosis, one round, author-run. No engine code, no build, no new place of
> a stack, no whole render.** The loss is in the merge, and the finish hides part of it. In the
> merge, planes 4 to 40 away from the sharp one take part in the two finest sizes. On this subject
> they win mostly round clipped glints (DERIVED), where the short exposure's noise is the unit in
> which a sharp plane is measured. The finish then lifts the scarab by 2 % where it lifts the beetle
> by 14 %, because it leaves everything over 4 times the local body unsharpened. It shows at native
> scale: dense glints are smeared into rings, and fine grain on dark skin is wiped flat. Two
> switches that exist bring most of it back, each at another kind of place, and the engine refuses
> them together.

Lane `impl/qf-scarabfine`, row `qf-scarabfine-2026-12-26`. Scripts and crops: `qf-scarabfine/`.
Figures are MEASURED by the command beside them unless marked. Places are upright px of the full
picture. Program: main 016109183, never built here. The kept windows were filled by older builds, so
every fold is a look and no proof of that build. The scripts hold the paths of the kept windows and
write to G:.

Windows: `scarab-1`, `-2`, `-3` (182 planes), `beetle` (131), `dragonfly` (151). `scarab-3` was
filled with the recipe of today's whole render, so most arms were run there. "Today" is that recipe:
haze rule on relative contrast, ring as a layer, site hits rejected. The scarab's newest finished
picture already uses the pit cure in place of this.

## 1. The measure, and what makes it fail

In each 40 px cell the two neighbouring planes that share most drawing are the reference. A
picture's strength is its product with the two over the product of the two with each other, in light
where the noise is 1 everywhere. Noise that the picture has alone falls out. 1 means "draws as
strongly as a single shot". Two figures: the middle cell, and all cells together (the strongest
cells rule that one).

**The names of the sizes matter.** The review's "finest band" is best at 0.10 cycles a px, a wave of
about 10 px. It is not the finest detail. Here: *under 1* (above 0.35 cycles a px), *1 to 2* (0.19),
*2 to 4* (0.09), and *review* for the old one.

`python -B shots.py <window>`, `first.py <window>`: the review's figures, middle cell, whole
render's finished master, all real cells.

| | under 1 | 1 to 2 | 2 to 4 | review |
| --- | --- | --- | --- | --- |
| scarab-1 | 0.87 | 0.92 | 0.94 | **0.93** |
| scarab-2 | 0.84 | 0.91 | 0.95 | **0.93** |
| scarab-3 | 0.85 | 0.92 | 0.96 | **0.93** |
| beetle | 1.21 | 1.11 | 1.05 | **1.09** |
| dragonfly | 1.05 | 1.05 | 1.04 | **1.04** |

So the review's three figures are repeated, and the scarab is worse at the finest size than it said.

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
  step.
- Upwards, by any sharpening. It says how strongly, never how well.
- By the rims of blurred light, which look sharp. From section 2 on, cells are left out whose shared
  drawing 10 planes away is still a quarter of the best. That moves scarab-3 from 1,279 to 1,063
  cells.
- **It cannot see the gather.** The kept planes are past it, and they are the reference. What the
  gather costs is common to both sides. The resampler acts there too, so no resampler could be
  tried.

## 2. Which step loses it

**The steps in order**, middle cell (`arms.py`, `score.py`):

| | scarab-3, review | scarab-3, under 1 | scarab-2, review | beetle, review | dragonfly, review |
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

| Planes kept | under 1 | 1 to 2 | 2 to 4 | review | review, all together |
| --- | --- | --- | --- | --- | --- |
| all, as today | 0.71 | 0.77 | 0.81 | 0.79 | 0.44 |
| within 40 | 0.72 | 0.78 | 0.83 | 0.80 | 0.44 |
| within 16 | 0.80 | 0.85 | 0.89 | 0.85 | 0.47 |
| within 8 | 0.86 | 0.90 | 0.93 | 0.91 | 0.74 |
| within 4 | 0.91 | 0.94 | 0.96 | 0.95 | 0.87 |
| the sharp two only | 1.00 | 1.00 | 1.00 | 1.00 | 0.94 |
| within 8, at samples of 2 and 4 px only | 0.86 | 0.91 | 0.93 | 0.92 | 0.76 |
| within 8, from samples of 8 px up only | 0.72 | 0.77 | 0.81 | 0.79 | 0.44 |

So the weights at the two finest levels lose it, not the coarse ones. Planes 5 to 40 away take 0.16
of the 0.21, planes 2 to 4 away the rest. A plane more than 40 away does nothing. The last clamp is
a small part: without it the merge of scarab-3 gains about 0.02, and draws 23 % that no shot has.

**The other arms**, scarab-3, finished as today; how much of the missing 5 % (review band) each
gives back. The last column leaves every glint out, 10 px round it (`skin.py`, 351 cells, all
together).

| Arm | under 1 | 1 to 2 | 2 to 4 | review | all together | of the 5 % | skin, together |
| --- | --- | --- | --- | --- | --- | --- | --- |
| today | 0.89 | 0.94 | 0.97 | 0.95 | 0.88 | | 0.45 |
| pit cure, two reads | 0.89 | 0.95 | 0.98 | 0.96 | 0.92 | a fifth | 0.61 |
| one-exposure rule (`on`, `untied`) | 0.89 | 0.94 | 0.97 | 0.96 | 0.95 | a fifth | **0.93** |
| glint caps at 16 | 0.90 | 0.96 | 0.98 | 0.97 | 0.90 | two fifths | 0.45 |
| glint caps at 64 | 0.95 | 0.98 | 0.99 | 0.98 | 0.92 | three fifths | 0.45 |
| pit cure and caps at 64 | 0.97 | 1.00 | 1.00 | 1.00 | 0.97 | all | 0.61 |
| the rule and caps at 64 | 0.98 | 1.00 | 1.00 | 0.99 | 0.99 | four fifths | 0.93 |

(The two rows "glint caps" alone are of 1,279 cells; today reads 0.87 0.93 0.97 0.95 there.)

- `on` and `untied` read the same here to 0.01.
- **Skin has two figures that disagree.** All together the rule is far better, for the strong cells
  beside glints rule that sum. By count of cells the cure is better (section 2, end).
- **No effect, within 0.01:** the noise gate of the restoration, the fold's noise gate, its noise,
  the site lift, the layer restored whole, the haze rule off (sums a little lower).
- **Placement** (`placement.py`; a move of 0.30, 0.20 px reads back as 0.32, 0.19). The two sharp
  planes lie 0.08 px apart at the middle cell of scarab-3, 0.21 at the worst tenth. Beetle 0.11 and
  0.21, dragonfly 0.07 and 0.18. A mean of two such planes loses 1 % or less at 0.4 cycles a px, and
  nothing in the review band. **Placement does not explain it.** One thing is odd: the plane after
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
   noise.

**What stays unexplained.** With the pit cure and caps at 64 nothing at 1 px and up; 2 to 3 % at the
finest size. On skin without glints today's middle cell stands at 0.94, but a quarter of the cells
is under 0.7. The rule leaves 23 % of them there, the cure 15 %, and the better of the two in each
cell 12.5 % (`better.py`). Those last are not explained.

## 3. Does it show?

**Yes, at native scale, in places.** By my own eye, not blind and not a second reader's. All crops:
one display for a row, two neighbouring single shots first. `crops/native.jpg` is 300 px at 1:1,
`crops/three-times.png` is 100 px at 3:1.

- **3140,2690 and 4060,2600: dense glints.** The shots have separate small glints. Today draws rings
  and swirls, the blurred discs of far planes. The cure keeps them. **The one-exposure rule gives
  the glints back.** This is the plainest gain, and it shows at 1:1.
- **3340,2540.** A torn ring at the right edge today; whole with the cure and with the rule.
- **3140,1580 and 3180,1600: dark skin.** The faint scratches between the glints are gone today and
  with the rule. The cure brings part of them back. At 1:1 one has to look for it.
- **4020,2460: hairs at the top right.** All arms alike. The hairs were not at fault.
- **The caps.** At 1:1 I see a crisper glint only where glints are large and green (3140,2690). Else
  an eye cannot tell. At 3:1 the cores show a mottle, at 64 more than at 16.

On the screen (`shown.py`, 8 bits, one white) the cure moves a tenth of the px by over 8 of 255 in
14 % of the cells, the rule in 7 %. Caps 16 on top of the rule move it in 15 %.

`judge` was not used: it cannot decide a sharpening.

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
| ring 3 to 8 px off a glint, dark (1) | 2.5 % | 3.0 % | 3.6 % | 3.6 % | 3.0 % | 3.6 % | 3.6 % |
| the same ring, under both shots | 0.52 % | 0.45 % | 0.51 % | 0.51 % | 0.45 % | 0.51 % | 0.51 % |
| px brighter than both shots near by | 1.39 % | 0.94 % | 0.80 % | 0.80 % | 0.95 % | 0.81 % | 0.82 % |
| px darker than both | 1.96 % | 1.47 % | 1.91 % | 1.91 % | 1.48 % | 1.92 % | 1.92 % |
| light of the glints, times today | 1 | 1.02 | 1.02 | 1.02 | 1.04 | 1.04 | 1.06 |
| detail on glints that no shot has | 0.08 | 0.06 | 0.06 | 0.06 | 0.06 | 0.06 | 0.07 |

(1) Under half of today's merge before the glint layer and the restoration: GR1's own measure.

- **`untied` lifts the dark.** 58 % of 421 plain dark cells gain over 0.1 DN, a third over 0.5, up
  to 2 DN at 4220,1900. The lane `qf-second` saw 0.23 DN at the edge of another beetle. `on` does
  not do it. The ground must stay black, so for this photograph the form is **`on`**.
- **No price in grain on skin.** The gate holds what the kernel adds there. Without the gate the
  grain is 1.25 times today's and nothing is gained.
- **No new dark rings from the caps.** GR1 chose the cap of 4 because 8 darkened the ring. That
  kernel reached further; today's has a radius of 4 px, and the change ends within 3 px of the
  glint. The beetle's kernel has a radius of 32: there the caps do darken the ring (15 % of its px
  by over 2 %, though hardly any to under half).
- **With the beetle's kernel and caps 64** the scarab's ring goes from 2.5 to 3.3 % and the edges
  both ways go up. It is measured for another lens state and is not proposed.
- Whether these plain dark cells are bare ground or dark animal was not told apart, and nothing was
  put through Develop.
- From other lanes, not measured again: `on` lays blue veils in dark gaps of the dragonfly, which
  `untied` cures. A whole scarab with `on` has to be looked through for them. The cure adds 0.15 DN
  to the scarab's bare ground, which does not show after Develop.

## 5. What could be done

**A recipe for this one photograph could name today**, all of them switches that exist, all UNTIMED,
none as a default:

- `STREHL_PYRAMID_ONE_EXPOSURE=on` in place of `STREHL_PYRAMID_PITS=two-reads`. Dense glints whole,
  part of the skin's faint drawing given up. It needs one whole render of the scarab; none was
  found.
- Or both: render each once and lay one over the other by a mask, the rule where glints stand dense,
  the cure elsewhere. No engine work. UNVERIFIED: no such picture was made, and the seams were not
  looked at.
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

The first is refused by the engine today. It is the one I would do: the only gain plain to see.

## 6. Limits

- Author-run. The crops were looked at by the author with the names on.
- The near-planes arm is one window (scarab-1, 320 cells) and a copy of the merge, not the engine.
- Its sharp plane comes from the reference shots themselves, so "the sharp two only" is 1.00 by
  making.
- The caps, the cure and the rule were chosen and judged on the same window. Scarab-2 gives the same
  for the cure (0.96) and the cure with caps 64 (1.00). `on` gives 0.96 there; `untied` was not run.
- **To try a resampler** one new fill of scarab-3's place (2560,544, 2816 x 2650) with the other
  resampler is needed, and to see what the gather costs, the raw shots beside it.
- Nothing was judged in a developed, exported picture, and no whole render was made.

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

## 8. Written by hand that a bench call should do

| What | Lines | The call wanted |
| --- | --- | --- |
| strength by size (`common`, `shots`, `first`, `score`) | 185 | `drawing(w, picture, sizes=...)` |
| the same with glints left out (`skin.py`) | 65 | `drawing(..., without_glints=True)` |
| many arms, light in the camera's green (`arms`, `both`) | 120 | `arms(w, {...})`, `.camera_green` |
| the restoration off | 5 | `finish(w, without='restoration')` |
| the restoration's gain, other kernels (`kernels.py`) | 75 | `.gain(size)`, `finish(w, kernel=...)` |
| planes near the sharp one only (`near.py`) | 40 | `replay(w, near=8, sizes=...)` |
| shift between planes by cell (`placement.py`) | 35 | `shifts(w)` |
| grain, ground, rings, edges, glints (`price`, `cores`) | 55 | `price(w, today, arm)` |
| shots and arms in one display (`crops`, `shown`) | 40 | `look` for planes and merges of a window |
| the better of two arms by cell (`better.py`) | 10 | none |

`drawing` should take finished pictures too, and say each size in px a wave.

Searches of the bench that found nothing fitting: "how strongly the merge draws", "restoration off",
"modulation by band".
