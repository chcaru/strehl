# The language: a picture is a short text about light

Status: Investigation, round 3 of the agent toolbox, topic 1. 2026-12-23. Author-run prototypes on the
owner's own subjects. No product file is changed. Everything named here is in
`experiments/agent-toolbox-3/language/`; labels and commands stand under *What was measured*.

![The jewel beetle, and the look as a tool with five handles](../../../experiments/agent-toolbox-3/language/pictures/jewel-panel.png)

On the left is the owner's jewel beetle. All of its light was captured. On the right is what a person sees:
one tool with five handles (the panel is a drawing, not a working screen). Below is the same tool as an agent
typed it. The two are one thing: a handle is a number in the text that a person may turn.

| The text (`looks.py`, `opened`), every line of it | In plain words |
| --- | --- |
| `def opened(w, even=0.5, crisp=1.0, glint=0.5, level=0.05, top=0.9):` | The look's name, and where its handles start. `w` is the photograph. |
| `light, m = high(w.light, 0.0), subject(w)` | Take the finished stack's light. `m` is where the animal is. |
| `even, crisp, ... = [w.handle(...) ...]` (shortened here) | These five numbers may be turned by a person. |
| `l = stops(light)` | Measure light in stops, as a photographer does. |
| `k, c = edges(w, 0.02, 1.2, lambda u: stops(u.light), seen)` | Look at patches 2 % of the picture wide. Leave real edges alone. |
| `base = k * l + c` | `base` is the light with its small detail taken out. |
| `usual = w.measure('body', lambda u: stops(u.light), share=0.5, where=lambda u: subject(u) > 0.9)` | Look once: how bright is the middle of this skin? Write it down. |
| `detail = (l - base) * crisp` | What `base` lacks is the fine detail. **Crisp** turns it. |
| `detail = detail - high(detail - 1.0, 0.0) * (1.0 - glint)` | Detail more than one stop up is a glint. **Flash** says how much of it stays. |
| `white = w.baseline['white'] - w.baseline['black']` | How bright the screen's white is, from the render. |
| `wide = (base - usual) * (1.0 - even)` | Large differences of light. **Even** shrinks them. |
| `wide = wide - high(wide - 2.4, 0.0) * 0.45` | The two mirrors shrink a little more, so their own dents show. |
| `new = light * exp2(log2(level * white) + wide + detail - l)` | Put it together, with the skin at **Level**. Each place is multiplied by one number, so its colour stays. |
| `roll = lambda v: 1.0 / sqrt(sqrt(1.0 + (v / (top * white)) ** 4.0))` | Near white, bend instead of cutting. **Top** says where. |
| `return mix(new * roll(greatest(new)), new * roll(new), 0.5) * m` | The hottest cores go half way to white. The ground is exactly black. |

Three words in it are texts too. `seen` is where some plane of the stack was sharp, so a black animal on a
black ground is found without any brightness. `subject` draws `seen` to the picture's edges. `edges` is four
averages. An agent can open any of them, change a line, and see the beetle again in a tenth of a second.

`pictures/jewel-whole.jpg` puts three arms side by side: Develop today, Develop pushed (Exposure +3,
Highlights and Whites -100), and this text. The finish is the same for all three.

## The calculus in two pages

**One noun.** A *field* is a value at every place. Light is a field of three values. A depth map, a mask, a
noise estimate, the gain of a tone curve and a vote for a focus plane are fields of one. A field may also run
along more than the picture's two directions. A stack is one light field that also runs along *plane*. Four-shot
capture adds *shot*, the exposure ladder adds *exposure*, and two lamps would add *lamp*. Such a direction is
called an *axis*.

**Five verbs.** Everything Strehl does to light, and all that was tried here, is made of these.

1. **Compute**: arithmetic at one place. Gain, tone curves, colour, masks from numbers, `where`.
2. **Gather**: bring many values together into one. The chief word is `mean(what, by=weights, over=set)`.
   Its sisters are `most` and `least`.
3. **Move**: read the light of another place, `at(light, dx, dy)`.
4. **Measure**: look once over the picture and write a number, a curve or a small field down.
5. **Solve**: find the field that costs least by a stated cost, for example the smoothest one that agrees with
   the picture outside a hole.

