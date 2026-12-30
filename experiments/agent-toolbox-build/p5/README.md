# Build step P5: `compose`, flat

Lane `tb-build-p5`. The design is [section 8](../../../docs/proposals/2026-12-agent-toolbox-4.md)
and [compositions](../../../docs/proposals/agent-toolbox-4/compositions.md). Labels: MEASURED,
VERIFIED (read in the code), DERIVED, ARGUED, UNVERIFIED. What is measured here was run by its
author.

![The green scarab as a plate](plate-scarab.jpg)

*The green scarab's chosen picture on a page of 366 x 330 mm, made by
[`plate-scarab.py`](plate-scarab.py). The names of the parts were read off the picture by an agent
and nobody has checked them, so each carries a small ring. Species, place and collector stand in no
record that the bench can read: that frame waits for a person. No scale was measured for this animal,
so the plate has no bar and says that.*

A page of 366 mm cannot be read on a telephone. `plate-scarab.py ... telephone` makes another of 70 x
172 mm: seven names in place of twelve, larger type, two details, and that species and place are open. Shown 400 pixels wide:

![The green scarab on a page for a telephone](plate-scarab-telephone.jpg)

## How a hand's change and the code's next run both stand

A page is one file, `page.json`. Each pane has two parts in it:

| Part | Who writes it | What it holds |
| --- | --- | --- |
| `code` | the agent's code | the whole of what the code said last |
| `hand` | a hand | only the fields that it changed, each with who did it and what the code said then |

What is drawn is `code` with `hand` laid over it. The code's run never writes `hand`, and a hand
never writes `code`. So nothing has to be merged, and the page can say of each change whether the
code has said something else since.

- **Letting go:** `c.hand('suture', text=None, by=...)`, and the code's own word holds again.
- **A mark that a pen drew** has a name or a number. With a name a hand's change stays with it. With
  a number it goes with the mark that still has the old shape, wherever that stands now. If none
  has, the change is set aside, kept in the file and said aloud. It is never laid on another line.
- **Somebody with a text editor** who types into `code` is taken for a hand at the next run, and a
  pane that was cut out of the file stays away.
- **A page can be opened to add one thing.** What a script does not name stays. Inside `with
  compose(...) as c:` the block is the whole page: what it does not name is switched off and listed.

## An undo for each hand

`c.undo(by='its person')` takes back the last thing that this hand did on the page, and again the one
before. Two hands may change one mark of a drawing, and each takes back its own part, in any order. All
that one `c.read` laid in is one step. Nobody's undo touches another's change: if somebody
has changed the same thing since, it stays as they left it, and the page says so. `c.steps` lists what
every hand did, and an undone step's number brings it back. What the code said is changed in the code.

**An undo in the photograph's own history** reaches the page as well. A pane that shows the
photograph asks the history what its steps come to; a step that was taken back is not in it. Where
the program `strehl-history` is not named, the pane follows the settings file alone and says that. The
first run of this on the card failed: the page looked for the history under one of its two names only.

## An animal that the frame cuts

![The black jewel beetle, cut by its frame on all four sides](plate-jewel.jpg)

*The black jewel beetle's chosen picture on a page of 310 x 330 mm, made by
[`plate-jewel.py`](plate-jewel.py). An agent read the names off the picture; nobody has checked them.*

The page finds the sides on which a picture runs out of its frame, and says so on the screen. On the
plate a line in amber stands where that happens, found in the picture's own edges, and the words
beside it are `open`: how long the legs are, how many joints the antennae have and where the wing
cases end is in no record, so the plate does not say it. Black skin at an edge cannot be told from
black ground: under the body the line was closed over gaps of up to 1,200 pixels, and it ends short of
the outline.

## A drawing that is neither plate nor separation

