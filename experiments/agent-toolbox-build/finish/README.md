# The finish as steps that can be made again: the map

> **Status: stage A, a map. No code, no build, nothing run.** Stage B, the cut, is built:
> [cut.md](cut.md). Lane `tb-finish`, from main f215d6da5. Labels: MEASURED (by the record that is
> named), VERIFIED (read in the code by this lane), DERIVED, ARGUED, UNVERIFIED. The map
> itself has no review of its own; the cut that was built from it has: [its
> review](reviews/review-finish-cut.md).

**The question.** Somebody new makes a chosen picture again, from its merge to the finished file, with
the toolbox alone. Today nobody can. The finishes were made by programs written for each picture.

**In short.**

- 42 steps in the three finishes and the mix. A call on main makes 10 of them a step of a history. Of 6
  more it can keep only the pixels. Of 26 it keeps nothing. **None of the 42 can be laid again on
  another merge from what is written down.**
- The history is the right home for the hand work: fills, cuts, toned places. It is the wrong home for
  the outline, the look and the frame. These belong in Python, as a call of the bench beside `compose`.
  This page calls it `remake`.
- The smallest cut is the green scarab, as proposed. It shows lines (a) and (b), but it has only one of
  the five faults. The other four need the beetle. So the cut is not the end of the test.
- With `remake` in Python none of S1 to S5 stands in the way of the cut, and the setting can stay off.

## Words

- **Finish**: all that is done between the merge and the file. **Row**: one step of it.
- **Map**: an array over the whole picture that a later row reads: the outline, a wide level of light.
- **Look**: the picture's own tone and colour. In all four pictures it is not Develop's curve.
- **Chosen**: the picture that the owner took, and the merge under it. **New**: another merge.
- Places are x, y in px of the upright master. The finished scarab's px are x + 44, y - 181. The second
  beetle's are x - 100, y - 604.

## 1. Every step

*Kind*: **hand**, somebody looked and typed a place; **rule**, a program decides everywhere; **drawn**,
light that was not captured there, a debt. *Today*, on main:

- **step**: `layer` makes it a step of the history, with its mask, its mark and an undo.
- **pixels**: `layer(S, array, after='curve')` or `develop(f, name=)` keeps what came out. How it was
  made is not kept, or not in a form that runs.
- **none**: nothing. The number names the hole, in the list after the tables.

All "today" words are VERIFIED by reading `history.py`, `overlay.py`, `place.py`, `develop.py`,
`field.py`, `photograph.py` and `layers.rs`. None was tried.

### A. The green scarab, A2

Merge `scarab-unset`. Order: outline, rim, wide level, hairs, crumbs, look, file.

| | Step, and what it does | Reads besides the merge | Kind | Today |
| --- | --- | --- | --- | --- |
| A1 | Outline at full size, from colour | nothing | rule | none, H1 |
| A2 | Skirt of light off a bright rim; one stain dropped | A1 | rule | none, H1 |
| A3 | Wide level of light, 90 px | the outline **before** A4 | rule | none, H1 |
| A4 | Four fine hairs given back | A2, its skirt | rule | none, H1 |
| A5 | Crumbs found | A2; 4 typed regions, 16 typed "leave" | rule, hand | none, H3 |
| A6 | Ten crumbs filled from clean skin near by | A4, A5 | drawn | step |
| A7 | *New merge only:* held to the chosen outline | that; 2 free places | rule, hand | none, H3 |
| A8 | The look A2 | A3, A4, A6; 20 typed numbers | rule | pixels, H2 |
| A9 | Frame: the animal and 400 px round it | A2 | rule | none, H4 |
| A10 | TIFF, JPG with a seeded dither, 2,400 px copy | A8, A9 | rule | none, H4 |

- The 15 hand things are the ten crumbs, the four hairs and the stain. Only the "leave" list, the
  regions and the free places were typed. The hairs and the stain are found by a rule.
- A3 must read the outline as it was before the hairs. With the later one the pixels are not the chosen
  ones. So a row has to name *which* outline it reads.
- The frame goes 83 px past the master's edge, and is black there.

### B. The black jewel beetle, B-deep

Merge `beetle-unset`. Order: outline, fills, cuts, covers, patches, outline again, look, file.

