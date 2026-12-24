# Agent toolbox 4: the final design

**Status:** Proposal, the text to build from once the owner says yes. **Date:** 2026-12-24.
**Replaces:** toolbox 3, [Part one](2026-12-agent-toolbox-3.md) and
[Part two](2026-12-agent-toolbox-3-part-two.md). They stay as history.
**What exists:** hardly any of it as a tool, though the text speaks as if it were built. Section 3 says what works
tonight, section 15 what is being built. Labels: MEASURED, VERIFIED (read in code or record), DERIVED, ARGUED,
UNVERIFIED.

## 1. The whole thing on one page

> **Point at any place in the picture, and everything that made it lies open, from the shots to the last curve.
> Do to it whatever you can write. The picture says what was done, and its person can take back any step.**

**One beetle, from the pin to the picture.**

1. You pin it. The agent takes a few single shots and says: "The left claw is out of the frame, and there is a
   crumb on the shield. A nudge and a brush, and then I need nobody." You nudge and brush.
2. The stack is shot and merged. The agent looks at the plain picture first. That is the bar to beat.
3. One pit looks flat. It points there, and all the planes behind it open. Plane 114 shows fine grain; the merge
   lost it. It writes a rule for the pits, and tries it twenty times in a minute or two.
4. Now the picture. It writes forty lines of its own that hold the mirrors rose while they brighten. They go
   into Develop as one layer, with a switch, a strength and two handles.
5. It searches the shelf for "dust on a dark shell", and takes a tool that was made for another beetle.
6. It offers you three versions in one frame, the plain one beside them. You take the darkest, turn its strength
   down a little, and switch one step off.
7. The rule for the pits helped. It goes on the shelf, with this beetle's name on its card.

**One principle.** *What can be undone is never blocked. What cannot be undone is asked first, or done inside
limits set beforehand.* So the agent does not ask before it changes a picture, a merge or a line of Strehl's own
code for this photograph. Seven guards stand where undo ends (section 11). Nothing else is forbidden.

**Three stations of equal weight:** the *stage*, the *stack* and the *picture*. An agent is as free at each. A
fault goes back to where it was made: a soft claw to the stage, a flat pit to the stack, a dull mirror to the
curve. **Code is the floor:** everything is handed out as plain arrays and taken back at the same door, for an
agent that likes none of Strehl's calls.

## 2. What the best pictures needed

Three agents each developed one animal, with no toolbox. You chose these three.

![The black jewel beetle, the chosen deep version](../../experiments/agent-develop-2026-12-24/sternocera/third-master/b-deep-2400.jpg)

**The black jewel beetle, "B-deep".** *What you see:* black lacquer, two living mirrors. *What it needed:* the
depth of the [plain picture](../../experiments/agent-develop-2026-12-24/sternocera/third-master/bar-2400.jpg)
kept, and its burnt mirrors brought back. The agent had thought that lighter skin was the gain. You passed over
two lighter versions, and then the first deep one. *Toned; 0.66 % drawn, skin over dust.*

![The green scarab, the chosen version A2](../../experiments/agent-develop-2026-12-24/scarab/pictures/captured-light/scarab-A2-2400.jpg)

**The green scarab, "A2".** *What you see:* its captured light, all of it. *What it needed:* the right master,
one curve, ten crumbs covered. A lamp computed from its shape was passed over. So was the head lifted by hand,
which its agent called "the one to offer". *Toned, 0.14 % drawn.*

![The Cyphogastra, the chosen finished version](../../experiments/agent-develop-2026-12-24/cyphogastra/c-finished-2400.jpg)

**The Cyphogastra, "C finished".** *What you see:* two wing cases in equal light, rose that stays rose. *What it
needed:* a map that lays one half towards the other, a new rule for colour, 56 places cleaned. *Toned, 1.27 %
drawn.*

**What they teach** (lens C of this round; its figures are MEASURED on the records' pictures, its sorting is
DERIVED by hand).

- **Development decided what you chose. Capture and merge set how good it could get.** 24 faults are still in
  the three pictures. 8 were made on the stage, 7 by the merge, 7 by Develop; 2 nobody can place.
- **The largest gain at full size came from the merge**, by three switches. On a phone it hardly shows.
- **No rule of taste held.** The three sit at a median lightness of 7, 38 and 21. What an agent measures as a
  gain is a proposal, not a gain.
- **Seeing was the work:** 73 of about 140 calls in one session. Nobody needed the depth file.

**This is thin ground:** three shiny beetles on black, one lamp, one person's choice. A pale or hairy animal may
turn it round.

## 3. Begin here

*The page a fresh agent reads first.*

You have a stack: 100 to 200 focus planes of one animal, often four shots a plane. Strehl merges them, and you
make the picture with its person. **Change whatever you like, and do not ask first:** all of it is written down
and can be switched off. The seven guards are in section 11. A place is `x, y` in the upright, full-size master.
An array is `[y, x]`.

