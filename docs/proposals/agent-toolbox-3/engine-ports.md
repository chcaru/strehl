# Engine ports: let the agent's program into the fold

**Status:** Investigation. One prototype was built in a scratch copy of the engine; no product code
changed.
**Date:** 2026-12-23. **Topic 9** of the third design round on the agent toolbox, "the instrument".
**Ledger row:** `agent-toolbox-3-design-2026-12-23`.
**Pictures, programs, scripts, the engine patch:** `experiments/agent-toolbox-3/engine-ports/`.

Labels: MEASURED, VERIFIED (read in code or a source), DERIVED, ARGUED, UNVERIFIED. A **plane** is one
focus position. The **fold** is the merge. A **vote** is a plane's weight at one place of one detail
level. A **merge px** is two finished px wide. A **port** is a place where an agent can read, replace or
add something. All times were taken on a busy PC and are not rule 51 timings.

## 1. In short

**An agent can turn 154 switches in the engine and cannot say one sentence of its own there.**
Everything that makes a stack more than a photograph happens between two files, and no program of the
agent's runs between them.

A scratch build opens one door in that wall. The agent writes a small text with up to three functions,
`light`, `vote` and `share`. The engine runs it on the card on every placed plane, in full colour and
before the planes are mixed. With the door built in and unused, the picture of a real stack of 131
planes is byte for byte today's. With programs that ask for nothing it is byte for byte today's again,
for each function, on whole renders, in one chunk and in two (section 5.1). A changed program is ready
in 0.13 s, and on a window of 1,536 x 1,536 finished px it gives its picture in half a second.

Three things came out of an evening with it:

1. **Focus as an act of composition:** the head, antennae and legs sharp, the wing cases melting into
   the round lights the lens made there.
2. **A find.** Beside its own glare the beetle's black shell loses captured detail in today's finished
   picture: in the window looked at, 47 % of the greens lie flat on a clamp. A program of six lines
   brings much of it back. The same work on the finished picture does not.
3. **A composition across two designers.** Three programs by the stack-space designer ran in this port
   unchanged. Two do what they were written for; the third hardly changes the animal.

And two failures that teach: a lantern under the beetle, lit plane by plane, came out wrong (section
4.3), and the port itself had a fault that its first control did not see (section 5.1).

## 2. The engine as it is

The full map, stage by stage with functions, sizes and taps, is
[stage-map.md](../../../experiments/agent-toolbox-3/engine-ports/stage-map.md). What follows the master
is in [outer-map.md](../../../experiments/agent-toolbox-3/engine-ports/outer-map.md), and all 273
`STREHL_*` switches are in [switches.md](../../../experiments/agent-toolbox-3/engine-ports/switches.md):
154 choose something, 41 check, 40 set threads, memory or files, 23 write a field out, 15 trace. In one
view (VERIFIED):

```
RAW shots -> align -> place on the card -> blend the light ladder -> luma, noise, depth energies
   |           |            |                       |                        |
 (file)   (text file:   NO PORT                 switches               depth.tif (tap)
           replace)         |
                            v
          split in bands -> evidence -> VOTE -> sum -> finish -> restore -> glints -> master -> Develop
                               |         |       |                             |        |         |
                            switches  NO PORT  NO PORT                      switches  (file:   numbers
                                                                                     replace)   only
```

Three facts decide what a port may cost:

- **The card waits for the disk.** 0.37 s a plane went by in the fold, and the kernels need about a
  hundredth of a second of it. Work added on the card is almost free. A second pass over the RAWs is
  not.
- **Every plane passes through one place.** After `record_gather` and `record_fusion`
  (`crates/strehl-gpu/src/lib.rs`, `add_staged_impl`) the plane lies on the card placed, corrected for
  the lens's colour, with its clipped lights replaced, in full colour at every finished pixel, before
  any vote. It is there for about 10 ms. That is the best socket in the engine, and nothing uses it.
- **Nothing is kept.** The placed stack is 95 GB (131 planes of 723 MB). So a program must come to the
  planes as they pass, or a window of them must be kept.

