# Drawing: form, grain and light, each from its own witness

Status: Investigation (agent toolbox 3, topic 7). Nothing here is in a product crate.
Probes, scripts and pictures: `experiments/agent-toolbox-3/drawing/` (`captions.txt` says what each
picture is made of).

## 1. The idea

An ordinary retouch or an image model answers one question: what would look right here? A focus stack
can do better, because the question has three parts, and the stack often holds a different witness for
each:

- **Form**: what shape is missing? The other antenna. The next field of the same wing. A vein that
  goes on behind the tear.
- **Grain**: what is the surface made of? The same shield 100 px further on, at the same depth.
- **Light**: how bright and what colour is this place? The place itself, just outside the hole.

So the primitives below never ask for "a fill". An agent says where form, grain and light each come
from, and Strehl lays them. What no witness holds is the only part a model has to invent. The marking
follows from the same three answers, so it costs nobody any work.

Four things came out of it, all without a learned model:

| Picture | What was done | Drawn |
| --- | --- | --- |
| `portrait-finished.jpg` | Jewel beetle: the antenna that the frame cut off is whole, the fibre and the crumbs are gone | 2.86 % of the lit pixels |
| `wing-whole-after.jpg` | Dragonfly: the torn field of the hind wing is whole, and the other wing shows through it | 0.25 % of the frame |
| `weevil-on-paper.jpg` | Weevil on a pale sheet, with the shadow that its own depth map throws | the sheet and the shadow only |
| `soft-patch-trial.png` | A patch that no near plane saw sharp: its own soft light, its neighbour's grain | the amber parts |

## 2. The primitives

Cost classes are the brief's. None of these was timed (rule 51); the class is ARGUED from the work done.

| # | Name | In and out | What it does | Honesty | Cost |
| --- | --- | --- | --- | --- | --- |
| 1 | `trace(field, hint)` | Field + rough line -> Fit (a path) | Puts a clicked line exactly on the vein, hair, edge or antenna | none, it draws nothing | instant |
| 2 | `frame(...)` | paths or joints -> Fit (a place with its own coordinates) | A disc, a part held by two joints, a mirror half, or the **sheet** between two paths | none | instant |
| 3 | `lay(A, B, src)` | two frames + Field -> Layer | What lies in frame A appears in frame B | moved if it is one captured part in place of itself; else drawn | region under a second |
| 4 | `split(field, s)` | Field -> light, grain | light x grain = the field, exactly; the light is carried across a hole | none | region under a second |
| 5 | `quote(mask, guide)` | Mask + guide Fields -> Layer | Grain from the nearest place that agrees in depth, light and rim, on the light of this place | drawn | region in seconds |
| 6 | `cast(matte, height, lamp)` | Mask + depth + lamp -> Field | The shadow or occlusion that the animal's real form throws on anything | drawn | picture in seconds |
| 7 | `learn(pairs)` | Stack -> Op | A small network taught by this stack alone; it comes with its score on places it never saw. FAILED here | drawn | minutes, once per stack |
| 8 | `witness(thing)` | Stack + Mask -> Field | How much the planes can say about what is behind or beyond a thing, before anything is drawn | none | region, needs planes |
| 9 | `trial(op, places)` | Op + Mask -> numbers and a picture | Cuts the same hole where the truth is known and scores the drawing | none | as the op |

What each needs from the engine or the capture is in section 6.

**Why these and not a list of effects.** `frame` and `lay` are one idea: a piece of the animal has its
own coordinates. The same two calls mended the wing (sheet to sheet) and completed the antenna (joints
to joints, mirrored). An agent could also use them for things not tried here:

- lay ten wing fields over each other to see which one differs (a new kind of measurement);
- straighten an antenna or a leg into a ruled strip for a plate, with a scale along it;
- lay a sharp scale row from a second stack into a soft one;
- carry a hand-made look from one stripe of the scarab to its nine sisters;
- put a relief light along a vein, because the sheet gives "along" and "across" at every pixel.

`split` alone is a tonal tool: change the light and keep the grain. `cast` also gives an occlusion
field for a look, with nothing added to the ground. `trial` works on any operation, not only on
drawing: it is how an agent learns whether its idea is good before the owner sees it.