```python
from bench import *
S = stack('cyphogastra')
renders(S)                                       # every render there is, and what each was made from
look(S, at='whole')                              # the plain picture. First write down what it does well
w = window(S, at=(3966, 3953))                   # one place, all its planes
look([w.planes[114], fold(w)], at=w.at, stops=6) # did the shots show it, or did the merge lose it?
b = fold(w, haze='relative-contrast')            # try. Twenty tries are normal
look([fold(w), b], at=w.at)
shelf('flat pit with straight edges')            # has somebody met it?
fold(S, haze='relative-contrast')                # the whole stack, once you like it

def skin(p):                                     # your own lines, for one place and its margin
    return deeper(p.light, p.once('usual', median))  # one number from the whole animal
look([S, skin], at=[(3168, 6575), 'whole'])      # the same code at one place and on the whole
layer(S, skin, name='deeper skin')               # into Develop, with a switch
ask('a brush over the shield', buys='56 places need no cover')
offer([bar, skin_a, skin_b], ask='Which would you keep?')
```

**Which way?** The shots show it and the picture does not: `fold`. Both show it and you want it otherwise:
`layer`. Nobody photographed it: `ask` for a shot, or `draw` it. Nothing fits: write it. In Python over the
arrays, as a rule inside the merge, or in Strehl's own source.

**What has fooled others.**
- A sheet of small pictures hides differences. Make variants at least 5 codes of 255 apart.
- Every dust finder so far also took hairs, pits or an eye. Look at the mask before you use it.
- Light evened too far kills the form. An agent evened 868 pits; its number rose, and the sparkle died.
- An old file looks like a new one: read the line under every look. A judge must not choose what it judges.

**When you hand over:** two or three versions in one frame, the plain one among them, three hard places at full
size, what is drawn, and what you would shoot again.

### What to type tonight

Checked against main on 2026-12-24. `D` is `experiments/agent-develop-2026-12-24`, `K` is
`experiments/agent-toolbox-3/eye-and-hand/agents/no-kit`.

| For | Tonight |
| --- | --- |
| `field(S, 'master')` | `tifffile.memmap('master.tiff', mode='r')`: rows, columns, 3 colours; 32-bit float, light in proportion. It lies on its side: `np.rot90(m)` stands the rig's pictures up. Values over 1 and under 0 are real |
| `field(S, 'depth')` | `<photo>.depth.tif`, two pages, one cell for 16 x 16 px, if the stack ran with `STREHL_DEPTH_MAP=on`. Rubbish off the animal and along the legs |
| `develop(S, ...)` | `strehl develop master.tiff --recipe D/cyphogastra/bar-recipe.json --seed-ground-key --out d.tiff`. It never writes over an older file |
| `look` at finished files | `python D/cyphogastra/code/see.py out.png crop 400 1 3168,6575 a.tiff b.tiff c.tiff`. Any number of files, a row a place; `whole 1200` for whole pictures. 8 or 16 bit, not the float master |
| `look` at a master | Copy `K/look.py` to a new folder, save the master there as `master.npy`; `python look.py out.png x y w h stops` |
| `fold(S, ...)` | `strehl stack <folder> --srgb --out photo.tiff --linear-master master.tiff`, with switches in the environment and a placement map of your own (`STREHL_WARPMAP`), under the PC's shared lock. Four-shot stacks need [the settings the desktop adds](agent-toolbox-4/evidence.md#the-desktops-own-settings) |
| `layer` | Write your light as a new float TIFF whose description line is copied from the master. Strehl opens it, and every slider works (VERIFIED, `strehl-edit/src/image.rs`). Use strips of a few rows; large ones were refused once |

| `window` | Not on main. A working prototype is on the branch `impl/tb3-window`, in `scripts/bench/` |
| The other calls | Nothing. Ask in a sentence with a picture, keep a text file, read the last agent's folder, save under new names |

## 4. The words

**Sixteen calls are the core.** Everything else is a tool on the shelf. [All arguments and
states](agent-toolbox-4/words.md).

| | Call | What it does |
| --- | --- | --- |
| **See** | `look` | Shows places or the whole, any number of sides, and never lies about which pixels they are |
| | `renders` | Every render of a stack, with what it was made from |
| | `window` | Opens one place: its shots, its planes, and why it looks as it does |
| **Take and give** | `field` | Hands any array out, and takes it back in at the same step |
| **Change the merge** | `fold` | Merges a place or the whole again: switches, your arrays, your rule, your engine |
| **Change the picture** | `develop` | Strehl's own Develop, as a call |
| | `layer` | Puts your array or your code into Develop as one step |
| | `draw` | Lays in what no shot shows, and marks it |
| **The stage** | `peek` | A few single shots, read before the long capture |
| | `ask` | A request to a hand or to the rig |
| **Keep** | `keep`, `undo`, `offer` | Names a version; takes steps back; puts versions before the person and keeps the answer |
| **Share** | `shelf`, `use`, `put` | Finds a tool; loads it; puts one there |

**One meaning for each noun.** A *shot* is one exposure, a *plane* one focus position, a *stack* all planes of
one capture. A *photograph* is a stack and everything done with it. The *master* is the finished merge, in
linear light; a *picture* is developed. A *step* is one thing done between shots and picture. A *rule* is your
few lines inside the merge, a *layer* your step in the picture, a *switch* a setting of the engine. A *tool* is
any of these with a card. The *recipe* lists a photograph's steps; the *history* says how the list came about.
An *author* is a person or an agent.

### One address

**A place is `x, y` in pixels of the master, stood upright, before any crop, turn or scaling.** One agent
converted places by hand, and typed an outline 250 px off.

- **Always the master's.** A cropped or smaller picture carries its frame with it, so a look at *it* takes the
  same address, and `S.where(picture, u, v)` turns a point of the finished file into one.
