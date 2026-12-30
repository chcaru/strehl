# The review of a stack from any arrays, `stack_from`

**At `1a36a047e`: MERGE AFTER MENDS. Two barred, and both are mended at `b0dedd022` (the last part): a camera's stack in archives is told to be no camera's, and light of another stack of
the same planes is taken as this one's.** The merge itself is sound. The reviewer had read the lane's lines and is not its author.

Read and run: `impl/tb-arrays` at `1a36a047e`, against main at `f8ad078a7`. The program was built from `9deea64dc`; the
engine's source is the same in all three. All stacks were drawn ones. Nothing real was opened. The probes are in
[probes-arrays](probes-arrays). MEASURED means run by the reviewer on that head.

## What bars

**1. A camera's stack whose shots lie in archives is called no camera's. MEASURED.** `marks()` in `arrays.py` takes a
list as naming shots only where each name begins with a digit. The engine names a plain file by its size and its time,
and a shot in an archive by its SHA-256, which begins with a letter in 6 of 16 cases. One such shot is enough, so nearly every
archived stack is hit, and every compacted capture is one. The same drawn beetle, its shots put into archives:

| | main | this head |
| --- | --- | --- |
| print of the window | the fill's own words on the restoration | "A stack that names no shots: nobody knows of a camera." and the fill's words are gone |
| marks of `finish` | none | that sentence, so it also stands beside every file that is made of it |
| `lost(w, at)` | asks the shots | asks the planes, without a word |
| `lost(w, at, shots=True)` | answers | refused: "this stack has no shots" |

The pixels are the same. The lane's test of a camera's window tries a plain name alone. Mend: count a list as nameless
only where it is absent, empty or begins with `arrays`; or take 64 hex signs as a name as well. Never drop a camera's
own words from the fill. With a test on an archived name that is red first. `probes-arrays/archived.py` shows it.

**2. Light of another stack of the same planes passes for this one's. MEASURED.** `finish(w, light=fold(other))` refuses
other planes, and takes the merge of the same planes under another white, another black or another placement. The
light is then in another measure, or lies elsewhere, and the picture is wrong without a word. The name of the stack, in
the field `stack`, is the hash of the planes alone. Mend: put white, black and placement into it (or the key), with a
test for each of the three. `probes-arrays/marks.py` shows it.

## What should be mended and does not bar

3. **The page's figure of noise is for even ground of one level, and says less than it could.** MEASURED, green, 30
   planes: on even ground 1.12 to 1.14 times the average's noise, near a texture up to 1.23, where the page says 1.03
   to 1.10. Where all planes hold the same broad shape, it is much more: waves of 250 px, half as strong as the light, 2.0;
   waves of 60 px, a tenth as strong, 5.2, which is one plane's own noise. The mean is lifted there too, by .5 to 5.6 steps
   where the average is off by .2. That is the engine's merge and no fault of this call: a camera's
   window goes through to the same bytes. But a stack of arrays is what somebody takes to try exactly this. One
   sentence on the page.
4. **`windows(S, stores)` lists such a stack as a kept window of the photograph** when its planes were that photograph's own, changed, and
   its row does not say what it is. Opened, it has its mark. MEASURED.
5. **The lane's own set fails by chance at its end.** MEASURED: 3 of 4 runs under the memory guard ended in an error, and 0 of 2 without it. The tests pass; the clean-up finds the photograph's
   `whole.tiff` still open. ARGUED: a picture that waits for Python's collector holds it. A `gc.collect()` before the
   clean-up should end it.
6. **Clauses that no test misses**, below.
7. **The shelf's row and the film.** A row of the shelf cannot say that its subject was no camera's, as the lane tells.
   The film, in a lane that is not merged, does not ask a source for its marks (read, not run). Whoever merges second should add it.

## The lines that are told as not met

| Line | Judged |
| --- | --- |
| 1 c, green .04 steps low | Does not bar. MEASURED again: 1 part in 40,000. On darker ground of 300 to 800 steps 44 parts in 100,000, about .2 steps. It comes from a variance that is reckoned from noisy light, as the engine does for a camera |
| 3, the list differs in more fields | Does not bar. No byte of the merge hangs on them, and the line was wrong, not the call |
| 7, 39 of 40 roads | Does not bar. MEASURED: 38 here, for this copy lacked the folder of the studies; the set's own test of a study passes |
| 7, no recipe | Does not bar. Refused in plain words, nothing written. It is a piece of the plan that stays open |
| 10 b and 11, noise shared by neighbours | Do not bar. MEASURED again, the same figures: 1.22 and 1.27; 1.13 and 1.26. The page says 1.22. It should say up to 1.27 |
| 11, the bottom edge in red | Does not bar. 4 errors of the mean in 12 rows, and the plant that it is there to find is off by 93 |
| 12 b and 12 c, red and blue of the master | **Do not bar without the wish for the engine.** Green is the merge to the value. The smoothing of red and blue is that of every master of Strehl, and the page and the print both say it and where the unsmoothed colours are |