**The honesty word follows from the call.** `lay` and `quote` return a layer, and the layer's own mask
is the drawn share. The sum of those masks is the marked view (amber in the pictures). There is no
form to fill in and no way to forget. Round 2 had a jury for drawn light and a hatching for it: replace
the jury by `trial` and `witness`, which give numbers and never stop anybody; keep the hatching or the
amber as one of the views.

## 3. Compositions

### 3.1 "The frame cut off an antenna. Give the beetle both."

```
part  = matte(M, around the lower antenna past its fourth joint)
A     = frame(joints: fourth joint, axis of the next segment)            on the lower antenna
B     = frame(the same joint and axis on the upper one, mirror)          119 px of that segment were captured
plate = canvas(M, grow 1300 px) with ground black
out   = plate + lay(A, B, part), feathered along the axis at the joint
```

Goes wrong: scale and direction come from a short stub, so a small error turns the whole part (the
first version was a visible step at the joint). The bend beyond the stub is the other antenna's bend and
nobody knows the real one. `antenna-joint.png` shows the joint at native size.

### 3.2 "The hind wing is torn. Make it whole."

```
hole  = sheet(trace(vein above the tear), trace(vein below it))
next  = sheet(trace(the same two veins, one pair further to the tip))
f     = lay(next, hole, M)          veins, cells and scratches come along, bent to the hole's own shape
f     = f * level(M / f, along the tear)
f     = quote(flashes in f, guide = along the same sheet)      a coloured flash must not be seen twice
wall  = lay(sheet(+-11 px round one captured cross vein), sheet(+-11 px round the tear), M)
out   = M outside | f in the hole | M * T + f where the wing crosses the other wing
T     = measured: the other wing's edge bare, against the same edge seen through the real wing
```

Goes wrong: the cells of the neighbour do not meet the stumps of the torn cross veins. `wall` cured
that here: the same call with a narrow sheet laid one captured cross vein along the tear, so both stumps
and the drawn vein end on it. A repeated glint betrays the donor. One neighbour may be too narrow or
folded.

### 3.3 "Take the dust and the fibre off the shield."

```
dirt = trace(fibre) + grow(from one point in each crumb) + specks(small, bright, without colour)
w    = witness(dirt)                      here: 4 % of the fibre's band has an answer
out  = take(planes, where w) | quote(dirt, guide = depth, light, rim)
```

Goes wrong: "small, bright, without colour" also fits a glint in a pit, and one was removed (crop 3 of
`dust-native.png`). Scratches are the animal's, so they stay unless somebody says otherwise. The
fibre had crossed a real scratch; the scratch goes on through the quoted part only as far as the grain
search happened to carry it.

### 3.4 "Set it on paper, as on a museum plate."

```
a   = matte(M)      + an outline round each black joint, because black on black cannot be seen
h   = height(depth, inside a, above the lowest foot)
s   = .62 cast(a, h, soft box upper left) + .38 cast(a, h, the room)
out = M + (1 - a) * sheet * (1 - .86 s)
```

The feet touch the paper and the knees stand above it, because the heights are measured. No stacking
program can do this from its picture alone, and a cut-out with a drop shadow cannot do it at all.
Goes wrong: the light on the animal is still the capture's; a pale sheet would also throw light up on its
legs, and that is missing. A black ground stays the default; this is a second plate.

### 3.5 "The stack started too late. This patch was never sharp."

```
soft  = take(plane 0, patch)                                     the only frame that came near
out   = split(soft).light * quote(patch, guide = the same surface where it is sharp).grain
ask   = the missing planes                                       the real cure
```

Goes wrong: it needs the same surface, sharp, somewhere near. For the pale crumb on the mouth there is
none, and there only the frames would help. A network taught by the stack was the other try; it failed
(section 5.1).

### 3.6 "Draw it now, and photograph it later." (nobody can do this today)

```
draft = any drawing above, laid in the program as a layer with its mask
ask   = for each drawn mask: can a frame answer it?     dust: clean and retake these planes; edge: shift the
        frame 1300 px; front: 12 planes before the first
later = the same program over the new stack: `witness` now answers, so the layer finds nothing left to draw
```

The drawing is a placeholder that knows what it stands for. When the capture arrives the amber goes away
by itself. It needs a program that runs again over a new stack, which is what this round is about. The
torn wing cannot be cured this way, so it stays amber for ever, and that is right.

### 3.7 "Show the pattern of the wing, not this one wing."

