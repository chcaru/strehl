# The fine grid: lines two pixels apart in the finished pictures

Lane `qf-stripes`. Python only. No whole render, no fill, no new place of a stack. Everything here was
run by the author, but for the two blind readings and what is said to be a second reader's. The pass
lines were committed before the first run: [pass-lines.md](pass-lines.md). Places are x, y of the
finished file unless it says otherwise.

![worst place of the green scarab: chosen, newer, one sharp shot](worst.jpg)

## In short

| Animal | Chosen picture | Newer picture | At three times | At full size and below |
| --- | --- | --- | --- | --- |
| The green scarab | 723 cells of 8 px, 0.25 % | 10 | seen, 14 of 16 | a usual cell not, 9 of 16; **the worst dozen yes**, 11 of 12, if one looks there |
| The black jewel beetle | 25 | 13 | 5 of 6, too few to call | 4 of 6, too few to call |
| The second beetle | 0 | none was shown | nothing to see | nothing to see |

MEASURED with `python survey.py` and `python deck.py read`. The merge writes the grid; no sharp shot
has it. In the chosen scarab it is worst at 4532,5140.

## What was known before (searched first)

- [qf-glintnet.md](../qf-glintnet.md) found the cause: the site lift takes the differences between a
  colour's four sites apart by size and merges each size by its own votes. Beside a glint the sizes no
  longer cancel, and one px on, one px off is left. Its switch `STREHL_SITE_LIFT_DETAIL=whole` ends
  it. It is off by default, untimed, and refused beside `STREHL_PYRAMID_PITS=two-reads`.
- [qf-scarabglints.md](../qf-scarabglints.md) laid a render with that switch over the scarab's glints.
- The measures of before were for windows, with the planes in hand (`scripts/bench/nets.py`), or by
  hand for one picture. None could read a finished file by a call.

## The call

`stripes(picture, out=None, beside=, inside=, over=2, white=, most=60)`. It asks each colour, and
their mean, for light that goes one px up and one px down in step: over 10 x 8 px, very pure, or over
18 x 16 px, less pure. Nine lines of ten must hold. It gives cells with a strength, places, a count, a
count of chance, sheets and a map; `.mask()` is what `mix` takes.

| Control | Line | Result | |
| --- | --- | --- | --- |
| 1a. 3.5 % planted on smooth skin, newer final; merge | 54 of 60 | 60; 60 | PASSED, second form |
| 1b. 3.5 % anywhere lit | 30 of 60 | 60; 59 | PASSED |
| 1c. 15 % anywhere lit | 54 of 60 | 60; 60 | PASSED |
| 1d. 0.35 %, four lots | 1 of 60 at most | 0 in each | PASSED |
| 2a. the sharp shot at the merge's cells | 5 % at most | 0 of 388 | PASSED |
| 2b. whole planes; mean of three | 0.02 % at most | 0.0057 %; 0.0011 % | PASSED |
| 3a. drawn hairs, edges, scales, pits, grain | 0 cells | 0 | PASSED |
| 3b. 40 cells by lot, by the author's eye | 36 of 40 | 33 | **FAILED** |
| 3c. its own count of chance, chosen scarab | a tenth of 723 | 0 | PASSED |

**Line 1a failed at first.** The first form found 45, then 36 of 60 plants in the merge (seeds 11 and
12), where 54 were asked. It also missed 173 of the reviewer's 344 cells, and an eye saw a grid in
most of those. The call was mended and asked again on a new lot (seed 13): the figures above. In
mending it, four stretches of planes of one scarab window were used; line 2b was asked in five
windows, and one of its 25 planes lies next to one of those four.

**3b fails:** the author saw lines in 33 of the 40 cells. The seven others are among the weak ones, 2
to 4 %. So a cell that the call names is not yet a grid that somebody sees. The count is of light, not
of eyes.

**What fools it.** Upwards: real scales or hairs two to 2.2 px apart, level, upright or up to eight
degrees off (77 % of such cells are taken; at twelve degrees none), and a picture enlarged twice without
smoothing. Downwards: a small patch (of 60 planted, 8 px wide, it finds none; 12 px 45, 16 px 52, 24 px
60), a grid under 2 %, or on skin whose own fine drawing is stronger; and any picture that was made
smaller. So 0 means no plain grid. It finds 209 of the first reader's 344 cells, and hundreds that his
measure does not: it asks each colour by itself, where he asked their mean, and it takes the weaker
neighbours of a cell.

## Where it is

| Master or picture | Cells | Places |
| --- | --- | --- |
| scarab, merge under the chosen | 759 | 262 |
| scarab, the pit cure, and the mix under the newer | 0; 0 | |
| scarab, one exposure with `whole` | 9 | 6 |
| beetle, merge under the chosen; newer merge | 158; 16 | 72; 8 |
| second beetle, merge under the chosen; its crossed one | 383; 259 | 151; 107 |
| second beetle, one exposure `untied`, without `whole` | 224 | 96 |
| second beetle, the pit cure; its crossed one | 0; 1 | 0; 1 |