## Is the measure of the done-line the right one

In part. "1.03 to 1.10 times the average's noise" alone is met by a stack that lost all its detail: the average itself
gives 1.00, and so does a noise told ten times too high. Line 2 catches that, so the two are one line and must not be quoted apart. What must
fail did fail when it was run again: noise ten times too low, 3.1 to 4.0; ten times too high, detail .13; black five
steps wrong, the mean 478 to 693 errors off; the placement left out or turned, detail -.05 and -.00; planes in an order by lot, 2 of 24.

What it cannot see: other levels of light, slopes, broad shapes and weak texture, for its ground is one level and its
texture strong. So the reviewer drew another scene: light from 300 to 6000 steps, a slope in depth, four strengths of texture
(`other_scene.py`). MEASURED, the error against the truth in units of one plane's noise:

| | merge | average | the sharp plane | wrong on purpose: planes out of order | moved by a pixel |
| --- | --- | --- | --- | --- | --- |
| texture of 20 %, dark, middle, light | 1.02, 1.19, 1.59 | 5.5, 9.0, 14.7 | 1.09, 1.21, 1.51 | 5.3, 8.7, 14.2 | 4.3, 7.1, 11.6 |
| texture of 6 % | .96, .95, .99 | 1.8, 3.0, 4.9 | 1.01, 1.03, 1.07 | 2.0, 3.0, 4.8 | 1.7, 2.6, 4.1 |
| texture of 2 % | .73, 1.02, .95 | .73, 1.18, 1.94 | 1.01, 1.01, 1.01 | 1.2, 1.5, 2.1 | .8, 1.4, 1.8 |
| none | .22, .20, .29 | .18 | 1.00 | 1.00 | - |

So on a scene that the lane never saw the merge is the sharp plane where there is detail and near the average where there is none.
The weakest texture in the dark is under the noise, and there .28 of it is kept, where the sharp plane has .95: the gate does what it
is for. The card and the processor gave the same values.

## A camera's stack

MEASURED, three drawn stacks as shots (four frames a plane, single frames, crossed light), opened, folded on the card and on the processor, asked, finished and
developed under both benches: 58 answers, 52 the same. The six are `window.json` and its hash, and in them one field differs, the
name of the temporary folder of the fill. Planes, merge, finish and the developed file are the same bytes. The
head opens main's windows without filling again. So "storage as u16 is not asked" stays with such a stack: no line of the
engine is changed, and nothing of the shots' road is. The archived names above are the one leak, and it is a leak of words.

**`lost(w, at='grid')` on main at `f8ad078a7`: the fault does not stand there. MEASURED.** One call on a camera's window gives 18
places on one stack and none on the crossed one. It had come with this lane's new default and is mended on its head. Nothing to
mend on main.

## Can it be taken for a real one

Not by `finish`, `develop`, `look`, `offer`, `compose`, a study, `judge`, `mix`, `stack` or a copy in another place: 38 roads asked
again. A list from which the mark was taken is refused, and one without names of shots is named. `keep_recipe`
refuses. A master whose own description was taken away says "MADE HOW: UNKNOWN". Told, and accepted: somebody who writes false names of shots
into the list, or takes out four fields and the finish, is not stopped. That is no accident.

## Where it writes, and memory

The listener heard 187 names, none outside the store, the scratch home and the locks, and the planted write was heard. A store among shots is
refused, also when shots came while it was made. Cut off at four moments, nothing half passes for whole.

A thing of 131 planes of 9500 x 6300 px: before any plane was asked for it said 104.9 GB of disk and about 23 GB of memory. This Python
held 1.7 GB at the most with planes of .72 GB, so one at a time is true. Where the disk is too small it refuses before the
first plane. Where the PC could never have the memory it refuses too. Where it has it but not now, it writes all planes first and
then waits its turn. NOT TRIED: the merge itself at that size; it wants more room than was there.

## Clauses taken out

`clauses.py` takes one clause after another out of the trial join below and asks the lane's set. MEASURED: 26 clauses, 20 red, 6 that no test misses:

