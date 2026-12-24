# Lens F: composition. Anything drawn over, round or apart from the picture

**Summary.** For the final author of [toolbox 4](../../docs/proposals/2026-12-agent-toolbox-4.md).
1. The plate and the separation are one tooling: **a list of panes of glass**, one thing on each. Pressed flat
   the list is a plate; pulled apart it is a separation. A page for a browser shows one list both ways.
2. In the owner's words both are examples, and the agent should do "just about anything" here. So the floor is a
   pen, not a plate. Ten drawings that are neither were made with one small pen.
3. "C finished", taken apart into its merge and seven steps, lies together again **0 pixels off**.
4. A saved pile is not a live one: with the dust pane taken out of a file, **no dust comes back**.
5. The design needs **one more call, `compose`, and one noun, *pane***.
6. Main holds more than the text says: a subject's scale, a scale bar, notes on a place, a Layers tab.

All drawing here is plain Python on finished files. None of it is in Strehl. The scripts need `sheet.py` of
round three.

| | |
| --- | --- |
| ![plate](compose/plate.jpg) | ![separation](compose/separation.jpg) |
| **Pressed flat:** pointers, names, size legend, details, a section | **Pulled apart:** the merge, its switches, each step, the words |
| ![ten](compose/ten.jpg) | ![by height](compose/by-height.jpg) |
| **Ten drawings that are neither plate nor separation** | **Nobody asked for this:** the beetle in seven slices by height |

## 1. What the owner means, and what there is
**The picture is [`weevil-plate.jpg`](../../docs/proposals/agent-toolbox-3/gallery/weevil-plate.jpg)** (opened).
It has all that he lists: hairline pointers, names, two size legends, a detail joined to its place by a thin
line, height lines, a section, a text of what was done, and the beetle as large as it is. *Not it, though the
brief named them* (opened): `draft-plate.jpg` is a strip of four test merges; `antenna-plate.jpg` is a
photograph with no word on it. On paper (`weevil-paper.jpg`) the same plate has chewed claws and one foot cut
off.

**What makes it elegant** (ARGUED, one viewer): the animal has most of the page and nothing touches it but
hairlines; one serif for names, one narrow face for facts; every pointer runs level; the side shares one edge;
it says what it does not know ("Species not determined", "good to 4 in 100").

**What Strehl has** (VERIFIED in code on this branch).

| There is | It can | It cannot |
| --- | --- | --- |
| Crop and straighten, called "the Plate tool" in the records (`plate.rs`) | one photograph, upright, centred, on black | hold a second thing: no word, line, or inset |
| A scale for a **subject** (`catalog-subjects.rs`, `ScaleCalibration`): µm a pixel, *measured* on a slide or *entered* | feed the export | say how good it is, or at which depth; a stack's files hold none |
| A scale bar (`scale-bar.rs`) | one bar in one of four corners, burnt in | be moved, or measure an inset; its font is a Windows one |
| Notes: words on a place of the photograph (`develop-layers.rs`) | stand in a list with an eye to switch | leave in an export as a pointer |
| The **Layers** tab: regions, repairs, notes, dust, ground, bar | switch, and reorder regions | take pixels from outside |
| `strehl session`, mode `layers` (experimental build) | several captures on one shared canvas | reach Develop as things on one page |

**Round three** had eleven words here. The final text sends *view, sheet, ruler* to the shelf, and drops
**track, carry, reel, matte** and the sheet's **mark** with no line in `carried-over.md`. Its idea is worth more
than its words: *a mark hangs on the animal, not on the page; no size is typed in pixels.* It is taken up here.

## 2. What was tried, and what it taught
**The separation is real** (MEASURED, `states.py`, `measure.py`, full size, 6444 x 8412, 16 bit). The programs
of the finished Cyphogastra were run again with their parts switched on one after another. Pixels each step
moved by more than 1 of 255: glint rings 2.1 %, haze switch 8.7 %, dust in 56 places 0.48 %, curve and colour 97
%, light map 22 %, pure colour 1.5 %, ground cut 1.4 %.

- **The rule that makes any step a pane:** *the picture after the step, only where the step changed it.* It
  holds for a curve, a cover, a map and a merge switch alike. The pile laid flat equals the chosen file in every
  pixel. With the light map's pane left out 19.8 % of them moved, so the test can fail.
- **A pile in a file is dead.** With the dust pane taken out, 0 of 261,608 covered pixels move (`dust.py`): the
  curve above already holds the covered skin. Strehl must run the steps above again; a file for another program
  must say so.
- **A pane has two faces.** The sum needs its exact pixels. An eye needs *what it did*: patches in amber, a map
  in two colours, a line for the cut. Pressed flat, the second kind shone through as a halo until it was hidden.
- **A separation is only as fine as the agent's steps.** Section 3's `layer(S, skin)` would be one pane. The
  agent's own program had to be opened to get four. `with step('...')` of `words.md` is what gives them.
- **The first pointer missed.** The antenna's square stood 80 px beside it. Strehl can say "this pointer ends on
  the ground", since it has the outline. On the plate four pointers still cross a leg, a foot or an antenna.
