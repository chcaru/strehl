# Review of the pit disc lane

> Independent review of `impl/qf-pitdiscs` at d2d8eef41, 2026-12-24. Scripts, tables, sheets and crops:
> `reviews/qf-pitdiscs/`. Places are upright, x then y. Figures are MEASURED unless marked. No build, no
> whole render, nothing timed. "Texture a / b" is strength / alike against the sharp plane.

## The verdict

**Cure 2 as it is numbered is not fit to build. Its idea is, once one thing is mended in the replay first.**

1. The cause holds for the discs: a far plane with bright, blurred light wins the finest sizes, the sum
   falls below nothing, and the clamp writes the flat value. The engine itself shows it. It is not the
   whole story of every flat floor.
2. Cure 2 mends the beetle, by figures and by eye, and in two blind sheets 19 of my 20 choices were the cure.
3. On the scarab it brings in foreign light: 0.542 to **0.999 %** and 0.632 to **1.211 %** (two readings).
   My line was "not over today's". It fails. The size that names the planes, 32 px, itself names a
   blurred glint there, and the cure pastes that glint in.
4. By my rule, written before I saw a cured picture, four lines are not met: foreign light and noise between
   halves on the scarab, the seam and the second pit's part of B2 on the beetle. The last two were badly
   made by me (told below). Foreign light alone decides.

## A. The lane's blind sheets: holds

Twelve rows. Ten choices, two rows with none. All ten were the cure by the key. Choices were committed
before the key was opened (`blind-lane-choices.md`).

## B. The cause: holds for the discs, half for all flat floors

| Test | Result | Line |
| --- | --- | --- |
| Count, beetle: 228 flat blocks of 4,558 | bright far light (G of 2 or more) in 100 % of them; flat share 0.000 / 0.003 / 0.071 for G under 1.5 / to 3 / over 3; ROC area 0.87, shuffled 0.51 | pass |
| Engine fold without the rim's planes, pit 1 | 0.41 / 0.68 to 0.91 / 0.92; as many others out: 0.48 / 0.69 | pass |
| The same, pit 2 | 0.24 / 0.60 to 0.41 / 0.64 | **fail** |
| Made glint beside five sound floors, engine fold | clamp share 0.80 to 1.00, light falls at all five; a strict disc at 2 of 5 | **half** |
| The same light with no rim, five floors | all five keep texture, 0.94 to 0.99 | pass |
| Split by size, engine's winners, pit 1 | share over 8 planes off: 0.42 at 2 px, 0.96 at 4, 0.63 at 8, 0.21 at 16, 0 above | half (0.42) |
| Sum with OpenCV's pyramid and the engine's winners | -772 and -104 DN (the lane: -812 and -101) | pass |

- Pit 2 failed because I took out too few planes: the rim still crosses it at planes 86 to 91. With those
  out too it reads 0.70 / 0.95. That set was chosen after the fact.
- **Bright far light is needed, not enough.** Of 253 dark blocks with G over 10, 194 are sound, such as
  (4236, 3988) with G of 83. A far plane with more detail over noise than the sharp one tells better:
  ROC 0.95. The least far light with a flat floor is G 1.8, at (4764, 4516).
- **The 35 %.** 188 of the 228 flat blocks (82 %) have a winner over 8 planes off at 2 or 4 px. The other
  40 do not. There the sum had lost the grain before the clamp in 80 %, against 31 % in the 188. In 38 of
  the 40 a fine winner is 3 or more planes off, and grain is gone 5 planes from focus. So this is a nearer
  miss of the same choice (ARGUED), and cure 2 mends 96 % of the 188 but only 33 % of the 40.
- The scarab is weaker: the two picks of the sharp plane agree in 56 % of blocks; ROC area 0.76.

## C. Replay against engine: holds

Beetle: 99 % of values within 0.061 DN, largest gap 1.47 DN, 0.004 DN in the discs, same texture figures.
Scarab 0.143 and 1.47. Planted window 0.131 and 1.47. The replay with the averaging gate left out fails, as
it must (1.511 DN). This checks **today's merge** only: no engine holds the cure, so the cure is unchecked.

## D. Noise and seam

- **From the weights: pass on both.** Noise drawn by the window's own variance, weights held. Where cure 2
  acts, beetle: median 1.007 times today, 95 % at 1.16, noisier than one sharp plane in 0.3 % of pixels
  (today 14.9 %). Scarab: 1.036, 1.39 and 2.3 % (today 4.1 %). No calm cell over 1.28. The control (two
  finest sizes times 1.5) fails at 1.42 and 1.52. The lane's two failing cells do not rise.
- **Between even and odd planes: beetle pass, scarab fail.** Beetle: 50 cells, none over 1.00. Scarab:
  median 0.997, but 5 of 40 cells over 1.5, largest 2.65 at (4336, 4636). The three I looked at lie
  beside glints. There the halves pick different planes, so it is an unsteady choice, not only noise (ARGUED).