- **Which way is up?** Nothing on main can say (VERIFIED). So the recipe holds one line, `turn = 1`, a quarter
  to the left. Strehl guesses it once, the first look says "upright: guessed", and one word mends it for ever.
  The engine itself does the turning: before a render only it knows the picture's size.
- **A new placement of the planes moves addresses a little.** The recipe names the placement that its addresses
  belong to, and carries them over.

## 5. See

```python
look([bar, mine, deep], at=[(3168, 6575), 'whole'], zoom=(1, 4), stops=5)
look(skin, at=(3168, 6575))            # your own function, run at this place only, at full size
look(new, beside=old)                  # what moved: how many pixels, and the twelve worst places
look(mine, at='whole', size=1200)      # as large as it will be seen
```

- **`look` takes any number of sides**, in one frame, at one scale, under one lift. `stops=5` lifts dark skin
  until it can be judged. `as_='height'` or `'false colour'` shows an array that is no picture. `over=mask` lays
  a mask on.
- **Your own code runs at a place exactly as it will on the whole.** All three agents wrote that first.
- **Each look names its kind.** *True*: the pixels of the export. *Quick*: from a small copy. *Merge*: from a
  window, before the glint layer, the restoration and the tone. Under it stand each side's name, age and recipe,
  and "nothing changed here" when nothing did.
- **Cost:** Strehl makes a true picture at screen size in 0.3 to 0.6 s (MEASURED, busy PC), with no door for
  agents yet.

**`renders` comes before the first look.** One agent developed a whole picture from a master whose glints were
soft, because nothing in its folder said that a layer had been off. [This
sheet](../../experiments/agent-develop-2026-12-24/scarab/pictures/renders-3x.png) settled it at one glance. So
`renders(S)` lists every render of the stack with its switches, and shows the same three bright places from all
of them, side by side. Where nobody knows, it says **MADE HOW: UNKNOWN**.

**`window` opens a place.**

```python
w = window(S, at=(3966, 3953), size=800)
w.shots; w.planes; w.noise             # the untouched sensor points; each plane laid in its place; its noise
w.why(3970, 3936)                      # in words, step by step, from the shots to your last layer
```

> *What `why` might say:* The two finest sizes of detail come from planes 9 and 160. The sharp plane here is
> 114. Their sum fell below every plane, so the last clamp wrote the darkest plane's value: a flat fill.
> Restoration: nothing. Your layer "deeper skin": 0.4 stops down.

That fault is real. It was found this week, on two beetles, only by opening the merge at one place
(`qf-pitfloor`; MEASURED, not reviewed). At 12 places of 12 the planes held the grain that the pictures lack.

- **It works as a prototype.** On the black beetle, one place of 800 px was merged again in 2.1 s on the card
  and 5.5 s on the processor, against about 50 s for a whole render. On the place itself it lay 0.03 sensor
  steps from the whole render. Card and processor differed in 0 of 11.7 million values (MEASURED by its author,
  one animal, busy PC).
- **Cost:** the first window of a place needs one whole render, and about 3.7 GB of disk. "Which plane won"
  needs a second pass on the processor under the haze rule.
- **Missing:** what Strehl did *after* the merge. The words above are the goal.

**Where to look?** The eye first. `hunt`, a tool on the shelf, is weak: it found 60 of 60 strong planted faults
and 8 of 60 fainter ones (MEASURED).

## 6. Every step is open both ways

**Whatever Strehl hands out it takes back at the same door, and goes on from there.** `field(S, name)` hands
out. `field(S, name, mine)` hands in, as a step of the photograph. `fold` takes the same names for a try.

| Name | What it is | You could hand back |
| --- | --- | --- |
| `shots` | the sensor's own numbers | a shot with its dust taken out |
| `placement` | how each plane is laid on the others | plane 57 moved by half a pixel; a bend for a swaying antenna |
| `planes`, `noise` | each plane, laid in its place | planes relit, cleaned, mixed from two lamps, or with a hair planted to test the merge |
| `weights`, `winner` | how much each plane counts, at each size of detail | any measure of focus, in any language |
| `sum` | the merge before its last clamp | your own clamp for the pits |
| `merged` | the merge before glint layer and restoration | a merge of your own |
| `master` | the finished merge | anything |
| `outline`, `depth` | where the animal is, how high it stands | an outline with soft hairs, whose points can be moved |
| `picture` | after the last curve | a finished picture from any program |

```python
fold(w, planes=dusted(w.planes))                 # one place, planes of my own
fold(w, weights=my_focus(w))                     # my own judge of sharpness
field(S, 'sum', my_floor(field(S, 'sum')))       # my last step in place of Strehl's; the rest goes on
```

**The slow door is always there.** `field(S, 'planes')` gives the planes of the whole picture, one after
another, each laid in its place. So any merge that anybody can think of can be written. How slow it is, nobody
has measured; a rule inside the merge is the same made fast.

```python
top = 0
for p in field(S, 'planes'):                     # 131 planes of 723 MB pass by; none is kept
    top = numpy.maximum(top, p.light)            # the brightest light that any plane saw here
field(S, 'merged', top)                          # glint layer, restoration and Develop go on from it
```

**Two things to know.** A plane made six times brighter has six times the noise, so hand its noise back too, or
Strehl uses the old figure and says so. And each step trusts the one before: an array put in the middle can give
halos. The door makes a wish possible, not good. *Today* (VERIFIED) a placement file and a master go out and
come in, and a depth file goes out. The rest is to build.

## 7. Change the merge

