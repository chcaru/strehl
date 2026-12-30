# A stack from any arrays: what was built, and what it measured

Step S7 of the toolbox's plan. Python only: no line of the engine was changed, and none had to be. No
capture was opened, no window of a real animal was read or filled, and nothing real was rendered. All
light in here was drawn by a program.

The lines that say when it is done are in [lines.md](lines.md), written before the first measure, with
the words of their reader ([reviews/lines-read.md](reviews/lines-read.md)) put in.

## The call

`stack_from(planes, white=..., noise=...)` takes arrays that a program wrote, or planes that something
else decoded, and gives a window that the bench's calls take as they take a camera's: `window`, `fold`,
`lost`, `why`, `along`, `by_size`, `replay`, `arms`, and with seven planes or more `finish`, `stack`,
`look` and `develop`. Its page: `python scripts/bench stack_from`. The code is `scripts/bench/arrays.py`;
its tests are `scripts/test-bench-arrays.py`.

**How it holds.** The engine's `strehl window` folds a folder of placed planes. The call writes such a
folder, plane by plane, that holds the whole picture, has the engine fold and finish it once, and gives
it a name. So the merge is the engine's own, on the card or on the processor, and not a copy of it in
Python.

**The noise is one, and it is the caller's.** It is given as a spread, as a gain and a read noise, or as
a variance for each pixel; or it is measured from one plane that was made twice. It is never guessed:
without any of these the call refuses, and says the two ways to go on. The limits of the merge's gate
hang on the number of planes, the noise's share at each size, the placement and the size of the picture.
At the finest sizes, up to four, they are measured on made noise; at the coarser ones they are reckoned
as the engine reckons its own.

**That it is no camera's** stands in the list that the folder's fingerprint covers, and is said by the
prints, merges, finishes and records that were walked for line 7. Where it is lost stands under "What it
does not do". The list names no shots, so a list from which the words were taken is
refused or named all the same. Its master says it in its name and in its own description. Two limits:
somebody who also writes false names of shots into the list is not stopped, and a picture without its
record, from which another program took the description, says it no more.

## What the merge does with detail in one colour

The first use of the call, and what root asked of it. `colours.py`; the three pictures are in
[pictures](pictures), each at native size: the sharp plane, the merge, the average of all planes, in that
one colour. 12 planes, one texture of 12 parts in 100 of the light, noise as a camera's.

| Detail in | The average of all planes keeps | The merge, card | The merge, processor | The finished picture | `why` names |
| --- | --- | --- | --- | --- | --- |
| red alone | .192 | .191 | .191 | .126 | no plane |
| green alone | .193 | .999 | .999 | .999 | the sharp plane |
| blue alone | .189 | .189 | .189 | .124 | no plane |

MEASURED, by the author; no second hand has repeated it. The engine chooses its planes by green alone.
So detail that green does not show is averaged away, and the merge is no better there than the plain
average.

The same detail with a part of its strength in green, three tiles each:

| In green, of its strength | 0 | .05 | .1 | .2 | .35 | .5 | 1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| kept in red | .193 | .201 | .354 | .915 | .992 | .997 | .998 |
| kept in blue | .193 | .204 | .366 | .915 | .993 | .995 | .995 |

A tenth is 18 steps of drawing in green, and one plane's noise there is 25 steps. So the figure should
hang on how the green drawing stands to its noise, and not on the part itself. DERIVED: one contrast and
one noise were tried. UNKNOWN: how often a real animal has such detail.

A finish then makes red and blue of green and of their difference from it, smoothed at 1 px. That is the
engine's step `smooth_chroma`, in every master of Strehl. It takes the red alone from .191 to .126.

The call looks for such detail in the planes as it writes them, and warns with the figure.

## The lines

MEASURED on the drawn scene of [lines.md](lines.md), by the author, with the program built from
`9deea64dc`. Card and processor gave the same figures to every digit shown, on every line. The three
numbers of a cell are red, green, blue. No line was changed after its figure was seen. Lines 1 and 2 are one
line: the average alone passes the first.

