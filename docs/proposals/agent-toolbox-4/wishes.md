# Agent toolbox 4: sixty wishes, each with its way

One lens of the last round wrote sixty wishes to break the design: things agents did, things the owner asked
for, and things nobody has tried. Against the third round's text it found 18 served, 30 half served and 12 not
at all. Against this design it counts 53 served, 7 by half, none not at all (ARGUED). The half ones are listed
at the end, with what is missing. Here is each one with its way in [the final
design](../2026-12-agent-toolbox-4.md).

**How to read the last column.** *Tonight*: possible with what is on main, by hand or with a script. A step such
as *S3* is the step of section 15 that brings it. *Own code* means that no call is needed beyond handing the
result back. That a way is written here is a design, not a proof: hardly any of it has been built.

## Look into it

| # | Wish | Its way | From |
| --- | --- | --- | --- |
| 1 | Why is this pixel this colour? | `w.why(x, y)`: planes, shares, the clamp, each later step | S1, after the merge S4 |
| 2 | Is this mark in the raw shots? | `look(w.shots)` | S1 |
| 3 | Walk through the planes here, the winner marked | `look(w.planes, over=fold(w).winner)` | S1 |
| 4 | Take one step out and look | `fold(w, without='clamp')` | S1 |
| 5 | Stop just before the clamp and give me that | `fold(w, stop='sum').sum`, `field(S, 'sum')` | S3 |
| 6 | Which of my animals have this fault? | a loop over `stacks()` with your own test or `hunt` | P1 |
| 7 | One place in seven renders on one sheet | `renders(S, at=...)` | P1 |
| 8 | Five stops up, in false colour, as height | `look(..., stops=5, as_='height')` | P1 |
| 9 | Hair or fibre? How high does it stand? | `w.planes` and own code; the depth file is too coarse | S1 |
| 10 | Would the merge keep a hair 3 px wide? | `plant` from the shelf puts one into `planes`; then `fold` | S3 |
| 11 | My own detector over the whole stack, at full size | `for p in field(S, 'planes')` | S1 |
| 12 | How will it look on paper, or on an HDR screen? | `develop` for HDR; a proof for paper as a shelf tool. No agent sees HDR | P3 |

## Change the merge

| # | Wish | Its way | From |
| --- | --- | --- | --- |
| 13 | Try 500 merges of the eye, keep the best ten | `fold(w, [...])`; the choice needs an eye | S1 |
| 14 | Planes 40 to 90 only, inside the eye | `fold(S, planes=range(40, 91), inside=eye)` | S4 |
| 15 | My own rule for which plane wins on the hairs | `rule=`, `inside=` | S3, S4 |
| 16 | A focus measure of my own | `fold(w, weights=mine)` | S3 |
| 17 | This leg from plane 71, as I paint it | today's depth brush, only on a master without the haze switch; then `inside=` | tonight, S4 |
| 18 | Leave three planes out, the animal moved there | `fold(S, planes=[...])` | S1, tonight by a copied folder |
| 19 | Move plane 57 by half a pixel | `field(S, 'placement', mine)` | tonight, by the text file |
| 20 | Bend the planes: the antenna swayed | bend the placed planes, hand them back | S3 on a window, S4 |
| 21 | A clamp of my own for the pits | a rule with `bounds`; or `field(S, 'sum', my_function)` | S3, S4 |
| 22 | The haze switch on the wing cases, today's merge on the legs | any switch with `inside=` | S4; two masters and a mask tonight |
| 23 | Glint layer off in the eyes, stronger in one mirror | the same; the glint layer as a step with `inside=` | S6; two masters tonight |
| 24 | Restore only the legs, or restore *my* picture | `field(S, 'merged', mine)`, `inside=` | S4 |
| 25 | Relight from two captures, polariser crossed and turned | two masters mixed by a mask; `field(b, 'placement', onto=S)`, one set of weights for both | tonight on one placement; S4 |
| 26 | Median, maximum, or something nobody has named | the slow door | S1; into the master S4 |
| 27 | My own merge, in Python, whole picture, once | the slow door, `field(S, 'merged', my_function)` | S1; into the master S4 |
| 28 | Change Strehl's Rust and shader for this photograph | `fold(S, engine=...)` | tonight by command; in the desktop S5 |

## Light and form

| # | Wish | Its way | From |
| --- | --- | --- | --- |
| 29 | Focus where I want it, the back melting | a rule with `vote` and `share` | S3, at full quality S6 |
| 30 | Glints as pearls, from planes behind the shell | the slow door and own code | S1; a script did it on crops |
| 31 | One wing without the other in front | own code over `w.planes`; it left ghosts on crops | S1; an open problem |
| 32 | Metal that keeps its hue as it brightens | `use('pure')` as a layer | P2 |
| 33 | Even the two wing cases | `use('light-map')` as a layer | P2 |
| 34 | Dodge and burn with a soft brush, by him or by me | a layer whose array is a gain; the brush | P2, P3 |
| 35 | My picture back in Strehl, so that he goes on with his sliders | a float TIFF; then `layer` | tonight, P2 |

