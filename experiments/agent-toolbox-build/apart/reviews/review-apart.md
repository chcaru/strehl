# Step P6, `compose` pulled apart: an independent review

2026-12-29, of head 6701e7cdf. The reviewer did not build it. Main was not merged in. Probes lie in
[review-apart/](review-apart/), with what each prints in its first lines; `common.py` says which
variables they want. All ran on made photographs, with the two programs of main 9deea64dc. The full-size
run and the quarter-size run were NOT repeated.

## Verdict

**MERGE AFTER MENDS.** Lines A and B hold: no page was found that is another picture than the history's
answer. Four mends come before the merge. None of the faults changes a photograph.

| | |
| --- | --- |
| To be mended first | 1 to 4 below, each a few lines and a test |
| At the merge | The figure of the search must be at least main's own; now it is .929 against .935 |
| Told as open | a healthy history without a page; the clauses no test holds; an editor opens the file; layers on a real photograph |
| Does not bar | H's twin: the miss is the measure's |

## The mends

**1. A page that can no longer be opened.** MEASURED, `later_hold.py`. A step is switched off on a page.
Later the photograph's person holds a place that this step touches. Now `compose(S, 'p')` is refused,
with or without `S.steps()`, and so is the picture. The words are "was not switched off, and nothing was
changed", which is untrue there. With two such steps not even an old `c` can switch either on again:
each is refused for the sake of the other. The only way out is to delete the page's folder, by hand.

- Cause: `Composition._open` asks `steps.refused` at every change of the page.
- Mend: ask it only when the set of steps that are off has grown. The picture may go on refusing, and
  names the way out: "lay it again: `c.pane('calm skin', S.steps()[1])`".
- Test: a step off, then a hold on it, then `compose(S, 'p')` opens and the step goes on again. The same
  with two.

**2. A path can go out in a layered file.** MEASURED, `paths_told.py`. Line J says that nothing is told.
`_no_path` is asked only for the notes, not for the rows of the table, and it stops at the first space.

| Given | In the file |
| --- | --- |
| a render of `merges=` whose record has a switch with a file as its value | the whole path, twice |
| an owed line that names a file in a folder with spaces | the drive is gone, the rest of the path stands there |
| `file:///D:/...` | "fila file of this PC" |

The set for J searches a page without `merges=` only, so it stays green.

- Mend: run every text of a row through `_no_path`, and let a path end at a quote, a comma, a semicolon
  or the end of the line, not at a space. Where that takes a word too many, nothing is lost.
- Test: a render with such a switch, in a folder with a space, searched for as line J searches.

**3. The person's crop is seen by the second page and not by the first.** MEASURED, `crops.py`,
`crop_export.py`. The settings file holds a crop, as the desktop writes it. The first page that a script
begins is 600 x 900 and uncut, and it stays so in every later run. `develop(S, out=)` of main gives 630
x 420. A page begun after any `develop` in the same script is 630 x 420 and equal to that export, 0 off.
The page that is uncut does not say so.

- Cause: the crop goes to `S.frame` when the settings are first read, and `compose` takes its size
  before that.
- Mend: read the person's settings (`develop.persons(S)`) at the head of `steps.of`.
- Line A is not broken by its own words: its export is "without a frame".
- Told only, no mend asked: `S.frame` changed after the page was begun does not change the page's size.

**4. `panes` calls a changed file unchanged.** MEASURED, `editor.py`. Planted one at a time in a layer's
record, as the
published layout has them. psd-tools sees the fill opacity, both vector masks and the three other kinds of
layer. The planted effects are the key with empty data, so no reader can show them.

| Planted | `.odd` | `against` |
| --- | --- | --- |
| effects, the old key `lfx2` | told | told |
| effects, the newer keys `lmfx`, `lfxs` | nothing | nothing |
| fill opacity 30 in 100, `iOpa` | nothing | nothing |
| a vector mask, `vmsk`, `vsms` | nothing | nothing |
| a layer that is a curve, a brightness or a colour | nothing | nothing |
| the flat picture alone | not asked | nothing |

- Mend: one list of keys and words in `psd.py`. Better still, name any key that is not known to be
  harmless. And `against` compares the flat picture's hash, or says that it did not look at it.
