# The sharp planes near a place: what was built, and what it measured

Lane 6 of the toolbox's plan. Python only; no line of the engine was changed, and none had to be. The
lines that say when it is done were written first: [done-lines.md](done-lines.md). Kept windows and
whole renders were only read. No place was filled and nothing was rendered whole.

## The calls

| Call | What it does |
| --- | --- |
| `fold(w, inside=(x, y, r))` | finds the few planes that are sharp at a place, has the engine merge those alone, and lays that into the whole merge. A list of places, a mask, `(x, y, r, plane)` and the answer of `lost` are taken too; `into=` names another merge to mend. New file `near.py` |
| `lost(w, at='grid')` | asks a whole window where the merge lacks what the planes hold. The answer is places, which `fold(w, inside=it)` takes. New file `grid.py` |
| `through(finish, on=S)`, `.lay((w, light, inside), ...)` | the finished picture of a kept finish, and the same with a single shot, a merge or a mended place in it. New file `through.py` |
| `judge(...)` with two of those | the cards' single shots go through the same finish |

`fold(planes=)`, `drawing`, `seam`, `judge`, `remake` and `finish` were there and are used, not
copied.

**How it finds the planes.** Fine drawing is what two planes that follow each other share, for they
share no noise: the measure of `drawing`. The best pair is the one that shares most and is gone ten
planes away. A plane beside it belongs where it draws .9 of what that pair shares, three planes to
nine. The first form took planes down to a half: nine planes were merged at the torn glint, and .6 of
its drawing was kept. With .9 it takes four.

**The edge.** A ramp 2 px wide. It runs inside r, by up to 12 px, along the line where the two merges
differ least. Where places overlap, a pixel belongs to the one that it lies deeper in. What a mend
took of drawing that the merge had held is given back, where the places came from `lost`.

**A finish is not told what is laid in.** All rows but the last run once, and what the last one reads
is kept. Then the last row runs again, unchanged, over a copy of that light. Nothing in `through.py`
knows the scarab. It was run on that one finish and on the made one of the tests; the beetle's finish
was not tried.

## What the pictures rest on

- The whole render of the scarab that the finished picture is of (sha 83008e04) was written by a
  program whose version ends in `-dirty`, `17516c6b44fa-dirty`, and that program is not kept. A clean
  program that is kept (`d496e64911e1`) gave the same bytes before. VERIFIED from the records.
- The scarab's windows and the dragonfly's were filled by clean programs that are kept
  (`4a4f8f8e2c1e`, `3b8b01912771`). The beetle's window was filled by `1fd75c77b23c-dirty`: nothing
  here rests on it.
- The places were folded by the clean program of main, `dd47e97d3`. So each fold is of another build
  than the fill, and each says "for a look only".

## Line 1: the torn glint. FAILED at one figure of four

`python -B glint.py 40`, and once more with 32. MEASURED.

| | Must fail: today's merge | Must fail: planes 116 to 120 | One call, r = 40 | One call, r = 32 |
| --- | --- | --- | --- | --- |
| a: green light over plane 140's, .85 to 1.15 | .48 fails | .84 fails | .98 | .98 |
| b: drawing kept, .8 or more | .08 fails | .02 fails | .93 | .67 fails |
| b: drawing alike, .9 or more | .29 fails | .04 fails | .97 | .82 fails |
| c: middle step at the edge, at most what is beside it | | | .021 against .000 FAILS (14 pieces) | .002 against .000 fails (6 pieces) |
| d: values that differ over 4 px outside | | | 0 | 0 |

No plane was typed: it took 138 to 141 of 182. Planes 116 to 120 are the ones that the merge had
wrongly chosen; at r = 32 they pass (a) with 1.10, for a blurred glint has as much light, and they
never pass (b). With `glint=2000` two pieces could be judged and with 60000 fourteen, so (c) is read
at 60000, as the lines say.