| Line | Found | Asked | |
| --- | --- | --- | --- |
| 1 a, noise over that of the average | 1.029, 1.099, 1.030 | .90 to 1.15 | met |
| 1 b, after a smoothing of 4 px | 1.025, 1.149, 1.039 | .90 to 1.25 | met |
| 1 c, the mean off the truth | +.5, -3.6, -2.1 errors | 3 errors | **NOT MET** in green |
| 2 a, detail kept, the middle tile | .999, .999, .999 | .95 to 1.05 | met |
| 2 b, the least and the most of 24 tiles | .995 to 1.003 | .90 to 1.05 | met |
| 2 c, what else is in the tiles, the most | .998 | 1.1 | met |
| 2 d, three tiles looked at by another person | no fault, by the reviewer | none | met |
| 3 a, a window out and in again: four-shot, crossed, and one folded in pieces | 0 of 3,750,000 values differ, each | 0 | met |
| 3 b, the same with one shot a plane | 0 of 1,250,000 | 0 | met |
| 3 c, a piece of 512 px, against a fold of its own planes | 0 | 0 | met |
| 3, the fields of the list that differ | the mark, the names, the key, and seven more | no more | **NOT MET** |
| 4, the questions, against main's bench | 25 of 25 | 25 | met |
| 5, `why` names the sharp plane | 24 of 24, and none at 6 even places | 24 and 6 | met |
| 6, refusals and neighbours | in the tests | all | met |
| 7, the mark on every road | 39 of 40 roads that were walked, and no kept recipe | all | **NOT MET** |
| 8, nothing written elsewhere | none of 185 names | none | met |
| 9, cut off at four moments, and two at once | never opened, one whole stack | the same | met |
| 10 a, the variance measured from a pair | .996 to 1.013 | .93 to 1.07 | met |
| 10 b, line 1 with smoothed noise | a: 1.034, 1.218, 1.028; b: 1.072, 1.267, 1.069 | 1.15; 1.25 | **NOT MET** in green |
| 10 b, line 2 with smoothed noise | .997 to 1.002 | as line 2 | met |
| 11, line 1 a | 1.048, 1.131, 1.049 | 1.15 | met, at the second try |
| 11, line 1 b | 1.141, 1.255, 1.185 | 1.25 | **NOT MET** in green |
| 11, line 1 c | +2.0, -1.3, -3.02 errors | 3 errors | **NOT MET** in blue |
| 11, detail kept: middle, least | .973, .959 | .85, .80 | met |
| 11, the mean at the bottom edge | -4.0, +.9, +.1 errors | 3 errors | **NOT MET** in red |
| 11, the mean at the right edge | -1.6, -2.5, +1.3 errors | 3 errors | met |
| 12 a, the colour of the master | -.0017, -.0014 off | .01 | met |
| 12 b, lines 1 a and 2 a in the master | 1.33, 1.10, 1.20; 1.36, 1.00, 1.21 | 1.15; 1.05 | **NOT MET** in red and blue |
| 12 c, the master is the merge over white | off by .028, 0, .026 of white | one step of the file | **NOT MET** in red and blue |
| 12 d, six planes, seven planes | refused in words that name seven; opened | the same | met |
| 13, memory of this Python | .19 GB; as one array 1.82 | .5 | met |
| 13, the engine's memory | 2.88 GB, foretold 3.2 | no more than a quarter over | met |
| 14, a camera's window, under both benches | the same planes, merge, finish, answers and folds | the same | met |
| 14, the other test sets, 13 with a program and 15 without | 28 well, after seven faults were mended | all well | met |

Every input that must fail did fail: noise given ten times too low (1 a: 3.1, 4.0, 3.1), ten times too
high (2 a: .13), black 5 steps wrong, a foreign texture, the planes in an order by lot (2 of 24), the
share left out (1 b: 2.75 in green), no placement, its sign turned, pixels beyond an edge as nought, red
and blue changed over, a planted write.

**1 c: green lies .04 steps too low, 1 part in 40,000.** The variance of a pixel is taken from the light
of that same pixel, noise and all, as the engine takes it for a camera (`noise.rs`). A pixel that is dark
by chance counts as less noisy, and weighs more. MEASURED on three seeds (`judge.py bias`): with the
variance from the true light in its place green moves up by .038, .040 and .039 steps, and red and blue
do not move. An engine that is not changed keeps this.

**10 b and 11 1 b: noise that neighbours share.** Noise alone opens the gate at 1 place in 100 of each
size of detail. That is what the engine means it to do, and the call's limits do hold it: in made noise,
white and smoothed, the four finest sizes passed the limit at .85 to 1.24 places in 100. Where the noise
is white that costs a tenth more noise than the average has. Where neighbours share it, it costs a fifth
to a third in green. ARGUED: the merge then takes whole patches of one plane. Not tried: whether a
camera's stack pays the same.