| Taken out | What it would do unseen |
| --- | --- |
| **the shares of `twice=` into the list** | the merge takes shared noise for white: the judge had 1.69 and 2.75 for lines 1 a and 1 b that way. The most weighty of the six |
| **a variance follows the measure of the light** | `variance=` for planes in 0 to 1 would be wrong by the square of the scale |
| the variance of three colours is that of green | red's would be used |
| the mark in `Through.lay` | a mend with such light in it would not say so |
| the words of the blind judge's counts | the counts would not say so |
| the word in the source of `replay` | a replay would not say so |

Red, each by the test that should know: the mark taken out of the list, a list without names, the mark in `finish`, in the record, in the row, in a
merge and on a page, the store looked at first and once more, half-stacks, limits from noise that was moved, the same plane twice, detail in one colour,
room before each plane, a pair of which one moved, the grid, upright as the arrays, under seven planes, another
program, and the noise of colour in the list.

The two in bold want a test before the merge or right after it; they are short.

## The trial join

One conflict, in `through.py`, `Through.lay`: keep both sides, main's two lines that call `_same_place` and the branch's
`marks += getattr(w, 'marks', ())`. On that join all 13 sets with a program and 17 without are well. MEASURED. The set of the arms and
that of the research failed first, for this sparse copy lacked files that they read; with the files there they passed. So the
lane's gap, 15 sets that had run before its last mends, is closed. The check of the ways of asking says that none is lost; one new
phrase, "your own arrays", lies near a question of `arms` and takes nothing yet.

## Ten sealed questions

Written before the page was read again (`questions-sealed.txt`), asked once.

| | Came first |
| --- | --- |
| 1 my simulation wrote forty slices, can I focus stack them | `stack_from`, as a guess |
| 2 merge a folder of 16 bit TIFFs instead of raw files | `stack_from`, as a guess |
| 3 I have pictures from a microscope that are not camera raws | `stack_from` |
| 4 try the merge on planes I drew myself, where I know the truth | `stack_from` |
| 5 focus stack a numpy cube | `render`; `stack_from` second |
| 6 use frames that are already demosaiced and aligned | `stack_from`, as a guess |
| 7 stack the depth of field passes I rendered in Blender | `render`, `mix`, `fold`. **Missed** |
| 8 how do I tell Strehl the noise of my own images | `stack_from` |
| 9 merge pictures that another program lined up | `stack_from`, as a guess |
| 10 feed a synthetic z-stack to the engine | "Nothing here fits", and `stack_from` as the nearest |

Seven find it first, one second, one behind a refusal, one not at all.

## Line 2 d: the three tiles, looked at

Tiles 0, 9 and 23, from the reviewer's own run, which gave the author's files to the byte. Seen at their own size, then the corners at three times
their size, then what differs from the truth, four times as strong. The merge cannot be told from the sharp plane inside the texture. Its edge is as
sharp as the truth's: no light or dark ring, no double edge, no softened corner. In the average the texture is
gone. Outside, a band of some 20 px holds the grain of one plane, and beyond it the ground is quiet. That band can
be seen in the difference and hardly in the picture. No fault was found. **Met.** MEASURED by looking, one person.

## Two numbers

The reviewer's: 555 lines written by hand in ten probes, against 12 calls of the bench at 43 places.
A first result that somebody else can repeat: `first.py`, 15 lines and one call. It draws squares of light in numpy, and
prints that the merge is 1.00 times a plane's noise off the truth, the average 12.9 and the sharpest plane 1.00, 5 seconds after Python starts.
The review's own first result, the list of what is asked of the marks, came about 6 minutes after the head was checked out.

## The second look, at `b0dedd022`

Read: the difference from `1a36a047e`, which holds the mends and main at `9478ba853`. Run: `archived.py` again, and `second_look.py`, on
drawn stacks. The engine's source is still the same. **Both bars are gone. One sentence is asked for before the merge.** MEASURED where nothing else is said.

**The first bar.** Plain names, names out of archives, both kinds mixed by plane and inside one plane, and a list of one plane:
no mark, no mark in `finish`, the fill's own words are printed, and `lost` reads the shots, with `shots=True` and without; with
`shots=False` it reads the planes. An empty list, and one with an empty plane in it, are named. A list that begins with `arrays`
and has lost its mark is refused. Arrays read from files that are named like a camera's, in a folder named so, keep their mark, for
the names go nowhere.

