# Build step P5: `compose`, flat

Lane `tb-build-p5`. The design is [section 8](../../../docs/proposals/2026-12-agent-toolbox-4.md)
and [compositions](../../../docs/proposals/agent-toolbox-4/compositions.md). Labels: MEASURED,
VERIFIED (read in the code), DERIVED, ARGUED, UNVERIFIED. What is measured here was run by its
author.

![The green scarab as a plate](plate-scarab.jpg)

*The green scarab's chosen picture on a page of 366 x 330 mm, made by
[`plate-scarab.py`](plate-scarab.py). The names of the parts were read off the picture by an agent
and nobody has checked them, so each carries a small ring. Species, place and collector stand in no
record that the bench can read: that frame waits for a person. The stack holds no scale, so the bar
counts pixels and says so.*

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
strehl page 1 "plate"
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
drawn in strips, and type letter by letter, only where the page is. MEASURED by the author, the
highest private memory of the whole program, read from outside: the scarab plate (4,323 x 3,898
dots, with a picture of 6,698 x 9,143) 995 MB for each of the three files, 1.2 GB before; a line of
18 letters in 144 points on a page of 15 million dots, at most 40 bytes a dot, 158 before. A page
that needs more than half of the free memory is refused before it is drawn.

## The scale

Strehl keeps one scale for each subject, `ScaleCalibration` in `catalog-subjects.rs`: micrometres a
pixel, *measured* on a slide or *entered* as a magnification and a pixel pitch (VERIFIED). `S.scale`
speaks that form and those two words. `scale` in `stacks.json` is a copy of the subject's; `S.scale
=` keeps one in the bench. If both are there and differ by more than 1 in 100, the page prints both.
The bench does not read the desktop's catalogue itself.

A bar is never typed: its length comes from the scale and from how large the picture lies on the
page, each time the page is drawn. A round length is chosen by the desktop's own rule.

## The checks

`python scripts/test-bench-compose.py`. Each has an input that fails it:

| What | How it could fail, shown in the test |
| --- | --- |
| moved, retyped, taken away; the code runs again; all three stand | the same file without its `hand` parts: none of the three stands |
| a place of the master is where the page draws it, on the figure and on a detail | an address read off the finished file misses by more than three dots |
| a bar over a drawn slide is right within 1 in 100, at three scales | a scale that is 3 in 100 wrong |
| three programs write one page at the same time, and nothing is lost | it did, on one run: Windows refuses to remove a lock that another reads |
| PDFium and Edge draw the PDF and the SVG as the PNG is | a title moved by half a millimetre |
| the picture inside the PDF is the PNG's, code for code | |
| a file or a kept name is never taken for words | slice 1's code |
| with a scripted mouse: moved at both ends, retyped, taken away; read; the code runs again; all stand | the test above, without the hand's part |
| the window shows what the page becomes | the page as it was before the hand |
| a text changed on the way leaves the file as it was | ten such texts |
| a page takes no more than 40 bytes a dot | slice 1's code, on four pages of five |
| a smaller picture keeps its light | an average of codes |
| lines and areas cover what they should | |

## Not here

`S.steps()` on a page and the view from the side (P6); time lines, films and pages that answer (P7);
the same by hand inside the desktop, which needs Rust.
