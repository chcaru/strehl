# Third read of `compose`: the whole of build step P5 at 7f7bdb7af

Read by the same person as [the first two](slice-1-2.md), who wrote none of it. Labels: MEASURED,
VERIFIED (read in the code), ARGUED, UNVERIFIED. New tests:
[`third-read-tests.py`](third-read-tests.py), two, and both fail on this head.

**Verdict: may merge.** Nothing has to be held back. One line of words on the scarab's plates is false
and should be put right before anybody is shown them. The error after an undo (below) should be mended
in the next round; it loses nothing.

## Suites

| Suite | Result |
| --- | --- |
| the 26 tests of the first two reads, unchanged | all pass |
| `test-bench-compose.py`, with the program and `strehl-history`, on a card | 66 run, all pass, none skipped |
| `test-help.py Pages`, without the program | 21 run, all pass |

`third-read-tests.py` lies in the folder whose tests `test_the_readers_tests` runs. If it is merged
before its two are mended, that test is red.

## The scale

No road was found by which ordinary work prints a length that nobody gave for this master (MEASURED).
Tried on a made photograph, 5 µm a pixel, with a master of half the size beside it:

- **Two masters.** The scale of one is never used for the other, live, kept or written to a file, in
  either direction. A picture made from the first master keeps the first one's scale while the second
  is chosen, and that is right.
- **stacks.json.** A `"master"` that names the other render, no render, or is left out: no length.
- **Files.** One written by `develop`, whole, reduced to 150 pixels, and cut and turned by 33 degrees:
  the right length. The same made smaller elsewhere, a page laid on a page, a person's own file:
  pixels.
- **Arrays.** The master itself has a length. Shifted by one pixel, a quarter enlarged, and the same
  with the master's label: pixels.
- **The master written anew in its place:** pixels, and the page says why.
- **Words.** A typed scale cannot say `found`. It is always "given by".

What is left, and none of it blocks:

1. A master replaced by another of the same size in bytes whose time of change was put back keeps the
   old one's scale, for a file's fingerprint is read once for each size and time. Nobody does this by
   accident. MEASURED.
2. `every=` is believed. Rulings 50 µm apart that are called 100 give twice the truth, and the words
   say "over 29 rulings 100 µm apart".
3. A small picture of a slide laid in a frame of the full size is read as a master. ARGUED to be
   nobody's way of working.
4. That the lens stood the same for slide and animal, as the author says.

## The fit of a slide

Drawn slides, 40 pixels from one ruling to the next, 19 rulings under the line (MEASURED).

| Planted | Result |
| --- | --- |
| none; noise of 0.03; uneven light; blur; 9.3 pixels apart | off by 0.012 in 100 at most |
| turned by 3, 10, 14 degrees | off by 0.013 in 100 at most |
| turned by 16 degrees and more | refused |
| one ruling off by 0.5 to 1.9 pixels | off by 0.007 to 0.025 in 100, and it claims 0.025 to 0.092 |
| one ruling off by 2.5 pixels; one or two missing; stretched by 3 in 100 | refused |
| fainter rulings between, 0.12 deep of 0.5 | refused |
| the same, 0.04 deep | passed over, and the result is right |
| noise of 0.1 | refused, with words about fainter rulings that do not fit |
| both end rulings off by 1.9 pixels, outwards | off by 0.15 in 100, and it claims 0.11 |

A real slide was tried by nobody.

## An undo for each hand

Two hands on one pointer, undone in either order: each took back its own, and the last undo left the
code's page. An undo under another hand's change says "It stays as it is: 'w', changed since by B",
and the later undo of B then goes back to the code's place and not to the first hand's. A reading of
13 lines went in one step, but for the one that B had changed since, and it said so. MEASURED.

**Found: two hands on one mark that a pen drew.**

- A moves a line, B colours it, A takes the move back. From then on the code cannot draw another line
  in that pane: "KeyError: 'over'" (test a). A's undo takes the mark's `over` away, which B's change
  needs too. Nothing is lost, the page still draws, and B's undo frees it.
- The page says of such a mark "its points moved, its colour changed by A", though B gave the colour
  (test b).

**The photograph's own history.** Two steps and two undos, with the program: the live pane followed
each one, a second program saw the same, the kept picture stayed to the last dot, and after both undos
the page was the first again. Without the program the page says that it follows the settings file
alone. MEASURED.

**The frame's cut and hidden words.** A picture lit at its left edge: "runs out of its frame on the
left". One of grey ground, or with four bright dots at the edge: nothing said, rightly. A word under a
later picture is named; brought to the front, it is not.

## The drawing with the pen alone

`pit-atlas.py` ran from a folder of my own: 126 pits, 0.5 GB of memory. Laid over the photograph,
nearly all circles sit on a pit; about four hold two pits, and four or five lie on gloss near the hind
edge. One line taken away, the edge in blue, a star in white, a name written: all four stood when the
code ran again, and four undos gave the first page dot for dot. `look(c)` shows the page. `develop(c,
out=)` wrote the same bytes as `c.write`, refuses to write over a file, and refuses `develop(c)` in
clear words. MEASURED.

## The help pages

True against the code, with these small gaps. The first screen has 42 lines.

- The pages of `look` and `develop` do not say that they take a page; only the page of `compose` does.
- `develop`'s page still lists "a page in millimetres" as not built. It could name `compose`.
- Not of this step, and seen on the way: `develop(S, after=f)` with a photograph takes `after=` and
  drops it without a word.

## The files for the owner

**One thing is false on all four files of the green scarab:** "Ten specks of dirt were painted over
...: 0.14 % of the picture." The record of that picture has it as a share of the animal. "of the
beetle" is right. It stands in `plate-scarab.py` too.

| File | Fit to show |
| --- | --- |
| scarab, the PC's faces | yes, after that word; names steady and easy to read |
| scarab, Garamond and Barlow | yes, after that word; finer, and free to publish |
| scarab, for a telephone | yes, after that word; see below |
| black jewel beetle | yes; the amber lines at the cuts are the best idea of the set |
| chart of the sky | yes; it says what a star is, who found it, and what is missing |
| page by hand | yes, after that word; it works at desktop size and by touch, as before |

At 400 pixels wide the telephone's plate has a title, names and a caption that read well; its last
three lines can only just be read. It leaves out that species and place are open.

The telephone's plate first on a telephone. On a large screen the black jewel beetle first, then the
scarab in the PC's faces. That order is mine; the choice is his. The names are still an agent's
reading, and the plates say so.