**Three doors.** Light enters a text in three ways only: it was *captured*, it is *drawn* here, or it is *asked*
for (a hole in the text, see below).

**One sentence carries most of it.** `mean(what, by, over)` is one act, and the set decides its name:

| `over` | `by` | What people call it |
| --- | --- | --- |
| the focus planes | how sharp each plane is | the focus stack |
| the places nearby | nearness, or nearness and likeness | blur; cutting by edges |
| the places nearby that count | a mask | filling a hole, carrying an animal's light into its ground |
| two pictures | a mask and its opposite | a layer |
| exposures | neither black nor burnt | HDR joining |
| lamps | what the picture needs there | lighting after the capture |

**Axes can be made.** This is the step that makes the calculus small and strong. `sizes(light)` takes a picture
apart by the size of its detail; *size* is then an axis like any other, and `join` puts it back. Five exposures
made from one picture are an axis. Copies of the picture compressed about levels one stop apart are an axis:
that is all Relief is. One function of a dozen lines, `joined(what, by, over)`, takes a mean size by size. The
same function folds the 131 planes of the beetle (`fold-in-stops.png`, `fold-repair.png`) and joins five made
exposures of it (`jewel-exposures.jpg`).

**A look is a function** from what was captured to light. Looks call looks. A layer, a mask and a preset need no
machinery of their own.

**Seven laws** make a text safe to run on any rectangle, at any size:

1. *Only what is asked for is worked out.* Every verb knows how far it reaches, so the session walks the text
   backwards from the rectangle on the screen. A place never depends on the rectangle it was asked in.
2. *What is wide reads the small picture.* A gather over 2 % of the picture reads a copy just fine enough for it.
   This took a 400 x 400 crop from about 450 ms to about 20 (orientation; the slow arm is no longer in the scripts).
3. *A measurement is written down.* It does not move when something else is edited, and a view and an export read
   the same number.
4. *Lengths are shares of the animal or the picture, never pixels.*
5. *Moves are added before light is read.* Two moves read the light once, and stay sharp.
6. *One plane is held at a time.* A mean over planes is a running sum. No aligned stack is ever written out.
7. *The unit is part of the text.* A mean of light and a mean of stops are different pictures. The largest gain in
   detail in this note came from changing that one word, and so did its worst fault.