**11 at the first try: 1 a was 1.164, 1.388, 1.168.** The gate's limits had been measured on noise with one
share for all places. A sampled plane has places with much noise left and places with little, and the
limits came out too low. They are now measured on made noise that is moved as each plane is, which is the
engine's own way. The line stood as it was. The errors of 1 c and of the edges are counted as if each
pixel had noise of its own, which is not so in sampled planes: the count is too strict there, and it was
not changed after the figures were seen.

**The limits against the engine's own**, on the four-shot stack with its share and without its limits: at
the finest size .84 and .80 of the engine's, a finding by the line; at the next two .94 to 1.09; at the
fourth .97 to 1.15. The cause is the same: a share says how much of the noise is left, and not where. So
a camera's window is handed on with its limits, `gate=`, and the page says so.

**12 b and 12 c: the finish's smoothing of colour.** Red and blue of a master are green and their
difference from it, smoothed at 1 px. So they take over green's fine detail, whatever their own is: red
detail stands 1.36 times too strong in this scene and blue 1.21, and green is exact. Every other step for a
camera is off. The engine has a setting without that step, `STREHL_CARRY_RGB=raw`, and the finish of a kept
window does not read it. A proposal stands below. Until then red and blue are measured on `w.whole`, and
the page says so.

**The edge.** Beyond the edge of a plane its outermost pixel goes on. In the outermost 12 px of even
ground the noise is 1.4 to 2.4 times that of the average, and 2.3 to 6 times after the smoothing: lines
are drawn out there. One tile lies across the left edge. In the 8 columns that not all planes reach the
merge is off the truth by 14.8, 21.3 and 16.6 steps, beside them by 15.1, 21.2 and 16.6, and the sharp
plane itself by the same. So the rim of that tile is the sharp plane, as its inside is:
`pictures/across-the-edge.png`, the truth, the average and the merge.

**Line 11 was read three times.** At first a fault in `scene.py` had left that tile undrawn; the picture
showed it, and a sentence on it was taken back. Then the tile was drawn and counted as even ground, for a
fault in the script: 1 a read 4.3. The figures above are of the strip beside it, as the script had meant
from the start. Those of the first reading, on the whole strip without the tile, were 1.048, 1.133, 1.049
for 1 a, 1.143, 1.304, 1.190 for 1 b and +5.3, +3.2, -2.9 errors for 1 c. What is met and what is not is
the same in both but for the colours of 1 c.

**14: the first run of the other sets found five failures, all of this change.** One was real: `lost(w, at='grid')`
was refused on every window, a camera's too, for `shots=` had got another default and the check above it had not been
told. The lane's own tests and lines 4 and 14 had asked single places alone. It is mended, and the lane's set asks the
grid now. The others: the call's first sentence was 9 signs too long, a line of the first screen 3 too long, and
`finish` asked a stand-in for a window whether it had marks.

**14: the sets that need no program found two more.** `arrays.py` asked the program whether it folds windows by a door
of its own, with the person's settings folder in reach. The guards' set refuses any new door, and was right. It goes
through `_run` now, as every job of the engine does. And where no program is named the first screen had 46 lines: the
call stands under "More pages" now, beside `made_stack`. Both sets pass. Sets that had passed before the last mends were
not all run again: `m1`, `p1`, `arms`, `compose`, `judge`, `replay`, `rule`, `withstack` and `history` ran on
`f7ccdf445`, and `asked`, `bench`, `given`, `lost`, `near` and `studies` on `c39210ae9`.

No way of asking is lost against main `89b62193d`, and the page check of the toolbox ends with 0.

**3: a fault that the line found.** A stack said to be folded in pieces, `pieces=`, ended the engine's
card fold. The list said two half-stacks as well, and the engine keeps those only where all planes are one
piece. The lane's own tests had not tried it. It is mended, with a test that failed first. Must fail, and
did: one value moved by 200 steps changed 797,347 values of the merge, the share left out 3,133,666, the
thresholds left out 707,280, twice the noise 3,255,683, other pieces 2,274,276, one piece for a stack in
pieces 2,432,062. NOT TRIED: a camera's stack so large that the engine folds it in one piece and keeps no
half-stacks. The call cannot say that.

