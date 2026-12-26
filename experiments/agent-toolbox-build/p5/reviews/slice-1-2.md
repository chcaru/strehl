# Review of slices 1, 2 and 3 of `compose` (build step P5)

Read by somebody who wrote none of it. Labels: MEASURED, VERIFIED (read in the code), DERIVED, ARGUED,
UNVERIFIED.

| What was read | On which head |
| --- | --- |
| the stranger's plate, the attacks, the scale, the sources, findings 1 to 8 | d19311135 (slice 1) |
| type and memory, SVG and PDF, the live tests on the card | 549968545 (slice 2) |
| the page by hand, its text, memory once more, all my tests once more | 147a3b485 (slice 3) |
| the second read, after the mends | 02b8c8667 |

My tests are [`slice-1-tests.py`](slice-1-tests.py) (18, all failed on slice 1),
[`slice-2-3-tests.py`](slice-2-3-tests.py) (4, all failed on slice 3) and
[`second-read-tests.py`](second-read-tests.py) (4, all fail on 02b8c8667).

**Verdict on 02b8c8667: may merge after the four roads of the second read are closed.** All 22 tests
of the first read pass there, and beside four of the five mends a new attack found nothing. The fifth,
the scale, still lets a page print a length that no measurement gave. What follows the second read is
the first one, as it was written; its findings 1 to 11 are mended unless the second read says
otherwise.

## The second read

**The scale (MEASURED, tests a to d).** In each case one pixel of the master is known, and the bar is
wrong by a factor of two without a word:

1. `theirs` with a corner in stacks.json, where that file was made smaller: "200 µm" is drawn over
   400. This is what the author called believed and not checked.
2. `theirs` without a corner, a cut enlarged to the master's size: "500 µm" over 250. The rule that
   size alone proves nothing holds for a file and not for `theirs`, because a kept picture counts as
   sure.
3. Another master of the same photograph, half as large, chosen with `stack(name, master=...)`: "200
   µm" over 400. The scale does not remember of how large a master it was said.
4. A slide read from a reduced array: "measured on slide A, over 29 rulings, good to 0.02 in 100", and
   it is twice the truth. `of=` takes any array and asks nothing about it, even one that carries its
   own `step`. This is the gravest, for it says *measured*.

Mend: `theirs` is sure only where a record of the bench says how it lies; the scale keeps the master's
width and height, and is not used for another size; a length from an array is *given*, unless the
array knows its step, and then the step is counted.

Smaller, and by design: a scale handed over from another photograph (`T.scale = S.scale`) keeps
"measured on". A field cut and enlarged by numpy to its old size keeps its place. Fainter rulings
between the others are counted as rulings; the words then say 58 where the slide shows 29.

What held: a file made smaller, a file of the master's size, a part of a field, every second pixel, a
detail, a picture made smaller by a hand, another file laid under a standing bar, a hand that retypes
the bar's words (refused).

**The other four mends: one new attack each, all held (MEASURED).**

- **Sources:** three hands on one word, the last back to an older word, and a pen's word retyped. Each
  word had its own source and no other's.
- **Checked before written:** 15 bad values by a hand, and a text whose second line spoils. All but
  `z=nan` were refused with the file as it was; `z=nan` is taken, and the page still draws.
- **Dots in strips:** 30 pictures, each 3.8 times as large as the page, and a box in pixels typed into
  the file. 11 MB over the page's own.
- **The file that came first, and the lock:** a file that appears at the last moment, in all four forms,
  stays. A live holder ends in words after 20 s, and a killed one lets the next in at once.

A pointer's end at 1e12 pixels still never ends to draw; at 999,999 it takes 0.3 s. 500
lines take 7 s.

**The page by hand: usable by a person who has never seen it: yes, on a desktop and on a telephone**
(390 x 844, touch by script, in Edge). It opens at the telephone's width. A tap chooses a word and
brings it near; one finger drags the word or the ring at the end of its line; two fingers enlarge
without changing anything; retyping, Take away, Undo and Copy lie under it with large buttons. Every
one worked. After a tap the page moves, so the word is no longer under the finger. No real telephone
was tried, and no Safari. The file in the owner's folder is made from this head. It holds the
photograph as 1,673 x 2,283 dots and three details of 409 x 409, no path, no folder name, and no
address; it made no request.

