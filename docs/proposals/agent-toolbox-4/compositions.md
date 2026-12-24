# Agent toolbox 4: compositions

The detail behind "Compose" in section 8 of [the final design](../2026-12-agent-toolbox-4.md). It rests on [one
lens's note](../../../experiments/agent-toolbox-4/compose.md), whose drawings are plain Python on finished
files. **None of it is in Strehl.** The calls below are a design and were not run.

> **A composition is a list of panes. On each lies one thing: a picture, a step, words, lines, or whatever your
> agent's code draws. Each has a place on the page and a place in depth.**

## The two things you asked for, on paper

```python
c = compose(S, 'plate', page=(418, 356))         # mm: width, height
c.pane('beetle', S, box=(44, 24, 226, 295))      # left, top, width, height. S is live; a kept name is pinned
use('pointers')(c, on='beetle', names={'antenna': (2102, 1420), 'suture': (3215, 7350)}, source='seen')
use('detail')(c, at=(3968, 3950), of='beetle', size=840, box=(330, 30, 66, 66), title='Pits')
use('legend')(c, of='beetle')                    # the scale of the pass it shows; without one it counts pixels
use('section')(c, along='suture')
use('story')(c)                                  # what was done, read from the recipe
look(c); develop(c, out='plate.pdf')             # lines stay lines, and type stays type

d = compose(S, 'how it was made', S.steps(show='did'))
d.apart, d.turn, d.tilt = 1, 52, 8               # 0, 0, 0 is flat
d.pane('dust', None)                             # the page without the dust step. The photograph stays
```

**A plate can be three lists and a loop.** An agent that had only the text set a [lanternfly's
plate](../../../experiments/agent-toolbox-4/trial-lanternfly/plate.jpg) so, in 95 lines of plain Python, most of
them the drawing that `compose` would do. Each word hangs on a place of the animal, so it stays right when the
figure moves:

```python
labels = [('Head', (2090, 1180), 'seen'), ('Black spot', (1380, 4830), 'seen'), ('Net of pale veins', (1560, 7300), 'seen')]
details = [('The right eye, and white flocks', (2580, 1290), 720), ('Where a black spot ends', (4070, 3560), 620)]
S.frame = dict(turn=13)                          # head up; no address moves
for words, at, source in labels:
    use('pointers')(c, on='lanternfly', names={words: at}, source=source)
for i, (words, at, size) in enumerate(details):
    use('detail')(c, at=at, of='lanternfly', size=size, box=(330, 30 + 74 * i, 66, 66), title=words)
```

Its words came from four places: a record, a measurement, the agent's own reading, and *the owner's to give*.

**And one that nobody asked for:** the beetle in slices by height, each slice a pane, the claws at the back.

```python
height = field(S, 'depth')
e = compose(S, 'by height')
for i, (a, b) in enumerate([(0, 40), (40, 80), (80, 131)]):
    e.pane(f'planes {a} to {b}', 'deep', inside=(height >= a) & (height < b), z=i)
```

## What a pane has

| | |
| --- | --- |
| **What lies on it** | the photograph, `S`, as it stands now; a kept version, which is *pinned*; a step, a plane, an array, another stack, a composition, words, or a function with a pen |
| **Its name** | the second word of the call. A hand's change hangs on it: what was moved, retyped or taken away stays so when the code runs again, and the run lists what it left alone |
| **Where** | `box=` is left, top, width, height, in mm of the page. `on=` names another *pane*, and `at=` a place there in the master's `x, y`, or a part: `on='beetle', at=foot`. With both, `at=` is where a pointer ends and `box=` where its words stand; without `box=` Strehl places them. The same beetle may lie on a page twice. A thing hung on the subject stays with it when its pane is moved, enlarged, turned or pulled away. Hung on a part, it follows the part into a new pose; untried |
| **How deep** | `z=`, counted in panes from the back, and `c.apart` for the whole pile |
| **In company** | `group='Latin'` gives several panes one switch and one handle: names in three languages, or a name with its line and its detail |
| **Its switch, its strength, its history** | as for a layer. `keep(c, name)`, `undo(c)` and `offer` act on a composition too. From its first `keep` it is a [study](commons.md#studies) |

`c.where(mm, mm)` gives the pane and the master's `x, y`, so `w.why` can be asked from a plate. `c.at(pane, x,
y)` gives the millimetres, so a line can join two beetles. `put(c, 'my plate')` puts the study on the shelf for
the next animal, with the places on the page that a hand gave it. Any of its numbers may run along a time line
or be left free ([below](#compositions-that-move-and-answer)).

**A page is a file of its own** beside the photograph, with a history of its own that the photograph's names. A
live pane follows the photograph: after "undo the legs" the plate shows them as they lay, its details and its
line of marks change too, and `story` drops its sentence about them. A pinned pane stays, and the page prints
which version it shows. In a trial a plate still showed the old picture, and its line about the light was false.

## The pen

A function that gets a pen, `g`, may draw anything on its pane. No tool of the shelf is needed.

| Call | Arguments |
| --- | --- |
| `g.line(points, ...)` | a list of `x, y`; `width=0.1`, `colour='amber'`, `dash=None`, `closed=False`, `ends=None` or `'arrow'` |
| `g.area(where, ...)` | points, or a mask; `colour=`, `strength=0.3`; `values=` with an array makes a heat map |
| `g.contours(field, every=10)` | lines of equal value, each with its number, or both numbers; broken where the field is silent |
| `g.words(text, at, ...)` | `size=8` in points, `face='serif'` or `'narrow'`, `colour=`, `turn=0`, `source=` |
| `g.picture(what, box, ...)` | an array, a version or a place: `at=`, `size=`, `zoom=` |
| `g.behind(where, ...)` | the light under the pane: `gain=`, `tint=`. So a highlight lifts, dims or tints without touching the photograph |

Places are the master's `x, y` when the pane hangs on a subject, and mm of the page when it does not. Widths are
always mm, and type is in points. What a pen drew is kept as lines, areas and words, so a hand can move it while
no code runs. By hand a person can draw a line, a ring or a stroke too, and an agent can make it fine.

```python
def lit(g):                                      # one part in its light, the rest dimmed, a ring and a word
    g.behind(outline, gain=0.3); g.behind(mirrors, gain=3.3)
    g.line([(2300, 5200), (3150, 5120), (3150, 6950), (2500, 7000)], width=0.1, colour='amber', closed=True)
    g.words('mirror', at=(3300, 5100), size=9, source='seen')
c.pane('lit', lit, on='beetle')
```

## A separation is a page

`S.steps(show=)` gives the photograph's own steps, and on a page each becomes a pane. Take one out, and the page
shows the picture without it; Strehl runs the steps above it again. The photograph stays as it is until somebody
presses *take it over*, or calls `undo(S, step='dust')`. That is one step in its history, with its undo. A pane
for a step of the merge needs the master before it: one render, if that is gone.

## Compositions that move and answer

The owner asked whether agents can make "the animations and interactive media", and expects yes. They can, with
this. **It is designed, not built, and reviewed once; scripts did all that is named below.**

**Where a number may stand, three things may stand:** a number, a time line, or a number left free. That holds
for every handle of a pane (its strength, its switch, the handles of a tool on it), for its place (`box=`,
`at=`, `z=`), and for the whole pile (`c.apart`, `c.turn`, `c.tilt`). **What lies on a pane may be a function of
the seconds too.** Half of this week's films need that: a view that swings inside the lens, a pour of focus and
a passage between two beetles change what lies on the pane, and not the pane.

```python
shine = field(S, 'shine')
c = compose(S, 'two lights', page=(120, 160))
c.pane('body', field(S, 'matte'), box=(0, 0, 120, 160))
c.pane('shine', shine, on='body', adds=True, strength=[(0, 0), (3, 1), (6, 1)])     # a time line: seconds and values
c.turn = lambda t: 20 * numpy.sin(t)                                     # or any function of the seconds
develop(c, out='two-lights.mp4', size=1080)

e = compose(S, 'swing')                                                  # and what lies on a pane may change
e.pane('view', lambda t: field(S, 'eye', at=(0.6 * numpy.sin(t), 0)))
develop(e, out='swing.mp4')

c.pane('shine', shine, on='body', adds=True, strength=free(0, 1.5, start=1, words='mirror light'))     # a dial
c.pane('crossed', 'crossed', on='body', inside=free('finger'))           # a finger paints where it shows
c.turn = free(-60, 60)                                                   # a drag turns the pile
develop(c, out='two-lights.html')
```

- **Between two pairs of a time line** the value goes evenly, in linear light where it is light. A pen's
  function reads the seconds as `g.t`, so three hundred stars can each go their own way.
- **A pane lies over what is below it, or adds to it.** With `adds=True` it is added as light, before the curve,
  and what lies below must not hold that light already. The dial needs this: matte light, plus a share of what
  bounced once. Laid on a finished beetle it would count that light twice.
- **`free` is a kind of number and no call.** In a still and in a film it stands at `start`. In Develop it is a
  slider, on a page a dial, a drag, a switch or a finger.
- **A film** is made picture by picture, each the composition at that second. What moves only on the page (a
  turn, a switch, a mix, a place) is quick. A function that makes a new picture for each second runs for each
  frame, and Strehl says first how many runs that is.
- **A page is one file.** It needs no network and no Strehl. A browser can do these by itself: show and hide a
  pane, mix two pictures, slide a divide, turn the pile, hang words on places, take a finger's mask. It cannot
  run a merge or a tool. So such a handle is worked out before, at a few values, `free(0, 1, at=9)`.
- **A handle of a layer or a tool is run at full size at its fixed values, in a film as on a page;** frames
  between are mixed from the nearest two, and say *between*. At about 10 s a run (DERIVED), nine values are a
  minute and a half; every frame of six seconds would be half an hour, for one layer. It is not run at the size
  of the film: a tool's margin and grain count the master's pixels, so that would be another picture.
- **On a page one such handle moves at a time,** and the others stand at their start. Two together would be 81
  pictures. This week's page spent about 1.4 MB on each (DERIVED), so one handle is some 13 MB, and two would be
  over 110. In a film the values lie along the one time line, so several may move together.
- **What moves pixels is never mixed.** Halfway between two poses a mixture shows two legs at once. So a pose
  steps from one fixed value to the next, or in a film is run for every frame.
- **First Strehl says how many runs and how many MB** it will be.
- **More than that is the agent's own script,** `develop(c, out='x.html', script='mine.js')`. Nothing is
  forbidden there. The page is then marked *own script*, and from a stranger it is a stranger's program
  ([commons](commons.md#a-strangers-tool)).
- **What a finger or a dial answered** comes back as a short text, as for an `offer`: `asks(S)[2].read(text)`.

**Marks hold in every frame.** The line of marks is worked out for each picture, not for the file. When a foot
moves for two seconds, *moved* stands there for those two seconds, and in the file's own words for good. On a
page it is one tap away and follows the dial: past the filter's darkest point it says *computed*. A film of a
crossed beetle says that no such animal was photographed, in the picture itself, since a frame travels alone.

**What leaves the house** is guard 2, for a film or a page as for a still. A page holds the pictures that it
shows, at the size that it shows them, and its own small program. It never holds a capture, a master, a path, or
a program of the engine. The writer lists every picture in the page, its size and its source, and refuses what
is not listed: a search of bytes would not find a master that was packed again. Guard 2 shows that list, with
every picture that is hidden at the start. But whoever has the page has its pictures.

**What was made this week, by scripts:**

| | What moves or answers | Where it stands |
| --- | --- | --- |
| films | one beetle's form passes into another's, 24 s; an upper wing peeled off a lower; a pour of focus down the wing case, 11 s; a view that swings inside the lens; the polariser's dial; a stack arriving line by line, 15 s; a scarab taken apart | [the first studies](inventions.md), as frames; two small films lie in the record |
| `two-lights.html` | a ruler between two lights, and a finger that lays the second over the first. 2.8 MB, no network | tried in a browser with a scripted finger; nobody has touched it on a telephone |
| `separation.html` | a pile that turns, with switches | a sketch of 2.1 MB at 1,000 px; its switches were not clicked |

**What is missing.** In Strehl all of it: the time line, `free`, the page's program, a writer for film. The
scripts packed their films with ffmpeg and its x264 encoder (VERIFIED in the scripts), which is under the GPL.
**Strehl links, bundles and starts no encoder under the GPL or LGPL, nor by a build option.** It already carries
an AV1 encoder, rav1e, for AVIF stills (VERIFIED), under BSD-2. A film from it needs a writer for the file round
it (MIT, Apache-2.0 or BSD), and its time for one minute of film is unknown. **For a telephone** the frames go
to the system's own H.264 encoder where there is one; else AV1, and it says so, for an iPhone plays AV1 only
from the 15 Pro on (a trade source, by the review). Whether a system's encoder keeps black clean is not known.
Films are not HDR. Sound is not thought of. Step P7 builds this.

## What was tried

Pictures of what agents built are in [the first studies](inventions.md).

![Ten drawings that are neither a plate nor a separation](../../../experiments/agent-toolbox-4/compose/ten.jpg)

- **The ten,** a few lines each: an outline round the wing cases; one part lit and the rest dimmed; arrows with
  the measured light of both halves; a heat map of what was drawn; a ruler along a leg; a key to three hard
  places with their crops; two versions and a divide; the pose to ask for, dashed; the height beside the animal;
  its glints as a star chart.
- **Any step can be a pane:** the picture after the step, only where the step changed it. That holds for a
  curve, a cover, a map and a switch of the merge alike. The chosen Cyphogastra, taken apart into its merge and
  seven steps, lies together again 0 pixels off, at full size. With one pane left out 19.8 % of them moved, so
  the test can fail (MEASURED).
- **How much each step moved** (by more than 1 of 255): curve and colour 97 %, light map 22 %, haze switch 8.7
  %, glint rings 2.1 %, pure colour 1.5 %, ground cut 1.4 %, dust 0.48 % (MEASURED).
- **A step has two faces.** The sum needs its exact pixels, `show='after'`. An eye needs what it *did*,
  `show='did'`: patches in amber, a map in two colours, a line for a cut. `show='mask'` is the third.
- **A saved pile is dead.** With the dust pane taken out of a file, 0 of 261,608 covered pixels moved. So the
  steps are run again by Strehl, and a file for another program says that its panes are pictures.
- **A separation is only as fine as the steps.** One function that does four things is one pane. `with
  step('mirrors'):` parts a script.
- **Pointers miss.** One stood 80 px beside its antenna, one 280 px off a rim, one that said *hairs* ended on a
  leg. Each was seen only on the finished page. So Strehl says when a pointer ends on the ground, when words lie
  on words, and when type is under 6 points. It blocks nothing.

## Every word has a source

| Source | Means | Prints |
| --- | --- | --- |
| *record* | read from a file that is named, `source='record: slide 3'`: the merge's log, the recipe, a slide | as type, the record in the plate's list |
| *seen* | the agent read it off the picture, and nobody checked | with a small mark |
| *given* | a person said it: a species, a place, a collector | as type, with who |
| none | a title, a poem, an ornament: it states nothing | as type |
| *open* | no record says it | an empty frame in one colour, until a person fills it |

- A folder's name is no record of a species. A trial's "butterfly" was only a file's word.
- **The size legend** asks `S.scale` of the pass it shows: micrometres a pixel, *measured* on a slide or
  *typed*. Strehl keeps one for each subject, which would be wrong for a closer capture of it, and burns one bar
  into an export (VERIFIED, `catalog-subjects.rs`, `scale-bar.rs`). It does not say how good the value is, or
  for which depth. The three stacks hold none. "2.2 times the figure" is true without any.
- **What was changed in the subject** stands in words when a reader could take a false fact from it: see
  [parts](parts.md#when-a-plate-must-say-it).

## Which word for what

| Word | Changes the photograph? |
| --- | --- |
| *layer* | yes: a step in the picture, a row in the Layers tab that Develop has today |
| what `retouch` makes | yes: a layer that covers, completes or moves a part |
| *step* | it is the photograph: whatever stands in its list, from the merge to the last layer |
| *pane* | no: it lies over the photograph, or beside it |

`strehl session` has a mode called `layers`: a master for each lamp. That is several *passes* here. The Layers
tab already lists regions, repairs, notes, dust, ground and bar, each with an eye (VERIFIED,
`develop-layers.rs`). A note there is words on a place, and becomes a pointer by one click.

## Taste: advice to begin from, and a person or an agent may break any

1. The subject first: half the page or more, and no pane covers it without a reason.
2. A pointer is a hairline, level, with at most one bend. It ends *in* its part and crosses as little as it can.
3. Two families of type, few sizes, two greys. Words face the reader. One colour that is not the subject's, with
   one meaning.
4. Things at the side share one edge. A detail is joined to its place, and says how much larger it is.
5. Say less. Ten names, not thirty. What is not known is written in the same calm type.
6. No round corners, no shadow, no glow. Square and ruled, like an instrument.
7. Look at it small, and at print size, before you offer it.

## How it leaves

| As | Today |
| --- | --- |
| a flat picture of 16 bits; a PDF whose type stays lines | written by script in round three; no print was made |
| a page that turns or answers in a browser | two sketches by hand, [below](#compositions-that-move-and-answer) |
| a file with layers for another program | a sketch by hand, eight bits, 2,400 px; not opened in any paint program |
| film | a dozen by script, [below](#compositions-that-move-and-answer) |
| paths for a cutter or a pen, `out='lines.svg'` | written by script, not cut |
| two plates for one print, ink and clear varnish, `plates={'varnish': shine}` | [an idea](inventions.md#two-plates-for-one-print); nothing printed |
| a plate of silver under the ink, `plates={'silver': shine}, under=True` | a print file was written; [nothing printed](inventions.md#the-mirror-printed-with-a-mirror) |
| grooves for a sheet that shows depth, `out='grooves.svg'` | computed, and tested on the file; [nothing cut](inventions.md#a-beetle-cut-in-light) |
| HDR | *a guess* |

`out=` ends in `.tiff`, `.pdf`, `.html`, `.mp4`, `.svg` or `.psd`. In a PDF the fonts are the PC's own and may
not be free to travel. **The desktop lacks most of this** (VERIFIED by a review): a page in millimetres, lines
and words that a hand can pick, a view that turns, writers for PDF, film, pages and layered files, a Python. A
turn without perspective is only slanted pictures (ARGUED).

**Speed** (ARGUED, nothing timed). Turning needs small copies only. Switching a step of the photograph costs
what `undo` of it costs. Nothing here is on the merge's path.

## Doubts

One animal, on black: on paper the greys and the soft edge are harder. Whether a hand's change can be told from
the code's is easy for named panes, and open for a function that draws three hundred stars; perhaps that moves
only as one. A wrong name in elegant type is believed.
