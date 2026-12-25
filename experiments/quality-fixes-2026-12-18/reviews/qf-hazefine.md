# Independent review of lane `qf-hazefine`: the haze rule from size 1

Reviewer: `qf-review-hazefine`, 2026-12-24. I did not build what I review.

## Part one: the blind judgement (written at 15:49, before the key or any word of the lane's was read)

Opened so far: the four sheets and nothing else of the lane's. I cut them into native crops and
also looked at the two sides doubled by repeating pixels. Nothing was reduced. Each place shows
three pictures. I take the first two as the two sides (A left, B middle) and the third as one
captured plane, because it is out of focus at five places (ARGUED). Places count from the top.

| Sheet, place | Better | What differs | Sure? |
| --- | --- | --- | --- |
| beetle-1, 1 | B | A has a smooth green patch in the middle and a veil at the lower left; B keeps the grain | sure |
| beetle-1, 2 | alike | nothing I can name | fairly |
| beetle-1, 3 | B | A's green patch at the lower middle is a little smoother | weak |
| beetle-1, 4 | A | B has a green smear at the lower left over the dots, and a hair broken off at the top | fairly |
| beetle-1, 5 | alike | B a trace more grain | fairly |
| beetle-1, 6 | B | A has flat pale green patches with an edge beside the dark gap, and one at the lower left | sure |
| beetle-2, 1 | A | B has a hard-edged green patch at the right and a gap in the hair | weak |
| beetle-2, 2 | alike | the same smooth green spot in both | fairly |
| beetle-2, 3 | alike | the same smooth patch at the left in both | fairly |
| beetle-2, 4 | A | small bright hairs are a little brighter in A | weak |
| beetle-2, 5 | alike | nothing | fairly |
| beetle-2, 6 | alike | nothing | fairly |
| scarab-1, 1 | alike | flat ground with the same dark streaks | sure |
| scarab-1, 2 | A | B has dark specks inside the glint and a bright blob at the right edge | weak |
| scarab-1, 3 | B | A has green arcs under the long bright body, a halo | fairly |
| scarab-1, 4 | alike | nothing | fairly |
| scarab-1, 5 | alike | nothing | fairly |
| scarab-1, 6 | alike | one small orange glint has another shape | fairly |
| scarab-2, 1 | A | the glint at the right is swollen in B, with stripes above it; A's has the captured plane's shape | fairly |
| scarab-2, 2 | B | the glint at the left is swollen in A; B's is nearer to the captured plane | fairly |
| scarab-2, 3 | alike | nothing | fairly |
| scarab-2, 4 | alike | nothing | fairly |
| scarab-2, 5 | alike | the right glint is full in A, smaller and ragged in B; no sharp plane to tell which is true | unsure |
| scarab-2, 6 | alike | nothing | sure |

Count before the key: A 5, B 5, alike 14. Sure: B twice, A never.

## My pass lines for part two (fixed now, before the record is read)

1. **Bytes.** With the new switch unset, my own build of the lane's head and my own build of main
   give the same file, byte for byte, on one kept window in all three states of the rule on both
   folds. One differing byte fails. If no build is possible, the claim is not confirmed by me.
2. **Card and processor** give the same values with size 1 on the windows I fold. One differing
   value fails.
3. **Foreign light on a subject the lane did not fold.** Counted with the earlier review's scripts,
   the share at size 1 is not above the share at size 2, in the judged cells and over all skin. Any
   rise fails the line; a rise of more than a twentieth of the share is a harm.
4. **The count under another judge.** A count of my own, only where the captured plane is shown to
   be sharp and away from glints, points the same way on both of the lane's windows.
5. **The scarab's ground.** In an outline of my own the mean moves by 0.05 DN at most, and no
   patch of 8 by 8 pixels rises by more than three times the ground's own noise of such a patch.
6. **Noise by eye.** In the worst calm cell, at full size and with the same display for both, I
   cannot see more grain in the new side than in the captured plane itself.
7. **The switch.** Every value but 1 and 2 is refused, and so is any value while the rule is off.
8. **Memory.** The largest stack the owner makes still folds, or the program says why not. A silent
   wrong picture or a crash fails.
9. **The blind count.** The new side is preferred at least as often as the old.

## Part two: the review (written after the key and the record)

**Verdict: FIT TO MERGE behind its switch, unset by default.** It is not fit to be a default or a control. The change is exact, safe when
unset and visible on the black jewel beetle. It is **not a gain on every subject**: on all four windows that the lane did not fold,
foreign light rises, on one by next to nothing. Size 1 is worth **one whole render of the black jewel beetle**, for a look. Statements are
MEASURED unless marked.

**The blind count.** Of 24 places: new preferred 9, old 1, alike 14. Of the six that were sure or fairly sure, all are the new side. The
one for the old (beetle-2, 1) is weak. Line 9 PASSES. The best places to show are beetle-1 place 6, beetle-1 place 1 and scarab-2 place 2.

### The claims
| Claim | Holds? | What I ran |
| --- | --- | --- |
| 1. Unset gives today's bytes | **Yes**, on one window | my own builds of main and of the head fold the beetle alike in all three states on both folds, 6 of 6 ([folds.txt](qf-hazefine/tables/folds.txt)) |
| 2. Card equals processor | **Yes** | 0 values differ with size 1 on four windows: beetle, both weevils, the small dragonfly one |
| 3. Foreign light not higher | **On the two named windows only** | next section |
| 4. The ground stays | **Yes**, and on the scarab too | below |
| 5. More lost cells held | **Yes** | 86 to 132 and 58 to 116 again; dragonfly 277 to 322 of 772 and 17 to 23 of 104 |
| Noise in few places | **Yes** | the same figures; not visible at full size |