**3: the list.** Besides the mark, the key and the stack's names (`stack`, `cover`, `domain`,
`map_sha256`, `place`), these differ: `black` and `white`, for the light is handed on over black; `noise`,
for the variances are given and no camera's line; `switches`, for none was set. No byte of the merge hangs
on them here. The line had said that nothing else would differ, and that was wrong.

**3 c, told.** Against the camera's window opened at that place, 127,312 values differ away from the cut
edges, by up to 713 steps. A picture of 512 px has five sizes of detail and the whole has six, so the two
are other merges. A piece is no small whole.

**4.** `lost`, `why`, `along`, `by_size` and `replay` at five places. Must fail: the planes upside down, 0
of 25 the same. Ten folds with `planes=`, `inside=` and `without=` at two places are the same too.

**3: does main have that fault for a camera's stack? No.** It came with this change. The engine writes a camera's
list itself, and says two half-stacks only where it folds in one piece (`halves_wanted` in `merge_cmd.rs`).
MEASURED: the drawn stacks as shots, two of which are folded one plane a piece, fold under main's bench on the card
and on the processor. `stack_from` writes its own list, and had always said half-stacks. The engine takes such a list
at its word and ends in a panic, not in a sentence. No list that the engine or this bench writes says it now. A word of
refusal in `window.rs` would be better; it was not built, for no line of the engine is changed here.

**7: the fortieth road, a row of the shelf: NOT DONE.** The words are not in it. `used(subject, result, ...)` writes
what a person says of a tool on one kind of subject, and is not told which photograph it was. It could carry them: the
tool would have to remember the marks of the light that it was laid on, and the form of a row, which `shelf.py`
checks, would need a field for them. That is the shelf's own form, and was left alone. A row has `made=True` today, for
a made picture, and a person has to say it.

**7: and no kept recipe**, which is not among the 40 (below).

**7: what the walks found.** The first, of 37 roads, found 26. Some of the misses were real: the print of the
photograph, the record beside a file that `develop` wrote, what `look` and `offer` say, a page of `compose`, a study,
the counts of `judge`, and a master that lies alone. Each now says it. The rest were faults of the script.

**7: told, and not mended.** `peek`, `remake`, `sharpest`, `nearer`, `texture`, `foreign` and `lies_on`
end in an error on such a stack, or want other arguments than this walk gave, and only some of them say that it has
no shots. The bench of `2e07d6ec9` opens no such stack: it ends in `KeyError: 'place'`, a stop but no plain word.

**12 e, told: six planes** give 1.006, 1.018, 1.007 for line 1 a and .998, .998, 1.000 for line 2 a.

**2 d, told: round the tiles' edges.** Without, up to 20 px away, the merge lies within 1 step of the truth on
average, and its spread is 15 to 25 steps where the average has 6 to 15: the sharp plane's noise reaches
that far. Within, it is the sharp plane. No light or dark ring was found in the figures.
Three tiles were looked at by the reviewer (below). They are in [pictures](pictures).

## Where it meets other lanes

Seven files of the bench were changed only so that the mark goes on (line 7). Lines added and taken away against
main `7c607d73b`, and where:

| File | + | - | Where, and what |
| --- | --- | --- | --- |
| `develop.py` | 15 | 1 | new `_say_origin`, after `_say_marks`; one line in `Picture.write`, inside `closed.new(out)`, right after `_export`; one word in `Picture.said` |
| `judge.py` | 4 | 0 | one line each in `Counts.__init__`, in its print, in `judge` before `_deck`, in `_write` before `_put_key` |
| `laid.py` | 3 | 1 | the import; two lines at the end of `Source.__init__` |
| `overlay.py` | 1 | 1 | `ph.called(other)` for `ph.label(...)` in `of_picture` |
| `photograph.py` | 17 | 3 | `_named`, which finds the master of such a folder; new `Stack.marks`; one line each in `turn`, `upright` and the print; new `called` |
| `renders.py` | 4 | 1 | the import; three lines in `Row.__init__`, after `_read` |
| `studies.py` | 6 | 4 | the import; the call of `_note` in `run`; `_note` takes `origin=` and puts it before the study's own line |

A lane that sends every write through one check meets two places here that write: `_say_origin` writes the record beside a
picture again, while the picture is still a part that nobody else sees, and `_note` writes `made.json`, as it did.
Others were changed for the call itself: `__init__.py` (+16, -7), `lost.py` (+6, -2), `finish.py` (+5), `screens.py`
(+2, -2), `sheet.py` (+1, -1), `replay.py` (+1), `through.py` (+1), `asked.txt` (+16). After the review `windows.py`
(+5, -4), and three lines more in `_same_place` of `__init__.py`.

