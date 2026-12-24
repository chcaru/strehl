# Agent toolbox 3: a picture is a program over the stack

**Status:** Proposal. Nothing in it is built into Strehl. **Date:** 2026-12-24.
**Made from:** nine design notes in [`agent-toolbox-3/`](agent-toolbox-3/). Every picture and number in them
is the work of the note's own author. **No one has reviewed them yet.**
**Follows:** [proposal 2](2026-12-agent-toolbox-2.md), which was about process. Section 7 says what stays.

## 1. The instrument

You focus-stack a beetle. Strehl reads 131 planes, gives you one picture, and forgets everything else it
knew: how far away each hair was, how each glint opened into a disc of light behind the shell, which plane
won where, how sure it was.

This proposal hands all of that to an agent, as material. **The agent writes a short program that says what
the picture shall be. Strehl runs it over the stack.** You see the same program as a tool with handles, and
the picture beside it. You turn a handle, or say "darker here", or point at a place. The agent rewrites.

It has four layers. The first two matter most.

1. **The eye.** Look at any place, at any size, through any mask. The answer says whether it is *quick* or
   *true*, and true is what the export gives.
2. **The fields.** Everything Strehl knows, handed out as plain arrays and taken back in. The agent's own
   code is as good as Strehl's.
3. **The ports.** Places where a few lines of the agent's code run *inside* the engine, on every plane as it
   passes. On a kept window of the stack a changed program answers in half a second.
4. **The words.** 24 short words for insects and light, written in the three layers above. A word is a
   program too. An agent may open one, change it, or add its own.

Undo and trust need no procedure: a picture that is a program can be run again and stepped back. A word says
where its light came from; the machine that proposes it still gets it wrong (section 7). What follows is
made from your own stacks.

## 2. The gallery

Each picture has its program. `RAN AS PRINTED` means that this very text made the picture. `RETOLD` means
the same steps in the words of section 4, which nothing reads yet; the named script is what ran.
**3 of 12 ran as printed, and a fourth in part.** *Italics* give the honesty word of section 7, set by hand.

### 1. Focus, chosen after the capture
![Left: today, everything sharp. Middle: the face sharp, the wing cases melting. Right: the glitter turning into rings of light](agent-toolbox-3/gallery/focus-chosen.jpg)

One capture, two photographs. In the second the face is sharp and the wing cases melt; close up (right) the
glitter opens into small rings. No blur was computed. The stack already holds each scale out of focus, and
the program asks for that plane. *Chosen: every bit of it is captured light.*

```wgsl
// RAN AS PRINTED in a scratch build of the engine, but for its comments (stack-space, focus.wgsl). In: FOCUS
fn bell(h: Here) -> f32 {                       // FOCUS: the plane to take at each place, and how many
    let d = (f32(h.plane) - field(FOCUS, 0u, 0u, h.x, h.y)) / field(FOCUS, 0u, 1u, h.x, h.y);
    return exp(-0.5 * d * d);
}
fn vote(h: Here, w: f32, detail: f32) -> f32 {  // where it shall be sharp, the engine's own choice counts
    return w * bell(h) * step(0.5, field(FOCUS, 0u, 3u, h.x, h.y));
}
fn share(h: Here) -> f32 { return bell(h) * field(FOCUS, 0u, 2u, h.x, h.y); }
```
One designer wrote this text and another built the port. It ran there unchanged. *Wrong here:* at screen
size a computed blur looks nearly the same. *Needs:* the fold port. A half-size prototype did the opposite:
[the back held, the face gone](../../experiments/agent-toolbox-3/stack-space/pictures/weevil-focus.jpg).