```python
fold(w, haze='relative-contrast', strikes='reject')   # this photograph's recipe, plus two switches
fold(w, without='clamp')                              # one step left out
fold(w, planes=range(40, 91))                         # these planes only
fold(w, [r1, r2, r3])                                 # many tries, one sheet
fold(S, rule='legs.wgsl', inside=legs)                # your rule, in one part of the animal
fold(S, recipe='green-scarab')                        # begin from another animal's merge
```

`fold` merges a window again in seconds, the whole stack in about 50 s. A named switch adds to the photograph's
own recipe; `recipe=` replaces it. If a try needs more than a window can give, such as another placement or the
glint layer, `fold` says so and names the cost of a whole render.

**A rule** is a few lines of your own that run inside the merge, on the card, on every plane as it passes:

```wgsl
fn vote(h: Here, w: f32, detail: f32) -> f32 {        // how much this plane counts at this place
    return w * step(abs(f32(h.plane) - field(DEPTH, 0u, 0u, h.x, h.y)), 4.0);
}                                                     // on the legs, only planes near the true depth
```

`vote` weighs a plane, `give` changes its light before it is mixed, `share` says who fills in where nothing is
sharp. In a scratch copy of the engine such rules ran on whole stacks. One made [focus a
choice](agent-toolbox-3/gallery/focus-chosen.jpg): the eyes sharp, the wing cases melting.

**The first thing to mend: a rule and the haze rule exclude each other today** (VERIFIED). The best masters of
all three beetles carry the haze rule, so the strongest way into the merge is shut for exactly the best
pictures. After that, the restoration and the glint layer must obey a rule's votes too.

**A part of the animal.** `inside=` means what it says. The place is merged twice, as it is and as you wish,
from separate sums, and the difference is laid in with a soft edge before the restoration. (A weight of nothing
is not enough: such a plane still moved one place in 35, MEASURED.) Any switch may carry `inside`. *Today* the
depth brush does a first form of this, and turns the restoration off for the whole picture (VERIFIED).
*Untried:* a mended place taken through the restoration.

### An engine of one's own

An agent may change **any line of Strehl** for one photograph.

```python
fold(w, engine='build/strehl.exe')               # on the window you have
fold(S, engine='build/strehl.exe', why='pits keep their sharp plane')
```

It copies the source, changes it, and builds it beside the installed one. **You see** one sentence, "merged by a
changed Strehl, 43 lines: pits keep their sharp plane", and a switch, *installed* or *changed*, side by side.
**To undo it** you choose *installed*. The last master is kept, so that is a swap.

- **What the recipe keeps:** the commit it began from, the change as text, and the built program itself, by its
  fingerprint. The text alone is not enough: of 15 engine patches of this round 7 no longer fitted main one to
  six days later (MEASURED).
- **What it needs:** the desktop can already be *started* with another engine (`--engine`, VERIFIED in
  `main.rs`). Missing are the choice for one photograph, the mark, and a check that the two programs fit.
- **Cost and limit:** a build of minutes (ARGUED), some disk, one render. It reaches the merge and the
  restoration. For Develop, use a layer.

## 8. Change the picture

**`layer` puts your work into Develop.** It takes an array or a function.

```python
def pure(p):                                     # a metal keeps its hue as it gets brighter
    level, shapes, grain = parts(p.light)
    return join(hold(level, purest(p.light)), shapes, grain)

layer(S, pure, name='pure colour', at='light', inside=mirrors, handles={'ceiling': 0.8}, margin=90)
```

- **You see** a row in Develop: a name, a switch, a strength, its mask, its handles, and who made it. Your own
  sliders go on working.
- **`at='light'`** stands before Strehl's curve, so it also reaches an HDR screen. **`at='picture'`** stands
  after it. *Later* it can stand at any step: agents also needed one after the curve and before the grain.
- **`p` is the place being made:** `p.light`, a small copy of the whole as `p.whole`, any field, and
  `p.once(name, ...)`, which measures one number over the whole animal, once, and writes it down. Otherwise one
  dust dot moves half the picture: with Relief on, one did (MEASURED, 49.8 and 66.9 % of all pixels).
- **Opening a photograph runs no code.** The layer's pixels are kept. Its code runs when a handle or something
  below it moves.

**`develop` is Strehl's own Develop, as a call.** `develop(S, 'bar.json')` makes the picture to beat. `fit=mine`
moves the sliders as near to a picture as they come and shows what is left over.

### What Develop lacks, and the pictures needed

Each was born as an agent's few lines. Each goes on the shelf now, and into Develop when it has served.

| Tool | What you would do with it | Tried on |
| --- | --- | --- |
| `parts` | Take light apart into level, shapes and grain, edges kept, and put it together again | two beetles |
| `pure` | Metal keeps its hue as it brightens: rose stays rose, not plaster | the Cyphogastra |
| `roll-off` | Highlights end softly, with no single channel at its end | all three, three ways |
| `outline` | The animal's edge with soft hairs, as a file whose points you can drag, black legs included | all three; the worst trouble of two |
| `dust-list` | A row a place: position, size, direction. Matched in light *and* hue. Any row undone alone. "Leave this one" is a row too | all three; 10 to 56 places |
| `light-map` | Paint or compute where it shall be lighter; one half laid towards the other | the Cyphogastra |
| `mend` | Change the smooth light under a fault and keep the detail | the black beetle |
| `compare-parts` | How a picture you like differs from mine, part by part, in one sentence | the black beetle |