## What it does not do

- **A recipe is not kept of such a stack: NOT MET**, as line 7 e foresaw. `keep_recipe` refuses it: it
  asks for shots, and its checks were left as they are. What it would take: a recipe that holds the
  arrays by their hashes and shapes, every argument of `stack_from`, the words that it is no camera's,
  and where the arrays came from in their maker's words; a `run_recipe` that refuses when an array's hash
  differs and says which; and a place for it, for a folder `recipe` inside such a stack makes the whole
  store count as a place of shots. Until then the page says: keep the script and the arrays.
- **Nothing is fitted.** Planes that do not lie on each other need `placement=`. Strehl's own fit reads
  RAW files alone. A fit of placement for planes that are no RAW is wanted.
- **Fewer than seven planes have no master.** The engine's finish always measures depth, and that
  measurement refuses fewer than seven planes. The merge and the questions work from two on.
- **A curve is not told.** 16 bits of a finished picture went through a screen's curve as well, and
  nothing in the numbers says so.
- **A store two levels above a capture, or between two captures, is taken**, as every call of the bench
  takes one today. The check is `closed.py`'s, and belongs to another lane.
- **The arrays go through unharmed**, but planes that were sampled before they came are no measure of
  what a merge that gathers from the shots would hold.
- **The mark does not go everywhere: OPEN.** Found by the reviewer with `reviews/probes-arrays/new_roads.py`,
  on the tree with main `a24c540c0` in it. It holds in a `.psd` page of the stack and in one of its steps, in
  the file and in what `panes` prints, and in an offer. It is lost:
  - in the picture and the record that `retouch` writes;
  - in the `record.json` of a tool that is run from its card. It says "a kept window" or "a picture";
  - in the `.psd` of a camera's page that holds the finished file of the stack in a pane, and in what `panes`
    prints of that. The page's own print has it;
  - in the print of a page of steps;
  - in `version.json`, and on the page over all studies.

  `put(S)` stops until somebody names a kind of animal, and a row has no field for the mark. None of these
  bars, by the reviewer: the `.psd` and the tool's record drop a camera's "drawn" or "mixed" too. They
  become one row of the plan, together with the marks of `retouch`: whoever writes a record asks `marks_of`.

## Proposed: a window's finish without the colour smoothing

NOT BUILT. It changes the engine, so it wants a row of its own, stays off by default, and is judged by a
finished picture before it is built in. All that is said of the engine here was read in its source and not run.

**What it would cure.** Lines 12 b and 12 c in red and blue. Every finish makes red and blue of green and of
their difference from it, smoothed at 1 px (`smooth_chroma` in `colour-carry.rs`). In the drawn scene the
master then holds 1.36 of the sharp plane's detail in red and 1.21 in blue, has 1.33 and 1.20 times the
average's noise, and lies up to .028 of white off the merge. Green is exact. The merge itself has .999 of
the detail in all three. DERIVED: without the step the master would have the merge's own figures, for every
other step made for a camera is off already. It cures nothing of 1 c, 10 b or 11, which are the merge's.

**What it would change.** `STREHL_CARRY_RGB=raw` leaves the step out of a whole render today. A window's
finish cannot be told so, for two reasons: the switch is not in the list of those that it takes, and the call
that sets up a kept window, `for_kept`, never looks at it. So:

- `window-finish.rs`: the switch joins the list `AFTER` at its end, for its first twelve names are read
  by place;
- `colour-carry.rs`: `for_kept` sets `RAW` when the switch says `raw`, and `false` otherwise. The value is
  cleared when the job ends, as it is now;
- `window-finish.rs`: the notes of the finish say that red and blue were left as they were merged;
- `switches.toml`: the row of the switch lists `off` and `on`. It lacks `raw`, which the engine takes today;
- the bench: `stack_from` would ask for it, and its record and page would say so.

Some ten lines in the engine, ARGUED. Not looked into: whether any other part of a window's finish reads the
switch. A camera's window needs a decision too. One whose whole render ran under `raw` is finished with the
smoothing today, so it is not that render's picture. With the change it would follow its render, and its bytes
would be others. Windows of every other render keep theirs.

