# Agent toolbox 4: every word

The whole vocabulary behind section 4 of [the final design](../2026-12-agent-toolbox-4.md). `S` is a stack that
was opened with `stack(name)`. `w` is a window. `at` is one place, a list of places, or `'whole'`; a place is
`x, y` in the upright, full-size master. **Today** says what exists: *main*, *prototype* (a branch, not on
main), *script* (an agent's own file in a record), *no*.

## The sixteen calls

| Call | Arguments | Gives | Today |
| --- | --- | --- | --- |
| `look(what, at, ...)` | `what`: a stack, a picture, an array, a function, a layer, or a list of any of them. `beside=`, `zoom=(1, 4)`, `size=` for the whole, `stops=`, `as_='light' / 'height' / 'false colour'`, `over=mask`, `outside=mask` (what a mask leaves out), `blind=True` (sides without names, for a judge) | A picture, its kind (*true, quick, merge*), a line under each side, and with `beside` how much moved and where most | main holds the true picture (`render_export_preview`) with no door for an agent; five scripts |
| `renders(S)` | `at=` other places than the three brightest | One sheet and a table: file, age, engine, switches, or MADE HOW: UNKNOWN | no |
| `window(S, at, size)` | `size` is the place that will be judged; the kept rectangle is wider by its margin | `w.shots`, `w.planes`, `w.noise`, `w.at`, `w.why(x, y)` | prototype, without `shots` and `why` |
| `field(S, name)` | a name of the table below | an array, or for `planes` and `shots` one after another | files on main for `master`, `depth`, `placement` |
| `field(S, name, mine)` | `noise=` beside planes, `inside=`, `name=`, `why=` | a step of the photograph | a placement file and a master on main |
| `fold(where, ...)` | `where`: a window or `S`. Switches as words; `recipe=`, `rule=`, `engine=`, `planes=` (numbers, or arrays), `noise=`, `weights=`, `sum=`, `placement=`, `inside=`, `without=`, `stop=`, `on='card' / 'processor'`. A list of tries gives a list | `.light`, `.winner`, `.sum`, what it was made with, its cost. On `S` a new master, kept | whole stacks on main by command; windows in the prototype |
| `develop(S, settings)` | `settings`: today's Develop file; `fit=picture`; `layers=False` | the picture as Strehl's own Develop makes it | `strehl develop` on main, without `fit` and layers |
| `layer(S, what, ...)` | `what`: an array (light, gain or mask) or a function; `name=`, `at='light' / 'picture'`, `inside=`, `strength=`, `handles={}`, `margin=`, `why=` | a step of the picture | a float TIFF as a new photograph, on main |
| `draw(S, where, ...)` | `by=near()` (the default), `plane(n)`, `twin(mask)`, `other(stack)`, an array, `model(name, words)`; `grain=` | a layer with its mask, marked *drawn* or *moved* | near by: script and the healing brush |
| `peek(folder)` | `beside=` an earlier peek | `.edges`, `.ends`, `.light`, `.clipped`, `.picture`, `.at(mask)` | scripts of the second round |
| `ask(what, ...)` | `shows=`, `buys=`, `costs=`, `test=`, `instead=`, `at=`, `to='person' / 'rig'` | a line on the list | a sentence |
| `asks(S)` | | the list, open and answered | no |
| `keep(S, name)` | `why=` | a named version | named versions on main, without layers |
| `undo(S, ...)` | nothing (my last step), `step=`, `author=`, `since=` | the state after it, and what it could not keep | one list of 64, in memory, for everybody |
| `offer(pictures, ask)` | any number, in one frame, the plain one among them | the answer, in the history and in the file of choices | a script |
| `shelf(...)` | nothing, words, or a window; `took=name` | a page, the nearest cards, or a sheet of tries | no |
| `use(name, mine=False)` | | the tool, loaded | no |
| `put(tool, sentence)` | `everybody=True` asks the person first | a folder on your own shelf | no |

`asks` belongs to `ask`, as reading belongs to writing. The table therefore has a row more than the sixteen calls
and `field` two.

Three helpers are not counted: `stack(name)` opens, `stacks()` lists them all, so that any wish over every animal
is a plain loop, and `run(S)` makes the picture again from its recipe. With `with step('mirrors'):` an agent's own
script falls into parts that have a switch each.

## The names of a field

| Name | Between which steps | Out today | In today |
| --- | --- | --- | --- |
| `shots` | the sensor's file, decoded | with any RAW reader | a copied folder of changed files (untried) |
| `placement` | the placement of the planes | a text file; numbers as 64-bit patterns | the same file, `STREHL_WARPMAP` |
| `planes`, `noise` | placed, before weighing | prototype, on a window | the engine's own function takes them; no door |
| `weights`, `winner` | weighed | `winner` in the prototype; a dump of the processor's fold on main, for whole pictures | no |
| `sum` | added up, before the last clamp | no | no |
| `merged` | before glint layer and restoration | prototype, on a window | no |
| `master` | after them | the float TIFF | the same, as a new photograph |
| `depth` | measured before the restoration | `<photo>.depth.tif` with `STREHL_DEPTH_MAP=on`: one value for 16 x 16 px | no |
| `outline` | any time | an agent's mask | no |
| `picture` | after Develop | the exported file | a TIFF of 8 or 16 bits, as a new photograph |

*Out or in today* was read in the code or in the prototype's own page. The names are names of *steps*, so a step
that is added later gets a name of its own, and nothing else changes.

## A rule's three functions

| Function | Is asked | Example | The scratch copy's name |
| --- | --- | --- | --- |
| `give(h, light)` | what light does this plane bring to this place? | half of plane 40's light on the glints | `light` |
| `vote(h, w, detail)` | how much does this plane count here, at this size of detail? | only planes near the true depth on the legs | `vote` |
| `share(h, w)` | who fills in where nothing is sharp? | the last plane, so that the back melts | `share` |

`give` was renamed, because *light* is always linear light and never a function. A rule may read any field. It
runs on the card; a text that is wrong is refused before it runs, with the line. A slow one can make the PC reset
its card for every program, so it is timed on a small window first.

## Words with one meaning

| Word | Means | Does not mean |
| --- | --- | --- |
| stage | where the animal stands | a part of the merge: that is a *step* |
| light | linear light, 1.0 is the sensor's reference white | a function, a mark, a file |
| engine | the built program that merges | any other program |
| rule | the agent's lines inside the merge | a project rule, which has its number |
| recipe | the list of a photograph's steps | the settings file of Develop: that is *settings* |
| place | `x, y` in the upright master | a cell of the depth file |
| mark | a word that says what something is | a permission |
| guard | the only thing that asks | a check of quality |
| refused for everybody | not a default, not a control | forbidden |

Gone, with nothing put in their place: port, kit, primitive, instrument, piece, session, program (except in plain
English), DN (written as *sensor steps*).
