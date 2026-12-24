# Agent toolbox 4: the final design

**Status:** Proposal of 2026-12-24, reviewed six times, then tried on real work by five agents, and revised. The
text to build from after the owner's yes.
**Replaces** toolbox 3, [Part one](2026-12-agent-toolbox-3.md) and [Part two](2026-12-agent-toolbox-3-part-two.md).
**What exists: none of the calls below is on main.** Two prototypes lie on branches and join main only after the
owner's yes: `window` with its `fold`, and the recipe. The text speaks as if all were built. Nothing was rendered
or timed for it. Labels: MEASURED, VERIFIED (read in code or record), DERIVED, ARGUED, UNVERIFIED. [Sources,
figures, and what was checked](agent-toolbox-4/evidence.md).

## 1. The whole thing on one page

> **Point at any place in the picture, and everything that made it lies open, from the shots to the last curve. Do
> to it whatever you can write. The picture says what was done, and its person can take back any step.**

**One beetle, from the pin to the picture.**

1. You pin it. The agent takes a few single shots and says: "The left claw is out of the frame, one black foot has
   no light on its edge, and there is a crumb on the shield. A nudge, a white card and a brush, and then I need
   nobody." You do all three.
2. The stack is shot and merged. The agent looks at the plain picture first. That is what it has to beat.
3. One pit looks flat. It walks through all the planes at that place, and plane 114 shows grain. It takes the
   merge's last step out, and a map shows that this step wrote the flat fill. It writes a rule for the pits. (All
   this happened this week, by hand; the rule has run in a replay, and not yet in the engine.)
4. Now the picture. It writes a few lines that keep the mirrors rose while they brighten. They go into Develop as
   one layer, with a switch, a strength and a handle.
5. It searches the shelf for "a crumb or a fibre on the shell", and takes a tool that was made for another beetle.
6. It offers you the plain picture and three versions, in one frame. You take the darkest and turn its strength
   down.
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
as plain arrays and taken back at the same door. No tool ever returns less than the array: a call that shows
something also hands back the arrays it showed.

## 2. What the best pictures needed

Three agents each developed one animal, with no toolbox. You chose these three.

![The black jewel beetle, the chosen deep version](../../experiments/agent-develop-2026-12-24/sternocera/third-master/b-deep-2400.jpg)

**The black jewel beetle, "B-deep".** *What you see:* black lacquer, two living mirrors. *What it needed:* the
depth of the [plain picture](../../experiments/agent-develop-2026-12-24/sternocera/third-master/bar-2400.jpg)
kept, and its burnt mirrors brought back. You passed over two lighter versions, and then the first deep one.
*Toned; 0.66 % drawn, skin over dust.*

![The green scarab, the chosen version A2](../../experiments/agent-develop-2026-12-24/scarab/pictures/captured-light/scarab-A2-2400.jpg)

**The green scarab, "A2".** *What you see:* its captured light, all of it. *What it needed:* the right master, one
curve, ten crumbs covered. A lamp computed from its shape was passed over, and a head lifted by hand. *Toned, 0.14
% drawn.*

![The Cyphogastra, the chosen finished version](../../experiments/agent-develop-2026-12-24/cyphogastra/c-finished-2400.jpg)

**The Cyphogastra, "C finished".** *What you see:* two wing cases in equal light, rose that stays rose. *What it
needed:* a map that lays one half towards the other, new treatment of colour, 56 places cleaned. *Toned, 1.27 %
drawn.* Since then you put a **mix** above it: this capture and one under crossed light, mixed by place in plain
Python. You saw what it lost, hairs and pits that the crossed capture holds, and an agent brought them back.