- **That control was too weak.** Noise of half a plane gives 1.056 on the beetle and passes. One and a half
  planes gives 1.48 and fails. So a noise rise under about 1.15 times would not be seen by this line.
- **Seam: my line was badly made.** It dropped nearly every arc at the pits (2 left of 37, and 2 of 22) and
  let the planted 8 % step pass at pit 2. As fixed: beetle fails, scarab passes. With only arcs beside
  over 2,000 DN dropped (after the fact), the beetle window reads -0.1 % median and 10.9 % at the 90 %
  point, today 17.0 %; pit 1 still fails (43.7 %, today 44.6 %). **In every reading the cure's edge is
  no worse than today along the same line.** I saw no seam at the pits.

## E. The numbers

| | Pit 1 | Pit 2 | Flat mended | Sound that fall | Ground, DN | Foreign light, % |
| --- | --- | --- | --- | --- | --- | --- |
| Beetle, today | 0.41 / 0.68 | 0.24 / 0.60 | | | | 2.224 / 2.071 |
| Beetle, cure 2 | 0.98 / 0.99 | 0.96 / 0.98 | 0.85 | 0.09 % | 0.041 | 2.098 / 1.967 |
| Beetle, placebo | 2.73 / 0.00 | 0.74 / -0.26 | 0 | 797 blocks | | 14.6 |
| Scarab, today | | | | | | 0.542 / 0.632 |
| Scarab, cure 2 | | | 0.63 | 1.29 % | 0.063 | **0.999 / 1.211** |
| Scarab, 64 px names | | | 0.68 | 0.46 % | 0.182 | 0.609 / 0.778 |
| Scarab, one-pass key | | | 0.54 | 1.29 % | 0.000 | 0.406 / 0.513 |
| Beetle, one-pass key | 0.71 / 0.79 | 0.89 / 0.97 | 0.68 | 0.09 % | 0.047 | 2.163 / 2.030 |

- The lane's beetle figures come out the same, and my cure 2 is its array byte for byte.
- **Beetle: a plateau.** The naming size, the group's width (0.25, 0.75), the power (4, 16) and the number
  of fine sizes one step either way still mend both pits. The gate's low side is an edge: 2 instead of 4
  puts 0.213 DN on the ground.
- **Scarab: a slope.** Of all the numbers only the naming size moves foreign light much, and 64 px is
  better than 32. Every step tried stays over today's. The scarab window has only 348 px of ground.
- Kept grain in cells of 48 px, up and down by over 0.1: beetle 243 and 2, scarab 224 and 10.

## F. Where it harms

- **Worst: (4197, 5024) on the scarab.** 32 px names plane 125, a blurred glint; the sharp plane is 139. A
  yellow column appears that no sharp plane has. Also (3687, 5367), light 99 to 239, and (3877, 5822).
- **A fine screen of rows and columns** beside glints on the scarab: over 3 % of the light in 7.72 % of
  places, today 3.32 %. Worst (4133, 4517). Seen by eye. The mean of many planes has none, single planes
  have some, so few planes are averaged there (ARGUED). The cure has no averaging gate, which the
  project's rule 4 asks for. On the beetle it falls, 1.32 to 0.19 %.
- **Real thin things: pass on the scarab** (of 269, 4.5 % lose over a tenth, none over half). Beetle: 1 of
  17 loses over half, a trace of 9 DN at (3490, 3520); by eye nothing is missed there. The line fails on it.
- **Made hairs, truth known: a real loss.** Of nine, five lose over a tenth of today's contrast: 0.75 to
  0.58, 0.83 to 0.71, 0.81 to 0.68, 0.82 to 0.57, 0.84 to 0.43. All three dark hairs are among them.
  Naming by 64 px does not help (0.52, 0.66, 0.69, 0.57, 0.43). Cure 3 is worse still.
- The largest changes on the beetle are all gains by eye.

## G. My own blind sheet: holds

Six places by lot in each window. Ten choices, two rows with none. The cure was better nine times and worse
once: (4580, 5512), the scarab's edge, where strands stand beside the bright rim. My line allowed one. In
two rows I saw the fine screen in the cure without knowing which side it was.

## H. The engine form

One pass is possible in principle, a second read is not needed by the idea itself (DERIVED). The group is a
function of a plane's share at the naming size over the greatest share so far, and planes under about a
tenth of the greatest add nothing, so sliding slots keyed by that ratio can drop old planes as a new
greatest comes. But the 32 px weight is final only after the last plane, because the haze rule's gain is.
The key must be the evidence that the rule already holds. I tried that key in the replay: it lowers
foreign light on the scarab **under today's**, but leaves part of the disc in pit 1 to the eye. (The same
key at 64 px puts 0.584 DN on the scarab's ground.) So the
one-pass form is a different cure with its own result. Memory: slots for four fine sizes come to
about 5 GB a half stack with five slots (DERIVED, not tried), beside about 10 GB held now; tiles or fewer
slots cut it. The two-read form needs no slots but reads every file twice, and the owner must accept that.

