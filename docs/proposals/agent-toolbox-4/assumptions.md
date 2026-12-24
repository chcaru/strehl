# Agent toolbox 4: what the design assumes, and other situations

Behind the paragraph of the same name in section 14 of [the final design](../2026-12-agent-toolbox-4.md). It
rests on [one lens's thirty-three situations](../../../experiments/agent-toolbox-4/situations.md) and on three
trials by agents who had only the text: [two dragonfly
wings](../../../experiments/agent-toolbox-4/trial-dragonfly.md), [a
butterfly](../../../experiments/agent-toolbox-4/trial-butterfly.md) and [a
lanternfly](../../../experiments/agent-toolbox-4/trial-lanternfly.md). No person has chosen among their
pictures.

*Clear cells* here are the glass of a wing; a *pane* is always a sheet of a page.

![Six places at full size: wings and scales](../../../experiments/agent-toolbox-4/situations/not-beetles.jpg)

## What broke, and what the design now says

| It was assumed | Where it broke | Now |
| --- | --- | --- |
| The ground is what lies *off* the subject | It shines through glass: about half the light in the darkest quarter of one wing, a third in the other (MEASURED). An outline leaves it there; a cut by darkness eats the clear cells. In an earlier published dragonfly 41 % of the wings is exactly 0 | `ground` takes its light off everywhere first, as a smooth field read beside the subject and carried under it. Then the outline cuts. It says for each place how much of the ground is hidden ([before and after](../../../experiments/agent-toolbox-4/trial-dragonfly/ground-by-outline.jpg)) |
| The ground is black | A moth on white, a bee on moss | `to='black'`, `'as shot'`, a colour, a picture. Black is one person's taste |
| An edge is a line | An outline put 0.20 % of a butterfly's frame, hair tips and antennae, on the ground's side (MEASURED) | On hair a soft floor and a brush, not points |
| One surface at one place | Two wings over each other; a petal over a petal | `(x, y, 86)`; `planes=range(60, 90)` for a mask; `lost` lists each depth. `winner` and `depth` still hold one number a place |
| The whole subject is in the frame | The butterfly fills 89 % of it and is cut on four sides, on purpose | `p.edges` names the cut sides and *asks* which are meant. Without an outline the subject is the whole frame |
| A shot shows a place, or does not | A thread swung between shots: [three angles](../../../experiments/agent-toolbox-4/trial-dragonfly/thread-that-swung.jpg). A green rim stood in no shot | `lost` has five answers, *not still* among them, and shows the sharpest shot with its two neighbours |
| A crumb is dirt | Loose scales all over the butterfly were its own | Asked once: tidy, or as it is? |
| Metal is the hard case | `pure` made scales look like paint; a held hue took their shine | Its card says "for metal" |
| Skin is of one kind | The lanternfly is black legs on a pale wing. One median for the whole falls between them, and `skin` of section 3 would have dimmed its legs by half (DERIVED) | One number for each part: `p.once` inside `legs` |
| Pattern is only surface | **An animal whose pattern is its anatomy:** its veins and spots are what a reader counts. A cover from near by drew a false vein (seen by its author) | *Drawn over pattern*, looked at five times enlarged, or the fibre stays |
| A gain on a part stays on it | Legs lifted by 1.6 stops lit the ground: 109,101 px against 1,789 in the plain picture (MEASURED) | Each version's lit ground is counted beside the plain picture's before it is offered |
| The picture can say what a thing is | White flocks on the shield: its own wax, or dirt? | `ask` takes a question of fact |
| The head points along the frame | It lay 13 degrees askew | `S.frame` holds a turn in degrees |
| Light is above zero | Single violet scales stand at (-2.5, -2.6, 19.1) in the master; code that divides by brightness makes black holes | A warning on the first page; a check in P1 |
| One person's settings are the bar | Four pictures could be called plain, from 14 to 48 in median L* | This person's settings for this photograph, and the picture already made |
| One capture | Several lamps, exposures, tiles, or one lamp turned | *pass*, `S.passes` |

## The thirty-three, in short

Six were served as the text stood, 23 by half, and 4 broke it (one reader's count, ARGUED). With the changes
above the four have a way on paper: a white moth on white, glass wings over each other, a second agent taking
over, another maker's camera.

| Situation | Its way | Still missing |
| --- | --- | --- |
| a flower that wilts; something alive | `planes=`, `placement`; two masters and a mask | a bend inside one plane: S3, S4 |
| liquid, amber, under glass | `planes=` drops the reflection | a bubble in front needs a depth |
| a coin, 12 planes, a mirror field | several passes, one a lamp | `placebo=True` says when a stack is too shallow |
| ten times enlarged, 300 planes | sizes in units that travel, below | the slow door grows to about 130 GB (DERIVED) |
| one shot a plane | everything but the restoration, and the look says so | the restoration needs cutoffs from outside: S6 |
| a hand on the focus ring; a rail; a microscope | every call of the stage by hand | a plane's number is then no depth; rail capture is deferred |
| another maker's camera, or one without colours | `stack(name, planes=mine)`, step S7; the [Setup page](../2026-11-setup-page-spec.md), a spec | today only one maker's files and Strehl's own archive are read. An unmeasured body gets a guessed noise, and each step the mark *camera not measured* |
| no shots: an old master, a foreign TIFF | `stack('old.tiff')`: the picture is open, stage and stack say why they are shut | |
| a print a metre wide | `develop(S, out=, size='1000 mm', paper='name.icc')` | a proof |
| a stereo pair, a walk through focus, tiles in one tone | `develop(what, like=S)`: any light through S's settings and layers | |
| male and female side by side | `p.once(name, f, over=many)`: one number for a series; `inside=` measures one animal of a drawer | |
| no drawn pixel allowed | `keep(S, only='toned')` | a limit is as honest as the marks are |
| two agents on one photograph | a name each, an undo each | |
| a rare animal whose place is secret | guard 2 shows what the file says about itself | |

**Five hundred specimens in one night.** Four shots and 150 planes each would take 118 hours: the camera forbids
it before the design does. One shot and few planes fit. Then `run(S, keep='recipe')` keeps the recipe and the
file and lets windows and layers go, `offer(many)` is one sheet with the doubtful first, and a failure is a row,
not a stop (DERIVED, untried).

## Planes that Strehl did not decode

`stack('moss', planes=mine, noise=its_noise)` takes any arrays: from a microscope, a phone, a scanner, or a
program. **It is not real today.** Strehl begins at its own decoder.

What the merge itself takes is less than a RAW file (VERIFIED, `strehl-core/src/pyramid.rs`, `add_frame`): for
each plane its colours as 32-bit numbers above black, all of one size; one array on which the choice of the
plane is made, green light today; and the noise of that array at each pixel. **The graphics card takes no such
array:** it makes its own from the second and third colour plane, the two greens. A colour picture is therefore
cut into the twelve quarter pictures that a four-shot plane is folded as, and the sizes of detail keep their
meaning.

| It needs | From any arrays |
| --- | --- |
| planes laid on each other | they come so, or with a `placement` of your own: Strehl's fit reads RAW files |
| noise | given at each pixel, and its share left at each size of detail, since a plane that was shifted or came from a phone has smooth noise. Without that share it counts as white, and too much is averaged. The gate's thresholds are then the reckoned ones, not measured on the stack. A guess is marked *noise not measured* |
| colours and white | the caller says which colours they are and which value is white. A RAW file brings both, and a master is written in fixed colours with white at 1 |
| light in proportion | the caller's word. A phone's finished picture is not: its curve must come off first |
| storage | Strehl keeps shots as 16-bit numbers under the sensor's pattern and fetches each plane when it needs it. Such a stack is kept as its own arrays, larger, and is read plane by plane in the same way. At this size 131 planes of 32-bit colours take 95 GB. Every cache for them hangs on the arrays' own fingerprint, since there is no capture file to name |
| four shots a plane | it has none: no assembly, no repair of strikes by the other shots |
| lens and colour fits, glint layer, restoration | they are written for sensor data and stay off, each saying so, until tried |

That the rest runs on such planes is ARGUED. Step S7 tests it.

## Several passes: what is on main

`strehl session` joins several captures of one subject (VERIFIED, `docs/multi-stack.md`, `session-cmd.rs`; not
run).

| Mode | Does |
| --- | --- |
| `layers` | a master for each lamp or polariser, on one canvas |
| `auto` | the nearest to a mix of lamps: lays passes on each other and averages them, but leaves out one whose colours differ. It chooses planes by an older form of the merge |
| `hdr`, `repeat` | several exposures; the same again |
| `mosaic` | tiles; still under development |

It is experimental, in no default build, runs on the processor, refuses the haze switch, and none of its files
speaks of four-shot planes. So the mix that was chosen used none of it: two finished pictures, registered to
about a tenth of a pixel, and a mask.

**In this design** planes are counted through all passes. `S.passes[2]` opens as a stack of its own, on the
shared canvas, with its own scale and its own settings; so a flower photographed on thirty days is thirty
passes. `S` begins as its first pass.

## Sizes that travel

"Within 4 planes", "24 planes further on", "a soft edge of 8 px" belong to one lens, one step and one sensor. So
a size is said in what it means. `S.sharp_for` is the number of planes for which a point stays sharp, measured
on the stack; `h.sharp` is the same inside a rule. `placebo=True` picks a plane far enough off. A tool's handle
names its unit: planes, pixels, micrometres, stops, a share. That `h.sharp` can replace the 4 of section 7 is a
guess.

## No word yet

- A **texture that repeats**: "every scale of this hue" is neither a mask nor a place.
- The **lie of the hair**: smooth along it, never across. `along=` is a first piece.
- **Colour that no screen shows.** Nothing says "not true on your screen".
- **See-through** light: how much a clear cell dims what stands behind it.