**It is not for a camera's pictures.** The engine's own note says what `raw` cost on a real animal: red and
blue held no more detail than without the carry, and had 1.09 to 1.22 times the noise. This is for planes whose
red and blue are to be read as they were made.

**The smallest proof.**

1. Off: the finish of a drawn stack as shots, and of a stack from arrays, gives the same bytes as before.
2. On, a stack from arrays: line 12 c in all three colours, the master is the merge over white to one step of
   the file, on the card and on the processor. Then 12 b.
3. On, a camera's drawn stack: the window's finish against a whole render under `raw`, away from the cut
   edges by the finish's own margin.
4. Must fail: the same three with the switch named and not read, which is today's engine.
5. A finished picture of the drawn scene at its own size, with the step and without, for the eye.

**What a made stack says meanwhile.** The page of `stack_from`, the print of the stack and the record beside
its master said it from the start. Since the second look the prints of `finish(w)` and `stack(w.folder)` say it
too: red and blue are smoothed, by how much that moved them in the drawn scene, and where they stand unsmoothed. A
stack of one channel and a mosaic do not say it, for the step changes nothing there. `look` and `develop`
still say only that it is no camera's.

## The review, and what was mended after it

The review is `reviews/review-arrays.md`, its probes `reviews/probes-arrays/`. It read `1a36a047e`
and said: merge after mends. Two faults barred. The figures of this section are the reviewer's
where nothing else is said.

**1. A camera's stack in archives was called no camera's.** The list of a window names each shot,
a plain one by its size and time and one in an archive by its SHA-256. The code wanted a digit in
front. So nearly every compacted capture was told to have no shots: in the print, in the marks of
a finish, and `lost(w, at)` asked the planes instead of the shots, without a word. No pixel was
touched. Lines 7 and 14 had not seen it, for every drawn stack in them had plain shots, and so had
the lane's test. Now the list says it by how it was made: `stack_from` writes its mark, the engine
writes the files of each plane, and a list without a file in it is no camera's. How a file is named
is not asked. Told: a list from which somebody took the whole field `stack` is not doubted. No program writes
one, and to name it so broke a stand-in for a window in the gaps' set.

**2. Light of another stack of the same planes was taken.** The stack's name was the hash of its
planes alone. Now white, black, placement and mosaic are in it, and `finish(w, light=...)` refuses
such light and names the four. A stack that was made before gets another name, so the same call
makes it once more.

**The six clauses that no test missed**, of 26 that the reviewer took out one at a time:

| Clause | Now |
| --- | --- |
| the shares of `twice=` go into the list | a test, red without it |
| a variance follows the measure of the light | a test, red without it |
| the variance of three colours is that of green | in the same test, red without it |
| the word in the source of `replay` | a test, red without it |
| the mark in `Through.lay` | a test, red without it |
| the words in the counts of `judge` | no test: open |

**The rest.** `windows` says of such a stack what it is, in its row and in the print. The page
gives the noise beyond flat ground, and says that a merge of 131 planes of 9500 x 6300 was never
tried. One way of asking came in, "stack the depth of field passes I rendered in Blender": it was
one of the ten sealed questions, and is no test any more. Seven of the ten had found the call first.

**The set's error at its end.** MEASURED, with Python's collector switched off: one mapped file was
open, the photograph's `whole.tiff`, and the page of `compose` that a test had made held it. The
page and its parts hold each other in a circle, so `del c` frees nothing until the collector runs,
and when it runs is chance. The test calls it now. Told, and not mended: whoever makes a page and
then wants to delete the photograph's store in the same Python meets the same.

**What the done-line is worth.** Line 1 is right only with line 2 beside it. The plain average
alone gives 1.00 and would pass line 1, with a fifth of the detail left. So the two are one line,
and neither figure is to be told without the other.  The ground of line 1 is one level and flat. The
reviewer had 1.12 to 1.14 on such ground with 30 planes, up to 1.23 near a texture, and 2.0 to 5.2
where all planes hold one broad shape. That is the engine's merge: a camera's window goes through
to the same bytes.

**Line 2 d: met.** The reviewer looked at tiles 0, 9 and 23: edges as sharp as the truth's, no
ring. Outside lie about 20 px of one plane's grain, hardly to be seen. One person.

**No unmet line bars**, by the reviewer. 12 b and c do not, without the wish for the engine above.

