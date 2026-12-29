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

Not judged yet: this section is written when they are.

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
| `python experiments/agent-toolbox-build/arrays/answers.py take SCRIPTS OUT`, then `judge` | lines 3, 4 and 14 |
| `python experiments/agent-toolbox-build/arrays/roads.py [OTHER SCRIPTS]` | lines 7, 8 and 9, in a new empty store |
| `python experiments/agent-toolbox-build/arrays/large.py` | line 13 |
| `python scripts/test-bench-arrays.py` | the tests, line 6 among them |