**Finding 12 stands:** the limit of 0.6 in 100 is unchanged. **The turned-frame test** now takes the
weighted middle, as it should.

**The two plates in the owner's folder are those of the first read**, unchanged, and so are the
remarks on them below: "Apical spur", the bar of 1,000 px, the caption, and the unmarked PITS, EYE and
SPUR.

## Used as a stranger

Another subject, the black jewel beetle, from the first screen, the page of `compose` and `help(c)`
alone.

![The stranger's plate after a hand's changes](slice-1-stranger.jpg)

1. The first screen names `compose` in plain words, and its example ran as it stands.
2. `stack(...)` with the path of a finished file: "no master among [...]", though the file is there.
   It does not say that the file is no master, nor that such a file goes on a page as a pane. The page
   of `compose` does not say it either; only the error for a wrong first argument does. I used
   `stack('made')` as a carrier, so the page's notes lie under a photograph that has nothing to do
   with it.
3. A detail with `on='animal'`, as I wrote it for the words: the file's path was taken for words and
   `size=1500` for points. The process took 48 GB (finding 1).
4. A bar on that detail said "there is none of that name. Pictures: animal", which was the first sign.
5. Without `on=` the detail was right at once. Nothing says how to mark its place on the figure.
6. The first page came with four true warnings: a pointer in the black, two overlaps, an edge.
7. The bar says "pixels of the master". It lay on a file, and no master was near.
8. I invented `record: the owner's notes`. The page printed it as a source, as its help warns.
9. By hand: one moved, one retyped, one taken away, a detail made larger, one line added. The code ran
   again and **all five stood**.
10. First command to first right plate: about two minutes of the PC's clock. The help is good.

## Findings on slice 1, the gravest first

**1. A file taken for words, and type without a limit (tests 1a, 1b, 1c). Mended in slice 2.**
`compose.py`, `_what`: a file or a kept name with both `on=` and `at=` becomes words. A wrong path, or
a kept name typed wrong, becomes words too, and the path of somebody's disk stands on the plate with
nothing said. `faces.py`, `light`: a line of type is drawn on one sheet at four times the page's dots
each way, then copied to float32.

| A4 at 300 dots an inch | Peak of memory, MEASURED |
| --- | --- |
| a title of 18 letters at 22, 72, 144 points | 429, 772, 2,040 MB |
| a path taken for words, "size" 60 | 1,098 MB |
| the same, 120 / 240 / 1500 | stopped at the guard of 2.5 GB |
| a figure and a detail, laid rightly, from 3,000 x 4,000 pixels | 462 MB |
| a page of 4,323 x 3,898 dots, 4 pictures, 13 pointers, written | 797 MB |

The last row used a half-size copy of the scarab, read from disk as it lies. A packed file is read
whole, so the author's own plate takes about 0.4 GB more (DERIVED).

**2. A bar in millimetres on a picture whose scale nobody knows (2a).** `laid.py`, `Source` and
`Drawer.bar`: a file or an array without a known frame gets one pixel for one pixel of the master. On
a half-size file the plate says "200 µm, measured on a slide" over 400 µm. The words on the screen
mention the frame, not the bar; the plate says nothing. Without a scale it says "pixels of the
master", also false there. Mend: on such a picture count "pixels of this file", and refuse `length=`.

**3. A typed number is called measured (2b, 2c).** `S.scale = 4.1` prints "measured, as an agent says;
no slide is named". A misspelt `slid=` gives the same, in silence. Mend: say "given by ..., nobody
said how", and refuse words that a scale does not have.

**4. A word that carries another word's record (3a, 3b).** Retyped with `source=None`, or typed into
the file, a word keeps the code's `record: museum label 12`, and the list of sources prints that.
Mend: a hand's text never takes the code's source.

**5. A file written over (5a, 5b).** `write` looks for an old file first and draws afterwards; a file
that appears meanwhile is replaced. That is one of the seven things that nobody takes back, and the
page says "never". `write` also puts a plate beside the master of another photograph, which `develop`
refuses. Mend: a last step that fails where a file exists (`os.link`, or opening with `x`), and
`develop`'s own check.

