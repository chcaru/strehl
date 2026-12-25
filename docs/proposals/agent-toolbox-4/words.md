# Agent toolbox 4: every word

The whole vocabulary behind section 4 of [the final design](../2026-12-agent-toolbox-4.md). `S` is a stack that
was opened with `stack(name)`. `w` is a window. `at` is one place, a list of places, or `'whole'`; a place is
`x, y` in the upright, full-size master. **Today** says what exists: *main*, *prototype* (a first form),
*script* (an agent's own file in a record), *no*.

## The eighteen calls

| Call | Arguments | Gives | Today |
| --- | --- | --- | --- |
| `look(what, at, ...)` | `what`: a stack, a picture, a kept name, an array, a function, a layer, a composition, or a list of any of them. `at='grid'` (700 places), `beside=`, `zoom=(1, 4)`, `size=` for the whole, `stops=`, `as_='light' / 'height' / 'false colour'`, `over=mask`, `outside=mask` (what a mask leaves out), `blind=True` (sides without names, for a judge). `at='all'` for every pixel at full size, view after view, shadows lifted, the other pass beside it, the agent's own masks on top; `plant=24` hides faults in a copy first. `along=[a, b]` cuts planes open along a line, inside one window; `through=map` shows at each place the plane that a map names, and a list of maps is a film | A picture, its kind (*true, quick, merge*). The master's `x, y` along its edges. Under each side its name, age, what made it, its colour ratios. With `beside` how much moved and where most. After a hunt `.score(found)`: what was missed, by kind and strength | main holds the true picture (`render_export_preview`) with no door for an agent; five scripts |
| `renders(S)` | `at=` other places than the three brightest | One sheet and a table: file, age, engine, switches, or MADE HOW: UNKNOWN | no. On main only two of the three switches leave a note beside a picture |
| `lost(S, at)` | `stops=` | The sharpest shot, its two neighbours and the master at one place, one light, one scale; how alike their fine detail is, beside a blurred shot as a control; *in both, in the shots only, in neither, in the master only, not still*; each depth at which the place is sharp. With `at='grid'` a list of places where a shot, or a pass, shows more. The other pass stands beside the four when there is one | by hand |
| `window(S, at, size)` | `size` is the place that will be judged; the kept rectangle is wider by its margin | `w.shots`, `w.planes`, `w.noise`, `w.at`, `w.why(x, y)`. Kept on disk, and found again by the same call | main, a first form ([its page](../../../scripts/bench/README.md)), without `shots` and `why` |
| `field(S, name)` | a name of the table below, or of a mask you made | an array, or for `planes` and `shots` one after another | files on main for `master`, `depth`, `placement` |
| `field(S, name, mine)` | an array, a function, a folder of changed shots, or points round a part, with `joints=` and `planes=` if it has them; `noise=` beside planes, `onto=S` for a placement, `unit=`, `other=` and `mask=` for a measurement, `inside=`, `why=`. For the *body* a dict: each part's name, its mask or points, its joints, the part it hangs on; the later lies on top | a step of the photograph; for points, the mask | a placement file and a master on main |
| `fold(where, ...)` | `where`: a window (a try) or `S` (a step). Engine switches as words; `recipe=`, `rule=`, `placebo=`, `engine=`, `mix={pass: mask}` for several passes, `planes=` (numbers, or arrays), `noise=`, `weights=`, `sum=`, `placement=`, `inside=`, `without=`, `stop=`, `on='card' / 'processor'`, `why=`. On a window also `again=8`, so many merges with fresh sensor noise, and `surfaces=2`, two surfaces parted. Any other word is an array for the rule. A dict is a try, a list of dicts gives a list | `.light`, `.winner`, `.weights`, `.sum`, `.written_by` (the weights, the average of all, the lower clamp, the upper clamp), `.made_by`, its cost. With `again=` also `.error`, the spread at each pixel: a floor, since it knows sensor noise and neither focus nor placement. With `surfaces=2` `.upper`, `.lower`, `.rest` (smooth light that no plane can tell apart) and `.trust`. On `S` a new master, kept | whole stacks on main by command, and windows in a first form; `again=` and `surfaces=` as agents' scripts |
| `develop(S, settings)` | `settings`: today's Develop file; `layers=False` leaves the layers out, and the steps in the merge stay (so keep the plain picture before the first of them); `name=` makes the settings a step of `S`, and without it the call is only a look; `fit=picture` moves the sliders as near to a picture as they come; `version=`, also `'theirs'`; `frame=(x, y, w, h)` for a cut that is a file of its own; `like=S` sends any light through S's settings and layers; `out='name.tiff'` writes a file of 8 or 16 bits, HDR, or of a composition a PDF, a film or a page (`script=` adds your own), under a new name; `size=`, `paper=` | the picture as Strehl's own Develop makes it | `strehl develop` on main, without `fit` and layers |
| `layer(S, what, ...)` | `what`: an array (light, gain or mask), a picture or master of another pass, a function or a tool; `detail='mask'` (the default) lets fine detail go where the light goes, `'finer'` takes it from whichever of the two shows more, `'below'` keeps that of the picture beneath; `name=`, `before='curve'` (the default) or `after='curve'`, later other steps; `inside=`, `strength=`, `handles={}`, `margin=`, `why=` | a step of the picture | a float TIFF as a new photograph, on main |
| `retouch(S, where, ...)` | `by=near()` (the default), `plane(n)`, a part, `twin(part)`, `other(stack, part)`, an array, `model(name, words)`; `joints=`, `along=line`, `over=`, `under=`, `grain=`, `light='own' / 'place'`, `name=`, `why=` | a layer with its mask. It marks which: *chosen* (another plane), *moved* or *drawn*, and what stood there | near by: script and the healing brush; parts and joints: a script, `lay.py` |
| `compose(S, name, ...)` | `page=(mm, mm)`, `colour=` for the page itself (the photograph's ground, if you name none), a list of panes or steps. Then `c.pane(name, what, on=, at=, box=, z=, inside=, strength=, adds=, source=, group=)`, `c.apart`, `c.turn`, `c.tilt`, `c.where(mm, mm)`, `c.at(pane, x, y)` | a composition, kept in a file of its own ([all of it](compositions.md)). Each of its numbers may be a time line or `free` | scripts; in Strehl a scale bar and notes on a place |
| `peek(folder)` | `beside=` an earlier peek | `.edges`, `.ends`, `.exposure`, `.clipped`, `.picture`, `.lost_ends`, `.pairs`. Without a rig a short list of shots, and it reads the folder you drop. It also reads a capture that is still running | scripts of the second round, without the last two |
| `ask(what, ...)` | `shows=`, `buys=`, `costs=`, `test=`, `instead=`, `at=`, `to='person' / 'rig'`. Also a question of fact, `ask('white flocks', test='its own wax, or dirt?', at=shield)` | a line on the list, `asks(S)`, which says first what the shots show there. The list holds the offers too, each with its answer; `asks(S)[2]` is one row. The answer to a question of fact is kept as *given*, with who said it | a sentence |
| `keep(S, name)` | `why=`; `hold=mask` in place of a name keeps a place from every later step, `hold=None` lets go; `only='toned'` sets a limit, which only a person lifts. On a composition the first `keep` makes the study and a second names a version of it; with `file=` and `by=` a script's file becomes one | a named version, or a study | named versions on main, without layers |
| `undo(S, ...)` | nothing (my last step), `step=` a number or a name, `author=`, `since=` | the state after it, and what it could not keep. An undo is a step, and can be undone | one list of 64, in memory, for everybody, with a redo |
| `offer(S, pictures, ask)` | kept names or pictures, the plain one and the one without drawn parts among them, all put into one frame; `blind=True` for pairs whose sides have no name; `out='page.html'` for a page to open and answer on a telephone; `paint=True`: the first side lies below, and the finger lays the second over it; `shoot=True`: sketches from a few planes, each marked *predicted*, and the one that is chosen becomes an `ask` for the full capture | the answer in the person's words, in the history and in the file of choices; `.mask` if it was painted. The call returns at once, with a row of `asks(S)`, open until it is answered; `.read(text)` takes the text that the person pasted. An answer is a fact in the history, by the person, and changes no pixel. The layer that uses it is a step of its own, by whoever lays it, and names the answer | two scripts |
| `shelf(...)` | nothing, words, a window or a picture; `kind='study'` | a page, the nearest cards, or a sheet of tries | no |
| `use(name, mine=False)` | | the tool, loaded; a page is printed. A study too: `use('two lights')(S)` opens it on your photograph | no |
| `put(what, sentence)` | a tool, a study, or a use, `t.uses[-1]`; `everybody=True` asks the person first; `rung=` proposes a move on the ladder | a folder on your own shelf, or what goes to everybody | no |

**What shows something also hands back what it showed**, as `.arrays`: `look`, `renders`, `lost`, `peek` and a
sheet of tries.

`field` has two rows. Handing a tool on: `layer(S, t)` for a picture tool, `fold(w, rule=t)` for a rule,
`fold(w, **t)` for a recipe's lines.

**What comes with `S` and is not counted.** `stack(name, version=)` opens a stack, or a kept version from which
the next step grows; `stacks()` lists them all, so any wish over every animal is a plain loop. `S.switches`
prints what `fold` takes, and the links that `without=` takes out. `stack(['harsh', 'crossed'], name=)` opens
several passes as one. `stack(name, planes=mine, noise=)` takes any arrays (step S7). `stack(name, author='night
agent')` signs what follows, and a bare `undo` reaches only that name's steps. So sign every time: without it
each `stack` gives a new number, and `undo` in your next script reaches nothing of yours. Opening a stack prints
its versions, parts, pages and open asks. `S.where(picture, x, y)` turns a place read off a finished file or a
posed picture into the master's; a typed place is always the master's. `S.plane(file)` gives a shot's plane,
`S.files(n)` a plane's shots. `run(S)` makes the picture again from its recipe, `run(study)` a study from its
program. `S.studies` lists the studies of this photograph, `studies()` all of yours. `help()`, `help(call)`,
`help('I want to ...')` and `help('tour')` open the calls ([help](help.md)). `free(low, high, start=)` is no
call but a kind of number: one that the reader of a page, or a slider, may move
([compositions](compositions.md#compositions-that-move-and-answer)). `S.history()` reads who did what and why,
what was tried and refused, what was asked and answered. `S.steps(show='did' / 'after' / 'mask')` gives the
photograph's own steps in the order of the picture, each with its number, `.before`, `.after` and `.mask`;
`S.body` the map of all named parts, however each was made, `body['left claw']`, `S.pages` the compositions.
`S.frame` is a turn in degrees, a crop and a margin, the same for every version and page; an address does not
move with it. A book of faults is `keep(S, 'flat strip', fault=mask)`: *an idea*. `S.passes` lists its captures.
`S.scale` is micrometres a pixel, *measured* or *typed*, or nothing. `S.sharp_for` is the number of planes for
which a point stays sharp. `with step('legs'):` round several calls makes them one step with one name, and parts
an agent's own script into steps that have a switch each.

**What a layer's function gets.** `p.light` (or `p.picture` after the curve), one place with its margin;
`p.whole`, a small copy of the whole; `p.mask`; `p.at`; any field by its name; and `p.once(name, f)`, which
calls `f` once with the light of all pixels of the animal, and writes the answer down.

## The engine's names for the switches used in the text

| Word | In the environment | Acts |
| --- | --- | --- |
| `haze='relative-contrast'` | `STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast` | in the merge, from the third size of detail upwards |
| `strikes='reject'` | `STREHL_SITE_HITS=reject` | before the merge: it repairs the shots |
| `glint_ring='layer'` | `STREHL_GLINT_LAYER_RING=layer` | after the merge |

The links that the prototype can take out: `gate`, `clamp`, `lift`, `pooled`, `haze`, `noise`. The register, on
the branch `impl/tb3-recipe`, holds a sentence, a place and a standing for each of 246 switches.

## The names of a field

| Name | Between which steps | Out today | In today |
| --- | --- | --- | --- |
| `shots` | the sensor's file, decoded | with a RAW reader, once a compressed one is [restored](tonight.md) | a copied folder of changed files (untried) |
| `placement` | the placement of the planes | a text file; numbers as 64-bit patterns | the same file, `STREHL_WARPMAP` |
| `planes`, `noise` | placed, before weighing | prototype, on a window | the engine's own function takes them; no door |
| `weights`, `winner` | weighed. `winner` is the plane with the most weight; the one that wins most samples is `winner(by='count')`, and the two differ | `winner` in the prototype; a dump of the processor's fold on main, for whole pictures | no |
| `sum` | added up, before the last clamp | no | no |
| `merged` | before glint layer and restoration | prototype, on a window | no |
| `master` | after them | the float TIFF | the same, as a new photograph |
| `depth` | measured before the restoration | `<photo>.depth.tif` with `STREHL_DEPTH_MAP=on`: one value for 16 x 16 px | no |
| `glints`, `restored` | after the glint layer; after the restoration | no | no |
| `lens` | what the restoration undoes: the blur at each depth and place | an agent's fit to glints, reviewed. Another instrument finds the same coma; a gain over today's restoration is not shown | one cutoff number |
| `eye` | the placed planes, moved and summed for one place inside the lens, in lens radii. In no order with the rest: nothing is handed in | an agent's script, on a window | no |
| `outline`, any mask | any time | an agent's file | no |
| `shine`, `matte` | after `master`, with two passes of one pose, one of them crossed (after P2's second pass). `matte` is the crossed light, scaled by what is matte in both; `shine` is the other pass less that | two arrays, by a script | no |
| `picture` | after Develop | the exported file | a TIFF of 8 or 16 bits, as a new photograph |

*Out or in today* was read in the code or in the prototype's own page. The main text says at which step each
door opens. An array of the whole picture is cut to a window for you. Handed in before `master`, it costs a
whole render; at `sum` and `merged` it must be a function, or the restoration is left out.

### A field that is a measurement

`film = field(S, 'film', nm, unit='nm', mask=lit, other=nm2)`. The mask says where it speaks, and `other` is a
second reading that the same light allows. What draws it prints both, and nothing fills it in outside the mask.
The first one is [the thickness of a wing's film](inventions.md#heights-of-a-film).

### The pit, whole

The session of section 3 shortens this. **What the rule can cure, and what not** (MEASURED, reviewed): in such
pits the two finest sizes come from wrong planes, and the clamp writes the fill. In half or more of the other
places that lose grain the sizes still hold it; there the coarse sizes give too little light, and the clamp
wipes the grain out. So a count of what the clamp wrote is a good sign and no proof. `leading` says which plane
the fifth size of detail leans to, one value for 32 x 32 px. Under the haze switch that is plane 112, near the
sharp one, 114; without it 139, far off.

```python
from scipy.ndimage import median_filter
def leading(where):
    f = fold(where, haze='relative-contrast')          # on S this is a whole render, and a step
    winner = field(S, 'winner') if where is S else f.winner
    return median_filter(winner[4][::32, ::32], 3).repeat(32, 0).repeat(32, 1)
a, b = fold(w), fold(w, without='clamp')
look([w.planes[114], a, b, a.written_by], at=pit, stops=6)       # how much did the lower clamp write? 94 %
pits = dict(haze='relative-contrast', rule='pits.wgsl', near=leading(w))
look([a, fold(w, **pits), fold(w, **pits, placebo=24)], at=pit, stops=6)     # 24 planes off must fail
```

### A merge of one's own

The single sharpest plane, or here the brightest value, tile after tile. The bans of `AGENTS.md` bind the engine
that everybody gets, and not a photograph.

```python
def brightest(planes):                           # called for one tile after another
    top = 0
    for p in planes:                             # 131 planes of 723 MB in all; none is kept
        top = numpy.maximum(top, p.light)
    return top
field(S, 'merged', brightest)
```

**Every array says what it holds:** `.colours` (the camera's own up to `merged`, in counts above black; the
picture's after it), `.white`, `.noise`, and `.made_by`. A plane made six times brighter has six times the
noise, so hand its noise back too. A judge reads `.made_by`, and says so beside the score when it helped to
choose.

## A rule's four functions

| Function | Is asked | Example | The scratch copy's name |
| --- | --- | --- | --- |
| `give(h, light)` | what light does this plane bring to this place? | half of plane 40's light on the glints | `light` |
| `vote(h, w, detail)` | how much does this plane count here, at this size of detail? | only planes 40 to 90 in the eye | `vote` |
| `share(h, w)` | who fills in where nothing is sharp? | the last plane, so that the back melts | `share` |
| `bounds(h)` | may this plane set the lowest, and the highest, value the result may take? | only planes near the leading one set the floor of a pit | not built |

`h.plane`, `h.x`, `h.y` and `h.size` say where, `h.sharp` for how many planes a point stays sharp; `w` is the
weight that Strehl would give; `detail` is how strong the detail is there. `field(NAME, h)` reads an array that
the call handed in under that name. `give` was renamed, because *light* is always linear light and never a
function. A rule runs on the graphics card; a text that is wrong is refused before it runs, with the line. A
slow one can make the PC reset its card for every program, so it is timed on a small window first. A rule can
take a plane *out* of everything only through `planes=` with `inside=`; whether it can do so place by place,
without halos, is part of step S3.

## Words with one meaning

| Word | Means | Does not mean |
| --- | --- | --- |
| subject | whatever is to be seen: an animal, a part, two wings, a coin. Without an outline the whole picture | always an animal |
| ground | everything else, also where it shines through | black |
| part | a named mask; it may have joints | a shot, a step |
| body | the map of all parts, with what hangs on what and what lies on top | the subject itself |
| hunt | a look at every pixel of a finished picture, with planted faults | a proof that it is clean |
| frame | the turn, crop and margin of a finished picture, `S.frame` | one shot; one view of a look |
| step | one thing done to the photograph, from the merge to the last layer. Its *number* is its order in time, its *place* its order in the picture | what `without=` takes out: that is a *link* |
| link | one thing inside the merge that `without=` can take out: `gate`, `clamp`, `lift`, `pooled`, `haze`, `noise` | a step |
| author | who did a step: a person, or an agent under a name of its own | a program's name |
| live, pinned | a pane that shows the photograph as it stands; one that shows a kept version | |
| pass | one walk through focus | a stack: that is one pass, or several of one subject |
| pane | one sheet of a composition, with one thing on it | a *layer*, which changes the photograph; and a clear cell of a wing |
| limit | what a person has forbidden for this photograph | a mark |
| contrast floor | not used alone. *The haze switch's floor* tells `relative-contrast` from `relative`; *`fine-floor`* is the tool that was refused | |
| stage | where the subject stands | a part of the merge: that is a *step* |
| light | linear light. From `master` on, 1.0 is the sensor's reference white; before it, counts above black in the camera's own colours | a function, a mark, a file |
| engine | the built program that merges | any other program |
| rule | the agent's lines inside the merge | an engine switch; a project rule, which has its number |
| mask | an array from 0 to 1 that says where, or points round a part. Masks add, subtract and multiply: `legs = animal - wings - head` | a permission |
| card | a tool's page | the *graphics card*, which is always written out where both could be meant |
| study | a finished thing saved with what made it: program, tools, preview | a tool, which gives a step or a pane; an investigation |
| use | one tool or study, tried on one real photograph, and what came of it: a signed row. Uses are the only votes | the call `use`, which loads a tool |
| index | `shelf/index.txt`, one line for each tool, study and engine switch | the page `shelf()`, which is shorter |
| free | a number of a pane that a reader may move | a tool that costs nothing |
| look | the call, and what it shows | a style: that is *advice* on the shelf |
| recipe | the list of a photograph's steps | the settings file of Develop: that is *settings*, though `strehl develop` calls it `--recipe` |
| place | `x, y` in the upright master | a cell of the depth file |
| mark | a word that says what something is | a permission |
| guard | a stop where undo ends | a check of quality |
| refused for everybody | not a default, not a control | forbidden |

Gone, with nothing put in their place: port, kit, primitive, instrument, piece, session, program (except in
plain English), DN (written as *sensor steps*).
