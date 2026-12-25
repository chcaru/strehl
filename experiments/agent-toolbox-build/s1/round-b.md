# Build step S1, round B: the merge taken apart, a merge in Python, measures and a blind sheet

> Lane `tb3-window`, branch `impl/tb3-window`, 2026-12-24. Continues [round A](README.md). Figures are MEASURED
> unless marked. No engine code was changed and nothing was built: the program is round A's. No whole render, no
> fill. Two kept windows were read, a black jewel beetle's (131 planes) and a green scarab's (182), both
> 800 px and both filled by an earlier build, so opened with `filled_by=`. Seconds are no timings.

## What was built

| Call | File in `scripts/bench/` | What it is |
| --- | --- | --- |
| `by_size(w, at, size, plane=)` | `by_size.py` | A piece of the merge size by size: the light each adds, the planes with the greatest part of it and what they hold together, how far planes were chosen, the sum before the clamp |
| `replay(w, vote=, choose=, last=, inside=)` | `replay.py` | The merge in numpy, with a function in the place of a step, held against the engine's fold of the same window at the first asking |
| `texture`, `foreign`, `noise_in`, `seam` | `measure.py` | Four measures, each with the input that fools it on its page and in a test |
| `blind(w, {name: picture, name: picture})` | `blind.py` | A blind sheet: places, sides and order by lot, two rows that show one picture twice, the key in another folder, scored once |

numpy alone; no new dependency.

## The merge in Python against the engine

`replay` was written from the engine's source, not from the pit lane's `replay.py`: the order of the
operations is the engine's, and so is the noise that it reckons with at the coarse sizes, which the engine reads from 32
made fields of its own. The lane's replay drew other fields; that was nearly all of its distance. With
the sum of those fields taken in another order (more exactly than the engine takes it) the beetle's window
read 0.031 DN and 0.90 at most; in the engine's order it reads as below.

| Window, switches | 99 % of the values within | the farthest | the same before the clamp |
| --- | --- | --- | --- |
| beetle, as the engine stands | 0.0005 DN | 0.05 | 0.0011, 0.05 |
| beetle, haze switch | 0.0005 | 0.05 | 0.0006, 0.05 |
| scarab, as the engine stands | 0.0007 | 0.07 | 0.0010, 0.07 |
| scarab, haze switch | 0.0008 | 0.07 | 0.0009, 0.07 |

Over the whole kept rectangle, edges too. The farthest values lie in light of 129,000 to 300,000 DN, where one
step of a 32-bit float is 0.008 to 0.03 DN. The pit lane's own replay read 0.061 and 0.143 DN (its reviewer's figures).
Read from the replay as it is committed; the engine's folds came from the card, and as the engine stands from
the processor too, with the same distances.

**The line.** 0.02 DN at 99 % of the values and 0.5 DN at any, with the clamp and without. It was set after the first
figures were seen, forty times over them, and under the first form of this very replay, which it would have
refused. Refused in the test: the averaging left out, the lift without its prediction, another table of
noise, another radius of the averaging gate, the haze rule left out.

**What it does not show:** that a cure is right. No engine holds a cure. The page says so.

**The pit lane's cure 2 in it.** As a `vote` of twenty lines, with the lane's own mask through `inside=`, it gives
the lane's picture: inside the mask half of the values are within 0.00002 DN and 99 % within 0.72 DN, where the cure
moves half of the values by 1.96 DN or more. The farthest is 372 DN off: the lane puts today's level back where hardly any
plane has weight, and `choose` cannot say that. The lane ranks sizes 8 and 16 px by the weights without the
haze rule; with the weights that the merge has under it, half are within 0.032 DN and 99 % within 123.
**So the cure in the tables below is a milder form than the reviewed one**: it ranks 8 and 16 px by the weights under the
haze rule, and where hardly any plane has weight it falls back to the mean of all planes.

## A first pit, taken apart

`by_size(replay(...), (4950, 3580), 32, plane=83)`, haze switch on, green only:

