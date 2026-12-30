# Step P6: the pass lines, with the input that must fail each, set before anything was run

The step is P6 of [the design](../../../docs/proposals/2026-12-agent-toolbox-4.md), section 15. Its
done-line has three sentences, and a view that turns stands beside them as missing:

> Pressed flat it equals the export in every pixel, and one pane left out fails that. A step switched
> off there gives the picture that P2 gives without it, and the photograph has not changed. A second
> program opens the layered file and shows the same.

Lines A to C are those three. D to N are the lane's own, the root's and the reader's. This is the second
form, with five changes: [a reader](reviews/lines-read.md) looked twice, both times before any run, and its
words stand here where it gave them. The departures at the end are ruled on by it.

## Words

- **A sheet** is one pane, or all panes with one `group=`. Sheets are what is pulled apart.
- **A layer** is one pane in the layered file. A group is a folder there.
- **Codes** are the numbers of a picture in sRGB, 0 to 65535. One code of 255 is 257 of them.
- **Main** is `scripts/bench` of 2e07d6ec9, taken out of Git into a folder of its own and run beside.
- **The export** is `develop(S, file, out='x.tiff')`, without a frame and at full size, read with tifffile.
  `file` holds `offered(S)[0]`, the history's own answer, as JSON and lies alone in a folder of the test's.
  Main's tree makes both, in a process and a BENCH_STORE of their own, on a copy of the photograph: to ask
  `offered` begins a history where there is none. For the rows of line L without a history the export is
  `develop(S, out=)`. It holds so for A, B, L, M and N; R0 to Rn are made in the same way, each on its own copy.
- **The strange reader** is a reader of layered files in the test, written by the lane from the published
  layout alone. It imports nothing of the bench. It is a check, and no second program: who misreads the
  layout once misreads it twice.
- **The six pages** are those of [`pages.py`](pages.py): a plate (a picture, three pointers, a title, an
  open frame, a bar, the list of sources); a drawing with the pen alone; a picture under a mask, a map of
  values and a light under the pane; two pictures that lie over each other at strength .6; a detail
  beside its figure; a page of a light colour whose words run over its edge. For each, `pages.py` holds
  the names, places and groups of the layers that are expected, typed by hand, and names the pane that is
  moved by .1 mm.

## The piles, fixed in `pages.py` before the first run

All on `stack('made with settings')`, copied into a folder of its own.

| Pile | Its steps, in order |
| --- | --- |
| **one** | exposure -0.3; a layer before the curve at x 280 to 360, y 600 to 680, light times .6; a layer after it, x 420 to 480, y 300 to 360, the picture times .5 with a soft mask |
| **two** | a heal; a layer after the curve; exposure -0.3; Relief 0.8; a layer before the curve that lies half over the first one and over the animal's edge; a layer after the curve, made with a function from the picture as it stands, half over the one before |
| **three** | exposure by the agent; contrast by the person; a layer by the agent; exposure again by the person; vibrance by another agent |
| **four** | exposure by the agent; a layer by the agent; contrast by the person; then the agent takes the layer back |

R0 to Rn are the pictures of the photograph after step 0, 1, ... n. They come from copies on which the steps
were really done and which *stopped* there, the person's steps signed as a person by the test; never from a
history that was cut.

The settings are held once for each pile against those that `pages.py` has typed by hand: each slider, the
heal, Relief, and which layers in which order. So the history's answer is not only believed. Planted, each
must fail: the export by the settings file alone (on pile one, the exposure); the dict in place of the file,
on a copy whose settings file has a heal that was taken back since; a step left on that somebody took back.

`pages.py`, with the piles' places, the names, the numbers counted from the references and the sums of line H,
is committed before the first page is made, and the record names that commit. For pile two the test counts
from R4 and R5, before the page is made, how many pixels *outside* the layer's box changed. That number is
above 0 and is written down.

## The lines

**A. Flat is the export.** On `compose(S, name, S.steps())` of all four piles `c.picture()` has
the export's shape, its 16 bits and its codes, 0 off in every pixel. The same after the page was pulled
apart, turned and pressed flat again. With `S.frame` set the page says that it shows the frame, and is
equal to the export of that frame.