```
fields = [sheet(v[i], v[i+1]) for i in 1..12]
mean   = median(lay(f, standard sheet, M) for f in fields)
odd    = |field i - mean|          which field was damaged, folded or repaired
```

Not built. It uses nothing but calls 1 to 3 (ARGUED).

## 4. What the probes showed

All on the owner's kept masters, white and crops recorded in `captions.txt`. Scores compare the
logarithm of the displayed light. "Fine" and "mid" are the energy of detail at 1 to 2 px and 3 to 9 px over
that of the truth; 1.00 is right and too much is also wrong. "r" is the likeness, line for line, to the lost
truth. A flat fill scores 0.00 in fine and mid, so the measures can fail (MEASURED, last line of `trial.py`).

**The tear, cut where the wing is whole** (`trial.py`, one place, MEASURED):

| Arm | Fine | Mid | Tone error | r |
| --- | --- | --- | --- | --- |
| sheet to sheet, the next field of this wing | 0.83 | 0.84 | 0.32 | -0.02 |
| smooth fill (Telea) | 0.09 | 0.38 | 0.14 | 0.05 |
| LaMa, 208 MB | 0.59 | 0.52 | 0.28 | 0.06 |
| MI-GAN, 28 MB | 0.61 | 0.76 | 0.13 | 0.00 |
| FLUX.2 klein 4B, 16 GB (three seeds) | 1.78 to 2.47 | 0.85 to 1.29 | 0.19 to 0.48 | 0.01 to 0.03 |

Look at `wing-trial.jpg` and not only at the numbers: only the sheet draws a wing. LaMa draws a grey
texture without veins and MI-GAN draws a leaf. FLUX draws a splendid wing of some other dragonfly: cells
of the wrong shape and size, veins far too bright, twice the fine detail. On the real tear
(`wing-torn-klein.jpg`) it does the same, and it also lost the missing margin, which lay outside its mask. The tone error favours the smooth fill, which is no picture
at all; no single number may choose the arm. **r is zero for every arm: no mend is a reconstruction.**
That is why all of it is amber.

**The fibre's mask over clean shield** (`trial-dust.py`, mean of four places, MEASURED):

| Arm | Fine | Mid | Tone error | r |
| --- | --- | --- | --- | --- |
| `quote` | 0.88 | 0.98 | 0.13 | 0.02 |
| a chain of today's heals, one side offset | 0.95 | 1.36 | 0.15 | 0.00 |
| smooth fill (Telea) | 0.17 | 0.80 | 0.08 | 0.05 |

Today's heal is not bad on this shield. It loses because a chain with one offset copies a whole speck
row beside itself (a grey crumb is there twice in `dust-trial.png`), and because one needs about 60
discs for a fibre. `quote` needs the line.

**The planes behind the fibre: a failure** (`behind.py`, `behind-fibre-fails.jpg`, MEASURED). The fibre's
own sharp plane and the shield's differ by one or two planes along most of its length. No light passed
behind it, so 95 % of the band has no answer, and taking the veil off by force leaves a black scar. The
blur of this stack grows by about 2.4 px of radius a plane (`disc-check.py`, ten flat places; round 2 had 1.75
on another beetle, so it is a Fit and never a constant). From that (DERIVED): a thing `w` px wide must float
about `0.5 w` planes above the surface before half of the light behind it gets through; a fibre 10 px wide
needs about five planes. Dust that lies on the animal never does. The planes are a witness for hairs,
antennae, legs and pins that stand clear, and `witness` tells the agent which case it has before it draws.

**A patch where no plane is sharp** (`soft.py`, `soft-patch-trial.png`, three places, MEASURED). A patch of the
shield was shown only through a plane eight planes away. "Grain on the soft light" takes the light from that
soft plane and the dimples from the shield beside it:

| Arm (mean of three) | Energy of detail | Tone error | Likeness |
| --- | --- | --- | --- |
| the soft plane as it is | 0.15 | 0.12 | -0.08 |
| its disc undone (Wiener) | 0.30 | 0.11 | 0.16 |
| grain, the light guessed from the rim | 0.80 | 0.26 | 0.02 |
| grain on the soft plane's light | 0.81 | 0.10 | -0.01 |

This is the idea of section 1 in one picture. The soft plane is a true witness of the light: the red ridge,
the glow and the pale crumb stand where they really were. The neighbour is a true witness of the grain.
Neither alone gives a surface. The dimples themselves are still drawn (likeness zero).