- **The files.** One page of 2.1 MB for a browser, with a turn, switches and names to retype
  ([picture](compose/page.jpg)). Seen in one browser, as still pictures; its switches were not clicked, and
  nothing can be dragged yet. A PSD written by hand, eight layers: read back by Pillow, laid together, 0 pixels
  off at 2,400 px; its version 12.2 reads layers 42 bytes off, which the check puts right. Not opened in
  Photoshop, Affinity or Krita.

**The ten** (`ten.py`, a few lines each): an outline round the wing cases; one part lit and the rest dimmed;
arrows with the measured light of both halves; a heat map of what was drawn; a ruler along a leg; a key to three
hard places with their crops; two versions and a divide; the pose to ask for, dashed; the height beside the
animal; its glints as a star chart. **Four marks were enough: line, area, words, picture.** A fifth is needed
under all of them: *what lies behind*, so that glass can dim, lift or colour. *Wrong in them:* the outline
bulges where legs join; the height line crosses a foot; the arrows know the light on the skin, not where the
lamp stood.

## 3. The design
> **A composition is a list of panes of glass. On each lies one thing: a picture, a step, words, lines, or whatever
> your code draws. Each has a place on the page and a place in depth.**

*Layer* already means a step in the picture, a row in Develop, and a mode of `strehl session`; hence *pane*.
```python
c = compose(S, 'plate', page=(418, 356))         # mm. The animal is on the first pane. The same name again: the same page
c.pane('beetle', 'c-finished', box=(44, 24, 226, 295))       # a kept version; or a step, a plane, an array, another stack
c.pane('suture', 'suture', on='beetle', at=(3215, 7350))     # words, hung on a place of the animal: a pointer
c.pane('lit', my_drawing, on='beetle')           # your code, with a pen
c.pane('suture', None)                           # away; undo(c) brings it back
c.apart, c.turn, c.tilt = 1, 52, 8               # pulled apart, and seen from the side. 0 is flat
```

- **One call, one noun, five things a pen has:** `g.line`, `g.area`, `g.words`, `g.picture`, and `g.behind`, the
  light under the glass. Everything else is a tool on the shelf that returns panes: `pointers`, `legend`,
  `detail`, `outline`, `spotlight`, `section`, `key`, `divide`, `story`. The ten above are the first stock.
- **`S.panes()`** gives the photograph's own steps, from the merge to the last layer, each with `.before`,
  `.after`, `.mask`, and `show='did'`, `'after'` or `'mask'`. So a separation is one line.
- **Two addresses, never mixed.** `on='beetle'` counts in `x, y` of that animal's master; without it, mm of the
  page. A thing hung on the animal stays with it when its pane is moved, enlarged, turned or pulled away.
  `c.where(mm, mm)` gives the pane and the master's `x, y`, so `w.why` works from a plate too.
- **The old words act on a composition too:** `look(c)`, `keep(c, name)`, `undo(c)`, `offer`, and `develop(c,
  out='plate.pdf')`. It is a file of its own beside the photograph, with its own history.
- **Numbers may move.** `c.apart = [(0, 0), (4, 1)]`, seconds and values, makes it a film; the place in a stack,
  the light, a divide likewise. *A guess;* round three made its films by scripts.

**By hand.** One page in Strehl, with the list at the side. Drag a pane or either end of a pointer; type in any
word; switch, reorder, add, remove; turn the pile with the mouse; one key presses it flat. Words stay words and
lines keep their points, also those that code drew. **What a hand has moved stays there when the code runs
again.** What code no longer names is switched off, not lost.

**Marks.** Each pane says what it is: *photograph* with its own marks, or *over it*. A pointer is not "drawn" in
the sense of `draw`, since nobody takes it for skin; a spotlight is *toned*. One key takes off all that is not
photograph. **Each fact says where it comes from:** *measured* (and names the record), *told* (by whom), or *by
eye*. A name of a species is always *told*. `legend` asks the subject for its scale. With none it draws a bar in
pixels of the master and says so, as the plate above does; "2.2 times the figure" is true without any.

**What it asks of the steps** (section 15, S2 and P2): each step can give the picture just after it; each keeps
its mask; the master before a merge step is kept or can be made again (0.72 GB each here); one fixed order.

| It leaves as | Today |
| --- | --- |
| a flat picture at a print's size, 16 bit; a PDF whose type stays lines | round three wrote both by script, 320 x 420 mm; no print was made |
| a page that turns in a browser | a sketch, at 1,000 px |
| a file with layers | a sketch, eight bits, at 2,400 px. A whole pane of 16 bits is 0.43 GB (DERIVED), so full size needs the larger PSB form |
| HDR; film | *a guess:* glints above white, words at paper white. Films: round three, by script, not HDR |

**Speed** (ARGUED, nothing timed). Turning needs only small copies of the panes. Switching a photograph's step
costs what `undo` of it costs. Nothing here is on the merge's path.