## 3. The primitives

Honesty words: **chosen** (every light in the picture was captured at that place), **mixed** (captured
lights weighted by a rule of the agent's), **tone** (captured light made stronger or weaker), **added**,
**drawn**. "Now" means it ran in the prototype.

| Primitive | In, out | What it does to a picture | Needs | Cost | Word | Now |
| --- | --- | --- | --- | --- | --- | --- |
| **Fold program** | a text with up to three functions | makes the stack into the picture that was asked for | the port of section 5 | a render, or a window in a second | as its functions | yes |
| `light(here, rgb)` | a placed plane's colour at a pixel; its new colour | lights, tints or compresses each plane by itself, before planes are mixed | as above | with the render | tone | yes |
| `vote(here, w, detail)` | the engine's weight; the weight to use | says which planes may draw which place, at which size of detail | as above | with the render | chosen | yes |
| `share(here)` | a number | says which planes make the plain mean where nothing is sharp | as above | with the render | mixed | yes |
| `field(NAME, plane, channel, x, y)` | an array file | carries a mask, a depth map, a curve over planes into the program | a named file | nothing to speak of | none | yes |
| `green_at(here, dx, dy)` | an offset | lets `light` see the plane's own surroundings | as above | with the render | none | yes |
| `lit(here)` | nothing | the plane's own light, blurred to the level's size: lets a vote ask "is this plane blinded here?" | as above | with the render | none | yes |
| **Window tap** | a rectangle | the placed planes of that rectangle as an array: "Along" for everyone | as above | with the render | none | yes |
| **Replay** | a window, a program | the same fold on the window alone, no RAW read | a tap | half a second | as the program | yes |
| **Sister pictures** | several programs, one pass | the same animal sharp, soft, lit from below, by depth, all in register | an accumulator each | with the render | as each | no |
| **Who drew it** | nothing | for every place and level: the plane that won, by how much | the kept vote | with the render | none | no |
| **Named outputs** | a stage's name | the glint layer, the halves, the unrestored picture as files | a write | with the render | none | in part |
| **Restore as a tool** | any picture, a mask | undoes the lens where asked, with this stack's own measured softness | a door to `optical-restore.rs` | seconds | mixed | no |

## 4. The intents, as programs

Each names what an artist wants, the program, what came out, and what goes wrong. The first four were
rendered; a program and its control share one display transform.

### 4.1 "Hold the head, and let the back melt into its own lights" (chosen)

*Picture:* `pictures/sheet-whole.jpg`. *Program:* `programs/sheet.wgsl`, printed line by line in section
5. Only planes up to a tilted, curved sheet may vote. The sheet runs through the shell at the joint
   behind the pronotum and sinks 62 planes beneath it by the tail. The legs lie deeper still, so they
   keep their focus. Every disc of light on the back is a glint as the lens threw it at that distance.

*What goes wrong:*

- **At screen size a computed blur looks nearly the same.** The control (`baseline.py`) blurs the
  finished picture with a disc sized from the depth map, 1.65 px a plane. Beside it the captured version
  has the rings and grain of real discs at native size, and little more (`pictures/sheet-crops.png`). So
  this picture shows what the port *is*. It does not prove that the port is *needed*. Section 4.2 does.
- **The picture must be shot past the shell.** The blur comes from planes focused behind the back. This
  capture has them only because it went on down to the legs.
- **The restoration does not know the program.** It takes its reference from planes in focus, so it is
  off here and the head would lose its last crispness. The picture lays today's restored head on the
  program's back (`join.py`), across a band where both show nearly the same planes.
- Just behind the joint, flat patches show when the shadows are lifted. They are today's fold's own, and
  the next program is about them.

### 4.2 "Let me see into the black shell beside its own glare" (tone)

*Pictures:* `pictures/glare-window.png`, `pictures/even-crops.png`. *Program:* `programs/even.wgsl`.

```wgsl
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> {        // every plane by itself, before any mixing
    var sum = 0.0;                                      // the plane's own light around this place
    for (var y = -10; y <= 10; y = y + 1) { for (var x = -10; x <= 10; x = x + 1) {
        sum = sum + green_at(h, 2 * x, 2 * y); } }
    return rgb * 700.0 / (max(sum / 441.0, 0.0) + 200.0);   // bright surroundings are turned down
}
```

**This brings back detail that today's finished picture no longer holds.** Beside the bright ridge of
the pronotum the shell is covered in scratches and specks. Plane 106 shows them: 49 DN of light, fine
detail 11.4 DN, where its noise alone would give about 2.7. (The far planes, all blur, measure 6.5 and
should: their noise is 6.9.) Today's picture shows flat, leaf-shaped patches there. Evening the
*finished* picture by the same rule brings back nothing, because nothing is left. Evening each *plane*
first brings many of the scratches back.

*Why* (MEASURED on a window of 1,536 x 1,536 finished px, `floor.py`): 46.6 % of the green values in
today's fold lie exactly on the engine's floor, the least value any plane had at that very pixel; beside
the ridge, 79.6 %. The far planes carry the ridge as a wide disc of light, 300 DN where the focused
plane has 50. Their broad tones and the near planes' detail do not belong together, the sum falls below
anything that was captured, and the clamp lays it flat. The mechanism is known here
(`docs/research/BUILD-BLEND.md` section 17; the haze work of December). How much of a dark shell it
flattens was not. The render's own master shows the same patches in the same places (VERIFIED by eye).

*What goes wrong:* the tones are no longer true to one another, as after any strong local evening.
Smooth veils remain where no plane is dark. Five other programs were tried on the same window in one
turn of the card (`held`, `held-depth`, `calm`, `dark`, `even-held`). Letting only planes near the shell
speak lowers the floor's share to 33 to 37 % and costs sharpness where the depth map is wrong. `dark`,
which trusts the planes that are dark here, clears the green blobs and leaves the patches.

*On whole renders* (VERIFIED by eye, `pictures/even-whole.jpg`, `pictures/even-crops.png`: today, evened
after, evened before). The crop beside the ridge says the same as the window: patches, the same patches
brighter, scratches. Away from glare the two evened pictures hardly differ, and at screen size they look
alike. The black ground is lifted in both.

### 4.3 "A lantern under the beetle" (tone): it failed, and why

*Picture:* `pictures/lantern-wrong-and-mended.jpg`. *Program:*

```wgsl
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> {
    let deep = 1.0 - smoothstep(62.0, 88.0, f32(h.plane));
    return rgb * mix(1.0, 6.0, deep);
}
```

The wish was to light what lies deep, plane by plane, with no mask. The picture has grey haloes round
both big glints and blood-red legs. The fold takes detail from the sharp planes and the broad tones from
a mean over all of them. The deep planes hold the two glints as wide discs, and those came back six
times as bright. **The rule: a light that differs between planes must also say, through `share` and
`vote`, which planes carry the broad tones.** `lantern-held.wgsl` says it. With it the haloes are gone,
but a hole and a pale patch stay beside the right-hand ridge and the ground is stained purple: the rule
is needed, and it is not enough. A plain gain on the finished picture, read from the depth map, is
cleaner than both here (last panel). "Depth as colour" (`spectrum.wgsl`) failed in the same way, with
dark red pools beside each glint, even with the rule obeyed.

### 4.4 One designer's program in another designer's port

The stack-space topic wrote three programs for the glitter weevil (199 planes) without running them. All
three compiled in this port **unchanged**. *Pictures:* `pictures/weevil-*.jpg`.

| Program | Intent | Word | What came out |
| --- | --- | --- | --- |
| `focus.wgsl` | sharp on the face, falling away as a lens would from there | chosen | works: the face is sharp, the wing cases melt, the glitter turns into small rings of light |
| `glow.wgsl` | every hair sharp, the light around it from a lens out of focus: fine levels from the surface, coarse ones from 30 planes beyond | mixed | works, gently: every scale and hair is kept, the black gaps between them fill with soft light, a faint glow follows the outline; the glitter loses some bite |
| `matte-jewel.wgsl` | less glare: near the surface, the planes with the least light have the say | mixed | hardly changes this animal (perhaps because its glitter is in every plane near the surface: ARGUED) |

The third needed two things the port lacked: `lit(h)`, the plane's own low-passed light, and a mean
divided by its own shares. `lit` cost nothing, because the engine already keeps a pyramid of each
plane's noise variance, which is a straight line over its light. The shares cost one sum a place (80 MB
at 61 MP) and a pass at the end.