| | Step, and what it does | Reads besides the merge | Kind | Today |
| --- | --- | --- | --- | --- |
| B1 | Outline, quarter size, with typed shapes | 5 shapes, rows, points | rule, hand | none, H1 |
| B2 | 31 strokes and crumbs filled (32 on the new) | typed places; a source each | hand, drawn | step |
| B3 | 9 cuts at the outline, to pure black | typed strokes, shapes | hand | step |
| B4 | 707 covers over loose red grains (696) | 4 typed fields; a source each | rule, drawn | step |
| B5 | Covers judged, wrong ones laid anew | **a finished picture**, first run | rule | none, H5 |
| B6 | Green patches on the shield toned (642,746 px) | a typed shape; shell near by | rule | step |
| B7 | Things at the outline whole or gone | 2 typed boxes | rule, hand | none, H1 |
| B8 | A soft glow follows its own light | B7 | rule | none, H1 |
| B9 | *New merge only:* held to the chosen outline | that | rule | none, H3 |
| B10 | Map of the orange legs, guessed from colour | B1 | rule | none, H1 |
| B11 | Light laid by hand: 7 spots, a sinking end | typed places and stops | hand | none, H2 |
| B12 | The look B-deep | B1 to B11; two typed curves | rule | pixels, H2 |
| B13 | TIFF and JPG | B12 | rule | none, H4 |

- The fills of B2 run one after another, each over what the last one left, and keep off every other
  hole. So the order is part of the step. As single layers they fit under the limit of 64, but barely.
- B4 is one step with one mask. Its 707 sources are a list, as those of B2 are.
- B11 acts inside the look, on the level of a part. A gain before the curve is another sum.

### C. The second beetle, C finished

Merge `second-unset`. No picture of it on the merge with the second read exists yet.

| | Step, and what it does | Reads besides the merge | Kind | Today |
| --- | --- | --- | --- | --- |
| C1 | Outline, with two typed undersides of thighs | 2 typed shapes | rule, hand | none, H1 |
| C2 | Two rims of the outline evened | typed rows, left and right | rule, hand | none, H1 |
| C3 | 56 strokes and crumbs filled | typed places; ways for some | hand, drawn | step |
| C4 | One cut at the rim, to pure black | a typed stroke | hand | step |
| C5 | One wing case evened towards the other | the typed seam; the level | rule, hand | none, H2 |
| C6 | Eyes darker; they and the legs keep their colour | 2 typed places, C1 | hand | none, H2 |
| C7 | The look C finished | C1 to C6; two typed curves | rule | pixels, H2 |
| C8 | Frame, wider than the animal | 4 typed numbers | hand | none, H4 |
| C9 | TIFF and JPG | C7, C8 | rule | none, H4 |

### D. The mix of the second beetle's two captures

The owner chose the mix and named a fault in it. Its last file, "mended 2", lies in that lane's own
folder and in no folder of finals. **Whether that file is the chosen one has to be asked.** It runs C's
look again, on the outline of D9 and with the cover of D8.

| | Step, and what it does | Reads besides the merge | Kind | Today |
| --- | --- | --- | --- | --- |
| D1 | The crossed capture laid on the harsh one | **a second capture** | rule | none, H6 |
| D2 | Its outline held inside the harsh one's | C2 | rule | none, H3 |
| D3 | 19 strokes and 19 crumbs more filled | typed places | hand, drawn | step |
| D4 | Small crumbs toned to their surroundings | a typed shape | rule | step |
| D5 | The look of the crossed picture | D1 to D4 | rule | pixels, H2 |
| D6 | Which light where, and the mix of the two | C7, D5: **finished pictures** | rule | pixels, H5 |
| D7 | Detail under 12 px from whichever shows more | C7, D5, D6 | rule | pixels, H5 |
| D8 | One cover at the seam made again, in both captures | a typed place and way | hand, drawn | step |
| D9 | One bite in the outline filled; two rims followed | a typed shape; D1 | hand, rule | none, H1 |
| D10 | TIFF and JPG, in C's frame | D7, C8 | rule | none, H4 |

- D4 hides grain with the dust. The record says so. It is not *drawn*, but it needs more than *toned*: a
  debt of its own, "small bright grain taken off by a rule".
