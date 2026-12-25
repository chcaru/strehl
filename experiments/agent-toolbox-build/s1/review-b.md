# Reader's review of round B: the merge taken apart, and five measures

> `tb-review-s1b`, 2026-12-24, of 04333034d on `impl/tb3-window`. Lines fixed first: [review-b/lines.md](review-b/lines.md).
> Scripts and tables: `review-b/`. MEASURED unless marked. Folds: mine, on the processor, under the PC's lock;
> `replay` was held against those (given to it in place of its own two). *Mine* means my scripts of the pit disc review, run again on fresh copies.

## Verdict
**Fit to merge once the sentences in (d) change and `print(texture(...))` also counts the weak cells it is not
sure of.** `replay` is the engine's merge. Four measures are the same thing as mine. `texture` gives my numbers,
but judges other cells, and leaves out most of the flat ones.

**An error of mine, found on the way, that bears on round 2 of the pit lane.** I wrote that the scarab's window has 348 px
of ground. False: I bounded ground at 8 DN, and the haze over it stands at 10. Bounded at 12 DN there are 340,000 px
(`review-b/scarab-overview.png`). On them the fifth line (0.1 DN in every ring) reads:

| Worst ring, DN | cure 2 | one-pass key | U1 | U3 |
| --- | --- | --- | --- | --- |
| scarab | 0.48 **fail** | 0.89 **fail** | 0.64 **fail** | 0.62 **fail** |
| beetle, ground at 12 DN too | 0.07 | 0.14 | 0.15 | 0.15 |

It is blue alone (today 3.9 DN there), within 64 px of the edge; green and red stay within 0.08. Lifted until 80 DN is white, a faint blue
shade is seen (`review-b/scarab-ground-places.png`). No new window is needed for line 5. U1 and U3 are the lane's arrays, read only.

## (a) One number, one thing
| Measure | The same as mine? | Figures, theirs and mine |
| --- | --- | --- |
| `texture` | the numbers yes, **the cells judged no** | same plane in 99.9 % of cells, strength within 0.0005, alike 0.0000. Under a half today: 187 and **476** on the beetle, 513 and 609 on the scarab |
| `foreign` | yes | over the same cells equal to 0.001 of a point: beetle 2.071 and 1.967, scarab 0.632 and 1.211. Over its own cells 0.759 and 1.280, as it keeps the rim that I drop |
| `noise_in` | yes | lit skin: beetle 1.008, 1.16 and 1.007, 1.16; scarab 1.038, 1.39 and 1.036, 1.39. One plane within 1 % of the window's variance |
| `seam` | yes, as my `loose` form | beetle -0.1 %, 11.5 % and -0.1 %, 10.9 %; scarab 0.0, 5.9 and 0.0, 5.5; planted 7.1 and 7.3, 8.0 and 8.0 |
| `blind` | sound | 200 sheets: left 371, right 398 (3 spreads 42); no picture that is not what the key says; swapped answers score the other |

All inputs that must break them did (`noise_in`, two sizes 1.5 times as loud: 1.43 and 1.54).
**Where `texture` differs, mine is right.** Both name the same plane. Theirs then calls a cell sure only if the plane with the
strongest detail, whatever its light, agrees. Beside a glint it does not, and there the flat patches lie. It drops 322 of
my 476 weak cells on the beetle, and 5 of the 6 cells over pit 1. Of the cells it drops 47 % are weak, of those it
keeps 2 %. So the cure mends 62 % by mine and **19 %** by its print; on the scarab 65 and 42 %.

**The record's "cure 2" is not the reviewed one.** It ranks 8 and 16 px by the weights under the haze rule and falls back
to the mean of all planes. By my count it reads 0.685 / 0.810 on the scarab, the reviewed one 0.999 / 1.211. Say so in the table.

## (b) `replay` and `by_size`
- **`replay` holds.** Against my folds, 128 px round each place: pit 1 0.0010 DN at 99 %, farthest 0.031; pit 2 0.0002, 0.012;
  (4197, 5024) 0.0011, 0.031. Whole area 0.0005, 0.05 and 0.0007, 0.06. With no averaging the farthest is 19.3, 3.2 and
  0.77 DN: it breaks. My old replay reads up to 0.15 there. Memory: holds 2.1 GB, peak 3.1 before any function.