### 2. The black beetle comes out of its black
![Left: today's Develop, two green patches on black. Right: the whole beetle](agent-toolbox-3/gallery/black-beetle.jpg)

The brightest mirror light on this beetle stands 13 stops over its skin (`tone-and-colour`, 1; MEASURED), so
today's Develop shows two green patches. Here the legs, the pits and the purple rim are there, and the
flashes keep their own relief. *Toned: every pixel keeps its place.*

```python
# RAN AS PRINTED in the prototype session (language/looks.py). Handed in: the depth file's sharpness
def opened(w, even=0.5, crisp=1.0, glint=0.5, level=0.05, top=0.9):
    even, crisp, glint, level, top = [w.handle(*h) for h in (('even', even), ('crisp', crisp), ('glint', glint), ('level', level), ('top', top))]
    light, m = high(w.light, 0.0), subject(w)
    l = stops(light)
    k, c = edges(w, 0.02, 1.2, lambda u: stops(u.light), seen)       # sizes: large from small, edges kept
    base = k * l + c
    usual = w.measure('body', lambda u: stops(u.light), share=0.5, where=lambda u: subject(u) > 0.9)
    detail = (l - base) * crisp
    detail = detail - high(detail - 1.0, 0.0) * (1.0 - glint)
    white = w.baseline['white'] - w.baseline['black']
    wide = (base - usual) * (1.0 - even)
    wide = wide - high(wide - 2.4, 0.0) * 0.45                       # the mirrors: evened more
    new = light * exp2(log2(level * white) + wide + detail - l)
    roll = lambda v: 1.0 / sqrt(sqrt(1.0 + (v / (top * white)) ** 4.0))
    return mix(new * roll(greatest(new)), new * roll(new), 0.5) * m
```
*Wrong here:* flat green patches with hard edges beside the pits, which are the fold's own fault, lifted.
*In a product:* the same picture; this session already runs Develop's real finish. *Needs:* no engine
change.

### 3. Scratches that today's picture had lost
![A dark shell beside its glare, 400 px at full size. Top: today; the finished picture evened. Below: this program; one captured plane](agent-toolbox-3/gallery/into-the-glare.jpg)

Black shell beside a bright ridge. One captured plane (below right) shows fine scratches. Today's picture
(top left) shows flat patches, and evening that picture out in the same way (top right) brings nothing back.
This text (below left) turns each *plane's* own glare down before the planes are mixed. *Toned.*

```wgsl
// RAN AS PRINTED inside a scratch build of the engine, but for its comments (engine-ports/programs/even.wgsl)
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> {
    var sum = 0.0;                              // the plane's own light round this place
    for (var y = -10; y <= 10; y = y + 1) { for (var x = -10; x <= 10; x = x + 1) { sum = sum + green_at(h, 2 * x, 2 * y); } }
    let mean = max(sum / 441.0, 0.0);
    return rgb * 700.0 / (mean + 200.0);        // a plane that is bright here is turned down
}
```
*Wrong here:* the tones are no longer true to one another, smooth veils stay, and at screen size the gain
does not show. One beetle, on a kept window. *Needs:* the fold port. This picture is the best reason to open
the engine.

### 4. Every pit a pearl
![Left: the sharp stack. Right: each glint opened into a round disc of its own light](agent-toolbox-3/gallery/pearls.jpg)

Each glint on the shield is laid back over the sharp picture as the disc that the lens drew of it twelve
planes away. *Captured light, chosen by plane; added up, so toned.* No blur was computed.

```python
# RETOLD from material/pearls.py
back    = smooth(field('depth'), 0.2*mm, inside=subject())      # the shell, without its hairs
discs   = fold(vote=0, share=lambda h: h.plane == back - 12)    # the stack read 12 planes off the shell
pearls  = things(discs, size=(40*um, 700*um), long=3, light=1.3)     # 6,120 round discs
picture = light + 1.5 * pearls.light
```
*In a product:* better than here, with four shots a plane and full size. *Needs:* the fold port, or the
placed planes of the stack as files, which exist today.

### 5. Two wings, one behind the other, taken apart
![Left: two overlapping dragonfly wings. Middle: the near wing taken away. Right: the far wing taken away](agent-toolbox-3/gallery/two-wings.jpg)

The wings overlap, and no plane shows one without the other. The program asks which two layers, blurred as
this lens blurs, explain all the planes at once. *Mixed in the overlap. The empty ground is drawn.*

```python
# RETOLD from stack-space/unmix.py and wings.py
far, near = field('depth', peaks=2)                             # two surfaces at one place, by depth
blur = measure(planes, 'disc radius a plane')                   # 0.434 half-size px, from the stack itself
a, b = sums(unmix, surfaces=(far, near), lens=blur)             # five sums a frequency; no stack is kept
picture = where(overlap, a, light) * outline('far wing')        # the middle panel; b gives the right one
```
*Wrong here:* rings and holes round bright glints. A fifth of a far rib stays in the near wing. The outlines
were traced, and a rule gave the haze to one wing. A study, not a print. *Needs:* the port for own sums.

### 6. Even light, and then another lamp
![Left: as captured, with white streaks. Middle: even light. Right: low light from the left](agent-toolbox-3/gallery/low-light.jpg)

First the light is made even: the lamps' streaks come off along the form of the body and the legs come up.
Then a low evening light is laid over it, with the shadows that the animal's own shape throws. *Toned:* no
light is added, and each pixel keeps its colour.

```python
# RAN AS PRINTED on three full-size pieces (language/ran-as-printed/even-light.py). Handed in: the outline
wide = around(l, core, 9.0)                             # the light that fell there, in stops, cells of 16 px
hot  = high(around(l, core, 1.8) - wide - 1.0, 0.0)     # the lamps' own broad patches
gain = bell(carried(clip(usual + 1.0 - wide, -6.0, 5.0) - hot, m), 0.7, 3)
# RETOLD from form-and-light/moved.py: the low light
f    = form()
lamp = f.toward(74, 165) * reach(f, (74, 165), soft=0.2) + 0.05 * reach(f, 'sky')
picture = light * exp2(gain + stops(lamp / mean(lamp))) * subject()
```
*Wrong here:* a shadow is only as good as the depth, and a green fleck beside the right claw is the animal's
own glow, lifted. *In a product:* the same light, under Develop's own curve. *Needs:* the gain port.

### 7. Paint a highlight, and be told where to put the lamp
![Left: a white stroke painted on the wing case. Right: what the lamp it names would do](agent-toolbox-3/gallery/named-lamp.jpg)

You paint where you want a long reflection. The program answers "zenith 47, azimuth -15, about 23 degrees
across" and shows what that lamp would do to the whole shell, wanted or not. *Added:* it is a preview and is
never exported as a photograph.

```python
# RETOLD from form-and-light/paint.py
f      = form()
stroke = trace([(300, 330), (306, 400), (308, 470), (306, 540)], width=14)     # cells of 16 px
to     = mean(f.mirror[stroke])                                 # where the light would have to come from
glow   = shine(f, lamp=to, law=measure(light, 'colour by angle'))
ask('move a lamp', zenith=to.zenith, azimuth=to.azimuth, width=23, shows=light + 0.06 * glow)
```
*Not yet earned:* only 27 % of that lamp's light falls on the stroke, and nobody has moved a lamp to check.
Four test frames would (section 6). *Needs:* no port for the preview.

### 8. What an agent makes of a master and nothing else
![A green scarab, upright, legs closing in a ring, on black](agent-toolbox-3/gallery/scarab.jpg)

A fresh agent got one finished master as an array, a depth map and Python. No toolbox. Within half an hour
the legs, which your export leaves dark, close in a ring of ember, gold, green and blue. Four of six blind
judges, themselves agents, put it first. *Toned; dust covered, about 5 % of the surface drawn.*

```python
# RETOLD and much shortened from eye-and-hand/agents/no-kit/beetle.py, 261 lines, many traced by hand
f, animal = form(), subject(own=lambda c: c.red > veil.red)     # the ground has nearly no red, the shell some
dirt    = things(light, size=(0, 60*px), colour='grey', long=2.5) & ~hairs
clean   = fill(light, dirt)
round_  = gain(clean, stops(0.4 + 1.5 * f.toward(26, 128)))     # a fitted dome, both flanks fall dark
net     = aim(round_, {like(yes=net_places): {'ember': 20, 'ridge': 60, 'spark': 95}})
picture = hue(net, toward='gold', where=like(yes=lemon_places)) * animal
```
*Wrong here:* the head is dull, and at full size it is soft. *Needs:* nothing. This can be done tomorrow.

### 9. The antenna that the frame cut off
![Left: a jewel beetle's head with two antennae. Right: the same in grey, the added part in amber](agent-toolbox-3/gallery/antenna.jpg)

The frame ended 119 px into the left antenna. The rest is the animal's own right antenna, mirrored and laid
at the joint both share. Amber shows what is drawn, and nobody had to mark it: the mask is part of the step.
*Drawn: 2.12 % of the lit pixels.*

```python
# RETOLD from drawing/antenna.py
whole   = trace([(8748, 4600), (8790, 5040)])                   # its fourth joint, and the axis after it
stump   = trace([(7752,   92), (7674,    2)])                   # the same joint where the frame cut it
part    = light * outline(whole, past='fourth joint')
wide    = view(light, grow=1300*px, ground='black')
picture = wide + move(part, whole, stump, mirror=True, scale=0.963)     # 0.963: measured on both
```
*Not known:* how the lost part was really bent. *Needs:* a layer in Develop, and a wider canvas.

### 10. On paper, with its own shadow
![A blue-green weevil standing on pale paper with soft shadows](agent-toolbox-3/gallery/on-paper.jpg)

The feet touch the paper and the knees stand above it, because the shadow is thrown by the measured height
of each place. *The sheet and the shadow are drawn. The animal is captured, in the capture's own light.*

```python
# RETOLD from drawing/ground.py
f      = form()
a      = subject(add=[outline(j) for j in black_joints])        # three black joints named by hand
s      = 0.62 * reach(f, 'soft box, upper left', onto='sheet') + 0.38 * reach(f, 'room', onto='sheet')
picture = light * a + (1 - a) * paper * (1 - 0.86 * s)
```
*Wrong here:* no light comes back up from the sheet, and the height of a plane was guessed at 16 px.
*Needs:* that height in the depth file, and a true outline of black legs on black (section 8).

### 11. A museum plate that says how sure it is of its sizes
![A plate: the weevil ten times life size, its scales forty times, relief, section, labels](agent-toolbox-3/gallery/weevil-plate.jpg)

The beetle at ten times life size, its scales at forty times from a second, closer stack, its height lines
and section, and the beetle as large as it is. The small frame on its back was not placed by eye. *Captured
views; lines, names and bars drawn.*

```python
# RETOLD from plate-and-motion/plate_weevil.py
near = move(stack('weevil-close'), onto=stack('weevil'))        # 9,495 matched points
s = sheet(320*mm, 420*mm, ground='black')
a = s.add(view('weevil', times=10), box=(24, 24, 180, 372))
b = s.add(view('weevil-close', times=40), box=(220, 70, 80, 80))
s.frame(b, on=a, through=near)
s.add(view(lines(form('weevil').height, every=0.5*mm), times=3)); s.add(view('weevil', times=1))
s.bar(a, 5*mm); s.bar(b, 0.5*mm)                                # each bar asks its own view's ruler
```
*Still soft:* the scale is good to 4 in 100 and heights to 10 in 100, by the sheet's own words, for want of
a photographed slide. *Needs:* no engine change.

### 12. Into it
![Four stills: the whole weevil, its neck, its shield, its single scales, each with a scale bar](agent-toolbox-3/gallery/dive.jpg)

[A film](../../experiments/agent-toolbox-3/plate-and-motion/pictures/weevil-phone.mp4) that starts with the
whole beetle, crosses into the closer stack on the way, and ends on 1.1 mm of it. The bar stays true all the
way, from 10 mm to 0.2 mm. *Captured; two stacks blended where they cross.*

```python
# RETOLD from plate-and-motion/dive.py
t   = handle('time', clock=10*s, ease='smooth')                 # a handle that the clock turns
near = move(stack('weevil-close'), onto=stack('weevil'), at=spot)
f   = sheet(1080*px, 1350*px, film=30)
v   = f.add(view('weevil', at=spot, across=31*mm * (1.1/31)**t))
v.into(near, when=sharper); f.bar(v)
```
*Wrong here:* a faint soft band beside the neck for half a second. *Needs:* no engine change for this film.

**More worth opening:** [a dragonfly's wing with 17,641 flakes of dust
gone](../../experiments/agent-toolbox-3/material/crops/wing.jpg) · [800 of the weevil's scales laid out by
colour](../../experiments/agent-toolbox-3/material/crops/drawer.jpg) · [four moods of one
beetle](../../experiments/agent-toolbox-3/tone-and-colour/sternocera-four-aims.jpg) · [three beetles at one
true scale](../../experiments/agent-toolbox-3/plate-and-motion/pictures/drawer.jpg) · [a jewel beetle by
night](../../experiments/agent-toolbox-3/eye-and-hand/pictures/jewel-beetle-agent3.jpg) · [the weevil from
further away and from closer](../../experiments/agent-toolbox-3/stack-space/pictures/weevil-distance.jpg)

## 3. Why four layers and not a kit

One experiment decided the shape (note `eye-and-hand`, sections 2 and 3; MEASURED, four agents, six judges).
Fresh agents were told to make an extraordinary picture. Three got a kit of operations. One got picture 8's
three files. The one without a kit did as well, in as many steps, and four of six blind judges put it first.
Of the 88 frictions the agents wrote down, 21 were about *seeing*, 14 about telling dirt from animal, and
hardly any about a missing slider. A picture made by stating 16 wanted values met 14 of them and came behind
every agent's picture with every judge.

So a closed set of operations is the wrong thing to build. An agent wants the light, a place to compute, and
a fast eye that does not lie. The experiment shows what arrays and an agent's own code can do on one
finished master. It could not test the ports, because no agent had one.

**Two notes fell into the same trap by themselves.** A kit's quick view was 7.5 of 255 codes off the true
one on the animal in the mean (`eye-and-hand`, 3). An eighth-size view of another program was 19 codes or
more off at one place in a hundred (`language`, *What is awkward*). Both MEASURED. Hence `look` always says
*quick* or *true*.

**Under the four layers lies one small grammar** (note `language`). Everything is a *field*, a value at
every place; planes, lamps, exposures and sizes are further directions of it. Five verbs do all the work:
*compute* at a place, *gather* many values into one, *move*, *measure* and write the number down, *solve*.
The stack itself is a mean over the planes, weighted by how sharp each is. Written this way, today's finish
and Relief equal the product in every bit (0 of 3,240,000 and 0 of 2,822,688 values differ; MEASURED).
Nothing here is a second Develop. Develop becomes texts that an agent can open.

## 4. The words

24 words. **The eight in bold are the first day's.** Plain arithmetic is not counted: `+ * where mix mean
median clip high low greatest smooth stops outline lines` and all of numpy; `stack('name')` opens another
stack. `light` is the finished stack in linear light, or in a `fold` the light of one plane.

*Cost:* instant; region (under a second); picture (seconds); render (reads the stack); retake.
*Tonight* says what an agent can do with today's Strehl, scripts beside it, and nothing built.

| Word | Layer | What it is | Cost | Honesty | Tonight |
| --- | --- | --- | --- | --- | --- |
| **`look`** | eye | Any place, any size, a mask over it, two states side by side. Says *quick* or *true* | instant; true costs more | none | A crop viewer over the master. The desktop gives 1,024 px at most, and no mask |
| **`measure`** | eye | A number read off a masked place, **written down**, so that it does not move when something else does: lightness, spread, share burnt out, noise | region | none | With numpy on the master |
| `handle` | eye | A number in a program that a person may turn. A clock may turn it too: that is a film | instant | none | Needs the session |
| **`field`** | fields | An array out, or an array in. Out: `light`, `depth`, `trust` (how clear the focus peak was), `noise`, `sharp`, `winner`, `planes` of a rectangle. In: a mask, a gain, light | instant to a region | what the code did | `light`, `depth`, `trust` as files; `noise` as a formula; `planes` by decoding RAWs. Needs the port for `winner` |
| **`subject`** | fields | What is animal and what is ground: from where some plane was sharp, then from light at the rim | picture | none | With the depth file, as in the note `language` |
| `form` | fields | The depth made a surface: height, outline, which way each place faces, what a mirror there would see | picture | none | Yes, a script |
| `ruler` | fields | How many µm a pixel and a plane are, each with its error. Every view carries one | instant | none | By hand; wants one slide |
| **`fold`** | ports | The stack made into the picture you ask for. Three small functions: `light` (change a plane's light), `vote` (which planes draw this place, at this size of detail), `share` (who fills in where nothing is sharp). A second fold may use what a first one answered | render, or a window in half a second | chosen | Needs the port. A script over decoded planes does it slowly |
| `sums` | ports | The program keeps a few running sums of its own over the planes, and finishes once. `unmix`, two surfaces at one place, is its first use | render | mixed | On crops, with a script |
| `move` | ports | Reads light from another place: turns the animal, shifts each plane for another viewpoint, lays one stack on another, puts a part where it is missing | instant; inside the fold a render | moved | Yes on a master. One shift and scale a plane by the placement file |
| `gain` | ports | Makes places lighter or darker, colour kept, **before** Develop's tone curve | instant | toned | Into a master file, not into Develop |
| `medium` | ports | What the picture is shown on: screen, HDR, paper. Bends the brightest light and purest colour into it, always rising, never cut | instant | toned | In a script |
| **`like`** | words | "Places like these, not those": a few touches in, a mask out, and its reasons in words | picture | none | Yes, a script |
| **`things`** | words | Every pit, scale, hair, flake and glint as a thing with a size in µm, a light, a colour, a crisp or soft edge. Pick, count, dim, lay out | picture, then instant | none | Yes, a script. Not sayable in the small grammar: it comes in as an array |
| `sizes` | words | Takes light apart by the size of its detail and puts it back. Contrast of one size; grain apart from light; detail held to its noise | instant | toned | Yes |
| **`aim`** | words | Says what must become true ("skin at lightness 12, mirrors stay brightest"). A solver finds the handles and names the wish that cannot be met | about a second | toned | Yes, a script |
| `hue` | words | Draws colours together, or slides them, or makes them richer | instant | toned | Yes |
| `reach` | words | Whether a place sees a lamp, the sky, or stands in the animal's own shadow; on the animal or on a sheet below it | region | none; a shadow on a sheet is drawn | Yes, a script |
| `shine` | words | What a mirror-like shell would send to the lens from a lamp or surrounding you choose | region | added | Yes, a script |
| `trace` | words | Puts a rough stroke exactly on the vein, hair or joint, and gives that part its own coordinates | instant | none | Yes, a script |
| `fill` | words | Covers a hole: with the grain of the nearest place that agrees, on the light of this place. Keeps what it took off | region | drawn | Yes, a script |
| `view` | words | Any program through a frame, at "ten times life size" or "31 mm across" | region | none | Yes, a script |
| `sheet` | words | Lays views out: a contact sheet of variants, a museum plate, a film. Bars, frames and labels hang on the animal, not on the page | picture | views as they are; marks drawn | Yes, a script |
| `ask` | you | A request that a person or the rig can act on, with a picture of what it buys (section 6) | retake | none until answered | As a sentence |

**Three things that a table cannot say.**
- `trust` is not truth. On a shiny shell the depth from the odd planes and from the even planes agree at
  0.98 and are both wrong, since a glint focuses at the image of the lamp (`form-and-light`, 4; MEASURED).
- `noise` sets the ceiling. Noise of relative size r keeps a place under a lightness of about 3/r - 16 if it
  is to stay out of sight (`tone-and-colour`, 2; DERIVED).
- **Goals beat settings, and still do not make a picture.** Every solve protects only what it names. Look
  after each one.

### Where the other names went

The notes had about 90 names. Nothing below was lost; each became an argument, a field or a few lines.

| Note | Its name -> here |
| --- | --- |
| language | `mean`, `joined` -> `fold`, or plain arithmetic; `at` -> `move`; `asked` -> `ask`; `drawn` -> `fill` or an array handed in as light; `far` -> the session does it |
| stack-space | `column` -> `field('depth')` and `field('trust')`; `weave`, `each` -> `fold`; `bend` -> `move`; `lens` -> `measure`; `unmix` -> `sums`; `see` (blur a drawn thing as this lens would) -> a few lines over that measure |
| form-and-light | `facing` -> `form`; `gather`/`spread` (light sorted by facing) -> `measure(light, by=f.facing)`; `states` -> `fold` over lamps; `split` -> subtracting two passes; its `ask` -> `trace` + `form` + `ask`, picture 7 |
| material | `trait` -> what `like` listens to; `regain` -> `things` times a number; `along` -> `fold` with a bell round a surface; `slide` -> `hue`; `each` -> `things.each` |
| tone-and-colour | `sieve`, `level`, `settle` -> `sizes`; `latitude` -> `measure` of the noise; `shoulder` -> `medium`; `chroma` -> `hue`; `solve`, `price` -> `aim` |
| plate-and-motion | `track` -> `handle` with a clock; `carry`, `join` -> `move`; `reel` -> `field('planes')` made small; `matte` -> `subject`; `ground`, `mark` -> `sheet` |
| drawing | `frame` -> `trace`; `lay` -> `move`; `split` -> `sizes`; `quote`, `learn` -> `fill`; `cast` -> `reach`; `witness` -> `measure` over the planes; `trial` -> cut a hole, fill it, measure |
| eye-and-hand | `materials` -> `like` with names; `pieces` -> `things`; `want` -> `aim`; `body` -> `subject`; `ease` -> `medium`; `band` -> `sizes`; `gather` -> `hue`; `cover` -> `fill`; `pool` -> arithmetic |
| engine-ports | *fold program* -> `fold`; *window tap* -> `field('planes')`; *sister pictures* -> `fold` with a list; *who drew it* -> `field('winner')`; *restore as a tool* -> a door, section 10 |

## 5. What the agent types, and what you see

**Python, or whatever it likes.** The operators do not calculate. They write the steps down, and a session
that stays open runs them natively, only for the rectangle on the screen, at the size it is shown. A fold
program is a few lines in the graphics card's own language, checked before it runs. An agent's own numpy
goes through `field`, out and in. When a word is not enough it opens the word, or leaves it.

**You see a tool.** A person sees every program as a tool with handles, and an agent may open any tool as
text. On the screen stand the picture, the tool's name, its handles, its honesty word, the numbers it wrote
down, and what it asks the world for.

![The jewel beetle beside a drawing of its tool: five handles, Even, Crisp, Flash, Level, Top](../../experiments/agent-toolbox-3/language/pictures/jewel-panel.png)

*A drawing of the panel, not a working screen. The strip's words are the program's own.*

- **Turn a handle.** The number in the text changes. Nothing else does.
- **Point and say.** "Darker here." The session can already read a program backwards: at a clicked place it
  says how far each handle moves it (`language`, *The hardest unknown*; ran in the prototype). Whether three
  such clicks give a picture you would keep is not known.
- **Paint, or take a step out.** A stroke is a field like any other: a mask, a wish for light, a path. Each
  line of the program has its own switch.
- **Choose.** "Between the first and the last." A sheet of variants must differ by about five codes of 255,
  or the eye guesses (`eye-and-hand`, 2; MEASURED on one judge).
- **Carry it over.** A program travels to the next beetle, but its numbers do not: one text saved the black
  beetle and the green scarab, and made the weevil duller (`language`, composition 6). Floors and ceilings
  carried over where fixed targets did not (`tone-and-colour`, 3.4).

## 6. You and the rig are in the program

A program can want something that no plane holds. Then it runs on a stand-in, says so, and turns the hole
into a request that a hand or the rig can carry out, with a picture of what it would buy. When the frames
arrive the same text runs again and the stand-in is gone.

```python
glow  = ask('a stack with the lamp at zenith 47, azimuth -15', instead=shine(f, lamp=(47, -15)))
```

| What a program finds missing | What it asks you for | What you get |
| --- | --- | --- |
| Nobody knows the size of a pixel here | **A slide, once**: one frame at each of five focus positions | A true scale bar on every past and future stack of this lens. The best trade in this proposal |
| A painted highlight has no lamp | **Four frames** of one plane: lamp A, lamp B, both, A moved 20 degrees. The patch must land within 15 degrees of the prediction | After that `ask` may name lamp places. Before it, picture 7 is a toy |
| The colour by angle is a guess | **A steel ball of 2 to 4 mm** beside the animal and one lamp at three heights: 36 to 72 frames | Shell told from dust by physics: the shell's colour moves with the lamp and the dust's does not |
| Black legs on a black ground have no outline (two notes met this separately) | **A lit sheet behind**, front light off, a few frames | Paper, a turn, a card in the hand: every ground that is not black |
| Light chosen after the capture | **The same stack under a second and third lamp** | A fader for each lamp, and true fine relief |
| A soft front, a cut antenna, dust | 12 planes before the first; the frame shifted; a puff of air and the same planes | The drawing goes away by itself |

**Draw it now, photograph it later.** The mask of what was drawn is itself a request: the list of places
where a frame is missing. When the frames come the program asks the planes first, finds an answer, and draws
nothing there (`drawing`, 3.6; not built). A torn wing stays amber for ever, and that is right.

Every request spends your time or the shutter, so each one waits for your word. It also works with no rig: a
request is a sentence and a picture, and a person with any camera can answer it.

## 7. Honesty, undo and sharing

**What holds: seven fixed words**, weakest first. A picture carries the strongest one in it, with its share.

| Word | It means |
| --- | --- |
| **captured** | Light as the camera recorded it at this place |
| **chosen** | A mean of light captured at this place, by which plane or which lamp. Today's stack, in its idea |
| **toned** | That light made lighter, darker or another colour by arithmetic at the place. Black ground too |
| **mixed** | Light of several places joined, or some taken away from some: blur, sharpening, two wings told apart |
| **moved** | Captured light shown at another place than it was seen: a turned beetle |
| **added** | Light computed from the animal's form that no lamp threw |
| **drawn** | Light made or borrowed to stand for something the camera did not see |

**What does not hold: a machine that finds the word by itself.** The idea was to read it off the steps. A
rule for that exists in the prototype. It was tried on three programs of other designers and was **wrong all
three times**: it said *drawn*, *moved* and *added* where the designers say *toned* (`language`, *Other
designers' programs*; MEASURED). In my reading the designers are right in at least two (ARGUED). The rule
follows arithmetic, not light: it loses the light when a program parts colour from brightness, and it takes
a neighbour that only *steered* a gain for light that was moved. A right rule must keep the two apart (not
built). For a plain gain a check needs no rule: one factor for all three colours, before and after, means
*toned*.

**What this design does claim is narrower: what was *drawn* is marked.** `fill`, and a `move` that stands in
for a lost part, lay their light through a mask, and that mask is the mark. Nothing is derived; the amber in
picture 9 was made so (`drawing`, 2). It holds for these two words and for no others. For the rest the
machine proposes a word, the agent or you may correct it, and the correction is written down beside what the
machine said. An array of light that an agent hands in is *added* until somebody says otherwise. **The word
can be cheated.** A shape painted with gains is *toned* by every rule here. It tells an honest worker what
was done. It guards against nobody.

**Undo** is the program's text and its fields, one step back or all. **Memory** is the same: text, fields,
the stack, and the version of the engine give the picture again. **Sharing** is a signature over text and
fields. What a stranger sends is a program: a fold program is checked and cannot reach the PC's files;
Python can, and needs one yes. A bad program can make an ugly picture, and a very slow one can end a render.
It cannot harm a capture, which is only ever read.

**From proposal 2** four things stay: limits at the host before an agent runs the rig, the draft and the
last call before a long capture, judging a new rule by finished pictures on new animals, and patents read
before anything near lamps ships (its section 6). The walk with **U**, the list of changes, the score, the
jury and the kept-plane file are not needed to begin.

| Proposal 2's decision | Now | Why |
| --- | --- | --- |
| 1. A second file of 2 to 5 GB a picture | Still open, not needed yet | A window of planes in memory answers the day's questions. The file returns if past stacks shall be asked |
| 2. Look at a draft before a long capture | **Stands** | A program cannot mend a cut antenna without drawing |
| 3. The agent draws without asking, in a separate version | Dissolved | `fill` marks itself. Switch the drawn steps off and the photograph is there |
| 4. Anatomy that no plane shows only in a plate named *artistic* | **Still open** | Picture 9 is the case. My answer: allowed when the plate itself says it in words |
| 5. Captured pixels beneath the edits | Dissolved at home, still open for a file that leaves | At home the program gives them back. For an export the old answer, *Drawn* places only, still fits |
| 6. The agent runs the rig alone, inside limits | **Stands** | Section 6 makes it more useful, not safer |
| 7. Export with changes you have not seen | Dissolved | There is no list of changes to have seen. There is a picture and its proposed word |
| 8. One yes for a program written after reading a stranger's stack | **Stands** | Programs are now the whole point, so this matters more |
| 9. The agent's own rule inside the merge | **Stands, and grows** | It is now light, vote and share, not evidence alone. This is the yes that opens layer 3 |
| 10. Half an hour of your eyes for the walk | Dissolved | Better spent on choosing between pictures |

## 8. What does not work

Said once, plainly. Each line is a result, not a plan.

**The form and the material**
- **Fine relief from the stack's depth is wrong on a shiny skin.** Two halves of the stack agree at 0.98 and
  repeat the same error (`form-and-light`, 4). Smooth forms only, until there are three lamp places.
- **The predicted reflection is only partly a test.** The lamps were read off the same two patches. On the
  shield, where nothing was fitted, it hardly beats its mirror image: 0.819 against 0.786.
- **Facing does not explain every animal's light.** Two of five were no better than their controls.
- **Turning the beetle moves its shine wrongly.** Matt scales forgive it. A mirror would look
  painted on, and so do hard-edged lamps, windows and leaves in a shell.
- **Turning the scarab's colour in the light is not confirmed.** The one measurement at hand moves about
  twice as far as the assumed law says (`material`, 4). Until the steel ball, call it a colour, not a tilt.
- **Dust picked thing by thing on the scarab took the eye, hairs and pits too.** 25 touches did not cure it.
- **Nothing here tells dirt from animal by itself.** It is the second largest group of frictions and the
  largest invented part of every agent's picture. Show the pick before using it.
- **What lies under dust is invented.** The planes were asked: a fibre lying on the shell leaves no answer
  for 95 % of its band in any plane (`drawing`, 4). No mend is a reconstruction; likeness to the lost
  truth was about zero for every way of filling tried.
- **Two wings come apart only in part** (picture 5). On two made layers the solve is nearly exact, but that
  proves the arithmetic and not the lens. A glint does not blur as a disc; even haze has no depth.
- **Captured blur looks nearly like computed blur at screen size** (picture 1's idea; `engine-ports`, 4.1).
  [The real discs](../../experiments/agent-toolbox-3/engine-ports/pictures/sheet-whole.jpg) show at full
  size. A stack that stops at the animal holds no planes to blur its back with.
- **"Less glare" by choosing the darkest planes failed.** It is no less shiny, leaves dark red plugs, and on
  the weevil hardly changes anything. A matte skin needs crossed light (`stack-space`, 5).
- **Learned models did not help.** A small network taught by the stack alone failed to sharpen what lies
  before the first plane. A large outside model drew some other dragonfly's wing (`drawing`, 4, 5).

**The tone and the edge**
- **A picture solved from a table of stated values came last** of the agents' with every judge. One
  lightness for a material flattens the body; one for all animals gave a dull weevil and milky wings.
- **The first bright curve turned metal to plastic**, though its numbers were met.
- **The black ground is not yet all exact black** in the solved beetle: 0.18 % of it, far from the outline.
- **Paper chews the claws.** A black claw on black leaves no answer in the frames: 84 % of the pixels there
  are exact zero. Picture 10 needed three outlines by hand.

**The words and the merge**
- **The honesty word that the machine finds was wrong three times of three**, and can be cheated (section
  7).
- **Three things cannot be said in the small grammar:** "repeat until nothing changes", `things` (the
  nearest sayable thing changed 86 to 90 % of all codes), and reading a small field between its places.
- **The fold in stops is not a repair yet.** At six hard places it keeps far more detail (0.81 to 0.97 of
  the best plane's, held to the planes' range, where today's fold has 0.63 to 0.95). It is also too *bright*
  beside flashes: in the worst crop 18 % of small blocks are brighter than in any plane. Today's fold errs
  the other way, with 32 to 50 % of blocks darker than in every plane (`language`, *What was measured*; four
  hard crops, one beetle; the block rule is ARGUED).
- **The port had a fault that its first control missed.** A program that asks for nothing gave today's
  bytes, by `light` and `vote`. But a long stack is folded in two pieces, and the sums of `share` were lost
  after the first: [red and yellow
  patches](../../experiments/agent-toolbox-3/engine-ports/pictures/port-fault.jpg), first blamed on the
  program. Mended, every comparison came out equal, and the fault put back on purpose was caught
  (`engine-ports`, 5.1). Such a check must cover every function, on a stack folded in pieces. Still open:
  `share` with restoration on is refused; an endless loop was not tried.
- **A lantern under the beetle failed.** Lighting the deep planes six times also lit the wide blurred discs
  of the two big glints: a halo, and red legs. A light that differs between planes must also say, by `share`
  and `vote`, which planes carry the broad tones. With that rule a hole and a stain still stayed, and a
  plain gain by the depth map was cleaner (`engine-ports`, 4.3). "Only the hairs" failed too.

**The pictures themselves**
- **All agents' pictures are weaker at full size** than as a whole, and none should be printed large as it
  is. Your own develop has the cleanest gold net of all at native size.
- **Lifted shadows show the stack's own faults**: flat green patches with hard edges beside the pits.
- **Short programs carry one idea.** The pictures that the judges liked took 100 to 460 lines.

## 9. Speed

If an idea costs a minute, an agent tries ten. If it costs a blink, it tries a thousand. Every time below
was taken on a PC shared with about ten other agents, for orientation. None is a rule 51 timing.

| What | Time | Conditions, note |
| --- | --- | --- |
| Turn a handle, 1600 x 1000 view | 27 to 58 ms on the processor, 16 ms on the card | Picture 2's program; two runs, 16 threads (`language`) |
| The same view, nothing kept | 50 to 101 ms, 17 ms | the same; 1.2 ms of the 17 is the card's own work |
| A 400 x 400 crop at full size, nothing kept | 13 to 20 ms, 6.5 ms | the same |
| A fold written as a text: 131 planes, 512 x 512 merge px | 2.6 s, 1.5 s | planes already in memory (`language`) |
| Open a master in the session | 1.1 s | once; 3.0 GB at the peak |
| A kit's quick view, and its true one | 0.5 s, 12 s | Python, whole picture (`eye-and-hand`). The gap to close |
| `aim` | about 1 s | on a sample of the picture (`tone-and-colour`) |
| `things`, tree and crispness | 3.4 s | 11.6 million px, one thread (`material`) |
| `move`: one frame of a turning beetle | 0.3 s | film size, processor (`plate-and-motion`) |
| The stack made small, all 796 RAWs; a fold of those 199 small planes | 115 s, once; 26 s | 1080 x 1350, six threads, 1.35 GB (`plate-and-motion`) |
| A fold program in a whole render, 131 planes | 6.3 s longer in the one traced pair (56.4 against 50.1 s); 5.8 s of it was waiting for files, 0.5 s is left | Working programs lie on the slow side: 50.8 to 85.3 s against 45.6 to 53.6 s without. Card 5.1 GB, about 80 MB more with `share` (DERIVED); PC memory 26 to 31 GB either way (`engine-ports`, 5) |
| A changed fold program checked, compiled and ready | 0.13 s | the same (`engine-ports`, 5) |
| That program over a kept window: 131 planes, 1536 x 1536 px | 0.45 to 0.65 s | without a program 0.40 to 0.50 s; the window takes 28 MB a plane, 3.7 GB on disk |

**Unmeasured, and it matters:** a true `look` in the desktop; `sums` inside the engine; two pictures from
one pass; anything on a quiet PC.

## 10. Build order

Ordered by what you see soonest. Times are the notes' own guesses or mine (ARGUED). When there is an hour at
the rig: the slide first, then the four lamp frames, the lit sheet behind, the steel ball.

**How anything ships.** Every step below sits behind a switch that is off, and off gives today's bytes.
Before one is on by default its gain is shown at native size in a finished picture at your settings (rule
57) and its cost is timed before and after on a typical and a worst stack, on a quiet PC, with both folds
(rule 51).

### First: no engine change

| Step | You see | On | Time | From you |
| --- | --- | --- | --- | --- |
| **1. An agent develops your next stacks from the linear master**, with the depth file, its own code and your Develop beside it | Two or three finished versions, for your HDR screen too | the scarab, the black beetle, the next one | a day each | One word: which would you keep? It is the one question no judge here could answer |
| **2. The black beetle at full size**, by the program of picture 2 and by `aim` | Skin, legs and pits where today shows two patches | Sternocera, green scarab | days | Pick one of four moods |
| **3. The drawer**: all beetles at one true scale | A poster that grows by a line for each animal | three now, and each new one | days | **The slide** |
| **4. Pearls**, four shots a plane and full size | Picture 4, better | Sternocera | days | How far off, how strong |
| **5. Another distance**: the same capture from further away, from closer, and as a stereo pair | [The weevil, three ways](../../experiments/agent-toolbox-3/stack-space/pictures/weevil-distance.jpg); a claw comes out from behind a leg | any kept stack | days; it runs today, by the placement file | |
| **6. The dust line**: name a fibre, it is gone, grain and all | Clean shields without sixty heals | every animal | days to weeks | |

### Then: the words run

**7. The session.** Today the words of section 4 are a language on paper. A small evaluator exists and runs
the grammar, on the processor and on the card, with today's finish inside it (`language`, `session/`). Three
other designers' programs were written as texts for it and gave their pictures back on test pieces, two at
full size and one at half: never more than 1 code of 255 apart, at 193 values of 1,440,000 in the worst of
the three (MEASURED). What they could not say came in as arrays. To make the words run it needs: `field` in
and out; `like`, `things`, `form` and `fill` as free code behind a door, from the notes' own scripts; `aim`
as a text (one handle ran so already); reading a small array between its places; the honesty rule mended;
`look` with *quick* and *true*; and programs saved with the photograph. *You see:* every `RETOLD` in the
gallery becomes a tool you can turn. *Time:* weeks. *Before it ships:* a true look equals the export in
every bit, and a fresh agent makes a picture with it and writes down fewer frictions about seeing than 21.

### Then: the ports, by what they unlock for how little

| Port | Unlocks | You see | Size | Must be measured first |
| --- | --- | --- | --- | --- |
| **8. The fold program**: `light`, `vote`, `share`, and fields by name | Focus as a choice, a glow of captured light, pearls in one render, a new merge as a text | Pictures 1 and 3, on any stack | The prototype: about 80 lines in the engine's files, 780 new | That restoration, glint layer and clamp can bear a guest: each trusts silently that the sharpest planes won; the same functions on the processor's fold, or a plain refusal there |
| **9. The window**: the placed planes of a rectangle kept, the fold run again on them alone | Trying an idea on the *stack* as fast as on a picture | A handle on depth of focus that answers while you turn it | 12.6 MB a plane for 1024 x 1024 px | How far a window is from the full render: today 13 % rms, since noise floor, restoration and glints are left out |
| **10. A gain, a mask and a layer inside Develop**, before its tone curve; a drawn-share page beside the light | `gain`, `medium`, `fill`, pictures 6, 9 and 10 under your own Develop | White placed by the animal; the dust line; an outline that shows black legs | A mask is 60 MB at 8 bit | Off equals today's bytes; preview equals export |
| **11. Several pictures from one pass** | Sharp, soft and glowing versions, all in register | A sheet of six looks, or a focus pull, from one reading of the files | 3.6 GB on the card each, about 11 ms a plane | That it fits beside the restoration on this card |
| **12. Own running sums** | `sums`: two wings, one behind the other, as two pictures | Picture 5 on a whole wing | About 60 MB for each number a program keeps; a transform of small tiles, a new kernel | How much of each layer is truly known |
| **13. Placement as a field** | A bend that is no plain shift or scale: a turn, a hair laid straight | A beetle that turns, made by the fold | A few kB a plane | The lens's own limit: past it each scale becomes a streak |
| **14. A pass number on every plane** | Lamps and exposures as faders after the capture | Light painted at night over the lamps you had | The extra planes' decoding, and your night | The four lamp frames first |

**Where the notes disagree.** `engine-ports` puts the fold program first. `eye-and-hand` puts the true look
first, and says that a set of words may not be needed at all. If you want picture 1 soonest, step 8 can go
before step 7: it is its own piece of work.

**What a port is for, in one example.** Two notes met the same fault of today's merge from two sides. In
dark skin beside glare the broad tones come from planes that hold the glare as a wide disc, the sum falls
below anything that was captured, and a clamp lays it flat. In the window looked at, 46.6 % of the greens
lie on that clamp (`engine-ports`, 4.2; MEASURED, one beetle). `language` wrote another merge against it
([third column](../../experiments/agent-toolbox-3/language/pictures/fold-repair.png)), `engine-ports` wrote
picture 3. Neither is finished. The first step on the bench, days: a rule that saves this detail without
changing the tones, then a second animal.

## 11. Known, new, and not known

**Known, and used gladly.** Focus chosen after the capture (Jacobs, Baek and Levoy, 2012). Two layers from
two focus settings (Schechner and others, 2000). Picture programs that run only where needed (Halide, 2012).
A user's kernel on the card (Nuke's BlinkScript). Wishes solved for sliders (Lischinski, 2006). Painting
light to find a lamp (Schoeneman, 1993; Pellacini, 2007). Trees of bright things. Turning a stack by its
depth (Zerene Stacker, Helicon Focus). Texture from the best matching patch (2009). Agents that move sliders
(2025, 2026).

**What no note found elsewhere, after short searches that prove nothing.** Focus, form, light, tone, plate
and film as one text over one stack. A hole in a program that becomes a request for frames. A painted
highlight that names a lamp for the same rig. Captured blur discs laid back on a sharp stack. A film that
crosses from one stack into a closer one with a true bar.

**Not known, and worth most to find out:**
1. **Which of these pictures you would keep.** Every judge here was an agent.
2. **Whether a program finds its own numbers on a new animal.** One look saved the green scarab, dulled
   two animals and failed on the dragonfly.
3. **How to tell dirt from animal**, by the plane a speck lies in, by a lamp, or by a trained eye.
4. **How wrong the form may be** before light on it looks false. The four frames answer it.
5. **Whether a fresh agent does better with this than with three files and Python.** If not, build the eye,
   the fields and the ports, and leave the words as examples.

## 12. Where it all comes from

Labels: MEASURED (a number from a command named in the note), VERIFIED (read in code or a source), DERIVED,
ARGUED, UNVERIFIED. Unless a line says otherwise, numbers here are MEASURED by the author of the note named.

The notes: [language](agent-toolbox-3/language.md), [stack-space](agent-toolbox-3/stack-space.md),
[form-and-light](agent-toolbox-3/form-and-light.md), [material](agent-toolbox-3/material.md),
[tone-and-colour](agent-toolbox-3/tone-and-colour.md),
[plate-and-motion](agent-toolbox-3/plate-and-motion.md), [drawing](agent-toolbox-3/drawing.md),
[eye-and-hand](agent-toolbox-3/eye-and-hand.md), [engine-ports](agent-toolbox-3/engine-ports.md).
Open first: `language` for the grammar, `eye-and-hand` for the experiment, `engine-ports` for the engine.