- In every pile each pane is held by itself: it covers exactly the pixels in which Rk differs from Rk-1, and
  there it has the codes of Rk. In pile three all five steps have a sheet of their own: the number 5, and
  whose each one is, stand in `pages.py`. In pile four there are two sheets above the lowest, equal, and the
  contrast's pane has the codes of a copy on which that layer was never laid.
- Planted: the pane of the contrast with the colours of the step after it; all steps of the person in one
  sheet; "cannot be had" said of the contrast.
- `S.steps()` of pile one gives the steps that `history.Kept.steps` gives, in that order, each with the same
  `.n`, `.name`, `.by`, `.says` and `.why`, and besides `.before`, `.after` and `.mask`: Rk-1, Rk and where they
  differ. Printed, it reads as a list of steps, so that somebody who takes over a photograph can use it
  without a page.
- Pressed flat, `c` says that `show=` is seen only pulled apart, where that is `did` or `mask`; a layered
  file of the flat page holds the pictures.
- Must fail: with the pane of step k left out by hand, the pixels that differ are **exactly** those that
  step k was the last to change, counted from R0 to Rn and never from the panes. For pile one that count
  is above 0 for each of its three steps, and is written down before the page is made. Two panes changed
  over: in pile one the exposure and the layer before the curve.
- Planted: a pile whose every pane is the whole picture after its step. It must fail, on the exposure's
  pane. Panes cut by the step's own mask. That must fail on pile two, on the layer under Relief.
- Twin: a step that did nothing (a slider set to what it was, by a line of its own if the history writes
  one) changes nothing, and the page says that it did nothing.

**B. A step switched off.** For each agent's step of the four piles, for two steps off at once in pile
one and in pile two, `c.pane(step, None)`, and the page equals the export of a copy on which the real
`undo(S, step=...)` was done. The photograph is copied as a folder before anything is asked: one copy for
each step, one for each pair, a BENCH_STORE each, the same author. The page never sees the copies. One
off and on again gives A again. The reference for a sheet of several lines is `undo(S, step='legs')`; with one
of the five taken back by its number before, the sheet holds the other four.

- Must fail: the saved pile without that pane differs from what `undo` gives, for at least the step that
  lies under another.
- Twin: before and after A and B, over the photograph's whole folder and all below it, every name, length,
  SHA-256 and time of last change is the same. Planted, one at a time, each seen: one byte changed in a
  kept layer; one line added to the history; one in the second copy only; a file added; a file written
  again with the same bytes.
- To ask is not always to look: where another program changed the settings since the last line, the
  question behind `S.steps()` writes that change down as a line, as main's `S.history()` does. The
  settings of a copy are changed with a text editor and `S.steps()` is asked twice: one line is added, by
  nobody's step, with the first asking and not with the second, and the page shows that change as a
  sheet of its own, by name.

**C. A second program.** The files of the six pages and of pile one.

- The flat picture inside: at 8 bits Pillow, at 16 ffmpeg, each with no help of ours, give the page
  exactly.
- The layers, 8 bits: Pillow finds every name, place and order typed in `pages.py`. The record says
  which part Pillow did alone and which with a correction by the test.
- Each layer by itself, at 8 bits by Pillow and at 16 by the strange reader: its colour and its cover are
  those of that pane's marks, out of main's own `_lay`, drawn alone by main's drawer on black and on white, to 1 code of the file's own
  depth where the pane covers all, and else to 1 code of what it adds to a page.
- All laid over each other, they give the page: at 8 bits to 2 of 255 in every dot, at 16 to 1 code for
  each layer that covers a dot in part, and exactly where all layers cover a dot whole or not at all. So
  the file of pile one gives 0 off.
- Must fail: each layer left out in turn, and the test names it from the pixels, not from the list of
  names; a layer moved by one dot; the file with the finished page as its top layer and empty layers of
  the right names under it.
- `.psb`: read by nothing foreign, UNTRIED. The strange reader reads it.