| Size | Light: merge | Light: plane 83 | First planes, and what four hold | Pattern held |
| --- | --- | --- | --- | --- |
| 2 px | -61.1 | -4.5 | 84, 83, 85, **47**: 53 % | 0.81 |
| 4 px | -253.7 | -8.0 | **47, 49, 50, 48**: 29 % | -0.30 |
| 8 px | -641.9 | -7.9 | **45, 46, 51, 54**: 33 % | -1.67 |
| 16 px | -556.5 | -363.9 | 83, 85, 84, **63**: 67 % | 1.43 |
| 32 px | -1197.0 | -1213.3 | 82, 83, 84, 85: 74 % | 0.99 |
| the sum | -918.7 | | the darkest plane has 143.6 | |

That is the pit lane's finding in one print: three fine sizes take their light from planes 35 off, and the clamp writes
the pit. Under cure 2 the same sizes come from planes 82 to 85 and the sum is 201.9.

## The measures, on both windows

Haze switch on; the whole kept rectangle; *cure* is the vote above with the merge's own weights.

| Measure | Beetle: today, cure | Scarab: today, cure | The reviewer's count |
| --- | --- | --- | --- |
| `texture`, cells under a half | 187, 153 of 6,556 | 513, 303 of 2,671 | |
| the same, pit 1 against plane 84 | 0.39 / 0.59, 1.02 / 0.99 | | 0.41 / 0.68, 0.98 / 0.99 |
| `foreign` | 2.250 %, 2.131 % | 0.759 %, 0.903 %; the reviewed cure 1.280 % | beetle 2.224 and 2.098; scarab 0.542 and 0.999, on skin alone |
| `seam`, 1 piece in 10 over | 19.3 %, 13.2 % | 9.1 %, 5.4 % | |
| the same with a step of 8 % planted | median +7.0 % | median +8.0 % | |
| `noise_in`, cure over today, lit skin inside the rim, where the cure acts | 1.008 at the median, 1 pixel in 20 over 1.16 | 1.038, 1.39 | 1.007 and 1.16; 1.036 and 1.39 |

The reviewer counted both forms its own way on the scarab: this one 0.685 % of the skin and 0.810 % of the sure cells, the
reviewed one 0.999 % and 1.211 %.

**New for the pit lane: noise on dark ground.** The reviewer's count took lit skin only. Where the scarab's cure acts on
ground, `noise_in` reads 2.49 times today's noise at the median, 1 pixel in 20 over 7.1 times; on the beetle's dark
parts 1.16 and 1.99. There the cure takes few planes where the merge averages many. A single plane is still
twice as noisy as that on the scarab. **That is before the clamp.** The reviewer finds the same (2.39 and 7.2), and that
on the scarab the clamp writes all of those pixels in green, today and under the cure: none of it is in the picture there. On
the beetle the clamp writes 95 % of them today and 27 % under the cure, so there 1.18 and 1.99 do reach it. It has become a
sixth line for the pit work.

The sharp plane that `texture` finds by itself is sure in 56 % of the beetle's and 43 % of the scarab's cells; on the scarab
its two ways of finding it agree in 56 %.

**Beside a glint it is not sure, and there the flat patches lie.** The reviewer's script names the same planes and gives the
same numbers, but judges other cells: 476 weak ones on the beetle, of which `texture` calls 322 not sure. So a cure
read 19 % mended by the print where the reviewer reads 62 %, and the reviewer's is right. Now `print(texture(...))` tells the weak
cells whose plane is not sure as well, apart. All of them would have been too many (675 more on the beetle, 1,522 on the
scarab, most never mended, for the plane was wrong), so it counts those whose plane half or more of the cells round
them name too, within 5. That rule was set after a look at both windows.

| Weak cells: sure, not sure | Today | The reviewed cure | Mended, both counts | The sure alone | The reviewer |
| --- | --- | --- | --- | --- | --- |
| beetle | 187, 313 | 153, 54 | 60 % | 19 % | 62 % |
| scarab | 513, 278 | 321, 57 | 56 % | 42 % | 65 % |

