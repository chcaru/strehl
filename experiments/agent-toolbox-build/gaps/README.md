# The calls that agents had to write by hand

Lane `tb-gaps`. Agents used the bench in earnest and wrote by hand what a call should have given. The
wishes stand in [the record of the lost drawing](../../quality-fixes-2026-12-18/qf-lostdrawing.md),
in [its review](../../quality-fixes-2026-12-18/reviews/qf-lostdrawing.md) and in the record of the
practice squad. Labels: MEASURED, VERIFIED (read in the code), DERIVED, ARGUED, UNVERIFIED. What is
measured here was run by its author, unless the section on the reader says otherwise. Python only: no
code of the engine was changed.

## What is built

| Wish | Call | In one line |
| --- | --- | --- |
| A fold of a chosen range of planes | `fold(w, planes=range(90, 116))` | The engine folds a copy that holds these planes alone; the answer names them |
| Where the drawing went | `drawing(w, a)` | A map and counts of cells whose drawing the merge lost, and of cells at the least of all planes |
| The price of an arm | `price(w, a, b)` | Ground, new light, light gone, dark, glints, rims and drawing, each apart, with the worst places |
| Rows for a telephone | `sheet(file, columns, rows)` | Titled rows of true pixels, one display across a row, 1,224 px wide; its foot names every source |
| Several questions before a master exists | `questions(file, [...])` | One page with choices, pictures and room for own words; the answers are kept beside it |
| Many planes beside the merge | `sheet` with planes as columns | On its page as one line to type |
| A function's numbers kept with its picture | `develop` | `.said` names the numbers; a kept picture has its text beside it, `.text` |
| The light for `white=` of `pure` | `develop(S, settings).white()` | A stair of grey is developed, and the least light that comes out white is read off |
| `t.used` counts light over white | `did` in `shelf.py` | Decided below |
| What two rules refuse | the page of `fold` | Read in the code of the engine |
| The coverage warning; `camera=` for older windows | the page of `window`; `fold(..., camera=)` | |

**Is it a bug that `t.used` counts light over white?** No, and the sentence misled all the same. A
darker exposure shows that light, so it did move. But a plain picture is white there before and after,
and "4.5 % moved" sounds like something to see. The count stays, and the part of it whose three
colours lie over the sensor's white before and after is now told apart.

**Three faults of the bench that came up on the way.** Each has a test that failed before.

- From the processor `fold` always asked the engine for the winner, and the engine refuses that beside
  `STREHL_PYRAMID_PITS=two-reads`, a rule that only the processor has. So no `fold` could run it.
- `finish(w, light=...)` refused what `fold` had given and took its bare array alone, so a finished
  place could never say from which planes it was made. It takes both now.
- A function of an agent with a generator or a function inside gave a `TypeError` in `look` and
  `develop`.

## The figures beside the record's

MEASURED on the three kept windows of four-shot stacks, on the folds that the lane of the lost
drawing had kept; cells of 40 px, those 500 px or more inside the cut. The grids of the two lie 3 px
apart, so the cells are nearly the same ones.

| Drawing lost, of the cells that count | The review | `drawing` |
| --- | --- | --- |
| dragonfly, today | 8.5 % of 2,722 | 8.7 % of 2,739 |
| dragonfly, haze rule; two reads | 2.5 %; 1.3 % | 2.9 %; 1.5 % |
| dragonfly, of the lost at the least of all planes | 83 % | 80 % |
| green scarab, today | 41.5 % of 342 | 42.7 % of 344 |
| green scarab, of the lost at the least | 5 % | 5 % |
| beetle, today | 13.3 % of 1,554 | 13.9 % of 1,566 |

| The wing at the dragonfly's 2960, 3570 | The review: kept, light, at the least | `drawing(w, a).at(2960, 3570)` |
| --- | --- | --- |
| all 151 planes | 0.10, 190 DN, 100 % | 0.13, 190 DN, 100 % |
| planes 90 to 115 | 0.97, 211 DN, 28 % | 0.96, 211 DN, 28 % |
| haze rule | 0.73, 215 DN, 40 % | 0.72, 215 DN, 40 % |
| two reads | 0.90, 260 DN, 0 % | 0.89, 260 DN, 0 % |
| all planes, no last clamp | 0.96, -1,889 DN, 100 % | 0.94, -1,889 DN, 100 % |