### Draw

You are "not totally against generative output, when done tastefully, especially at the Develop stage, marked as
such".

```python
draw(S, claw, by=twin(right_claw))               # the animal's own other claw, mirrored
draw(S, crumb)                                   # skin from near by: every covered crumb is drawn too
draw(S, claw, by=model('any image model', 'a front claw like its twin'), grain=S)
```

- **It lands as a layer with its mask.** One key shows in amber what was drawn; one switch takes it off. Outside
  the mask not a bit changes. The mark names its maker: near by, a twin, a hand, or a model by name.
- **Where to take it from, best first:** another plane; a new shot, while the animal stands; its other side;
  another stack; skin from near by; a model for the *form* with the animal's own grain on it; a model for all of
  it. All are allowed.
- **An online model sees the crop**, so that leaves the house and asks. A model on this PC does not.
- **Tasteful** means that it takes the blur, grain and light of its place, and no eye stops there (ARGUED).
- **The fair first trial is the Cyphogastra's front claw**, which was out of focus. It has a whole twin, and a
  true shot could judge the drawing. Nobody has done it. The one outside model that was tried, on another
  subject, drew some other dragonfly's wing (one prompt).

## 9. The stage

8 of the 24 faults were made before the first long capture, and no program can mend them.

```python
p = peek('new beetle')                           # a few single shots through the depth, at three exposures
p.edges; p.ends; p.light; p.clipped              # what nears the frame; first and last plane; stops; burnt
look(p.picture, stops=3)                         # and the dust, while a brush can still take it
ask('a white card at its right side', shows=p.at(right_wing),
    buys='relief on the right wing case, which no map can add',
    test='one plane, with and without', costs='a minute of your hand',
    instead='I even the light, and the relief stays flat')
```

**It has worked by hand.** Three shots showed the black beetle far too dark. The polariser was turned by about
ten degrees, and its middle tones went from 62 to 317 electrons (MEASURED).

**A request says** what it buys, what it costs, and what the agent does if the answer is no. Cheap things come
first.

**`asks(S)` is the short list of what a shot could still mend.** Every `ask` goes on it, and it is shown when
the next session is planned and before the pin moves. By hand this failed: an agent wrote that a claw was out of
focus, the animal still stood there, and the next session's plan did not mention it (VERIFIED).

**Captured light before computed light.** Two captures on the same planes, one with glare and one without, are
two fields that the agent mixes by place. No lamp has to be guessed. Such a pair is being captured; that it
helps is UNVERIFIED.

**The rig** answers an `ask` at once, inside limits that you set once and the rig keeps. Today an agent can
start a capture through the desktop with no such limit (VERIFIED). So the limits are built first, and until then
a long capture waits for you.

## 10. Yours to take back

You wrote: "the check is that everything is revisible by the human". This is that check.

**What is wrong today** (VERIFIED, `edit-workspace.rs` and `app-agent.rs`). Undo is one list of 64 steps, in
memory, for you and the agent together. After 64 changes by the agent none of yours can be undone, and its undo can
take back *your* step. Close the window, and the list is gone. Only versions that somebody named are kept.

**One history a photograph, on disk, never cut.** Every step is a line, whoever made it, at whichever station.
Strehl writes it: author, time, what changed, and what stood there before. Tries are written too, without their
pixels, so the next agent sees what was tried and refused.

```python
undo(S)                                          # my own last step. Yours is untouched
undo(S, step=7)                                  # that one, and keep the rest
undo(S, author='agent', since='deep')            # all it did since the version called "deep"
keep(S, 'deep', why='the mirrors stay clean')    # a name for the state as it is now
```

- **Every step has its own switch.** Switch off step 7 of 12, and the later ones run again on what is left.
- **Every file a step names is kept by its fingerprint:** each mask, rule, list of places, tool and built
  engine. A changed mask is a new file. So an undo gives the same picture back, and not only the same text.
- **Each author has an undo.** Yours never takes back the agent's step, nor its undo yours.
- **The agent may work in your Develop while you do.** Where both touch one thing yours wins, and the agent's
  step waits, switched off. A handle you set is yours: if new code cannot keep it, it says so and shows both.
  Point and say "it went wrong here", and Strehl names the step.

**What it costs.** To take a layer or a drawn place back costs nothing. A merge or a changed engine costs
nothing while its last master is kept (0.7 GB), and then one render. New shots join a stack and replace none.

**When you come back after a night.**

1. One line: "Since you last looked: one new merge, five layers, 0.8 % drawn, one request for you."
2. The picture as you left it and as it is now, on one key. *As I left it* is one press.
3. The three places that moved most, at full size.
4. The steps as sentences, by station, changed code too, each with its switch. What was drawn shows in amber.

**The recipe** is one text file beside the photograph, never in the capture folder. It is the list of its steps,
and Strehl writes it. `run(S)` makes the picture again from it.

```toml
[stack]      files = "bfb0..."   placement = "f176..."   turn = 1
[merge]      haze = "relative-contrast"   strikes = "reject"
[merge.why.haze]  gain = "grain beside the seam, x 3168 y 6575"   price = "one dark notch in a glint"
[[layer]]    name = "pure colour"   tool = "pure"   hash = "91c2..."   handles = { ceiling = 0.8 }
[[draw]]     what = "crumb"   at = [2862, 1285]   hangs_on = "master"
[made]       master = "278b..."   picture = "..."   drawn = "1.27 %"
[owed]       haze = "not cleared: no processor check with short exposures"
```

