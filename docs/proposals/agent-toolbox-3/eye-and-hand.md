# Eye and hand: what an agent needs to look, point, judge and change

Status: Investigation

Ledger row: `agent-toolbox-3-design-2026-12-23`. Topic 8 of the third design round for the agent
toolbox. Everything here comes from one experiment: fresh agents were given a master and told to make an
extraordinary picture, some with a small kit and one without. The primitives below are what they asked
for, used or had to build. Pictures, programs, kits and logs are in
`experiments/agent-toolbox-3/eye-and-hand/`.

Labels: MEASURED (a number from a command named here), VERIFIED (seen in code or in a picture), DERIVED,
ARGUED, UNVERIFIED. All timings are rough: the machine was shared by many programs, and none is a claim
about shipping speed.

## 1. The result in short

1. **Fresh agents made pictures worth looking at within half an hour.** Four agents gave nine finished
   pictures. The strongest is the front of a jewel beetle, `pictures/jewel-beetle-agent3.jpg`.
2. **The kit was not the reason.** An agent with nothing but the master as an array, a depth map and
   Python made a scarab as good as the one made with the first kit, in as many steps. Four of six blind
   judges put the picture made without a kit first. What an agent needs first is the light itself, a
   place to compute, and a fast eye.
3. **What the agents lacked was hardly ever a slider.** They lacked a true look, a way to point, a way
   to tell dirt from animal, a way to say how light a thing shall look, and a road for their own arrays
   into the picture and back.
4. **Every agent lost its first rounds to the same traps**: colours no screen can show, light far over
   white, an outline that cuts dark skin away, a cleaning step that quietly takes skin. Good defaults
   for these four are worth more than twenty operations.
5. **One new way of working came out of it**: a picture written as a table of materials. The program
   works; the picture came behind all three agents' before every judge. Section 5 says why.

## 2. The experiment

### What was given

| Arm | Subject | Given | Calls | Tokens | Friction entries |
| --- | --- | --- | --- | --- | --- |
| Agent 1 | green scarab | kit 1, page of 751 words | 131 | 256 k | 23 |
| No kit | green scarab | `master.npy`, `depth.tif`, a short README | 137 | 261 k | 20 |
| Agent 2 | green scarab | kit 2, page of 991 words | 84 | 248 k | 22 |
| Agent 3 | jewel beetle, front half | kit 2 | 107 | 257 k | 23 |

All four were told the same: make the picture extraordinary, keep a friction log, work only in this
folder. None saw another's work, this repository or the owner's develop. The kit is one Python file,
`hand.py`: a picture is a program over the master, nothing is computed until somebody looks, and then
only what is looked at.

Kit 2 mended what agent 1 wrote down: upright from the start, colours eased into the screen's range, a
new outline of the animal, pointing, cleaning, gathering of hues, arrays in and out, cost that no longer
grows by a power with the length of the program. Kit 3 mends what agents 2 and 3 wrote down. **No fresh
agent has used kit 3** (UNVERIFIED as a kit; its new calls were tried by their author only).

### What they asked for and could not have

Friction entries of the four logs, sorted by what lies behind them (MEASURED by hand count, 88 entries,
each counted once).

| What lay behind it | Agent 1 | No kit | Agent 2 | Agent 3 | All | Mended in |
| --- | --- | --- | --- | --- | --- | --- |
| The eye: turned view, true proof, the framed plate, one scale for a field, a mask over the picture, states side by side | 4 | 2 | 10 | 5 | 21 | kits 2 and 3, in part |
| Dirt against animal, and what covers it | 2 | 3 | 3 | 6 | 14 | `pieces`, `clean` in kit 3 |
| The outline of the animal and the form | 1 | 3 | 2 | 2 | 8 | kits 2 and 3 |
| Speed and memory | 2 | 1 | 3 | 2 | 8 | length of program only |
| Colours and light outside the screen's range | 5 | 2 | 0 | 0 | 7 | kit 2 |
| How light or what hue a thing shall be | 2 | 1 | 2 | 2 | 7 | `gather`, `want`, `fade` |
| Own arrays in and out, one result at every zoom | 1 | 1 | 0 | 3 | 5 | kits 2 and 3 |
| Pointing: numbers read off rulers, no stroke, no edge to follow | 1 | 2 | 0 | 1 | 4 | `like`, `materials`; no stroke yet |
| Masks that change when the picture does | 1 | 0 | 1 | 1 | 3 | no |
| Facts about the subject | 1 | 2 | 0 | 0 | 3 | one line of text |
| A fault of the master itself | 0 | 1 | 1 | 1 | 3 | not the kit's to mend |
| The page, the shell | 3 | 2 | 0 | 0 | 5 | the page |