**The closing read** tried that rule on the dragonfly, where it was not set. Two judges called the named plane right in 68 and 80 %
of the 138 weak cells that it counts there, and in 3 and 2 % of the 1,261 that it leaves out. But the counts are no share of what
was mended: where every weak cell with a right plane was given that plane's own light, 83, 81 and 92 % were mended (beetle,
scarab, dragonfly), and the two counts fell by 77, 59 and 53 %. So the page sends to `plane=` for one patch, and lets the counts
say better or worse only. `why` now calls its last size what it is, all light that is larger.

**What fools each**, held in `test-bench-measure.py` and `test-bench-replay.py`:

| Measure | Fooled by |
| --- | --- |
| `texture` | the crisp pattern of a glint that adds less than half of the skin's own light, planes away from the skin: it is taken for the sharp plane, and a picture of it gets full marks. With `plane=` it does not. Noise and a foreign pattern raise `strength`, and `alike` falls. A smooth veil of twice the skin's light: full marks, and `foreign` finds it all |
| `foreign` | a glint blurred in one of the 17 planes round the sharp one; light under a fifth of what is at home; a flat dark disc, 0.000 |
| `noise_in` | a choice that jumps from pixel to pixel: the picture is rougher, the figure is not; a ratio on ground that the clamp writes |
| `seam` | glints beside every piece of the edge (it then judges none, and says so); black ground, left out uncounted; a reference with the same step; an edge soft over more than 3 px; a step brighter and darker by turns, -1.0 % at the median and 8.5 % at 1 in 10 |
| `blind` | a judge who knows the change. The two double rows find one who always sees a difference. A change in one corner: 7 of 8 rows showed none |

## The checks

`BENCH_PROGRAM` names round A's program; each file is run as `python -B scripts/<file>`.

