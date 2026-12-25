# The black ground against the animal

Lane `impl/qf-groundkey`, from main `a145a10fa`, row `qf-groundkey-2026-12-24`. No program was built and no stack rendered. The owner
wants the ground pure black. This record says how much of the animal Develop's ground key turns black with it, where and why, and what
became of the cures that were tried. Lane [qf-darkskin](qf-darkskin.md) asked nearly the same on 2026-12-23 and found four signs that fail;
read its section 9 too. All places are px of the master as it lies in its file (9504 wide, 6336 high), x then y. Figures are MEASURED by the
script named with them, unless marked.

## Part one: the measurement (committed before any cure was tried)

`measure.py`, [table](qf-groundkey/tables/measure-on.txt). *Lit*: 8 of 255 or more in the picture without the key. *Lost*: lit, and exactly 0
in all channels of the 16 bit picture with it.

| Subject | Lost, of the lit animal | Worst 64 px square (4096 px) | At 2 of 255 or less | Codes the lost px had, middle and 95 % |
| --- | --- | --- | --- | --- |
| dragonfly | **1.65 %** (508,000 px) | 4091 at 6755,4788 | 3.10 % | 14, 17 |
| Cyphogastra, crossed light | **0.137 %** (22,700 px) | 1707 at 5255,3296 | 0.22 % | 18, 27 |
| Sternocera | **0.059 %** (22,600 px) | 1241 at 6986,4425 | 0.13 % | 9, 14 |
| green scarab | **0.009 %** (1,600 px) | 463 at 4555,4772 | 0.02 % | 8, 9 |
| lanternfly | **0** | 0 | 0 | |

- The dragonfly is the one that shows it plainly: whole wing cells go black between their veins, and a round disc of the old membrane stays
  about every speck ([crops](qf-groundkey/crops/dragonfly-worst.png)). The Cyphogastra has black patches of up to about 100 px beside its
  seam ([crops](qf-groundkey/crops/crossed-worst.png)). On the [Sternocera](qf-groundkey/crops/sternocera-worst.png) and the
  [scarab](qf-groundkey/crops/scarab-worst.png) the lost skin had 8 or 9 codes; I find it at native pixels only when the picture is lifted.
  Of the scarab's six worst places three are true ground between hairs or claws, so its true figure is lower still.
  On the [lanternfly](qf-groundkey/crops/lanternfly-worst.png) nothing is lost; its six crops are the darkest places.
- The review that raised this counted 2.6 % and 0.48 % at 2 of 255 or less, in the light as shot. Here it is 3.1 and 0.22 % at the
  settings below. The same fault; the share moves with the settings, since they decide what counts as lit.

**The dragonfly's own saved Develop does not use this key.** Its recipe holds the older dark key (level 0.0079, soft edge 4 stops). With that
one 46.5 % of the lit wings are exactly black ([table](qf-groundkey/tables/measure-dark.txt)). The owner set it himself, so it is no
fault; but nobody should take his picture as proof that the wings were kept.

### The three finished pictures, as they are

`finals.py`, [table](qf-groundkey/tables/finals.txt). They were not made by Develop's key: their agents cut the ground with a matte and set
their own tones. Lit is read from Develop's picture of the same master without a key.

| File | Exactly black, of the lit animal | Develop's key on the same master and frame |
| --- | --- | --- |
| Cyphogastra (night) | 0.24 % | 0.007 % |
| Sternocera | 0.27 % | 0.059 % |
| green scarab | 0.14 % | 0.009 % |

So in the three pictures that the owner chose, Develop's key is not the cause of what is black. Their mattes and tone curves take more
than it would. The Sternocera's worst places lie on the lowest 80 rows, at the cut leg.

### Which settings, and why

The program is `strehl-merged.exe` (sha256 54e5503057a81518), `develop --seed-ground-key` as the desktop does on opening, 16 bit sRGB TIFF.
The key's level is measured from the master, not from the settings, so the settings only decide what is *lit*.

| Subject | Master | Settings |
| --- | --- | --- |
| dragonfly | `unset` (754588422a1482eb; there is no fuller one) | the owner's saved edits, without his dark key |
| Cyphogastra, crossed | `ring-floor-hits` (09a97cf970627eec) | its agent's plain Develop, exposure +1.3 |
| Sternocera | `ring-floor-hits` (2880e8cc607410f4) | its agent's best plain Develop |
| green scarab | `ring-floor-hits` (83008e04edfc50a1) | its agent's best plain Develop |
| lanternfly | e425a728b3300f85 | the owner's saved edits |

No develop can match the finished files, since a matte and other tones made them. The check that was possible: the middle code of the animal is
49 here against 67 in the chosen Cyphogastra, 25 against 30 in the Sternocera, 53 against 118 in the scarab. The brighter agent's setting for
the crossed Cyphogastra (+3) reads 99 there and loses 0.166 % instead of 0.137 % ([more](qf-groundkey/tables/more.txt)). A picture as bright as the
scarab's final would count more of its dark as lit.