**6. A page that no longer opens, or says what is not so (4a to 4f, 3c, 3d).**

- `c.hand('figure', box=(10, 10))`, natural for "move it", is taken, and then nothing draws: "list
  index out of range". `size=` for a whole picture: "KeyError: 'at'". Letting go mends both, but
  nothing says so.
- A pane that the code renamed: "'w' retyped by p. It stands", and two lines on "switched off: 'w'".
  It does not stand. The same is said of a word whose picture is gone.
- A `page.json` cut off half way is left as it is, which is right. The error does not name the file.
- A pen's mark moved in the file with an editor is lost at the next run, in silence. The record says
  that a person with a text editor is taken for a hand. That holds for a pane's fields only.
- A lock that cannot be made (a folder without the right to write) waits for ever, at full speed:
  `continue` in `_alone` comes before the clock is read. ARGUED: two programs that find the same dead
  lock at once can both go in, for the second takes away the first one's new lock.
- Words in a box say no source and nobody is told, even where they lie on the picture. A ring without
  a list of sources is not explained on the plate, and nobody is told.

**7. A step back in the search (VERIFIED against main).** The planned entry went, and with it the
words film, movie, animation, turn, pdf, telephone and web. "exploded animation film" gave "compose
(not built yet)" on main; here it gives `fold`. Mend: keep an entry for what P6 and P7 will do.

**8. Small things.** `by=None` prints "given by None". The README of the bench lists what it needs and
lacks fontTools and Pillow. The list of `S.` on the page of `stack` lacks `.scale`, and the head of
`photograph.py`, which says what `stacks.json` may hold, lacks `scale`.

## Findings on slices 2 and 3

**9. Other roads to a runaway (tests a, b).** `_room` counts the dots of the page before anything is
drawn: a page of a metre at 600 dots an inch was refused with 22.3 GB named, and no memory taken
(MEASURED). It does not count the boxes. `Drawer.picture` in `laid.py` draws a picture for its whole
box, and only then is it cut to the page. A box typed in pixels, `box=(0, 0, 3000, 4000)`, asks for
9.35 GB at once, and that is a likely slip. Every different picture is held until the page is done, at
6 bytes a dot.

| Page, measured from outside | Bytes a dot, whole program | Over its start |
| --- | --- | --- |
| A4, A3, 150 mm at 600 dots an inch, one full picture and type of 60 points | 59, 41, 44 | 29, 26, 23 |
| A3 as PDF, as SVG | 33, 33 | 18, 18 |
| 60 panes of one picture; 20 masks | 58, 63 | 29, 33 |
| **ten different details, each as large as the page** | **105** | **75** |
| 200 and 2,000 lines | 45, 45 | 15, 15 |

So "at most 40 bytes a dot" is true of a usual plate if the program's own 250 MB are left out, and the
page does not say that they are. It is not a bound. Time has none either: 200 lines across an A4 page
take 12 s, and 2,000 of them did not end in 60 s.

**10. The page by hand does not fit a telephone (test d).** It has no viewport line, so a phone opens
it 980 dots wide and shrinks it 2.5 times: names stand 3 to 4 dots high. Two fingers do nothing over
the plate, for it takes one pointer and forbids the browser's own zoom; the page speaks of a wheel.
Dragging and choosing by touch do work. The author claims a mouse only.

**11. A line that spoils the page (test c).** `"fig" box 10 10`, given to `c.read`, ends in "list
index out of range", and the change is in the file all the same: finding 6 by another door. All or
nothing does not hold there.

**12. The limit of 0.6 in 100 is not honest (MEASURED).** The right page differs by 0.46. With one
short name 1 mm out of place it is 0.56, and with a pointer's end 20 pixels wrong 0.51: both pass.
Longer words out of place by 0.25 mm fail (0.64 and 0.99), and so does a missing word (0.72). What
differs in the right page is a half dot of placing and the browser's stronger letters. Mend: place the
two on the same dot first, then judge a small box round each thing that was moved.