**Two numbers of the review:** 555 lines by hand, against 12 calls at 43 places. Its first result
that can be repeated came about 6 minutes after the checkout.

## On the merged tree

Main `9478ba853` is merged. One conflict was solved by hand, in `scripts/bench/through.py`, `Through.lay`: both sides
stand, first the line that takes the marks of the window, then main's two lines that refuse light of another
place. In `_same_place` of `__init__.py` the refusal of light of another stack stands before main's sentence on
another place; git joined the two by itself.

MEASURED on `0ee850195`, by the author, with the programs built from `9deea64dc`:

- the 13 sets that need a program are well. One test of the finish is skipped, for it wants a window of a real
  stack, and one of the history, as before;
- the 18 that need none are well. The one of the research first ended in an error, for this sparse copy lacks
  `experiments/ORCH-drift-check`. It passed on an export of the same commit that holds it;
- no way of asking is lost against `9478ba853`, and the figure of the search is as it was, 158 of 167;
- the first screen has 43 lines, and 45 where no program is named. `stack_from` stands on both;
- the design check ends with 0.

A first run, on the merge itself, `226476af3`, found one fault of this change: a list without the field `stack` was
called no camera's, and the gaps' set has such a stand-in. That was taken back.

**One road drops the mark: `retouch`.** It came with main. Found by the reviewer: neither the picture that it writes
nor the record beside it says what the light was. A camera's picture loses its "drawn" or "mixed" there in the
same way, so it is a fault for every mark and no matter of this call. It goes to the lane of `retouch`. Until it is
mended, the page of `stack_from` says so. `new_edges` writes only the sheet that somebody asks for, and was not walked.

## The second look

By the reviewer, at `b0dedd022`, with `reviews/probes-arrays/second_look.py`: both faults that barred are gone, and
none bars. What was found:

- a list of plain shots, of shots in archives, of both kinds, and a list of one plane get no mark. The fill's own words
  are printed, and `lost` reads the shots with `shots=True` and without;
- arrays from files that are named as a camera names its own keep their mark. An empty list is named, and a
  list that begins with `arrays` and lacks its mark is refused;
- the four in the stack's name are enough, for the planes stand in it by their hashes and in their order. Refused
  are another order, a plane fewer or more, light that was shifted, another place, a camera's light, and this light for a
  camera's window. Taken, and rightly, are the same arrays with another noise, other shares or other pieces, and a merge
  of some of the planes;
- a page of `compose` that only the collector frees does no harm in a long session: over 40 pages memory and open
  handles stay level. To mend the test was right;
- the lane's set ran 49 of 49.

After it came the sentence on red and blue, the test for `Through.lay`, and the sentence on `retouch`.

## Main once more, `a24c540c0`

The page pulled apart and the shelf cards that run came in. Three conflicts were solved by hand, both
sides kept in each:

- `with-a-program.py`: the list of the sets that want a program, main's with `bench-arrays` in it;
- `__init__.py` of the bench: the names in `__all__`, with `stack_from` and `panes`;
- `studies.py`: the import, and in `run` first the note with the mark of the study, then main's lines
  that keep the study beside its photograph.

**A way of asking was taken out.** On the merged tree one kept question, "everything is a bit soft when
I zoom right in", lost the right name among its first three. Its first name is wrong on main too. On
main the right third stands .000015 over the fourth; with this call it stood .0001 under it. MEASURED:
the same new lines as nonsense words do not do that, in five tries of five, and neither do one, two or
four calls of nonsense. So it was the words of this call and not the number of calls. "I shot one plane
twice, take the noise from the two" is out: it asks for a noise and not for a stack. The right third now
stands .000005 over the fourth. That is a tie, so the next lane is not to blame if it tips. It has a
price. Of the ten questions of [questions.txt](questions.txt) "how do I give my own planes and their
noise" finds the call among the first three no more: it gets `noise_in`, `window` and `sharpest` now, though
the call is its true answer. And of the ten sealed ones "how do I tell Strehl the noise of my own images" finds
it second and not first. "use my own aligned frames instead of a capture folder" finds it first now, and
not second.

**A new road, walked:** a page of the stack written as layers, a `.psd` of `compose`. The file says that it
is no camera's picture, and so does what `panes` prints of it. Other new roads lose the mark: they stand
under "What it does not do".