## 4. On paper
```python
# 1. The labelled plate
c = compose(S, 'plate', page=(418, 356)); c.pane('beetle', 'c-finished', box=(44, 24, 226, 295))
use('pointers')(c, on='beetle', names={'antenna': (2102, 1420), 'suture': (3215, 7350)}, by='eye')
use('detail')(c, at=(3968, 3950), of='beetle', size=840, box=(330, 30, 66, 66), title='Pits')
use('legend')(c, of='beetle'); use('section')(c, along='suture'); use('story')(c)        # what was done, from the recipe

# 2. "C finished", from its master to its words
d = compose(S, 'how it was made', S.panes(show='did') + [c.pane('pointers')]); d.apart = 1; d.turn = 52

# 3. Nobody asked: the beetle in slices by height, each a pane, the claws at the back
height = field(S, 'depth'); e = compose(S, 'by height')
for i, (a, b) in enumerate(slices(height, 7)): e.pane(f'planes {a} to {b}', 'c-finished', inside=between(height, a, b), z=i)
```
All three were drawn with plain arrays; the calls are retold, not run. Crumbs in the slices are the depth
file's.

## 5. Taste: rules to begin from, and a person overrules any
1. The animal first: half the page or more, and no pane covers it without a reason.
2. A pointer is a hairline, level, with at most one bend. It ends *in* its part and crosses as little as it can.
3. Two families of type, few sizes, two greys. Words face the reader. One colour that is not the animal's, and
   only for one meaning.
4. Things at the side share one edge. A detail is joined to its place and says how much larger it is.
5. Say less. Ten names, not thirty. What is not known is written in the same calm type.
6. No box with round corners, no shadow, no glow. Square, ruled, like an instrument.
7. Look at it small and at print size before you offer it. A layout that is not looked at is wrong.

Strehl says, and never blocks: a pointer that ends on the ground, words on words, type under 6 points.

## 6. Exact changes
1. **Section 4, table,** after `draw`: *"| | `compose` | Lays pictures, steps, words and drawings on panes of
   glass: a plate, a separation, anything |"*. "Seventeen calls" becomes "Eighteen" (sections 4 and `words.md`).
2. **Section 4, nouns,** add: *"A pane is one sheet of glass in a composition, with one thing on it."*
3. **Section 8, new part "Compose", after "Draw":** the quoted sentence of part 3 above, its first code block,
   the plate and the separation side by side, and this paragraph: *"Press the glass flat and it is a plate:
   hairline pointers, names, a size legend, details at the side. Pull it apart and you see how the picture was
   made, from the merge to the words. Outline, highlight, arrow, heat map: whatever your agent can draw goes on
   a pane. You can drag, retype, switch or take away each item, and what you moved stays where you put it when
   the code runs again. Every fact says where it comes from. A bar is measured, or it counts in pixels and says
   so."*
4. **Section 8, `layer`,** add: *"Its row stands in the Layers tab that Develop has today."* And: *"A separation
   is as fine as your steps, so give each its own."*
5. **Section 4, "Which way is up? Nothing on main can say":** wrong as it stands. Crop and straighten keeps the
   turn in a file of its own once somebody has clicked the head. Write: *"Only once somebody has clicked the
   head."*
6. **Section 11,** after the marks table: *"What lies over the photograph is not drawn into it. It is listed as
   'over it', and one key takes it off. A fact is measured, told, or by eye."*
7. **Section 15, two rows for the picture's track:** *"P5, `compose`, flat: panes, pen, the page by hand. There
   already: script for a sheet, scale and bar. Done when a person who has not seen it moves, retypes and removes
   one pointer, the agent's code runs again, and the hand's places stand; a bar over a slide photographed at the
   same setting is within 1 in 100; a page with only the photograph on it has the exported file's pixels."*
   Stands on P1 and the history of P2. *"P6, apart: `S.panes()`, the view that turns, a file with layers. Done
   when the pile pressed flat equals the export in every pixel, and one pane left out fails that; a step
   switched off there gives the picture that P2 gives without it; a second program opens the layered file and
   gets the same picture."* Stands on S2 and P2. Their size is for the final author to judge.
8. **`carried-over.md`:** *"track, carry, reel, matte, mark: a pane's number may move; the others are shelf
   tools."* **`wishes.md` 49:** main holds a scale for a subject; missing are its error, its depth, and a slide
   on this rig. **`tonight.md`:** a row for `compose`: `experiments/agent-toolbox-4/compose/`.
9. **Room:** about 35 lines. To cut: the sample search in section 12 and "The judges can be fooled" in section
   14, if their text moves to `tool-card.md` and `evidence.md`.

## 7. Doubts
- One animal, on black. On paper the greys and the soft outline are harder.
- The merge's steps and the dust stand under a plain curve of the sketch, not Strehl's Develop.
- Whether a hand's change can always be told from the code's is easy for named things and open for a function
  that draws three hundred stars. Perhaps such a pane moves only as one.
- A separation may be looked at once; a plate can hang on a wall. If only one is built, P5.
- The names of parts are an agent's. A wrong name in elegant type is believed.