- Test: the table above.

## The lines

| Line | Verdict | What was made to fail it, or why not judged |
| --- | --- | --- |
| A flat is the export | Met | `fuzz.py`: 241 histories, not one pile with other settings than are offered. A crop: mend 3 |
| B a step off is a real undo | Met | `fuzz.py`: 848 answers, 0 that differ |
| C a second program | Met | `foreign.py`: psd-tools on 7 files, 0 dots off |
| D flat is today's page | Met | The author's test, run again; `test-bench-compose.py` unchanged in outcome |
| E read back | Met | The author's test, run again |
| F what was changed | Met as written, too narrow | `editor.py`, mend 4 |
| G straight | Met | The author's test, run again |
| H turned, the sum | Met | The author's test, run again |
| H, the twin | Met once the measure is right | `twin_exact.py`; 2 degrees off fails it |
| H2 | Met | The author's test, run again with Edge; and Pdfium at the exact scale: +2 degrees is 111 to 246 times worse |
| I threads | Met | The author's test, run again |
| J nothing over, nothing told | **Not met** | `paths_told.py`, mend 2. The half "nothing over" is met |
| K a reader with only the file | Not counted | The root's to arrange. Of the file itself: below |
| L a history that is not whole | Met | Refused in words in every case; `fuzz.py`, `limits.py`. Mend 1 is a case it does not list |
| M a switch of the merge | Met | Clause `merge-size` taken out: red |
| N taken over | Met | Three clauses taken out one at a time: red |
| Memory | Met on this head | 23.1 to 29.6 bytes a dot, bound 40; three steps 186 MB, nine 187 MB |

**What B's "real undo" means.** It is the history's own replay, and not a render on which the step was
never done. Develop does run again with the settings that remain, so sliders, Relief, heals and masks
are what they would have been. A layer keeps the dots that it was given. MEASURED, `b_means.py`, against
the same photograph on which the step was never done and all others were:

| Pile, step off | Dots that differ, of 540,000 | Most, of 65,535 codes | Does the page say so |
| --- | --- | --- | --- |
| two, the heal | 0 | 0 | It says that step 6 may be out of date |
| two, exposure | 7,200 | 3,750 | Yes, with the call that makes the layer anew |
| one, exposure | 2,800 | 2,271 | No. The layer came as an array, so the history cannot know |

So the author's line is true of `undo`, and the README should say this sentence of B: "as `undo` gives
it; a layer keeps its dots". It is main's way, and no fault of this step.

**The fuzz.** `fuzz.py` makes histories by chance, of 3 to 11 acts: sliders, layers, regions, Relief,
heals, groups, the person's steps, undos and holds, limits, another agent, another program that writes
the settings. For each it holds the page against what is offered, and every step off, and pairs, against
the real undo on a copy. 241 histories, 848 answers: 448 times the same settings, 400 times both refused
in the same words, 0 times anything else (MEASURED). It compares the settings that Develop is given, not
dots; that the same settings give the same dots is the author's test at A and B. Layers on photographs
without a settings file were not among them.

**`_of_no_place`,** the first of the author's own doubts: no history got through it that should be
refused. The history itself is asked first and refuses what is spoilt, what is a stranger's and what
lies in a wrong place (`crops.py`). A line whose check is wrong is handed on as it is. The two seeds
`placed` run on it.

**Found by the fuzz: a healthy history without a page.** MEASURED: 10 of the 241, and all ten have a
hold. Two ways lead there. One: its person takes back a step of the person's own, and holds a place that
a later step touches. Two, `limits.py`: a step lies beyond a limit of its person, and that person holds
a place that it touches. `offered` answers, and leaves the step out. The page cannot: it takes steps
back on a copy, and the hold refuses that. Then `S.steps()` says "what stood before the first of them
cannot be read", or it answers and the page raises LookupError. There is no wrong picture, so line L
holds. The words do not name the cause. Told as open: a person who holds places and takes back steps
will meet it.

**H's twin.** The bound is right and the drawing is right. **The miss is the measure's.** MEASURED,
`twin_exact.py`. The page is 2141 dots high. The reader's `render()` rounds up to 2142 and stretches the
page to fit, so what lies lowest is up to one dot off. Drawn by the same Pdfium with the exact scale:

| View | As the test draws | Exact scale | 2 degrees off, exact |
| --- | --- | --- | --- |
| (52, 8) | .000547 | .000278 | .032131 |
| (-30, 20) | .000404 | .000221 | .054426 |
| (0, 35) | .001348 | .000345 | .038426 |
| flat | .001898 | .001356 | |

All three turned views are under .0005, no bound moved. `full()` never showed it, for it is 1500 dots
each way. It does not bar. The set should draw with the exact scale and then assert the twin. The flat
plate stays above the bound. It is main's `.pdf` and an open item of P5.

**K.** psd-tools is a fair reader. It is MIT, and shares no line with the bench. `foreign.py` gave it
what the author had not: `.psb`, 16 bits, a turned page and pile two. Seven files, 58 layers. Names,
order, folders, places and dots were equal, and so was the flat picture. Laid over each other by
psd-tools they give the flat picture to 2 of 255 (MEASURED). Two items of the author's list are closed
by this: a foreign reader at 16 bits, and of `.psb`. Still open: psd-tools forgives what an editor may
refuse, and says nothing of how an editor shows the layers, their colour profile or their names. Only a
person with an editor can say that.

## Tests that say nothing

The sets on this head, one at a time, with the two programs (MEASURED): apart 54, panes 31, compose 67,
history 77 (1 skipped), all OK.

Then clauses were taken out in a copy of the tree (`mutants.py`; 38 clauses). Those that I expected
nobody to hold went out together: where the whole set stays green, no test holds any of them. "Green"
below means the whole set of the file.

**Held, red without them (15):** a history that is read only; the refusal of an `undo` that goes out;
the page's own refusal; changed since; all or none; the roll-back; the kept pixels that are gone; a
render of another size; the guard of closed places; a source that nobody can say; rows by dots and
place; what is off is told; and one or both of the two ways of reading a history up to a line
(`whole-first`, `is-it-want`, taken out together); and the word that a layer still shows what was there
before (`late`).

**Held by no test (22). What is lost is ARGUED:**

| Clause | What is lost without it |
| --- | --- |
| `no-program`: a history lies there and its program does not | **A refusal.** The page would show the settings file as if there were no history |
| `paths`: `_no_path` over the notes | **A path goes out.** The search of line J never plants one |
| `others-step`: a step of another photograph on this one's page | **A refusal** |
| `odd-told`: a mask, an effect, a cut layer | What `against` says of an editor's work. No test reads `.odd` at all |
| `group-told`, `other-size`, `other-view`, `folder-opacity`, `folder-hidden` | More of what `panes` says of a changed file |
| `table-form`: a table that is not of our form | A strange table would be read as ours |
| `zip-diff`: rows packed as differences | The dots of such a file would be wrong without a word |
| `frame-out`: crop and plate taken from the settings | A crop would be made twice |
| `step-frame-key`: the frame in a step's key | A step would show the old frame |
| `old-sheets-off`: a sheet that the last run did not name | It would lie on the page still |
| `group-is-a-pane`, `pane-is-a-group` | A group and a pane of one name |
| `no-place-check`, `no-place-stood` | Nothing today: the history was asked before. A second fence, untested |
| `taken-away`, `lowest-off`, `order` | A word, or the order in which sheets are listed |
| `still-on`: only steps that are still on are taken over | Nothing seen: `since` refuses before it |

`flat-length`, the length of the flat picture's data, is green in the 8 tests of the class that line F's
wrong lengths are in; the whole set was not run for it.

None of these can write where it must not, or change a history. The first three guard a refusal or what
is sent to others, so each of those wants a test with the mends. The rest is told as open.

## Harm and refusals

- The new code writes in three places: the page's own folder, `BENCH_STORE/tmp`, and the file that is
  asked for, first as `.part`. The first two go through `closed.folder` or `closed.keep`, the third
  through `closed.refuse` and `closed.named` (VERIFIED by reading). The one `rmtree` takes the folder
  that `mkdtemp` has just made.
- The photograph's history is written by `take_over` alone, by the real `undo`. All else asks a copy.
  One line more comes from asking, as with main's `S.history()`: where another program changed the
  settings, that is written down.