**On a new master** the recipe runs again in the old frame. Hands that hang on the *master* are listed as small
pairs to look at; those that hang on the *animal* stay. Two agents did this by hand: one judgement was needed on
one animal, one number on the other (VERIFIED). Each cure is first tried switched off, since the fault may be
gone. A version can also have two parents: "your head on the agent's body" is one layer with a mask.

### The same for you, without an agent

Whatever an agent can do to a picture, you can do by hand: open a place, walk through its planes, paint which
plane or a gain, switch a step, take a tool from the shelf. *Today* Develop has much of its half, and the merge
has only the depth brush. A click that opens a place's planes is the first thing it gets.

## 11. Marks and guards

**A picture may be anything. It says what it is, in one line, with shares, and the line blocks nothing.**

> *toned; 1.27 % drawn, from near by; haze rule not cleared; own code, up to 1.8 stops from the master*

| Mark on | Words |
| --- | --- |
| **light** | *captured*; *chosen* among captured planes; *toned*; *mixed* from several places (sharpening, restoration); *moved* here from elsewhere or from another stack, which is named; *added*, computed and thrown by no lamp; *drawn*. *Cut to black* is counted by itself |
| **a step** | *not timed*; *not cleared*, a check is owed; *changed engine*; *by* whose tool; *one of twenty tried*; *written after reading* a stranger's text |

- **Your agent's own code reads *not declared*,** until it says what it did. It never reads *drawn* by itself:
  that would have stamped all three chosen pictures 100 % drawn and hidden the true 0.14 %.
- **Two things mark themselves:** `draw`, and light from another stack. No machine can tell toned from drawn by
  looking: a rule that tried was wrong three times of three (MEASURED). Marks help an honest worker.
- **A mark stops nothing.** All three chosen pictures carry *not cleared*. Your word finishes a picture.

**Seven guards.** The first five may ask somebody. The last two are simply how the tools are made.

| Guard | What cannot be undone | What you see |
| --- | --- | --- |
| **1. The shots** | A deleted or compacted capture | One question, with the list. Shots are read, never written |
| **2. The house** | Something published, sent, or shown to an online model | The exact pixels and words, *Send* or *No* |
| **3. The rig** | Shutter wear, a lamp or a plug, a moved animal | Limits you set once; outside them, a question |
| **4. Everybody's Strehl** | A default, a control, code on main | The project's own checks, then one yes |
| **5. A stranger's code** | What it could do to your PC | "Trust the author", once for each author |
| **6. What a person made** | A version, a saved Develop, a published file, the installed program | Nothing: new work gets a new name |
| **7. The PC** | A full disk, a frozen card, another program pushed out of memory | Nothing, or "needs 144 GB, there are 90". A new rule is timed on a small window before it runs on a stack |

**Where Strehl cannot do a sum, it gives the reason and names the nearest thing that runs.** There is no other
*no*.

**Undo protects the picture. It does not protect the PC.** If your own agent has read a stranger's text, that
text may have talked it into a harmful program. You wrote that its work "shouldn't require reprompting of
trust", so the design marks such a program and does not ask. A stranger's text is handed over in a field called
`foreign`, as a claim and never as an instruction. That lowers the risk and does not remove it. You decide
(section 16).

## 12. The shelf

Between one photograph's own steps and Strehl's engine there is a middle: a tool made for one animal that may
serve another. It lies in the repository, is loaded only when named, and is found by a search on this PC.

```python
shelf()                                          # one page: a line a tool
shelf('mirrors turn pale like plaster')          # nearest first, and what is unsure
shelf(w)                                         # try every tool that can run here: one sheet
t = use('pure')                                  # loaded now; its name and hash go into the recipe
t = use('pure', mine=True)                       # a copy to change; it knows where it came from
put(t, 'metal that turns pale when it gets bright')
```

**A tool is a folder with one file that runs and one card.** It can be Python over arrays, a rule for the merge,
compiled code, a recipe's lines, a patch for the engine, or a page that describes a look. The author writes one
sentence in a photographer's words, and what makes it fail. **Strehl writes the rest by running it:** on which
animals it was carried over, changed or taken out, what it costs, on which engine it last ran. [A whole card,
and the first stock](agent-toolbox-4/tool-card.md).

```
shelf('dark holes in the brightest scales')      nearest three of 28. None is certain.
flake-rank   refused for everybody. Green scarab: three bright places from 65..88 % to 97..109 % of the light.
             Harm: dragonfly, 19 of 23 brightest places too dark. CANNOT RUN HERE: patch for an older engine.
glint-ring   mixed. Square glints, eight stacks. The same places, another fault.   try: a whole render
pure         new. For pale mirrors, not for holes.                                 try: 0.2 s
```

*Its states:* **new** (only the animal it was made for), **carried** (another animal too), **mixed** (helped
some, harmed others, all named), **refused for everybody** (kept for those it helps), **stale** (its small test
comes out differently now), **gone up** (the engine has it). No score, no votes. A tool that failed somewhere
stays, and says where.

**Why the shared scripts lay unused, and what is different.** `scripts/` has 47. The two that a new agent is
told about were used by about twenty lanes each; 40 were named by nobody (MEASURED). Agents do reuse: they copy
the last agent's folder, because it worked yesterday and may be changed. So taking a tool must be easier than
that, and changing it is allowed.