**13. Small things.** A lost file with a space in its name is still set as words, path and all. So is
a kept name typed wrong, though its box has four numbers. On a page by hand Undo forgets when the file
is opened again; Back does not.

## SVG and PDF

Opened in Windows' own PDF reader, pypdf and pdfplumber, and the SVG in Firefox and WebKit. The author
used PDFium and Edge.

- **Words** are text: every one was found, also "ß" and "&". With `outlines=True` none is, as it says.
- **Lines** are paths. The bar of 5 mm is 28.366 mm long in the PDF and 28.365 by the marks. The page
  box is 200.0 x 150.0 mm.
- **Pictures** are not at their full resolution: they are drawn anew at the page's `dpi`. In the
  scarab's PDF the figure has 2,509 x 3,424 dots of 6,698 x 9,143. The help says so. For a large print
  raise `dpi`.
- **It looks the same** in Firefox and WebKit: 0.2 in 100 of the page differ. In Windows' reader
  shapes and places agree, and colours are paler: amber 219, 159, 60 for 237, 153, 31. PDFium gives
  236, 153, 31, so the file is probably right and that reader follows the screen's profile (ARGUED).
- **Faces.** Both carry font programs, cut to the letters in use (1 to 7 KB each). Palatino Linotype
  and Bahnschrift have `fsType` 8, "editable", and allow cutting (VERIFIED). Their licence text reads:
  "You may only (i) embed this font in content as permitted by the embedding restrictions included in
  this font; and (ii) temporarily download this font to a printer". So a PDF for reading, printing and
  editing may carry them. An SVG or a page by hand holds the same bytes as a web font; whether that is
  "content" when it stands on a web page is **not known**. For anything published take open faces, or
  `outlines=True`. To take the font out of such a file and use it is not allowed.

## The turned frame

**The test is at fault, not the code.** On the card the made glint's own middle lay within 0.02 pixels
of the master of where the page says, with no frame, a cut, a turn of 7 degrees and one of 90
(MEASURED, weighted middle of its light). The test takes the first brightest dot of its window, on an
enlarged picture with a tolerance of 2 dots. Where several are equally bright that is a corner of the
glint (ARGUED). Mend: take the weighted middle. A bar of 1 mm was right to 1 in 10,000 on a file made
smaller, a full file, a kept picture and the live photograph, all under a turned frame (MEASURED).

## The page by hand, as somebody who had never seen it

I took the file before its page and its code.

1. At a desktop's size every first try worked: pull a pointer's end, move a name, click and type, Take
   away, Undo, Copy. The three lines of help on the page are enough. Nothing was in the way; a
   person's minutes were not measured, for my mouse was a script.
2. By touch: see finding 10.
3. My own page: moved, retyped with quotes and an umlaut, taken away; `c.read`; the code ran again;
   **all three stood**, place for place.
4. Of 20 damaged or altered texts, those cut, doubled, for another page, for no pane, or with letters
   for a number were refused with the reason, and `page.json` stayed as it was. Line ends of Windows,
   quoting by a chat, round quotes and prose around the text were taken, rightly. A number changed
   into another number is taken: 999999 mm too. The text has no check sum. The page then says that the
   word runs over the edge.
5. The file: 1.55 MB, no request to any network in the browser, no address in its source but the name
   of the SVG form, a rule that forbids loading, no path and no folder name. **Who gets it gets** the
   figure as a JPEG of 1,673 x 2,283 dots, a quarter of the photograph's width and height, three
   details of 409 x 409, all words, and four cut faces. It is enough for a screen or a small print.

## The attacks