## Shape, cover and draw

| # | Wish | Its way | From |
| --- | --- | --- | --- |
| 36 | 53 crumbs off, keep the list and the mask | `use('dust-list')` | P3; script tonight |
| 37 | An outline with soft hairs, whose points he can drag | `use('outline')`, `field(S, 'outline', mine)` | P3 |
| 38 | Redraw the broken antenna, marked | `draw(S, antenna, by=twin(other))` | P4 |
| 39 | Let an image model draw the lost claw | `draw(S, claw, by=model(...))`; online it asks | P4 |
| 40 | Moss, water or a letterpress sheet under it | a layer; black legs on black need their outline first | P2 |
| 41 | The scarab as a cathedral at night, colours wrong on purpose | own code as a layer. Nothing judges it | P2 |

## Two people, or many

| # | Wish | Its way | From |
| --- | --- | --- | --- |
| 42 | His version, with the head from mine | `layer(S, mine, inside=head)`, a version with two parents | P2 |
| 43 | An HDR version in which only the glints pass white | a layer `before='curve'` | P2, P3 |
| 44 | Same look on seventy animals, each still itself | a loop over `stacks()`; a tool with `p.once` | P2, M2 |
| 45 | He drags a slider while I work | an undo for each author; his handle wins | P2 |
| 46 | Take back last night's step 7 of 12, keep the rest | `undo(S, step=7)` | P2 |
| 47 | "Not that. Darker, here" | he points; the agent gets the place and the step | M4 |
| 48 | Do any of this with no agent, by hand | a click, a walk through the planes, a brush, handles | M4 |

## Out of the house, and onto paper

| # | Wish | Its way | From |
| --- | --- | --- | --- |
| 49 | A true scale bar | `S.scale`, *measured* on a slide or *typed*, which Strehl keeps for each subject today; `legend` draws it on a plate. Missing: how good it is, and at which depth | today by hand, P5 |
| 50 | A print 600 mm high, right the first time | `develop(S, out=, size=, paper=)`, and a proof | M2 |
| 51 | A stereo pair, a slow turn | `field(S, 'placement', shifted)`, two renders | tonight; quality untested |
| 52 | A walk through focus, as a film | the slow door made small, one's own film writer | S1 |
| 53 | All beetles at one true scale | a loop over `S.scale`, and the slide | P5 |
| 54 | A relief for a 3-D printer; its glints as music | `field(S, 'depth')`, own code; one value for 16 px | tonight |

## The stage, and other people's tools

| # | Wish | Its way | From |
| --- | --- | --- | --- |
| 55 | Shoot planes 12 to 14 again, now | `ask(..., to='rig')`, inside the limits | M3; by hand tonight |
| 56 | Merge the new frames only where the dust was | `field(S, 'shots', folder, name=)`; `planes=`, `inside=` | S4 |
| 57 | Another lamp, or exposure, for some planes | `ask`; several passes in one stack, `S.passes` | M1; by hand tonight, S4 |
| 58 | "Turn her 12 degrees: this is what you would gain" | `ask(shows=...)` with a sketch, marked *guess* | M1 |
| 59 | Use a tool somebody wrote for a moth, unsure if it fits | `shelf(w)`: try it at this place | M2 |
| 60 | Run my unfinished rule on every stack he shoots from now on | the agent tries it on each new stack at one place, and puts it into that recipe if it helped there | S2 |

## What is only half answered

| Wish | What is missing |
| --- | --- |
| 12 | An agent can write HDR and cannot see it |
| 24, 27 | The restoration needs two half-merges. A function that Strehl runs three times is the cure on paper, untried |
| 31 | It has a way and no good result yet |
| 50 | The size is an argument; a proof for paper is on nobody's list yet |
| 57 | Strehl's own way, `strehl session`, is experimental and refuses the haze switch. The one mix so far was made by hand |
| 60 | An unproven line in *every* new recipe would be a default by habit. So the agent decides for each photograph |

Served, and still far off or untried: 20 and 23 (a bend of the planes, the glint layer as a step), 25 and 56 (a
second capture and new shots, in S4), 47 and 48 (by hand, in M4), 51 (a stereo pair).

## After the sixty

Three more lists were held against the design since: [thirty touch-ups](parts.md#thirty-touch-ups),
[thirty-three situations](assumptions.md#the-thirty-three-in-short), and [ten
drawings](compositions.md#what-was-tried). What they found is in the text now, or stands there as open.