- `stack([a, b])` of the bench measures how D1's captures lie and writes it down. It is close, and it is
  no step. Its fit is not the one of the chosen file, so it would not give the same pixels (ARGUED).

### The count

| | steps | step today | pixels only | none |
| --- | --- | --- | --- | --- |
| A, scarab | 10 | 1 | 1 | 8 |
| B, beetle | 13 | 4 | 1 | 8 |
| C, second beetle | 9 | 2 | 1 | 6 |
| D, mix | 10 | 3 | 3 | 4 |
| all | 42 | 10 | 6 | 26 |

### What would have to exist

- **H1. A map of the whole frame as a named row** (11 steps). `field(S, name, array)` keeps such a map,
  and not how it was made or from what. A function of a layer sees a window with a margin, never the
  whole.
- **H2. A look of its own** (7 steps). Code after the curve gets the curve's picture and no linear
  light: `p.light` is an error there. Code before the curve gets the light, and its result then goes
  through Develop's curve. A look needs linear light *with the hand work in it*, the maps, and no curve
  after it.
- **H3. What a row must remember of the chosen picture** (4 steps, and all fills): the source of a fill,
  a map of what was covered or toned, the outline, the list of what was found and left alone.
- **H4. The frame and the files as rows** (6 steps). `S.frame` keeps a frame, black past the edge too,
  but outside the history. The JPG's dither is nowhere.
- **H5. A row that reads a finished picture** (3 steps).
- **H6. A second capture as a named input** (1 step).

Two more facts, for all of them:

- **A layer before the curve is rounded.** It is kept with 16 bits over the range of its tile (VERIFIED,
  `history.py`, `_write_layer`). A look that is worked out from it can differ by a code from one worked
  out from the fill itself (DERIVED). A layer after the curve comes out to the code, in SDR only.
- **The text is kept, the program is not.** A step keeps up to 20,000 characters of its own function,
  not of what that calls. `again=` in another session wants the function handed over. Every program of
  the scarab and the beetle is in Git as it ran (compared by this lane), but spread over two folders and
  three.

## 2. What goes wrong on another merge, and which check catches it

The faults and places are MEASURED in [qf-curefinals](../../quality-fixes-2026-12-18/qf-curefinals.md),
section 3. The limits below that are marked * were used there. The others are proposals.

| | What went wrong | The check | Its home |
| --- | --- | --- | --- |
| 1 | 9 of 31 fills took another source | The source is the kept one | the row |
| 2 | Covers bit into a line, a clump, a flake | No px off the chosen covers, grown by 2* | the row |
| 3 | Toned patches were no longer known | Each chosen patch is asked again; only darker* | the row |
| 4 | The outline let in soft light | Not over the chosen outline, grown by 2 px* | the row |
| 5 | A guess about legs flipped a whole piece | The chosen map holds, but for named places | the row |
| all | The light moved where the merges' did not | Smooth light, over 0.35 stops* | a call of its own |

And three that the five do not name:

- **6. Is the thing still there?** The light of the fill's box and 14 px round it, new against chosen:
  within 1 px, and likeness over 0.97*. MEASURED there: all 50 pass, and 51 of 51 laid 12 px off fail.
  The first test of that round, COVERED, passed many of these. It must not come back. Home: the row.
- **7. Were the same things found?** The crumb finder found an eleventh crumb on the new merge
  (1667,4568), and it was the animal's own. A finder's list is held to the chosen list. A thing more or
  a thing less is named, and not filled, until somebody says which. The same for the four hairs and the
  stain. Home: `remake`.
- **8. Which row runs again?** A row whose input changed runs again, and so do those after it. Home:
  `remake`. `again=` does this today for layers that lie over each other, by their boxes.

**How a check speaks.** A row that fails is not laid, and the file is not written. The answer names the
row, the place and the number. Somebody looks, and then says so: `let={'outline 4472,6891': 'a pale
crook, whole now'}`. The words stay in the file's record. The two free places of the scarab, its
eleventh crumb and the feeler's joint of the beetle (4180,1335) are such words, nothing else.

**What a finish has to keep of the chosen picture**, so that the checks work when its merge is gone: the
sources; the light round each fill; the outline, the covers, the patches and the legs as maps; the
lists; and the merge and the picture at an eighth of their size, for the light that moved.

