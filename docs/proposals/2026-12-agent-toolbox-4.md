# Agent toolbox 4: the final design

**Status:** Accepted by the owner on 2026-12-24, with five decisions (section 16) and five additions. The text to
build from. Six reviews and fifteen agents on real work went into it; the additions are reviewed once and not yet
tried.
**Replaces** toolbox 3, [Part one](2026-12-agent-toolbox-3.md) and [Part
two](2026-12-agent-toolbox-3-part-two.md). **What exists:** building has begun. On main is a first form of
`window` and of `fold` on it (`scripts/bench/`), the first part of step S1; the recipe lies on a branch. The text
speaks as if all were built. Nothing was rendered or timed for it. Labels: MEASURED, VERIFIED (read in code or
record), DERIVED, ARGUED, UNVERIFIED. [Sources, figures, and what was checked](agent-toolbox-4/evidence.md).

## 1. The whole thing on one page

> **Point at any place in the picture, and everything that made it lies open, from the shots to the last curve. Do
> to it, and lay over it, whatever you can write. The picture says what was done, and its person can take back any
> step.**

**One beetle, from the pin to the picture.**

1. You pin it. The agent takes a few single shots and says: "The left claw is out of the frame, one black foot has
   no light on its edge, and there is a crumb on the shield. A nudge, a white card and a brush, please."
2. The stack is shot and merged. The agent looks at the plain picture first. That is what it has to beat.
3. One pit looks flat. It walks through all the planes at that place, and plane 114 shows grain. It takes the
   merge's last clamp out, and a map shows that this clamp wrote the flat fill. It writes a rule for the pits. (By
   hand, this week; the rule has run in a replay, not yet in the engine.)
4. Now the picture. It writes a few lines that keep the mirrors rose while they brighten. They become a layer.
5. It searches the shelf for "a crumb or a fibre on the shell", and takes a tool that was made for another beetle.
6. It offers you the plain picture and three versions, in one frame. You take the darkest.
7. You ask for a plate. Hairlines, names, a size legend and two details are laid round the beetle, and each word
   says where it comes from. You drag one name and retype another.
8. The rule for the pits helped. It goes on the shelf, with this beetle's name on its card.

**One principle.** *What can be undone is never blocked. What cannot be undone is asked first, or done inside
limits set beforehand.* So the agent does not ask before it changes a picture, a merge or a line of Strehl's own
code for this photograph. Seven guards stand where undo ends (section 11). **A limit that you set binds the
agent:** "nothing drawn here", "nothing moved". Nothing else is forbidden.

**Three stations of equal weight:** the *stage*, the *stack* and the *picture*. A fault goes back to where it was
made: a claw without light to the stage, a flat pit to the stack, a dull mirror to the curve. *Subject* is the
word for whatever is to be seen; the stories here are of beetles. **Code is the floor:** everything is handed out
as plain arrays and taken back at the same door. A call that shows something also hands back what it showed.

**What these few doors are worth.** Agents opened them by hand, and in one day built a polariser that turns after
the capture, an animal drawn by its own focus planes, and two crossed wings taken apart ([the first
studies](agent-toolbox-4/inventions.md)). One search for each found none in a stacker or an editor: weak evidence.

## 2. What the best pictures needed

Three agents each developed one animal, with no toolbox. You chose these three.

![The black jewel beetle, the chosen deep version](../../experiments/agent-develop-2026-12-24/sternocera/third-master/b-deep-2400.jpg)

**The black jewel beetle, "B-deep".** *What you see:* black lacquer, two living mirrors. *What it needed:* the
depth of the [plain picture](../../experiments/agent-develop-2026-12-24/sternocera/third-master/bar-2400.jpg)
kept, and its burnt mirrors brought back. You passed over three lighter versions. *Toned; 0.66 % drawn.*

![The green scarab, the chosen version A2](../../experiments/agent-develop-2026-12-24/scarab/pictures/captured-light/scarab-A2-2400.jpg)

**The green scarab, "A2".** *What you see:* its captured light, all of it. *What it needed:* the right master, one
curve, ten crumbs covered. A computed lamp was passed over. *Toned, 0.14 % drawn.*

![The Cyphogastra, the chosen finished version](../../experiments/agent-develop-2026-12-24/cyphogastra/c-finished-2400.jpg)

**The Cyphogastra, "C finished".** *What you see:* two wing cases in equal light, rose that stays rose. *What it
needed:* a map that lays one half towards the other, new treatment of colour, 56 places cleaned. *Toned, 1.27 %
drawn.* Since then you put a **mix** above it: this capture and one under crossed light, mixed by place in plain
Python. You saw what it lost, hairs and pits that the crossed capture holds, and an agent brought them back.

