# Review of `tb-near`: the sharp planes near a place

By a reader who did not write it, of commit 0000b6116. Main was 235f12c12. Python only; kept windows
only; no fill and no whole render. Labels: MEASURED by me, VERIFIED (the author's claim holds by my
own check), DERIVED, ARGUED, UNVERIFIED. "By my eye" is one reader, not a fresh one. The probes lie in
`probes/` beside this file, their output in `out/`.

## Verdict: NOT YET, for one of the three calls

- `fold(w, inside=(x, y, r))`: **may merge.** It mends the torn glint, to an eye.
- `through(finish, on=)`: **may merge**, with its example put right.
- `lost(w, at='grid')`: **not as it stands.** It puts the false places first and invites the reader to
  mend them. Of its worst twenty on the scarab, 18 are the rims of blurred glints; mended as it says,
  most of them get a blurred disc laid over a sharp glint. A cure of about ten lines turned 3 real ones
  in twenty into 20 in twenty on a window that it was not made on.

If the lane is wanted tonight, the first two items of the list at the end are enough.

## 1. The torn glint

`probes/glint.py`, then `probes/glint2.py`. Sheets `glint-3to1.png`, `glint-1to1.png`,
`glint-where.png`, `glint-edges.png`.

- **It is mended, by my eye.** Today's merge has a torn block with an I-shaped hole and a broken blob
  under it. The call gives the hooked glint and the drop under it as the sharp shot has them. No plane
  was typed: it took 138 to 141. VERIFIED.
- What stays torn is outside the place: a yellow splinter at the upper right and two blurred glints at
  the right. Another place each.
- **The edge does not show**, at 1:1 or at 3:1, by my eye, with the edge drawn beside it so that I knew
  where to look. What one can see at 3:1 is that the fine specks of the shot stop there.
- **Where the step is.** MEASURED along the 294 px of the edge: the two merges differ by 5.9 % of the
  light at the middle one, by over a tenth at 34 % of them. The jumps over 30 % lie on the arc above the
  glint, where today's merge has a blurred halo, and at the lower right.
- **"0" is no fair line.** The figures beside the edge are signed, and lie on both sides of 0. With six
  of 24 of them exactly 0 (the pieces inside, where picture and reference are the same numbers) the
  middle one is 0 whatever the edge is. The author's reason is right in kind; only a quarter of the
  pieces are 0, not half. DERIVED.
- **A line that something can pass and something can fail:** the middle jump along the edge must be
  under that of plain circles of the same size laid by lot near by. MEASURED: 5.9 % for the call, 11.2 %
  for the plain circle at the glint, 9.6 % for the middle one of 200 circles by lot (6.0 to 17.4 % for
  eight in ten of them). So the call passes and the plain circle fails.
- **What would take the step out.** A softer edge, 6 px wide, brings the middle step from 2.1 to 0.5 %
  and 1 piece in 10 from 33 to 29 %. By my eye it is the same picture. So the edge is good enough, and
  a softer one is not worth a round. What is left is the halo of today's merge outside the place, which
  no edge takes away. Only a larger place, or a merge that tells two depths apart, does. ARGUED.
- **The radius decides** (`probes/radius.py`), the same four planes each time: r = 24 keeps .54 of the
  drawing at the glint, 32 keeps .67, 36 .86, 40 .93, 48 to 90 .98. With 40 and the middle 10 px too low
  it is .56, for the edge that yields then cuts the glint. So a place too large costs nothing here and
  one too small fails. The page's "some 12 px larger than what is torn" is right and should be louder.
- **The merge of line 1 is not the finished picture's** (`probes/recipes.py`). The window of the glint and
  that of the hairs were filled with an empty recipe. The chosen master has the haze rule, the ring of the
  glint layer and the rejecting of site hits. The record does not say so. It changes nothing in line 1:
  under the haze rule the glint is torn as well (.11) and mended as well (.93, .97), MEASURED in
  `probes/haze.py`. The counts of `lost` are of a merge that is not the finished picture's.

## 2. `lost(w, at='grid')`

`probes/fifty.py`, `probes/harm.py`, `probes/rank.py`, `probes/rank2.py`, `probes/myhairs.py`. Window
scarab-2, as the author used it: 1,545 places, VERIFIED.