**Why (c) fails, and what it is worth.** Half of the pieces "beside" the edge lie inside the place,
where the merge and its reference are the same numbers. So the middle of `.beside` is 0 by
construction, and any step over 0 fails. That is a fault of the figure that I set, seen only when it
ran, and it stays as it was set. A plain circle would have passed it, with a middle step of -2.1 %: by
its sign alone. The step at 1 piece in 10 says more: 64 % with the circle and 33 % with the edge that
goes where the two agree, at r = 40. By eye, on the crops at 3:1, no edge is seen. ARGUED by me, not
read blind.

## Line 2: hairs that are lost. FAILED at three figures, and one control is short

`python -B hairs.py scarab-2` and `python -B hairs.py dragonfly`: 24 hairs in each by lot, seed
20261227. Then the same with a new lot, seed 20261228, for the measure was changed after the first
look at the first lot. MEASURED.

| | Asked | Scarab | Dragonfly | Scarab, new lot | Dragonfly, new lot |
| --- | --- | --- | --- | --- | --- |
| first: hairs named on the merge before planting | 0 of 24 | **9** | 0 | **8** | 0 |
| first: empty places named (shams) | at most 1 of 24 | 0 of 24 | 0 of **4** | 0 of 24 | 0 of **6** |
| a: planted hairs named | 24 of 24 | 24 | 24 | 24 | 24 |
| first: still named after a mend with planes 12 away | 20 or more | 24 | 24 | 24 | 24 |
| b: named after one mend of all that was found | 0 of 24 | **2** | 0 | 0 | 0 |
| c: new places on the mended merge | 0 | **1** | **3** | 0 | **3** |
| told besides: height of a hair after the mend, the middle one | | 1.00 | .99 | 1.01 | .98 |
| told besides: places on the real merge, before and after | | 1,545, 229 | 2,476, 241 | 1,545, 230 | 2,476, 241 |

Bold is a figure that misses its line.

**The hairs that were named before they were planted.** The scarab's merge really lacks drawing at
many places, and a hair that was drawn by lot may stand on one or beside one. Of the nine of the first
lot I looked at the numbers of each: about five stood on a loss of their own (one was kept at .35),
the others lay within reach of a loss next to them. So "named" is weak evidence at those nine places.
On the dragonfly, where none was named before, all 24 were named after the planting, in both lots.

**The two that stay named** (scarab, first lot). One has a place of another depth 16 px away, plane
101 against its own 92. The other lies 11 px from a new loss: a weak line of plane 69 that the mend
with plane 78 took. **The new places** are all of that second kind, kept .15 to .50.

**The empty places on the dragonfly are too few.** The rule found 4 and 6 of 24, though the limit on
the noise was raised from 1.5 to 2.5 times. The control says little there, and the line asks for 24:
that is short of it too.

**What changed between looks.** The first form had cells of 20 px. On these same first lots it named
24 and 22 of 24, left 3 and 0 named, and made 4 and 3 new places. Two of its misses were cells whose
drawing did not fall off in depth by the weighted measure. So the cell became 16 px, a second measure
of the fall was added, and what a mend took is given back. The first lots are therefore seen data; the
new lots are not.

## Line 3: a shot beside the finished picture. PASSED

`python -B shots.py deck`, a fresh reader who got 44 cards and nothing else, then `python -B shots.py
count answers.json`. 24 places by lot on the scarab, seed 20261227. MEASURED.

| | Asked | Measured |
| --- | --- | --- |
| first: the merge's own light over three windows, through the finish | 0 px differ | 0 px |
| first: by numbers the wrong plane is farther from the shot than the right one | 12 of 12 | 12 of 12 |
| a: the wrong plane reads farther than the finished picture | 11 of 12 or more | 12 of 12 |
| b: the right plane reads farther | 1 of 12 or fewer | 0 of 12: it read nearer at 12 |
| c: the hidden checks | passed | 4 of 4 of each kind that counts |