### 4.5 "Three lamps, chosen afterwards" (mixed): nobody can do this today

Capture the pose three times, with the lamp at the left, behind and at the right. Let **one** vote be
taken from the sum of the three, and let `light` mix the lamps by place, as a painter would:

```wgsl
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> {        // h.pass: which lamp lit this plane
    return rgb * field(LAMPS, 0u, h.pass, h.x, h.y);    // a small picture an agent or a hand painted
}
```

*Why the vote must be shared:* three stacks folded apart choose different planes at an edge, and their
mixture has seams there. *Why the light must not feed the vote:* a brighter lamp would win places where
it is not sharp. The port already holds to that: `light` runs after sharpness is measured. *What goes
wrong:* the animal must not move between passes, and four shots a plane times three lamps is a long
night. Every plane of all three lamps needs the same gain at one place, which is the rule of 4.3 again.
Needs `h.pass`, three pulls a plane, and the lamp's place written down with the capture. ARGUED; not
run, since it is a retake.

### 4.6 "The hairs, and only the hairs" (chosen): not with this port

The hairs of a thorax stand in front of the shell, and a mask cannot part them. `hairs.wgsl` let only
planes in front of the shell vote. It failed: a plane is not a layer, and the shell is in every plane,
out of focus. Parting them needs a solve over all planes at one place, which is another port (section
5).