| File | Result |
| --- | --- |
| `test-bench-replay.py` (new; the made stack and the engine) | 16 of 16; 18 of 18 with the two of the review |
| `test-bench-measure.py` (new; no engine) | 21 of 21; 27 of 27 with the six of the review |
| `test-help.py` (every page's example runs; numbers and promises of the seven pages bound to the code) | 43 of 43 |
| `test-bench.py`, `test-bench-lost.py`, `test-shelf.py`, `shelf.py --check` | 22, 10, 64, sound |

**Faults put in on purpose**: 24, one at a time, in a copy of the scripts (13 in `replay.py` and `by_size.py`, 11 in
`measure.py` and `blind.py`). At first two passed unseen, and each got a test: `texture` calling every cell sure, and
the noise of a plane reckoned with half its slope (every check had been a ratio, in which the slope falls out; now the
noise is held against the window's own). With those tests all 24 are caught.
After the review six more in the new count of `texture`, all caught, one only after a test with black ground was added.

The made stack here is a drawing: that `replay` equals the engine rests on the two real windows above as well.

The search leads to the right page for 17 of 21 wishes in a stranger's words. The wishes are the author's own.

## The reader's review

Fit to merge, once fifteen sentences changed and `print(texture(...))` counted the weak cells it is not sure of. `replay` held
against the reviewer's own folds: 0.0011 DN at 99 % and 0.031 at most in the worst of three places; `by_size` names the
engine's own winners. `foreign`, `noise_in` and `seam` give the reviewer's numbers over the same cells; `blind` was scored on
200 sheets without a wrong key. The fifteen stand as the reader wrote them. Two more were found on the way: `by_size` at its
default of 32 px misses the fault of a pit some 18 px wide that 12 px shows, and its page says how to choose; `why` refused a window
that another build filled, which `filled_by=w.build` has mended.

## The design says, I built

| The design says | I built | Why |
| --- | --- | --- |
| `fold(w, rule=, placebo=)` with `give`, `vote`, `share`, `bounds`, on the card | `replay(w, vote=, choose=, last=)`, in numpy | A rule in the engine is step S3. This one needs no build, and says how far it is from the engine. `vote` and `choose` are the design's `vote` and `share` with arrays in place of a pixel at a time; `last` is freer than `bounds`; `give` has no counterpart yet |
| eighteen calls, all else on the shelf | seven more names in the package, each with a page | The order for this round asks for a page each. `by_size` and `replay` need the inside of the merge, which a tool of the shelf does not get: the root's ruling is that they are calls of the window's family and stay calls. The four measures and `blind` are bound for the shelf, once a tool there can take a window; until then they are calls of the bench under "Other words", and each page ends its Cannot by saying so |
| `a.sizes(place)` (the list for round B) | `by_size(w, at, size)`, also of what `replay` gave | It needs a page of its own, and the engine's folds do not hand out their weights |

A part in `by_size` counts what an averaged sample takes from every plane, so that the parts are what the light is made
of. It is therefore smaller than the share of the weight that `w.why` names.

`lost` and `why` as mended: `test-bench-lost.py` 17 of 17 and `test-bench.py` 22 of 22. `test-help.py` 45 of 45. Its first
run failed two new tests: one on the order of two refusals in `lost`, mended there; one asked at a pixel that the haze rule does not
move, and now asks where it moves most.
Fourteen more faults put in: all are caught, two of them only after a test was added for each (`PLACED`, and a merge that goes through no mosaic).

**Merged with main and its true look** (29a7c7063), nothing built: the program is the one that step P1 built from
main with round A in it, and round B changes no engine code. On the merged tree: `test-help.py` 55 of 55, `test-bench.py` 22,
`test-bench-lost.py` 17, `test-bench-replay.py` 18, `test-bench-measure.py` 27, `test-bench-p1.py` 48 (its first run failed one:
a file of the queue was removed in the moment in which a waiting program read it, which Windows refuses; four runs after it passed), `test-shelf.py` 64,
`shelf.py --check` sound, the design's `check.py` passes. The first screen has 42 lines, 45 where
neither the program nor the store is named; no call was dropped.

## The place with ground, for a fill on the root's word

Green scarab, corner (1300, 2560), 800 x 800 px, upright: the edge of its left wing case, full of glints, beside
black ground, with the hairy middle leg across it. 44 % of the place lies under 0.0012 of the sensor's white in the
master, some 280,000 px of ground; hairs of the leg and of the edge stand free in it. Read from a finished master, no
fill. The commands, one job each, 40 GB of commit room:

```
JOB_COMMIT_ROOM=40 python -B job.py run fill-ground 40 -- python -u -B fill.py ground
JOB_COMMIT_ROOM=40 python -B job.py run fill-glints 40 -- python -u -B fill.py glints
```

in the lane's folder on G:; the second is the one still owed for `w.worst`. Neither has run.

## `lost` and `why`, mended

**What `lost` prints.** It named every plane with a hill of detail as sharp. Now it names the plane with the most fine
detail, says that the answer is reckoned from it, and calls another hill "another surface, or the blurred rim of
something bright, and so may be" the first. Where no plane has detail over its noise it gives no share of detail.

**`why(w, x, y, recipe)`** tells the merge under other switches and names those that differ from the fill's.
`filled_by=w.build` tells a window that another build filled, for a look. It keeps the merge of the last recipe only.

**`lost(w, at, shots=False)`** asks the window alone; no program runs. The noise in a plane's band of fine detail is
reckoned from the variance that the window kept, white, times the plane's own share at the finest size. At quiet
places of the two windows the reckoned noise is 0.038 (in units of the kept variance) and the read 0.035 to 0.040.

| 36 places of 96 px a window, planes against shots | Beetle | Green scarab |
| --- | --- | --- |
| the same answer | 32 | 34 |
| the sharpest plane the same, within 1, within 3 | 32, 36, 36 | 19, 31, 36 |
| where they differ | three times the shots say "in the master only" and the planes "in both"; once the planes say "not still" | twice the planes say "in the shots only" where the shots say "in both" |

Which of the two is right at those six places nobody has looked at. The scarab's window kept no map of its placement, so
its shots were laid by the map that its fill was given.

## The whole picture: what it would take

Read from the code, and from two trials on kept windows. Nothing was built in the engine.

| Wanted | What is there today, without a build | What is missing |
| --- | --- | --- |
| **Winner and weights** | `STREHL_PYRAMID_WEIGHT_DUMP=<prefix>` on a whole render writes for each size the plane with the most weight, its share, and how many planes count (`arg.i32`, `conc.f32`, `neff.f32`), with the planes' numbers | It turns the card's fold off, so the whole stack folds on the processor. And it notes the weights *before* the haze rule: under the haze switch its winner is not the merge's. The weight of every plane is in no file |
| | Beside a master: `.depth.tif`, a coarse map of the sharp plane that the restoration measured. It is not the merge's winner | |
| **The planes, tile after tile** | `--keep-window` takes a place as large as the picture: one ordinary render, every plane, whole. About 58 GB for 131 planes and 79 GB for 182 (DERIVED from the bytes of the two windows) | Whether the card can hold a picture's planes beside its own work is UNVERIFIED: 0.8 GB more in a buffer that has a limit. If it cannot, the fold goes to the processor by itself; `STREHL_GPU_FOLD=on` makes it stop instead |
| **Winner and weights from those** | Python cuts a tile out of the kept picture as a window of its own, and the engine folds it: `fold(tile, on='processor')` has the winner and its share, with the haze rule; `replay` has every plane's weight | The file that cuts and joins the tiles. Some hundred tiles are, in work, a fold of the whole stack on the processor |

**A tile equals its window, tried on the Sternocera's.** Python cut 1,024 of its 1,296 samples a side out as a window of its own,
and the engine folded both on the processor. In the 256 x 256 px that have today's border round them the farthest value is 0.001 DN off,
under the haze switch 0.004; the winner and its share are the same at all eight sizes. Without the switch the tile is
0.0005 DN from the whole render. It is a small place, on one subject.

**What a build would add**, in the order of what it saves: the winner noted on the card (the shader has to write it; the
pit-floor lane's scratch program did so without the haze rule); several places from one render, for whom 58 GB is too
much; the dump after the haze rule.

**Proposed:** no build. One fill of a whole picture on the root's word, after a check that the card takes it, and the
cutting of tiles in Python.

## The row's test: the subjects

| | A window that is kept | To be filled |
| --- | --- | --- |
| No beetle | Two crossed dragonfly wings, 151 planes, 1500 x 3400 px, kept by lane `tb4-wild-peel` with an older program, without the haze switch | The same stack, the haze switch on: 800 px round (2800, 3500), where the wings cross beside a bright sheet |
| One shot a plane | none | The chia seeds, 130 single shots, no beetle either: `STREHL_PIXEL_SHIFT=off`, the haze switch on, 800 px in the middle of the picture |

**The dragonfly's window without the haze switch, tried now** (a copy, form 1 to 3, its hashes taken today, folded
with `filled_by`): card and processor agree bit for bit. 684 px and more from a cut edge the farthest value is 0.071 DN from
the whole render; today's program keeps 896 px. That older fill kept 384 px, and there its whole place is up to 5.4 DN off, so
as it was filled it would not pass. Put back on purpose, over the same inner part: the gate's thresholds left out 36
DN, each plane's noise 4,442, two sizes 3,161: all fail. The half-stacks left out: 0.16 DN, which the line does not see.
**Not shown: anything against a whole render under the haze switch.** That is what the two fills are for.

`fill.py wings` and `fill.py seeds` in the lane's folder fill them and then ask the row's test, with the three faults.

## Owed in this round

The whole picture, once decided; the row's test, on the root's word for its two fills; the two fills of the scarab.

**For the next round of the bench**, from a lane that used it as a stranger to go through a finished picture:

- `lost` says "in both" at plain made-up squares, and only `.holes` hints otherwise;
- no page says that a window from another build opens with `bench.Window(path)`;
- `S.where` cannot place a picture that was made outside the bench;
- `window` takes the middle of the place, not its corner, and its page should say so in its first lines.

Four places of that lane are ready to fill on the root's word, 800 px each on the green scarab, under the switches of the master that
the chosen picture was made from. A fifth with `STREHL_FUSION=depth` cannot be filled: `--keep-window` refuses that switch.