**The ground** (`ground.py`). The depth map at 16 native px a cell was good enough for the shadow, and
its smallest heights are at the feet, as they should be (MEASURED: 5 % of the animal lies below plane 47,
the back is at 160). The matte is where the work is: three black joints on the black ground are no
brighter than the ground, and only a hand-drawn outline could name them.

## 5. Learned help

### 5.1 `learn`: a network taught by this stack alone

**It failed in the form tried here** (`learn.py`, `learn-held-out.png`, `learn-front.png`, MEASURED). A small
U-shaped network (1.9 million weights) was taught with 61 places of one stack: four planes that missed
a place, and the plane that did not. On 16 places it never saw, likeness | energy of detail:

| Planes off | The plane as it is | Learned | Learned, told a wrong distance |
| --- | --- | --- | --- |
| 2 | 0.82, 0.80 | 0.82, 0.82 | 0.82, 0.82 |
| 4 | 0.52, 0.54 | 0.54, 0.59 | 0.54, 0.56 |
| 6 | 0.14, 0.32 | 0.15, 0.35 | 0.15, 0.33 |
| 8 | -0.02, 0.17 | -0.01, 0.22 | -0.02, 0.20 |

It does hardly more than nothing, also on the places it was taught with (0.56 against 0.55 at four planes).
The planes lie in register (median under 0.1 px), so that is not the cause. Undoing the disc by hand finds a
weak trace at eight planes (likeness 0.16 where the plane has none), so something is there that the network
did not use. This does not settle the idea; it says that a few minutes of a small network are not enough,
and that the capture (twelve frames more) is far cheaper than the research. It took 355 s of teaching, 1.4 GB
on the card and 4.4 GB of memory. No outside weights, so no licence question. I would not build it now.

### 5.2 Models from outside

Licences read from the model cards or the licence files (VERIFIED on the cards; the terms of the training
pictures are not in them). "Could ship" means beside a product that is MIT OR Apache-2.0.

| Model | For | Code and weights | Size | Could ship |
| --- | --- | --- | --- | --- |
| FLUX.2 klein 4B | drawing | Apache-2.0; text encoder Qwen3-4B Apache-2.0; autoencoder Apache-2.0 | 16 GB | yes by licence; too large to bundle |
| Z-Image-Turbo, Qwen-Image-Edit-2511, ERNIE-Image | drawing | Apache-2.0 | 32 to 58 GB | the same |
| LaMa (`big-lama`, ONNX) | filling | Apache-2.0; trained on Places, whose terms were not checked | 208 MB | yes, after that check |
| MI-GAN (ONNX) | filling | MIT | 28 MB | yes |
| SAM 2.1 large | selecting | Apache-2.0 | 0.9 GB | yes |
| BiRefNet | mattes | MIT | not tried | yes |
| Depth Anything V2 small | depth | Apache-2.0 | 0.1 GB | yes; the stack's own depth is better |
| FLUX.2 klein 9B and dev, Depth Anything V2 large, MoGe-2, DepthPro, SAM 3, Moebius | | non-commercial, own or gated terms | | no |

LaMa and MI-GAN ran here on one processor thread, offline, in the ONNX runtime (MEASURED: they ran; no
time is claimed).

FLUX.2 klein 4B ran on the graphics card in the project's own environment, offline, from safetensors only,
with the library's hub code switched off (MEASURED: 16.3 GB on the card, 8.4 GB of memory, 59 s to load,
1.3 s for a crop of 768 px in four steps after the first). Its licence file at revision `e7b7dc27f91d` was
compared word for word with the Apache 2.0 text: no difference. One prompt and three seeds were tried, so
a better prompt or a reference picture may do better.

**My judgement** (ARGUED, from these few places). For an insect at this scale the animal's own surface is
the better teacher. The small fill models have never seen a wing cell or a shield at 1 px a dimple. A large
model is worth having for form that no half of the animal and no neighbour can lend: a leg whose twin is
lost as well. It should then draw the form only, and `split` and `quote` should give that form the animal's
own grain. That chain was not built.

For **selection**, the depth map plus one click did most of the work here (the matte, the crumbs, the
fibre). SAM 2.1 was downloaded and not tried. It cannot help with black on black, which was the one
real fault of the matte.