## 5. The port that was made real: the hand

**What it is.** `STREHL_HAND=<file.wgsl>` names a text. `STREHL_HAND_FIELDS=NAME=file.npy;...` hands it
arrays. The engine puts a fixed frame of declarations around the text, checks it with naga, and runs it
on the card between the placing of a plane and its sum. The change is about 80 lines in the engine's own
files and two new files of 780 lines, tests and comments included
([the-hand.patch](../../../experiments/agent-toolbox-3/engine-ports/the-hand.patch)).

**What the three functions may read and return:**

| Function | Runs | Receives | May read | Returns |
| --- | --- | --- | --- | --- |
| `light(h, rgb)` | at every finished pixel of every plane, after sharpness and noise were measured | the plane's own red, green, blue there: camera colours, linear, black taken off, in DN | `field`, `green_at`, `lit` | the colour the plane shall have |
| `vote(h, w, detail)` | at every place of each of seven detail levels | the engine's weight, and the plane's detail there | `field`, `lit` | the weight to use, 0 or more |
| `share(h)` | the same places, and the base | nothing more | `field`, `lit` | the plane's share of the plain mean, 0 or more; the mean is divided by its own sum |

`h` says where the program stands: `plane`, `planes`, `z` (0 to 1), `x` and `y` (0 to 1 over the whole
photograph), `px` (finished pixels), `level` (0 is the finest). `lit(h)` is the plane's own light
blurred to that level's size. The engine measures sharpness **before** `light` runs, so a program that
lights a plane does not make it look sharper.

**The program of the first picture, line by line** (`programs/sheet.wgsl`):