**What they teach** (figures MEASURED on the records' pictures, faults sorted by hand).

- **Development decided what you chose. Capture and merge set how good it could get.** 24 faults are still in the
  three pictures. 8 were made on the stage, 7 by the merge, 7 by Develop; 2 nobody can place.
- **The largest gain at full size came from the merge**, by three switches that are still off. On a phone it
  hardly shows.
- **No rule of taste held.** The three sit at a median lightness of 7, 38 and 21. What an agent measures as a gain
  is a proposal, not a gain. They share one thing: a pure black ground.
- **Seeing was the work:** 73 of about 140 calls in one session. None of the three used the depth file.

**This is thin ground:** three shiny beetles on black, one lamp, one person's choice. So two agents took this text
alone and developed what is no beetle. **Two dragonfly wings:** the largest gain came from `renders`. But the
ground shines through glass, and two wings cross at one pixel. **A butterfly:** a layer *over* Strehl's picture
beat two rewrites of it. An outline cut its hairs, and its "dust" was its own scales. What broke is mended below.

## 3. Begin here

*The page a fresh agent reads first. In this section "you" is the agent; elsewhere it is the animal's owner.*

You have a stack: 100 to 200 focus planes of one subject, often four shots a plane. It may be a whole animal, a
part of one, or two things that lie over each other. Strehl merges them, and you make the picture with its person.
**Change whatever you like, and do not ask first:** all of it is written down and can be switched off. The seven
guards are in section 11. A place is `x, y` in the upright, full-size master. Every array is upright too, so `a[y,
x]` is that place. Planes count from 0.

*None of these calls is on main yet. [What to type tonight](agent-toolbox-4/tonight.md) has a way for each.*

```python
from bench import *                              # all calls of section 4
import numpy; from scipy.ndimage import median_filter

S = stack('cyphogastra')                         # stacks() lists them all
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
a = fold(w)                                      # the merge as it is, here without the haze switch
b = fold(w, without='clamp')                     # its last step out: the floor of the pit falls to black
look([w.planes[114], a, b, a.written_by], at=pit, stops=6)    # how much did the lower clamp write? 94 %
def leading(winner):                             # which plane does the fifth size of detail lean to, for 32 x 32 px?
    return median_filter(winner[4][::32, ::32], 3).repeat(32, 0).repeat(32, 1)
h = fold(w, haze='relative-contrast')            # under this switch it leans to plane 112; without it to 139, far off
pits = dict(haze='relative-contrast', rule='pits.wgsl', near=leading(h.winner))      # a rule of your own: section 7
c = fold(w, **pits)
d = fold(w, **pits, placebo=24)                  # a control: 24 planes off must fail
look([a, h, c, d], at=pit, stops=6)
fold(S, haze='relative-contrast', why='the right planes lead')             # the whole stack: a step, one render
fold(S, rule='pits.wgsl', near=leading(field(S, 'winner')), why='the pits keep their grain')         # one more
layer(S, use('ground'), name='black ground')     # from the shelf. This person likes the ground exactly black
keep(S, 'base')                                  # every version grows from here

def skin(p):                                     # your own code: one place, with its margin
    usual = p.once('usual', numpy.median)        # one number, measured once over the whole animal
    return p.light * numpy.clip(p.light / usual, 0.25, 1) ** 0.5     # dark skin deeper, bright light kept
look([plain, skin], at=[(3168, 6575), 'whole'])  # the same code at one place and on the whole
layer(S, skin, name='deeper skin')               # into Develop, with a switch
keep(S, 'deep')                                  # a name for this version; undo(S) takes your last step back

T = stack('cyphogastra', version='base')         # begin again from a kept version
layer(T, use('light-map'), name='even halves')   # it asks for two points on the seam first
keep(T, 'even')
offer(S, ['plain', 'deep', 'even'], ask='Which would you keep?')           # one frame for all of them
develop(S, version='deep', out='deep.tiff')      # a file: 8 or 16 bits, or HDR
ask('a brush over the whole animal', buys='56 places need no cover')
put(skin, 'a dark shell that should look deeper')                          # on your shelf, for the next animal
```

**Which way?** The shots show it and the master does not: `fold`. Both show it and you want it otherwise: `layer`.
No shot shows it: `ask` for one, or `draw` it. Look at the shots before you say so. Nothing fits: write it, in
Python over the arrays, as a rule inside the merge, or in Strehl's own source.

**What has fooled others.**
- A sheet of small pictures hides differences.
- Every dust finder so far also took hairs, pits or an eye, and a crumb may be the animal's own loose scale. Look
  at the mask, and ask once: tidy, or as it is?
- Pure violet can have a brightness below zero. Code that divides by it makes black holes.
- Light evened too far kills the form. An agent evened 868 pits; its number rose, and the sparkle died.
- "It is soft" is not "the merge lost it". `lost` answers in a minute, before you search for a cause.
- An old file looks like a new one: read the line under every look. A judge must not choose what it judges.

**When you hand over:** the plain picture, the one its person already made, and two or three versions beside it,
in one frame, each also as a file; three hard places at full size; what is drawn; what you would shoot again. What
you wrote and would write again for another animal goes on the shelf. One sentence is enough.

## 4. The words

**Eighteen calls are the core.** Everything else is a tool on the shelf. [All arguments and
states](agent-toolbox-4/words.md). `S.switches` prints every switch that `fold` takes, by where it acts and how
far it is proven; `S.steps` every step that `without=` can take out; `S.history()` who did what and why, what was
tried and refused, what was asked and answered. A second agent begins there.

| | Call | What it does |
| --- | --- | --- |
| **See** | `look` | Shows places or the whole, any number of sides, and never lies about which pixels they are |
| | `renders` | Every render of a stack, with what it was made from |
| | `lost` | One place in the sharpest shots and in the master, side by side: is it in both, in neither, in one, or did it move? |
| | `window` | Opens one place: its shots, its planes, and why it looks as it does |
| **Take and give** | `field` | Hands any array out, and takes it back in at the same step |
| **Change the merge** | `fold` | Merges again. On a window it is a try. On `S` it is a step of the photograph |
| **Change the picture** | `develop` | Strehl's own Develop, as a call; also writes the file |
| | `layer` | Puts your array or your code into Develop as one step |
| | `draw` | Covers, completes or moves a part, and marks how |
| | `compose` | Lays pictures, steps, words and drawings on panes: a plate, a separation, anything |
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
row in Develop's Layers tab. A *pane* is one sheet of a composition, with one thing on it. A *tool* is any of
these with a card. The *recipe* lists a photograph's steps; the *history* says how the list came about. An
*author*: a person or an agent.

**Six words of the engine.** The *clamp*: no place may end darker than its darkest plane or brighter than its
brightest. The *haze switch*: blurred light from other planes no longer veils dark skin. *Strikes*: lone bright
dots in one shot. The *glint layer*: the brightest sparkles, laid in after the merge. The *restoration*: the
lens's own blur, taken back after that. *Cleared*: checked on the graphics card and the processor.

**A mask says where.** It is an array from 0 to 1, or a list of points round a part. Give the part a name and it
stays: `claw = field(S, 'claw', [(5860, 5440), (6110, 5440), (6110, 5740), (5860, 5740)])` closes the points and
gives them a soft edge. A brush in Develop makes the same thing. Look at it first: `look(S, over=claw)`. A hole in
a mask is a statement: each one found and each one closed is listed. Without an outline the subject is the whole
frame.

**A part is a mask with joints:** `foot = field(S, 'left front foot', points, joints=[(1247, 1884), (1108, 1889),
(950, 1854)])`. The joints let it be turned, straightened, or lent to its other side; in Develop they are points
that you drag. One list of parts serves everything that hangs on the animal: labels, looks, measurements and pose.

### One address

**A place is `x, y` in pixels of the master, stood upright, before any crop, turn or scaling.** One agent
converted places by hand, and typed an outline 250 px off.

- **Always the master's.** A smaller picture carries its frame with it, so a look at *it* takes the same address.
  `S.where(picture, u, v)` turns a point of a finished file into one. A place outside is refused.
- **Which way is up?** Develop's Plate tool keeps the turn once somebody has clicked the head. Without that the
  first look says "upright: guessed". A place is kept in the file's own frame and only shown upright, so a later
  turn moves no mask and no step. A wing or a coin has no up; any will do.
- **Which of two surfaces?** Where wings cross, `(x, y, 86)` names the plane, and `planes=range(60, 90)` does so
  for a mask. `lost` lists every depth at which the place is sharp.
- **How large is it?** `S.scale` is micrometres a pixel, *measured* on a slide or *typed*. Strehl keeps one for
  each subject today and burns a bar into an export (VERIFIED); these stacks carry none.
- **"It is sharp in this frame."** `S.plane('file name')` gives the number of its plane, `S.files(86)` that
  plane's shots. A new placement of the planes moves addresses a little; the recipe carries them over.

## 5. See

```python
look([plain, 'deep', 'even'], at=[(3168, 6575), 'whole'], zoom=(1, 4), stops=5)
look(skin, at=(3168, 6575))            # your own function, run at this place only, at full size
look(S, beside='plain')                # what moved: how many pixels, and the twelve worst places
```

- **`look` takes any number of sides**, in one frame, at one scale, under one lift. `stops=5` lifts dark skin
  until it can be judged. `as_='height'` shows an array that is no picture. `over=mask` lays a mask on.
- **Under each side stand** its name, its age, what made it, its colour ratios, or "nothing changed here".
- **Your own code runs at a place exactly as it will on the whole.**
- **Each look names its kind.** *True*: the pixels of the export. *Quick*: from a small copy. *Merge*: from a
  window, before the glint layer, the restoration and the tone.
- **`at='grid'` is the default of every tool that judges.** Five places picked by hand agreed with their picker.

**`renders` comes before the first look.** One agent developed a whole picture from a master with soft glints,
since nothing said that a layer had been off. [This
sheet](../../experiments/agent-develop-2026-12-24/scarab/pictures/renders-3x.png) settled it at one glance. It
shows the same three bright places from every render, with its switches, or **MADE HOW: UNKNOWN**.

**`lost` comes before any search for a cause.** The Cyphogastra's claw shows in the master as a few broken dots.
Three readers took that for a fault of focus or of the merge, and more planes were held ready. Then somebody laid
the sharpest shot beside the master:

![One claw: the sharpest shot, the master, the plain picture, the finished one](../../experiments/agent-toolbox-4/claw-same.png)

In fine detail they agree at 0.65, and a blurred shot of the same claw at 0.14 (MEASURED). The claw is in focus
and black. Under crossed light its hook stands there whole and sharp: it lacked light, not planes. **Five
answers:** *in both* sends you to the stage or the curve, *in the shots only* to the merge, *in neither* to a new
shot. *In the master only*: the merge made it, so take another render or `fold`. *It moved*: near shots differ, as
a thread that swung on a wing did; take one plane by `draw`, or cover it. **`lost(S, at='grid')`** names the
places where a shot, or one pass of several, shows more than the picture does. That is the check for a mix.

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
- **It works as a prototype.** On the black beetle a place of 800 px was merged again in 2.1 s, against 108 s and
  more for that stack's whole renders on the same busy PC. There and on the green scarab no value on the place was
  more than 0.2 sensor steps off (MEASURED by its author). *Untried:* a subject that is no beetle, one shot a
  plane, and a comparison with a whole render under the haze switch. *Missing:* `shots`, `why`, `written_by`, and
  all that happens after the merge.
- **Cost:** the first window of a place needs one whole render and about 4 GB of disk. Keep it and use it again.

## 6. Every step is open both ways

**Whatever Strehl hands out it takes back at the same door, and goes on from there.** `field(S, name)` hands out.
`field(S, name, mine)` hands in, as a step of the photograph. `fold` takes the same names for a try.

| Name | What it is | An agent could hand back | Out | In |
| --- | --- | --- | --- | --- |
| `shots` | the sensor's own numbers | a shot with its dust taken out; a folder of new shots | S1 | S4 |
| `placement` | how each plane is laid on the others | plane 57 moved by half a pixel; another capture laid on this one | today | today |
| `planes`, `noise` | each plane, laid in its place | planes relit, cleaned, or with a hair planted to test the merge | S1 | S3, whole S4 |
| `weights`, `winner` | how much each plane counts, at each size of detail | any measure of focus, in any language | S1 | S3, whole S4 |
| `sum` | the merge before its last clamp | a clamp of its own | S3 | S3, whole S4 |
| `merged` | the merge before glint layer and restoration | a merge of its own | S1 | S4 |
| `glints`, `restored` | those two steps, each by itself | stronger in one mirror, none in the eyes | S6 | S6 |
| `master` | the finished merge | anything | today | today |
| `outline`, `depth` | where the animal is, how high it stands | an outline with soft hairs, whose points can be moved | P3, today | P3 |
| `picture` | after the last curve | a finished picture from any program | today | today |

*Today* means a file, read or written by hand (VERIFIED). The other words are steps of section 15.

**The slow door comes with the window (S1).** `field(S, 'planes')` gives the planes of the whole picture, tile
after tile, each laid in its place. So any merge can be written, the single sharpest plane too ([six
lines](agent-toolbox-4/words.md#a-merge-of-ones-own)).

`AGENTS.md` forbids holding all placed planes at once, and a merge by the single sharpest plane. Both bans bind
the engine that everybody gets, and not a photograph. This door needs about 56 GB of disk for 131 planes
(DERIVED); how slow it is, nobody has measured. Until S4 such a merge goes back in as a `master`, without glint
layer and restoration. For one place, `fold(w, planes=mine)` does the same in seconds.

**What a door costs, honestly.** Anything handed in before `master` costs one whole render, because the glint
layer needs sums that are made while the planes pass. **An array at `sum` or `merged` breaks the restoration.** It
learns from two half-merges, of the odd and the even planes, how much of the detail is real (VERIFIED). So with an
array it is left out, and the look says so. A *function* Strehl runs three times, on all planes and on each half.
That is the cure on paper; nobody has tried it.

## 7. Change the merge

```python
fold(w, haze='relative-contrast')                     # this photograph's recipe, plus one engine switch
fold(w, without='clamp')                              # one step left out
fold(w, [r1, r2, r3])                                 # many tries, one sheet; a try is a dict of such words
fold(S, planes=range(40, 91), inside=left_eye)        # these planes only, in one part of the animal
fold(S, recipe='green-scarab')                        # begin from another animal's merge
```

A window answers in seconds, a whole stack in one to two minutes. An engine switch adds to the photograph's own
recipe; `recipe=` replaces it. What acts before the merge needs a new window, and what acts after it a whole
render.

**A rule** is a few lines run inside the merge, on the graphics card, on every plane as it passes. For the pits:

```wgsl
fn bounds(h: Here) -> vec2f {                    // may this plane set the lowest, the highest value here?
    let off = abs(f32(h.plane) - field(NEAR, h));     // NEAR is the array `near` that the call handed in
    return vec2f(step(off, 4.0), 1.0);           // only planes near the leading one may set the floor
}
```

`h` is the place: its plane, `x`, `y`, and size of detail. `field(NAME, h)` reads an array there. A rule may have
four functions, each optional: `give` changes a plane's light before it is mixed; `vote` says how much a plane
counts; `share` says who fills in where nothing is sharp; `bounds` says which planes may set the lowest and the
highest value. **`placebo=24`** runs the same rule, but tells it that every plane is the one 24 further on: if
that helps as much, the rule was not the cause.

In a replay outside the engine it raised the grain kept in three pits from 0.47, 0.44 and 0.54 to 0.64, 0.66 and
0.71, with an array read from the fold under the haze switch; 24 planes off it left 0.08 at most (MEASURED by its
lane, not reviewed). **It is not fit for everybody:** in a made pit under a bright rim the leading plane was the
rim's, and grain kept fell from 0.47 to 0.06. The other three ran on whole stacks in a scratch copy of the engine
([focus as a choice](agent-toolbox-3/gallery/focus-chosen.jpg)).

**The first thing to mend: your rule and the engine's haze switch exclude each other today** (VERIFIED). All three
best masters carry that switch, so the strongest way into the merge is shut for exactly the best pictures. The
haze switch measures each plane against the sharpest one. So a plane that your rule silences must be silent
*before* that mark is set, or it still pushes the allowed ones down (DERIVED).

**A part of the animal.** With `inside=` the place is merged twice, as it is and as you wish, from separate sums.
The difference is laid in with a soft edge before the restoration, in the whole and in both halves. A `vote` of
nothing is weaker: that plane still takes part in the broad light and in the clamp. *Today* the depth brush does a
first form of this. It refuses a master made with the haze switch, and the mended area loses the restoration
(VERIFIED). *Untried:* a mended place taken through the restoration.

### An engine of one's own

```python
fold(w, engine='build/strehl.exe')               # on the window you have: a look. On S: a step
```

An agent may change **any line of Strehl** for one photograph. It copies the source, changes it, and builds it
beside the installed one. **You see** one sentence, "merged by a changed Strehl, 43 lines: pits keep their sharp
plane", and a switch, *installed* or *changed*, side by side. **To undo it** you choose *installed*: a swap.

- **Three conditions.** It has a cache folder of its own, since today's placement maps and lens fits are shared,
  not keyed on the program, and would reach your other pictures (VERIFIED). It renders only a photograph whose
  recipe names it. The built program never leaves your house, because of the decoder's licence; its text may.
- **What the recipe keeps:** the commit it began from, the change as text, and the built program by its
  fingerprint. The text alone is not enough: 7 of 15 patches no longer fitted main within six days (MEASURED).
- **On a window that another engine filled** a change of placement, decoding or noise does not show.
- **Cost:** about 5 minutes a build, 8 for the first, 18 GB while you work (MEASURED, busy PC), and one render. A
  changed merge gives a new master; a changed Develop gives its picture, and that comes in as a layer.

## 8. Change the picture

**`layer` puts your work into Develop.** It takes an array, a function or a tool. *Advice:* begin over Strehl's
picture (`after='curve'`), and go under the curve only for what the curve has lost.

```python
parts = use('parts')                             # from the shelf: level, shapes and grain, edges kept
mirrors = field(S, 'mirrors', [(2300, 5200), (3150, 5120), (3150, 6950), (2500, 7000)])
def calm(p, ceiling):                            # mirrors keep their relief and stop burning
    level, shapes, grain = parts(p.light)
    return parts.join(numpy.minimum(level, ceiling), shapes, grain)
layer(S, calm, name='calm mirrors', before='curve', inside=mirrors, handles={'ceiling': 0.8}, margin=90)
```

- **You see** a row in Develop: a name, a switch, a strength, its mask, its handles, and who made it. Each handle
  comes into the function as an argument. Your own sliders go on working.
- **`before='curve'`** also reaches an HDR screen. **`after='curve'`** gets `p.picture` in place of `p.light`.
  *Later* other steps can be named: agents also needed a layer after the curve and before the grain.
- **`p.once(name, f)`** measures a number once, over the light of the whole subject, and writes it down. Strehl's
  own Relief lacks this, and one covered crumb moved half the picture (MEASURED). It gets the same cure.
- **Opening a photograph runs no code.** The layer's pixels are kept, about 0.7 GB for a whole picture. When a
  slider below it moves, its last change is laid over, marked *quick*, and the code runs when your hand rests. For
  that the desktop needs a Python of its own, which it lacks today (VERIFIED).

### What Develop lacks, and the pictures needed

Each was born as an agent's few lines. It goes on the shelf now, and into Develop when it has served.

| Tool | What you would do with it | Tried on |
| --- | --- | --- |
| `ground` | The ground you name: black, as shot, a colour, a picture. First its own light comes off *everywhere*, as a smooth field, also where it shines through a wing. Then an outline cuts the rest, or on hair a soft floor. Never by darkness on glass | all three, three programs; a wing, a butterfly |
| `parts` | Take light apart into level, shapes and grain, edges kept, and put it together again | two beetles |
| `pure` | Metal keeps its hue as it brightens: rose stays rose, not plaster. On a butterfly's scales it takes the shine away | the Cyphogastra |
| `roll-off` | Highlights end softly, with no single channel at its end | all three, three ways |
| `outline` | The subject's edge, as a file whose points you can drag, black legs included. It says how much of the ground each place hides: a shell all, a hair some, a pane of glass little | all three; the worst trouble of two |
| `dust-list` | A row a place, matched in light *and* hue. Any row undone alone. "Leave this one" is a row too | all three; 10 to 56 places |
| `light-map` | Paint or compute where it shall be lighter; one half laid towards the other | the Cyphogastra |
| `mend` | Change the smooth light under a fault and keep the detail | the black beetle |
| `compare-parts` | How a picture you like differs from mine, part by part, in one sentence | the black beetle |

### Draw

You are "not totally against generative output, when done tastefully, especially at the Develop stage, marked as
such". So a drawn part may stand in any version, and says so.

```python
draw(S, crumb)                                   # crumb: a mask. Skin from near by; along=line gives it a direction
draw(S, foot, by=twin(right_foot))               # its other side, mirrored, laid joint on joint
draw(S, leg, by=leg, joints=new)                 # the leg itself in another pose: moved, not drawn
draw(S, end, by=model('any image model', 'the end of a jewel beetle'), grain=S)
```

- **It lands as a layer with its mask.** One key shows in amber what was drawn and in blue what was moved; one
  switch takes it off. It takes the blur and the grain of its place, and outside the mask not a bit changes. You
  are always offered the picture without it.
- **It can move pixels.** `joints=` says where each joint shall lie. Bones turn and keep their length. What
  belongs to the part goes with it: its masks, its depth, its labels, a held place. An address is traced back
  through the move, so `look`, `lost` and `window` still reach the shots that made the claw.
- **Where to take it from, best first:** another plane (then it is *chosen*, and not drawn at all); a new shot,
  while the subject stands; the part itself, turned; its other side; a sister part; another stack; skin from near
  by; a model for the *form* with the animal's own grain on it; a model for all of it. All are allowed. An online
  model sees the crop, so it asks. A cover adds or removes no vein, joint or hair.

![The beetle as captured; one foot completed and six legs in one pose; what was moved and drawn; the false way](../../experiments/agent-toolbox-4/synthetic/whole.jpg)

**It was tried, with plain arrays, at full size.** The Cyphogastra's left front foot is torn off, and no record
had said so. It was completed from the right one, and all six legs were brought into one pose: 0.8 % drawn, 15 %
moved (MEASURED). *Even the pose, never the pattern:* on the right one half is laid over the other, and the eye
finds it at once. On a middle foot whose answer is known, size and grain came out right. The pose did not: 30
degrees off. So a drawn part keeps its joints as handles, and its pose is called a guess. **An eye judges it that
is not told which is which:** `offer(S, pairs, blind=True)`, some pairs holding two captured feet. No likeness
number can: the best drawn foot scored 0.26, and the true one moved by 30 px 0.24. [Thirty touch-ups, joints and
good taste](agent-toolbox-4/parts.md).

### Compose

> **A composition is a list of panes. On each lies one thing: a picture, a step, words, lines, or whatever your
> agent's code draws. Each has a place on the page and a place in depth.**

| | |
| --- | --- |
| ![A labelled plate](../../experiments/agent-toolbox-4/compose/plate.jpg) | ![A layered separation](../../experiments/agent-toolbox-4/compose/separation.jpg) |
| **Pressed flat, a plate:** hairline pointers, names, a size legend, details at the side | **Pulled apart, a separation:** the merge, its switches, each step, the words |

```python
c = compose(S, 'plate', page=(418, 356))         # mm. The same name again opens the same page
c.pane('beetle', 'deep', box=(44, 24, 226, 295))           # a kept version; or a step, a plane, an array, another stack
c.pane('suture', 'suture', on='beetle', at=(3215, 7350), source='seen')          # words on a place: a pointer
c.pane('lit', my_drawing, on='beetle')           # your own code, with a pen: outline, highlight, arrow, heat map
c.pane('suture', None)                           # away; undo(c) brings it back
d = compose(S, 'how it was made', S.panes(show='did')); d.apart, d.turn = 1, 52            # a separation, seen from the side
```

You wrote that both are examples, and that the agent should be "able to do just about anything in this category".
So the floor is a free pen (`line`, `area`, `words`, `picture`, and `behind`, the light under the pane), and
plates are tools on the shelf: `pointers`, `legend`, `detail`, `section`, `spotlight`, `key`. Ten drawings that
are neither took a few lines each. [All of it, with rules of taste](agent-toolbox-4/compositions.md).

- **By hand:** drag a pane or either end of a pointer, type in any word, switch, reorder, add, take away; turn the
  pile with the mouse; one key presses it flat. **What your hand has moved stays put when the code runs again.**
- **`S.panes()`** are the photograph's own steps, from the merge to the last layer, each with its pixels and its
  mask. Laid flat they are the picture again: tried on the Cyphogastra, 0 pixels off (MEASURED). A separation is
  as fine as the steps, so give each its own.
- **It is alive.** In a pile saved as pictures the dust was switched off, and no dust came back: the curve above
  already held the clean skin (MEASURED). So Strehl runs the steps above a change again (section 10).
- **`layer`, `draw`, pane:** a layer changes the photograph, `draw` makes a layer that covers or moves, and a pane
  lies *over* the photograph or beside it and changes no pixel of it.
- **Every word carries its source:** from a *record*, which is named; *seen* by the agent, unchecked; *given* by a
  person; or *open*, which prints in its own colour until you fill it. Both agents of the trials did this unasked,
  and one found two wrong names only by looking at the page. A size legend needs `S.scale`; without it the bar
  counts pixels.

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

Every call here has two ways. With a rig it fires; without one it prints a short list of shots and reads the
folder you drop. Three shots by hand once showed a beetle far too dark, and its middle tones went from 62 to 317
electrons (MEASURED).

**`asks(S)` is the short list of what a shot could still mend.** It is shown before the pin moves. **A row first
says what the shots show there**, so `lost` comes before `ask`. The claw taught it: more planes would have been
shot for nothing, and it wants light on its edge.

**Several captures of one subject are one stack.** `stack(['harsh', 'crossed'])` holds two passes; `S.passes`
lists them, and a place is in the joined master. They can be several lamps, exposures, repeats or tiles. The mix
you chose was made this way, by hand. *Strehl has a first form:* `strehl session`, with the modes `layers` (a
master for each lamp on one shared canvas), `hdr`, `repeat` and `mosaic`. It is experimental, in no default build,
refuses the haze switch, and none of its files speaks of four-shot planes (VERIFIED). **A mix must not lose a
detail that one of its passes shows:** `lost(S, at='grid')` lists where it does.

**The rig** answers an `ask` at once, inside limits that you set once and the rig keeps. Today there is no such
limit (VERIFIED). So it is built first, and until then a long capture waits for you. New shots join a stack as a
named set, `field(S, 'shots', folder, name='second try')`, and replace none.

## 10. Yours to take back

You wrote: "the check is that everything is revisible by the human". This is that check.

**What is wrong today** (VERIFIED, `edit-workspace.rs` and `app-agent.rs`). Undo is one list of 64 steps, in
memory, for you and the agent together. After 64 changes by the agent none of yours can be undone, and its undo
can take back *your* step. Close the window, and the list is gone. Only versions that somebody named are kept.

**One history a photograph, on disk, never cut.** Every step is a line, whoever made it, at whichever station, a
merge or a changed engine too. Strehl writes it: author, time, what changed, and what stood there before. Tries
are written without their pixels, so the next agent sees in `S.history()` what was tried and refused, and why.

```python
undo(S)                                          # my own last step. Yours is untouched
undo(S, step=7)                                  # that one, and keep the rest
undo(S, author='agent', since='deep')            # all it did since the version called "deep"
keep(S, hold=left_eye)                           # a mask: no later step touches this place until you let go
```

- **Every step has its own switch**, and keeps its number for life. The history can give the picture after any
  step. The newest goes at once. An older one makes the steps above it run again: seconds to a minute for layers,
  one render for a merge whose last master is gone.
- **Each author has an undo.** Yours never takes back the agent's step, nor its undo yours; two agents have two
  names. An undo can be undone.
- **Every file a step names is frozen as a copy when it is called**, and kept by that copy's fingerprint: each
  mask, rule, tool and built engine. So an undo gives the same picture back.
- **The agent may work in your Develop while you do.** Where both touch one thing yours wins, and the agent's step
  waits, switched off. A handle you set is yours. Point at a fault, and Strehl names the step.

**When you come back after a night,** you see:

1. One line: "Since you last looked: one new merge, five layers, 0.8 % drawn, one request for you."
2. The picture as you left it and as it is now, on one key, and the three places that moved most.
3. The steps as sentences, by station, changed code too, each with its switch. What was drawn shows in amber.

**The recipe** is one text file beside the photograph, never in the capture folder. `run(S)` makes the picture
again.

```toml
[stack]   files = "22b1..."   placement = "f176..."   turn = 1
[engine]  from = "42ced7a0f"   change = "43 lines, a1c4..."   built = "be80..."
[[step]]  n = 2  kind = "engine switch"  haze = "relative-contrast"  gain = "grain at x 3168 y 6575"  price = "not cleared"
[[step]]  n = 7  kind = "draw"  what = "crumb"  hangs_on = "master"
[made]    master = "278b..."   drawn = "1.27 %"
```

**On a new master** the recipe runs again in the old frame. Hands that hang on the *master* are listed as small
pairs to look at; those that hang on the *animal* stay. Each cure is first tried switched off, since the fault may
be gone. A version can also have two parents: "your head on the agent's body" is one layer with a mask.

**The same for you, without an agent.** You can do by hand what an agent can: click a place and walk through its
planes, paint *this plane here* or a gain, switch a step, take a tool from the shelf. *Today* the merge has only
the depth brush for you. This is a build step of its own, M4.

## 11. Marks and guards

**A picture may be anything. It says what it is, in one line, with shares, and the line blocks nothing.**

> *toned; 1.27 % drawn, from near by; haze not cleared; own code, up to 1.8 stops from the master*

| Mark on | Words |
| --- | --- |
| **light** | *captured*; *chosen* among captured planes; *toned*; *mixed* from several places, or from two captures, which are named; *moved*, the same captured part in another place or pose, or a part of another stack, which is named; *added*, computed and thrown by no lamp; *drawn*, shown where it was not captured, also when its own other side lent it. A moved or drawn step says what stood there: dirt, damage, nothing, or the animal. *Cut to black* is counted by itself |
| **a step** | *not timed*; *not cleared*; *changed engine*; *by* whose tool; *one of twenty tried*; *written after reading* a stranger's text |

- **Your agent's own code reads *not declared*,** until it says what it did. It never reads *drawn* by itself:
  that would have stamped all three chosen pictures 100 % drawn and hidden the true 0.14 %.
- **Two things mark themselves:** `draw`, and light from another stack. For the rest marks help an honest worker.
- **A mark stops nothing.** All three chosen pictures carry *not cleared*. Your word finishes a picture.
- **A limit stops what you say.** `keep(S, only='toned')` allows work up to toning and sharpening, and nothing
  moved, added or drawn, for a photograph, a place or all. The agent may still try; what it offers and exports has
  every step beyond the limit off, and only you lift it. An undeclared step counts as beyond. So one recipe serves
  a taxonomist and a wall.
- **What lies over the photograph is not drawn into it.** It is listed as *over it*, and one key takes it off. But
  a plate says in words when a reader could take a false fact from it: "left front foot completed from the right;
  legs set in one pose".

**Seven guards: a stop where undo ends.** The first five may ask; the last two are how the tools are made.

| Guard | What cannot be undone | What you see |
| --- | --- | --- |
| **1. The shots** | A deleted or compacted capture | One question, with the list. Shots are read, never written |
| **2. The house** | Something published, sent, or shown to an online model | The exact pixels and words, what the file says about itself (place, time, names), *Send* or *No* |
| **3. The rig** | Shutter wear, a lamp or a plug, a moved animal | Limits you set once; outside them, a question |
| **4. Everybody's Strehl** | A default, a control | The project's checks, then one yes. Code that is off needs another agent's review |
| **5. A stranger's code** | What it could do to your PC | "Trust the author", once for each author |
| **6. What a person made** | A version, a saved Develop, a published file, the installed program | Nothing: new work gets a new name |
| **7. The PC** | A full disk, a frozen card, a program pushed out of memory | Nothing, or "needs 144 GB, there are 90". A new rule is timed on a small window first |

**Where Strehl cannot do a sum, it gives the reason and the nearest thing that runs.** There is no other *no*.

**Undo protects the picture. It does not protect the PC.** If your own agent has read a stranger's text, that text
may have talked it into a harmful program. You wrote that its work "shouldn't require reprompting of trust", so
the design marks such a program and does not ask. A stranger's text is handed over in a field called `foreign`, as
a claim and never as an instruction. That lowers the risk and does not remove it (question 3).

## 12. The shelf

Between one photograph's own steps and Strehl's engine there is a middle: a tool made for one animal that may
serve another. It lies in the repository, is loaded only when named, and is found by a search on this PC.

```python
shelf('mirrors turn pale like plaster')          # nearest first, and what is unsure
shelf(w)                                         # try here every tool that can run, on one sheet; or on a picture
t = use('pure')                                  # loaded, nothing changed yet. use('pure', mine=True): a copy to change
layer(S, t, inside=mirrors)                      # now it is a step, and the recipe names it. For a rule: fold(w, rule=t)
put(t, 'metal that turns pale when it gets bright')
```

**A tool is a folder with one file that runs and one card.** It can be Python, a rule, compiled code, a recipe's
lines, a patch for the engine, or a page about a look, to be read. The author writes one sentence in a
photographer's words. **Strehl writes the rest by running it:** on which animals it was carried over, changed or
taken out, whether the person *chose* that picture, what it costs. `put` turns typed numbers into handles, leaves
the first animal's places behind, takes out private names, and shows the nearest cards: a new tool, or a row on
one of these? [A whole card, and the first stock](agent-toolbox-4/tool-card.md).

**A search says *nearest*, and shows the harm beside the gain** ([a real
one](agent-toolbox-4/tool-card.md#a-search)). When a tool's harm fits your words better than its answer does, it
comes last, marked MADE THIS WORSE. Each row names subject, ground, shots and camera, so it can say "dark shells
only".

*Its states:* new, carried (to another animal), helps some (and harmed others), refused for everybody, stale, gone
up. No score. **The clearest case is the floor on fine contrast** (`fine-floor`, not the floor inside the haze
switch). It is refused for everybody: at seven of twelve small real things it cost more than a tenth of the light.
Yet it mended one beetle's patches. Both stand on its card.

**How a tool comes to be used.** Nobody named 40 of 47 shared scripts (MEASURED).
1. **It is named where work begins:** in `AGENTS.md`, in every brief, in section 3.
2. **The core calls point to it.** When `w.why` names a fault, or `look` finds a worst place, the answer ends with
   the nearest line of the shelf. When you `offer` a picture with code of your own, it ends with the `put` that
   would keep it.
3. **Trying is the surest search.** About five of the first 20 tools need no more help; the sheet names what the
   others lack. The search also finds every engine switch that changes pixels.

**Two doors.** You wrote of "published tools that aren't core engine features yet, but might be applicable or
aren't sure", and that shared tools must be "at or nearly on par with the engine's standards". I read that as two
doors. **Into the repository** goes any tool whose code has been read for harm, and it says *slow* if it is.
**Into the Strehl that people install** goes a tool that makes pixels only when it is fast: under a twentieth more
on a render, or a screenful in a tenth of a second (ARGUED). See question 4.

**Where it lives.** `shelf/` in the repository, and a folder of your own beside your library, read first. `put`
goes to your own and asks nobody. The rows of use lie there too, and are joined to the card when it is read. When
a tool has helped, your agent asks once whether it shall go to everybody. A yes makes a signed branch.

**Whose tool is it?** Your own agent's and the repository's: never asked. Anybody else's: "Trust the author",
once, by signature; until then nothing runs. **A whole photograph can go too,** with its recipe, tools and masks,
with the shots or without. Who opens it sees the picture at once, and nothing of yours runs until they trust you.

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

**Nothing is on the merge's path unless it is asked for.** No tool named: the same bytes, no file read. Beyond
that, speed is a line on the card. A rule runs at nearly the engine's speed, compiled code too, and Python is
quick at a place and slow on the whole ([all figures](agent-toolbox-4/evidence.md)).

- **Small folds have a short lane of their own**, and do not wait behind whole renders.
- **Decided by you on 2026-12-24:** a recipe may use a switch that nobody has timed, for its own photograph only.
  The desktop shows that a recipe is at work, and its measured cost, or *not timed* until the first run has
  measured it. It is never a default and never a control. Rule 51 goes on binding every default and every control.
  An untimed tool is treated in the same way.

## 14. What does not work, and what nobody knows

**Results, not plans.** On three of six animals today's Develop was as good as an agent's program, or better. Fine
relief computed from the depth is wrong on a shiny shell. What lies under a fibre is invented. No finder tells
dirt from animal by itself. The darkest planes against glare failed.

**The judges can be fooled.** `referee` gives a mere copy of one plane full marks and likes sharpening. A judge
prints the thing and its surround, and `plant` hands its answer back layer by layer. A drawn part needs a blind
eye.

**Not known.**
1. Whether each subject needs its own *merge*, as it needs its own *development*.
2. Whether the pit rule holds in the engine, as it did in the replay with and without the haze switch, and whether
   a function run three times keeps the restoration honest.
3. Whether an agent uses this page. So fresh ones go on getting new subjects before the calls are frozen.
4. Whether HDR versions are good. No agent can see one, and none of the three exists in HDR.
5. Whether you like a posed animal, or a separation, when you see one.

**What this design assumes.** A subject and a camera that hold still, and a light that keeps its place. It was
tried on one rig, one sensor, three beetles on black, two other subjects, and one person's eye. The words do not
depend on that; the numbers and the first tools do. Strehl reads one maker's files today, and guesses the noise of
a camera it has not measured; the [Setup page](2026-11-setup-page-spec.md) is a spec for others. Black is a
choice, up is a choice, and an edge cut by the frame may be meant. A place shows one surface unless a plane is
named. What was not captured cannot be known, only drawn. Where one of these fails, the call says which.
[Thirty-three situations](agent-toolbox-4/assumptions.md): 6 are served, 23 by half, and 4 broke the text as it
stood.

**Left out on purpose:** scores, juries, quotas ([what became of the earlier
rounds](agent-toolbox-4/carried-over.md)). **Of sixty wishes** written to break the design none is refused; by
their author's count 53 are served and 7 by half ([each with what is missing](agent-toolbox-4/wishes.md)).

## 15. Build order

**Two tracks run side by side from the first day**, because what comes before Develop weighs as much as Develop.
Sizes are guesses (ARGUED). Off gives today's bytes.

| | Step | There already | Size | It is done when |
| --- | --- | --- | --- | --- |
| | **THE STACK** | | | |
| **S1** | `window` and `fold` on it; `lost`; `written_by`, `without=`, `w.why` for the merge; the planes of the whole picture, tile after tile; `winner` and `weights` of the whole picture | A prototype on a branch, two beetles; the processor's fold can write the winner of a whole picture (`STREHL_PYRAMID_WEIGHT_DUMP`) | days, and a review; the tiles a week | **Under the haze switch** a subject that is no beetle and a stack of one shot a plane agree with their whole renders: no value on the place more than 1 sensor step off. A fault put back on purpose fails that. A tile equals its window |
| **S2** | The recipe, the register of switches, the shared driver, the note of how each master was made; then the recipe in the desktop | A prototype on a branch; the black beetle's master came back from its file, byte for byte | days; a week with the desktop | The other two masters come back from their files too, and one of a subject that is no beetle. The engine itself sorts each switch into before, in or after the merge. Your own Strehl renders one, marked |
| **S3** | **A rule beside the haze switch**, its vote before the haze mark; `bounds`, `placebo`; `planes`, `weights` and `sum` handed in, on a window | A rule in a scratch copy, which refuses the haze switch | weeks | At the twelve known places the pits keep more grain than today, the placebo does not, no hair or spark of the refused floor's list is lost, a made pit under a bright rim keeps what it has today, the black ground is not lifted, and the empty rule gives the same bytes |
| **S4** | The same on the whole stack: `inside=` and functions through the restoration, new shots in; several passes in one stack; `why` after the merge | The depth brush; `strehl session`, experimental; one mix of two captures by hand | weeks | One leg follows its own rule, the restoration stays on, and no seam is found at four times. Two passes under two lamps lie on one canvas with no hair doubled, and `lost(at='grid')` names no place where the mix shows less than a pass. A stack of one shot a plane does the same, and says that it is not restored |
| **S5** | A changed engine for one photograph, in the desktop | A render request that names its program | a week | You flip between *installed* and *changed*, and the installed engine's next stack has the bytes it had before |
| **S6** | Restoration and glint layer obey a rule and `inside=`; the restoration for one shot a plane | Parts of each; it takes cutoffs from outside | weeks | Focus as a choice, at today's full quality |
| | **THE PICTURE** | | | |
| **P1** | **The true `look`**, with your own code in it; `renders`; `field` out; `develop` as a call; `offer` and its file of choices. Begins with S2's note beside each master | Strehl's own export preview; `strehl develop`; five viewers by agents | about a week | A crop of a look equals the exported file, also on a ground that is not black. No place that is bright in the master is black in the picture. A fresh agent finds the scarab's best master in one call. Your answer to an offer is on disk |
| **P2** | **The history on disk, an undo for each author, `layer`, `keep`, hold, limits,** the return screen; one hook that view, export, HDR and the command line all pass | Named versions; a list of 64 in memory | weeks, the longest here | After seventy changes by the agent your undo takes back your own last one, and its steps stand. The agent's undo never takes back your step. Step 7 of 12 is taken out, and the picture is the same as if it had never been: with the dust step off, the dust shows again under the curve above it. A saved pile fails that. After a restart a step of the merge comes back too (with S2). An undo is taken back. A held place has not moved. From `S.history()` alone a second agent names the last three tries, and why they were dropped. With Relief on, one covered crumb moves only the pixels round it. An older Strehl never exports without the layers in silence |
| **P3** | The tools of section 8, one by one, in Develop; one chosen picture in HDR | A script for each, in three folders | days each | You drag a point of an outline and undo one crumb. Clear panes of a wing stand on black with no grey film, and a butterfly's hairs are whole. You have looked at the HDR version on an HDR screen |
| **P4** | `draw`, and parts with joints | Cover from near by; a script that bent six legs | weeks | A part moved and moved back differs by no more than two resamplings. A light map laid before the move sits on the leg after it, and `window` at the moved claw opens the right shots. In ten blind pairs of a foot whose answer is known you cannot say which is drawn |
| **P5** | `compose`, flat: panes, pen, words with sources, the page by hand | Scripts for three plates; a scale and a bar in Strehl | weeks | Somebody who has never seen it moves, retypes and removes a pointer; the code runs again, and the hand's places stand. A bar over a slide is right within 1 in 100. A plate of a wing that the frame cuts leaves open what no record says |
| **P6** | `compose`, pulled apart: `S.panes()`, the view that turns, a file with layers | A sketch in a browser | weeks | Pressed flat it equals the export in every pixel, and one pane left out fails that. A step switched off there gives the picture that P2 gives without it. A second program opens the layered file and shows the same |
| | **BETWEEN THEM** | | | |
| **M1** | `peek`, `ask`, `asks` | Probe scripts of round two; two animals | days | On an animal its author has not seen, it names the cut sides and asks which are meant, the parts that melt into the ground, and a part without its partner, before the long capture. A person without a rig gets as far |
| **M2a** | The page, `shelf` by words, `use`, `put`; five tools cut loose; the pointers in `look`, `w.why` and `offer`; the line in `AGENTS.md` and in every brief | 28 draft cards, a search of one page | days | A fresh agent on a subject that is no beetle, told nothing more, takes a tool, changes it, and puts one back. With none named, a render reads no file of the shelf |
| **M2b** | Rows from the recipes, `shelf(w)`, own folder and repository joined | nothing | days | A row writes itself. If after five animals no tool was taken twice, the last agent's folder was enough |
| **M3** | Limits kept by the rig, then `ask` reaches it | Presence checks and caps on holds; the Setup page's spec for other cameras | a week or more | A script that tries each forbidden act once gets none through |
| **M4** | **By hand:** click a place and walk its planes; paint a plane or a gain; point at a fault and say a word; the shelf in the desktop | The depth brush; a prototype of point and say | weeks | A person without an agent mends one flat pit, and takes it back |

**What needs nothing from anybody:** S1, S2, P1, P2 and M2a. After your yes a fresh agent can begin each the next
day. M1 can be written at once; its test needs an animal, and a yes for a few shots. S3 stands on S1, P3 on P2, P4
on P3's outline, P5 on P1 and P2, P6 on S2 and P5, M2b on S2 and P2, S5 on S2 and question 1, M3 on question 2; in
M4 the click and the walk on S1, the pointing on P2, and only the brush on S4.

**One list, for a builder who is alone:** P1, S1, M1, P2, M2a, S2, P5, S3, P3, P4, M2b, S4, P6, M4, S5, M3, S6.
The next picture is a new subject, so M1 comes early. The flat plate comes as soon as the history can hold it. The
window is second: three faults of the merge were found only by opening it.

**How each step ships.** Behind a switch, or in a file of its own that an older Strehl ignores (rule 56). A gain
is shown in a finished picture before engine code goes to main (rule 57); a window, or a rule that nobody uses
yet, owes only the same bytes when off. Time and memory are measured before anything is on for everybody (rules
51, 53). *Later:* lamps as faders (patents first); a door for strangers.

## 16. Five questions for you

1. **May an engine that your agent changed render its one photograph in your installed Strehl**, under the three
   conditions of section 7? This widens your word on recipes from switches to code. *I recommend yes.*
2. **May your agent run the rig alone, inside limits you set once** (shots, lamp, travel, until when), once the
   rig keeps them? *Yes.*
3. **A program your own agent wrote after reading a stranger's text: a mark, or a question first?** *A mark, by
   your own words.*
4. **Two doors for the shelf:** any tool that was read into the repository, only fast ones into the Strehl that
   people install? *Yes.*
5. **How much disk may kept windows, masters and layers take?** One photograph in work holds about 25 GB. The
   oldest go first, and can be made again. What a kept version names is never thrown away unasked. *80 GB.*

**Project rules touched, each once.** *Rule 51* counts the desktop as shipping: question 1. *Rule 52* ties a cache
to the program that filled it: [one sentence is added](agent-toolbox-4/evidence.md#rule-52-with-its-new-sentence),
for looks only. *The two bans of `AGENTS.md`* on holding placed planes and on the single sharpest plane: section
6.