**Fifty by lot, each beside its plane, by my eye:** 38 are drawing that the plane has and the merge lacks
(6 of them so faint that a person would pass them by). 12 are not: 8 are the rim of a blurred glint, or
a plane less sharp than the merge, and 4 show no loss that I can see. So about three in four are real.
The real ones are mostly glints that the merge smeared.

**The worst twenty: 2 of 20 are real.** The other 18 are blurred glints, whose discs and rings pass for
drawing. The merge is sharp there, so it holds "less than nothing" of the disc: a kept figure under 0,
printed as 0.00. The list is sorted by it, so these come first. The first five that `print` names are
one real place and four false ones.

**What the mend does there.** `print` says "fold(w, inside=this) mends them all", and so does the
comment in the example. MEASURED on the twenty and the fifty together, 31 merges:

- At the real ones it works, and well: smeared glints come back as the shot has them.
- At the false ones a blurred disc with a hard edge is laid beside or over a sharp glint. By my eye the
  picture is plainly worse at 19 of the 30 false places.
- Giving back what a mend took does not save them: it goes by the same measure, and the disc is what
  that measure asks for. For the same reason line 2's "new losses" could not see it.
- The page says under "Cannot" that a glint's rim passes for drawing. It does not say that such places
  come first, nor that mending them does harm.

**What would make the answer useful.** A blurred disc has next to nothing in the finest band. MEASURED:
the share of a place's drawing that lies between .5 and 1 px tells my real ones from my false ones at .89
of the pairs by lot, and .93 of all seventy. How much is kept, which the list is sorted by, tells them at
.52 and .24: worse than a coin for the seventy. Four figures were tried, on the labels that they are
judged by. So I tried the best one on a window that it was not made on (scarab-1, 665 places): a place
needs a fifth of its drawing in that band, and is ranked by its strength over the noise times what is
gone. The two lists of twenty were shuffled into one sheet and read without knowing which was which:

| The worst twenty | Real, by my eye |
| --- | --- |
| as the call gives them | 3 of 20 |
| with the finest band asked for, ranked by strength | **20 of 20** |

Two things stay open. One glint fills four or five of the twenty, so a place should keep others off. And
a fifth is too high for soft lines: 6 of my 22 lines on the dragonfly have .13 to .18. At .12 the
scarab's seventy would lose 21 of the 30 false ones and 2 of the 40 real ones. DERIVED.

**Hairs that I planted as lost.** 22 lines on the dragonfly, chosen by my eye before asking, 30 px of
each wiped by carrying the light across from both sides:

| Left of the line | Named |
| --- | --- |
| all of it (before) | 1 of 22 |
| 60 % | 4 of 22 |
| 30 % | 21 of 22 |
| none | **22 of 22** |
| the same wiping 22 px aside | 16 of 22 newly named |

So it finds what is lost: VERIFIED. The last row says how finely it asks: the bare membrane has faint
specks, and wiping them is named too. And my wiped lines stand in the list at 0 to 1,841 of 2,524, the
middle one at about 190: only one of the 22 is among the worst twenty. The finding is good; the order is
what makes the answer of no use.

**A line for the second round:** of the twenty that `print` names first, 16 or more are real by a reader
who sees them shuffled with another list, on a window not used for the making; and of ten lines wiped
whole, five or more are among the first hundred.

## 3. `through`, and line 3 made harder

`probes/away.py`: the author's 24 places, 8 each with a plane 2, 4 and 8 away, one side by lot, in one
deck of `judge`. I read the 44 cards without knowing which were which, and passed all 16 hidden checks.

| Away | By numbers farther than the neighbour | By numbers farther than the finished picture | Read farther than the finished picture |
| --- | --- | --- | --- |
| 8 | 8 of 8 | 8 of 8 | 8 of 8 |
| 4 | 8 of 8 | 7 of 8 | 6 of 8 |
| 2 | 8 of 8 | 2 of 8 | 1 of 8, and nearer at 7 |

So as a gauge it holds to 4 planes. That a plane 2 away reads nearer than the finished picture is no
fault of `through`: the finished picture is less true to the shot there than a shot two planes off.

**On the finish's own merge** (`probes/through1.py`, `probes/through2.py`), at three places of 40 px:

- The master's own light, laid in: **0 px differ**, three places of three. VERIFIED.
- The merge that a window keeps, `w.whole`, first taken through `finish(w, light=w.whole)`: **0 px
  differ**, three places of three. Only scarab-3 can show this: its recipe is the master's.