**The second bar.** The four are enough, for the planes themselves are in the name, in their order, by hash, shape and kind. Refused:
another order, two planes changed over, one fewer, one more, the same light two columns to the side, a camera's light, another
place of the same stack, and this stack's light in a camera's window. Taken: a merge of the same arrays with another noise, other shares, other
pieces, or of some planes alone. Those lie in the same place and the same measure, and to hold them side by side is what the call is for.

**The two roads.**

- `Through.lay` does carry the mark, for finished light, a bare merge and one plane by its number. Only a test is missing. Does not bar.
- `retouch` does lose it. The mended file has no record of marks beside it, `.retouch.json` does not say it, and the file's own words do not either:
  what the lane says of the kept description is true and does not help, for a file that `develop` wrote never said it there. `marks_of`
  answers that nobody knows, not that there is none. VERIFIED by reading: `retouch` asks no picture for its marks, so a camera's
  picture loses "drawn" or "mixed" on it in the same way. So it is a fault of `retouch` on main, for every
  mark, and does not bar this lane. It wants a row of its own: read the first picture's record, and
  hand its marks on. Until then the page of `stack_from` should name `retouch` as the road on which the mark is lost.

**The page of `compose` that only the collector frees.** It is main's, and no leak that grows. 40 pages in one Python: with the collector as it is,
memory and handles stay level; with it switched off two handles a page stay and no memory, and one collection frees them.
What bites is only a file that Windows will not delete until then. To mend the test was right.

**Red and blue.** `finish(w)` and `stack(w.folder)` should say that they are smoothed, before the merge: one sentence in each print, and a test. The master is up to .028
of white off the merge there, and whoever begins at the photograph is told nothing.

**After main is merged once more**, look again at whatever main changed in `_same_place`, `Window.__init__`, `Window.__repr__` and `_filled_with` of `__init__.py`,
`Through.lay`, `lost` before its first branch, and at the call's page if the pages are pulled apart; run `archived.py`, `second_look.py` and the
lane's set. The merge's own figures and a camera's bytes need not be asked again while `crates`, `arrays.py` and `finish.py` stay as they are.

The lane's own set ran again on this head: 49 tests, all well. The shares of `twice=`, the scaling of `variance=`, green's variance and the word of
`replay` were taken out once more, one at a time: each is red now. `Through.lay` was asked with the last row of its finish left out, for its marks alone.

## The third look, at `1a811f5e5`, with main `a24c540c0` in it

**Nothing bars. Merge.** MEASURED where nothing else is said. The second look was of `b0dedd022`. `c22d5d353` came after it and is the one sentence that was
asked for: read now, and both prints say it, for three colours and not for one channel or a mosaic.

**The join.** VERIFIED by reading: main changed nothing in `_same_place`, `Window.__init__`, `Window.__repr__`, `_filled_with`, `Through.lay`, `lost` or `finish.py`. In
`laid.py` a pane may now be a step, and it takes the photograph's mark. The three conflicts keep both sides. After `3faaef0a3` one line of `asked.txt` went, and
after `d76d31d41` only the record changed. `archived.py` and `second_look.py` give the same answers as before, and the lane's set is well, 51 of 51.

**A study.** Its note is written first and then main's copy of it is kept, so `made.json` and the print say it, and so does a study that is made again
from its own folder. A camera's study does not say it. `version.json` and the page over all studies do not say it either.

**The new roads** (`new_roads.py`):

| Road | The mark |
| --- | --- |
| a page of the stack, and a page of its steps, each as a `.psd` | in the file, and in what `panes` prints |
| a page of its steps, its own print | lost, though the record says "every print" |
| a camera's page with the stack's finished file in a pane, as a `.psd` | the page's print has it; the file and `panes` do not |
| a tool run from its card, on the folder of the stack or on its finished file | lost: `record.json` says "a kept window" or "a picture" |
| an offer | has it |
| `put(S)`, rows out of the photograph | refused until somebody names a kind of animal; a row has no field for it, as was told |

None of the losses bars. The first picture beside them still says it, and each is a gap of main's: the layered file asks marks of the page's own photograph alone,
and the tool's record asks none, so a camera's "drawn" or "mixed" is lost there too (VERIFIED by reading). They belong in one row with `retouch`: whoever writes a record asks `marks_of`.

**The way of asking that was taken out.** Right: that sentence asks for a noise. The price is told. MEASURED: "how do I give my own planes and their noise" now gets
`noise_in`, `window` and `sharpest`, though the call is its true answer. To be told beside it: the lead of .000005 is a tie by any reader's
measure, and the search itself calls that answer a guess whose names are equals. The next lane that tips it is not to blame. The nonsense control was not run again.