### Which part of the key does it: its level

The key, in `crates/strehl-edit/src/ground-key.rs` and `neighbourhood.rs`, one sentence a part:

- **Pedestal:** the ground's own middle light, measured on dark flat blocks, taken off every px; what falls under it counts as 0.
- **Blur:** that light is averaged over 3 px (sigma), so that noise does not decide.
- **Spread:** each px takes the greatest blurred light within 8 px, so that hairs and edges keep a small collar.
- **Level (the threshold):** the 99.9 % point of the same measure on the inner ground, times two. At or under it a px is exactly black.
- **Feather:** from the level up to twice the level the px is dimmed smoothly and never made black.
- **Dots cleared by hand, Keep and Black areas:** nothing without a hand; none is set here.

One part switched at a time in a port of the key ([all arms](qf-groundkey/tables/parts.txt)). The port was held against the program first: of 157 million black
px it calls none black that the program does not. The program has 0.07 % more, at the feather's black end, where 16 bits round to 0.

| Lost of the lit animal, % | dragonfly | Cyphogastra | Sternocera | scarab |
| --- | --- | --- | --- | --- |
| today | 1.617 | 0.136 | 0.057 | 0.009 |
| **level without its factor of two** | **0.005** | **0.025** | **0.011** | **0.002** |
| no feather | 1.616 | 0.136 | 0.057 | 0.009 |
| no spread over 8 px | 7.28 | 1.18 | 0.59 | 0.14 |
| spread over 24 px | 0.040 | 0.0004 | 0.003 | 0 |
| no blur | 0.385 | 0.059 | 0.020 | 0.006 |
| pedestal not taken off, same place of the level | 1.618 | 0.138 | 0.063 | 0.009 |

- **The level does it, and mostly its safety factor of two:** 99.7 % of the dragonfly's loss, 82 % of the Cyphogastra's, 80 % of the Sternocera's and
  74 % of the scarab's lies between one and two times the ground's own 99.9 % point. The factor is there for a reason: without it
  exact black falls from 87.4 to 77.6 % of the dragonfly's ground, from 94.2 to 79.8 % on the Cyphogastra, from 99.1 to 72.5 % on the scarab.
- **The round discs are the spread, and the spread is not the culprit.** It is the only part that saves skin: without it
  the loss is 4 to 15 times as large. A disc is the 8 px round a speck that the speck rescued. The fault is the black between.
- **The feather makes nothing black.** It dims: 8.3 % of the dragonfly's lit px are darker with the key without being black, 1.1 % of the Cyphogastra's.
- **There are two kinds of loss.** The dragonfly's membrane is lighter than the ground: its lost px stand at 0.46 to 0.86 of the
  level (5 to 95 %), almost none under the pedestal. The Cyphogastra's and the Sternocera's lost skin is as dark as the ground: a
  quarter of it is under the pedestal itself. No level can part that from ground.

### The outline, and how wrong it can be

`outline.py`; `gaps.py` shows every hole. Light does not enter. It is fine structure (what a blur of 1.2 px keeps and one of 4 px does not) in units of the
noise that light of that level has. Ground reads about 1 however bright it is, and the crossed Cyphogastra's blue haze and its black halo
both read as ground. An edge, a hair, a crumb of dust reads 20 or more. Cells of 4 px over a cut are closed over 12 to 24 px, and what
they enclose is animal. By hand, from lifted crops: seven true gaps (dragonfly 1, scarab 1, lanternfly 5) and six patches of blurred leg.

- **It stands 5 to 10 px off the animal.** So the count is taken inside a line drawn in by 12 px. This leaves out hairs and thin edges.
- **Drawing it in further changes little** ([table](qf-groundkey/tables/outline-error.txt)): at 0, 12, 24 and 48 px the dragonfly loses 1.65, 1.65, 1.67, 1.70 %, the
  Cyphogastra 0.17, 0.14, 0.13, 0.14, the scarab 0.018, 0.009, 0.008, 0.007.
- **Which way it is wrong.** Small forks between hairs and claws are inside it, and their black is counted as loss: too high, on the scarab
  by about a half (ARGUED, from its six worst places). Blurred limbs outside the focus stack are partly left out: too low, but they are bright and the key keeps them.
- **Against other outlines.** Against the Sternocera drawn by hand by the earlier lane it differs by 0.7 % of the area each way, and the count is 0.060 % instead
  of 0.059. The merge's own depth record, which never sees the finished light, gives 1.87, 0.79, 0.068 and 0.35 %. It closes over the forks of the legs (7 to 10 % of its area on
  the Cyphogastra and the scarab lies outside mine), so its two large figures are mostly true ground.
- **What it cannot say:** whether a wing cell is membrane or ground seen through membrane. Both are in the wing, and the brief counts both as animal.