**The honesty word follows from the text.** It is not a label that an agent picks. The session reads the steps
(the rule still fails on some texts, see *Other designers' programs*). Worst last:

- *captured*: light as it lies. *Chosen*: a mean over planes with no weight below zero.
- *mixed*: light of several places, or bands added and taken away. *Tone*: one place's light times a number.
- *moved*: read elsewhere. *Added*: light that no gain explains. *Asked*: a stand-in is still in it.
- *drawn*: light made here. The worst word in the text is the word of the picture.

**A hole is a request.** `asked('sharp', stand_in)` reads a field the session may not have. Until it exists, the
look runs on a stand-in and says so. A hole knows its type: a depth map of this picture, a second exposure for
these planes, a retake with the lamp on the left. So a text can be finished before its capture is, and the list
of its holes is the capture's plan.

**What the agent types** is ordinary Python. The operators do not calculate: they write the steps down, and the
session runs the steps in Rust, or prints them as a shader. The steps are plain data, so they can be saved with
the photograph and run again without Python. **What a person sees** is the picture, the name of the look, its
handles, its honesty word, the numbers it wrote down and its holes.

## Where the starting vocabulary is wrong

| It says | What the work showed |
| --- | --- |
| Stack and Field are two things | One. A stack is a field with one more axis. |
| Along is a thing | It is an argument, `over=`, and its best uses are over axes nobody captured. |
| Mask is a thing | It is a field between 0 and 1. It needs no door of its own. |
| Op is one idea | It hides five verbs with different needs. Arithmetic costs nothing, a gather needs surroundings, a measurement needs the whole picture once, a solve needs it several times. |
| Fit is a number put into a look | Right, and it must also be *kept*. An unkept Fit moves the whole picture when a speck is healed. |
| Layer, Look | A layer is `mix(under, over, mask)`. A look is a function. |
| Plate | A move into a larger frame plus a ground. Not a separate kind. |
| Ask | The best word of the list. Made exact: a hole with a type and a stand-in. |
| (missing) | **Unit.** Light, stops, share, places. The missing word that mattered most. |
| (missing) | **Size** as an axis. Without it Relief, the fold and Adaptive look like three inventions. |

## Primitives

Cost: *instant* (under a tenth of a second for a screen), *region* (a region under a second), *picture* (a whole
picture in seconds), *render* (needs the planes), *retake*.

| Name | In and out | What it does to a picture | It needs | Cost | Word |
| --- | --- | --- | --- | --- | --- |
| `compute` (`+ * exp2 where`) | fields to field | tone, colour, masks | the master | instant | tone |
| `mean(v, by, over)` | field, weight, set to field | gathers, see the table above | the set | instant near, render over planes | chosen over planes, mixed near |
| `most`, `least` | field, set to field | grows or shrinks a mask, finds the best plane | the set | the same | as its light |
| `sizes`, `join` | field to fields by size and back | detail apart from form | a margin round the region | instant | none by themselves |
| `joined(v, by, over)` | field, votes, set to field | the best of a set at each size | the set | render, or instant on a made axis | mixed |
| `at(v, dx, dy)` | field, two fields to field | moves, straightens, bends | the reach | instant | moved |
| `measure(v, share, where)` | field to number, curve or small field | nothing alone; it anchors a look to its animal | the small picture, or a lattice at full size | region, once | none |
| `fill(v, m)` | field, mask to field | carries light smoothly over a hole | the small pictures | region | mixed |
| `far(size, what)` | size, look to field | nothing seen; keeps a region cheap | the small pictures | instant | none |
| `handle(name, value)` | number to field | a number a person can turn | nothing | instant | none |
| `asked(name, stand_in)` | name, look to field | a field that may come from a later render or capture | depends on the hole | render or retake | asked |
| `drawn(v)` | field to light | light that was never captured | nothing | instant | drawn |

Two words of the prototype fall short of this table. The prototype records a hole beside the picture instead of
in its word. And it calls any fold in stops *added*, because of the constant that keeps the logarithm finite.

## Compositions

**1. "Show me this black beetle."** The text at the top. *What goes wrong:* the first try left a faint green
border round the antennae. The cause was the edge of the selection: sharpness is known in cells of sixteen
places and spread about 60 places past the outline, and there the look lifted the stack's own green haze.
One more sentence mended it: along the outline, light far under the animal's own (from 2.4 stops, fully at 4) is
ground (`jewel-fringe.png`, before and after with both masks). The ground between the antennae is now exactly 0 at all
1,040,000 places checked at full size. The violet and red edges of the wing cases are the beetle: they carry
structure, and their colour is the captured one (red to green 1.43, blue to green 1.48, before and after). A
faint glow stays beside the brightest bristles. It is as bright as skin, so only the stack can remove it.

**2. "Fold the stack in stops."** Today's fold takes its mean in light. The change is one word (`folds.py`):

```python
def fold(light, votes, into=lambda v: v, back=lambda v: v):
    return back(joined(into(light), votes, PLANES, 7))

in_stops = fold(light, votes, into=lambda v: log2(high(v, 0) + 24), back=lambda v: exp2(v) - 24)
held     = clip_to(in_stops, least(light, PLANES), most(light, PLANES))
```

Beside a flash, the bands of different planes do not add up. In light the sum then falls far below zero, by up to
7,000 counts on this beetle. The engine catches it: no place may leave the range its planes had there. The catch
leaves flat flakes and broken, reddened scratches. In stops the sum hardly falls below zero, so the same catch
(`held`) has far less to do. `fold-repair.png` shows four native crops: the engine, stops, stops held, and a
failed repair. In the third column the scratches come back whole, in their own colour.

*What goes wrong:* stops alone leave green and black shadows; the catch removes them. **What it does not remove is
too much light beside flashes.** In the crop with the deepest pits, 18 % of the small blocks are brighter than in
any of the 131 planes, which a true picture should not be. The engine errs the other way: half of its blocks there are
darker than in every plane. Taking the level from the fold in light instead brings the level down and ruins the
colour (fourth column, violet scratches). This was tried on one beetle.

**3. "Keep every flash as bright as it was, and lift the skin."** (`looks.py`, `lit`.) For a screen with
headroom above white:

```python
lift = stops(opened(w)) - stops(light)
true = ramp(stops(light) - log2(white), -7, 0)          # 1 where light was already at white
return light * exp2(high(lift, 0) * (1 - true)) * subject(w)
```

No slider does this. Exposure +4 makes the skin 16 times brighter and the flashes 16 times brighter too, up to
208 times white. This text makes the skin 19 times brighter and leaves the flashes at 1.02 times what they were
(`jewel-flash.png`, one native crop, shown twice so that the light above white can be seen). *What goes wrong:*
the middle tones pay for it. They are squeezed and look flat, and flaws of the stack show more.

**4. "Join it from five exposures."** `joined` over exposures made from one picture, each heard where it is
neither black nor burnt (`jewel-exposures.jpg`). It gives a crisper, more dramatic beetle than composition 1.
*What goes wrong:* dark rims round the mirrors, and a colder colour where channels clip in the made exposures.

**5. "Relief, but mine."** Develop's Relief is 1,256 lines of Rust. Its picture work is 45 lines here
(`develop.py`, from `remap` to the end), with the same bits. An agent can now change what the sliders
do not offer, for example its weights, its levels, or the field it reads. *What goes wrong:* it builds 2,354
steps, and the product's caching, stopping and strength file still have to live somewhere.

**6. "The same look on the other animals."** Not a letter changed (`others.jpg`). The green scarab gains its
head, legs and tail. The glitter weevil and the green and gold scarab come out *duller* than today: they were
never dark, and `level` was chosen for a black beetle. The dragonfly wing fails: the ground goes grey. None of
the four masters has a depth file, so the look ran on a stand-in that finds animals by brightness, and a clear
wing is no brighter than its ground. The session listed the hole each time (`sharp`). The hole names the cure: one
render with `STREHL_DEPTH_MAP=on`. That cure was not run.
**A text travels; its numbers do not, and its holes must be filled.**

Compositions 1 and 3 rest on a field no tone program has: where some plane of a stack was sharp. Composition 2
changes the inside of a focus stack from outside the program. No stacking program known to the author lets its
user do either; that is ARGUED, not searched to the end.

## What is awkward to say

- **"This scratch."** The calculus speaks of places, not things. One pit, one bristle or one flake has no name.
  Following a line to its end takes steps without a known number, so its reach is unknown and law 1 breaks. It
  needs a door: a hand, or free code, points at the thing and gives back a mask.
- **A small view is not the picture made small.** Averaging and tone do not change places. At an eighth of the
  size, one place in a hundred of this look is 19 or more codes of 255 away from the true picture (today's
  finish: 8). Reading the picture four times finer brings it to 3.3 (today's: 1.5). A session should do that by
  itself when the hand is still.
- **Strokes in order.** Healing after healing after painting is a story. It can be written as nested looks, but
  nobody would enjoy reading it.
- **Anything trained.** A network is one opaque verb, with its own reach and word.

## What was measured

PC: Ryzen 9 9950X3D, shared with other agents while it ran. **All times are for orientation.** The
session is `session/` (`cargo build --release --locked`); it runs on 16 threads and
peaked at 3.0 GB with the jewel master open (`probe-level.py`).

| Claim | Label | Command, and what was found |
| --- | --- | --- |
| Today's finish is a program | MEASURED | `probe-develop.py EXE green-scarab/master.tiff`: 0 of 3,240,000 values differ in bits from `strehl-edit`, without settings and with ten settings at once. With faster logarithms 1.3 and 1.6 million differ, by at most 8.5e-7, so the check can fail. The gamut limit was the product's (1.837). Measured by a text on 63 tiles it came out 1.902, so the product's exact lattice would have to be copied. |
| Relief is a program | MEASURED | `probe-relief.py`, a real master at every eighth place: 0 of 2,822,688 values differ. Relief itself moves values by up to 0.33. Its level, range and exposure were taken from the product, not measured again here. |
| A region is its own size | MEASURED | `make-numbers.py`: a crop asked for alone and inside a larger one, 0 of 480,000 values differ. |
| Speed of `opened` and the finish | MEASURED, orientation | Median of 30. A 1600 x 1000 view with nothing kept 101 ms; with a handle turned 58 ms. A 400 x 400 crop at full size 20 ms; asked again 5 ms. A new process that opens the master needs 1.1 s before its first pixel. |
| The fold in stops keeps detail, and is too bright in places | MEASURED | `make-folds.py` (`folds.txt`), `probe-repair.py` (`repair.txt`), `probe-level.py` (`level.txt`): see below. |
| The calculus says the engine port's programs | MEASURED | `probe-port.py`: see *The same words inside the engine*. |
| Zoom | MEASURED | `make-numbers.py`, one square of 4096 places, today's finish and `opened`. |
| Flash and skin | MEASURED | `make-flash.py`: skin 0.0073 to 0.1423 of white; flash 2.15 to 2.20, greatest 12.97 in both. |
| Black ground, true violet | MEASURED | `make-fringe.py`. |
| Move and solve run | MEASURED | `probe-verbs.py`: a move by whole places gives the same bits as reading there. Two half moves read twice keep 93.4 % of the fine contrast, which is what law 5 saves. |
| The graphics card runs the same steps | MEASURED | See the end of this note. |

**The fold in stops, in numbers.** For windows of 96 x 96 picture places, fine detail (in stops) was compared
with each of the 131 planes, and the best agreement kept. The six hard places come from earlier lanes. The plain
places were drawn at random where all arms agree, as a control.

| Place | Engine | This text, in light | In stops | In stops, held |
| --- | --- | --- | --- | --- |
| 4431, 3248 (razor edge) | 0.678 | 0.545 | 0.925 | **0.872** |
| 4431, 3280 | 0.631 | 0.224 | 0.866 | **0.813** |
| 4239, 3088 | 0.948 | 0.911 | 0.976 | **0.974** |
| 4655, 1776 | 0.804 | 0.871 | 0.946 | **0.944** |
| 5775, 2576 | 0.844 | 0.813 | 0.942 | **0.940** |
| 6559, 3552 | 0.643 | 0.651 | 0.932 | **0.862** |
| 24 plain places | 0.945 to 0.993 | 0.937 to 0.991 | 0.945 to 0.992 | not measured |

**Its level, in numbers.** Blur spreads light and keeps its sum, so a true picture's small blocks (64 x 64 picture
places) should lie between the darkest and the brightest plane. Shares of blocks outside, by more than 2 %:

| Crop | Mean over the planes | Engine: mean, over, under | Held: mean, over, under |
| --- | --- | --- | --- |
| razor | 168 to 184 | 153, 0 %, 32 % | 165, 5 %, 9 % |
| pit | 2394 to 2804 | 2626, 0 %, 50 % | 2983, 18 %, 5 % |
| dust | 842 to 875 | 793, 0 %, 32 % | 937, 8 %, 14 % |
| edge | 150 to 156 | 131, 0 %, 47 % | 139, 1 %, 35 % |

Neither fold keeps the light in these four crops, which were chosen because they are hard. That today's fold is
too dark in them is a finding of its own. Green light at one of the four sites was measured. Blur also carries
some light across a block's border, so single blocks may miss by a little: the rule is ARGUED, the numbers MEASURED.

Values below -1 count: 10 to 23 % of a crop in light, 0 to 2.8 % in stops. The measure of detail can
be fooled: a fold that copied one plane would score 1 and still be wrong elsewhere, so the crops must be looked at. Votes measured in
stops as well were tried and are worse: blurred blobs replace some glints. A fold in square roots still falls
below zero. Not measured: noise in the ground, other animals, and the glint layer and restoration that follow.

**Would a product build look the same?** Compositions 1, 3, 4 and 6 run on the finished master with the product's
own finish, so yes. Composition 2 is folded here without the engine's lift of the four sites, its blend and its
glint layer, so the details would differ, and its brightness must be mended first.

## The same words inside the engine

The engine-ports designer built a door in a scratch copy of the engine: a text of up to three functions that runs
on every placed plane inside the fold, on the card (`engine-ports.md`, `programs/`). It is this calculus with the
frame already written. All three functions fill one line, `joined(light, votes, PLANES)`:

| The port | Here |
| --- | --- |
| `light(here, rgb)` | *compute* on the light before the mean: the `what` |
| `vote(here, w, detail)` | *compute* on the weight, size by size: the `by` |
| `share(here)` | the weight where no plane is sharp |
| `field(NAME, ...)`, `here.plane` | a field; the number along the axis, `h.z` |

Its lantern, "what lies deep in the stack is lit", as it stands there and as it reads here:

```wgsl
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> {
    let deep = 1.0 - smoothstep(62.0, 88.0, f32(h.plane));
    return rgb * mix(1.0, 6.0, deep);
}
```

```python
port(w, light=lambda h, f: f * mix(1.0, 6.0, 1.0 - smooth(h.z, 62, 88)))
port(w, vote=lambda h, v, k: v * smooth(h.z - surface, 5, 10))            # its hairs.wgsl: only the hairs
port(w, light=lambda h, f: log2(high(f, 0) + 24), back=lambda v: exp2(v) - 24)          # composition 2
```

`port` is twelve lines of `folds.py`. MEASURED on one crop of 512 x 512 merge places: with three functions that
ask for nothing, 0 of 3,145,728 values change; the lantern and the hairs ran with other plane numbers, chosen for
that crop; and the third line equals `held` within 2e-6 stops. The pictures were not compared with the port's own.

**What the port cannot run yet:** a *way back* before the glint layer and the colour matrix; a *measure* taken
first and pinned; a *gather* over places on the votes (`light` alone can look round itself, `green_at`); a change
of the evidence, or of the number of sizes; `most` and `least` over planes as an answer; *moves*; and two pictures
from one pass. The first two are small. A session could print the port's text from the same steps: it already
prints them as WGSL for its own use (ARGUED; not tried).

## Other designers' programs, run as printed

Three compositions of other notes were written as texts and run by the session, against the designers' own output
(`ran-as-printed/`, with a README; MEASURED):

| Text | Codes of 255 that differ | Largest | What came through a door |
| --- | --- | --- | --- |
| `still-black.py` (tone and colour, 3.1), its developing, native | 1 of 1,299,600 | 1 | the selection and four parts |
| the same, parts made by the text too, at a quarter | 0.7 % | 3 | the selection, one level |
| `even-light.py` (form and light, A), native | 193 of 1,440,000 | 1 | the outline; small fields read between places |
| `without-losing-the-sparkle.py` (material, E), half size | 11 of 1,440,000 | 1 | the ground key; the shell without its things |

So the joined vocabulary runs, and no operator was added. Four things were missing. **"Until nothing changes"** has
no reach, so the regrowing in the first text needs a stated count, and too small a count shows (8 times: 65 % of codes
differ). **Things** cannot be said: an opening in place of that lane's tree changes 86 to 90 % of codes. **A small
field read between its places** needs a stated curve. And **the honesty word was wrong in all three**: the designers
say *tone*, the session said *drawn*, *moved* and *added*, because the rule loses the light when a text parts colour
from brightness. Until that is mended, the word is a proposal and not a guard.

## What Strehl already has

- The finish: `strehl-edit` `recipe.rs` (`Adjustments::apply`), `image.rs` (`place`, `display_finish`), `gamut.rs`.
- Numbers written down, five times, each with its own cache: Adaptive's lattice (`adaptive.rs`), Relief's
  exposure (`relief.rs`, `hold`), the gamut limit (`gamut.rs`, `LIMITS`), the ground key (`ground-key.rs`) and
  the learned profiles. Law 3 would make them one mechanism.
- Regions with a halo: `neighbourhood.rs` (`region`, `halo`) already obeys law 1 for heals, backdrop and glints.
- A made axis: `relief.rs` (`llf`). The fold: `strehl-core` `pyramid.rs`, `strehl-gpu` `fold.wgsl`.
- One formula, many readings (processor, card, ranges, honesty): round 2, `agent-toolbox-2/kernels.md`. This note
  adds the gathers, the axes, the regions and the typed text above it.

## What the engine must expose

1. **The port above**, with a way back. It is the shortest road from this language into the stack.
2. **The depth file with every render**, as `sharp` and `deep` (`STREHL_DEPTH_MAP=on` writes it today). It costs
   one small file. Without it the look above cannot find a black animal.
3. **The placed planes of a rectangle**, before any vote. In the engine they lie in one device buffer after
   `record_fusion`. With that tap, composition 2 is any agent's to try on any animal.
4. **The unit of the fold**: into stops before the bands, back after the range clamp (`clamp_hull`).
5. **A session that keeps the master** and answers through one pipe, with the finish as a look it can call.
6. **Develop's own light as a door**: a look's result taken as the input of the finish, for view and export alike.

## New and known

| Known, from others | Here |
| --- | --- |
| Pictures as functions, composed in a small language (Elliott, *Functional Images*, Pan) | The same view, over a stack |
| Regions worked out backwards; the text apart from how it runs (Halide, Ragan-Kelley and others 2012) | Law 1, with no compile step |
| Gradients of picture programs (Li and others 2018, Halide) | Only small turns of a handle were tried, not gradients |
| Weighted means as the common form of many filters (Milanfar's tour of image filtering); masks as weights (normalised convolution, Knutsson and Westin) | `mean(v, by, over)`, carried to planes, exposures and layers |
| Cutting by edges with four means (guided filter, He and others) | `edges` |
| Exposure fusion (Mertens and others); local Laplacian (Paris and others) | One function over made axes |
| Fusing pictures by ratios of bands (Toet 1989, ratio of low-pass pyramid) | **The nearest relative of the fold in stops.** Toet joined visible and infrared pictures. No record of it was found in Strehl's own decision record, by search only |

What may be new is the joining: focus planes, sizes, made exposures and layers as one kind of axis; a unit on
every mean; an honesty word worked out from the text; and a hole with a stand-in as the request for a capture.
ARGUED. The Halide, Pan and Toet entries were looked up for this note; the others are named from memory.

## The hardest unknown

**Can a text find its own numbers?** The words travel between animals and the numbers do not. Composition 6 shows
it: the same look saves one animal and dulls two. Measured levels help only when the look knows what to aim at,
and that is a matter of taste. The session can already read a look backwards: at a clicked place it says how far
each handle moves it (a tenth of **Even** moves the mirror by -16 codes and the skin by -1). So a person could
point and say "darker here", and the handles would follow. Whether three such clicks on a new animal give a
picture the owner would keep is not known. That is the experiment to run next.

Second, and smaller: **where does the light beside a flash belong?** Light keeps its sum and stops keep the detail.
One unit does not do both. A fold that takes detail in stops and is then held, block by block, to the light of
the plane in focus is the obvious next text. The first try at it failed.

## A first step, visible within days

1. **`opened` at full size over the jewel beetle's master**, for the owner to judge beside his own edit. Nothing
   in the engine has to change.
2. In the same days, **the fold in stops through the engine port**, on the whole jewel beetle and on one pale
   animal, with the level measured as above. It is a text of one line and a way back, not a change of the engine.
   It becomes a switch only when the light beside flashes is right.

## The card against the processor

The session prints the same steps as a shader (`session/src/gpu.rs`). MEASURED in one run under the shared lock
(`make-numbers.py device`, output in `device.txt`); times are for orientation and only compare within this run.

| Asked for | Processor | Card, whole answer | Of it at work on the card |
| --- | --- | --- | --- |
| `opened`, 1600 x 1000 view, nothing kept | 50 ms | 17 ms | 1.2 ms |
| the same, a handle turned | 27 ms | 16 ms | 1.2 ms |
| `opened`, 400 x 400 at full size, nothing kept | 13 ms | 6.5 ms | 0.5 ms |
| the fold in stops, 131 planes, 512 x 512 merge places | 2.6 s | 1.5 s (2.0 s the first time) | 0.18 s |

The greatest gap between the two is 2.9e-6 of white in the view and 4.8e-7 in the crop, and no place is a code
apart. For the fold 99.9 % of values agree to the fourth decimal of a stop. Most of the card's time is spent
outside the card: sending steps, planes and pixels. The processor was quicker here than in the table above because
the PC was less busy.