| Line | In plain words |
| --- | --- |
| `fn upto(h: Here) -> f32 {` | a helper: may this plane speak here? |
| `let last = field(SHEET, 0u, 0u, h.x, h.y);` | read from the map which plane is the last one allowed at this place |
| `return clamp((last + 4.0 - f32(h.plane)) / 4.0, 0.0, 1.0); }` | yes up to that plane, fading to no over four planes more |
| `fn vote(h: Here, w: f32, detail: f32) -> f32 {` | for each plane, place and size of detail |
| `return w * upto(h); }` | the engine's own weight, silenced beyond the last plane |
| `fn share(h: Here) -> f32 {` | where nothing left is sharp, which planes make the mean? |
| `let last = field(SHEET, 0u, 0u, h.x, h.y);` | the last plane again |
| `let span = field(SHEET, 0u, 1u, h.x, h.y);` | how many planes under it to mix: 8 on the back, all of them at the head |
| `let under = clamp((f32(h.plane) - (last - span) + 4.0) / 4.0, 0.0, 1.0);` | no plane from deeper than that |
| `return upto(h) * under * field(SHEET, 0u, 2u, h.x, h.y); }` | the planes between the two limits, evenly |

The map `SHEET` is 594 x 396 cells, made by 20 lines of Python (`fields.py`) from the depth map that any
render writes with `STREHL_DEPTH_MAP=on`.

**What a render costs** (MEASURED on a busy PC; one render at a time on the card, other lanes on the
processor and the disks). Fold time in seconds; left out are only the runs with the port's fault and
those forced to one chunk:

| Stack | No program | A neutral program | A program that works |
| --- | --- | --- | --- |
| Sternocera, 131 planes, restoration on | 53.6, 47.6 | 57.7, 47.4 | `lantern` 50.8 |
| the same, restoration off | 53.2, 45.6, 50.2 | 49.0, 49.0, 118.6 | `sheet` 84.9, 85.3, 56.6; `even` 57.0; `lantern-held` 58.8 |
| weevil, 199 planes, restoration off | 44.9 | not run | `focus` 50.1; `matte-jewel` 58.3; `glow` 60.5 |

*Read it so:* these runs do not show what a program costs, because load moves the same render by more
than the arms differ, and yet the working programs lie on the slow side. So one pair was run with the
fold's own trace: `sheet` 56.4 s, no program 50.1 s. Of the 6.3 s between them 5.8 s are waiting for RAW
decodes, which the port does not touch. **What is left is 0.5 s a render**, in one pair. The card's own
clock on the window gives 0.2 s for `sheet` and 0.8 s for `even`, with its 441 looks around every pixel
(DERIVED, scaled to the whole picture). A rule 51 timing is owed.

| What | Cost, on a busy PC |
| --- | --- |
| A changed program, checked, compiled and ready | 0.13 s; the same fold without a program is ready in 0.06 s (first start of a process: 0.7 s) |
| A window of 1,536 x 1,536 px, 131 planes, folded with a program | 0.45 to 0.65 s; without one 0.40 to 0.50 s |
| Keeping that window | 28 MB a plane, 3.7 GB on disk; no time seen beyond the spread |
| Card memory | 5,121 MB, or 8,734 MB with the restoration's second sum; a program with `share` adds 80 MB (DERIVED), fields 1 to 5 MB |
| Host memory, peak | 25.8 to 31.4 GB with a program, 27.0 to 31.1 GB without (131 planes); 20.6 to 20.8 GB for the weevil, both ways |

**The window is a proof, not the render.** It leaves out the measured noise floor, the restoration and
the glint layer, and differs from the render without restoration by 13 % rms.

**The first fault the identity caught** was in a guard: it threw away weights above 1e30 as unsound, and
the engine's own weights pass 1e30 at the brightest edges. The second fault it did not catch: section
5.1.

**What a bad program can do, and what stops it.**
- *It returns nonsense.* A colour or weight that is no number is ignored, and a negative weight counts
  as none. `bad-nonsense.wgsl` returns both: the part with the bad colour is unharmed, and where every
  vote is negative the plain mean stands, a soft picture and no hole (MEASURED on the window).
- *It reads outside its fields.* `field` holds every index inside the array; `bad-outside.wgsl` asks for
  plane 4,000,000 and gets the last. A program that names the fold's own memory is refused before it is
  compiled.