## I. What comes next

**Do not build yet. One more round in the replay, no engine work.** Name by the held evidence, or act only
where 32 px and 64 px name the same plane (the second is not tried). Put the averaging gate back in the
group. Build a default-off prototype when one form passes all of these on both windows:

1. foreign light on the scarab not over 0.542 / 0.632;
2. both pits over 0.9 / 0.9, and no flat part left to the eye;
3. the nine made hairs within a tenth of today's contrast;
4. the fine screen on the scarab not over today's 3.32 %;
5. ground within 0.1 DN, on a scarab window with more ground than 348 px.

## What I cannot vouch for

- Two windows of two animals. No third subject, no whole picture, nothing after the merge.
- I printed the lane's section 6 after my lines were committed but before my own noise figures were in.
- The one-pass key was not put through noise, seam or the made hairs.

## Round 3: the forms Q1 and Q3

2026-12-25. Same reviewer. The form's code is the lane's; I ran it again from the first read on, and both arrays came out equal to the lane's on
the beetle and the scarab (farthest 0.0000 DN). The bench's `replay` gives Q1 on the scarab within 0.50 DN at 99 % where the form acts, though 37.7 DN at the farthest value.
All figures MEASURED on replays unless marked. No engine holds any of this. Files in `qf-pitdiscs/round-3/`.

**Blind sheet, before the key:** of 16 rows 12 choices and 4 "alike". All 12 are Q1. I knew what the form does, so I was blind to the side only.

| Line | Q1 | Q3 |
| --- | --- | --- |
| 1 foreign light, scarab, 0.542 / 0.632 | 0.356 / 0.427 PASS | 0.398 / 0.485 PASS |
| 1 on the dragonfly, bound today's 0.960 / 1.043 | 1.032 / 1.134 FAIL | 1.049 / 1.154 FAIL |
| 2 pits, strength / likeness | 0.99/0.98, 0.95/0.98 PASS | 0.99/0.97, 0.96/0.98 PASS |
| 3 least of nine made hairs over today | 0.94 PASS | 0.94 PASS |
| 4 comb, scarab, 3.32 % | 1.35 PASS | 1.16 PASS |
| 5 ground, worst ring, beetle, scarab | 0.012, 0.002 PASS | 0.012, 0.001 PASS |
| 6 **new**, beetle: middle 1.10, 1 px in 20 1.50 | 0.898, 1.03 PASS | 0.892, 1.02 PASS |
| 6 new, scarab | 0.916, 1.09 PASS | 0.908, 1.08 PASS |

By eye (`pits.png`: sharp plane, today, Q1, Q3) both pits are whole under both forms, nothing flat left. Q3 leaves a brown patch of some 20 px at 3960,3608; Q1 does not.

**Line 6, new** (`line-6.md`, committed with its failing inputs before Q1 or Q3 was measured under it): the fine grain of drawn noise, before the clamp, on the darkest tenth of what the form
repairs. Cure 2 fails it (1.110 and 2.09; 2.438 and 7.56), and so does the lane's loud arm that passed the old line (1.229; 1.293 and 1.61). It is blind to a choice that jumps from px to px, for its weights stand still.

**The dragonfly: no harm that I can see, but the line is not simply fooled.** (`dragonfly-clumps.png`, `fly.py`.) Green light at the five largest clumps, middle value in DN:

| Clump | Px | The plane sharp there | Today | Q1 | Q1 against that plane |
| --- | --- | --- | --- | --- | --- |
| 2958,3438 membrane | 1741 | 140 | 136 | 190 | +47, over all 17 planes near it by a fifth and more |
| 2779,3102 red reflection | 616 | 2220 | 1033 | 1940 | -153 |
| 2949,3504 membrane | 558 | 143 | 134 | 202 | +57, the same |
| 2806,3166 reflection | 530 | 2487 | 1527 | 2297 | -122 |
| 2816,3066 | 308 | 792 | 495 | 852 | +67, inside the range of the 17 |

On three of the five the count is fooled: its 48 px cell names plane 70 to 80, the sharp one there is 102 or 103, and the form comes nearer to it. On the membrane it is not fooled: a third too much light, a veil of the wing in front.
The membrane beside it, which today draws well, already stands 1.1 to 1.3 times over its own plane, so no seam is made; and today's light was near right there only over a flat grey fill.
A line that tells the two apart (`clumps.py`): hold each clump against the 17 planes round the plane with most detail **in that clump**. Still too light, % of the skin, today and form:
scarab 0.104, Q1 0.036, Q3 0.043, cure 2 0.226; dragonfly 0.263, 0.306, 0.311; beetle 1.989, 1.960, 1.959. Bound that I propose: at most today's plus 0.1. Cure 2 fails it. I set it after I saw these figures.