Two rows went quiet between the kits: colour outside the range, and facts about the subject. Both were
cheap. The eye did not go quiet: with better operations the agents looked harder, and the eye became
nearly half of agent 2's list.

What the agents praised is as clear: `look` and `sheet` at three or four chosen places ("nearly every
decision was made there"), `own` ("when the kit stopped, I could go on in ten lines"), and that nothing
is ever damaged. `aim`, a solver for settings, was in both kits. No finished program uses it (MEASURED
by search). The agent without a kit built the thing it did want: an anchor curve, "this much light shall
look this light", which "worked at once" after two thrown-away grades. That became `want`.

### Are the pictures good?

**Beside the owner's own develop.** `pictures/five-whole.jpg` and `pictures/five-crops.png` show the
scarab five times at the same places: the owner's saved develop, agent 1, no kit, agent 2 and the table
of section 5.

- *As whole pictures* the agents' versions are better (own judgement and six of six blind judges). The
  legs and the head can be seen, the back is round, the net is gold and not lemon.
- *At native size* the owner's develop has the cleanest net: black between the ridges, no haze. Agent
  2's glow and lift lay a veil there. Agents 1 and 2 covered the dust on the head and lost its fine
  texture; the owner's develop keeps both.
- **The comparison is not fair to the owner in one point.** The saved develop is half a stop of exposure
  and Strehl's own adaptive develop, set for a high dynamic range screen of 1000 nits. What is shown
  here is its export for an ordinary screen, which is darker than what the owner sees.

**Blind judges.** Six fresh agents, each alone, ranked six pictures in one framing and size, under
neutral names, in changing orders, one picture twice (`judge-make.py`, `judges.json`). Judges 1 to 3 saw
a version of agent 2's picture that it replaced minutes later (7.4 codes mean change), so three more
judges saw the finished one.

| Judge | First | Second | Third | Fourth | Fifth |
| --- | --- | --- | --- | --- | --- |
| 1 | agent 1 | agent 2, earlier | no kit | table | owner's export |
| 2 | no kit | agent 1 | agent 2, earlier | table | owner's export |
| 3 | no kit | agent 1 | agent 2, earlier | table | owner's export |
| 4 | agent 2 | agent 1 | no kit | table | owner's export |
| 5 | no kit | agent 2 | agent 1 | table | owner's export |
| 6 | no kit | agent 2 | agent 1 | table | owner's export |

All six said that the doubled picture looked the same twice. The last two places are certain (each judge
about 95 % sure of the last), the first three are not (55 to 65 %). The judges are the same model as the
makers, they saw 1100 x 1650 px, and they may share a taste for bright legs: this says nothing about the
owner's taste.

**Can an agent's eye steer at all?** A blind test before the experiment (`taste.py`, `taste-size.py`):
24 pairs, ten of them shown twice with the sides changed, four with two equal pictures. MEASURED: eight
of ten pairs answered alike both times and no answer was reversed; all four equal pairs were called
equal; steps of 1.3 to 2.6 codes mean change were never seen, steps of 4.6 codes and more were always
judged the same way. So variants on a sheet must differ by about five codes, or the eye guesses. One
judge and one picture.

## 3. Primitives

Words as in the round's vocabulary. The first five are the strongest: each was asked for or built again
by at least two of the four agents.

| Primitive | In and out | What it does | Needs from the engine | Cost | Honesty |
| --- | --- | --- | --- | --- | --- |
| **`look`** | Layer or Field, place, zoom, Mask over it, `proof` → picture for the eye | Any place at any zoom in the frame of the finished picture; a mask in red; two states side by side; a proof that is truly what the export gives | region render without the 1024 px limit; the same for masks and fields | instant; a proof takes seconds | none, it changes nothing |
| **`field`** | Layer ↔ array, any region and sampling | The road out to the agent's own code and back in, with `own(fn, reach, sampling)` | linear light, depth, certainty and later planes as arrays; a way back as Layer or Mask | instant to a second | whatever the code did |
| **`materials`, `like`** | named places → Masks | Point at a few places of each thing; get a mask of all that looks alike. `materials` divides the whole animal among its names | light, depth, focus evidence as Fields | a second | chosen |
| **`pieces`** | Mask → Mask | Keeps the separate pieces of a mask by size and by length against width: crumb, bristle, glint | none | a second | chosen |
| **`want`** | Layer, Mask, "median 125, brightest 240, hue 90" → Layer | Says how light a named thing shall look; the shifts are found, the order of the light in it stays | none | a second | tone |
| `body` | Stack → Mask | What is animal and what is ground | the ground key as a mask; focus contrast from the depth file where light says nothing | seconds, once a stack | chosen |
| `ease` | Layer → Layer | Brings colours no screen can show inside, hue kept, before any curve | the gamut knee applied before tone, or offered by itself | instant | tone |
| `band` (`detail`) | Layer, size, gain, Mask → Layer | Contrast of structure of one size, the ground kept out of it | none | instant | tone |
| `gather` | Layer, hue, pull → Layer | Draws neighbouring hues to one: many yellows, one gold | none | instant | tone |
| `pool` (`ellipse`, `fade`, `inside`) | places → Mask | A printer's light with a soft fall; a gradient; the distance inside the outline | `body` | instant | tone |
| `cover` (`clean`, `heal`) | Layer, Mask → Layer and what was taken | Covers what is marked with what lies round it, and shows what it took away | later: the planes behind the crumb | a second | drawn |
| `ask` | Layer, Mask → numbers | Percentiles in codes and stops, hue, share stuck at black or white, contrast by size, depth | the same numbers for any region of the finished picture | instant | none |

Notes on five of them.

**`look` must be true.** Kit 2 promised one picture at every zoom. That holds for its own steps: 0.07
code largest difference for the tiles (MEASURED, `tiles-same.py`). It fails as soon as a mask by light
or by glints is made on a small copy. On a program with one glint mask the quick whole view was 7.5
codes off the true one on the animal in the mean, and 29 codes at the 95th percentile (MEASURED, one
scarab). Agent 2 judged its tone on such views and had to judge again. The quick view took half a
second, the proof twelve. An engine that renders the whole at full size in under a second would make
this question vanish.

**`field` is the primitive that made the pictures.** The programs the agents wrote themselves decided
them: agent 3's separation of pits from fibres, agent 1's gathered gold, the anchor curve of the agent
without a kit. A toolbox that offers fine operations and no arrays would not have given these pictures
(ARGUED).

**`materials` beats rules.** 33 pointed places divided the wing cases into gold net, turquoise pits and
copper skin (`pictures/table-sheet.png`, second column). Inputs are colour, light against the
surroundings and structure, never absolute light: with absolute light the masks covered only patches
round the pointed places (`pictures/table-first-try-failed.png`). It is weak in the dark flanks, where
it calls skin a pit.

**`pieces` tells crumbs from bristles.** Three agents wrote it for themselves. "Small, bright and grey"
marked 15 516 pieces on the scarab, among them bristles and parts of the eye; form left 6 643 crumbs
(MEASURED, `pictures/masks-in-red.png`). It still marks the brush over the eye
(`pictures/crumbs-covered.png`, last row). An agent must see the mask before anything is covered.

**`body`: Strehl's key is good, the kit's was not.** The first kit's outline by light cut holes in dark
skin. Kit 2 asks where the stack came into focus: the depth file holds the peak contrast at each place,
and its median over 9 x 9 cells, in powers of two, is 0.17 to 0.25 on bare ground and 4.2 to 5.6 on the
animal (MEASURED, three stacks, limit 1.2). It still left five holes of up to 264 px in the jewel
beetle's black shield; kit 3 fills enclosed holes under 300 px. The author expected the same fault in
Strehl's ground key, which works by light too, and was wrong for the scarab: in the owner's export 97.5
% of the ground and 0.15 % of the animal are exact black, and the places that hold most of that 0.15 %
show ground beside a leg, not skin (MEASURED, `skin-keyed-away.py`,
`pictures/ground-key-keeps-skin.png`). The black shield was not tried in Strehl (UNVERIFIED).

## 4. Compositions

Programs in the words of kit 3, shortened. Compositions 1 and 2 retell in a few lines what the agents'
longer programs in `agents/` did; the short forms were not run. 3 and 4 were run. 5 to 7 are untried,
but for the half of 6 that is named.

**1. "One gold, not ten yellows, and the blue feet not broken."** Run by agents 1 and 2.

```python
gold = p.hue(100, 45) & wings
q = p.gather(92, .7, mask=gold).colour(1.15, -8, gold & p.light(-9, -5)).detail(50, 1.5, wings)
```

Wrong: turning all hues by one angle makes peach pink when lemon becomes gold; the shadows of a gold
must go to amber and its lights stay lemon, so the turn needs a mask by light.

**2. "The dark shield as a night sky, every pit a star."** Run by agent 3, `jewel-beetle-agent3.jpg`.

```python
pits = p.pieces(p.glints(20, 1.) & shield, size=(12, 90), stretch=(1, 3))
q = p.expose(-1, shield & ~pits).expose(.8, pits).expose(-1.5, pools).detail(50, 1.6, pools)
```

Wrong: dust and fibres are as bright as the pits and only form parts them; a hot place looks milky and
nothing says that its light lies on the shoulder of the curve; covering a crumb with a mean leaves a
coin.

**3. "Take the crumbs off, leave the hair, and show me what you took."** Kit 3, `crumbs-covered.png`.

```python
dust = p.pieces(p.glints(7, .8) & grey & p.body, size=(4, 60), stretch=(1, 2.5))
p.look('taken.png', over=dust)
q = p.clean(dust & ~eyes)
```

Wrong: the eye's brush and the rim of the eye are small, bright and grey too. The covered skin is
invented and smooth.

**4. "Gold like coin, turquoise in the pits, the skin nearly gone; now the same by night."**
`table-of-materials.py`. No stacking program known to the author offers this, and Strehl today has no
selection by material, depth or light (section 6).

```python
m = p.materials({'net': [...], 'pit': [...], 'skin': [...]})
day = p.want(m['net'], {5: 45, 50: 125, 99.9: 240}, 90).want(m['pit'], {5: 10, 50: 60, 95: 150}, 180).want(m['skin'], {50: 27})
```

Wrong: see section 5.

**5. "Give this new animal the look of that one."** Untried. Point at the materials of both, read the
table off the finished one with `ask`, apply it with `want` to the other. The table is the carrier of
the look, not a curve. Goes wrong where a material has no partner.

**6. "Let the outline breathe: far legs turn into the black, the near spur stays hard."** Agent 2 did
the first half with a blurred outline as a field of exposure. The full version needs `depth` along the
outline.

**7. "What is under this crumb?"** Untried, and out of reach of any kit over a finished master: a crumb
that stands proud of the skin hides less in the planes focused behind it and in a second pass from
another side. It needs the placed planes at a region. Then `cover` could say *chosen* where it says
*drawn* today.

## 5. A picture written as a table

The agent names materials by pointing and writes a row for each: how light its darkest twentieth, its
middle and its brightest thousandth shall look, and which hue. A solver finds the light shifts. MEASURED
on the scarab: 14 of the 16 stated values of the day table landed within one code, one within two, and
the net's brightest thousandth stayed ten short (230 of 240). Three materials from 33 points, two whole
pictures of 3000 px and a sheet took 89 s.

`pictures/scarab-table-day.jpg` and `scarab-table-night.jpg` come from the same points with another
table. This is quick to say and quick to change. It was nevertheless placed behind every agent's picture
by all six judges: "a patterned surface more than a dome". The reason is in the idea (DERIVED): stating
one lightness for a material everywhere makes it equally light everywhere, and the form of a body is
just that it is not. The three agents' pictures let the flanks fall dark. A better table states each
material *against the light that falls there*, and leaves the large fall of light to a second row, the
body. That was not built.

## 6. What Strehl has today

VERIFIED by reading the code at the base of this branch.

| Need | Today | Where |
| --- | --- | --- |
| Look at a place | a region of the finished picture, 1024 px at most on a side, one at a time, no mask or field | `agent-interface.rs` `Preview`, `MAX_PREVIEW_SIDE`; `app-agent.rs` |
| A true region at native size | exists inside: never resampled, up to 8 M pixels, linear light too | `display-region.rs` `render_display_region` |
| Numbers | mean and maximum light and a count over a reference, taken from the reduced view | `app-agent.rs` `region_statistics` |
| Select | ellipse, rectangle, polygon, stroke, and a range of source planes; no light, colour, depth, form or material | `recipe.rs` `RegionShape`, `SourceRange` |
| Change | ten sliders, glints, heals, relief; no contrast by size, no hue, no statement of a wanted light | `recipe.rs` `Adjustments` |
| Colours outside the screen | a gamut knee at the end of the chain | `gamut.rs` `gamut_map` |
| Ground | a key by light, seeded on opening | `ground-key.rs` `seed_ground_key` |
| The road for arrays | none for a running desktop; the linear master as a file | `strehl-cli --linear-master` |
| Planes at a place | sources one by one, not placed; no weight or winner can be read | `app-agent.rs` `PreviewTarget::Source` |

## 7. What the engine must expose

In the order in which it would help the agents of this experiment:

1. **Region light out, layer in.** Linear light, depth, depth certainty and focus contrast of any region
   at sampling 1, 2, 4 ... as an array, and an array accepted back as a mask or a layer that the develop
   then treats as its own.
2. **One look for everything.** Region, zoom, finished frame, up to native size and over 1024 px, for a
   recipe, for a mask and for two recipes side by side, and always equal to the export.
3. **A session that stays warm.** Agent 2 paid 40 to 80 s at the start of every program because finished
   tiles died with the process (its own figure). The desktop holds the picture already; the agent should
   work there.
4. **Strehl's own ground key as a mask.** It is better than the outline the kit began with (section 3),
   and an agent cannot read it today.
5. **Then the placed planes at a region with their weights**: for composition 7, and for the patches of
   section 8, which no work on a finished master can truly mend.

Cost of a long program: kit 1 asked every step for new windows, and a whole view took 0.9 s for one step
and 22.8 s for six. On a fixed grid of tiles kit 2 took 0.6 and 1.0 s (MEASURED once,
`depth-of-program.py`). An engine that evaluates chains of field operations needs the same rule: one
grid, and each tile kept once.

## 8. What stays wrong in the pictures

- **Captured and computed.** All forms and glints are captured light. Moved: light and hue, by up to
  about 25 degrees for blue. Drawn: covered dust (agent 1 states about 10 % of the surface, the agent
  without a kit about 5 %), pools of light, faint blooms, and in agent 3's picture the hue of grey dusty
  metal, taken from the clean metal round it. The agent without a kit also lit a fitted smooth surface
  and traced two claw tips by hand.
- **At native size they are weaker than as a whole.** Agent 3's wing cases still read as dusty metal.
  Agent 2's net is hazy and its feet show grey patches where crumbs were covered. None should be printed
  large as it is.
- **Lifted shadows show the stack's own faults.** The jewel beetle's shield has flat green patches with
  hard edges beside its pits. They are in the untouched master (VERIFIED,
  `pictures/patches-in-the-master.png`, +4 stops): light of a glint out of focus, kept where the merge
  changed planes (ARGUED from their look). Agent 3 told them from skin by their lack of fine texture and
  darkened them; some still show in `jewel-beetle-agent3-head.jpg`. The right cure is another choice of
  plane there, and that needs the stack.
- **Dark pixels in glints.** Two agents reported dark pixels inside the brightest gold. VERIFIED at
  eight times (`pictures/dark-pixels-in-glints.png`): some glints hold hard dark pixels in a ring or a
  corner. MEASURED: 1 525 of 61 522 pixels over sensor white lie a stop or more under the median of
  their neighbours, and none lies three stops under (`black-in-gold.py`). The rate is no verdict by
  itself, for the rims of tiny glints count too. Whether a newer render of this stack still has them was
  not checked.
- **Would a product build look the same?** The curve, the easing of colours and the outline are the
  kit's own, so no: the same program in Strehl would need `ease`, `want` and `gather` built there. None
  of the three needs the stack.

## 9. New and known

- Agents that retouch by calling tools and judging the result: known (PhotoArtAgent, arXiv 2505.23130;
  PhotoAgent, 2602.22809; RetouchIQ, 2602.17558). They steer sliders of a finished program; the point
  here is the array and the agent's own code.
- Choosing among variants on a sheet: known (Design Galleries, 1997; Sequential Gallery, arXiv
  2005.04107).
- Judges change with the order of pictures: known (arXiv 2503.13792); hence the changed orders and the
  doubled picture.
- Selecting by marked examples with random trees: known from interactive microscopy tools. Focus
  contrast and depth as inputs are natural in a stack; whether others use them was not established.
- Percentile targets inside a mask: known as histogram matching. Easing colours by distance from grey:
  known from ACES.
- The table of materials as the form in which a picture is written: not found in the search made. That
  proves nothing.

## 10. Hardest unknown

**Telling dirt from animal.** It is the second largest group of frictions, the largest invented part of
every picture, and most of the faults left at native size are its traces. Form helps, colour helps, and
neither knows that a pale brush over an eye belongs there. The stack may know more than the picture:
dirt lies above the skin, so its focus peaks nearer to the lens than the skin round it. Whether one
stack's planes are fine enough to show the step was not measured.

## 11. First step

**Let an agent develop the owner's next stacks from the linear master, now.** This needs no change to
the engine: `--linear-master`, the depth file, Python and the brief of this experiment made the picture
that four of six judges put first. The owner gets two or three finished versions of a real subject
beside his own develop within a day, on his own screen, and says which he would keep. That answers the
one question no judge here could answer. It needs one addition: an output for his high dynamic range
screen, because all pictures here were made for an ordinary one.

Then, in this order, each a matter of days (ARGUED):

1. `look` in the desktop without the 1024 px limit, by `render_display_region`, with an optional mask in
   red and a second recipe beside the first.
2. The road for arrays: region light out, a layer or mask in, so that an agent's picture lives in Strehl
   and not beside it.
3. The same fresh-agent test on the desktop in place of the kit, frictions counted again.

## 12. Commands

```text
python kit3/prepare.py ...                                         a master and its depth file to a stack folder
python table-of-materials.py STACK OUT                             section 5
python compare.py STACK 270 OUT "name=picture" ... at=3300,4300,net at=2650,1700,eye at=2300,8500,foot side=400
python judge-make.py STACK 270 OUT 3 kit2 200 owner=... kit1=... nokit=... kit2=... table=...
python tiles-same.py STACK        python depth-of-program.py KIT STACK        python taste.py make|score ...
python black-in-gold.py STACK OUT.png 1 0
python skin-keyed-away.py STACK owner-develop.png OUT.png
```