### Foreign light on subjects the lane did not fold
The windows are cut from older dumps of whole renders and folded by my build of the head. Folded without the rule they match those renders
384 px in: at most 0.083 % of px are off by over 5 %. The large dragonfly window is the very rectangle the brief allowed me to fill, so I
**did not make the fill** and withdrew it from the queue. A first try with 896 px windows was void, because the engine then takes one size
of detail fewer; they are now 904 px.

| Window | Judged cells, size 2 to 1, % of px | Change, 95 % bar | All skin | Cells worse, better |
| --- | --- | --- | --- | --- |
| dragonfly, large | 0.675 to 0.709 | +0.034 [-0.025, +0.118] | 0.615 to 0.641 | 34, 36 |
| dragonfly, small | 0.499 to 0.523 | +0.023 [-0.004, +0.047] | 0.321 to 0.331 | 6, 4 |
| weevil, close | 0.064 to 0.150 | +0.086 [+0.026, +0.178] | 0.038 to 0.087 | 11, 0 |
| weevil | 0.030 to 0.031 | +0.001 [-0.000, +0.002] | 0.030 to 0.030 | 0, 0 |
| beetle (the lane's) | 1.36 to 0.67 | -0.690 [-1.009, -0.361] | 1.69 to 1.04 | 5, 85 |
| scarab (the lane's) | 0.70 to 0.59 | -0.106 [-0.175, -0.038] | 0.55 to 0.44 | 11, 20 |

**My line 3 FAILS.** Every one of the four rises. By my own limit of a twentieth it is a harm on the close weevil (2.3 times the share)
and, by a hair, on the large dragonfly window (5.1 %). Only the close weevil's bar excludes zero. The amounts are small, and on the
dragonfly the share stays under that of no rule at all; on the close weevil it does not (0.042 % without the rule). By eye the worst
dragonfly place shows a pale patch grown brighter ([dragonfly.png](qf-hazefine/crops/dragonfly.png), row 1: size 2, size 1, plane), and
other patches shrink (rows 3 and 4). On the close weevil I see a trace of haze between scales at most
([weevil-close.png](qf-hazefine/crops/weevil-close.png)). The lane's record rightly
says that its line 3 does not hold in general.

### The judge challenged
- **It can be fooled by dimming.** A fold dimmed by 5 % lowers the count everywhere (beetle 1.36 to 1.16). That is not what happens here:
  the share of too dark px also falls on all six windows.
- **It does not separate glints from skin.** My second judge does, in cells surely in focus ([read.txt](qf-hazefine/tables/read.txt)). On
  the beetle all three kinds of px gain; plain skin goes from 0.873 to 0.654 %. On the scarab only the glints gain (4.393 to 2.916 %);
  plain skin goes from 0.851 to 0.906 % [-0.002, +0.124]. So **my line 4 FAILS on the scarab**: its gain is tighter glints, not less haze
  on the skin.
- **"Held" counts a cell over a limit**, so it can rise by many small steps. It rises on every window here, also where foreign light
  rises. It cannot stand alone as proof of a better picture.
- **The subjects** are the two on which the replay had foretold a gain. The record says so, its status line does not.

### Ground, noise, switch, memory
- **The scarab's ground** can be read: 13 to 16 % of its window is plain ground. In my outline the mean moves by 0.0000 DN in every ring
  from 0 to 900 px, no px moves by over 1 DN, and no 8 px patch passes the limit. Line 5 PASSES. A plant of 0.5 DN reads 0.5000 in the
  mean; the patch limit is too coarse to see it. Where there is no fine grain the rule has nothing to act on, so this test could hardly
  fail (ARGUED). My outline stops 10 to 20 px outside the skin.
- **Noise.** The lane's 1.35 and 1.33 are right. They divide by the local light, so they weigh dark px most; in DN the worst calm cells
  are 1.02 and 1.00. At full size I see no added grain in the worst cells, and none beyond the captured plane's
  ([calm.png](qf-hazefine/crops/calm.png): size 2, size 1, plane, then both with the noise added again). Line 6 PASSES. The scarab's worst
  calm cell has a reference plane out of focus.
- **The switch.** My build refuses 0, 3, empty, 1.0, -1 and "one", and 1 or 2 without the rule. Line 7 PASSES (VERIFIED).
- **Memory.** The slots grow with the picture's size, not with the number of planes: about 1.4 GB more in each of two accumulators, as the
  lane says (DERIVED). At 60 MP they fill 86 % of the largest buffer the card binds. A picture over about 1.16 times that size is refused
  with a message, and `auto` goes to the processor. Line 8 PASSES from the code (READ), not from a whole render.

### Changes, most important first: nothing BLOCKS THE MERGE
1. CAN WAIT, but before anybody turns it on for a picture: put the table above into the lane's record and its status, so that "foreign
   light falls on both" is not read as "on every subject".
2. CAN WAIT: say in the record that the scarab's gain is at its glints.
3. CAN WAIT: replace "no ground read" for the scarab by the figures here.
4. CAN WAIT, before any talk of a default: timings, a whole render's memory, and a whole dragonfly beside the beetle.

### What I could not judge
No whole picture was made, so the finished look after the glint layer, restoration and Develop is open. The dump windows lack the whole
picture's gate thresholds; the match above says this matters little. Claim 1 rests on one window of mine. The large dragonfly window was
folded on the card only. One plane is not the truth where no plane is sharp.