- `history.py` differs from main by one added page function and nothing else (VERIFIED, `git diff`).
- `test-history.py` as it is meant to run: 77 tests, OK, 1 skipped. With `STREHL_EDIT_HISTORY=on` in the
  shell it fails 5 here and **the same 5 on main** (MEASURED). So it is main's, and the tests': where
  they mean "off" they do not take the variable away. No fault of this branch, and none of the history.
- Told only: a layer that claims 40,000 x 40,000 dots in a file of 2 kB ends in MemoryError, not in
  words. A step named `frames`, `the page itself` or `threads and names` can be recorded, and then its
  photograph has no page (`names.py`): a sheet could take another name by itself, as it does for `before
  the steps`. A step named as a pane that is there takes that pane's place without a word.

## The toolbox's own gates

First screen 45 lines, of 45. `panes`, `steps` and `compose` stand on both trial screens. `asked.py
taken --against main`: "None lost.", exit 0. **Its
figure falls from 158 of 169 (.935) to 156 of 168 (.929), and the rule asks for at least main's own: NOT MET.**
Main has 13 newer commits to the bench, so it is to be asked again once main is merged in, and to be mended
there if it still lies lower. `check.py`: exit 0.

## Two numbers

**1.** 825 lines of Python by hand, in 14 files, of which 105 are the list of clauses. In them bench
calls stand at about 78 places. **2.** 112 seconds from the setting up of the scratch folder to the
first result that another can repeat (`later_hold.py`). The reading of the record and the code came
before that and is not in it.

## Second look, of cbd8fcfc3

**Nothing bars the merge.** Read: 6701e7cdf to cbd8fcfc3, with main 9478ba853 merged in. The probes above ran again
on that head (MEASURED); the author's whole sets were not run again.

| Mend | What the probe says now |
| --- | --- |
| 1 a page that can no longer be opened | Opens, and every step goes on again, with one hold and with two |
| 2 a path in a layered file | All six lines clean, the folder stands in the file 0 times |
| 3 the person's crop | The first page, the second and a later one equal main's export, 0 off |
| 4 a changed file | All nine plants in a layer are told, and the flat picture too |
| the words for a history without a page | They name the step that would have to be taken back |
| `no-program`, `paths`, `others-step` | Their three tests pass, and all three fail with the clauses out |

`fuzz.py` with two new seeds: 55 histories, 184 answers, 0 differ, 1 without a page.

**Another photograph's step.** The mend is complete: `strangers_step.py` tries a step, a sheet, the lowest
sheet, all steps on an old and on a new page, and a pen. All are refused and the page is as it was. A step of
the same photograph, opened twice, still goes on. Before it, a wrong picture could be written, and only on a
page (VERIFIED by reading): the pane had the name that the caller gave it and this photograph's pixels, in the
`.png` and the layered file too. It needed `c.pane(name, T.steps()[n])` by hand; the sheets of
`compose(S, name, T.steps())` were refused before as well. No photograph and no history could change. The call
was never on main.

**The figure of the search: ACCEPTED at .940 (158 of 168) against .946 (158 of 167).** The rule asks for main's
figure, and goes on: "A loss that is not from your ways: name the questions for the root." This is one, MEASURED
with `doubt.py`. Main itself, with calls added whose words nobody asks for:

| Main and | First name, how likely | Voiced as |
| --- | --- | --- |
| nothing | `cover`, .49958 | a doubt |
| 1 such call | `cover`, .49992 | a doubt |
| 2 such calls | `cover`, .50025 | sure |
| 8 such calls | `cover`, .50208 | sure |

So two calls do it even where their words have nothing to do with the question. The first name was wrong before,
and no right answer was lost: 517 first names right in both. Words for `retouch` would be tuning on a held-out
question, and are not to be ordered. For the search's next round: "sure" from .5 on is a cliff, and the number
of calls alone moves a question towards it. "is there room round the animal" lies at .499 by the author's count
and may be the next. The next lane is held to main's figure as it is after this merge.

Told only: "show me before and after" is held for .54 where it was .99, by three lines of `steps`. Nothing is
lost yet; the next words on before and after may take it.
