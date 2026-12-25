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

## Part two: three cures as replays, and a refusal

**No cure passes. Nothing should be built from this record.** The third idea comes near: it gives back 99.7 % of what the key takes from the
dragonfly and 93 % on the Cyphogastra. It still fails the animal line on four subjects and the ground line on one.

The pass lines, the ten places of hair and the three rules were committed (`b69be58eb`) before any cured picture existed. One thing was
changed after that and before the first cured picture: the comparison is with the program's own picture, not with this lane's port of
it. Developing a master whose ground was already taken out moves saturated colours by up to 8 of 255 ([control](qf-groundkey/tables/control.txt)),
probably because Strehl measures its colour knee on the whole picture (ARGUED). `cure.py` says how the pictures are put together; at most
0.46 % of a picture's px come from that third develop.

### The rules

- **`reach`** (the brief's idea): black stays only where it can be reached from the picture's edge through black.
- **`broad`**: black stays only where a disc of 40 px radius fits into it.
- **`flat`**: black stays where the picture has no fine structure, in areas that touch the edge or hold 13,000 px and more, and from there for
  40 px on through dark. All other black is given back.

None lifts anything: a place given back has the light that the master holds.

### The lines (`lines.py`; tables [reach](qf-groundkey/tables/lines-reach.txt), [broad](qf-groundkey/tables/lines-broad.txt), [flat](qf-groundkey/tables/lines-flat.txt))

| Line | Rule | dragonfly | Cyphogastra | Sternocera | scarab | lanternfly |
| --- | --- | --- | --- | --- | --- | --- |
| Ground: px that turn from 0 to grey | reach | FAIL 87,326 | FAIL 24,753 | FAIL 101 | FAIL 5,819,485 | FAIL 269,778 |
| | broad | FAIL 30,631 | FAIL 129,782 | FAIL 10,639 | FAIL 44,464 | FAIL 48,153 |
| | **flat** | PASS 0 | PASS 0 | PASS 0 | FAIL 267 | PASS 0 |
| Animal: % lost, worst square | *today* | *1.6547, 4091* | *0.1371, 1707* | *0.0585, 1241* | *0.0089, 463* | *0, 0* |
| | reach | FAIL 0.0102, 1048 | FAIL 0.0053, 234 | FAIL 0.0027, 88 | FAIL 0.0010, 54 | PASS 0, 0 |
| | broad | FAIL 0.0009, 262 | FAIL 0.0012, 132 | FAIL 0.0045, 463 | PASS 0.0001, 11 | PASS 0, 0 |
| | **flat** | FAIL 0.0046, 1048 | FAIL 0.0092, 322 | FAIL 0.0216, 648 | FAIL 0.0009, 53 | PASS 0, 0 |
| No hem | reach | FAIL | FAIL | FAIL | FAIL | FAIL |
| | broad | FAIL | FAIL | FAIL | FAIL | FAIL |
| | **flat** | PASS | PASS | PASS | FAIL (1,040 px more) | FAIL (378 px more) |
| Hairs, two places each | all three | PASS | PASS | PASS | PASS | PASS |
| Nothing changes: % of px that differ | reach, broad | | | | | FAIL 0.64, 0.25 |
| | **flat** | | | | | PASS 0.0068 |

Every rule keeps the share lost under 0.05 %. What fails in the animal line is always the 40 px square. The hem's mean rises by at most 0.004
with `flat`; it is the line "no ring holds more non-black px" that fails. The hair line could not fail much: no rule here makes a px darker.

### Why each fails

- **`reach`** gives true ground its grey wherever the animal closes it in: the scarab's legs close a ring of 6 million px, the lanternfly
  five gaps, the dragonfly one. A gap that is closed and a wing cell that is closed are the same to it.
- **`broad`** gives grey back in every narrow corner and in small gaps. Ground gaps go down to 24 px radius, dark skin up to 49 px. The sizes overlap.
- **`flat`** keeps closed gaps black, since ground has no fine structure and wings and skin nearly always have dust, hairs or pits. It fails in three ways:
  - *Skin without structure.* On the Sternocera faint smooth skin of 8 and 9 codes stays black (648 px at 7554,3973).
  - *Black that enters from the ground.* The 40 px it may go on through dark, so that forks between hairs stay black, also take a faint smeared fan at
    a limb's end on the dragonfly (1048 px at 2457,3096) and a dark rim on the Cyphogastra (322 px at 4001,4543).
  - *Forks deeper than 40 px* turn grey: the scarab, up to 6 of 255, at 5752,5119 and 2956,3673.
- **No choice of its numbers passes** ([table](qf-groundkey/tables/numbers-of-flat.txt), one changed at a time, eleven other choices). The best worst square on the
  Sternocera is 342, on the Cyphogastra 322. What helps the skin gives ground back on the scarab or the lanternfly.

### Two warnings about the good figures of `flat`

- **The ruler shares its sign.** The outline and the rule both read fine structure. So the ground line was counted again with outlines that do not
  ([table](qf-groundkey/tables/other-outline.txt)): with the depth record 0 px on all four subjects that have one, but that outline is
  too generous. With the Sternocera's outline drawn by hand 449 px turn grey, up to 7 of 255, where mine says none.
- **It does not carry over to new subjects** ([table](qf-groundkey/tables/held-out.txt), `held-out.py`; no number was chosen on them). On the butterfly it gives back 66,000 px, by eye true
  ground between hairs at the four worst places. They are no longer 0, though faint: 99 % at 1 of 255 or less, the most 4
  ([table](qf-groundkey/tables/butterfly.txt)). No outline was made there, but by the ground line this is a FAIL. On the weevil's close-up tile a piece of dark skin of 286,000 px
  (137 px radius) stays black: it gives nothing back where it is needed. On the second close-up it changes nothing.

### The other agent's tool, `ground-outside`

Read, and run on the five masters by its zeros alone ([table](qf-groundkey/tables/stranger.txt), `stranger.py`). **Not fit as a general key.** It is
reach from the edge with a better idea of the ground's light: it learns that light as it grows. On the dragonfly, for which it was
made, it is good: 0.005 % lost, and it clears the grey collar round the outline too. But it turns black ground grey in every closed gap: 0.31 % of the
ground on the dragonfly, 2.4 on the Cyphogastra, 2.3 on the Sternocera, 14.7 on the scarab, 4.2 on the lanternfly. On the scarab it takes more
of the animal than today's key (0.10 % against 0.009). Its notes name the harm of a gap in the outline; they do not name this one.

### The pictures

- **Blind sheet:** [blind-flat.png](qf-groundkey/crops/blind-flat.png), twelve places of 240 px at native px, today's key against `flat`; under each pair the same pair
  three times brighter. The key: `qf-groundkey/blind-key-flat.txt`. Do not open it first.
- This lane's author has seen both arms, so his eye is no verdict. For what it is worth: in the eight places of the dragonfly and the
  Cyphogastra one side has black holes and discs and the other has none; in the other four I see no difference. An independent viewer is owed only if someone takes `flat` further.
- **For the owner**, today at left, `flat` at right, 400 px at native size: [dragonfly](qf-groundkey/crops/owner-dragonfly.png),
  [Cyphogastra](qf-groundkey/crops/owner-crossed.png), [Sternocera](qf-groundkey/crops/owner-sternocera.png), [scarab](qf-groundkey/crops/owner-scarab.png). Only the
  first two show a gain without lifting the picture. The [lanternfly](qf-groundkey/crops/owner-lanternfly.png) has nothing to get back. They show what a cure could give, not something he can have.

### What the next attempt must know

1. **The level's factor of two is the cause, and it is needed.** Lowering it frees the wings and greys the ground.
2. **Closed or open does not part ground from animal, nor does size, nor does light.** Fine structure is the best sign so far. It fails on smooth skin and
   on true ground between fine hairs. With `qf-darkskin` that makes six signs tried and none that holds alone.
3. **The 40 px square cannot be passed with this outline, even by a perfect rule.** Some of what is left is true ground inside the outline: a wedge between the
   dragonfly's wings (221 px at 3874,3321), the Cyphogastra at 5451,4348 (234) and 7567,5640 (217), the scarab at 8286,4528 (53). A new trial needs forks and
   wedges drawn by hand first. The Sternocera's 648 and the dragonfly's 1048 are not of that kind, so the refusal stands without them.
4. **Any such rule needs the whole photograph**, to know which area a px belongs to. It cannot be worked out per tile. It would be a mask made once per
   photograph and carried as runs, as `ground-spots.rs` does for dots, and joined in `ground_band`, before the feather's share is applied.
   Relief's own key and Plate's outline would have to take the same mask. The recipe refuses unknown fields, so an older Strehl would refuse the photograph's
   recipe; the choice would have to lie in a file of its own, as the Keep areas do. DERIVED from the source; not built, no cost measured.
5. **A hand can do today what no rule can.** Keep areas ([qf-keyarea](qf-keyarea.md)) let a person say "this wing is animal". For the dragonfly's
   wings that is the honest route. The area must stay off the gaps, or their grey comes back. ARGUED: not tried here on these subjects.
6. **Try the butterfly and the weevil's close-up tile first.** They break what five whole insects let through.