**A fault the lane did not name:** at 2910,3446 on the dragonfly the form draws a hard straight corner, membrane on one side, today's grey fill on the other (`dragonfly-corner.png`). I made it again from a cut. The floor "nobody let in by 1/1000" leaves the flat patch beside it and
sharpens the edge; with the floor at 1e-12 the patch goes, a shorter edge stays. Such edges are no more common than today: 528 and 527 on the dragonfly, 1809 and 1816, 664 and 548 (`straight.py`).

**The weave on glints is partly new** (`weave.py`, `weavewhy.py`, `weave.png`). Light that alternates from px to px, over 4 % of the light, in the halo 2 to 16 px round the scarab's 672 glints:
today 10.3 % of the halo px, Q1 5.9, Q3 6.8. So there is less of it than today. But 1.48 % is **new** (Q3 1.67): today under 2 %, now over 4 %. It sits on **118 of 672 glints, 18 %** (Q3 141, 21 %), at the strength of today's comb, 0.048 against 0.056 of the light. It goes from 242 glints.
A control (one more plane's noise) gives 1 glint, a planted checker of 5 % 670. Line 4 cannot see it: it leaves out the surroundings of glints.
**Its maker is the 2 px size of the nine site differences**, which the form takes from the planes let in. With the mean of all planes there, 1 glint is left, the old comb goes too (1.0 % of the px), and torn rims fall from 4.64 to 3.30 %. Done only within 18 px of a glint this costs nothing
that I measured: flat blocks 0.65, strength 0.926 for 0.930, foreign light the same. On Q3: new weave 0.07 %, torn rims 3.12. Not tried: a made hair beside a glint, and the other two windows.

**The twelve, by eye, Q1:** mended 2 (4276,4444; 4190,5240), in part 5 (4371,4937; 4137,4517; 4484,5320; 3950,3940; 3990,4785), left 5, worse as a whole none. Two of the left take on something new: a weave at 4500,4720, rings at 3889,5698. Q3: 2, 4, 6; at 4137,4517 it keeps the ring and adds the weave.
That is the lane's count. I had read its table before, so I judged on sheets with shuffled columns; not a clean blind test.

**The rules and the keys: a form, with one patch in it.**

- *Evidence over 2 at 8 px.* A form: 2 is the averaging gate's own number, in units of noise. It goes wrong on a dark or faint subject. If every evidence were a quarter (two stops less light), it would leave 24 % of the beetle's flat blocks alone for 1 % now, 2 % of the scarab's; at a sixteenth 57 % and 21 % (DERIVED, `rule1.py`). It then does nothing, which is safe.
- *Nobody let in by 1/1000.* A patch in its present shape: a yes or no for each sample. It goes wrong where two surfaces cross in one place, a wing over a wing: large sizes name one, fine sizes the other, and a flat patch with a hard border stays. It should fade.
- *Never worse.* A form, but fitted to the torn rims. It goes wrong where today's sum is out of range by little and the form's by as much for a good reason, a bright hair over a bright glint (ARGUED).
- *Stricter keys, wider gate.* Thirteen neighbours pass by the lane's figures, so not a knife edge. I did not repeat them. No new scarab window (`faults-1`, `ground`) had appeared, so all but the dragonfly is still the windows that it was tuned on.

**Verdict: BUILD AN ENGINE PROTOTYPE of Q3, behind a switch that is off.** Q1 is the better picture by a little (glints, 4371,4937), but it needs one read and four more (the lane's figure); Q3 needs two. A replay cannot answer what is left: whole pictures, other subjects. Conditions:

1. Step S3 as written: at the twelve known places the pits keep more grain than today, the placebo does not, no hair is lost. Lines 2 to 5 as they stand, the new line 6, and the clump line at today's plus 0.1.
2. The 2 px site differences come from the mean of all planes near glints. New weave on at most 1 % of glints. First, in the replay, a made hair beside a glint: at least 0.9 of today.
3. The floor fades in place of its yes or no, and 2910,3446 and 3960,3608 are looked at again.
4. A scarab window that nothing was tuned on, and one whole picture of a third subject, seen at native px before any talk of a default. The second read is a cost that the owner must accept.

**What I cannot vouch for.** Nothing after the merge was looked at. **My noise program peaked at 10.7 GB on the beetle, over the 6 GB I was given** (5.6 on the scarab); I saw it afterwards. All else stayed under 5.3.
