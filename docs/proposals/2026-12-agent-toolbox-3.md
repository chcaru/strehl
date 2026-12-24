# Agent toolbox 3: a picture is a program over the stack

> **Superseded on 2026-12-24.** The final design is [agent toolbox 4](2026-12-agent-toolbox-4.md); this text stays as history.

**Status:** Proposal. **None of its four layers is built.** Every picture below is real and comes from your
own stacks, but each was made by a designer's script or in a scratch copy of the engine. **Date:**
2026-12-24.
**Made from:** nine design notes in [`agent-toolbox-3/`](agent-toolbox-3/), each the work of its own author.
**Follows:** [proposal 2](2026-12-agent-toolbox-2.md), which was about process.
**Other half:** this text leans towards Develop, and [Part two, the bench before
Develop](2026-12-agent-toolbox-3-part-two.md), puts that right: both halves carry equal weight.

## 1. The instrument

You focus-stack a beetle. Strehl reads 131 planes, gives you one picture, and forgets everything else it
knew: how far away each hair was, how each glint opened into a disc of light behind the shell, which plane
won where, how clear each focus was.

This proposal would hand all of that to an agent, as material. **The agent would write a short program that
says what the picture shall be. Strehl would run it over the stack.** You would see the same program as a
tool with handles, and the picture beside it. You would turn a handle, or say "darker here", or point at a
place. The agent would rewrite.

It would have four layers. The first two matter most, before the merge as after it
([Part two](2026-12-agent-toolbox-3-part-two.md)).

1. **The eye.** Look at any place, at any size, through any mask. The answer says whether it is *quick* or
   *true*, and true is what the export gives.
2. **The fields.** Everything Strehl knows, handed out as plain arrays and taken back in. The agent's own
   code is as good as Strehl's.
3. **The ports.** Places where a few lines of the agent's code run *inside* the engine, on every plane as it
   passes. On a kept window of the stack a changed program answered in half a second in the scratch copy.
4. **The words.** 24 short words for insects and light, written in the three layers above. They are examples
   and not a fence: an agent may open one, change it, add its own, or use none.

## 2. The gallery

Under each picture: what you see, what the program does, and **every place where a hand pointed, traced or
typed**. The program itself is folded away. Its tag says what it is worth: **RAN AS PRINTED** (3 of 12):
this very text made the picture. **RETOLD** (8): the main steps in the words of section 5, which nothing
reads yet; the named script ran, and names that section 5 does not have are its helpers. **SKETCH** (1): how
it might read; not what ran. *Italics* give the honesty word of section 8, set by hand. Strehl's finished
stacks were restored for the blur of the lens (VERIFIED in the render logs), so a picture made from one
starts as *mixed*. The word says what the program adds.

### 1. What an agent makes of a master, with no toolbox at all
![A green scarab, upright, legs closing in a ring, on black](agent-toolbox-3/gallery/scarab.jpg)

A fresh agent got one finished master as an array, a depth map and Python. The legs close in a ring of
ember, gold, green and blue. It found the outline by colour, since the ground has almost no red. It lit a
smooth dome fitted to the depth, and set the gold by a curve: "this much light shall look this light".
*Drawn where dust was covered, about 5 % of the surface; the rest toned, with a soft glow and a sharpening
at the end (mixed).* \
**By hand:** the nine points of that curve; the outlines of back, head and shield; the claw tips and the
belly edge, which no mask found; nine spots of dodge and burn; a light on the head; two smears beside the
animal, erased. It looked at enlarged crops after nearly every step and threw two whole grades away. \
*Wrong here:* the head is dull, and it is soft at full size. **This is the round's main result:** an agent
with arrays, code and a good eye did as well as those that had a kit. It can be done tomorrow.
<details><summary>The program (RETOLD from eye-and-hand/agents/no-kit/beetle.py, 261 lines in nine; HAND = typed or traced)</summary>

```python
animal = like_red(light) + HAND.claw_tips + HAND.belly_edge - HAND.smudges      # the ground has nearly no red
specks = pale(light, brighter=1.7, smaller=9*px) & ~HAND.keep                   # not on eyes or fringe
clean  = fill(light, specks)                                                    # from around, with its grain
dome   = facing(fit(depth, inside=HAND.body), lamp=(-0.30, -0.38, 1.0))         # a smooth surface, 4th order
lit    = clean * (0.06 + 1.5 * dome**6) * exp2(HAND.nine_spots) * HAND.head_light # both flanks fall dark
curve  = {.0008: 0, .002: .08, .008: .22, .03: .36, .1: .50, .3: .685, .8: .86, 2.5: .97, 9: .99}     # HAND
back   = lightness(lit, curve)                                                  # ember, ridge, crest, spark
legs   = press(lit, wide=0.72, fine=0.9)                                        # wide light evened, fine kept
picture = sharpen(glow(colour(join(back, legs), lemon_to_gold=13, dim_to_amber=40))) * animal # hue: HAND
```
</details>

### 2. A museum plate that says how sure it is of its sizes
![A plate: the weevil ten times life size, its scales forty times, relief, section, labels](agent-toolbox-3/gallery/weevil-plate.jpg)

The beetle at ten times life size, its scales at forty times from a second, closer stack, its height lines
and section, and the beetle as large as it is. Each view knows its own scale, so each bar draws itself, and
the small frame on the back is found by matching the two stacks. *Lines, names and bars drawn.* \
**By hand:** the eight names and the points they lead to (by an agent, no entomologist), the line of the
section, the layout. \
*Still soft:* the scale is good to 4 in 100; heights to 10, by the lens's nominal opening, not checked. The
"ruled slide" that the plate names is a printed chart, photographed at one other focus position. One at five
positions would settle it (section 7). *Needs:* no engine change.
<details><summary>The program (RETOLD from plate-and-motion/plate_weevil.py, 189 lines)</summary>

```python
near = move(stack('weevil-close').light, onto=stack('weevil').light)            # 9,495 matched points
s = sheet(320*mm, 420*mm, ground='black')
a = s.add(view(light, times=10), box=(24, 24, 180, 372))                        # HAND: every box
b = s.add(view(near, times=40), box=(220, 70, 80, 80))
s.frame(b, on=a)                                                                # through the match, not by eye
s.add(view(lines(form(depth).height, every=0.5*mm), times=3)); s.section(at=HAND.x_cut, times=3)
s.add(view(light, times=1))
s.names(on=a, at=HAND.eight_points, say=HAND.eight_names)
s.bar(a, 5*mm); s.bar(b, 0.5*mm)                                                # each asks its own view's ruler
```
</details>

