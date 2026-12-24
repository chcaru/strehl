# Agent toolbox 4: compositions

The detail behind "Compose" in section 8 of [the final design](../2026-12-agent-toolbox-4.md). It rests on [one
lens's note](../../../experiments/agent-toolbox-4/compose.md), whose drawings are plain Python on finished
files. **None of it is in Strehl.** The calls below are a design and were not run.

> **A composition is a list of panes. On each lies one thing: a picture, a step, words, lines, or whatever your
> agent's code draws. Each has a place on the page and a place in depth.**

## The two things you asked for, on paper

```python
c = compose(S, 'plate', page=(418, 356))
c.pane('beetle', 'deep', box=(44, 24, 226, 295))
use('pointers')(c, on='beetle', names={'antenna': (2102, 1420), 'suture': (3215, 7350)}, source='seen')
use('detail')(c, at=(3968, 3950), of='beetle', size=840, box=(330, 30, 66, 66), title='Pits')
use('legend')(c, of='beetle')                    # asks S.scale; without one it counts pixels and says so
use('section')(c, along='suture')
use('story')(c)                                  # what was done, read from the recipe
look(c); develop(c, out='plate.pdf')             # words stay words and lines stay lines

d = compose(S, 'how it was made', S.panes(show='did'))
d.apart, d.turn, d.tilt = 1, 52, 8               # 0, 0, 0 is flat
```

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
| **What lies on it** | a kept version, a step, a plane, an array, another stack, a composition, words, or a function with a pen |
| **The pen** | `g.line`, `g.area`, `g.words`, `g.picture`; and `g.behind`, the light under the pane, so that a highlight can lift, dim or tint it |
| **Where** | `on='beetle'` counts in `x, y` of that subject's master; without it, millimetres of the page. A thing hung on the subject stays with it when its pane is moved, enlarged, turned or pulled away. It hangs on a *part* where one is named, and then follows it into a new pose |
| **How deep** | `z=`, and `c.apart` for the whole pile |
| **Its switch, its strength, its history** | as for a layer. `keep(c, name)`, `undo(c)` and `offer` act on a composition too |

`c.where(mm, mm)` gives the pane and the master's `x, y`, so `w.why` can be asked from a plate. *A guess:* any
number may move with time, `c.apart = [(0, 0), (4, 1)]`, and then it is a film.

**A composition is a file of its own** beside the photograph. It hangs on its picture: when that changes, the
plate is drawn again, its details and its line of marks too. In a trial a plate still showed the old picture,
and its line about the light was false.

## What was tried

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
| *record* | read from a file that is named: the merge's log, the recipe, a slide | as type, the record in the plate's list |
| *seen* | the agent read it off the picture, and nobody checked | with a small mark |
| *given* | a person said it: a species, a place, a collector | as type, with who |
| *open* | no record says it | an empty frame in one colour, until a person fills it |

- A folder's name is no record of a species. A trial's "butterfly" was only a file's word.
- **The size legend** asks `S.scale`: micrometres a pixel, *measured* on a slide or *typed*. Strehl keeps this
  for each subject and burns one bar into an export (VERIFIED, `catalog-subjects.rs`, `scale-bar.rs`). It does
  not say how good the value is, or for which depth. The three stacks hold none. "2.2 times the figure" is true
  without any.
- **What was changed in the subject** stands in words when a reader could take a false fact from it: see
  [parts](parts.md#when-a-plate-must-say-it).

## Which word for what

| Word | Changes the photograph? |
| --- | --- |
| *layer* | yes: a step in the picture, a row in the Layers tab that Develop has today |
| what `draw` makes | yes: a layer that covers, completes or moves a part |
| *pane* | no: it lies over the photograph, or beside it |

`strehl session` has a mode called `layers`: a master for each lamp. That is several *passes* here. The Layers
tab already lists regions, repairs, notes, dust, ground and bar, each with an eye (VERIFIED,
`develop-layers.rs`). A note there is words on a place, and becomes a pointer by one click.

## Taste: rules to begin from, and a person overrules any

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
| a page that turns in a browser | a sketch, 2.1 MB, at 1,000 px; its switches were not clicked |
| a file with layers for another program | a sketch by hand, eight bits, 2,400 px; not opened in any paint program |
| film; HDR | *a guess* |

**Speed** (ARGUED, nothing timed). Turning needs small copies only. Switching a step of the photograph costs
what `undo` of it costs. Nothing here is on the merge's path.

## Doubts

One animal, on black: on paper the greys and the soft edge are harder. Whether a hand's change can be told from
the code's is easy for named panes, and open for a function that draws three hundred stars; perhaps that moves
only as one. A wrong name in elegant type is believed.