MEASURED, by the author, with the programs built from `9deea64dc`. On `3faaef0a3`, the merge itself:
this lane's set 51, `apart` 62, `panes` 37, the shelf 96, `compose` 67, `gaps` 75, `finish` 15, the
studies 66, `test-bench.py` 27 and the environment 18. On `d76d31d41`, which is that without the one way
of asking: the help 97, the ways of asking 31, m1 43, p1 70, the arms 78, the judge 61, the replay 18,
the rule 9, `withstack` 101 and the history 77. All are well. One test was skipped in each of `apart`,
`finish`, the history, the studies and the ways of asking.

None is lost against `a24c540c0`: 517 first names are right and 552 have a right one of three, as on
main. Where the search is sure it is right in 157 of 167, and on main in 158 of 169. The first screen
has 43 lines, and 45 without a program. The design check ends with 0.

## By hand, and what should have saved it

Each but the last was written by hand for this lane. The lines are those of the functions named, blank ones too.

| Wanted | By hand | What is there already |
| --- | --- | --- |
| **A drawn scene with its truth.** Tiles of texture, each sharp in a plane of its own; the light, the noise, the colours, a shift of each plane; planes one by one, and the picture with all sharp | about 110: `scene.py` 14 to 60 and 112 to 124, `colours.py` 22 to 36, `roads.py` 35 to 61, `large.py` 38 to 44 | `made_stack` draws an animal as shots, and says where its parts lie and which plane is sharp there. It has no planes of light as arrays and no picture with all sharp |
| **`held(light, truth, at)`.** The share of a known drawing that a light holds, what else is in it, the noise of even ground against another light's, and the light by distance from an edge | about 60: `scene.py` 18 to 20 and 63 to 109, `colours.py` 39 to 47 | `drawing` and `lost` compare with the stack's own shots and planes, and never with a known truth |
| **Two answers compared, part by part.** What a call gave here and there, numbers and arrays: the same or not, and which part differs | about 60: `answers.py` 34 to 98 without the choice of places | nothing for any two answers. `lies_on` holds a whole render against the fold of a kept place |
| **Peak memory as a call.** The most that a job and its children had asked for, beside what was foretold | 17: `large.py` 20 to 36 | three of their own, none for a caller: `pace.run` notes a job's own, `studies.py` that of a study and its children, `with-a-program.py` that of a test set |
| **A listener on writes.** Every file that was opened to write, moved or taken away while a call ran, and a list of folders before and after; it hears nothing of a child's, and the list does | about 20: `roads.py` 204 to 206 and 217 to 222, and the reading after it | `rows.py`, `withstack_make.py` and four older test sets each have a listener of their own. What each hears was not compared |
| **A fit of placement for planes that are no RAW.** Grow, dx and dy of each plane against its neighbours, solved together, with what did not fit named | none: line 11 gave the placement that it had drawn | Strehl's own fit, which reads RAW files alone. `lies_on` finds one shift, to a part of a pixel, of a render against a fold, `passes.py` fits one pass on another |

By lines, the first two would have saved the most: some 170 together. The last is the only one that a user of
`stack_from` misses too: planes that do not lie on each other need their placement from elsewhere.

Two numbers. In the six scripts of this folder 1,056 lines were written by hand, and they use 34 calls of the bench at
107 places. From the start to the first result that a reviewer could repeat, `colours.py`, it took about 25 minutes.

## The ways of asking

Ten plain questions were written before the page's words were chosen: [questions.txt](questions.txt). All
ten found the call among the first three names, and nine do since the last merge. That is no test: the ways of asking were written after
those questions had been read, though in other words. A reader who has not seen them has to ask ten of
its own.

## How to run it again

With `BENCH_STORE` and `BENCH_PROGRAM` set, from the repository:

| | |
| --- | --- |
| `python experiments/agent-toolbox-build/arrays/colours.py [a new folder]` | detail in one colour |
| `python experiments/agent-toolbox-build/arrays/judge.py [1 5 10 11 12]` | the lines on the drawn scene |
| `python experiments/agent-toolbox-build/arrays/answers.py take SCRIPTS OUT NAME`, then `judge` | lines 3, 4 and 14 |
| `python experiments/agent-toolbox-build/arrays/roads.py [OTHER SCRIPTS]` | lines 7, 8 and 9, in a new empty store |
| `python experiments/agent-toolbox-build/arrays/large.py` | line 13 |
| `python scripts/test-bench-arrays.py` | the tests, line 6 among them |