- *It is slow.* Nothing refuses it.  A loop that holds the card for about two seconds makes Windows
  reset it, and the engine ends the render with one line (`crates/strehl-gpu/src/lost.rs`; ARGUED, not
  provoked, since twelve agents shared the card). naga bounds every loop it compiles, at a very large
  count. A shipped port should time a program on one small window first.
- *It is wrong.* Nothing stops that. See 4.3.

**What this port cannot do, and which port can.** A program here sees one plane at a time.

| Wish | Which port | What it takes in the engine | Cost class |
| --- | --- | --- | --- |
| Read the stack on the shell's surface moved by k planes (material) | **this one**: a `vote` and a `share` that are bells around `SURFACE + k`. One k a render; sister pictures give all k in one pass | nothing for one k | with the render |
| Part two surfaces at one place, such as a wing and what is seen through it (stack-space) | **a second one, "own sums"**: `add(h, rgb, sums)` for every plane and `finish(h, sums)` once. Their solve adds up a few numbers per place and spatial frequency and never holds the stack, so it is a fold with another accumulator, as the glint layer is | a buffer the program sizes (60 MB for one number a merge px); the running of two more kernels; for their form of it a transform of small tiles on the card, which is a new kernel (DERIVED) | with the render |
| Ask first, then use the answer: the brightest plane, the depth | **this one, twice**: the first answer is a field. Depth already comes that way | on a window nothing: the tap holds the stack and a second pass takes about a second. On the whole picture a second reading of the RAWs | two renders; or one, if the first answer is a small map from a preview pass over every eighth plane |
| Move each plane by a map: a new viewpoint, a bent hair laid straight | **a third one, in the gather** (port 9). A scale and shift a plane needs no port: stack-space did it with the placement file | one bilinear read of a small array at each of the gather's positions | with the render |
| Press the lights down before the fold and let them up after it (language) | **this one plus a `back(rgb)`**, run once on the finished sum before the glint layer and the colour matrix. On the window it is done outside today (`squeeze.wgsl`, `window.py`) | one more kernel of the same form | with the render |
| Change what counts as sharp | **this one plus an `evidence(h, detail, noise)`** before the weight | one more kernel; it sits inside the bit-exact part and wants the most care | with the render |
| Look at 76 planes at one place at once, in any order | **the tap** | exists in the prototype | a render once, then seconds in Python |

### 5.1 A fault in the port itself, and what it says about ports

*Pictures:* `pictures/port-fault.jpg`, `pictures/port-fault-crops.png` (today, the fault, mended). The
first whole picture of another designer's program came out with solid red and yellow patches and hard
outlines. It would have been easy to blame the program, and the first report did blame a hard `step` in
it for a straight cut. That was wrong. What gave the port away was the colour: no mean of captured
planes is solid red. Mended, the same text gives a clean picture.

**What was wrong** (VERIFIED in the code). Without restoration the engine folds a long stack in two
chunks, each into its own accumulator, and adds them at the end. The port kept the sums of `share` in a
buffer that belonged to the first accumulator. The second accumulator is made after the program is
switched on, and it brought an empty buffer of its own. So every share after the first chunk was lost,
and the plain mean was divided by too small a number.

**Why the control missed it.** The identity with `share` had been shown on the window only, and a window
folds in one chunk. The whole renders that were byte for byte equal ran `light` and `vote` only. With
neutral shares the loss is also nearly invisible: 0.0025 % at the median. Only the bytes show it.

**The control now** (MEASURED, `identity.py`; whole renders of the Sternocera, 131 planes; the master's
bytes):

| Program | Restoration | Chunks | Against | Result |
| --- | --- | --- | --- | --- |
| all three functions | off | 2 | no program | equal, 6c05b3b7 |
| `share` alone | off | 2 | no program | equal, 6c05b3b7 |
| `light` and `vote` | off | 2 | no program | equal, 6c05b3b7 |
| all three functions | off | 1, forced | no program, 1 forced | equal, a6634a43 |
| `light` and `vote` | on | 1 | no program | equal, c4ca359d |
| none, mended build | on; off | 1; 2 | the build before | equal, both |
| all three, **fault put back** | off | 2 | no program | **differs**: 55.8 % of the values, 99th percentile 6.2 % |