- **`by_size` holds.** Lights add up within 0.0007 DN; the sum over my disc of pit 2 is -100.6 in both. At one pixel it names
  the engine's winners (83, 88, 87, 94, 95, 95, 97, 98), the same shares. `why` refuses this window (another build filled it),
  so I read the engine's winners from my own fold. But the default 32 px piece at pit 2 names the sharp planes and says 0.86
  and 0.88 of the pattern is held; at 12 px it says -0.14 and 0.34. The disc is about 18 px wide.
- **My one-pass key gives 0.406 / 0.513, my figures exactly**, if today's merge stands in where the key holds nothing (99 % within
  0.24 DN). Written plainly it gives 0.379 / 0.476: `replay` then takes the mean of all planes. `h` does not hold the evidence,
  so the key had to come from my own array.

## (c) The new finding on dark ground
**True before the clamp, and not in the picture on the scarab.** Mine: 2.39 at the median, 1 in 20 over 7.2 (theirs 2.49, 7.1);
even planes against odd, with no noise model, 2.17 and 6.7. In DN 0.41 to 1.2. But the clamp writes 100 % of those pixels, today and
under the cure, in green: the green there does not change (fine spread 0.79 DN in both). On the beetle the clamp lets go (95 to
27 % of the pixels), so its 1.18 and 1.99 do reach the picture. Outside the mask 1.00, as it must be.

**A sixth line is needed**, since none of the five refuses it:

> 6. Noise from the weights on dark parts inside the mask (today's green, blurred by 6 px, at 12 DN or under): at most 1.15 times
> today's at the median and at most 1.5 times at 1 pixel in 20, on both windows. Beside it, the share of those pixels that the
> clamp writes, today and under the form.

Cure 2 fails it on both (1.18 / 1.99; 2.26 / 6.6). By the pit lane's own figures U1 passes (0.94 / 0.99; 0.87 / 0.99): not checked by me.

## (d) The seven pages
All seven examples run as typed. Fifteen sentences to change: 4 false, 1 too much, 10 read wrongly.

| Page | What is wrong | Instead |
| --- | --- | --- |
| `seam` | FALSE: "2 pieces of 37 were left, and a planted step of 8 % passed". Two pits, and another rule than this call's; by this one 25 of 37 are left and the step is found | "In a review 12 of 37 pieces round one pit were left out. Read .dropped before you trust a small .step." |
| `seam` | FALSE: `.dropped`, "how many were left out" | ".dropped, how many a glint put out. Pieces in light under 5 sensor steps, or with under 12 pixels on a side, are left out uncounted: an edge on black ground is not judged." |
| `noise_in` | FALSE: "with two votes, and compare". Averaged parts are the mean of all planes in both, so the figure is 10 to 20 % too small | "with choose=1 and, as weights, h.chosen[s] times each plane's share plus an n-th of the rest; two votes alone leave the averaged part the same in both" |
| `replay` | FALSE: "4 GB at the most"; the record has 4.7 | "3 GB at the first asking, up to 5 with functions of yours" |
| `texture` | TOO MUCH: a glint "gets full marks". Only one that adds under half of the skin's light; a brighter one leaves the cell unsure | "a crisp glint that adds less than half of the skin's own light is taken for the skin's detail, and a merge that shows it gets full marks" |
| `texture` | WRONGLY: `.sure` | "Cells beside a bright glint are mostly not sure, and flat patches lie there: look at .strength there too, or name plane=." |
| `texture` | WRONGLY: a 24 px cell at pit 2 reads 0.63 / 0.90, the flat part 0.21 / 0.46 at 12 px | "A cell that a bright edge crosses looks well textured: take cell= smaller than the patch." |
| `foreign` | WRONGLY: "a disc". Over the two discs it reads 0.006 and 0.000 | When: "There is a bright smear or a coloured veil on the skin. ..." Cannot: "see a flat patch no brighter than the planes: texture does." |
| `noise_in` | WRONGLY: prints 1.005 for the scarab, where the mask holds 2.26 | "The print is for the whole place: take n.now / n.today inside your mask." |
| `noise_in` | WRONGLY: "another noise" | "Where the clamp writes, nothing of this reaches the picture: ask written_by first." |
| `by_size` | WRONGLY: kept "1 whole, 0 none"; it printed 1.30 and -5.49 | add "over 1 it is too strong, under 0 upside down; a foreign pattern on top is not told" |
| `by_size` | WRONGLY: size | "Take the piece no larger than the patch: a larger one tells of the skin round it." |
| `replay` | WRONGLY: vote | "vote alone leaves the averaging as it was: give choose too. Where all your weights are 0, the mean of all planes is taken, not the engine's merge." |
| `replay` | WRONGLY: h "has the engine's own" | "h holds the weights, not the evidence behind them" |
| `blind` | WRONGLY: "how often a coin does as well"; a place by lot | "as well or as badly"; "A place by lot can be black ground, or one your change never touched" |

## (e) What fools each
All as said, each with its twin that is not fooled (`review-b/e.py`), but for `texture` above. One more for each: `texture`, a smooth veil
of twice the skin's light, full marks (`foreign` finds it all); `foreign`, a flat dark disc, 0.000; `noise_in`, a ratio on ground that
the clamp writes; `seam`, a step that is brighter and darker by turns, -1.0 % at the median (its 1 in 10 says 8.5 %); `blind`, a
change in one corner: 7 of 8 rows showed no difference. VERIFIED on made planes.

## Not checked
The 24 planted faults, the wishes, `replay` on one shot a plane, U1's noise. One script of mine (`b2.py`) peaked at 17 GB, over my
limit of 6: it kept all planes at once. That is my script's figure, not `replay`'s.

## Closing read
Read at ffb98ccd4, with the program of step P1. **Fit to merge once the seven sentences below change; the last needs one word in what `why` prints.** **`texture`'s rule is sound, not fitted.** MEASURED on a place it was not set on, the dragonfly, by two judges: the engine's own plane at
32 px, and the most detail in light bent by a square root over 72 px, which knows no merge (`g.py`, `g3.py`, `tables/closing-texture.txt`).

| Weak cells, plane not sure: how often the named plane is right (engine, second judge) | Counted | Left out |
| --- | --- | --- |
| dragonfly / beetle / scarab | 138: .68, .80 / 313: .94, .95 / 278: .74, .92 | 1,261: .03, .02 / 362: .08, .04 / 1,244: .07, .04 |

By eye, ten cells of each by lot: counted 8 (dragonfly) and 9 (beetle) right, left out none (`dragonfly-cells.jpg`: merge, named plane, engine's, strongest). No knife edge: 3/8 to 5/8 of the neighbours
gives .50 to .79 on the dragonfly.
**But the print is no share of what was mended.** Every weak cell with a right plane given that plane's own light: 83, 81 and 92 % of them (beetle, scarab, dragonfly) were mended, and the two counts fell by 77, 59 and 53 %. Some counted cells have a wrong plane, and some left out are flat (3 of 10 by eye on the beetle). Made planes: a steep slope (6 planes a cell) is left out whole; 25 cells under two glints count 12 false. A cell's own plane beats any rule, and `plane=` gives it: no new argument is needed.

| Page | What is wrong | Instead |
| --- | --- | --- |
| `texture` | WRONGLY: "Is the flat patch mended? Add the two counts" | "Is one patch mended? The print cannot tell. Look at the planes, name the one that shows its skin, plane=, take cell= smaller than the patch, and read .strength and .alike in its cells before and after: both near 1 is mended. The print then speaks of the whole place: leave it. For the whole place add the two counts of weak cells, before and after: they say better or worse, not how much. Where all was mended that could be, they fell by 53 to 77 %." |
| `texture` | not said, in Cannot | "A cell in neither count can be flat too: beside a glint, or on a steep slope." |
| `lost` | FALSE: "none of the arguments below that": `stack=` stands above master and is refused too | "It takes at, size and master= only." |
| `lost` | FALSE with shots=False: planes not placed "it does not look at, and says so" | "... and says so; with shots=False it cannot, for a window does not know them." |
| `lost` | not said: single shots; a window without a map ends in "cannot find the file" | "A window of single shots needs master= and the shots." and "map: needed for a folder, and for a window that kept none." |
| `why` | WRONGLY: ".values[k] plane k's own light"; k is a place in the list | ".values[n] is the light of plane .numbers[n]" |
| `why` | FALSE in print: "Detail of 128 to 256 px". The last size is all light larger than 128 px; the line written for it never prints, since that size is judged too | print "larger than 128 px", as `by_size` does; page: "The last size holds all that is larger." |

The fourteen and the new `noise_in` sentence are true: all planes with that recipe give today's merge (its test, run by me). Else `lost` and `why` hold: both examples run as typed; `why` gave the kept merge's own values, and told the haze rule apart; `lost` named my plane at 7 of 7 places by lot. 13 GB for `why` is UNVERIFIED. First screen: 42 lines, 45 with nothing named, every call on it. Tests with that program: 55, 22, 17, 18 and 27, all pass, none skipped.
