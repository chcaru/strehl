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

**That it is no camera's** stands in the list that the folder's fingerprint covers, and is said by every
print, merge, finish and record. The list names no shots, so a list from which the words were taken is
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
numbers of a cell are red, green, blue. No line was changed after its figure was seen.

| Line | Found | Asked | |
| --- | --- | --- | --- |
| 1 a, noise over that of the average | 1.029, 1.099, 1.030 | .90 to 1.15 | met |
| 1 b, after a smoothing of 4 px | 1.025, 1.149, 1.039 | .90 to 1.25 | met |
| 1 c, the mean off the truth | +.5, -3.6, -2.1 errors | 3 errors | **NOT MET** in green |
| 2 a, detail kept, the middle tile | .999, .999, .999 | .95 to 1.05 | met |
| 2 b, the least and the most of 24 tiles | .995 to 1.003 | .90 to 1.05 | met |
| 2 c, what else is in the tiles, the most | .998 | 1.1 | met |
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
window does not read it. PROPOSED, not built: let `strehl window --finish` read it. Until then red and
blue are measured on `w.whole`, and the page says so.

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

**7: told, and not mended.** `peek`, `remake`, `sharpest`, `nearer`, `texture`, `foreign`, `windows` and `lies_on`
end in an error on such a stack, or want other arguments than this walk gave, and only some of them say that it has
no shots. The bench of `2e07d6ec9` opens no such stack: it ends in `KeyError: 'place'`, a stop but no plain word.

**12 e, told: six planes** give 1.006, 1.018, 1.007 for line 1 a and .998, .998, 1.000 for line 2 a.

**2 d, told: round the tiles' edges.** Without, up to 20 px away, the merge lies within 1 step of the truth on
average, and its spread is 15 to 25 steps where the average has 6 to 15: the sharp plane's noise reaches
that far. Within, it is the sharp plane. No light or dark ring was found in the figures.
NOT DONE: three tiles looked at by somebody who is not the author. They are in [pictures](pictures).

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
(+2, -2), `sheet.py` (+1, -1), `replay.py` (+1), `through.py` (+1), `asked.txt` (+16).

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

## By hand, and what should have saved it

| What was written by hand | Lines | The call that is wanted |
| --- | --- | --- |
| a drawn scene whose truth is known at each pixel, `scene.py` | 60 | a drawn scene: tiles, planes, noise, truth |
| how much of a known drawing a merge holds, and what is left | 20 | `held(light, truth, at)`: the slope, and the rest |
| the light round an edge against the truth, by distance | 15 | the same call, by distance |
| the most memory that a process and its children held | 20 | what `with-a-program.py` has inside, as a call |
| the answers of five questions, taken in two processes and compared | 70 | two answers, the same or not, part by part |
| a listener on every file that is written, and a list before and after | 20 | the same, as a test's helper |
| planes that are no RAW laid on each other | none written | a fit of placement for planes that are no RAW |

Two numbers. In the six scripts of this folder 1,056 lines were written by hand, and they use 34 calls of the bench at
107 places. From the start to the first result that a reviewer could repeat, `colours.py`, it took about 25 minutes.

## The ways of asking

Ten plain questions were written before the page's words were chosen: [questions.txt](questions.txt). All
ten find the call among the first three names. That is no test: the ways of asking were written after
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