## 6. What Strehl has, and what the engine must expose

What there is today:

- `Heal` in `crates/strehl-edit/src/recipe-finishing.rs`: a clone disc with a source offset, one gain a
  channel from a ring; at most 256; applied in `neighbourhood.rs`. It is `lay` from a disc to a disc plus
  a crude `split`. It can stay as the simplest look over these calls.
- `GroundSpot` in `ground-spots.rs`: one click takes a lit spot off the ground. It is `grow` from a
  point, only for the ground.
- The depth map (`STREHL_DEPTH_MAP=on`): focus plane and peak contrast at 16 native px a cell.
- `crates/strehl-inference`: one worker, cancellation, a hashed model package, a pure Rust runtime. Not
  wired into a product crate. Its input is fixed at `[1, 5, 384, 512]` with ten output heads
  (`fields.rs`), and a model may have at most 128 MiB (`package.rs`).

What has to come:

1. **A layer in the Develop program**: a field, a mask, a frame pair and how it joins, evaluated on the
   master before the ground key. The whole of section 3 then runs in the preview and the export.
2. **A drawn share as a page of the picture**: one 8-bit value a pixel beside the light, summed from the
   layers' masks, through crop, zoom and export. This is all the marking there is.
3. **A canvas larger than the frame.** The antenna needed 1300 px beside it.
4. **The height of a plane in pixels, in the depth file.** It holds the focus plane and no scale; the
   weevil's 16 px a plane is a guess. `cast`, relief and any measured length need it.
5. **Placed planes of a rectangle, asked for by name.** For `witness` and `learn` I had to restore every
   archive of 107 planes completely to read three rectangles and 91 small squares. The engine places the
   same planes on the device while it stacks, so a tap there costs a copy.
6. **A finer depth map near edges**, at 4 px a cell where the peak is sharp: the matte and `cast` both
   want it.
7. **An inference call with any tensor shape** and a larger size limit, or a way to call a program beside
   Strehl, if outside models are wanted at all.

## 7. New and known

- Filling from the best matching patches: known (PatchMatch, Barnes 2009; its released code is for
  non-commercial use, so nothing was taken from it; the search here is a plain random search of shifts).
- Curves drawn by a user, structure first and texture after: known (Sun 2005, "Image completion with
  structure propagation"). Sheet coordinates between two paths laid into each other are a close relative.
- Light and grain treated apart: known in many forms (retinex, frequency separation in retouching).
- Soft shadows of a cut-out from a height at each pixel: known (Sheng 2022 and 2023, "pixel height").
  They estimate the height; the stack has measured it.
- Training on the picture itself: known (Shocher 2018, zero-shot super-resolution). Focal stacks as
  their own teacher for depth and for blur: known (Si 2023; an atlas method of 2024). The use beyond the
  captured end was not found in one search, which proves nothing.
- Seeing behind a thin thing through a wide aperture: known (synthetic aperture work, Vaish; matting of
  thin structures from a focal stack, Liu 2017).
- What I did not see done elsewhere: a transmission measured where one real wing crosses the other, used
  to lay a mended wing over it; and a drawing that turns into a request for the frame which would replace
  it. The searches were few, so this is no claim that they are new.

## 8. The hardest unknown

**The matte.** Every picture here stands or falls with knowing what is animal: black joints on black,
bristles, the soft edge of a leg that leaves focus. The stack should be able to say it (a thing that
never comes to a peak at any plane is ground), but the depth map has no peak in a black joint either. An
empty frame of the ground, or one frame with a lit ground behind the animal, would settle it at capture:
one more frame a stack. That is the first thing to ask of the rig.

## 9. A first step that would show in days

1. `quote` with a traced line, in place of a chain of heals: name the fibre, it is gone. It needs the
   layer and the drawn share for one kind of layer, and no planes. Every subject the owner has carries
   dust, so every picture gains.
2. `cast` and a sheet, as a second plate beside the black one. It needs the step in pixels in the depth
   file and a matte with an outline tool.
3. `frame` and `lay`, for the wing and the antenna.

## 10. What these pictures do not show

One place for the wing trial, four for the dust, one subject for each composition. Nobody but me has judged
them. The masks were named by me from the pictures, with some tries. The scripts are numpy on the kept
master; a product build of the same steps on the same master should look the same, because no step needs
more than the master, the depth map and the masks (ARGUED).