| Two reads against today, cells | The review: light new, gone; dark new, gone | `price` |
| --- | --- | --- |
| dragonfly | 18, 33; 1, 202 | 20, 31; 1, 203 |
| beetle | 8, 35; 0, 110 | 8, 37; 0, 105 |
| green scarab | 0, 5; 2, 75 | 1, 7; 2, 83 |

**The two controls on the dragonfly.** Grain of the camera's own strength added to today's merge: 0 of
238 lost cells came back. Plane 150 alone, far from all that is sharp there: 0 of 238.

**A first form failed on the green scarab** and is worth knowing. It weighed each pixel by the noise
that the engine reckons with. Past the clip that is the noise of the short shots, some 40 times
more, so a torn glint weighed nothing: 20 cells were lost where the review has 142. It passed every
made test and the dragonfly. Now each pixel weighs by the root of the light there, as in the review,
and the engine's noise only decides whether there is drawing at all. A made glint with such noise is
in the tests.

**A row of the review's picture for a telephone, made again with `sheet`** from three calls of `finish`.
MEASURED: under "today" and "the cure" not one of the 100 x 100 pixels differs from [the review's
picture](../../quality-fixes-2026-12-18/reviews/qf-lostdrawing/dragonfly-for-the-owner.png). The single
shot differs by up to 24 of 255, for the review took plane 103 and this one plane 102; with plane 103
the reader found it equal too. Only the first row is shown here, without its foot.

![The wing in one shot, today and with the cure, as developed and 2 stops brighter](sheet-redone.png)

`price` with the photograph and those finished places ran on the same pair: 238 cells lost before, 149
of them back, none newly lost; 17.6 % of the place changed by over 2 of 255 after Develop, 29.3 % at 2
stops brighter. The dragonfly has no black ground.

**The green scarab's black ground after Develop**, two reads against today, on the kept window, with the
master and the settings that the review used. MEASURED:

| Round 4763, 5299, a place of 180 x 160 px | The review | `price`, with that place as `ground=` |
| --- | --- | --- |
| light before | 1.92, 10.69, 5.02 DN | 1.92, 10.69, 5.02 DN |
| gain in blue | 0.19 DN, the mean of the place | 0.22 DN, the ring that gained most |
| as developed, mean of 255; greatest change | 0.01 before and after; 0 | 0.01 before and after; 0 |
| 2 stops brighter, mean; greatest change | 0.06 before, 0.05 after; 1 | 0.05 before and after; 1 |

The means of the review are those of its three colours together. Its lane had 0.15 DN for the ground
as a whole. The two ways to 2 stops are not one: the review moved the exposure before the curve,
`price` lightens the picture after it. So `price` gives the review's answer there: over the line of
0.1 DN in the merge, and not to be seen.

Left to find the ground by itself, `price` takes 209,844 px, up to the animal's edge. There blue gains
0.16 DN in the worst ring. After Develop 0.17 % of these pixels change by over 2 of 255, the most by 5;
at 2 stops brighter 0.80 %, the most by 17. The review has 0.15 % and 1.28 % for all that is under 16
DN. So a few pixels of the ground do change. `price` now names their share and the place of
the greatest change; that line came after this run and is tested on made light.

**Many planes beside the merge, in one line**, before the finish: planes 90, 96, 102 and 108, today's
merge, and two reads.

![Four planes, the merge and the cure side by side](planes-beside-the-merge.jpg)

**The map of `price`** for two reads against today, at a quarter of its size: blue is false light and
false dark that went, green new light, red new dark.