1. **It is named where work begins:** in `AGENTS.md`, in every brief, in section 3 of this text.
2. **The instruments point to it.** When a measure reads low, its answer ends with one line of the shelf.
3. **It opens full.** 28 draft cards exist, all from work of this month. Among the first tools are the lanes'
   small instruments: the counter of square glints, the finder of hot sites, `referee` (how much captured grain
   is left), `plant` (would I have seen it, if it were there?) and `hunt`.

**How well does the search work?** Tried once, by the author of the cards: for 21 complaints that had a fitting
card, it stood among the first three 16 times; by tool names alone, 5 times (MEASURED). It cannot say "nothing
fits", so it says *nearest*. The surest search is to try.

**Where it lives.** `shelf/` in the repository, and a second folder of your own beside your library, read first.
`put` goes to your own folder and asks nobody. When a tool has helped, your agent speaks once: *"The colour rule
has helped on three beetles, and made the weevil dull. Shall it go to the shelf that everybody has? These 90
lines and four crops."* A no is kept.

**Whose tool is it?** Your own agent's: never asked. The repository's: trusted, because somebody of the project
read its code for harm at the door. Anybody else's: "Trust the author", once, by signature. Until then you see
the pixels it came with, and nothing runs. A signature says who, never good.

### The one ladder

| Rung | Where it acts | What it needs | Who says yes |
| --- | --- | --- | --- |
| **1. A hand** | One place: a crumb, an outline, a stroke | Nothing. The history has it | nobody |
| **2. A line in the recipe** | One photograph: a switch, a rule, a layer, a changed engine | Nothing | nobody |
| **3. A tool on the shelf** | Any photograph that names it | A card. *New* is an honest card | nobody at home; you, before it goes to others |
| **4. A switch in the engine**, off | Whoever names it | Its gain shown in a finished picture; off gives the same bytes; card and processor agree; a review | the project |
| **5. A default**, or a control in Develop | Everybody | Many animals, one of them unseen; time and memory (rules 51, 53) | you, once |
| **Down again** | From 4 or 5 back to the shelf | Its harms, on its card, before the code leaves main | the project |

**The recipes do the counting.** When the same line stands in a third animal's recipe, the agent says so. The
three best masters of this round carry the same three switches: a candidate for a default, and not three local
minima. Not everything should climb: the shelf is a home.

**Where it sticks** (a provisional count): of 246 switches 46 are defaults, 15 owe their timings and 7 a check.
Nothing waits only for a yes.

## 13. Speed

**Nothing is on the merge's path unless it is asked for.** No tool named: the same bytes, no file read. Beyond
that, speed is a line on the card. [All figures and their sources](agent-toolbox-4/evidence.md).

| Form | Runs | Measured so far, busy PC | May promise |
| --- | --- | --- | --- |
| A switch, a recipe line | in the engine | its own | the switch's cost |
| A rule | inside the merge, on the card | ready in 0.13 s; about half a second more on a render, one pair | nearly the engine's speed |
| Compiled code, such as Rust | beside the engine | built in 0.2 s; 0.2 ms for a million places | nearly the engine's, on the processor |
| Python over arrays | beside the engine | one whole grade 42 s, later 13 s | quick at a place, slow on the whole |
| A changed engine | in place of the engine | nothing | the engine's speed, the shortest life |

- **At home slow is welcome.** Shared tools shall be "at or nearly on par with the engine's standards". So a
  tool that makes pixels needs a fast form before it goes to other people. One that only looks may stay slow.
- **Decided by you on 2026-12-24:** a recipe may use a switch that nobody has timed, for its own photograph
  only. The desktop shows that a recipe is at work, and its measured cost, or *not timed* until the first run
  has measured it. It is never a default and never a control. Rule 51 goes on binding every default and every
  control. This design treats a tool that nobody has timed in the same way.

## 14. What does not work, and what nobody knows

**Results, not plans.** On three of six animals today's Develop was as good as an agent's program, or better.
Fine relief computed from the depth is wrong on a shiny shell. What lies under a fibre is invented. No finder
tells dirt from animal by itself. The plane that holds a hair also holds the blurred shell behind it. The
darkest planes against glare, and a small network taught by one stack, failed.

**The judges can be fooled.** `referee` gives a mere copy of one plane full marks, likes sharpening, and does
not see what was added. A figure for the light *on* a thing missed that its surroundings had been lifted.

**Not known.**
1. Whether each animal needs its own *merge*. That it needs its own *development* is well shown; for the merge
   there is one refused rule.
2. Whether a better rule wins the pit floors back, and whether an array put in the middle survives the
   restoration.
3. Whether an agent uses this page. One fresh agent used none of the last round's 24 words. So a fresh one gets
   section 3 and a new animal before the calls are frozen. What it never reaches for leaves the core.
4. Whether these three tastes hold for a fourth animal. An agent reads the earlier choices, then offers a set
   that could prove them wrong.
5. Whether HDR versions are good. No agent can see one, and none has been judged on an HDR screen.

**Left out on purpose:** scores, juries, quotas ([what became of the earlier
rounds](agent-toolbox-4/carried-over.md)). **Of sixty wishes** that one lens wrote to break the design none is
refused, and [each has its way](agent-toolbox-4/wishes.md).

## 15. Build order

**Two tracks run side by side from the first day**, because what comes before Develop weighs as much as Develop.
The stage and the shelf stand between them. Sizes are guesses (ARGUED). Off gives today's bytes.

