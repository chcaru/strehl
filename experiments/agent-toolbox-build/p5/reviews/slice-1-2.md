# Review of slice 1 of `compose` (build step P5)

Read on the author's head d19311135 by somebody who wrote none of it. Labels: MEASURED, VERIFIED (read
in the code), DERIVED, ARGUED, UNVERIFIED. Every finding with a number has a test in
[`slice-1-tests.py`](slice-1-tests.py): 18 tests, and on that head all 18 fail (MEASURED).

**Verdict: may merge after findings 1 to 5 are mended.** The core holds. The page's model is sound, a
hand's changes stand, and a stranger has a good plate in minutes. What must be mended are places where
the page says something false, eats the PC's memory, or writes over a file, all without a word.

## Used as a stranger

Another subject, the black jewel beetle, from the first screen, the page of `compose` and `help(c)`
alone.

![The stranger's plate after a hand's changes](slice-1-stranger.jpg)

1. The first screen names `compose` in plain words, and its example ran as it stands.
2. `stack(...)` with the path of a finished file: "no master among [...]", though the file is there. It
   does not say that the file is no master, nor that such a file goes on a page as a pane. The page of
   `compose` does not say it either; only the error for a wrong first argument does. I used
   `stack('made')` as a carrier, so the page's notes lie under a photograph that has nothing to do with
   it.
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

## Findings, the gravest first

**1. A file taken for words, and type without a limit (tests 1a, 1b, 1c).** `compose.py`, `_what`: a
file or a kept name with both `on=` and `at=` becomes words. A wrong path, or a kept name typed wrong,
becomes words too, and the path of somebody's disk stands on the plate with nothing said. `faces.py`,
`light`: a line of type is drawn on one sheet at four times the page's dots each way, then copied to
float32.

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
`Drawer.bar`: a file or an array without a known frame gets one pixel for one pixel of the master. On a
half-size file the plate says "200 µm, measured on a slide" over 400 µm. The words on the screen
mention the frame, not the bar; the plate says nothing. Without a scale it says "pixels of the master",
also false there. Mend: on such a picture count "pixels of this file", and refuse `length=`.

**3. A typed number is called measured (2b, 2c).** `S.scale = 4.1` prints "measured, as an agent says;
no slide is named". A misspelt `slid=` gives the same, in silence. Mend: say "given by ..., nobody said
how", and refuse words that a scale does not have.

**4. A word that carries another word's record (3a, 3b).** Retyped with `source=None`, or typed into
the file, a word keeps the code's `record: museum label 12`, and the list of sources prints that. Mend:
a hand's text never takes the code's source.

**5. A file written over (5a, 5b).** `write` looks for an old file first and draws afterwards; a file
that appears meanwhile is replaced. That is one of the seven things that nobody takes back, and the
page says "never". `write` also puts a plate beside the master of another photograph, which `develop`
refuses. Mend: a last step that fails where a file exists (`os.link`, or opening with `x`), and
`develop`'s own check.

**6. A page that no longer opens, or says what is not so (4a to 4f, 3c, 3d).**

- `c.hand('figure', box=(10, 10))`, natural for "move it", is taken, and then nothing draws: "list
  index out of range". `size=` for a whole picture: "KeyError: 'at'". Letting go mends both, but
  nothing says so.
- A pane that the code renamed: "'w' retyped by p. It stands", and two lines on "switched off: 'w'". It
  does not stand. The same is said of a word whose picture is gone.
- A `page.json` cut off half way is left as it is, which is right. The error does not name the file.
- A pen's mark moved in the file with an editor is lost at the next run, in silence. The record says
  that a person with a text editor is taken for a hand. That holds for a pane's fields only.
- A lock that cannot be made (a folder without the right to write) waits for ever, at full speed:
  `continue` in `_alone` comes before the clock is read. ARGUED: two programs that find the same dead
  lock at once can both go in, for the second takes away the first one's new lock.
- Words in a box say no source and nobody is told, even where they lie on the picture. A ring without a
  list of sources is not explained on the plate, and nobody is told.

**7. A step back in the search (VERIFIED against main).** The planned entry went, and with it the words
film, movie, animation, turn, pdf, telephone and web. "exploded animation film" gave "compose (not
built yet)" on main; here it gives `fold`. Mend: keep an entry for what P6 and P7 will do.

**8. Small things.** `by=None` prints "given by None". The README of the bench lists what it needs and
lacks fontTools and Pillow. The list of `S.` on the page of `stack` lacks `.scale`, and the head of
`photograph.py`, which says what `stacks.json` may hold, lacks `scale`.

## The attacks

| Attack | Held |
| --- | --- |
| a hand and the code change the same field | yes: the hand's word stands; the code's newer one is told |
| the code moves the picture under a pointer that a hand moved | yes: it still ends on the same place |
| the code renames a pane that a hand changed | kept in the file; the page wrongly says "It stands" |
| several programs write one page | yes (the author's test); of two blocks the last is the page, and it says so |
| `page.json` cut off, or empty | nothing is lost or written over; the words are Python's own |
| a hand's part for a pane without code | "KeyError: 'kind'"; only an edit of the file makes one |
| the code stops half way | half old, half new, and not said |
| a file changes under the page | refused, in words |
| a dead program's lock | yes; a lock that cannot be made: no, it hangs |

## The questions of the brief

**The scale.** The desktop keeps it in its catalogue, `scale` of a subject: `ScaleCalibration` in
`crates/strehl-ui/src/catalog-subjects.rs`, micrometres per sensor pixel, *measured* or *entered*. The
bench has the same form and checks (VERIFIED). `scale` in `stacks.json` is a copy made by hand: if the
desktop's changes, the bench goes on with the old one and **says nothing**. It tells of a difference
only between that copy and `S.scale`. Its page should say "a copy of that day". So yes: a bar can be in
millimetres from a number nobody measured (findings 2 and 3).

**Sources.** Yes, a word can reach a plate with no source and no mark. If it hangs on a place the
screen says so; if it stands in a box nobody does. The author's own plate has three: "PITS", "EYE" and
"SPUR" were read off the picture as well. 'Seen' is a ring like a degree sign, 0.8 mm across at 12
points. With the list of sources a careful reader of a print can tell it from a record. On a telephone
nobody can.

**Licences.** No GPL or AGPL library in the new code, and PyMuPDF is touched nowhere (VERIFIED: every
import read). fontTools is MIT, Pillow MIT-CMU, psutil BSD, OpenCV Apache-2.0.

## The author's plate

Fit to show after three changes of words; the form is right. The ground is pure black (79 in 100 of its
dots are exactly 0), square, ruled, quiet. All thirteen pointers end on something, and the six that I
enlarged end on what they name.

1. **"Apical spur" is probably the wrong name.** It runs on from the hind tibia with no joint to be
   seen. A spur is jointed. "Hind tibia, drawn-out tip" is safe. The same for detail 3. UNVERIFIED by a
   specialist.
2. **"1,000 px" tells its reader nothing.** Leave the bar off until the owner gives a scale.
3. **The caption is the workshop's language**, and 0.14 % is a share of the animal, which it leaves
   out.
4. **The details enlarge too little** (2.0, 2.0, 1.5 times), and the square of detail 1 drowns in the
   gold.
5. **Pointers cross other limbs:** Suture over a hind leg, Pygidium over the other, Elytron over a
   middle leg. The small type and the rings cannot be read on a telephone.

## Suites

To come.
