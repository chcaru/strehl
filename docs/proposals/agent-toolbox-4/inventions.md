# Agent toolbox 4: inventions, a gallery

What agents built in one day on the owner's captures, with plain arrays and none of the calls of [the final
design](../2026-12-agent-toolbox-4.md). It is here to show what a few open doors are worth, and what each thing
asked of them. The owner's word on it: "keep pushing the boundary. advance the frontier. be avant garde."

**How to read it.** Each has one picture, what it is, what it needed, and where it is weak. *Not found* means:
not whole on the first page of about one search. That is weak evidence and no claim of being first. One agent
made, measured and judged each of these; nobody has checked them. The figures are MEASURED by their makers
unless a label says otherwise.

## The finished thing

### A labelled plate, and nine others like nothing else

![A labelled plate of the Cyphogastra](../../../experiments/agent-toolbox-4/compose/plate.jpg)

- **What:** hairline pointers, names, a size legend, details at the side, a section. Ten more drawings came from
  the same small pen ([all ten](../../../experiments/agent-toolbox-4/compose/ten.jpg)).
- **Needed:** `compose`, panes, one address for ever.
- **Weak:** one animal on black; the first pointer stood 80 px off; a name in elegant type is believed.
  *Script.*

**Three cold agents made plates too,** from the text alone: [two wings of a
dragonfly](../../../experiments/agent-toolbox-4/trial-dragonfly/plate.jpg), [a
butterfly](../../../experiments/agent-toolbox-4/trial-butterfly/plate.jpg), and the lanternfly below. Without
being asked, each marked what no record says. That is why every word now has a source.

![A plate of a lanternfly](../../../experiments/agent-toolbox-4/trial-lanternfly/plate.jpg)

### A layered separation

![The picture pulled apart into its steps](../../../experiments/agent-toolbox-4/compose/separation.jpg)

- **What:** the photograph as a pile of its own steps, from the merge to the words. Laid flat it is the picture
  again, 0 pixels off.
- **Needed:** `S.steps()`, each step's mask, and a history that can run again.
- **Weak:** the pile in a file is dead: with the dust pane out, no dust comes back. *Script.*

### The picture that is answered with a finger

![The page as offered, painted, and its answer](../../../experiments/agent-toolbox-4/invent-outputs/two-lights-page.jpg)

- **What:** one page for a telephone that holds the harsh and the crossed light. A ruler runs between them, a
  finger lays either where it is wanted, and a short text comes back that repaints the full-size file in 13 s.
- **Needed:** two passes on one canvas; an answer that may be a mask, and a way back for it: now `offer(...,
  paint=True)` and `.read(text)`.
- **Result:** a scripted finger's mask came back to 0.0005 in the mean and 0.014 at worst. Not found.
- **Weak:** nobody has touched it on a real telephone, and some may open the file without running it. It shows
  2,400 px, so the finest hairs are judged small.

### The stack as lines

![Every line is one position of the focus, standing at its height](../../../experiments/agent-toolbox-4/invent-outputs/stack-of-lines-standing.jpg)

- **What:** the animal drawn only by its own focus planes. Each of 129 lines is one position of the focus,
  filled with the photograph. Also
  [flat](../../../experiments/agent-toolbox-4/invent-outputs/stack-of-lines.jpg), as a film, and as paths for a
  machine.
- **Needed:** `field(S, 'depth')`, a pen, a file of paths.
- **Result:** seen small, the lines are the photograph again, correlation 0.97. The crossed capture, a second
  stack, gives lines 0.39 planes away at the median. Not found.
- **Weak:** legs fall into bars, since a cell of depth is 16 px. The dark walls under the leg joints are false.
  The height is set by eye.

### Two plates for one print

![The body for ink, the shine for clear varnish](../../../experiments/agent-toolbox-4/invent-outputs/two-plates.jpg)

- **What:** the crossed light for matt ink, harsh less crossed light for clear varnish. A print's glints would
  then flash when the sheet is turned. **An idea with two pictures;** nothing was printed.
- **Weak:** the ratio of the two exposures was guessed. Varnish shines white, and this beetle red, gold and
  green. Paintings are reproduced with printed gloss already; no specimen was found.