### 3. The black beetle comes out of its black
![Left: Develop untouched. Middle: Develop with three sliders. Right: the program](agent-toolbox-3/gallery/black-beetle.jpg)

Left: Develop, untouched. Middle: three of your sliders, Exposure +3, Highlights -100, Whites -100. They
bring back the legs, the pits and the outline. Right: the program. It parts the light into wide differences
and fine detail, evens the wide ones, keeps the fine ones, and rolls off what flashes. **What it adds:** the
skin of the left wing case stands at 53 of 255, against 13 by sliders and 2 untouched. **What it costs:**
the mirrors go flatter; the green one spans 108 codes, against 206 and 242 (medians and spreads MEASURED by
a review of this text). *Toned.* \
**By hand:** nothing but the five handles. \
*Also wrong:* flat green patches with hard edges beside the pits: the fold's own fault, lifted. *Needs:* no
engine change.
<details><summary>The program (RAN AS PRINTED)</summary>

```python
# language/looks.py; edges, seen, subject are 40 more lines there. Handed in: the depth file's sharpness
def opened(w, even=0.5, crisp=1.0, glint=0.5, level=0.05, top=0.9):
    even, crisp, glint, level, top = [w.handle(*h) for h in (('even', even), ('crisp', crisp), ('glint', glint), ('level', level), ('top', top))]
    light, m = high(w.light, 0.0), subject(w)
    l = stops(light)
    k, c = edges(w, 0.02, 1.2, lambda u: stops(u.light), seen)       # large from small, edges kept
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
</details>

### 4. Into it
![Four stills: the weevil, its neck, its shield, its single scales, each with a scale bar](agent-toolbox-3/gallery/dive.jpg)

[A film](../../experiments/agent-toolbox-3/plate-and-motion/pictures/weevil-phone.mp4) that starts with
nearly the whole beetle, crosses into the closer stack on the way, and ends on 1.1 mm of it. One number
moves, the zoom. The view and the bar follow it, so the bar stays true from 10 mm to 0.2 mm. *Two stacks
blended where they cross.* \
**By hand:** the spot, the zooms between which the stacks cross, and the circle in which the closer one is
sharp. The program does not find these. \
*Wrong here:* a soft band beside the neck for half a second. *Needs:* no engine change for this film.
<details><summary>The program (RETOLD from plate-and-motion/dive.py, 131 lines)</summary>

```python
t    = handle('time', clock=10*s, ease='smooth')                                # a handle that the clock turns
near = move(stack('weevil-close').light, onto=light, at=HAND.spot)
f    = sheet(1080*px, 1350*px, film=30)
v    = f.add(view(light, at=HAND.spot, across=31*mm * (1.1/31)**t))
v.into(near, between=(1.25, 0.62), inside=HAND.circle)                          # source px a film px: HAND
f.bar(v)
```
</details>

### 5. Two wings, one behind the other, taken apart
![Left: two overlapping dragonfly wings. Middle: the near wing taken away. Right: the far wing taken away](agent-toolbox-3/gallery/two-wings.jpg)

The wings overlap, and no plane shows one without the other. The program finds two depths at each place,
then asks which two layers, blurred as this lens blurs, explain all the planes at once. *Mixed. The empty
ground is drawn.* \
**By hand:** both wings' outlines; the two planes at which the search for the surfaces begins; the rule that
gives the haze to one wing. \
*Wrong here:* rings, ghosts and holes round bright glints, and a fifth of a far rib stays in the near wing.
A study, not a print. *Needs:* the port for own sums.
<details><summary>The program (SKETCH after stack-space/unmix.py and wings.py, 250 lines)</summary>

```python
front, back = surfaces(contrast_by_plane, start=HAND.planes(110, 85))           # smoothed, then refined once
a, b = sums(unmix, surfaces=(front, back), disc=0.434*px)                       # a plane; measured
a, b = haze_to(b, beside=HAND.outline_far)                                      # a rule, not a finding
picture = where(HAND.overlap, b, light) * HAND.outline_far                      # the middle panel; a, the right
```
</details>

### 6. Even light, and then another lamp
![Left: as captured, with white streaks. Middle: even light. Right: low light from the left](agent-toolbox-3/gallery/low-light.jpg)

First the lamps' streaks come off along the form of the body and the legs come up. Then a low evening light
is laid over it, with the shadows that the animal's own shape throws. *Toned:* no light is added, and each
pixel keeps its colour. \
**By hand:** the lamp, of course; and one number on which every shadow rests, how high a plane is, in cells
of 16 px. It was typed (1.6) and is ASSUMED. \
*Wrong here:* a green fleck beside the right claw is the animal's own glow, lifted by the evening-out.
*Needs:* the gain port, to stand under Develop's own curve.
<details><summary>The program (RETOLD from form-and-light/moved.py; the first four lines also ran as a text, on other pieces)</summary>

```python
f    = form(depth, plane=1.6)                                                   # HAND: cells of height a plane
l    = smooth(stops(light), 9*cell, inside=f.animal)                            # the light that fell there
hot  = high(smooth(stops(light), 1.8*cell, inside=f.animal) - l - 1, 0)         # the lamps' own broad patches
even = clip(measure(l, where=f.animal) + 1 - l, -6, 5) - hot
lamp = f.toward(74, 165) * reach(f, (74, 165), soft=0.2) + 0.05 * reach(f, 'sky')
picture = gain(light, even + stops(lamp / mean(lamp))) * f.animal
```
</details>

### 7. Focus, chosen after the capture
![Left: today, everything sharp. Middle: the eyes sharp, the wing cases melting. Right: the glitter turning into rings of light](agent-toolbox-3/gallery/focus-chosen.jpg)

One capture, two photographs, both without the restoration. In the second the eyes and the front edge of the
shield are sharp. The rest of the shield, the wing cases, the snout's tip and the antennae melt. Close up
(right) the glitter opens into small rings. No blur was computed. The stack holds each scale out of focus,
and the program asks for that plane. *Chosen, by one map from outside.* \
**By hand:** the wish itself. It lives in a map, FOCUS: four numbers a place, made by a script
(`stack-space/fields.py`) from three typed numbers and the depth. \
*Wrong here:* at screen size a computed blur looks nearly the same. *Needs:* the fold port. **No switch can
make this picture:** the wish is different for each photograph.
<details><summary>The program (RAN AS PRINTED; one designer's text in another designer's port)</summary>

```wgsl
// scratch build of the engine; stack-space/programs/focus.wgsl, but for its comments. Handed in: FOCUS
fn bell(h: Here) -> f32 {                       // FOCUS: the plane to take at each place, and how many
    let d = (f32(h.plane) - field(FOCUS, 0u, 0u, h.x, h.y)) / field(FOCUS, 0u, 1u, h.x, h.y);
    return exp(-0.5 * d * d);
}
fn vote(h: Here, w: f32, detail: f32) -> f32 {  // where it shall be sharp, the engine's own choice counts
    return w * bell(h) * step(0.5, field(FOCUS, 0u, 3u, h.x, h.y));
}
fn share(h: Here) -> f32 { return bell(h) * field(FOCUS, 0u, 2u, h.x, h.y); }
```
</details>

### 8. Scratches that today's picture had lost
![A dark shell beside its glare, 400 px at full size. Top: today; one captured plane. Below: the program; a rule that Strehl already has, switched off](agent-toolbox-3/gallery/into-the-glare.jpg)

Black shell beside a bright ridge. One captured plane (top right, in its own tones) shows fine scratches.
Today's picture (top left, with the restoration; without it, much the same) shows flat patches. The program
(below left) turns each *plane's* own glare down before the planes are mixed, and the scratches are back.
*Toned.* \
**By hand:** the width and two numbers. \
**But a switch does it too, and keeps the tones.** Below right is the haze rule, which main already holds,
off by default. Likeness of the fine detail to that plane, on the 110 rows of this crop where today's
picture is flattest: today 0.73, program 0.89, haze rule 0.87, with its contrast floor 0.87. On the crop's
upper 280 rows: 0.83 (0.81 without the restoration), 0.92, 0.89, 0.90. With the plane moved aside, 0.07 at
most. On those 280 rows the rule's broad tones lie three times nearer to the plane, 0.13 stops off against
0.39 (MEASURED by a review). \
*Wrong here:* the program lifts the black ground and stains it. It ran without the restoration. The rule has
faults too: it adds green patches (below right, centre). That panel is the rule without its floor; the floor
dims most of them. This is one place on one beetle; the rule's own record covers eight subjects.
<details><summary>The program (RAN AS PRINTED)</summary>

```wgsl
// scratch build of the engine; engine-ports/programs/even.wgsl, but for its comments
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> {
    var sum = 0.0;                              // the plane's own light round this place
    for (var y = -10; y <= 10; y = y + 1) { for (var x = -10; x <= 10; x = x + 1) { sum = sum + green_at(h, 2 * x, 2 * y); } }
    let mean = max(sum / 441.0, 0.0);
    return rgb * 700.0 / (mean + 200.0);        // a plane that is bright here is turned down
}
```
</details>

### 9. Every pit a pearl
![Left: the sharp stack. Right: each glint opened into a round disc of its own light](agent-toolbox-3/gallery/pearls.jpg)

Each glint on the shield is laid back over the sharp picture as the disc that the lens drew of it twelve
planes behind the shell. Many lie beside their pit and not on it. *Chosen by plane, then added up: toned.*
No blur was computed. \
**By hand:** how far behind, how strong, and which sizes count as a disc. *Needs:* the fold port, or a
script over the placed planes.
<details><summary>The program (RETOLD from material/pearls.py)</summary>

```python
back    = smooth(depth, 0.2*mm, inside=subject())                               # the shell, without its hairs
discs   = between_planes(back - 12)                                             # HAND: 12 planes behind it
pearls  = things(discs, size=(40*um, 700*um), longest=3, over=1.3)              # HAND; 6,120 round discs
picture = light + 1.5 * pearls.light                                            # HAND: 1.5
```
</details>

### 10. Paint a highlight, and ask where the lamp would stand
![Left: a white stroke painted on the wing case. Right: what the lamp it names would do](agent-toolbox-3/gallery/named-lamp.jpg)

You paint where you want a long reflection. Each place under the stroke faces some way, so it names the
direction its light must come from. The answer: "zenith 47, azimuth -15, about 23 degrees across", and what
that lamp would do to the whole shell, wanted or not. *Added:* a preview, never exported as a photograph. \
**By hand:** the stroke, and the shell's colour at four angles, two of them guessed. The beetle's own light
was calmed first. \
*Not yet earned:* only 27 % of that lamp's light falls on the stroke, and nobody has moved a lamp to check.
Four test frames would (section 7). *Needs:* no port for the preview.
<details><summary>The program (RETOLD from form-and-light/paint.py)</summary>

```python
f      = form(depth)
stroke = trace([(300, 330), (306, 400), (308, 470), (306, 540)], width=14, snap=False)    # HAND: cells of 16 px
to     = f.mirror[stroke]                                                       # one direction for each place
glow   = shine(f, lamp=to, colour=HAND.four_angles)
ask('move a lamp', to=mean(to), width=spread(to), shows=calmed(light) + 0.06 * glow)
```
</details>

### 11. The antenna that the frame cut off
![Left: a jewel beetle's head with two antennae. Right: the same in grey, the added part in amber](agent-toolbox-3/gallery/antenna.jpg)

The frame ended 119 px into the left antenna. The rest is the animal's own right antenna, mirrored and laid
at the joint both share. The amber is made by the same step that lays the part. *Drawn: 2.12 % of the lit
pixels.* \
**By hand:** the outline of the right antenna, 25 points; the two joints; the axis at each. \
*Not known:* how the lost part was really bent. *Needs:* a layer in Develop, and a wider canvas.
<details><summary>The program (RETOLD from drawing/antenna.py)</summary>

```python
whole   = [(8748, 4600), (8790, 5040)]                                          # HAND: its joint, and the axis
stump   = [(7752,   92), (7674,    2)]                                          # HAND: the same joint, cut off
part    = light * outline(HAND.polygon_of_25)
wide    = view(light, grow=1300*px, ground='black')
picture = wide + move(part, whole, stump, mirror=True, scale=0.963, stands_in=True)       # 0.963: measured
```
</details>

### 12. On paper, with its own shadow
![A blue-green weevil standing on pale paper with soft shadows](agent-toolbox-3/gallery/on-paper.jpg)

The feet touch the paper and the knees stand above it, because the shadow is thrown by the measured height
of each place. *The sheet and the shadow are drawn. The animal keeps the capture's own light.* \
**By hand:** three black joints outlined, the paper's colour, the lamp, and the height of a plane, guessed
at 16 px. \
*Wrong here:* no light comes back up from the sheet, and black crumbs hang round the joints. *Needs:* that
height in the depth file, and a true outline of black legs on black (section 7).
<details><summary>The program (RETOLD from drawing/ground.py)</summary>

```python
f      = form(depth, plane=16*px)                                               # HAND: guessed
a      = subject(by='light') | outline(HAND.three_black_joints)
s      = 0.62 * reach(f, 'soft box, upper left', onto='sheet') + 0.38 * reach(f, 'room', onto='sheet')
picture = light * a + (1 - a) * HAND.paper * (1 - 0.86 * s)
```
</details>

## 3. With a master, a depth file and Python, begin like this

This works tonight, with nothing built. A second fresh agent got only this document's draft, one master and
Python. It made a good picture in 64 steps and wrote: "the 24 words themselves added nothing to the
picture." What helped it was the program of picture 3 and the failures of section 10. So this page is for
the next one. `E` is [`experiments/agent-toolbox-3`](../../experiments/agent-toolbox-3/).

1. **Open.** `m = tifffile.memmap('master.tiff', mode='r')`: rows x columns x 3, float, light in proportion,
   BT.709; 1 is the sensor's white, values over 1 and under 0 are real. `result.depth.tif`, written when the
   stack ran with `STREHL_DEPTH_MAP=on`, has two pages, one cell for 16 x 16 px: the plane number (larger is
   nearer) and how strongly that plane stood out. Off the animal, and along every leg, page one is rubbish.
2. **See.** `E/eye-and-hand/agents/no-kit/canvas.py` cuts, turns and scales any part; `look.py` beside it
   shows a crop (copy both to a new folder, with the depth file as `depth.tif`, and write
   `np.save('master.npy', m)` there first). `strehl develop master.tiff --recipe r.json --out d.tiff` gives
   Strehl's own look at full size.
3. **Set the bar.** First make the plain picture: three stops up, highlights down. The second agent evened
   too much twice, and found the plain one better than its first try. Beat it or keep it.
4. **Find the animal** by light and colour. The depth file alone gives wide false rims.
5. **Part the light:** wide differences from fine detail, edges kept (picture 3). Its `edges` is a guided
   filter over about 2 % of the long side, on the logarithm of the light; write your own, the prototype's
   runs only in its session. `high(x, 0)` means: not under 0. Even the wide a little, keep the fine. For
   gold and glitter use a curve of anchors, "this much light shall look this light" (picture 1).
6. **Show what you take before you take it.** Every dust finder here also took hairs, seams or pits.
7. **Mark what you make.** Keep a mask of each filled place. A copied piece is not what lay under the dust.
8. **Look at the file you will hand over**, never at a preview: open it again, cut 400 px at full size from
   three hard places, and shrink the whole. Strehl itself has a fast true look at the whole picture
   (`render_export_preview`, 0.3 to 0.6 s), but no door to it for an agent.

**Not there yet:** a door to the true look; the 24 words as something that runs; planes of a chosen
rectangle on request; any port; handles in the desktop; your picture back in Develop as a layer.

## 4. Why four layers and not a kit

One experiment decided the shape (`eye-and-hand`, 2 and 3; MEASURED). Four fresh agents were told to make an
extraordinary picture, and six judged. Three got a kit of operations, one got picture 1's three files. On
the scarab all three agents' pictures came before one solved from 16 stated values and before your export,
with every judge. Their order among themselves is only 55 to 65 % sure: a slight preference for the agent
without a kit, by judges of the same kind as the makers. And **the comparison with your own develop is not
fair**: yours is made for an HDR screen and was shown as its darker export for an ordinary one.

Of the 88 frictions the agents wrote down, 21 were about *seeing*, 14 about telling dirt from animal, and
hardly any about a missing slider. A better kit did silence two complaints: about colour that no screen
shows, and about facts of the animal. The agent without a kit wrote four of those.

So a closed set of operations is the wrong thing to build. An agent wants the light, a place to compute, and
a fast eye that does not lie. No agent of the experiment had a port, so it says nothing about them. **The
eye matters to you today:** on the black beetle, shown 1,188 px wide, Develop's own quick view of the whole
is 4.9 codes of 255 off the export in the mean, and 1 lit pixel in 100 is off by more than 62 (MEASURED by a
review; the export's own way of resizing is part of it, and a larger window was not measured).

**Under the four layers lies one small grammar** (`language`). Everything is a *field*, a value at every
place, and five verbs do all the work: *compute* at a place, *gather* many values into one, *move*,
*measure* and write the number down, *solve*. Written this way, today's finish and Relief equal the product
in every bit (0 of 3,240,000 and 0 of 2,822,688 values differ; MEASURED). Nothing here is a second Develop.
Develop becomes texts that an agent can open.

## 5. The words

24 words, each with one meaning. **Seven in bold are the first day's:** they need no port. Plain arithmetic
is not counted (`+ * where mean clip high smooth stops outline lines` and all of numpy); `outline` is a
polygon that a hand traced, never a finder. `light` is the finished stack in linear light; `stack('name')`
opens another.

**Where they earn their place:** plates, films and merges. A review wrote ten new wishes in these words, on
paper, and there the text was clearly shorter than arrays. **Where they do not:** a tone on a place. There
the place is the work, and numpy is as short. Three wishes cannot be said at all: *the same look on seventy
animals, and each still itself* (no word holds a set); *as big as an elephant* (no word for air and
distance); *the pits as a landscape at dusk* (`form` sees nothing smaller than 16 px).

**One dialect:** the one below. Picture 3's `w.light`, `w.handle(...)` is the prototype's own spelling, and
it goes. `wgsl` is the card's language, inside `fold`. In the table stand first the eye (3), the fields (4)
and the ports (5). *State:* **tonight** (works, with the file named); **script** (somebody's research script
with its own paths; it must be adapted); **port** (needs an engine change). Files lie under `E`. *Cost:*
instant; region (under a second); picture (seconds); render (reads the stack); retake.

| Word and call | Its one meaning | Cost; honesty | State |
| --- | --- | --- | --- |
| **`look`**`(picture, at, zoom, over=mask, beside=other)` | Shows a place, a mask over it, two states side by side. Says *quick* or *true* | instant, true more; none | tonight as a crop viewer: `eye-and-hand/agents/no-kit/look.py`. *True* exists inside Strehl (`render_export_preview`) and wants a door |
| **`measure`**`(field, where, part=0.5)` | One number read under a mask, **written down** so that it stays when something else moves | region; none | tonight: `np.percentile(v[m], 50)` |
| `handle(name, value, clock=None)` | A number that a person or a clock may turn | instant; none | script: `language/session/` |
| **`field`**`(name)` or `field(name, array)` | An array out or in. Out: `light`, `depth`, `trust` (the depth file's second page), `noise`, `planes` of a rectangle, `winner`. How sure the *merge* was is `sure`, in Part two | instant to region; what the code declares | tonight for the first three: `tifffile`. `planes`: script. `winner`: port |
| **`subject`**`(by)` | The animal's mask, by light or by sharpness | picture; none | script: `outline()` in `no-kit/beetle.py`, `language/looks.py` |
| `form(depth, plane)` | The depth as a smooth surface: height, facing, mirror. **One value for 16 x 16 px** | picture; none | script: `form-and-light/form.py` |
| `ruler(view)` | µm a pixel and a plane, each with its error | instant; none | script: `plate-and-motion/weevil.py`; wants one slide |
| `fold(light, vote, share)` | The stack made into a picture by three small functions: change a plane's light; which planes draw this place at this size of detail; who fills in where nothing is sharp | render, or a window in half a second; chosen by `vote` and `share` alone, toned or stronger with `light` | port. Slowly, in Python: `stack-space/weave.py` |
| `sums(program)` | A few running sums of one's own over the planes, finished once | render; mixed | port. On crops: `stack-space/unmix.py` |
| `move(light, from, to` or `onto, stands_in=False)` | Reads light from another place: a turn, a viewpoint, a match of two stacks, a part | instant, in the fold a render; moved, or **drawn** when it stands in for a lost part | script: `plate-and-motion/turn.py`, `regclose.py`, `drawing/antenna.py` |
| `gain(light, stops)` | Lighter or darker by stops, one factor for all colours, **before** Develop's curve | instant; toned | tonight: `light * 2**stops`. In Develop: port |
| `medium(screen or paper)` | Bends the brightest light and purest colour into what it is shown on: always rising, never cut | instant; toned | script: `tone-and-colour/kit.py` |
| **`like`**`(yes, no)` | A few touches in, a mask of places like them out, with its reasons in words | picture; none | script: `material/like.py`, takes any array |
| **`things`**`(field, size, longest, over)` | Every bright pit, scale, flake or glint as a thing: size in µm, light, colour, edge. Finds nothing dark | picture; none | script: `material/tree.py` |
| `sizes(light, by)` | Light taken apart by the size of its detail; the parts add up again | instant; none by itself | script: `sieve` in `tone-and-colour/kit.py` |
| **`aim`**`(goals)` | A solver for wishes ("skin at lightness 12, mirrors brightest"). Names the wish that cannot be met | a second; toned | script: `solve` in `tone-and-colour/kit.py`. **No agent's finished picture used it** |
| `hue(light, toward, where)` | Turns or enriches colours | instant; toned | script: `no-kit/tools.py` |
| `reach(form, lamp, onto)` | What a lamp or the sky can see past the animal itself | region; none, on a sheet drawn | script: `form-and-light/form.py` |
| `shine(form, lamp, colour)` | What a mirror-like shell would send to the lens from a lamp you choose | region; added | script: `form-and-light/scene.py` |
| `trace(points, width, snap=True)` | A line through typed points; `snap` puts it on the nearest vein or hair | instant; none | script, not used in the gallery |
| `fill(light, hole)` | Covers a hole with grain from near by, on the light of this place. Keeps what it took off | region; drawn | script: `drawing/quote.py`, `material/fill.py` |
| `view(picture, times` or `across)` | A picture through a frame, at "ten times life size" | region; none | script: `plate-and-motion/sheet.py` |
| `sheet(width, height, film=None)` | Views laid out: a sheet of variants, a plate, a film. Marks hang on the animal, not on the page | picture; marks drawn | script: `plate-and-motion/sheet.py` |
| `ask(what, shows=None, instead=None)` | A request that a person or the rig can act on (section 7) | retake; none until answered | tonight: a sentence and a picture |

**One worked `look`.** `look(picture, at=(4900, 6700), zoom=1, over=subject(), beside=plain)` would answer
with one image, two crops of 400 px side by side with the mask's edge in red, and one line: *true, 400 of
9504 px, 3 stops up, nothing drawn here, darkest animal 4, ground 0*.

**Two things that a table cannot say.**
- `trust` is not truth. On a shiny shell the depth from the odd planes and from the even planes agree at
  0.98 and are both wrong, since a glint focuses at the image of the lamp (`form-and-light`, 4; MEASURED).
- **Goals beat settings, and still do not make a picture.** Every solve protects only what it names.

Old names, proposal 2's ten decisions and more pictures: [decisions and
names](agent-toolbox-3/decisions-and-names.md).

## 6. What the agent would type, and what you would see

**Python, or whatever it likes.** The words would not calculate. They would write the steps down, and a
session that stays open would run them natively, only for the rectangle on the screen, at the size it is
shown. A fold program is a few lines in the card's own language, compiled before it runs. An agent's own
numpy goes through `field`, out and in. When a word is not enough it opens the word, or leaves it.

**You would see a tool.** Beside the picture stand its name, its handles, its honesty word, and what it asks
the world for. An agent may open any tool as text.

![The jewel beetle beside a drawing of its tool: five handles, Even, Crisp, Flash, Level, Top](../../experiments/agent-toolbox-3/language/pictures/jewel-panel.png)

*A drawing of the panel, not a working screen.*
- **Turn a handle, or paint.** A number in the text changes, or a field. Nothing else does.
- **Point and say.** "Darker here." The prototype can already read a program backwards: at a clicked place
  it says how far each handle moves it (`language`, *The hardest unknown*).

**When you come back after a night's work.** You would need to see what changed, not read a text.
1. One line first: "Since you last looked: two pictures, five steps, 0.8 % drawn." Then the picture as you
   last saw it and as it is now, the same place in both. One key flips between them.
2. The three places that changed most, at full size, without your having to search.
3. The steps as sentences ("the mirrors were evened by half"), each with its switch and its handle. Switch
   off what you dislike and keep the rest: half of a night's work can stay.
4. What was drawn in amber, and what was taken away as dust, on one key.
5. **Back** is one step, or the picture as you left it, or the plain stack. Every version you have seen
   stays by name. Nothing the agent does can touch the stack or your own Develop settings.

## 7. You and the rig are in the program

A program can want something that no plane holds. Then it runs on a stand-in, says so, and turns the hole
into a request that a hand or the rig can carry out, with a picture of what it would buy. When the frames
arrive the same text runs again and the stand-in is gone.

```python
glow = ask('a stack with the lamp at zenith 47, azimuth -15', instead=shine(f, lamp=(47, -15)))
```

| What a program finds missing | What it asks you for | What you get |
| --- | --- | --- |
| Nobody knows the size of a pixel here | **A slide, once**: one frame at each of five focus positions | A true scale bar on every past and future stack of this lens. The best trade in this proposal |
| A painted highlight has no lamp | **Four frames** of one plane: lamp A, lamp B, both, A moved 20 degrees. The patch must land within 15 degrees of the prediction | After that `ask` may name lamp places. Before it, picture 10 is a toy |
| The colour by angle is a guess | **A steel ball of 2 to 4 mm** beside the animal and one lamp at three heights: 36 to 72 frames | Shell told from dust by physics: the shell's colour moves with the lamp and the dust's does not |
| Black legs on a black ground have no outline (two notes met this separately) | **A lit sheet behind**, front light off, a few frames | Paper, a turn, a card in the hand: every ground that is not black |
| Light chosen after the capture | **The same stack under a second and third lamp** | A fader for each lamp, and true fine relief |
| A soft front, a cut antenna, dust | 12 planes before the first; the frame shifted; a puff of air and the same planes | The drawing goes away by itself |

**Draw it now, photograph it later.** The mask of what was drawn is itself a request: the list of places
where a frame is missing. When the frames come the program asks the planes first, finds an answer, and draws
nothing there (`drawing`, 3.6; not built). A torn wing stays amber for ever, and that is right. Every
request waits for your word. It also works with no rig: it is a sentence and a picture, and any camera can
answer it.

## 8. Honesty and undo

**Seven words**, weakest first. A picture carries the strongest one in it, with its share.

| Word | It means |
| --- | --- |
| **captured** | Light as the camera recorded it, at this place, in this stack |
| **chosen** | A mean of light captured at this place, where **the planes themselves** decide which counts: by sharpness, depth or lamp |
| **toned** | That light made lighter, darker or another colour, by handles, by a soft stroke of a hand, or by a map computed **from this stack** |
| **mixed** | Light of several places joined or parted: blur, sharpening, the restoration for the lens, two wings told apart |
| **moved** | Captured light shown at another place than it was seen, or taken **from another stack, which is then named** |
| **added** | Light computed from the animal's form that no lamp threw |
| **drawn** | Shape that no plane shows, made or borrowed: laid in as light, **or as a choice of planes, or as a gain**. Also a part of the animal, or a thing beside it, taken away |

A review tried to cheat the first version of this table and succeeded. A honeycomb made only by weighting
planes counted as *chosen*. A model's eye laid in as a gain counted as *toned*. Another photograph's eye
counted as *captured* in the prototype. By the table above they are *drawn*, *drawn*, and *moved, from
another stack*.

**What the machine can know is less.** Of a field that comes back from an agent's own code it knows nothing
but what the code declares. So it would never judge such a field. It would **name** it, beside the word:
"*chosen, by one map from outside, painted, detail down to 8 px*". It can list which arrays came in, from
whom and when; which stack each light came from; how many stops a gain spans; how fine a map is; and how
many places lie outside the range of their own planes. The honeycomb would then read *chosen, by one painted
map*, and a person asks. Light that nobody declared counts as *drawn*, the strongest word, until somebody
argues it down.

**What does not hold: a machine that finds the word by itself.** A rule for that exists in the prototype. On
three programs of other designers it was **wrong all three times**: it said *drawn*, *moved* and *added*
where the designers say *toned* (`language`, *Other designers' programs*; MEASURED). It follows arithmetic,
not light. So the machine would propose a word, the agent or you may correct it, and both stay written down.

**What this design does claim is narrow: two steps mark themselves.** `fill` lays its light through a mask,
and so does `move` when it is called with `stands_in=True`. That mask is the mark; the amber in picture 11
was made so (`drawing`, 2). A `move` without that flag cannot be told from a turned beetle. All of this
tells an honest worker what was done. It guards against nobody.

**Undo and memory** are one thing: the text, its fields, the stack, the recipe it was merged by (Part two,
section 4) and the version of the engine give the picture again, at any step.

## 9. Sharing: up, and in

**How good work would travel.** A program that made a good picture is kept with the photograph and offered,
as a tool, on the next animal. It asks main first: picture 8's program found what a rule there had found
already. What helps climbs the one ladder of [Part two](2026-12-agent-toolbox-3-part-two.md), section 5.
The three steps here only say who else gets it: the first is its rungs 1 and 2, the last its rungs 3 and 4.
1. **Yours.** It runs on your stacks at once. You see it on and off, on every animal it meets.
2. **Others'.** When it has helped on animals of the same kind and its harms are known, the agent speaks
   once: "On smooth shells this helped four times and harmed none. On rough ones it harms. Offer it for
   smooth ones?" Where another person's agent would find it, a folder in the public repository or something
   else, is not decided.
3. **The engine's.** When a program shows a fault of Strehl itself, it goes upstream as a contribution.
   Behind the question lie: the text; finished pictures at full size, the bad ones too; a few planes cut
   small, shown to you as the exact pixels that would leave; a review by an agent that did not write it; a
   scan for paths, names, serials and places; the statement that no forbidden source was opened; the
   licence. You press *Send* or *No*. To become a default it must then meet the project's own rules 51 and
   57 (section 12), like any other change.

**What you would see when a stranger's program arrives with a stack.** The pixels it came with, at once,
marked *his claim*. Nothing runs. Beside them one sheet: who signed the text, by the name *you* give him;
whether this Strehl has seen that key before; what the program is for; which arrays it brings; its handles.
- **Any program waits for one press, "Trust the author"**, asked once for each author. Python can reach your
  PC. A fold program cannot, but it can spoil the merge's memory and stall the card (section 10). It may run
  unasked only when every new text is timed on a small window first and the guard is a real one. The same
  name with another key asks again, loudly. The same sheet takes trust back.
- **The signature lies over the text and its arrays.** A changed letter breaks it. It cannot say that the
  author is honest, or human.
- After your agent has read a stranger's words, a program it writes waits for one yes. He may have talked it
  in.

All of this is taken from proposal 2 (its sections 4 and 7), without its scores. None of it is built.

## 10. What does not work

Said once, plainly. Each line is a result, not a plan.

**The whole**
- **On three of six animals today's Develop is as good or better**: the green-gold scarab, the weevil and
  the first jewel beetle. It has more contrast and richer colour (`tone-and-colour`, 4.5). The black beetle
  is where the gain is large.
- **The best develop by hand keeps more structure in the mirrors** than the solved picture
  (`tone-and-colour`, 4.1), and 0.18 % of that picture's ground is not black.
- **No HDR picture of this round has been seen on an HDR screen.** The prototype also clips to the colours
  of an ordinary one, its HDR file included (`tone-and-colour`, 4.4 and 4.6).
- **The port's whole pictures are not today's quality.** They ran with the restoration off, and picture 8's
  program lifts the black ground three times, 1.2 stops nearer to the body (MEASURED by a review). Your rule
  is exact black.
- **All agents' pictures are weaker at full size** than as a whole. None should be printed large as it is.

**The form and the material**
- **Fine relief from the stack's depth is wrong on a shiny skin.** Smooth forms only, until there are three
  lamps.
- **The predicted reflection is only partly a test.** On the shield, where nothing was fitted, it hardly
  beats its mirror image: 0.819 against 0.786 (`form-and-light`, 4). Facing explains the light of three
  animals in five.
- **Turning the beetle moves its shine wrongly.** Matt scales forgive it; a mirror would look painted on.
  When a lamp goes round instead, the flashes stand still.
- **Dust picked thing by thing on the scarab took the eye, hairs and pits too.** 25 touches did not cure it.
  In one plate a true glint went with the dust. Nothing here tells dirt from animal by itself.
- **What lies under dust is invented.** A fibre on the shell leaves no answer for 95 % of its band in any
  plane (`drawing`, 4). No mend is a reconstruction.
- **Captured blur looks nearly like computed blur at screen size** (`engine-ports`, 4.1). [The real
  discs](../../experiments/agent-toolbox-3/engine-ports/pictures/sheet-whole.jpg) show at full size. A stack
  that stops at the animal holds no planes to blur its back with.
- **Two more failed:** "less glare" by choosing the darkest planes (`stack-space`, 5), and an outside model,
  which drew some other dragonfly's wing (`drawing`, 5). The terms of such models' training pictures are not
  checked, and none is proposed.

**The tone and the edge**
- **A picture solved from a table of stated values came last** of the agents' with every judge. One
  lightness for all animals gave a dull weevil and milky wings.

**The words and the merge**
- **The fold in stops is not a repair yet.** At six hard places it keeps far more detail (0.81 to 0.97 of
  the best plane's; today's fold 0.63 to 0.95). It is also too *bright* beside flashes: in the worst crop 18
  % of small blocks are brighter than in any plane (`language`, *What was measured*; one beetle).
- **The port had a fault that its first control missed.** A long stack is folded in two pieces, and the sums
  of `share` were lost after the first: [red and yellow
  patches](../../experiments/agent-toolbox-3/engine-ports/pictures/port-fault.jpg), first blamed on the
  program. Mended, every comparison came out equal, and the fault put back on purpose was caught
  (`engine-ports`, 5.1). Rerun by a second build: the same bytes.
- **The port's guard is not a guard.** A review walked past it (MEASURED). Two texts overwrote the fold's
  own memory, one read the engine's tables, and one returned a huge number that left half a window not a
  number. A very slow text would make Windows reset the card for every program on the PC (ARGUED, not
  provoked). It will do for your own agent, which has no motive, and for nobody else.
- **A lantern under the beetle failed.** Lighting the deep planes six times also lit the wide blurred discs
  of the two big glints: a halo, and red legs. Mended, it kept a stain, and a plain gain by the depth map
  was cleaner (`engine-ports`, 4.3).
- **"Only the hairs glow" failed in the port.** A plane is not a layer: the plane that holds a hair also
  holds the shell behind it, out of focus.

## 11. Speed

If an idea costs a minute, an agent tries ten. If it costs a blink, it tries a thousand. Every time below
was taken on a busy PC, for orientation. None is a rule 51 timing.

| What | Time | Conditions, note |
| --- | --- | --- |
| Turn a handle, 1600 x 1000 px at full size | 26 ms on the processor, 16 ms on the card | Picture 3's program, measured by a review; *quick*, at quarter size, takes as long |
| **A true look at the whole**, 1188 x 792 px | **0.26 s**, 0.6 s with Relief; a program 0.6 to 1.4 s | Strehl's own export function on 60 million px (review). The program's figure lacks the export's resizing and sharpening |
| A kit's quick view, and its true one | 0.5 s, 12 s | Python, whole picture (`eye-and-hand`) |
| The scarab agent's one try of a grade | 42 s, later 13 s | its own Python (`eye-and-hand`, its log). "The biggest drain of all" |
| `aim`; `things` | about 1 s; about 20 s (DERIVED from 3.4 s for 11.6 million px) | on a sample (`tone-and-colour`); a whole picture, one thread (`material`) |
| The stack made small, all 796 RAWs; a fold of those 199 small planes | 115 s, once; 26 s | 1080 x 1350, six threads, 1.35 GB (`plate-and-motion`) |
| A fold program in a whole render, 131 planes | 6.3 s longer in the one traced pair (56.4 against 50.1 s); 5.8 s of it was waiting for files, 0.5 s is left | Working programs lie on the slow side: 50.8 to 85.3 s against 45.6 to 53.6 s without. Card 5.1 GB, about 80 MB more with `share` (DERIVED); PC memory 26 to 31 GB either way (`engine-ports`, 5) |
| A changed fold program checked, compiled and ready | 0.13 s | the same (`engine-ports`, 5) |
| That program over a kept window: 131 planes, 1536 x 1536 px | 0.45 to 0.65 s | without a program 0.40 to 0.50 s; the window takes 28 MB a plane, 3.7 GB on disk. **It differs from the render by 13 % rms**, so it is a *quick* look |

**Unmeasured:** `sums` inside the engine; what the haze rule costs; anything on a quiet PC.

## 12. Build order

Ordered by what you see soonest. Times are guesses (ARGUED). When there is an hour at the rig: the slide
first, then the four lamp frames, the lit sheet behind, the steel ball. **How anything ships:** every step
sits behind a switch that is off, and off gives today's bytes. Before its code enters the engine its gain is
shown at native size in a finished picture at your settings (rule 57). Before it is on by default its time
and peak memory are measured before and after on a typical and a worst stack, on a quiet PC, with both folds
(rules 51 and 53).

### First: no port, and beside it Part two's window

Part two's first piece is engine work, and starts at the same time as step 1.

| Step | You see | On | Time | From you |
| --- | --- | --- | --- | --- |
| **1. An agent develops your next stacks from the linear master**, by the page in section 3, with your Develop beside it | Two or three finished versions. An HDR one only after you have seen one on your screen | the scarab, the black beetle, the next one | a day each | One word: which would you keep? No judge here could answer that |
| **2. The haze rule with its contrast floor**: built, reviewed, off. **Not fit to switch on for everybody yet**; one animal's recipe may hold it, marked *not cleared* | The scratches of picture 8, on dark shells and wings; a few false green patches stay | eight subjects tested, a gain on six | owed first: the processor's fold on a stack with an exposure ladder, which must give the card's bytes; the timings | Your look at three animals, then one yes |
| **3. The true look**, handed to the agent: a function that exists, with a place and a mask | Nothing yourself; the agent stops guessing. It meets the largest group of frictions, 21 of 88 | every animal | days | |
| **4. The black beetle at full size**, by picture 3's program | Skin four times higher than three sliders bring it, with flatter mirrors | the black beetle | days | Pick one of four moods |
| **5. The drawer**: all beetles at one true scale | A poster that grows by a line for each animal | three now, and each new one | days | **The slide** |
| **6. Pearls**, four shots a plane and full size, read plane by plane | Picture 9, better | the black beetle | days | How far off, how strong |
| **7. Another distance**: the same capture from further away, from closer, and as a stereo pair | [The weevil, three ways](../../experiments/agent-toolbox-3/stack-space/pictures/weevil-distance.jpg) | any kept stack | days; it runs today, by the placement file | |
| **8. The dust line**: name a fibre, it is gone, grain and all | Clean shields without sixty heals | every animal | days to weeks | |

### Then: the words run

**9. The session.** A small evaluator exists and runs the grammar, on the processor and on the card, with
today's finish inside it (`language`, `session/`). Three other designers' programs gave their pictures back
in it on test pieces, never more than 1 code of 255 apart (MEASURED). **A test comes first:** a fresh agent
with steps 1 and 3 alone. Only if the words promise more than that are they made to run: `like`, `things`,
`form` and `fill` from the notes' scripts, with one way to load a picture; handles in the desktop; programs
saved with the photograph. *Time:* weeks. *You see:* the `RETOLD` programs become tools you can turn. If
not, keep the eye, the fields and the ports.

### Then: the ports, by what they unlock for how little

| Port | Unlocks | You see | Size | Must be measured first |
| --- | --- | --- | --- | --- |
| **10. The fold program**: `light`, `vote`, `share`, and fields by name | Focus as a choice, a glow of captured light, pearls in one render | Picture 7, on a four-shot stack, on the card, restoration off | The prototype: about 80 lines in the engine's files, 780 new | That it runs with the haze rule. That restoration and glint layer obey the vote: **the larger half of the work**. That every new text is timed on a small window and refused above a ceiling, with bounds checks on. A program that lifts a plane lifts its noise, and the noise gate is not told |
| **11. The window**: the placed planes of a rectangle kept, the fold run again on them alone | Trying an idea on the *stack* as fast as on a picture | A depth of focus that answers while you turn it | 12.6 MB a plane for 1024 x 1024 px | How far a window is from the full render: 13 % rms in the scratch copy, which left out the noise floor and the glint layer, among other things. Part two, section 3, says what must be carried over |
| **12. A gain, a mask and a layer inside Develop**, before its tone curve; a drawn-share page beside the light | `gain`, `medium`, `fill`; pictures 6, 11 and 12 under your own Develop | White placed by the animal; the dust line; an outline that shows black legs | A mask is 60 MB at 8 bit | Off equals today's bytes; preview equals export |
| **13. Several pictures from one pass** | Sharp, soft and glowing versions, all in register | A sheet of six looks from one reading of the files | 3.6 GB on the card each, about 11 ms a plane | That two more fit beside the restoration: about 16 of this card's 32 GB (DERIVED); not on a card of 12 |
| **14. Own running sums**; **15. placement as a field** | `sums`; a turn, a hair laid straight | Picture 5 on a whole wing; a beetle that turns, made by the fold | For picture 5 about 2 GB, and a new kernel; a few kB a plane | How much of each layer is truly known; the lens's own limit, past which a scale becomes a streak |
| **16. A pass number on every plane** | Lamps and exposures as faders after the capture | Light painted at night over the lamps you had | The extra planes' decoding, and your night | The four lamp frames first |

**What a port is for.** Not for picture 8: a switch does that. It is for a wish that belongs to *one
photograph*: sharp here, melting there. A switch, even one that a recipe sets for one
photograph, is the same rule at every place in it and cannot hold such a wish.
The finished stack cannot either: its light out of focus is gone. If you want picture 7 soonest, step 10 can
go before step 9. **Its first step on the bench, days.** The prototype's patch no longer applies to today's
main. It refuses to run beside the haze rule (both use the same binding on the card), on the processor's
fold and on stacks of one shot a plane, and it refuses `share` while the restoration is on. Until that is
mended, a recipe that asks for both is refused in plain words. So: build the
port again on the engine as it then stands, with the haze rule; then picture 7 on a second animal, with a
black ground. The same picture with the restoration on is the larger half of the work, and not days.

**What stays shut, on purpose:** the noise model, the join of the short exposures, the restoration and the
glint layer. No guest's code runs in them. Strehl's own code there must learn to obey a program's vote.
**What may be kept of a stack:** never the whole; all 199 placed planes are 144 GB. A program may keep one
window of about 2,000 px square while the picture is open (about 10 GB for 199 planes, DERIVED), or one
small copy of the stack at film size (1.35 GB for 199 planes at 1080 x 1350), or sums inside the fold. The planes pass one
at a time, as today.

## 13. Known, new, and not known

**Known, and used gladly.** Focus chosen after the capture (Jacobs, Baek and Levoy, 2012). Two layers from
two focus settings (Schechner, 2000). Picture programs (Halide, 2012; Nuke's BlinkScript). Wishes solved for
sliders (Lischinski, 2006). Painting light to find a lamp (Schoeneman, 1993; Pellacini, 2007), and for real
studio lamps the strengths of about 40 fixed ones from a painted target (Anrys and Dutré, 2004). **Edits on
the live view that choose the exposures and the focal stack captured next** (Baek, Pajak, Kim, Pulli and
Levoy, 2013). Captured blur laid behind a sharp subject. Turning a stack by its depth (Zerene Stacker,
Helicon Focus).

**What was not found elsewhere.** The searches were short, over abstracts and pages only, and prove nothing.
Focus, form, light, tone, plate and film as one text over one stack. A hole in a *program*, found after the
capture, that asks a person for frames. A painted highlight that names the *place* of one lamp. The discs of
the glints alone, laid back on a sharp stack. For focus stacks, a film that crosses into a closer one with a
true bar.

**Not known, and worth most to find out:**
1. **Which of these pictures you would keep.** Every judge here was an agent.
2. **Whether a program finds its own numbers on a new animal.** One look saved the green scarab, dulled two
   animals (the weevil was one) and failed on the dragonfly.
3. **How to tell dirt from animal**, by the plane a speck lies in, by a lamp, or by a trained eye.
4. **How wrong the form may be** before light on it looks false. The four frames answer it.
5. **Whether the words help a fresh agent.** The one try so far says no.

## 14. Where it all comes from

Labels: MEASURED (a number from a command named in the note), VERIFIED (read in code or a source), DERIVED,
ARGUED, UNVERIFIED. Unless a line says otherwise, numbers are MEASURED by the author of the note named. Two
reviews read this text against the [nine notes](agent-toolbox-3/) and the scripts: [the
expression](../../experiments/agent-toolbox-3/review/expression.md) and [the
engine](../../experiments/agent-toolbox-3/review/engine.md).