| | Step | There already | Size | It is done when |
| --- | --- | --- | --- | --- |
| | **THE STACK** | | | |
| **S1** | `window`, and `fold` on it; `w.why` for the merge | A working prototype, one animal | days, and a review | A second and a third animal, one with short exposures, agree with their whole renders; a fault put back on purpose is caught by its worst value |
| **S2** | The recipe, the register of switches, the shared driver; then `--recipe` in the desktop | The register stands; three recipes are written. Still to do: the engine itself sorts each switch into before, in or after the merge | days; a week with the desktop | The scarab's last master comes back from its file, every pixel. Your own Strehl renders it, marked |
| **S3** | **A rule beside the haze rule**; `planes`, `weights` and `sum` handed in, on a window | A rule in a scratch copy, which refuses the haze rule | weeks | A rule written for the pits runs on the best recipe of the Cyphogastra, and the pits are shown before and after |
| **S4** | The same on the whole stack: `inside=` through the restoration, the slow door, `why` after the merge | A repair that switches the restoration off | weeks | One leg follows its own rule, the restoration stays on, and no seam is found at four times |
| **S5** | A changed engine for one photograph, in the desktop | `--engine` at start | a week | You flip between *installed* and *changed* |
| **S6** | Restoration and glint layer obey a rule; one-shot stacks; a window filled without a whole render | Parts of each | weeks | Focus as a choice, at today's full quality |
| | **THE PICTURE** | | | |
| **P1** | **The true `look`**, with your own code in it; `renders`; `field` out; `develop` as a call | Strehl's own export preview; `strehl develop`; five viewers by agents | about a week | A crop of a look equals the exported file. A fresh agent finds the scarab's best master in one call |
| **P2** | **The history on disk, an undo for each author, `layer`, `keep`,** the return screen | Named versions; a list of 64 in memory | weeks, the longest here | You take one step out of twelve back, after a restart, and the picture is the same as if it had never been |
| **P3** | The tools of section 8, one by one, in Develop | A script for each, in three folders | days each | You drag a point of an outline and undo one crumb |
| **P4** | `draw`, the claw first | Cover from near by; a mirrored antenna | days | You look at a claw, drawn, and say yes or no |
| | **BETWEEN THEM** | | | |
| **M1** | `peek`, `ask`, `asks` | Probe scripts of round two; two animals | days | On an animal its author has not seen, it names the cut sides before the long capture |
| **M2** | The shelf, opened full | 28 draft cards, a search of one page | days to a week | A fresh agent on a new animal takes a tool, changes it, and its row writes itself. If after five animals no tool was taken twice, the last agent's folder was enough |
| **M3** | Limits kept by the rig, then `ask` reaches it | Presence checks and caps on holds | a week or more | A script that tries each forbidden act once gets none through |

**What needs nothing from anybody:** S1, S2, P1, P2, M1 and M2. After your yes a fresh agent can begin each the
next day. S3 stands on S1, P3 and P4 on P2, S5 on S2 and question 1, M3 on question 2.

**One list, for a builder who is alone:** P1, S1, P2, M1, S2, M2, S3, P3, S4, P4, S5, M3, S6. The window comes
straight after the look, since it nearly exists and three faults of the merge were found this week only by
opening it at one place.

**Later:** several pictures from one pass; lamps as faders (patents first); a door for strangers.

**How each step ships.** Behind a switch, or in a file of its own that an older Strehl ignores (rule 56). A gain
is shown in a finished picture before engine code goes to main (rule 57). Time and memory are measured before
anything is on for everybody (rules 51, 53), and smoothness for every change to Develop.

## 16. Five questions for you

1. **May an engine that your agent changed render that one photograph in your installed Strehl**, marked, on the
   terms you gave the recipe? *I recommend yes.*
2. **May your agent run the rig alone, inside limits you set once** (how many shots, which lamp, how far the
   lens, until when), once the rig itself keeps them? *Yes.*
3. **A program your own agent wrote after reading a stranger's text: a mark, or a question first?** Undo cannot
   mend what a program does to the PC. *A mark, by your third note; a question if you prefer it.*
4. **May a drawn part of the animal, such as a claw that no plane shows, stand in any version**, marked in the
   file and in the line you publish with it, or only in one that you call artistic? *Any version.*
5. **How much disk may kept windows and masters take?** The oldest go first, and can be made again from the
   shots. What a kept version names, such as a changed engine, is never thrown away unasked. *60 GB.*

**Read from your notes, and not asked:** your agent may work in your own Develop once each of you has an undo;
an unfinished tool may go on your own shelf; a debt never stops a picture; an image model may be used, marked.

**Two of the project's rules are touched.** *Rule 51* counts the desktop as shipping; question 1 widens the
exception you made for recipes. *Rule 52* ties a cache to the program that filled it, so each build of a changed
engine would throw every window away. One sentence to add: "a changed engine may fold a window that another
engine filled, for a look; the look says so, and a finished picture is always a whole render." The ban on taking
the single sharpest plane as a merge binds the engine, not a photograph.

## 17. Where it comes from

Four lens notes, three replays by the agents who made the pictures, the first builders' findings, three earlier
rounds and their reviews: [all with links](agent-toolbox-4/evidence.md#sources). The code was opened for the
claims about it that this design leans on; the same page says what was found and what was not checked. Nothing
was rendered, built or timed for this text.