`share` with the restoration on is refused, so it has no row. At 61 MP every render without restoration
folded in two chunks, so the one-chunk rows use a switch of the scratch build (`STREHL_HAND_CHUNKS=1`).
The row "fault put back" loses the sums again on purpose (`STREHL_HAND_BREAK=sums`).

**Is an uneven `share` right?** (MEASURED, `checkmean.py`, on the window.) `check-mean.wgsl` lets nobody
vote and gives planes 58 to 62 unequal shares. The picture agrees with the same mean worked out in numpy
from the captured planes to 0.008 DN at worst, on a mean light of 215 DN. Against the wrong plane the
median difference is 19 DN. `check-edge.wgsl` sets plane 30 hard against plane 90: the change is spread
over about 100 merge px on either side, because the coarse levels carry it.

The owner's first sheet was made before the port divided by its shares. The mended port gives the same
picture: the worst block of 32 x 32 px differs by 0.02 % (`rerun.py`).

**What a port needs before it may ship,** learned here:

1. A neutral program for *every* function, on whole renders in every way the engine divides the work:
   chunks, accumulators, restoration on and off.
2. A fault put back on purpose, so the control has been seen to fail.
3. A check that is not identity. A neutral `share` cannot show that an uneven one is right. That needs
   captured planes and arithmetic outside the engine.
4. One owner for anything a port adds up. The engine may add an accumulator at any time without asking
   the guest.

## 6. The ten ports that unlock the most

In the order this topic would build them. "Off" means what an idle port costs: for all ten it can be
nothing at all, since each is a branch taken once a render or once a plane on the host.

| # | Port | Stage | What it costs when used | Whom it serves |
| --- | --- | --- | --- | --- |
| 1 | **Fold program** (`light`, `vote`, `share`, later `evidence`) | 9 to 14 | about half a second a render seen, in one traced pair; 80 MB for the sums of the shares | language, stack-space, form-and-light, tone-and-colour |
| 2 | **Window tap and replay**, the window kept on the card | 7 | 12.6 MB a plane for 1024 x 1024 finished px; a proof in about a second | all; above all eye-and-hand, material |
| 3 | **Sister pictures**: several programs, one pass | 14 | 3.6 GB of card memory each at 61 MP, about 11 ms a plane | plate-and-motion, form-and-light |
| 4 | **Fields by name**, in and out, in one set of coordinates | all | a file read once | language, drawing, stack-space |
| 5 | **Who drew it**: winner, runner-up, their weights | 13 | 120 MB for the finest level | stack-space, material, eye-and-hand |
| 6 | **Named outputs**: glint layer, halves as noise, the unrestored picture | 11, 15, 17 | 723 MB a file | tone-and-colour, material |
| 7 | **Restore and tone as tools** on any picture with a mask | 17, 19 | seconds each | tone-and-colour, plate-and-motion |
| 8 | **Raster masks and pixel layers in Develop** | after 19 | a mask is 60 MB at 8 bit | drawing, tone-and-colour, eye-and-hand |
| 9 | **Placement as a field**: a small flow a plane added to the similarity | 6 | a few kB a plane; the gather reads it once a pixel | plate-and-motion, stack-space |
| 10 | **A pass number on every plane**: another lamp, aperture or time | 1 to 14 | decoding the extra planes | form-and-light, material |

**Why this order.** Ports 1 to 3 are one piece of work: the same socket, on the card, before the vote.
They turn "which switches does Strehl have" into "what do you want to see". Port 4 lets the other eight
topics hand each other things. Port 7 is worth more than it looks: the restoration knows this lens at
this opening from this stack, and today that knowledge can be used once, on one picture, by one path.

## 7. What Strehl already has