- The same `w.whole` laid in bare: 3,170 to 3,752 px differ by over 4 steps of 255, the most by 170, and
  the middle px inside the place by 6 to 9. The glint layer and the restoration are not on it.
- At the glint nothing over 1 step moves farther than 46 px from the middle of a 40 px place.

The page's "where that matters give finish(w, light=...)" is too mild. It matters at any place with
glints, and with it the answer is exact. The example lays a bare merge in. The glint's own window has no
`finish.json`, and `finish` refuses it and says so. There the fair second column is the place's own merge
laid in the same bare way.

## 4. `fold(inside=)` as a tool for one photograph

- The page says it: "This is for one photograph: never a rule for all of a picture". VERIFIED. It is no
  default and no control, and nothing under `crates` changed. Rules 2 and 4 are kept: the engine merges
  a few planes with its own gate, and no volume is built.
- **The mark.** The merge's print names the place and its planes, but not that it is for one photograph.
  `near.py` says in its head that it does. `finish(w, light=a)` marks it "a merge handed in, not timed,
  not cleared". A result of `through` has no mark. One line in the print is owed.
- **Memory**, MEASURED, own program and engine apart: the whole fold .33 and 2.16 GB; one place of 40 px
  .66 and 2.21 GB; three places, two of 90 px, 1.00 and 2.22 GB. So the engine needs no more than for a
  whole fold of the same window.
- **The edge of the named part:** see 1. Nothing moves outside it: VERIFIED by the author's figure and by
  the test, which I saw fail with the edge changed.
- With `on='processor'` or `'both'` the merge keeps `.winner`, `.sure` and `.equal` of its first few
  planes only. DERIVED from the code: `.chosen` is cleared there and these are not.

## 5. "A kept clean program gave equal bytes"

How it is shown: by the records of whole masters. The chosen master was made by the clean
`d496e64911e1`; a later run by `17516c6b44fa-dirty` gave the same sha256 of the whole file, 83008e04.
Another reader hashed both files at that time. So it was the whole master and not a window, and the
claim holds as far as the files' hashes go.
It holds by my own check too, on a kept window (`probes/bytes.py`). I hashed the master: 83008e04. Then
the light of scarab-3, filled by a clean program by the author's record, went through `finish` with
main's program of today: **0 of 14,777,856 values differ** from the chosen master, over all of the
window but its rim of 256 px. MEASURED. The old kept program itself folds no window (it has no such
command). The same window folded again by main differs in many values; that is another build's fold, and
I did not measure how much away from the cut. So the picture does not rest on the program that is gone.

## 6. The failing test on main