The finish deepens what the merge holds: the newer scarab's merge counts 0 and its finish 10. In the
second beetle it is the other way: 383 weak cells in the merge, none left in the chosen picture. Maps:
`G:\strehl-work\qf-stripes\maps`.

## Can it be seen? The blind reading

One fresh reader, 104 pairs: a place as it is, and the same with nothing but the grid taken off, in an
order by lot. Hidden twins and hidden plants of 15 % at each size. The reader only looked.

| Size | Scarab | Beetle | Plants | Sure, and right |
| --- | --- | --- | --- | --- |
| three times enlarged | 14 of 16 | 5 of 6 | 2 of 2 | 14 of 14 |
| full size | 9 of 16 | 4 of 6 | 2 of 2 | 3 of 3 |
| half size | 7 of 16 | 5 of 6 | 0 of 2 | none |
| a phone's screen, whole picture | 9 of 16 | 2 of 6 | 1 of 2 | none |

12 of 16 was the line. **Three times: SEEN. The other three: not shown to be seen, for a usual cell**,
since these places were drawn by lot. At half size and on a phone the reader was never sure, not even
of a 15 % plant. No twin was called sure.

**The worst places are seen at full size.** The review had a second fresh reader look at 93 pairs of
the chosen scarab, and told it to look near the middle, which is the most that an eye can do:

| Size | 12 worst cells | 12 by lot | Plants of 12 % |
| --- | --- | --- | --- |
| three times enlarged | 12 | 11 | 3 of 3 |
| full size | **11** | 8 | 3 of 3 |
| half size | 5 | 8 | 2 of 3 |

So, for the owner. At three times it is seen, 23 of 24. At full size the worst dozen places are seen,
by somebody who looks there, and usual cells are not. At half size and on a phone it is not seen. In
print it is not seen under about 57 x 77 cm: at 300 dots an inch the lines are then 0.17 mm apart, at
the limit of a good eye. The print is DERIVED, the rest MEASURED. The author's first words, "hardly at
full size", were too kind to the worst places.

## The scarab's 36

The reviewer's 36 cells are real: all have their lines 2.00 px apart (`thirty-six.py`). 34 lie wholly
outside the mask of the mix, none wholly inside. By his measure the second render is striped at none
of the 36. By strength it is not clean at all of them: at some it has the same weak grid.

So `mix` laid the second render over the newer merge at the cells of both measures, 12 px round each.
Three candidates were made; two were dropped for what an eye or a line said.

1. All 44 cells. The finish drew two rims anew: 42 px of black ground lit, up to 13.5 of 255. FAILED.
2. Without two cells at the ground and seven where the second render has the grid too. Looked at one
   by one (`eye.py`), it put a false green arc at 1884,3204 and lost two specks at 3364,1516. Dropped.
3. Without those, and with four specks held back by hand.
4. The same, with eight more held back: three specks that the review found dim or gone, and five that
   `lost-specks.py` found when it searched every mended place for such. This is the candidate. The
   third stays in the scratch as `...-before-specks`.

The specks, by steps of 255 above what is round them (`specks.py`). The first three are the review's:

| Speck | Newer | Before | Now | Real? |
| --- | --- | --- | --- | --- |
| 3142,2450 | 51 | 15 | 57 | yes: the sharp shot has it (a pair), in some ten planes one after another |
| 2780,5079 | 23 | 12 | 33 | taken for real: both renders have it, the second weaker; no shot is kept |
| 2144,5302 | 28 | 2 | 45 | not known: only the newer merge has it; no shot is kept |
| 4465,4640 | 35 | 16 | 45 | yes: the sharp shot has it |
| 4485,3132 | 12 | -2 | 13 | yes: the sharp shot has it, faint |
| 2813,4530 | 81 | 46 | 84 | a light dome, in both renders, the second weaker; no shot is kept |
| 3216,4960 | 29 | 10 | 31 | taken for real: both renders have it, the second weaker; no shot is kept |
| 2152,5309 | 80 | 62 | 89 | two light points at the rim of a disc; only the newer merge has them |

"Now" is more than "newer" at some since the glow round them is gone. The specks at 2780,5079 and
2144,5302 are round, three px wide, with light in all three colours, so neither is one hot site of
the sensor, which has one colour. That is ARGUED. What cannot be shown to be false stays.

`lost-specks.py` names all three of the review's in the candidate of before. In this one it still
names five places: four are ends of the glow or the grid itself, by the author's eye, and one is a
faint point at 2821,4525, which goes from 27 to 16 and was left so.

![one mended place: newer, candidate, one sharp shot](cured.jpg)

| Line | Asked | Result | |
| --- | --- | --- | --- |
| 4a. by the reviewer's measure | 9 of 36 at most | 9 | PASSED |
| 4a. by the call | a quarter of 10 | 3 | **FAILED** |
| 4b. merge outside the new part, bit for bit | 0 px | 0 | PASSED |
| 4c. finished, over 12 px away, over 1 of 255 | 0 px | 1 px, by 1.04 | **FAILED** |
| 4d. ground lit that was black | 10 px, by 1 of 255 | 2 px, by 0.1 | PASSED |
| 4d. how far from the animal | 2 px | 11.6 px, one of the two | **FAILED** |
| 4d. lit px far out | as before | 125 and 125 | PASSED |
| 4e. two ways, 99 % and 99.9 % | 6 and 16 of 255 | 1.0 and 1.6 | PASSED, weak |
| 4f. no farther from the sharp shot | 9 of 10 | 15 of 15 | PASSED |