![The dragonfly's wing in grey with coloured cells](price-dragonfly.jpg)

**Which program made what.** The folds were made by the program that filled the windows, or by one a
little newer; the finish, Develop and the made beetle's examples ran with the program of main at
3b8b01912. On a window that another build filled that is a look, no comparison of builds.

## What each cannot do

It stands on each page under "Cannot". The four that matter most:

- `drawing` calls the rim of a disc of light that grows by 1 to 2 px a plane "drawing". MEASURED on
  made discs: 23 of 32 such cells pass at 2 px a plane, 0 of 16 at 0.3.
- In a cell with a glint the glint weighs most. A cell can be lost for its glint while the hair beside
  it is whole.
- Neither call can compare merges whose planes were laid otherwise: a shift of one pixel reads as loss.
- `price` says nothing of a cell where no plane is sharp but that its light changed. It looks for rims
  round glints, not along other hard edges.

## What the reader found

A fresh reader, who had written none of it, read every page against the code, tried to fool each call
and redid figures of the record. Eighteen findings, the gravest first; "mended" means with a test that
failed before, where a test can say it.

| What it found | What was done |
| --- | --- |
| "1: yes", and on the next line "but only the left side", was kept as a plain yes; "3:30 works" was an answer to question 3 | Mended. A line without a number belongs to the answer above it, and `read` prints what it took |
| Light that is no number passed as sound, and even as a cure | Mended: `drawing` and `price` refuse it and name the place |
| A veil that stood there before and grew was not told | Mended: `.more_light`, `.more_dark` and a line of their own |
| "Most drawing at the least is not lost" on the page of `drawing` is false on all three subjects | Struck out |
| Under two reads `.written_by`, `.moved` and `.clamped_to` were promised, and always failed | Mended: refused with the reason; the page says so |
| The page of `fold` was wrong on what the two rules bind; a clamp at each size beside the haze rule made the engine panic | Page written anew; that pair is refused before the engine starts |
| `sheet` refused a photograph as a column, which its page offers, and its refusal sent one the wrong way | Mended |
| A sheet leaves the house and had none of the doors of the other pages | Mended: a path, a day or an address in its words is refused; the names of a file and of a master's folder are kept off its foot |
| "The same place in the same light" was asserted of developed pictures and never checked | Frames of unequal size are refused; the foot says that exposures were not checked |
| `.least` counts light under the least plane too | Said on the page |
| After a shift of one pixel `drawing` and `price` tell of losses everywhere | Said under "Cannot" of both |
| `price` says nothing of grain, which is what fewer planes cost | Said under "Cannot", with the calls that do |
| Searches that missed: "picture for whatsapp", "exclude the back planes", "which light is white" and others | Words added; six of them are now in the test |
| `questions`: a bare string became four questions; a fourth part was dropped; a tapped choice could not be taken back | Mended |
| `sheet`: two rows of one title, too many columns, letters without a shape, a word that ran off | Each is refused with the reason |
| `.white()` is not there on a finished file or on a kept picture of a function | Said on the page |
| Seven of 18 breaks put into a copy of the code passed the tests unseen | A test for each; all seven are now caught, and four breaks of the new code too |

**Its verdict:** the four calls and `fold(planes=)` measure what they claim and may stay, once the
findings are mended.

**The reader's second look, at the mends.** It ran each probe again and tried to get round each mend.

- The four gravest and the other fourteen are mended, or said on their page where that was the remedy.
- Trying to get round them gave nine more holes. The worst: an answer to question 2 glued to answer 1;
  one value that is no number blacked out a whole row of a sheet; two animals of two sizes were
  refused on one sheet. All nine are mended and were probed again.
- Left as it is, and printed: "1: yes, 2 no" on one line is kept as answer 1. A bare name of a file, a
  folder or a person in one's own titles is taken, as the page says.
- The seven breaks are all caught. Of 13 breaks of the new code 11 were caught; one of the other two
  is no hole, for `drawing` asks the same inside `price`. That `.white()` asks for 254.5 and not for
  250 of 255 stays unproved.
- The row of the sheet, made by the reader with plane 103: the single shot, today and the cure equal
  the review's picture in every pixel as developed.
- `price` with the photograph gave the figures above; `.white()` of the plain dragonfly is 0.9962.
- Not checked by it: the table of the scarab's ground, the 20 against 142 cells, the made discs,
  memory and time, the examples through the engine.
- Last, two on `sheet`: every finished place read alike on the foot, whatever light it was made from,
  and the foot was one long grey paragraph. Both are mended with tests, by the author alone: a
  finished place names its light and its switches, and each column has a line of its own.

Not mended, only said: the page of questions does not know the bare name of a folder, for no
photograph is given to it.

**The wing, redone by the reader** with the record and the pages in hand:

| Merge | The record | The reader |
| --- | --- | --- |
| all planes | kept 0.10, 190 DN, 100 % at the least | 0.13, 190 DN, 100 % |
| planes 90 to 115, folded anew | 0.97, 211 DN, 28 % | 0.96, 211 DN, 28 % |
| haze rule; two reads; no last clamp | 0.73; 0.90; 0.96 | 0.72; 0.89; 0.94 |

Held against plane 102, as the record did it, the last four read 0.97, 0.73, 0.90 and 0.95. The fold was
made with the program of main on a window that an older one filled, so it is a look; it equals the
older program's fold to the bit.

## After main came in

Main at 7f9fc631a, with the guards, the studies and the practice of the squad, was merged into this
lane. Every file that `sheet` and `questions` write goes through the doors of `closed.py` since: whole
or not at all, never over a file, never into a capture. Two who answer one page of questions at once
lose nothing. The page `queue` names the places that `sheet` and `price` develop, and `.white()`, among
what does not wait for the card. Where they need the whole picture, as for Relief, they do wait.

The whole of `test-help.py` with the program, which had not been run on these pages before, found four
more, all mended:

- After a `sheet`, a page of `compose` failed where another store was in use by then: the letters were
  still looked for in the old one.
- The pages of `sheet` and `questions` did not say how to be rid of what they write.
- `.text` was promised of every picture and was there on kept ones alone. Elsewhere it is None now.
- A sentence of a page that speaks for several arguments was cut short for all but the last of them.
  That fault is older than this lane.

**The reader's third look**, at the merge, the foot of `sheet` and `finish(w, light=...)`. It ran no
program. The merge had lost nothing that it found; the writers held against files that were there or
came meanwhile, captures, a full disk, and four programs at once. What it found besides is mended, with
tests:

- Two places opened at one size have one shape, so a fold of one was taken as the other's by `sheet` and
  `finish`, and by `drawing`, `price`, `texture`, `foreign`, `blind` and `seam` too. A fold knows its
  place now, and all of these refuse another. A bare array still knows nothing.
- `.text` could be the text of another function that differed in name and remarks alone.
- The foot did not say that a finished place had numbers handed in, a lens measured on that place alone,
  a window that another build filled, or one filled under other switches.
- A kept picture was shown as it lay before the photograph was turned.
- `questions` took `.htm` and named a page `.html`; its page did not name the lock file that `read`
  leaves.
- The page `queue` said that `.white()` never waits. No test had caught a `sheet` that writes straight
  to its name; one does now.

It looked at these mends once more and found the foot still wrong on two of the three kept windows: they
were filled with a switch that names a file and changes no pixel, and for that path the whole line was
kept off. Such switches are left out now, and the fill's own stand last.
A last look: it would merge, once a fold from one fill of a place, finished in another fill of it, names
its own. It does now, and the reader has read that line.

**Main came in a second time**, at 47a538a85, with a rule of one's own in the merge. `finish` keeps both
sides: main's marks of a rule, and this lane's refusal of another place, for which the merge itself goes
to the check and not its bare light. The foot names a rule, without its hash. The reader found a wrong
letter on the page of `fold`, and that a window filled with a map from a file did not say so; both are
mended.

## What is not built, and why

- **The winner of a fold with two reads.** The engine tells of the first read only.
- **`finish(w, light=...)` still says `.merge` None.** `price` then asks for the two merges and takes
  the finished places as `finished=`.
- **`price` does not judge a rim along an edge that is no glint.** The lane that looked at that had a
  measure of its own, for one kind of edge.

## Run it again

```
python scripts/test-bench-gaps.py                # 75 tests; without BENCH_PROGRAM four are skipped
python scripts/test-help.py Pages                # every page against the code, and the searches
```

With `BENCH_PROGRAM` the skipped ones fold, finish and develop a made beetle. MEASURED with the program
of main at 3b8b01912, on the tree with the second merge: this file whole, 69; `test-bench-p1.py`, 68,
with the tests of the queue; `test-bench-replay.py`, 18; `test-bench-finish.py`, 14, one skipped. That
program is older than a rule in the merge, and knows no `--rule`.

With a program built from main at a616c27f8, which knows it, on the tree with main at 26a00323d: this
file whole, 70; `test-bench-rule.py`, 9; `test-bench-p1.py`, 68; `test-bench-replay.py`, 18;
`test-bench-finish.py`, 14, one skipped; `test-help.py`, whole and in one process, 63.
`test-bench-p1.py` failed once before that, in `test_the_renderer_keeps_the_same_queue`: Windows would
not let the test delete a ticket (WinError 32, held by another process). The waiting child reads the
tickets, so that is the likely cause (ARGUED). Run again with nothing in the queue changed, it passed.
That test is not of this lane and is left as it was.

With main's own two programs, built from 4abc586fd, on the last code: this file whole, 75;
`test-bench-rule.py`, 9; `test-bench-p1.py`, 69; `test-bench-replay.py`, 18; `test-bench-finish.py`, 14,
one skipped; `test-help.py`, whole and in one process, 64, with the examples of a photograph's history;
`test-history.py`, 64, one skipped, for it wants a program from before the layers in
`BENCH_HISTORY_BEFORE`.

## The layers of the desktop, and what is said of them

Main came in a third time, at 4abc586fd, with layers in a photograph's settings and their marks and
debts. Five places of this lane did not pass them on. Each is mended, with a test that fails without the
mend for the second and the third.

- `sheet` kept back all that a finished file says of itself, for its name must not leave the house, and
  with it the marks of its record. Now the foot says what was done to the light and what is still owed,
  also where the picture's own words are kept back. Of a file without a record it says that nobody says.
- A function that calls a finished place said nothing of the merge under it before it ran, and where its
  pixels were kept it never ran again. It is asked now for every finished place and every merge by a
  rule that it takes from around it, also through an object of one's own, three deep. It errs on the
  safe side: names are read as main reads them, so a finished place in a global called `light` marks a
  function that only reads `p.light`.
- A finished place lay over the layers before the curve, and hid them, while the picture still said
  their marks. The layers lie over it now, as they lie over the photograph's own master.
- `questions` shows a finished file. The page now says its marks from the record beside it, or that
  nobody says.
- `price` says of either side that it is a merge by a rule, or was developed with such a layer.

`drawing` reads merges and no picture, and says nothing of a rule: `print(a)` does. `finish` refuses a
picture as light. The reader found that a mark could still vanish where the words of the picture held it
by chance, that a folder's name could stand in a debt, and that `price` put one mark in place of
another; all three are mended and tested, and the marks of the master under a picture stand apart from
its own. Left as it is: `questions` knows no photograph, so a folder's name in the debts of a file's
record would stand on its page; and where a folder is called `drawn` or `light`, the marks are kept back
and only counted; and a kept picture is asked for the marks of today's master, as main asks it. A
picture that `questions` is given as an array says nothing, for an array cannot.

## A rule beside some planes

MEASURED, by the author, with the program at a616c27f8, on the dragonfly's kept window (1500 x 3400
pixels, 151 planes, filled by an older build, so for a look only). The engine takes the two together.
With planes 90 to 115 and a rule that lets only planes 96 to 108 set the clamp, the merge equals, at
every value, the merge of those 26 planes without its clamp, clamped in numpy to planes 96 to 108. So
the rule sees each plane under its own number in the stack, not its place among the 26. A rule that lets
every plane changes no value, and the engine says so.

It is not the same merge as the rule alone: 60.8 % of the values differ. The rule only moves the clamp,
while `planes=` also takes the other planes out of the sum. At one place with drawing (2960, 3570 in the
upright picture) `drawing` counts 0.13 kept in today's merge, 0.47 with the rule alone, 0.96 with
`planes=` and 0.95 with both. So the rule helped there by itself, and added nothing to `planes=`. One
place of one animal: it says nothing about other places.

A placebo counts round the planes that are merged: among 26, 30 on is 4 on (from the engine's source; a
placebo of 30 ran on the dragonfly and was not held against one of 4). The page of `fold` says both
things now, and `test_a_rule_beside_some_planes_goes_by_their_own_numbers` holds them on the made stack,
where among five planes 6 on is 1 on.

The page also said that the second read for flat pits, `STREHL_PYRAMID_PITS=two-reads`, wants the
processor. Since main at 26a00323d it does not: on the same window it ran on the card, once the camera
was named.