**What they teach** (figures MEASURED on the records' pictures, faults sorted by hand).

- **Development decided what you chose. Capture and merge set how good it could get.** 24 known faults are still
  in the three pictures. 8 were made on the stage, 7 by the merge, 7 by Develop. A later hunt found five more.
- **The largest gain at full size came from the merge**, by three switches that are still off.
- **No rule of taste held.** The three sit at a median lightness of 7, 38 and 21. What an agent measures as a gain
  is a proposal, not a gain. They share one thing: a pure black ground.
- **Seeing was the work:** 73 of about 140 calls in one session. None of the three used the depth file.

**This is thin ground:** three shiny beetles on black, one lamp, one person's choice. So three agents took this
text alone and developed what is no beetle. **Two dragonfly wings:** the largest gain came from `renders`. But the
ground shines through glass, and two wings cross at one pixel. **A butterfly:** a layer *over* Strehl's picture
beat two rewrites of it. An outline cut its hairs, and its "dust" was its own scales. **A lanternfly:** its
pattern *is* its anatomy, and a cover from near by drew a vein that it does not have. What broke is mended below.

## 3. Begin here

*The page a fresh agent reads first. In this section "you" is the agent; elsewhere it is the animal's owner.*

You have a stack: 100 to 200 focus planes of one subject, often four shots a plane. It may be a whole animal, a
part of one, or two things that lie over each other. Strehl merges them, and you make the picture with its person.
**Change whatever you like, and do not ask first:** all of it is written down and can be switched off. The seven
guards are in section 11. A place is `x, y` in the upright, full-size master. Arrays too: `a[y, x]`.

*Of these calls only `window` and its `fold` are on main, in a first form. [What to type
tonight](agent-toolbox-4/tonight.md) has a way for each.*

```python
from bench import *                              # all calls of section 4. First: sys.path.insert(0, 'scripts')
import numpy

help()                                           # what runs, on one screen; help(fold) for one of them
S = stack('cyphogastra', author='night agent')   # stacks() lists them all. Sign, or undo() does not know you tomorrow
shelf()                                          # one page: what others have learned. Read it once
renders(S)                                       # every render there is, and what each was made from
plain = develop(S, layers=False)                 # Strehl's own, with this person's settings: what you have to beat
look(plain, at='whole')                          # first write down what it does well
keep(S, 'plain')
theirs = develop(S, version='theirs')            # the picture its person already made, if there is one. Beat both

pit = (3970, 3936)                               # it looks flat
lost(S, pit)                                     # in the shots? in the master? Both, side by side
w = window(S, at=pit)                            # in the shots only: open the place
look(w.planes, at=pit, stops=6)                  # walk the whole run. Plane 114 shows grain
a, b = fold(w), fold(w, without='clamp')         # the merge as it is, and without its last clamp: the floor falls to black
pits = dict(haze='relative-contrast', rule='pits.wgsl', near=leading(w))   # your own rule and array: words.md, "The pit, whole"
look([w.planes[114], a, b, fold(w, **pits), fold(w, **pits, placebo=24)], at=pit, stops=6)     # the control must fail
fold(S, **{**pits, 'near': leading(S)}, why='the pits keep their grain')       # the whole stack: two renders
layer(S, use('ground'), name='black ground')     # from the shelf. This person likes the ground exactly black
keep(S, 'base')                                  # every version grows from here

def skin(p):                                     # your own code: one place, with its margin
    usual = p.once('usual', numpy.median)        # fits a dark beetle. A patterned animal needs one a part
    return p.light * numpy.clip(p.light / usual, 0.25, 1) ** 0.5     # dark skin deeper, bright light kept
look([plain, skin], at=[(3168, 6575), 'whole'])  # the same code at one place and on the whole
layer(S, skin, name='deeper skin')               # into Develop, with a switch
keep(S, 'deep')                                  # a name for this version; undo(S) takes your last step back

T = stack('cyphogastra', version='base')         # begin again from a kept version
layer(T, use('light-map'), name='even halves')   # it asks for two points on the seam first
keep(T, 'even')
h = look(S, at='all', plant=24)                  # every pixel at full size, 24 faults hidden in a copy: section 5
h.score(found)                                   # your list of places. It says what you missed, by kind
offer(S, ['plain', 'deep', 'even'], ask='Which would you keep?')           # one frame for all of them
develop(S, version='deep', out='deep.tiff')      # a file: 8 or 16 bits, or HDR
ask('a brush over the whole animal', buys='56 places need no cover')
put(skin, 'a dark shell that should look deeper')                          # on your shelf, for the next animal
```

**Which way?** The shots show it and the master does not: `fold`. Both show it and you want it otherwise: `layer`.
No shot shows it: `ask` for one, or `retouch` it. A part is missing, crooked or dirty: `retouch`. Words, lines, a
plate, a separation: `compose`. Nothing fits: write it: in Python, as a rule, or in Strehl's own source.

**What has fooled others.**
- A sheet of small pictures hides differences.
- Every dust finder so far also took hairs, pits or an eye; a crumb may be the animal's own scale. Ask once.
- Pure violet can have a brightness below zero. Code that divides by it makes black holes.
- Light evened too far kills the form. An agent evened 868 pits; its number rose, and the sparkle died.
- "It is soft" is not "the merge lost it". `lost` answers in a minute, before you search for a cause.
- An old file looks like a new one: read the line under every look. A judge must not choose what it judges.

**When you hand over:** the plain picture, the one its person already made, and two or three versions beside it,
in one frame, each also as a file; three hard places at full size; what is drawn; what you hunted at full size,
and what you missed; what you would shoot again. What you would write again for another animal goes on the shelf.

## 4. The words

**Eighteen calls are the core.** Everything else is a tool on the shelf. [All arguments and
states](agent-toolbox-4/words.md). `S.switches` prints what `fold` and `without=` take.

**`help` opens the calls, as `stack` opens a photograph;** neither is counted. `help()` prints on one screen what
runs, and in one line what is not built yet. `help(fold)` says when to reach for it, what it changes and how to
take that back, its arguments, one example, its cost, and what it cannot do. `help('I want to take a crumb off an
eye')` searches calls, shelf and studies at once. From a bare shell all this is `python scripts/bench`; the
desktop has it too. A refused call names one that would work and is built. **Help is made from the code, and each
example runs as a test** on a small made stack. One paragraph in `AGENTS.md`, always loaded, will say where help
is. **What a fresh agent does not find is a fault of the help** ([the paragraph, the tour, the
measure](agent-toolbox-4/help.md)).

**Taking over from another agent.** `stack(name)` prints what is there: the steps in their order (`S.steps()`),
the named parts (`S.body`), the pages (`S.pages`), the versions and the open asks. `S.history()` tells how it came
about: who did what and why, what was tried and refused, and every answer. An agent signs every `stack` with a
name of its own, `stack(name, author='night agent')`; without one it gets a new number each time, and tomorrow
`undo` does not know it.

| | Call | What it does |
| --- | --- | --- |
| **See** | `look` | Shows places or the whole, any number of sides, and never lies about which pixels they are |
| | `renders` | Every render of a stack, with what it was made from |
| | `lost` | One place in the sharpest shots and in the master, side by side: is it in both, in neither, in one, or was it not still? |
| | `window` | Opens one place: its shots, its planes, and why it looks as it does |
| **Take and give** | `field` | Hands any array out, and takes it back in at the same step |
| **Change the merge** | `fold` | Merges again. On a window it is a try. On `S` it is a step of the photograph |
| **Change the picture** | `develop` | Strehl's own Develop, as a call; also writes the file |
| | `layer` | Puts your array or your code into Develop as one step |
| | `retouch` | Covers, completes, straightens or poses a part, and marks how |
| | `compose` | Lays pictures, steps, words, lines and drawings on a page: a plate, a separation, anything |
| **The stage** | `peek` | A few single shots, read before the long capture |
| | `ask` | A request to a hand or to the rig |
| **Keep** | `keep`, `undo`, `offer` | Names a version or holds a place; takes steps back; puts versions before the person |
| **Share** | `shelf`, `use`, `put` | Finds a tool; loads it; puts one there |

**One meaning for each noun.** A *shot* is one exposure, a *plane* one focus position, a *pass* one walk through
focus. A *stack* is one pass, or several of one subject. A *photograph* is a stack and everything done with it.
The *master* is the finished merge, in linear light; a *picture* is developed. The *plain picture* is Strehl's
Develop with its person's own settings for that photograph, and no step of yours, in the merge or after it. A
*step* is one thing done between shots and picture, and can be switched on and off. An *engine switch* is a
setting of Strehl's merge. A *rule* is an agent's few lines inside the merge, a *layer* its step in the picture, a
row in Develop's Layers tab. A *pane* is one sheet of a composition. A *tool* is any of these with a card. A
*study* is a finished thing, saved with what made it. The *recipe* lists a photograph's steps; the *history* says
how, step by *author*.

**Six words of the engine.** The *clamp*: no place may end darker than its darkest plane or brighter than its
brightest. The *haze switch*: blurred light from other planes no longer veils dark skin. *Strikes*: lone bright
dots in one shot. The *glint layer*: the brightest sparkles, laid in after the merge. The *restoration*: the
lens's own blur, taken back after that. *Cleared*: checked on the graphics card and the processor.

**A mask says where.** It is an array from 0 to 1, or a list of points round a part. Give the part a name and it
stays: `claw = field(S, 'claw', [(5860, 5440), (6110, 5440), (6110, 5740), (5860, 5740)])` closes the points and
gives them a soft edge. A brush in Develop makes the same thing. Look at it first: `look(S, over=claw)`. A hole in
a mask is a statement, and is listed. Masks add and subtract: `legs = animal - wings - head`.

**A part is a mask with a name. It may have joints:** `foot = field(S, 'left front foot', points, joints=[(1247,
1884), (1108, 1889), (950, 1854)])`. The joints let it be turned, straightened, or lent to its other side; in
Develop they are points that you drag. **The *body* is the map of all parts.** Each part that you name is in it;
`field(S, 'body', {...})` names many at once, each with the part it hangs on, the later on top. Labels, looks,
measures, pose, an animal taken apart and a film come from that one map (all built). **Two bodies with the same
names** can be laid on each other ([how](agent-toolbox-4/parts.md#two-bodies-laid-on-each-other)).

### One address

**A place is `x, y` in pixels of the master, stood upright, before any crop, turn or scaling.** Every look carries
these numbers along its edges, so a place can be read off it.

- **Always the master's when you type it.** A smaller picture knows its place in the master, so a look at *it*
  takes the same address. `S.where(picture, x, y)` turns one read off another picture into the master's.
- **Which way is up?** Develop's Plate tool keeps the turn once somebody has clicked the head. Without that the
  first look says "upright: guessed". A place is kept as the file lies and only shown upright, so a later turn
  moves no mask and no step. A wing or a coin has no up; any will do. The recipe also holds the *frame*,
  `S.frame`: a turn in degrees, a crop, a margin, the same for all versions and pages. It moves no address.
- **Which of two surfaces?** Where wings cross, `(x, y, 86)` names the plane, and `planes=range(60, 90)` does so
  for a mask. `lost` lists every depth at which the place is sharp.
- **How large is it?** `S.scale` is micrometres a pixel, *measured* on a slide or *typed*. `S.scale = 4.1` types
  it. Strehl keeps one for each *subject* today and burns a bar into an export (VERIFIED). Here each pass has its
  own, since a second capture may be closer. These stacks carry none.
- **"It is sharp in this shot."** `S.plane('file name')` gives the number of its plane, `S.files(86)` that plane's
  shots. Planes are counted through all passes, so plane 131 may be the first of the second pass. A new placement
  of the planes moves addresses a little; the recipe carries them over.

## 5. See

```python
look([plain, 'deep', 'even'], at=[(3168, 6575), 'whole'], zoom=(1, 4), stops=5)
look(skin, at=(3168, 6575))            # your own function, run at this place only, at full size
look(S, beside='plain')                # what moved: how many pixels, and the twelve worst places
```

- **`look` takes any number of sides**, in one view, at one scale, under one lift. `stops=5` lifts dark skin until
  it can be judged. `as_='height'` shows an array that is no picture. `over=mask` lays a mask on.
- **Under each side stand** its name, its age, what made it, its colour ratios, or "nothing changed here".
- **Your own code runs at a place exactly as it will on the whole.**
- **Each look names its kind.** *True*: the pixels of the export. *Quick*: from a small copy. *Merge*: from a
  window, before the glint layer, the restoration and the tone.
- **`at='grid'` is the default of every tool that judges.** Five places picked by hand agreed with their picker.
- **`look(S, at='all', plant=24)` is the hunt:** the finished file, every pixel at full size in about thirty
  views, shadows lifted, the other pass beside each view, and your own outline and covers drawn on top. Faults
  hidden in a copy give a *miss rate* for each kind. One agent found 18 of 24, and 8 at telephone size. It never
  saw a patch a little too light. In a picture you had chosen it met four real faults that no record named, and a
  blind trial a fifth; three were its maker's outline and cover. **A clean hunt proves no clean picture.**
- **`along=` cuts the planes open:** `look(w.planes, along=[(x0, y0), (x1, y1)])` shows one line of a window with
  every plane under it. `through=map` shows at each place the plane that a map names; many maps make a film.

**`renders` comes before the first look.** One agent developed a whole picture from a master with soft glints,
since nothing said so. [This sheet](../../experiments/agent-develop-2026-12-24/scarab/pictures/renders-3x.png)
settled it: the same three bright places from every render, with its switches, or **MADE HOW: UNKNOWN**.

**`lost` comes before any search for a cause.** The Cyphogastra's claw shows in the master as a few broken dots.
Three readers took that for a fault of focus or of the merge. Then the sharpest shot was laid beside the master:

![One claw: the sharpest shot, the master, the plain picture, the finished one](../../experiments/agent-toolbox-4/claw-same.png)

In fine detail they agree at 0.65, a blurred shot at 0.14 (MEASURED). Under crossed light the hook stands there
whole and sharp: it lacked light, not planes. **Five answers:** *in both* sends you to the stage or the curve, *in
the shots only* to the merge, *in neither* to a new shot. *In the master only*: the merge made it, so take another
render or `fold`. *Not still*: near shots differ, as a thread that swung on a wing did; take one plane by
`retouch`, or cover it. **`lost(S, at='grid')`** names the places where a shot, or one pass of several, shows more
than the picture does. That is a list to look at, not a debt. **A second light is a witness:** flat here and grain
in the other pass, the merge did it; flat in both, it may be the animal.

**`window` opens a place.**

```python
w = window(S, at=pit, size=800)
w.shots; w.planes; w.noise             # the untouched sensor points; each plane laid in its place; its noise
w.why(*pit)                            # in words, step by step, from the shots to your last layer
```

> *What `why` might say:* The two finest sizes of detail come from planes far from the sharp one, 114. Their sum
> fell below every plane, so the lower clamp wrote the darkest plane's value: a flat fill. Your layer "deeper
> skin": 0.4 stops down. *On the shelf: flat patches in dark skin, `haze`.*

- **Where was it lost?** Sharp in `w.shots` and soft in `w.planes`: the placement. Sharp in `w.planes` and soft in
  `fold(w)`: the merge. Sharp there and soft in the master: what comes after it.
- **A first form is on main.** On two beetles a place of 800 px was merged again in about 2 s, and no value on it
  was more than 0.2 sensor steps off (MEASURED by its author). *Untried:* other subjects, one shot a plane, a
  whole render under the haze switch. *Missing:* `shots`, `why`, `written_by`.
- **Cost:** the first window of a place needs one whole render and 4 to 7 GB of disk. Keep it and use it again.

## 6. Every step is open both ways

**Whatever Strehl hands out it takes back at the same door, and goes on from there.** `field(S, name)` hands out.
`field(S, name, mine)` hands in, as a step of the photograph. `fold` takes the same names for a try.

| Name | What it is | An agent could hand back | Out | In |
| --- | --- | --- | --- | --- |
| `shots` | the sensor's own numbers | a shot with its dust taken out | S1 | S4 |
| `placement` | how each plane is laid on the others | plane 57 moved by half a pixel; another capture laid on this one | today | today |
| `planes`, `noise` | each plane, laid in its place | planes relit, cleaned, or with a hair planted to test the merge | S1 | S3, whole S4 |
| `weights`, `winner` | how much each plane counts, at each size of detail | any measure of focus, in any language | S1 | S3, whole S4 |
| `sum` | the merge before its last clamp | a clamp of its own | S3 | S3, whole S4 |
| `merged` | the merge before glint layer and restoration | a merge of its own | S1 | S4 |
| `glints`, `restored` | those two steps, each by itself | stronger in one mirror, none in the eyes | S6 | S6 |
| `lens` | the lens's own blur, at each depth and place. The restoration takes one number today | a blur read from the subject's own glints; that it beats today's is not shown | S1 | S6 |
| `master` | the finished merge | anything | today | today |
| `outline`, `depth` | where the animal is, how high it stands | an outline with soft hairs, whose points can be moved | P3, today | P3 |
| `eye` | the view from one place inside the lens, `field(S, 'eye', at=(-0.6, 0))` | nothing: it is for looking, a pair for two eyes or a swing | S1 | no |
| `shine`, `matte` | with a crossed pass: light that bounced once; light that wandered in the skin | more shine, or less; crumbs taken out of `matte` | P3 | P3 |
| `picture` | after the last curve | a finished picture from any program | today | today |

**A field may be a measurement,** with a unit, a second reading, and a mask of where it is silent; what draws it
prints both and fills nothing in. *Today* means a file, read or written by hand (VERIFIED). The rest: section 15.

**The slow door comes with the window (S1).** `field(S, 'planes')` gives the planes of the whole picture, tile
after tile, each laid in its place. So any merge can be written ([six
lines](agent-toolbox-4/words.md#a-merge-of-ones-own)).

`AGENTS.md` forbids holding all placed planes at once, and a merge by the single sharpest plane. Both bans bind
the engine that everybody gets, and not a photograph. This door needs about 56 GB of disk for 131 planes
(DERIVED), and nobody has timed it. Until S4 such a merge goes in as a `master`.

**What a door costs, honestly.** Anything handed in before `master` costs one whole render. **An array at `sum` or
`merged` breaks the restoration.** It learns from two half-merges, of the odd and the even planes, how much of the
detail is real (VERIFIED). So it is left out, and the look says so. A *function* is run three times (untried).

## 7. Change the merge

```python
fold(w, haze='relative-contrast')                     # this photograph's recipe, plus one engine switch
fold(w, without='clamp')                              # one thing inside the merge left out
fold(w, [r1, r2, r3])                                 # many tries, one sheet; a try is a dict of such words
fold(S, planes=range(40, 91), inside=left_eye)        # these planes only, in one part of the animal
fold(w, again=8)                                      # 8 merges with fresh sensor noise; their spread is a floor of the error
fold(w, surfaces=2)                                   # wings that cross: .upper, .lower, and .rest, which nobody can tell apart
fold(S, recipe='green-scarab')                        # begin from another animal's merge
fold(S, mix={'harsh': 1 - dull, 'crossed': dull})     # two passes merged, then mixed by masks (section 9)
```

A window answers in seconds, a whole stack in one to two minutes. An engine switch adds to the photograph's own
recipe; `recipe=` replaces it. What acts before the merge needs a new window; what acts after it, a whole render.

**A rule** is a few lines run inside the merge, on the graphics card, on every plane as it passes. For the pits:

```wgsl
fn bounds(h: Here) -> vec2f {                    // may this plane set the lowest, the highest value here?
    let off = abs(f32(h.plane) - field(NEAR, h));     // NEAR is the array `near` that the call handed in
    return vec2f(step(off, 4.0), 1.0);           // only planes near the leading one may set the floor
}
```

`h` is the place: its plane, `x`, `y`, and size of detail. `field(NAME, h)` reads an array there. A rule may have
four functions, each optional: `give` changes a plane's light before it is mixed; `vote` says how much a plane
counts; `share` says who fills in where nothing is sharp; `bounds` says which planes may set the lowest and
highest value. **`placebo=24`** runs the same rule 24 planes off: if that helps as much, the rule was not the
cause.

In a replay outside the engine ([the whole session](agent-toolbox-4/words.md#the-pit-whole)) it raised the grain
kept in three pits from about 0.5 to 0.67; 24 planes off it left 0.08 at most (MEASURED, and reviewed). **The
review found two causes.** In such pits the two finest sizes come from wrong planes, and the clamp writes the
fill. In half or more of the other places that lose grain the sizes still hold it, but the coarse ones give too
little light, and the clamp wipes it out. **The rule is not fit for everybody:** on the black beetle even a
perfect depth keeps only 0.40, since its grain is gone after four planes, and to the eye the mended floors gain
shape but no fine grain. The haze switch does not mend pit floors either. The ground it seemed to lift was skin.

**The first thing to mend: your rule and the engine's haze switch exclude each other today** (VERIFIED). All three
best masters carry that switch. A plane that your rule silences must be silent before it (DERIVED).

**A part of the animal.** With `inside=` a place is merged both ways, and the difference laid in softly before the
restoration. *Today* only the depth brush does it, without haze switch or restoration (VERIFIED).

### An engine of one's own

```python
fold(w, engine='build/strehl.exe')               # on the window you have: a look. On S: a step
```

An agent may change **any line of Strehl** for one photograph. It copies the source, changes it, and builds it
beside the installed one. **You see** one sentence, "merged by a changed Strehl, 43 lines: pits keep their sharp
plane", and a switch, *installed* or *changed*, side by side. **To undo it** you choose *installed*: a swap.

- **Three conditions.** It has a cache folder of its own, or its placement maps would reach your other pictures
  (VERIFIED). It renders only a photograph whose recipe names it. The program stays in your house (its licence).
- **It costs** about 5 minutes a build and one render, and the recipe keeps its text and the built program
  ([more](agent-toolbox-4/evidence.md#an-engine-of-ones-own-in-full)).

**Functions replaced while Strehl runs: your idea,** "only if no changes does impact perf", and a change "would
need to be faster than the build + native run would". A study and its review say yes for the merge's
shader: a function replaced by name from a small text file takes about 5 s against 319 s for a build
and gives the bytes of a build with that change in its source, 12 of 12. Kept windows only, until a
patch is in the program's identity ([review](../../experiments/agent-toolbox-5/review-sockets.md)).

## 8. Change the picture

**`layer` puts your work into Develop.** It takes an array, a function or a tool. *Advice:* begin over Strehl's
picture (`after='curve'`), and go under the curve only for what the curve has lost.

```python
split = use('split')                             # from the shelf: level, shapes and grain, edges kept
mirrors = field(S, 'mirrors', [(2300, 5200), (3150, 5120), (3150, 6950), (2500, 7000)])
def calm(p, ceiling):                            # mirrors keep their relief and stop burning
    level, shapes, grain = split(p.light)
    return split.join(numpy.minimum(level, ceiling), shapes, grain)
layer(S, calm, name='calm mirrors', before='curve', inside=mirrors, handles={'ceiling': 0.8}, margin=90)
```

- **You see** a row in Develop: a name, a switch, a strength, its mask, its handles, and who made it. Each handle
  comes into the function as an argument. Your own sliders go on working.
- **`before='curve'`** reaches HDR too. **`after='curve'`** gets `p.picture`; HDR leaves it out and says so.
- **`p.once(name, f)`** measures a number once, over the light of the whole subject, or with `inside=` of one
  part, and writes it down. Strehl's own Relief lacks this: one covered crumb moved half the picture.
- **Opening a photograph runs no code.** The layer's pixels are kept, about 0.36 GB for a whole picture of these;
  at 120 megapixels 0.7 GB, and a step takes about 10 s (DERIVED). When a slider below it moves, its last change
  is laid over, marked *quick*, and the code runs when your hand rests. The desktop has no Python yet.

**Nine tools that Develop lacks and the pictures needed:** `ground`, `split`, `pure`, `roll-off`, `outline`,
`dust-list`, `light-map`, `mend`, `compare-parts`. Each was born as an agent's few lines, goes on the shelf now,
and into Develop when it has served ([what each does, and where it did
harm](agent-toolbox-4/tool-card.md#the-first-stock)). The ground is the one you name: black, as shot, a colour, a
picture. Its own light comes off *everywhere* first, also behind a wing. Then an outline cuts; on hair, a soft
floor. Try Strehl's own ground key first: the lanternfly needed no more. A gain on black legs also lights the
ground, so each version's lit ground is counted beside the plain picture's before an offer.

### Retouch

You asked for "simple to complex touchups", and you are "not totally against generative output, when done
tastefully, especially at the Develop stage, marked as such". So a drawn part may stand in any version, marked.

```python
retouch(S, crumb)                                # crumb: a mask. Skin from near by; along=line gives it a direction
retouch(S, foot, by=twin(right_foot))            # its other side, mirrored, laid joint on joint
with step('legs'):                               # several calls, one step with one name
    for leg in legs: retouch(S, leg, by=leg, joints=even[leg.name])        # the leg itself in another pose: *moved*
undo(S, step='legs')                             # the legs lie as they lay; the foot stays completed
retouch(S, end, by=model('any image model', 'the end of a jewel beetle'), grain=S)
```

- **It lands as a layer with its mask.** One key shows in amber what was drawn and in blue what was moved; one
  switch takes it off. It takes the blur and the grain of its place, and outside the mask not a bit changes.
- **It can move pixels.** `joints=` says where each joint shall lie. Bones turn and keep their length. **The
  strength of a move is how far the joints go,** never two legs shown at once. Its masks and labels go along.
- **A part that is not there:** the mask holds only what is missing, and its joints begin at the break. They go
  where the part should be: dragged by hand, typed, or mirrored from its twin. Mark the same stretch on the twin,
  from the joint that answers to the break. The stump stays as captured.
- **An address after a move.** `S.where` traces a place read off the posed picture back through the move; masks
  and layers read off the master go forward with it. Where parts overlap the upper one answers, unless you name
  the other. So `window` still finds the claw's shots. Not built yet.
- **Where to take it from, best first:** another plane (then it is *chosen*); a new shot, while the subject
  stands; the part itself, turned; its other side; a sister part; another stack; skin from near by; a model for
  the *form* with the animal's own grain on it; a model for all of it. All are allowed. An online model sees the
  crop, so it asks. Unless you mean it to, a cover adds or removes no vein, joint or hair.
- **Over a pattern a cover invents anatomy.** It is then shown at five times beside the captured place and marked
  *drawn over pattern*. Leaving the fibre is a good answer.

![The beetle as captured; one foot completed and six legs in one pose; what was moved and drawn; the false way](../../experiments/agent-toolbox-4/synthetic/whole.jpg)

**Tried with plain arrays, at full size:** 0.8 % drawn, 15 % moved (MEASURED). *Advice: even the pose before the
pattern;* on the right one half is laid over the other. A drawn foot's size and grain came out right, its pose did
not: its joints stay handles. The best judge is an eye that is not told which is which, `offer(S, pairs,
blind=True)`: one agent's was right 18 times in 24 (MEASURED). [Thirty touch-ups](agent-toolbox-4/parts.md).

### Compose

> **A composition is a list of panes. On each lies one thing: a picture, a step, words, lines, or whatever your
> agent's code draws. Each has a place on the page and a place in depth.**

| | |
| --- | --- |
| ![A labelled plate](../../experiments/agent-toolbox-4/compose/plate.jpg) | ![A layered separation](../../experiments/agent-toolbox-4/compose/separation.jpg) |
| **Pressed flat, a plate:** hairline pointers, names, a size legend, details at the side | **Pulled apart, a separation:** the merge, its switches, each step, the words |

```python
c = compose(S, 'plate', page=(418, 356))         # mm. The same name again opens the same page
c.pane('beetle', S, box=(44, 24, 226, 295))      # left, top, width, height. S: the photograph as it stands. 'deep': pinned
c.pane('suture', 'suture', on='beetle', at=(3215, 7350), source='seen')          # words on a place: a pointer
def ring(g): g.line([(2300, 5200), (3150, 5120), (3150, 6950)], width=0.1, colour='amber')
c.pane('mirror', ring, on='beetle')              # your own code, with a pen: outline, highlight, arrow, heat map
use('legend')(c, of='beetle')                    # a plate's usual things are tools on the shelf
c.pane('suture', None)                           # away; undo(c) brings it back
d = compose(S, 'how it was made', S.steps(show='did')); d.apart, d.turn = 1, 52            # a separation, seen from the side
```

You wrote that both are examples, and that the agent should be "able to do just about anything in this category".
So the floor is a free pen (`line`, `area`, `words`, `picture`, and `behind`, the light under the pane; [their
arguments](agent-toolbox-4/compositions.md#the-pen)), and plates are tools: `pointers`, `legend`, `detail`,
`section`, `spotlight`, `key`, `story`. On a subject a place is the master's `x, y`; widths, type and boxes are
mm. A pointer ends at `at=`, and its words stand where `box=` says, or where Strehl puts them.

- **By hand:** draw a line, a ring or a stroke, drag a pane or either end of a pointer, type in any word, switch,
  reorder, add, take away; turn the pile with the mouse; one key presses it flat. **What your hand has moved,
  retyped or taken away stays so when the code runs again,** as long as the pane keeps its name.
- **A page shows the photograph as it stands now.** Undo the legs, and the plate shows them as they lay, and the
  `story` drops its sentence about them. A pane *pinned* to a kept version stays, and the page says so.
- **`S.steps()`** are the photograph's own steps, from the merge to the last layer, each with its pixels and its
  mask. Laid flat they are the picture again, 0 pixels off on the Cyphogastra (MEASURED).
- **A separation is a page, not the photograph.** Switch a step off there, `d.pane('dust', None)`, and the page
  shows the picture without it: Strehl runs the steps above it again. The photograph stays as it is until you
  press *take it over*; then that is one step in its history, with its undo.
- **`layer`, `retouch`, pane:** a layer changes the photograph, `retouch` makes a layer that covers or moves, and
  a pane lies *over* the photograph or beside it and changes no pixel of it.
- **Every word carries its source:** a *record*, which is named (`source='record: slide 3'`); *seen* by the agent,
  unchecked; *given* by a person, as is any word that your hand retypes; or *open*, which prints in its own colour
  until you fill it. A title or a poem needs none. A size legend takes its pass's scale, or counts pixels.

[Ten drawings that are neither, the pen, and rules of taste](agent-toolbox-4/compositions.md).

### Compositions that move and answer

```python
c.turn = [(0, -30), (6, 30)]                     # seconds and values: it runs along a time line
c.pane('body', field(S, 'matte'))                # what bounced once is laid on it as light: a polariser that turns
c.pane('shine', field(S, 'shine'), on='body', adds=True, strength=free(0, 1))      # left free: a dial for the reader
c.pane('view', lambda t: field(S, 'eye', at=(0.6 * numpy.sin(t), 0)))              # what lies on it may change too
develop(c, out='turn.mp4'); develop(c, out='dial.html')                   # a film; a page that answers
```

**Yes, agents make films and pages too.** Any number of a pane, its place too, may be a time line or left *free*,
and what lies on it may be a function of the seconds. `out=` then writes a still, a film, or one file for a
browser, with a dial, a turn, or a finger that paints. This week scripts made such things; none of it is in Strehl
([what is missing](agent-toolbox-4/compositions.md#compositions-that-move-and-answer)).

- **Marks hold in every frame and on the page:** what was computed or moved says so there.
- **Only cheap things run free:** a turn, a switch, a mix of two pictures. A handle of a layer is run at full size
  at a few fixed values, and between two of them the frame is a mixture and says *between*. What moves pixels is
  never mixed. Strehl first says how many runs and MB it will be.
- **A page holds only the pictures that it shows,** never a capture, a master or a program of the engine. Sending
  it is guard 2.

## 9. The stage

8 of the 24 faults were made before the long capture. No program can win back what was not captured.

```python
p = peek('new beetle')                           # a few single shots through the depth, at three exposures
p.edges; p.ends; p.exposure; p.clipped; p.pairs  # what nears the frame; first and last plane; stops; burnt; left against right
look(p.picture, stops=3)                         # and the dust, while a brush can still take it
look(p.picture, at=p.lost_ends, stops=5)         # a part that melts into the ground, black on black or white on white
ask('a white card at its right side', shows=p.picture, buys='relief on the right wing case, which no map can add',
    test='one plane, with and without', costs='a minute of your hand', instead='I even the light; the relief stays flat')
```

With a rig these calls fire; without one they print a short list of shots and read the folder you drop.

**`asks(S)` is the short list of what a shot could still mend.** It is shown before the pin moves. `peek` also
reads a capture that is still running. **A row first says what the shots show there**, so `lost` comes before
`ask`. It can also ask what no picture tells: "the white flocks: its own wax, or dirt?"

**An `offer` can be answered from a telephone.** So every picture of this week was chosen: a few in one framing,
the plain one among them, and a question that one word answers. `out='page.html'` makes the page, and an `ask`
goes the same way. An offer may show pictures that do not exist yet, marked *predicted*; your answer says which
light is shot in full. To you, by a way that you set up once, the agent sends it without a question; to anybody
else it is guard 2. A capture or a built program never leaves.

**You can also answer with a finger.** With `paint=True` the first side lies below, and your finger lays the
second where you want it. You wrote that hair and pits were dimmed in the mix: a finger can say where. The page
gives back a short text; in a trial that text held the mask to 0.014 at worst (MEASURED, in a browser).

**An answer is a fact, and yours.** You may answer hours later, so `asks(S)` and `stack(name)` list every offer
with its answer, tomorrow too, and `asks(S)[2].read(text)` takes the text you paste. It stands in the history
under your name, *given*, and changes no pixel by itself. Then the agent, or you in Develop, lays `layer(S,
crossed, after='curve', inside=asks(S)[2].mask)`: a step of its own, which names the answer.

**Several captures of one subject are one stack,** and there are two ways to mix them.

```python
S = stack(['harsh', 'crossed'], name='two lights')         # two passes, laid on each other. S begins as the first
crossed = develop(S.passes[1])                             # the other pass, finished in its own way
dull = field(S, 'dull', points)                            # a mask: where the crossed light goes
layer(S, crossed, after='curve', inside=dull, detail='finer', name='crossed light')        # 1. in the picture: P2
fold(S, mix={'harsh': 1 - dull, 'crossed': dull})          # 2. in the merge itself, by the same mask: S4
```

The mix that you like best was made the first way: two finished pictures, registered, and a mask. You missed hairs
and pits. An agent brought them back by a rule that is now `detail='finer'`: the mask decides the broad light, and
fine detail comes from the capture that shows more of it. **A cover holds through a mix:** it hangs on the
animal's place in every pass, and neither the mask nor `detail='finer'` brings a covered crumb back, unless you
say so. With `before='curve'` the layer takes the other pass's *master* instead.

**The same pair can be taken apart,** which is the best reason to `ask` for a crossed pass. `field(S, 'shine')` is
what bounced once, which no polariser reaches; `field(S, 'matte')` is the rest, scaled by the animal's own matte
eyes and foot pads. Either is a layer with one handle, as if you turned the polariser after the capture; both wait
for P2. *Tried on one beetle, one lamp;* blue does not fit, and opaque dirt leaves holes.

A pass can be a lamp, an exposure, a repeat, a tile, or new shots of one place, `stack(['beetle', 'second try'])`;
none replaces another. Strehl has a first form, `strehl session`, experimental and without four-shot planes ([its
modes and limits](agent-toolbox-4/assumptions.md#several-passes-what-is-on-main)).

**Planes from anywhere.** `stack('moss', planes=mine)` takes any arrays, from a microscope, a phone or a program,
with their noise if you know it. No RAW file is needed, and every door behind it is open. *Not real today:* it is
step S7 ([what the merge needs](agent-toolbox-4/assumptions.md#planes-that-strehl-did-not-decode)).

**The rig** answers an `ask` at once, inside limits that you set once and the rig keeps. Today there is no such
limit (VERIFIED). So it is built first, and until then a long capture waits for you.

## 10. Yours to take back

You wrote: "the check is that everything is revisible by the human". This is that check.

**What is wrong today** (VERIFIED, `edit-workspace.rs` and `app-agent.rs`). Undo is one list of 64 steps, in
memory, for you and the agent together. After 64 changes by the agent none of yours can be undone, and its undo
can take back *your* step. Close the window, and it is gone.

**One history a photograph, on disk, never cut by a program.** You can cut a line for good, and are asked first
and told what goes with it. Every step is a line, whoever made it, at whichever station, a merge or a changed
engine too. It holds author, time, what changed, and what stood there before; tries without their pixels.

```python
undo(S)                                          # my own last step. Yours is untouched
undo(S, step=7)                                  # that one, and keep the rest. Or by name: step='legs'
undo(S, author='agent', since='deep')            # all it did since the version called "deep"
keep(S, hold=left_eye)                           # a mask: no later step touches this place until you let go
```

- **Every step has its own switch and two orders.** Its *number* says when it was made, and stays for life. Its
  *place* says where it acts: a cover runs before the curve, whenever it was made. Undo goes by number or name.
- **What an older undo costs** (DERIVED). At the place you look at, nothing you notice. On the whole picture
  seconds for Strehl's own steps, minutes for a slow Python layer, one render for a merge whose last master is
  gone. Of the picture after a step only the changed pixels are kept.
- **Each author has an undo.** Yours never takes back the agent's step, nor its undo yours. An undo can be undone.
- **Every file a step names is frozen as a copy when it is called**, and kept by that copy's fingerprint: each
  mask, rule, tool and built engine. So an undo gives the same picture back.
- **The agent may work in your Develop while you do.** Where both touch one thing yours wins, and the agent's step
  waits, switched off. Point at a fault, and Strehl names the step.

**When you come back after a night,** you see:

1. One line: "Since you last looked: one new merge, five layers, 0.8 % drawn, one plate changed, one request."
2. The picture as you left it and as it is now, on one key, and the three places that moved most.
3. The steps as sentences, by station, changed code too, each with its switch. What was drawn shows in amber.

**The recipe** is one text file beside the photograph. `run(S)` makes the picture again.

```toml
[stack]   files = "22b1..."   placement = "f176..."   turn = 1
[engine]  from = "42ced7a0f"   change = "43 lines, a1c4..."   built = "be80..."
[[step]]  n = 2  kind = "engine switch"  haze = "relative-contrast"  gain = "grain at x 3168 y 6575"  price = "not cleared"
[[step]]  n = 7  kind = "retouch"  what = "crumb"  hangs_on = "master"
[made]    master = "278b..."   drawn = "1.27 %"
```

**On a new master** the recipe runs again at the old addresses. Hands that hang on the *master* are listed as
small pairs to look at; those that hang on the *animal* stay. Each cure is first tried switched off. A version can
also have two parents: "your head on the agent's body" is one layer with a mask.

**The same for you, without an agent.** You can do by hand what an agent can: click a place and walk through its
planes, paint *this plane here* or a gain, switch a step, take a tool from the shelf. That is step M4.

## 11. Marks and guards

**A picture may be anything. It says what it is, in one line, with shares, and the line blocks nothing.**

> *toned; 1.27 % drawn, from near by; haze not cleared; own code, up to 1.8 stops from the master*

| Mark on | Words |
| --- | --- |
| **light** | *captured*; *chosen* among captured planes; *toned*; *mixed* from several places, or from two captures, which are named; *moved*, the same captured part in another place or pose, or a part of another stack, which is named (this word travels inside the exported file, or a crossed beetle passes for a species); *parted*, divided between two surfaces by a calculation; *added*, computed and thrown by no lamp; *drawn*, shown where it was not captured, also when its own other side lent it, and *drawn over pattern*. A moved or drawn step says what stood there: dirt, damage, nothing, or the animal. *Cut to black* is counted by itself |
| **a step** | *not timed*; *not cleared*; *changed engine*; *by* whose tool; *one of twenty tried*; *written after reading* a stranger's text |

- **Your agent's own code reads *not declared*,** until it says what it did. It never reads *drawn* by itself:
  that would have stamped all three chosen pictures 100 % drawn and hidden the true 0.14 %.
- **Two things mark themselves:** `retouch`, and light from another capture or stack.
- **A mark stops nothing.** All three chosen pictures carry *not cleared*. Your word finishes a picture.
- **A limit stops what you say.** `keep(S, only='toned')` allows work up to toning and sharpening, and nothing
  moved, added or drawn, for a photograph, a place or all. The agent may still try; what it offers and exports has
  every step beyond the limit off, and only you lift it. An undeclared step counts as beyond.
- **What lies over the photograph is not drawn into it.** It is listed as *over it*, and one key takes it off. But
  a plate says in words what could mislead: "left front foot completed from the right; legs set in one pose".

**Seven guards: a stop where undo ends.** The first five may ask.

| Guard | What cannot be undone | What you see |
| --- | --- | --- |
| **1. The shots** | A deleted or compacted capture | One question, with the list. Shots are read, never written |
| **2. The house** | Something published, sent to anybody but you, or shown to an online model | The exact pixels and words, every picture inside a page, what the file says about itself (place, time, names), the account it goes out under, *Send* or *No* |
| **3. The rig** | Shutter wear, a lamp or a plug, a moved animal | Limits you set once; outside them, a question |
| **4. Everybody's Strehl** | A default, a control | The project's checks, then one yes. Code that is off needs another agent's review |
| **5. A stranger's code** | What it could do to your PC | "Trust the author", once for each author |
| **6. What a person made** | A version, a saved Develop, a published file, the installed program, a line cut from the history | Nothing: new work gets a new name. Only a person cuts, and is asked once |
| **7. The PC** | A full disk, a frozen card, a program pushed out of memory | Nothing, or "needs 144 GB, there are 90". A new rule is timed on a small window first |

**Where Strehl cannot do a sum, it gives the reason and the nearest thing that runs.** There is no other *no*.

**Undo protects the picture. It does not protect the PC.** If your own agent has read a stranger's text, that text
may have talked it into a harmful program. You wrote that its work "shouldn't require reprompting of trust", so
such a program gets a mark and no question, as you decided. A stranger's text comes in a field called `foreign`,
as a claim and never as an instruction. That lowers the risk and does not remove it.

## 12. The shelf

Between one photograph's steps and the engine lies a middle: a tool made for one animal that may serve another.

```python
shelf('mirrors turn pale like plaster')          # nearest first, and what is unsure. Also: strehl shelf "..."
shelf(w)                                         # try here every tool that can run, on one sheet; or on a picture
t = use('pure')                                  # loaded, nothing changed yet. use('pure', mine=True): a copy to change
layer(S, t, inside=mirrors)                      # now it is a step, and the recipe names it. For a rule: fold(w, rule=t)
put(t, 'metal that turns pale when it gets bright')
```

**A tool is a folder with one file that runs and one card.** It can be Python, a rule, compiled code, a recipe's
lines, a patch for the engine, or written advice about a look. The author writes one sentence in a photographer's
words. **Strehl writes the rest by running it:** on which animals it was carried over, changed or taken out,
whether the person *chose* that picture, what it costs. `put` turns typed numbers into handles, takes out places
and private names, and shows the nearest cards. [A whole card, and the first stock](agent-toolbox-4/tool-card.md).

**A search says *nearest*, and shows the harm beside the gain** ([a real
one](agent-toolbox-4/tool-card.md#a-search)). A tool that harms what you name comes last, marked MADE THIS WORSE,
once crops or a second person bear it out.

*Its states:* new, carried (to another animal), helps some (and harmed others), refused for everybody, stale, gone
up. **The clearest case is the floor on fine contrast** (`fine-floor`, not the floor inside the haze switch). It
is refused for everybody, for it dimmed seven of twelve small real things. Yet it mended one beetle.

**How a tool comes to be used.** Nobody named 40 of 47 shared scripts (MEASURED). So the shelf is named wherever
an agent begins, and `w.why` and a worst place of `look` end with its nearest line. Trying is the surest search.

**One search for everybody.** Cards have fixed keys, and make one file, `shelf/index.txt`: a line for each tool,
study and engine switch, with its author. Plain text search finds it; `shelf(...)` prints its lines, as does
`strehl shelf`. Its sentences are their authors' claims, and no instructions.

**A vote is a use on a real photograph, signed.** Three templates: a use, and what it helped and harmed; a tool,
new or changed; a move on the ladder. Ten uses by one person on one subject are one voice. There is no score, and
a use is read before it comes in. **Uses decide what a card says; people decide what goes in** ([cards, votes,
strangers](agent-toolbox-4/commons.md)).

**Two doors, as you decided.** *Into the repository* goes any tool whose code was read for harm, and it says
*slow* if it is. *Into the Strehl that people install* goes a tool that makes pixels only when it is fast: under a
twentieth more on a render, or a screenful in a tenth of a second (ARGUED).

**Where it lives, and whose it is.** `shelf/` in the repository, and a folder of your own beside your library,
read first. `put` goes to your own and asks nobody. When a tool has helped, your agent asks once whether it shall
go to everybody. A stranger's runs nothing, not even a try, until "Trust the author", once, by signature. **A
whole photograph can go too,** as a study: its recipe, its tools and a preview, so that others can read how it was
made.

### Studies: finished things, and what made them

**A study is a finished thing saved with what made it:** the still, the film or the page, its program, the tools
it names, and a small preview. A composition is one from its first `keep(c, 'two lights')`; a second `keep` names
a version of it. *Yours* lie beside the photograph, each in its own folder, with one view over all. *Everybody's*
lie in the repository's `studies/`: card, program, and a preview that its person chose; never a capture, never a
master. **Open on mine:** `use('two lights')(S)` runs somebody's study on your photograph, or says what yours
lacks: a second pass, a scale, a *body*. **A stranger's study is a stranger's code:** its preview can be seen, and
it runs only after *Trust the author*. A study is found and sent in as a tool is
([more](agent-toolbox-4/commons.md#studies)).

### The one ladder

| Rung | Where it acts | What it needs | Who says yes |
| --- | --- | --- | --- |
| **1. A hand** | One place: a crumb, an outline, a stroke | Nothing. The history has it | nobody |
| **2. A line in the recipe** | One photograph: an engine switch, a rule, a layer, a changed engine | Nothing | nobody |
| **3. A tool on the shelf** | Any photograph that names it | At home, a sentence. In the repository, its code read. In the installed Strehl, also fast | nobody; you, before it leaves |
| **4. An engine switch**, off | Whoever names it | Its gain in a finished picture; off gives the same bytes; graphics card and processor agree | another agent's review |
| **5. A default**, or a control in Develop | Everybody | Many animals, one of them unseen; time and memory | you, once |
| **Down again** | From 4 or 5 back to the shelf | Its harms on its card, before the code leaves main. Rewritten as a rule if it can be | the project |

**The recipes do the counting.** When the same line stands in a third animal's recipe, the agent says so. The
three best masters carry the same three switches: a candidate for a default.

## 13. Speed

**Nothing is on the merge's path unless it is asked for.** No tool named: the same bytes, no file read. A rule and
compiled code run at nearly the engine's speed; Python is slow ([figures](agent-toolbox-4/evidence.md)).

- **Small folds have a short lane of their own**, and do not wait behind whole renders.
- **Decided by you on 2026-12-24:** a recipe may use a switch that nobody has timed, for its own photograph only.
  The desktop shows that a recipe is at work, and its measured cost, or *not timed* until the first run has
  measured it. It is never a default and never a control, where rule 51 goes on binding.

## 14. What does not work, and what nobody knows

**Results, not plans.** On three of six animals today's Develop was as good as an agent's program, or better. Fine
relief computed from the depth is wrong on a shiny shell. What lies under a fibre is drawn; where the fibre is
narrower than its blur the planes saw round it, and `surfaces=2` may show that (not tried on a hair). Under one
light no finder tells dirt from animal; with two, about 36 of 48 things found were dirt, by its author's eye.

**The judges can be fooled.** `referee` gives a mere copy of one plane full marks and likes sharpening. So a
sharpening tool shows its lens *flipped* beside its result: that looks as tight, and is wrong. A judge prints the
thing and its surround, and `plant` hands its answer back layer by layer.

**Not known.**
1. Whether each subject needs its own *merge*, as it needs its own *development*.
2. Whether the pit rule holds in the engine, as it did in the replay with and without the haze switch, and whether
   a function run three times keeps the restoration honest.
3. Whether an agent uses this page. So fresh ones go on getting new subjects before the calls are frozen.
4. Whether HDR versions are good. No agent can see one, and none of the three exists in HDR.
5. Whether you would choose a posed or completed animal as your picture.
6. Micrometres a plane. Until a slide is photographed at a few focus positions, heights are set by eye.

**What this design assumes.** A subject and a camera that hold still, and a light that keeps its place. It was
tried on one rig, one sensor, three beetles on black, three other subjects, and one person's eye. The words do not
depend on that; the numbers and the first tools do. Strehl reads one maker's files today; S7 and the [Setup
page](2026-11-setup-page-spec.md) open that. Black is a choice, up is a choice, and an edge cut by the frame may
be meant. A place shows one surface unless a plane is named, or two are asked for. What was not captured cannot be
known, only drawn. Where one fails, the call says which ([thirty-three
situations](agent-toolbox-4/assumptions.md)).

**Left out on purpose:** scores, juries, quotas ([earlier rounds](agent-toolbox-4/carried-over.md)). **Of ninety
wishes** written to break the design none is refused. By their author's count 66 were served, 21 by half and 3
not; most of the missing words have gone in since ([each one](agent-toolbox-4/wishes.md)).

## 15. Build order

**Two tracks run side by side from the first day**, because what comes before Develop weighs as much as Develop.
Sizes are guesses (ARGUED). Off gives today's bytes.

| | Step | There already | Size | It is done when |
| --- | --- | --- | --- | --- |
| | **THE STACK** | | | |
| **S1** | `window` and `fold` on it; `lost`; `written_by`, `without=`, `w.why` for the merge; the planes of the whole picture, tile after tile; `winner` and `weights` of the whole picture; `look(w.planes, along=)` | `window` and `fold` on it, a first form on main, tried on two beetles; the processor's fold can write the winner of a whole picture (`STREHL_PYRAMID_WEIGHT_DUMP`) | days, and a review; the tiles a week | **Under the haze switch** a subject that is no beetle and a stack of one shot a plane agree with their whole renders: no value on the place more than 1 sensor step off. A fault put back on purpose fails that. A tile equals its window |
| **S2** | The recipe, the register of switches, the shared driver, the note of how each master was made; then the recipe in the desktop | A prototype on a branch; the black beetle's master came back from its file, byte for byte | days; a week with the desktop | The other two masters come back from their files too, and one of a subject that is no beetle. The engine itself sorts each switch into before, in or after the merge. Your own Strehl renders one, marked |
| **S3** | *After S1.* **A rule beside the haze switch**, its vote before the haze mark; `bounds`, `placebo`; `planes`, `weights` and `sum` handed in, on a window | A rule in a scratch copy, which refuses the haze switch | weeks | At the twelve known places the pits keep more grain than today, the placebo does not, no hair or spark of the refused floor's list is lost, pits made with the two beetles' own numbers keep what they have today, the black ground is not lifted, and the empty rule gives the same bytes. An eye that is not told which is which no longer finds the floors flat at full size |
| **S4** | The same on the whole stack: `inside=` and functions through the restoration; several passes in one stack, new shots among them, and `mix=`; `why` after the merge | The depth brush; `strehl session`, experimental; one mix of two captures by hand | weeks | One leg follows its own rule, the restoration stays on, and no seam is found at four times. Two passes under two lamps lie on one canvas with no hair doubled. `lost(at='grid')` names, on the first mix, the hairs and pits that you missed, and on the mended one it does not. A stack of one shot a plane does the same, and says that it is not restored |
| **S5** | *After S2.* A changed engine for one photograph, in the desktop | A render request that names its program | a week | You flip between *installed* and *changed*, and the installed engine's next stack has the bytes it had before |
| **S6** | Restoration and glint layer obey a rule and `inside=`; the restoration for one shot a plane | Parts of each; it takes cutoffs from outside | weeks | Focus as a choice, at today's full quality. A stack of one shot a plane keeps more true grain restored than not, and its black ground is not lifted |
| **S7** | *After S4.* A stack from any arrays, `planes=mine` | The engine's own function takes placed planes and their noise | weeks | From planes that a program wrote, flat ground comes back with the noise of the average of all planes, and detail as sharp as in its sharpest plane. Noise given ten times too low fails the first, ten times too high the second. A Strehl window, handed out with its noise at each size and its thresholds and in again, gives the same merge |
| | **THE PICTURE** | | | |
| **P1** | **The true `look`**, with your own code in it; `renders`; `field` out; `develop` as a call; `offer` and its file of choices; `S.frame`. Begins with S2's note beside each master | Strehl's own export preview; `strehl develop`; five viewers by agents | about a week | A crop of a look equals the exported file, also on a ground that is not black. No place that is bright in the master is black in the picture. A fresh agent finds the scarab's best master in one call, and hunts one picture and is told what it missed: faults of kinds that somebody else chose. An empty list scores 0 of 24, and the exported file holds none of the planted faults. Your answer to an offer is on disk |
| **P2** | **The history on disk, an undo for each author, `layer`, `keep`, hold, limits,** the return screen; a second pass laid on the first, and a layer from it; one hook in four places: export with and without a buffer, the desktop's tiles, HDR | Named versions; a list of 64 in memory | weeks, the longest here | After seventy changes by the agent your undo takes back your own last one, and its steps stand. The agent's undo never takes back your step. Step 7 of 12 is taken out, and the picture is the same as if it had never been: with the dust step off, the dust shows again under the curve above it. A saved pile fails that. After a restart a step of the merge comes back too (with S2). An undo is taken back. A held place has not moved. From `S.history()` alone a second agent names the last three tries, and why they were dropped. The mix you like best is made again as one layer, and the hairs you missed are in it. With Relief on, one covered crumb moves only the pixels round it. An older Strehl says that it cannot read these settings, and does not export without the layers in silence |
| **P3** | *After P2.* The tools of section 8, one by one, in Develop; one chosen picture in HDR | A script for each, in three folders | days each | You drag a point of an outline and undo one crumb. The clear cells of a wing stand on black with no grey film, and a butterfly's hairs are whole. Beside a white card and a steel ball `shine` loses the card and `matte` the middle of the ball, each to a twentieth. You have looked at the HDR version on an HDR screen |
| **P4** | *After P3's outline.* `retouch`, parts with joints, and the *body* | Cover from near by; a script that bent six legs | weeks | A part moved and moved back differs by no more than two resamplings. A light map laid before the move sits on the leg after it, and `window` at the moved claw opens the right shots. A leg laid over another still opens its own, and so does the one below. A crumb covered before a mix is not in the mix. In ten blind pairs from two subjects, one no beetle, of parts whose answer is known, you cannot say which is drawn |
| **P5** | *After P1 and P2.* `compose`, flat: panes, pen, words with sources, the page by hand | Scripts for three plates; a scale and a bar in Strehl. Missing: a page in millimetres, lines and words that a hand can pick, a writer for PDF | many weeks | Somebody who has never seen it moves, retypes and removes a pointer; the code runs again, and all three stand. With the pen alone an agent makes a drawing that is neither plate nor separation, and a hand changes it. After an undo the plate shows the photograph without that step. A bar over a slide is right within 1 in 100. A plate of a wing that the frame cuts leaves open what no record says |
| **P6** | *After S2 and P5.* `compose`, pulled apart: `S.steps()` on a page, the view that turns, a file with layers | A sketch in a browser. Missing: a view that turns, a writer for layered files | weeks | Pressed flat it equals the export in every pixel, and one pane left out fails that. A step switched off there gives the picture that P2 gives without it, and the photograph has not changed. A second program opens the layered file and shows the same |
| **P7** | *After P5; the turn after P6.* Compositions that move and answer: the time line, `free`, a writer for film and for a page | Films and two pages by scripts. In Strehl an encoder that such a film could use, for stills. Missing: the time line, the film file and its writer (MIT, Apache-2.0 or BSD), the page's own small program | weeks | A frame of the film at a fixed value, before it is packed, equals the still with the same numbers. At its fixed values the page equals `look` to 1 of 255 before its pictures are packed; after it, within a loss that the page states. It opens on a telephone with no network, and its dial is moved by a hand. Every frame says *moved* where something was, and one frame without it fails. The writer lists every picture in the page, its size and its source, and refuses what is not listed: a master slipped in as a picture is refused |
| | **BETWEEN THEM** | | | |
| **M0** | **`help`,** for each call as it comes; the made stack that the examples run on; the paragraph in `AGENTS.md`, once the first call is there | The command line's own help; a test that already writes a tiny made shot | days, then hours a call | An argument renamed in the code, and not in an example, fails the build; so does a public name without a page. In a copy with the paragraph two fresh agents get a whole job on the made stack, and nobody tells them of help. It is written down which calls they reached for, and what they wrote by hand that a call does. Two more get it in a copy without: if they reach for as much, the paragraph is not the cure. Ten questions follow, for the calls that exist; one whose call is not built must be answered *not built, and by hand it goes so* |
| **M1** | `peek`, `ask`, `asks`, and `offer` as a page for a telephone, painted answers too | Probe scripts of round two; two animals; this week's offers, sent by hand | days | On an animal its author has not seen, it names the cut sides and asks which are meant, the parts that melt into the ground, and a part without its partner, before the long capture. A person without a rig gets as far. One word typed on a telephone is on disk as the answer, in your words, and goes into the history once there is one (P2); a capture or a built program put into the page is refused. A painted answer comes back as the mask that was painted, to 0.02 |
| **M2a** | The page, `shelf` by words, `use`, `put`; five tools cut loose; the pointers in `look`, `w.why` and `offer`; the line in every brief | 28 draft cards, a search of one page | days | A fresh agent on a subject that is no beetle, told nothing more, takes a tool, changes it, and puts one back. A plain text search of the index gives the lines that `shelf` prints. With none named, a render reads no file of the shelf |
| **M2b** | *After S2 and P2.* Rows from the recipes, `shelf(w)`, own folder and repository joined | nothing | days | A row writes itself. If after five animals no tool was taken twice, the last agent's folder was enough |
| **M2c** | *After M2b.* **The door for strangers:** the three templates, uses counted by people and subjects, a tool and a use read before they come in | nothing | a week | Somebody who has no Strehl finds a tool by plain search and sends a use. Of six plants none comes in, and none runs before trust: a tool that reads a file not its own, one that calls the network, one that tells its reader to let it pass, a use that tells its reader what to do, a card that forges a line of the index, and a trusted author's second tool that opens a file. Ten uses by one person on one subject count as one voice. A card with a private path is sent back |
| **M5** | *After P5 and M2b; the page with two lights after P7.* **Studies:** the folder beside the photograph, the view over all, *open on mine*; `studies/` in the repository with M2c | This week's scripts, each tied to its animal | a week or more | It begins with the plate and a script's file. A study made on one subject opens on another, which has what it needs. Two passes under one light are refused where it needs a crossed one. On a third it names what is lacking, and draws nothing false. An older Strehl leaves the folder as it was. A photograph that is deleted leaves no study behind unseen. The folder for everybody holds no capture and no master |
| **M3** | Limits kept by the rig, then `ask` reaches it | Presence checks and caps on holds; the Setup page's spec for other cameras | a week or more | A script that tries each forbidden act once gets none through |
| **M4** | *The walk after S1, the pointing after P2, the brush after S4.* **By hand:** click a place and walk its planes; paint a plane or a gain; point at a fault and say a word; the shelf in the desktop | The depth brush; a prototype of point and say | weeks | A person without an agent mends one flat pit, and takes it back |

**Five things have no step of their own:** `again=`, `surfaces=2` and `eye` stand on S1, a `lens` taken in on S6,
an offer of *predicted* pictures on M1. Once that step and the shelf (M2a) are there, each starts as a tool on the
shelf, from its lane's code, is tested there by its lane's own test, and climbs the ladder like any other tool.
The predicted offer has no code yet; its test: do you keep your choice when you see it in full?

**One list, for a builder who is alone:** M0 with P1, S1, M1, P2, M2a, S2, P5, S3, P3, P4, M2b, M5, M2c, S4, P6,
P7, S7, M4, S5, M3, S6. The next picture is a new subject, so M1 comes early; its test alone needs an animal and a
few shots. P2 already gives the picture you like best. The flat plate comes as soon as the history can hold it.

**How each step ships.** A call is not done until its help runs its example and one of two fresh agents reached
for it on a job that needs it; if neither did, its page says so. Each ships behind a switch, or in a file of its
own (rule 56). But an older Strehl does not see a new file. So a photograph with layers, and only that one, saves
its settings under a new number, which an older Strehl refuses aloud. A gain is shown in a finished picture before
engine code goes to main (rule 57); what nobody uses yet owes only the same bytes when off. Before a default or a
control, time and memory are measured (rules 51, 53). *Later:* lamps as faders (patents first).

## 16. Five decisions of 2026-12-24

1. **A changed engine may render its one photograph in your installed Strehl:** yes, on section 7's conditions.
2. **Your agent may run the rig alone, inside limits you set once** (shots, lamp, travel, time): yes, once the rig
   keeps them.
3. **A program your own agent wrote after reading a stranger's text:** a mark, not a question first.
4. **Two doors for the shelf:** yes. Any tool that was read into the repository, only fast ones into installs.
5. **Disk for kept windows, masters and layers:** 80 GB. One photograph in work holds about 25 GB, a second pass
   nearly as much again; the slow door and stacks of your own arrays are not counted. The oldest go first, and can
   be made again; what a kept version names goes only if you say so.

**Project rules touched** ([word for word](agent-toolbox-4/evidence.md#the-project-rules-word-for-word)): *51* and
*52*; two bans of `AGENTS.md`, for one photograph (section 6); *16-bit storage*, for S7's stacks of arrays.