![The pits of the black jewel beetle's shield, drawn as stars](pit-atlas.jpg)

*Drawn with the pen alone by [`pit-atlas.py`](pit-atlas.py): 126 pits of the pronotum as a chart of the
sky. No picture lies on the page. Place, width and hue of each star come from the chosen picture; the
lines follow a rule.*

A hand took one line away, gave the edge another colour and wrote a name. The code ran again and all
three stood; three times `c.undo`, and the page was the first one again, dot for dot (MEASURED by the
author). The pits were found by a rule and looked at once, laid over the picture: nearly all of the 126
sit on a pit, a few on two that touch or on a glossy bit of the edge, and some small ones are missed.
On another beetle with pits the rule needs its own thresholds and its own outline.

## What a pane is

A pane's kind follows from what is laid on it, and from nothing else. In slice 1 the call looked at
the other arguments too: a file given with `on=` and `at=` was taken for words, so `size=1500`,
which was meant as pixels of a detail, became type of 1,500 points, and the program asked for tens
of GB. The reader of slice 1 found it. Now a file or a kept name is always a picture; with an
argument that goes with words it is refused, and the refusal says how each of the two is typed.
Words that are also a picture's name go in with `text=`.

## Three writers, one page

`c.write` takes `.png`, `.svg` and `.pdf`. All three get the same list of marks in millimetres, with
a place for each single letter, so no writer sets a line of type of its own.

- **The code is ours**; `fontTools` (MIT) reads the faces and cuts them to the letters that are
  used.
- **Pictures** lie in the two without loss, at 8 bits. The PNG has 16.
- **Words** can be searched. A face whose maker does not let it lie in a file goes in as shapes, and
  the call says so. `outlines=True` asks for shapes, for a program that ignores the type in an SVG.
- **Which faces:** the page takes the PC's own (here Palatino Linotype and Bahnschrift) or files
  that it names. No type file is in this repository. The same plate in both sets:

![The PC's faces above, EB Garamond and Barlow Condensed below](two-faces.jpg)

A page that is handed on as a PDF may carry letters of the PC's faces: their files say that a
document may (VERIFIED in the files, field `fsType`). For a page of the web that is another question
(UNVERIFIED): take faces with an open licence there, or `outlines=True`.

## The page by hand

`c.by_hand('plate.html')` writes one file. Its person opens it from disk in a browser. No program
runs beside it, and the file may load nothing from anywhere (its own rule, `default-src 'none'`).

![The page by hand in a browser](by-hand.jpg)

| With a mouse | What it does |
| --- | --- |
| drag words | they move, and a pointer's line follows |
| drag the blue square at a pointer's end | it points at another place |
| click words, type | they are retyped, and count as given by their person |
| drag a line or an area that a pen drew, or one of its points | it moves |
| Take away, New words, Undo, Back | |

A button copies the changes as text, one line each:

```text
strehl page 1 "the green scarab"
"Scutellum" box 24.37 104.2
"Suture" at 3236.4 5012.8
"Elytron" text "Wing case"
"Claws" off
end 4
```

`c.read(text)` lays them in with the same rules as `c.hand`. It takes all of them or none: a line
that was changed on the way, a text that was cut off, or the text of another page is refused, and
the file stays as it was. Round quotes and the marks of a chat that quotes are taken. A pointer's
end travels as the master's x, y, so it stays right when the code has moved the picture meanwhile.

On a telephone the same file is laid out for a finger. A tap chooses the nearest word and makes it
large enough to read; only what was tapped can then be dragged, any other movement moves the page.
The end of a pointer has a ring beside it, because a finger hides what it touches. If the browser
refuses to copy, the text stands there to be marked by hand.

![Three states on a telephone: the page, a word that was tapped, the text that comes back](by-hand-telephone.jpg)

Not there yet: a hand cannot move or resize a picture on this page, change a size or a colour, or
move a mask. `c.hand` can do the first two. Tried with a scripted mouse and scripted fingers in Edge
alone, at the size of a telephone and not on one. **A person who has never seen it is still owed**;
the pass line asks for one.

## Memory

A page takes at most 40 bytes for each of its dots, beside the picture files that lie on it. It is
drawn in strips, type letter by letter, and the dots of a picture are made only when a strip asks
for them: nothing is made of what hangs over the edge, and ten pictures cost what one does. A box
more than four times as large as the page was typed in pixels, and is refused in words. MEASURED by
the author on A4 at 300 dots an inch, over the same page with one word on it: ten details of the
whole page 2.5 bytes a dot, one picture under ten masks and maps 8.4, light changed under all of it
4.0, SVG and PDF 2.7. A page that needs more than half of the free memory is refused before it is
drawn.

## The scale

Strehl keeps one scale for each subject, `ScaleCalibration` in `catalog-subjects.rs`: micrometres a
pixel, *measured* on a slide or *entered* as a magnification and a pixel pitch (VERIFIED). `S.scale`
speaks that form. `scale` in `stacks.json` is a copy of the subject's, as it was on the day of the
copy, and names the render that it was read for, `"master": "..."`; without that name it is not used.
`S.scale =` keeps one in the bench. If both are there and differ by more than 1 in 100, the
page prints both. The bench does not read the desktop's catalogue itself, so it cannot tell when
that changes.

| What the page says of a number | When |
| --- | --- |
| measured on ..., over 11 rulings 100 µm apart, good to ... | the bench fitted them on the master of a photograph of the slide |
| measured on ..., as Strehl keeps it | it is the subject's own, and names a slide |
| entered, not measured | a magnification and a pixel pitch |
| given by ... | somebody typed it, or read two places, or the rulings were read from an array that is not a master |

A slide is measured so, with the lens as it stood for the animal:
`S.scale = dict(slide='stage micrometre', of=T, line=((x, y), (x, y)), every=100)`. The line crosses the
rulings of T, the photograph of the slide; all of them are fitted, and a line that is not square to them
is allowed for, up to 15 degrees. MEASURED on drawn slides at three scales and four angles: within 3 in
1,000 of the truth. Rulings at uneven distances, a missing one, fewer than five, or fainter ones between
those that were counted are refused.
**No photograph of a real slide was tried.**

A bar is never typed: its length comes from the scale and from how large the picture lies on the
page, each time the page is drawn.

**A scale is a claim about one master.** The second reader found four ways to a bar that was wrong by
two without a word: a slide read from a smaller copy, a person's picture made smaller, one that was a
cut made larger, and another master of the same photograph. Three more were found here on the way: a
scale from a slide that was merged at another size, a scale handed over from another photograph, and a
labelled array whose pixels are not what the label says. The rule that closes them:

- The scale keeps the SHA-256 of its master and the size. No other master gets a length from it.
- A picture has a length only if it is known to show that master, at a known step: the photograph
  itself, a kept picture, a file with the note that `develop` left beside it, or an array that *is* the
  master. For an array a grid of its pixels is compared, since a label can be wrong.
- Everything else counts pixels and says why: a person's own file, a map, a cut of an array, a picture
  that somebody's code made. Files that `develop` wrote before this change count pixels too, for their
  notes do not name the master.
- A slide's master must be as large as the animal's. That the lens stood the same for both nobody can
  check here.

What is left, from the third reading: `every=` is believed, so rulings 50 µm apart that somebody calls 100
give twice the truth. A small picture of a slide laid in a frame of the full size is read as a master. A
master replaced by one of the same bytes in number, with the old time put back, keeps its scale. The error
that a slide's fit states can be too small: 0.11 in 100 where 0.15 was true, with both end rulings 1.9
pixels off. And the test with a bent slide does not test the bend.

## Whose words, and what is written

- **A source belongs to the words that it was said of.** Whoever retypes a word, in a call, by hand
  or in the file, does not take the old word's record along: the new one is *given* by them.
- **Nothing that could not be drawn gets into `page.json`.** Each change is looked at as a whole
  before the file is written. If a pane would have no place or no width, all of it is refused.
- **A file that comes while a page is drawn stays**, and the page is not written.
- **The lock of a page is the PC's own.** It ends with its program, however that ends. Who cannot
  have it within 20 seconds is told so.

## The checks

`python scripts/test-bench-compose.py`. Each has an input that fails it:

| What | How it could fail, shown in the test |
| --- | --- |
| moved, retyped, taken away; the code runs again; all three stand | the same file without its `hand` parts: none of the three stands |
| a place of the master is where the page draws it, on the figure and on a detail | an address read off the finished file misses by more than three dots |
| a bar over a drawn slide is right within 1 in 100, at three scales | a scale that is 3 in 100 wrong |
| three programs write one page at the same time, and nothing is lost | it did, on one run of slice 1 |
| PDFium and Edge draw the PDF and the SVG as the PNG is | a title moved by half a millimetre |
| the picture inside the PDF is the PNG's, code for code | |
| a file or a kept name is never taken for words | slice 1's code |
| with a scripted mouse: moved at both ends, retyped, taken away; read; the code runs again; all stand | the test above, without the hand's part |
| the window shows what the page becomes: a small box round each thing, after the two pictures are laid on each other | a short name 1 mm off; the end of a pointer 20 pixels off |
| a pointer never runs through its own words | the first page for a telephone |
| a text changed on the way leaves the file as it was | ten such texts |
| a scale from a slide, within 3 in 1,000 | a bent slide, a missing ruling, an empty one: each is refused |
| each hand's undo takes back its own | a change that another hand laid over it stays |
| an undo in the history reaches the page (needs the card and `strehl-history`) | the page with the step in it is another |
| a page takes no more than 40 bytes a dot | slice 1's code, on four pages of five |
| a bar counts what lies under it, on fifteen kinds of picture | slice 3's code |
| a scale is said of one master | the code before the second reading |
| a place far outside is refused, and a line to it ends | the same; it never finished |
| two hands on one mark: every order of four undos and returns | the code of the third reading stopped with an error |
| what its readers found: 28 tests of [theirs](reviews/), as they wrote them | slice 1 failed 18, slice 3 failed 18, the mended code 4, and the next one 2 |
| a smaller picture keeps its light | an average of codes |
| lines and areas cover what they should | |

## Not here

`offer(c)`, two versions of a page before a person: `offer` takes versions of the photograph in one
frame. `S.steps()` on a page and the view from the side (P6); time lines, films and pages that answer
(P7); the same by hand inside the desktop, which needs Rust.

## Open

- The flat .pdf of the plate is off from its .png in 0.0024 of the dots in Pdfium, five times the bound that
  `full()` keeps: look where, and by which face and size of type. (MEASURED by step P6, 2026-12-29, on the
  plate of `experiments/agent-toolbox-build/apart/pages.py`. That only the edges of letters are off is ARGUED
  until somebody has looked at the places.)