| Attack | Held |
| --- | --- |
| a hand and the code change the same field | yes: the hand's stands; the code's newer one is told |
| the code moves the picture under a pointer that a hand moved | yes: it still ends on the same place |
| the code renames a pane that a hand changed | kept in the file; the page wrongly says "It stands" |
| several programs write one page | yes (the author's test); of two blocks the last wins, and says so |
| `page.json` cut off, or empty | nothing is lost or written over; the words are Python's own |
| a hand's part for a pane without code | "KeyError: 'kind'"; only an edit of the file makes one |
| the code stops half way | half old, half new, and not said |
| a file changes under the page | refused, in words |
| a dead program's lock | yes; a lock that cannot be made: no, it hangs |

## The questions of the first brief

**The scale.** The desktop keeps it in its catalogue, `scale` of a subject: `ScaleCalibration` in
`crates/strehl-ui/src/catalog-subjects.rs`, micrometres per sensor pixel, *measured* or *entered*. The
bench has the same form and checks (VERIFIED). `scale` in `stacks.json` is a copy made by hand: if the
desktop's changes, the bench goes on with the old one and **says nothing**. It tells of a difference
only between that copy and `S.scale`. Its page should say "a copy of that day". So yes: a bar can be
in millimetres from a number nobody measured (findings 2 and 3).

**Sources.** Yes, a word can reach a plate with no source and no mark. If it hangs on a place the
screen says so; if it stands in a box nobody does. The author's own plate has three: "PITS", "EYE" and
"SPUR" were read off the picture as well. 'Seen' is a ring like a degree sign, 0.8 mm across at 12
points. With the list of sources a careful reader of a print can tell it from a record. On a telephone
nobody can.

**Licences.** No GPL or AGPL library in the new code, and PyMuPDF is touched nowhere (VERIFIED: every
import read). fontTools is MIT, Pillow MIT-CMU, psutil BSD, OpenCV Apache-2.0.

## The author's plate

Fit to show after three changes of words; the form is right. The ground is pure black (79 in 100 of
its dots are exactly 0), square, ruled, quiet. All thirteen pointers end on something, and the six
that I enlarged end on what they name.

1. **"Apical spur" is probably the wrong name.** It runs on from the hind tibia with no joint to be
   seen. A spur is jointed. "Hind tibia, drawn-out tip" is safe. The same for detail 3. UNVERIFIED by
   a specialist.
2. **"1,000 px" tells its reader nothing.** Leave the bar off until the owner gives a scale.
3. **The caption is the workshop's language**, and 0.14 % is a share of the animal, which it leaves
   out.
4. **The details enlarge too little** (2.0, 2.0, 1.5 times), and the square of detail 1 drowns in the
   gold.
5. **Pointers cross other limbs:** Suture over a hind leg, Pygidium over the other, Elytron over a
   middle leg. The small type and the rings cannot be read on a telephone.

### The choice of two faces, for the owner

Both have the pure black ground and are square, ruled and quiet; neither looks like an app. Either is
fit to show once the words above are mended.

- **A, the PC's faces (Palatino, Bahnschrift):** the names are larger and steadier on a telephone. The
  narrow type looks like an instrument's. It cannot be put on the web without a question.
- **B, EB Garamond and Barlow Condensed:** more of an old engraved plate, and free to publish. Its
  names and its small type are thinner and are the first to go on a telephone.
- In both the small type and the rings cannot be read at a telephone's width, and the two differ so
  little there that he needs the title and two names enlarged beside each other, as in
  `two-faces.jpg`.
- I would put A first, for its reading on a telephone. The choice is his.

## Suites

Every Python process ran under a hard limit of memory. Those with a program ran on a card.

| Suite | Head | Result |
| --- | --- | --- |
| `test-bench-compose.py`, with a program | d19311135 | 26 run, 1 failed: the turned frame |
| the same | 549968545 | 38 run, 1 failed: the same test |
| the same, without a program | 147a3b485 | 44 run, 42 passed, 2 skipped |
| the same, with a program | 02b8c8667 | 58 run, 56 passed, 1 skipped, 1 failed |
| `test-help.py`, with a program | 549968545 | 55 run, 54 passed, 1 error: my limit of memory |
| `test-help.py Pages`, without one | 02b8c8667 | 21 run, all passed |
| `test-bench.py`, `test-bench-p1.py` | d19311135 | 23 and 48 run, all passed |

The one failure on 02b8c8667 is `test_the_readers_tests`: it runs every file of mine in this folder, and
so also `second-read-tests.py`. It stays red until those four are mended. The turned frame passes on the
card, 0.01 dots off. The error of `test-help.py` was "Unable to allocate" under 2.5 GB for each
process, while the made stack was drawn; it says nothing of the code. That suite was not run whole
again on 02b8c8667.