## The light

### Two lights taken apart

![As captured, mirror light alone, matte light alone](../../../experiments/agent-toolbox-4/invent-physics/two-lights-2400.jpg)

- **What:** harsh light less scaled crossed light leaves what bounced once off a mirror. The animal's own eyes
  and a foot pad, matte in both captures, set the scale: 2.87, 2.95 and 2.92 in red, 2.80, 2.88 and 2.82 in
  green.
- **The dial:** from mirror light alone, through *as captured*, to *fully crossed*. It is the polariser turned
  after the capture, and further than one can turn it ([five stops of
  it](../../../experiments/agent-toolbox-4/invent-physics/dial-frames.jpg)).
- **Needed:** two passes; the field names `shine` and `matte`.
- **Weak:** one pair, one beetle, one lamp. Blue does not agree (1.93 to 2.49). Opaque dirt leaves dark holes
  ([four places, two of them
  wrong](../../../experiments/agent-toolbox-4/invent-physics/two-lights-full-size.jpg)). Both masters carry
  uncleared switches. Subtracting two such shots is old; a dial past the filter was not found.

### Crumbs found by how they send light back

![48 found things, three views each](../../../experiments/agent-toolbox-4/invent-physics/crumbs-48.jpg)

- **What:** a thing on the shell that is matte, and lighter than the skin round it in crossed light, is probably
  a crumb. 9,214 things, no place typed. The pits stay.
- **Weak:** of 48 drawn by chance about 36 were dirt, by its author's own eye (ARGUED). It takes orange skin in
  the seam for dust, and fibres leave black holes. On places that another agent had typed it did no better than
  plain greyness. **A tool for the shelf, tried on one animal, and never a default.**

### Pits are bent mirrors

![Six glints of six pits, followed through focus](../../../experiments/agent-toolbox-4/invent-physics/bent-mirrors-2400.jpg)

- **What:** the glint of a pit is a line, and past focus a second line at right angles to it. The two depths
  tell how the wall is bent. How the glint walks may tell which way it faces (ARGUED).
- **Needed:** `w.planes`: the blurred planes, which a stacker throws away.
- **Result:** near and far planes agree, r = 0.96; with another glint about -0.1. 56 of 239 glints were lone and
  clean enough.
- **Weak:** no radius in micrometres, and no known mirror was tested. **A measured curiosity.**

### The light cut open

![Above the wing case in focus, below its planes cut along the line](../../../experiments/agent-toolbox-4/invent-outputs/light-cut-open.jpg)

- **What:** 116 planes of one place, sliced from the side. A glint is a beam that narrows, crosses at the skin
  and opens again.
- **Needed:** `look(w.planes, along=...)`.
- **Result:** 161 glints cross one plane from where the skin round them is sharpest; places taken by chance, 6.
  The light of the whole window changes by 4.6 % over all planes.
- **Weak:** the depth is drawn to fit the page. One place of one animal. Side slices are daily work in
  microscopy; as a finished picture, not found.

### One stack, two lights: an idea

Shoot the planes in turn under two lamps, and deal them out as two passes. On two beetles every second plane
keeps 92 % and 99 % of the finest detail in the tenth of places that lose most. The price is noise, and lamps
that must not drift. **It touches a patent, US 9100581, which must be read before building.** Nothing is
promised.

## The body

### The animal taken apart

![A scarab in 48 parts](../../../experiments/agent-toolbox-4/invent-agent/taken-apart.jpg)

- **What:** one map of 48 named parts with joints. From it came a still, a film
  ([frames](../../../experiments/agent-toolbox-4/invent-agent/film-frames.jpg)), and a tray with each part
  beside its twin, measured ([laid out](../../../experiments/agent-toolbox-4/invent-agent/laid-out.jpg)). Put
  back, 0 values differ.
- **Needed:** masks with names, joints and an order: now the *body*.
- **Weak:** the outlines were typed by hand. The names are an agent's reading until somebody checks them. A part
  that leans measures short, so a length mixes pose with anatomy: one hind shin reads 10 % longer than its twin.
  A strip of abdomen became a spear. Exploded views from pictures exist, made with a person's hand; from one
  photograph of a jointed animal, not found.