**Where this leans on the judge.** The light that moved is a net with false catches. On the last
pictures it still named 3 places on the beetle and 27 on the scarab, and the eleven looked at were
right. So it gives a list of places and refuses nothing. (It is not built: stage B compares only the
outline and the fills.) The list can go to the bench's own call, with the kept windows as the shots:
`judge(out, {'chosen': old, 'newer': new}, shots=windows, picked=[...])`, `python scripts/bench judge`.
Its page says in its first lines that a deck judges truth to the single shots, and that nobody should
choose a finish by it. So here it can say one thing only: whether the **merge** under a place changed
for the better. Whether the finish fits there, or looks right, it cannot say. A person looks.

## 3. What stands in the way

The setting is `STREHL_EDIT_HISTORY`. S1 to S5 and R6 to R8 are in the record of [part
b](../p2b/README.md#owed).

| | In the way of the cut? | In the way of the hand work as layers, setting on? |
| --- | --- | --- |
| S1, marks of a rule under a function | no | not by the code: see below |
| S2, debts through a function | no | **yes**: every look reads the fills through one |
| S3, words that help nobody | no | goes with S2 |
| S4, `again=` of the same photograph | no | **yes**, where a whole picture is a layer |
| S5, no record for code after the curve | see below | **yes** |
| R6, a module or a second capture unseen | no | **yes for D**: the mix would not say *mixed* |
| R7, no sentence in *Allow layers* | no | no |
| R8, a damaged history refuses the export | no | no: it is loud, and *Read again* ends it |

- **S1 seems mended on main** (103987971 and d61f2331f): the marks are collected when the code is made
  (VERIFIED by reading). The reviewer's own case was not run again, so it stays open until it is.
- **S5 holds with the setting off too.** `remake` can write its own record and pass it by. The mend is
  small and belongs to `develop`. It changes a record that main writes today, so it is a change of its
  own, and not a silent one in the lane that promises main's bytes.
- **Not on any list: the kept merges of the scarab and the beetle have no record beside them.** Only the
  newer two of the second beetle have one. The switches of the others stand in a `run.json`. So the
  bench cannot know that these merges are not cleared. The finish must be told, or line (d) sheds the
  merge's own debts without a word.

## 4. The lines

Fixed here, before any code. Each says what must fail it. "0 px" is px of the finished TIFF and of the
JPG, all of them. The colour profile holds a date, so files are not compared by their bytes.

**(a) Made again.** From the kept merge and the finish alone, the chosen file comes out: 0 px differ
from the folder of finals. *Bettered:* every kept picture and every kept layer is taken away first.
Otherwise a copy of the old pixels would pass, and prove nothing.
Must fail: the look with one number changed by a hundredth; one crumb left out; one source moved by 12
px; the new merge. Each has to differ.

**(b) On the new merge.** The finish gives the second read's file: 0 px differ, or each difference has a
row, a place and a reason.
Must fail: the same with the scarab's outline not held (A7 off). At least 4680,5091 must differ.

**(c) Each fault is caught by a check.** With one mend taken out at a time, `remake` stops at that
place:

- 1: names the fills whose source changed, 9 of 31, with 2625,6819 and 5136,7947 among them.
- 2: names 5377,5073 and 5420,5899 and 867,4928.
- 3: names 5087,3471 and 2085,2882 and 3785,3513 and 2595,3102.
- 4: names 2975,1466 on the beetle and 4680,5091 on the scarab.
- 5: names 5940,6446.
- 6: names each fill laid 12 px off, all of them. 7: names 1667,4568.

*Bettered:* it must not cry wolf. On the chosen merge no row stops. On the new one, with the mends in,
only what is listed in section 2 as somebody's words. Must fail: a check that always stops, and one that
never does. Both are run.

**(d) No debt is shed.** The record of the file names every hand row and every drawn row, with its count
and its share of the animal, and the merge's own debts. The hand things: 15 on the scarab, 40 on the
beetle.
Must fail: a row whose mark is taken out of the finish. `remake` refuses a row that changes light and
has no mark. And a program that opens a file which no row names is refused.

**(e) Somebody new.** With the pages only, they do (a) for one picture, and say what they wrote by hand.
Wanted: one call, no line of their own arithmetic, 0 px. *Bettered:* they then take one crumb out again,
and lay the finish on the new merge and say what it asked them.
Must fail: another newcomer with the same task and main's pages of today. If that one reaches 0 px, the
test asks for too little.

**(f) Memory.** Every whole-frame row stays under 2.5 GB, by the guard and not by a look at a meter. By
the logs of that round the hand programs peak at 2.5 (the beetle's fills), 2.4 (hairs) and 2.1 GB (the
scarab's look), each in a process of its own (MEASURED there). So a whole-frame row gets its own
process.
Must fail: the hairs with the guard at 2.0.

**(g) With the setting off, main's bytes.** The desktop byte for byte, and the bench's own tests and
pages. Must fail: the same comparison with the setting on.

**(h) New: an undo is local.** The scarab with one crumb taken out differs from the chosen file only
within 50 px of that crumb. Must fail: the same with A3 made to read the filled light. Then the wide
level moves round the crumb.

## 5. The home, and the cut

**The history is the wrong home for most of it.** Plainly, by kind:

- **Hand work: the history is right.** A fill, a cut or a toned place is a change that a person can
  switch off, with a mask and a mark. It is good under any look, Develop's own too.
- **The outline and the maps: wrong.** They change no pixel. They are answers that later rows read.
- **The look: wrong.** As a layer it is a flat picture over everything: 361 MB a version, absent from
  HDR, and deaf to every slider and layer under it.
- **The frame and the files: wrong.** They are what `develop` and `compose` write.
- **Order and inputs: wrong.** A history is a line of what was done. A finish is a list in which each
  row names what it reads, and A3 reads an outline that A4 has replaced.

So a finish is **a list of rows beside the photograph's other notes in the bench's own store**, and its
programs lie in Git in one folder. A row has: name, kind, mark, program with the hash of its whole
folder, its numbers, the rows and captures it reads by name, its typed places, what it keeps of the
chosen picture, and its check. The design has this already: "The recipe is one text file beside the
photograph. `run(S)` makes the picture again." The word `run` is taken by the help, so:

```python
remake(S, 'green-scarab-a2', out='again.tif')            # the merge it was chosen on: 0 px differ
remake(S2, 'green-scarab-a2', out='new.tif', let={...})  # another merge: every row is asked first
remake(S, 'green-scarab-a2', without='crumb 4', out=...)  # one thing less
```

None of this is built. When a hand row is laid into Strehl's own Develop, it goes in as a layer, with
the same mark and the same check. That is the bridge to the history, and it comes last.

**The cut, for the green scarab alone:**

1. `remake`: rows, inputs by name, own process for whole-frame rows, the guard, the record with its
   marks.
2. The scarab's eleven programs, and the one that holds the outline, in one folder, *as they are*. No
   outline or crumb finder for every animal yet: whoever tidies them first loses the pixel that proves
   the way.
3. Checks 1, 4, 6 and 7, the words in `let=`, and lines (a), (b), (d), (e), (f), (g) and (h). Line (c)
   for 4, 6 and 7 as they happened, and for 1 with a source moved on purpose.

**What the scarab cannot show:** faults 2, 3 and 5, and fault 1 as it happened. Its fills found their
sources freely on both merges, and no record says whether any of them changed. The first run will tell.

| After it | What | Rounds |
| --- | --- | --- |
| The cut | above, with the review and its mends | 2 |
| The beetle | rows that read a picture (H5), checks 2, 3, 5 and the net; the rest of (c) | 2 |
| The second beetle and the mix | a second capture by name (H6), and R6 for it; marks for D4 | 2 |
| The bridge | hand rows as layers of the history; S2 with S3, S4 and S5 before it | 1 to 2 |

A round is one hand-back with its review. After the beetle the parts that both used go up as calls: the
outline, the crumb finder, and the fill, which is most of what `retouch` was to be. Only then does the
work serve an animal that has no program yet. That is the larger gain, and two pictures are the least on
which it can be judged.

**What could make this wrong.** 0 px hangs on the versions of the libraries: OpenCV 4.13.0, NumPy 2.4.4
and SciPy 1.17.1 stand here now. The finish keeps those numbers and says when they changed. The mix can
be made again only while both its merges are kept. And no program was run for this page: that the old
scripts still reach 0 px is that round's word.