`test_peek_and_ask_where_no_door_is_open` of `scripts/test-bench-m1.py`, 1 of 43, on 235f12c12 with
main's programs. Its words: `Tuples differ: (1, []) != (0, ['shut'])`, and at the end `RuntimeError: a
door: socket.gethostname`. It passes on b154f3cd9 and fails since **02356f49c** (tb-find): MEASURED on
both. That merge loads scipy only when it is first used. The test shuts every door of the network
after `import bench`; scipy, loaded later, asks Windows for the PC's own name. Nothing goes out. The cure
is in the test: load what the bench loads late before the doors are shut, or let that one name through.
Without a program the test is skipped.

## 7. Questions, pages, removals

- **My thirty questions**, written before I read the ways of asking (`probes/questions.txt`): 20 of 30
  find their call among three (`fold` 6, `lost` 7, `through` 7 of 10), 9 of them called a guess. "Find
  the twenty worst spots of this merge" and "a bristle fades halfway along although one frame has it
  crisp" are told that nothing fits. The author's own thirty: 30 of 30.
- **Pages against the code**: true, but for the two sentences of 2 and the mark of 4. `lost(at='grid',
  shots=False)` takes the word and drops it in silence; the page says that it takes `size=` and `master=`
  only.
- **The first screen** has 43 lines. It names the new use of `lost`, and not that of `fold`.
- **Removals.** Twenty cures taken out one at a time in a copy (`probes/removals.py`), the lane's own 21 tests
  run on each: 12 turn a test red, 8 do not. Not caught: the deeper of two overlapping places wins; four
  nets in place of one; places of all depths joined; the second measure of the fall in depth; the 500 px
  at a cut edge; where a shifted net begins at such an edge; `judge` refusing two finishes; the refusal of
  `.written_by` on a mended merge (a second guard behind it answers the same). The made window has no cut edge and no blurred glint, so
  three of these cannot show there.

## 8. The two sheets for the owner

Both show the shot first, both are 1,374 px wide, both labels are plain, and what they show is there.
Two things to put right before they go out, and one to know:

- "The finished picture today" is of another recipe and has the glint layer and the restoration, "With this place mended" has them
  not in the place. At the glint the mend is far larger to an eye than that change
  (`own-merge.png`), so the sheet does not mislead. One line under it should say so.
- "A hair that the merge lost": its lower half was lost, the upper half is there. "Half of a hair".
- "Plane named by me" means: the author gave the plane, read from a card. So this sheet does not show
  that the call finds it. It is a small thing here: `lost(at='grid')` names that hair by itself, at three
  places along it, with planes 85, 86 and 87. DERIVED from its list.

## The list for a second round, shortest first

1. Take out "mends them all" (the print, the example, `.places` on the page), and say: look first; a
   mend at the rim of a blurred glint lays a blurred disc over a sharp one.
2. `lost(at='grid')`: ask for the finest band, rank by strength times what is gone, print the kept figure
   with its sign, keep one glint from filling the list. The line for it stands at the end of 2.
3. The mark "for this photograph only" in the print of a merge with `inside=`, and in that of `through`.
4. `through`'s page and its example: `finish(w, light=a)` first; it is exact then, and not without.
   And the record: say under which recipe the windows were filled.
5. The line for the edge: against plain circles by lot, in the place of 0.
6. Tests for what no removal turned red (7).
7. Clear or refuse `.winner`, `.sure` and `.equal` with `inside=`; refuse `shots=` with `at='grid'`.
8. `main` has moved: merging this into 235f12c12 stops at one conflict, in `scripts/test-help.py`.

## Two numbers

1. About 500 lines written by hand (counted, with the driver scripts), against 11 calls of the bench: window,
   fold, lost, through, finish, judge, drawing, seam, stack, render.held, help.
2. First result that a reviewer can repeat with one command: three and a half minutes from the start, the
   failing test on main.

# Short look at the second round

Read at `f3fb235b2`. The verdicts are for the final head, `09b5f2a94`, which has main d49309ab2 in it. Labels as above. Every reading is my own eye, no fresh reader.
Kept windows only, no fill, no whole render, one fold of a place on the card at a time.

**Verdicts.** `fold(inside=)`: MAY MERGE. `through`: MAY MERGE. `lost(at='grid')`: MAY MERGE.
Nothing is asked before the merge. What I would add afterwards stands at the end.

## 1. The line fixed in advance: PASSED

I read the author's sheets as they are (`worst-scarab-3-1..4.png`, `worst-beetle-1..4.png`), forty places on
each window, the sharp plane beside each, the rank not known. My numbers were in `out/reading-2.txt` before
I opened a key. Real is: the plane has drawing inside the circle that the merge lacks. MEASURED.

| Window | The twenty of now | In doubt, counted as not real | The twenty of the first order |
| --- | --- | --- | --- |
| scarab, third place | **19 of 20** | 1 | 1 of 20 |
| black jewel beetle | **17 of 20** | 3 | 0 of 20 |

`python -B probes/count2.py` counts it again. None of the 40 of now is the rim of a disc. The four in doubt
are places where merge and plane look all but the same.

**Untuned? Yes.** VERIFIED from the commits: the lines (48c11d1a4) name both windows as not tuned on, before
the code (8d7d528f7), and that text has not changed since. `grid.py` and `drawing.py` have not changed after
8d7d528f7, and the sheets were written after it. Tuned on: the scarab's second place and the dragonfly.

**What the blindness is worth.** The two halves of a sheet look different: a place of the old order shows a
disc. So I could tell the lists apart, though not the ranks. Hence a control of my eye (`probes/placebo.py`):
on the beetle, places 20 to 39 of the list, not on any sheet before, shuffled with twenty strong glints that
the measure says the merge holds. I called real 17 of the 20 named and 3 of the 20 held. MEASURED. So my eye
says "real" of a sound place about once in seven, and the list is still good at its fortieth place.

**How big.** On the scarab the losses are plain: a glint torn into crumbs. On the beetle most are small: a dark
bite of a few pixels, one bright point of two. Real, but nobody sees most of them without enlarging.

## 2. The lost hair

MEASURED with the lane's `lines.py` and `probes/hair20.py`, 22 lines wiped on the dragonfly.

- 22 of 22 named, 3 in the first hundred, as the author says. Two of these are in the worst twenty (they stand
  at 14 and 18), so "will not find them in the worst twenty" is right for 20 of 22.
- The other places of the worst twenty are the same 18 that stood there before I wiped anything.
- The lines' strength runs from 2 to 53 spreads of the noise; the twenty have 49 to 91.

So the order is right for what is strong, and that is points. For a hair or a line it is no order at all:
the middle one stands at about 510 of 2,461. A person who lost a hair and asks for the worst twenty gets
twenty torn glints. The page says so under Cannot. **The print does not**, and the page is offered for
"where are hairs missing".

What does work: ask near the hair. Of the places of `.all` within 150 px of each wiped line, the line is among
the first five at 17 of 22 and among the first twenty at 20 of 22. The page says "go through .all where they
grow" and shows no line for it. Two small things to add, neither holds the merge:

- in the print: "A lost hair stands far down in .all: look there near the hair."
- in the example: `[p for p in many.all if (p.x - x)**2 + (p.y - y)**2 < 150**2][:20]`

## 3. The refusal, the mark, the page

`probes/refuse2.py` and `probes/spill.py`, scarab, third place, at 3885, 1952, r = 40. MEASURED.

- **The refusal.** A merge of `fold`, `w.whole` and a plain copy of the light are all refused: "this merge lacks
  the glint layer and the restoration that the finished picture has: lay finish(w, light=merge) in its place",
  then what to do where there is no `finish.json`. Clear, and it names the next step.
- **Through finish** the window's own merge differs from the finished picture at 0 px. A mend changes 2,091 px
  by more than one step of 255 inside its circle, and none outside; what the look spreads is .12 of a step at
  the most, and nothing from 80 px on.
- **The mark** "for this photograph only, not timed, not cleared" stands in the print of the merge, in `.marks`
  of `finish`, in the print of `through`, in NAME.png.json beside its picture, in the print of `develop` and in
  the .made.toml beside its file. I looked at all six.
- **Planes**: 8 of 8, 6 of 8, 1 of 8. As I measured them. "It tells a wrong plane from 4 away on" is a little
  kind to 6 of 8.
- **Memory**: 2.2 GB for the engine, .7 to 1 GB for Python, .3 for the whole fold. As I measured them.

## 4. The sheets for the owner

Both changes are made, both are honest, the sharp shot stands at the left, 1,374 px wide.

- `torn-glint-2.png`: "In the middle a bright yellow spot came out as a broken ring; at the right it is whole
  again, as in the single shot."
- `lost-hair-2.png`: "The lower half of this hair had faded away; at the right it is back down to the leg, as in
  the single shot."

On the glint's sheet the line at the foot is small for a phone. The right picture there still has the
blotches of today's picture outside the circle: they are not the mend's.

## 5. The window filled by a `-dirty` program

One thing rests on it: the beetle's half of the line in point 1. It is a comparison of that merge with its own
planes, so whether a place is real does not depend on who wrote the program; how many faults the program of
today would leave there does. No number on a page rests on it, and neither sheet for the owner does: both are
of the scarab, whose windows were filled by clean programs. The README still says of the beetle's window
"nothing here rests on it": that sentence was of the first round and wants "but the beetle's half of line A".

## 6. Ten removals and thirty new questions

`probes/removals-2.py`, in a copy, the lane's 30 tests on each. MEASURED: 5 of 10 turn a test red.

| Taken out | |
| --- | --- |
| `only()` leaves every place in | caught |
| the note beside a picture has no marks | caught |
| a merge laid in with `bare=True` carries no mark | caught |
| a rule hides the mark of a mend | caught |
| a fifth of finest detail does not come first | caught |
| the strength forgets how much is kept | NOT caught |
| the finest band is a coarse one (2 to 4 px in place of .5 to 1) | NOT caught |
| the finest detail is that of the last pair of planes, not of the sharp one | NOT caught |
| a place may reach over the edge of the window | NOT caught |
| `through(name)` gives no card without a photograph | NOT caught without a program |

The second and third are the heart of this round. The tests of the order hand made-up numbers to it; none
draws a disc and a glint and asks which comes first. The made glint of `glint()` in the lane's tests would do.

`probes/questions-2.txt`, ten for each call, written before I read the ways of asking: **26 of 30** found
at f3fb235b2, `lost` 10, `fold` 9, `through` 7, and **23 of 30** at the final head (point 7). 10 of the 26 are called a guess. Missed: "how do I repair a doughnut shaped
glint", "give one exposure the look of the finished scarab", "drop my corrected patch into the final picture
and keep every later step", "the final has curves and sharpening, I want a plane to get exactly those".

## 7. The merge with main, and what changed since

- At f3fb235b2 a trial merge with d49309ab2 stopped at two files, `scripts/bench/__init__.py` and `help.py`, both
  the list of names. With both sides kept in a copy, two things failed: the first screen had 46 lines (limit
  45), and the search was right without a doubt at .80 (limit .82). The author found and mended both.
- `git merge-tree --write-tree d49309ab2 09b5f2a94` is clean, and main is in that head. VERIFIED.
- `grid.py`, `drawing.py`, `near.py`, `rule.py`, `judge.py`, `finish.py` and the lane's test have no difference
  between the two heads. In `lost.py` and `through.py` only the page's words differ. VERIFIED. So all that I
  measured holds. The lane's 30 tests pass there. MEASURED.

**The five phrases.**

| Was | Is | |
| --- | --- | --- |
| `lost`: "where in this window does the merge lack what the shots hold?" | "where does the merge lack ..." | true, a little wider than the call: it asks one window, as Cannot says |
| `lost`: way of asking "whole window" | gone | nothing false |
| `lost`: way of asking "search a window" | gone | see below |
| `through`: "Takes one shot, or a merge of a window, through a kept finish into its picture" | "Takes one shot, or a merge, through a finish into its picture" | true, less plain: "finish" is also a call of the bench, and "kept" told the two apart |
| `through`: way of asking "a window through a finish" | gone | nothing false |

**One change that was not named to me.** On the page of `fold` twelve ways of asking are gone too ("mend a torn
glint", "torn glint", "bring back a hair", "a mask", "mend many places" and so on). They belong to the "8 taken
out, 21 narrowed". Nothing false comes of it.

**What it cost.** My thirty new questions find their call 23 times and not 26. Newly missed: "list the places in
this window that the merge got wrong" (it names `refused`, `window`), "show my raw frame with the same colours
and contrast as the published picture", "apply the whole recipe of the kept picture to other pixels". `through`
is now found at 5 of 10. My first thirty: 30 of 30, seen data. MEASURED.

## 8. The run with a program, and the first screen

`with-a-program.py` with main's kept programs (c36fa4aae). MEASURED.

- at f3fb235b2: "11 of 11 sets well, 33 min.", no test failed, two skipped as the script says they do.
- at 09b5f2a94: "11 of 11 sets well, 37 min.", no test failed, two skipped as the script says they do.

The first screen has 45 lines at both, limit 45. The three calls are on it. The hint "(blind)" beside `judge` is
gone at the final head; `judge` still stands there, without a word of what it does.

## 9. The verdicts, for 09b5f2a94

| Call | | Why |
| --- | --- | --- |
| `fold(inside=)` | MAY MERGE | it mends, says what it is wherever it goes, and leaves the rest alone |
| `through` | MAY MERGE | 0 px of difference with nothing mended; what is not true is refused in words |
| `lost(at='grid')` | MAY MERGE | 19 and 17 of its worst twenty are real on two windows it was not tuned on |

None needs the word draft: the limits stand on the pages and I found none of them false.

What I would add afterwards, shortest first:

1. In the print of `lost(at='grid')`: a lost hair stands far down in `.all`, look there near the hair. And the
   one line that does it in the example (2).
2. The counts of this reading on the page, beside "only 2 of the worst twenty were".
3. "a kept finish" again in the first line of `through`.
4. A test that draws a disc and a glint and asks which comes first (6).
5. In the README: the beetle's half of line A rests on the `-dirty` window; line A is PASSED.

## Two numbers of this look

1. About 170 lines written by hand (counted, with the driver scripts), against 8 calls of the bench: window,
   fold, lost, through, finish, stack, develop, render.held.
2. First result that a reviewer can repeat with one command: about two minutes from the start,
   `python -B probes/count2.py`.

One slip: I began the bench's own set `whole` in the copy too, which nobody asked for. After eleven minutes I
stopped my own chain by its task number; nothing of it was left running.