**D. Flat is today's page.** On the six pages `picture()`, and the bytes of the .png, the .svg and the
.pdf, equal main's. Must fail: each page with the pane named in `pages.py` moved by .1 mm. Twin:
`test-bench-compose.py` and `test-history.py`, not changed, have main's counts of passes and skips,
without a program and with one. `history.Kept.steps`, which `marks_of` reads, gives on pile one the same
rows, numbers, words and warnings as on main. `show='mask'` is white on exactly the pixels that the step
changed; `show='did'` covers exactly these too.

**E. Read back.** `panes(file)` of the six pages, 16 and 8 bits, .psd and .psb: the names in their order,
the groups, the places in mm to half a dot, the sources, and the dots, held against the strange reader's
and against the page's own layers. `against(c)` says that nothing differs. Must fail: the files of line F.
Twin: a file that another program wrote, without our table, is read by its names and says that it has no
table.

**F. What was changed, and whose change it was.** Of a file in which one layer was taken out, renamed,
moved by 3 dots, hidden, painted on (one dot, by one code of the file's own depth), or two changed places,
`against(c)` names that layer and that change, and no other.

- The file untouched, the page changed since: it says that the *page* has changed, and names no layer of
  the file as changed there. Both changed: both are told.
- A file that was saved again without a change names nothing: the test rewrites it with other packing,
  layers grown and trimmed to what they cover, other colours where the cover is 0, and our table gone.
- Must fail: a layer both renamed and moved is never told as the same. Twin: a file that is cut short, at
  each of 40 places, or whose lengths are wrong, is refused in words and never read half.

**G. Pulled apart, straight.** Each sheet of the plate, cut out of the drawing at the place that the call
states, has the same dots as that sheet alone on a page laid flat. The bar's length in mm and its line
(`measured on ...`, or what it counts) are the same. Must fail: a sheet that was made smaller by 1 in 100;
a shift that is no whole number of dots. Twin: the page as kept (`page.json` but for the three numbers of
the view), and `by_hand`, are what they were.

- Must fail: the sheet's marks moved to their place and drawn there (`apart.moved`, as before 8dc5f25b4).
  The comparison is of whole codes, 0 off, no tolerance, at 300 dpi and at one other resolution, on the plate
  and on `full()`.

**H. Turned.** With turn and tilt (52, 8), (-30, 20) and (0, 35) the three coloured dots of the made
picture lie, to one dot, where a sum on paper puts them; the sums stand in the test as numbers. Turn 30
and turn -30 are each other's mirror picture, and not the same. Where two sheets overlap in the view, the
nearer one hides the farther: read from the dots, with two sheets of one colour each, for a turn to
either side. Turn 0 and tilt 0 give G to the dot. The bar and a length of the picture along it are
shortened alike, to 1 in 200; the bar's sheet says that it is true along the bar only, and the page says
once that the gap between sheets is no depth of the animal.

- Must fail: the turn 2 degrees off; the sheets drawn the other way round.
- Twin: Pdfium and Edge draw the turned .pdf and .svg as the .png is, by the measure and the bounds of
  `test-bench-compose.py`.
- H's twin, as written: NOT MET on the plate (Pdfium 0.000599, bound .0005). On `full()`, CHOSEN AFTER that
  number was seen: Pdfium under .0005, Edge under .0015, 2 degrees off fails both. No bound was moved.

**H2.** On `full()` AND on the plate, at (52, 8), (-30, 20) and (0, 35), by Pdfium and by Edge: the file
against our picture at a turn 2 degrees off, to either side, is off by at least twice what it is against our
picture at its own turn (twice is what lies between bound and control in `test-bench-compose.py`). All 24
pairs of numbers are written down; (52, 8) is marked as seen before. Must fail: a file written at 2 degrees off
and called the right one. Where the control does not fail on the plate, the plate shows nothing of the turn, and
the record says so.

**I. What belongs together.** Every pointer's thread runs from its end to its place on its picture's
sheet, to one dot; every sheet carries its names; a detail's thread ends at its corners on the figure.
Must fail: the page with a pointer that hangs on another picture. Twin: a page of which one pane is off
draws no thread to it, and says so as `compose` does today.

**J. Nothing is written over, and nothing told.** A name that is there is refused, for .psd and .psb as
for .png, also when it came while the page was drawn; a writer that is ended leaves only a file
`....part`. No capture, no folder with a master, none of the desktop's places is taken. Must fail: the
same call with a new name, which must write.

- The photograph is called `Zq-verborgen-7` and lies in a folder of an odd name. The file is searched for
  both, and for the store and the person's folder: raw, in UTF-16 of both orders, and after every packed
  part is unpacked. Planted: the path written once as a name of a layer. Words that somebody gave a step
  themselves are not searched, and the call prints them, so that they are read before the file is sent.
- A pane that is off is not in the file, and the call says so.
- A `.psd` holds at most 30,000 dots a side and 2 GB. Larger is refused in words that name `.psb`, for the
  sides before a dot is drawn; the test takes a page of 30,001 dots by 20. A name of 300 letters, one with
  ä, 蝶 and a slash, and an empty one come back from the file as they went in.
- The note of each step's layer, and the call, say that to take it out of the file does not undo the step.
  The marks of the photograph (`marks_of(S)`: drawn, NOT CLEARED, and what is owed) stand in the file and
  are said by the call, a step's own at its layer. Planted: a step with a mark, written without it.
- What a plain layer cannot do is named, in the file and by the call: a light under the pane (`behind`) is
  baked into the picture that it lights, and moves with that one.

**K. A reader with only the file.** One who gets the file and the page `python scripts/bench panes`, and
nothing else, writes for each layer what is *seen* on it, before its name is shown, then its name, what it
is and where its words come from. The key is written before by somebody who is neither author nor reader.
All right on the plate. Must fail: with two names changed over, the reader must find those two. This is the
root's to arrange; until then the line is OWED.

**L. A history that is not whole, or not only mine.** *The pile is the export, or there is no pile and
words say why.* Each on a copy. "Equal" is line A's.

| State | Pass |
| --- | --- |
| the switch off, no history | one sheet, equal; the call says that no steps are kept, and which setting keeps them |
| the switch off, a history with sliders only, or with layers | the same pile as with the switch on, or refused by name; no line is written |
| a line in the middle damaged, so that it is read only | refused, in the words of `S.history()`; no page is begun |
| the same, after its person shut that line out | equal; what no step tells of lies in the lowest sheet and is named |
| the first file away, the second there | as whole |
| both away, with kept pixels beside | one sheet, equal, and the notice of the history is on the page's own list of what to look at |
| the kept pixels of one layer away | refused, naming that step |
| an agent's step that touches a place its person holds; one that a person's step rests on; one without which the settings do not fit each other | real `undo` refuses these three. `c.pane(step, None)` refuses with the same words, the page's file is as it was, and no line of refusal is written into the photograph's history |
| a layer that was made from the picture, and a step under it switched off | equal to real `undo`, and `undo`'s sentence that the layer still shows what was there before is said |
| a layer beyond a limit of its person | it is not in the export, though the settings file names it, has no sheet, and is named with the line of the limit |
| a step that waits; a step of kind `rule`, which has no pixels; a photograph that was merged again | each is named as what it is. None is told as "did nothing" |
| two steps of one name; two with no name; five lines made in one `with step('legs')` | every pane has a name of its own, and "legs" is one sheet |
| a step of the person's between two lines of `legs` | equal, or refused by name |

Planted: a pile whose lowest sheet is simply the export with nothing above it said. Every row that asks for
a name or for words must fail with it.

**The steps of a person** (pile three). The lowest sheet is what stands when every step with a sheet of
its own is off. A step of the person, or of another program, has a sheet of its own: the picture before it
is had by *reading*, the history up to a line, on a copy, with nobody's undo of it and nobody's name under
it. Its pane says that no agent switches it off, and `c.pane(it, None)` is refused. A step that a later one
set anew says by which: "set anew by step n, of the person", not "did nothing". Must fail: pile three with
the person's contrast left out by hand. Planted: a call that signs as a person; every question that the page
asks of the history program is recorded, and none is one.

The one named case in which a step has no sheet of its own: **a person took back a step of the person's
own, and other steps lie between the two.** The history up to a line in between still has that step on, and no
agent takes it back there. Those steps lie together in the next sheet that can be read, and it names them.
For an agent's step that was taken back since there is no such case, which is pile four.

**M. The merge's own switches as panes.** `S.steps(merges=[...])` takes renders of the photograph that are
there, the oldest first: each is a sheet under the others, developed as the lowest sheet is, and shows
where the merge changed. On `stack('made')` with its renders `layer-off` and `layer-on`: flat equals the
export; the lowest sheet equals the export of a photograph whose master is `layer-off`; with the sheet of
`layer-on` switched off the page equals that export too.

- Also on a photograph with those two renders and pile one over them. With the sheet of `layer-on` off, the
  page equals the export of the same settings with `layer-off` as the master. The number of pixels in which
  the two renders differ is counted first and is above 0. Each sheet says with which switches its render was
  made, from the render's own record; the third render, `nobody-knows`, says that nobody knows.
- Must fail: that sheet left out by hand; the panes above kept as they were; a render of another size, which
  is refused.

Not built, and said: a switch of which no render is there (one whole render a switch), and a merge that is
placed otherwise.

**N. Taken over.** `c.take_over()` takes back in the photograph the agents' steps that are switched off on
the page: a real `undo` each, with its line in the history. The design says one step there; this writes one
line for each, and the record names that. The export made anew after the call is
what the page showed, 0 codes off; made before the call it is not. The page shows the same as before, and
`undo(S, step=that line)` brings the step back. Twin: nothing off on the page,
and not a byte is written.

- All or none. Two steps off, and a hold in the way of the second: neither is taken back, and the settings
  and what stands are as before. If a line had to be written on the way, the call names it. If somebody has
  changed the photograph since the page was read, it is refused and says to look again. The call prints the
  number of every line that it wrote, and how to bring all of them back.
- Planted: a build that takes back the first and then stops.

## Memory and time

A page takes at most the 40 bytes a dot that `compose` promises, a layered file too, measured as
`test-bench-compose.py` measures it. Pulled apart it is counted by the dots of the drawing. Before a page
of steps is drawn the call says how many develops it needs and how many GB they take on disk, and refuses
above what `_room` allows. The pictures of the steps are read from disk and not held together: the
measured peak with nine steps is no whole picture a step above that with three. No timing is asked: the
PC is not quiet.

## Owed, and by whom

- Lines A and B once on a copy of a real photograph at full size, with Relief on, one step of each kind:
  on 600 x 900 pixels a halo, a tile and the light that Relief carries far are all as large as the
  picture. The root says when.
- Line K, and one foreign reader of the layers at 16 bits and of the .psb: the root's. It is to be asked
  for each layer's name, place, size, depth and pixels by itself.
- An editor: UNTRIED. A person opens the file in an editor with layers.

## What is fixed beforehand

- The three views of line H, and the piles.
- A line that fails stays here as failed, with its number, whatever is built after it.
- Not in this step, for they are step P7: a pile that turns under a mouse or a finger, a film, a page that
  answers.

## Where this departs from the reader's first words, and its ruling

1. **The person's steps** have sheets of their own, as the root ruled. The reader: two holes, closed above by
   panes that are held by themselves, by pile four, and by one named way out.
2. **A pane drawn alone** is main's marks in main's drawer on a black and on a white ground, not a page of a
   light colour, on which `compose` draws other inks. It stands.
3. **`S.steps()`** is built under the design's name, on the stack, where main lacks it: `history.Kept.steps`
   has it there. It stands, with the line in A that holds the new one.
4. **Pressed flat, a page of steps is always the pictures,** whatever `show=` says. It stands.
5. **Five lines made in one `with step()`** are one sheet, not one group: one undo by its name takes all
   five, by its number one. It stands.

A third look, before any page was made, changed which file is the export: `develop(S, out=)` reads the settings
file, and a slider step stands only in the history until a desktop writes that file.

A fourth look, at 8dc5f25b4, after the plate's number at line H was seen and before H2 had one: the plate stays
NOT MET, H2 is new, and G has the old way of drawing as a plant. The drawer has changed since A, B and L were
counted, so they and D are counted again.