- **Every kernel these ports need** (VERIFIED): `Kernel::Crop` and `add_staged_keeping_luma_cropped`
  copy windows of placed planes during the fold for the restoration; `select_accumulator` and
  `add_second_accumulator` fold two pictures in one pass; `gl_accum` folds a third with its own weight.
  The engine opened each socket for itself once. It never opened one for a guest.
- `strict.rs` compiles any WGSL text, checks it with naga, and forbids the driver to fuse arithmetic.
- `STREHL_DEPTH_MAP=on` gives a depth field in the fold's own coordinates; all fields here came from it.
- `STREHL_WARPMAP` is a true replace port and shows how small one can be: a text file and a check.
- `strehl-edit`'s learned files hold tested code that applies a gain grid and a colour table, unused.

## 8. What the engine must expose

1. The hand, reviewed, behind its switch, with the same functions on the processor's fold, or a plain
   refusal there. The prototype refuses.
2. `Here` as a contract: plane, pass, place, level. Its names must not change once agents write in them.
3. A `strehl fold --program p.wgsl --field name=file --window x,y,w,h` that uses the kept window when
   there is one and the RAWs when there is none.
4. In `optical-restore.rs`: say which planes a picture was allowed to use. The restoration takes its
   reference from planes in focus, so a picture that voted them out must be left unrestored or measured
   on its own terms (section 5).
5. In `glint-layer.rs`: the glint layer must obey the vote. Today it would lay sharp glints on a back
   that was asked to be soft.

## 9. New and known

| Idea | Standing | Nearest found |
| --- | --- | --- |
| Shallow, deep or freeform focus from a focal stack | KNOWN | [Jacobs, Baek and Levoy 2012](https://graphics.stanford.edu/papers/focalstack/): weights a pixel over a focal stack, with a painted or computed target. The sheet of 4.1 is their idea |
| Colour by depth in a stack | KNOWN | microscopy, for instance [ZEISS ZEN's colour-coded projection](https://knowledge.zeiss.com/rms/en/zen/basic-concepts/image-processing/image-processing-functions/geometric/color-coded-projection) |
| A user's kernel compiled at run time for the card | KNOWN | [Nuke's BlinkScript](https://learn.foundry.com/nuke/12.2/content/reference_guide/other_nodes/blinkscript.html); round 2's `kernels.md` for Strehl |
| Slabs and retouching from chosen planes | KNOWN | [Zerene Stacker](https://www.zerenesystems.com/cms/stacker/docs/faqlist): sub-stacks, a brush that copies from one plane |
| Focus stacks taken under many lamps | KNOWN as a measurement | [SFF-RTI, 2023](https://link.springer.com/article/10.1007/s00371-023-02902-1) joins shape from focus to many-light capture. Whether anyone shares one vote among lamps for a picture: UNVERIFIED |
| A program run on every placed plane **inside** a merge that weighs planes by noise, with sharpness judged before the program's light, so relighting a plane cannot change which plane is sharp | UNVERIFIED as new | nothing like it met in three searches, which proves nothing |

## 10. The hardest unknown, and the first step

**The hardest unknown: can the fold's own choices bear a guest?** The engine's stages lean on one
another in ways nothing writes down. The restoration trusts that the sharpest planes won. The broad
tones trust that all planes carry the same light. The clamp trusts that no plane is an outlier. A
program breaks one of these without a word, and the picture shows it as a halo or a flat patch. Two
answers are open. Either each stage says what it relies on and is told when a program changed that, or
the restoration, the clamp and the glint layer become steps the program itself calls. The second is more
expressive. Nothing here shows that it is stable.

**The first step that shows in the owner's pictures:** detail in a dark shell beside glare. Today it is
flattened in this beetle at the owner's settings; other animals were not looked at. The window and the
replay make each idea a wait of half a second, so a rule that lifts the flattened share without a change
of tone can be looked for in days. It needs no new port in the shipped engine, only this one on a bench.
The second step is the port itself behind its switch with `strehl fold --program --window`, for which
the patch is the draft.

**Owed:** the pictures through Develop with one recipe and an exactly black ground; a second animal for
the flattening; rule 51 timings; an independent rerun of the controls.