### A foot completed, six legs posed

![As captured; completed and posed; what was moved and drawn; the false way](../../../experiments/agent-toolbox-4/synthetic/whole.jpg)

- **What:** a torn foot completed from the other side ([full
  size](../../../experiments/agent-toolbox-4/synthetic/torn-foot-completed.jpg)), and six legs in one pose. 0.8
  % drawn, 15 % moved.
- **Needed:** `retouch`, joints, `twin`.
- **Weak:** the pose of a drawn foot is a guess: 30 degrees off where the answer was known. The fourth beetle is
  the warning: one half laid over the other.

## The eye

### The hunt that knows its own blindness

![Five real faults, and what the eye found of the planted ones](../../../experiments/agent-toolbox-4/invent-agent/hunt.jpg)

- **What:** an agent looks at every pixel of a finished picture at full size, with 24 faults hidden in a copy,
  and is told what it missed. 18 of 24 at full size, 8 of 24 at 2,400 px. Never a patch slightly too light: 0 of
  9.
- **What it brought:** five real faults in a chosen picture that its record did not name, one of them through
  the blind trial below: a seam that a cover shifts, a bite the outline took out of a knee, a torn hem, and two
  flat places of the merge. The capture under the other light proved those two. None shows on a telephone.
- **From the maker of that picture:** three of the five came from its own outline and cover, and it "had never
  looked at those again in the finished picture". So the hunt walks the *finished* file, not chosen places, with
  the other capture beside each view, shadows lifted, and the agent's own outline and covers drawn on top.
- **Needed:** `look(S, at='all', plant=24)`; a second pass as witness.
- **Weak:** the finder wrote the hiding program and knew the eight kinds. One picture, one finder. The miss rate
  speaks of the planted faults only: **a clean hunt proves no clean picture.** Planted targets test the staff at
  airports; for an agent on its own picture, not found.

**Drawn or not?** Of 24 small crops, half of them covered, the same agent named 18 rightly ([the
sheet](../../../experiments/agent-toolbox-4/invent-agent/blind.jpg)). By guessing, 18 or more comes up twice in
a hundred trials.

### Eleven rooms

![Eleven pictures found inside one](../../../experiments/agent-toolbox-4/invent-agent/eleven-rooms.jpg)

- **What:** an agent walked the whole animal at full size and brought back eleven pictures that were in it. The
  marks: cut out, nothing else done.
- **Needed:** the hunt's walk; `develop(S, frame=...)`.
- **Weak:** they were chosen by the one who offers them. Nobody has said he wants one.

## Ideas that nobody built

| Idea | Rests on |
| --- | --- |
| A **book of faults**: each explained fault stays as a small window with its true answer, and every new rule is run over it | windows, S1 |
| A **witness shot**: the fewest planes under the other light that settle one question | `ask`, a window |
| The **library heals backwards**: a cure found on one animal is tried at night on the others, where the fault shows | recipes, S2 |
| An **edition that is the stack**: 129 sheets, on each one line burning, all of them together the animal | the stack as lines |
| A **wing as real glass**: two grounds, black and grey, tell what it lets through | `S.passes` |
| The **finest true detail at each place**, as a map that sharpening and print size obey | half-merges |
| **Lines for fingertips**: every fifth line raised, for somebody who cannot see | the stack as lines |

**Tried, and it failed:** glints that twinkle as the view moves across the lens (the lamp is too broad), and the
bend of pits from two depth files (it needs the planes).

**The notes,** each with a table of seventeen or eighteen ideas, its searches and its doubts: [what only an
agent makes possible](../../../experiments/agent-toolbox-4/invent-agent.md), [light, material and
depth](../../../experiments/agent-toolbox-4/invent-physics.md), [what a finished thing can
be](../../../experiments/agent-toolbox-4/invent-outputs.md),
[composition](../../../experiments/agent-toolbox-4/compose.md), [the synthetic
subject](../../../experiments/agent-toolbox-4/synthetic.md).

## Second wave

Six more lanes are building. Their work is added here when it is in.