"By lot on the animal" was drawn from the places where two planes hold drawing, for elsewhere no plane
is the right one. done-lines.md does not say so. A plane 12 away is badly blurred: this is an easy
question, and says nothing of a plane 2 or 3 away. That the right plane reads nearer than the finished
picture everywhere is expected too: it is one shot against its neighbour, and the finished picture is
a merge. The reader named faults of the finished picture there, in its own words: rings in bright
spots, a hair that breaks off and turns pink, smears in a pale band. The added grain was seen as
nearer at none of 4.

## The two pictures for the owner

`python -B owner.py glint` and `python -B owner.py hair`. Each shows the sharp single shot, the
finished picture of today and the same with the place mended, all through the finish of the green
scarab, 150 px of the picture at 3:1. They are not in the repository. The hair was found by the blind
reader of line 3, who said of the finished picture that it breaks off at its lower end and turns pink.
Its plane, 87, was named by me, from that card. At the glint nothing was named but the place.

## Is it found by somebody who asks

[questions.txt](questions.txt) holds ten plain questions for each of the three. `python ask.py
../near/questions.txt` in the folder `find`: 16 of 30 found among the first three before their ways of
asking were written, 30 of 30 after; 14 of those are called a guess. MEASURED, and weak: I wrote the
questions first and the ways after, and knew them both.

## The tests

`python scripts/test-bench-near.py` holds the calls on a drawn window, 21 tests. After the merge of
main `98fa137cc` two things fail, and both fail on that main too:
`test_peek_and_ask_where_no_door_is_open` of `test-bench-m1.py`, and the examples of `price` and
`lies_on` in `test-help.py Examples`, whose last line gives no picture where the test wants one.
VERIFIED on a copy of main.

## What is weak

- **Two depths in one place.** A place takes the planes of what is drawn most strongly in it, and what
  lies at another depth there is blurred. It happened at the owner's hair: with one circle of 40 px
  the hair came back, and a blurred oval stood on the body beside it. Five small places along the hair
  do not do it. The page says so; the call itself gives no warning. What a mend took is given back
  only where the places came from `lost`. `lost` asks after the depth that is drawn more strongly in a
  cell and is silent on the other one.
- **`lost` names much.** Over a quarter of the cells that count on the scarab's window. The clamp and
  the glints of that merge are known to lose drawing, but how many of these places a person would call
  a fault was not counted. The edge of a wing over a body is among them by its nature. Look before
  mending all.
- A mend is a merge of three to nine planes: it has more grain than what lies round it. That was not
  measured here. The edge line was judged by `seam` and by my eye, and by no blind reader.
- 500 px along each cut edge of a window are not judged. On the scarab's first window that leaves 804
  x 1,004.
- `through` leads a shot to the master's colours by one matrix and without the glint layer and the
  restoration. The finish's outline and its wide level of light stay those of the finished picture.
  For the same reason a mended merge that is laid in so has neither: `finish(w, light=a)` first gives
  both.
- Every fold here is by another build than the one that filled the window. The engine says so each
  time.
- A mend of a whole window is slow: one merge for each set of planes, 60 to 98 of them, each a copy of
  those planes on disk. A whole run of `hairs.py`, with several such mends, took up to half an hour
  beside other work on the PC. That is no timing.

## Written by hand, because no call existed

- Choosing hairs by lot: a finder of lines over all planes, and the height across a line (`hairs.py`).
- Planting a loss: the least of all planes, or smoothed light, in a narrow shape along a line
  (`hairs.py`).
- Places where the shots hold nothing, for the sham lines (`hairs.py`).
- The better neighbour of the plane that a card shows, and a plane 12 away, for 24 places
  (`shots.py`).
- How far two finished squares lie apart after a blur, by numbers (`shots.py`): `judge` gives no
  numbers of finished files.
- The picture for the owner in three columns (`owner.py`): `sheet` takes no picture of `through`.
- The green light in a mask against that of one plane (`glint.py`).
- Reading which program filled a window and wrote a render, and hashing the programs to match them: 35
  lines that are not kept.
- A contact sheet of lost hairs to choose the owner's second place from: not kept.