Three things to weigh. The three cells that the call still finds are left on purpose: the second
render has the grid too, or spoils the place. Line 4f holds because the three cells that failed it in
the first two candidates were taken out after they had failed. The call's 125 lit px are those over 24
px from the animal; the pass line's 122 came from the lane before, by another edge of the animal.

**The two-ways line is a weak gate here.** A second master made 8 % brighter had to fail it, and gives
5.7 and 7.3: it passes. The candidate lies five times nearer than that. 17 of its cells have no
window, so nobody can ask them.

## What the other two need

- **The second beetle: nothing.** No plain grid in the chosen picture. Grid-free masters exist
  already: the pit cure (0 cells) and its crossed one (1).
- **The black jewel beetle: one whole render, if its 13 cells are to go.** Its newer merge has the pit
  cure and not this one: 16 cells. No master of it is free of the grid. The render: the kept program
  `strehl-main-7da62a744.exe`, the same placement map, and the switches of the scarab's second render,
  `STREHL_GLINT_LAYER_RING=layer`, `STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast`,
  `STREHL_SITE_HITS=reject`, `STREHL_GLINT_LAYER_CONSERVE=3`, `STREHL_PYRAMID_ONE_EXPOSURE=on`,
  `STREHL_SITE_LIFT_DETAIL=whole`; not `STREHL_PYRAMID_PITS`, which is refused beside the last. Then
  `mix` it over the newer merge by `stripes(...).mask()`. That it would be free of the grid there is
  ARGUED from the scarab. Nobody has rendered it.
- The program of the beetle's newer merge and of the scarab's pit cure is lost (sha256 3b821beb8b27,
  its version ends in `-dirty`). Both masters are intact.

## Slips

- Two runs of this lane (the survey and an early `eye.py`, with the two shells of the survey) were
  stopped after their numbers were looked up by command line. The rule is that only a number noted at
  the start may be stopped. All were the lane's own by path, parent and start time. Nothing else was
  stopped.
- One look at a render's log printed capture paths to the author's screen. None is in a file of this
  lane.

## Asking for it

35 ways of asking stand in `scripts/bench/asked.txt`. Ten plain questions of the author's, written
after them: 9 find `stripes` among the first three. The tenth, *the picture looks knitted at high
zoom*, does not, and was left as it is.

## Tests

All sets were run after the merge of main 0d786b7df, with a program and its history program set.
Passed whole, with how many tests: bench 27, finish 15, lost 19, measure 27, compose 67, p1 69, shelf
66, studies 55, guards 64, gaps 75, remake 40, whole 81, judge 61, arms 78, env 18, given 6, masters
99, outline 28, stripes 22. In finish and in studies one test skipped itself.

- `test-bench-m1.py`: 43, one fails, `test_peek_and_ask_where_no_door_is_open`. It fails in the same
  words on a copy of main: scipy is first loaded behind the shut door, and numpy then asks for the
  name of the machine. Not touched.
- `test-help.py`: 80, with six parts that fail in calls of other lanes: `price` and `lies_on` in the
  examples; `attend`, `cover`, `remake` and `pieces` in what a call leaves on the disk. They fail on
  main too, by the review and the root, and another lane mends them. `stripes` passes in both.

The first screen is 45 lines. Five tests are new in the set of `stripes`: a chequer's stricter bar,
the mean of the colours, a weak cell with no sure one beside it, the floor for 8 bits, and which cells
are one place. The review's 14 removals were made again, and each is seen now; nine were before.

## Run it again

`python plants.py 13`, `python survey.py`, `python shots.py a` and `b`, `python thirty-six.py`,
`python forty.py 31 out.png`, `python candidate.py places`, `mix`, `finish`, then `python check.py`,
`python two-ways.py`, `python where.py`, `python eye.py out.png`, `python specks.py out.png [more]`,
`python lost-specks.py out.png [before]`; `python deck.py make 21`, `python
owner-sheets.py`. The call's own tests: `python scripts/test-bench-stripes.py`, 22.

## Written by hand, because no call existed

- Plants of a known fault into a finished picture, and the count of what is found (`plants.py`).
- A window's planes, whole, in the colours of the merge (`shots.py`, out of parts of `judge`).
- Finished file against finished file: px that moved outside a mask, ground lit anew (`check.py`,
  `where.py`).
- A cut of a master through a kept finish, without the whole (`two-ways.py`).
- Every place of a mask, finished, beside the sharp shot (`eye.py`); `pieces` shows masters only.
- A blind deck at several sizes with only the fault taken off (`deck.py`); `blind` has no sizes.
- What small lights a finished picture lost against another (`lost-specks.py`).
- An owner's sheet at two sizes with a shot in the finish's colours (`owner-sheets.py`).
- The same answers given again to `remake` on another merge (`candidate.py finish`).
